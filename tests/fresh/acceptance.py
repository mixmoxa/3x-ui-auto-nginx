"""Disk-based Ubuntu and Debian acceptance with native services and consumers."""
import ast
from contextlib import nullcontext, suppress
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import socket
import subprocess
import threading
import time
import traceback
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kvm import preflight

from diagnostics import VISION_STAGES, domain_failure, vision_detail, api_restart_metrics, api_restart_nginx_errors
from diagnostics import (
    BACKUP_FAILURES, EARLY_INSTALL_STAGES, EARLY_INSTALL_ERRORS,
    PANEL_RESTORE_EVENTS, agh_operation_failure, awg_transfer_failure, dot_restore_package_report,
    domain_failure_log, public_service_diagnostics, restore_failure, update_base_failure, update_recovery_evidence,
)

ROOT = Path('/pilot')
REPO = Path('/repo')
os.umask(0o077)
processes = []
vm = None
phase = 'prepare'
report = {}
GUEST_EVIDENCE_READY = 'CI Fresh evidence reset'


def launch(args, name, env=None):
    with (ROOT/(name+'.private.log')).open('wb') as log:
        process = subprocess.Popen(args, stdout=log, stderr=log, env=env)
    processes.append(process)
    return process


def ssh(command, timeout=30, tty=False, input=None, port=22220):
    return subprocess.run(['ssh', *(['-tt'] if tty else []), '-i', '/pilot/ssh-key', '-o', 'StrictHostKeyChecking=accept-new',
        '-o', 'UserKnownHostsFile=/pilot/known_hosts', '-o', 'ConnectTimeout=3',
        '-o', 'ControlMaster=no', '-o', 'ControlPath=none',
        '-p', str(port), 'root@127.0.0.1', command], input=input, capture_output=True, timeout=timeout)


def failure_location(output):
    # Source locations identify the failed assertion without exposing the
    # exception text, API response, command arguments or raw installer log.
    output = re.sub(rb'\x1b\[[0-?]*[ -/]*[@-~]', b'', output)
    frames = re.findall(rb'File "/root/pilot/(checks|install|client|session|update)\.py", line ([0-9]+)', output)
    if frames:
        # A generic command wrapper otherwise hides which recovery probe failed.
        name, line = next((frame for frame in reversed(frames) if frame[0] == b'update'), frames[-1])
        report['failure_location'] = name.decode()+'.py:'+line.decode()


def record_failure(error):
    report['result'] = 'FAIL'
    report.setdefault('failure_phase', phase)
    report.setdefault('error_class', type(error).__name__)
    with suppress(Exception):
        if 'failure_location' not in report:
            for frame in reversed(traceback.extract_tb(error.__traceback__)):
                if frame.filename == __file__:
                    report['failure_location'] = f'acceptance.py:{frame.lineno}'
                    break
        (ROOT/'failure.private.log').write_text(''.join(traceback.format_exception(error)))


def guest_call(operation, code, timeout, tty=False):
    # A phase can issue several invocations. Its result belongs to the last one.
    for suffix in ('', '_seconds', '_dns_probes'):
        report.pop(phase+suffix, None)
    try:
        result = ssh('python3 -c '+shlex.quote(code), timeout, tty=tty)
    except (OSError, subprocess.TimeoutExpired) as error:
        category = 'timeout' if isinstance(error, subprocess.TimeoutExpired) else 'launch-error'
        report.update(failure_phase=phase, failure_operation=operation, failure_category=category)
        raise
    if result.returncode:
        report.update(failure_phase=phase, failure_operation=operation,
                      failure_category='guest-exit', failure_exit=result.returncode)
        failure_location(result.stdout+result.stderr)
    with suppress(OSError) if result.returncode else nullcontext():
        (ROOT/(phase+'.private.log')).write_bytes(result.stdout+result.stderr)
    return result, GUEST_EVIDENCE_READY.encode() in result.stdout.splitlines()


def read_guest_diagnostics(path):
    with suppress(Exception):
        evidence = ssh('cat /root/pilot/'+path, 15)
        if evidence.returncode == 0:
            return evidence.stdout.decode(errors='replace')
    return None


def update_recovery_results(output):
    results = dict.fromkeys(('candidate', 'nginx', 'start', 'kill'), 'NOT RUN')
    pattern = rb'^CI Update recovery (candidate|nginx|start|kill): (PASS|FAIL)\r?$'
    for name, status in re.findall(pattern, output, re.M):
        results[name.decode()] = status.decode()
    return results


def boot():
    global vm
    started = time.monotonic()
    kernel = (ROOT/'kernel.path').read_text().strip()
    report['kernel'] = Path(kernel).name
    extra_ssh = ',hostfwd=tcp:127.0.0.1:22221-:2222' if os.environ.get('XUI_RESTORE_ACCEPTANCE') == '1' else ''
    if (ROOT/'update-base-ref').exists():
        extra_ssh += ',hostfwd=tcp:127.0.0.1:18443-:443'
    vm = launch(['qemu-system-x86_64', '-accel', 'kvm', '-cpu', 'max', '-m', '4096',
        '-smp', '4', '-nodefaults', '-no-reboot', '-display', 'none', '-serial', 'stdio',
        '-monitor', 'none', '-drive', 'file=/pilot/disk.raw,format=raw,if=virtio',
        '-netdev', 'user,id=n0,hostfwd=tcp:127.0.0.1:22220-:22,hostfwd=tcp:127.0.0.1:18080-:80'+extra_ssh,
        '-device', 'virtio-net-pci,netdev=n0', '-kernel', kernel, '-initrd', '/pilot/initrd.img',
        '-append', 'root=/dev/vda rw rootfstype=ext4 console=ttyS0 panic=1 quiet noresume net.ifnames=0 '
                   'systemd.show_status=true systemd.log_target=console'], phase+'-serial')
    deadline = started+180
    while time.monotonic() < deadline:
        if vm.poll() is not None:
            raise RuntimeError('QEMU exited during boot')
        try:
            ready = ssh('test "$(cat /proc/1/comm)" = systemd && systemctl is-active --quiet ssh '
                        '&& systemctl is-active --quiet pilot-external-network '
                        '&& getconf _NPROCESSORS_ONLN && awk \'/^MemTotal:/ {print $2}\' /proc/meminfo', 10)
        except subprocess.TimeoutExpired:
            continue
        if ready.returncode == 0:
            cpus, memory_kib = map(int, ready.stdout.split())
            assert cpus == 4, 'Guest did not bring all four CPUs online'
            report[phase+'_guest_online_cpus'] = cpus
            report[phase+'_guest_memory_total_bytes'] = memory_kib*1024
            report[phase+'_boot_seconds'] = round(time.monotonic()-started, 2)
            return
        time.sleep(.5)
    raise RuntimeError('SSH/systemd readiness exceeded 180 seconds')


def poweroff():
    ssh('systemctl poweroff', 15)
    vm.wait(timeout=30)


def invoke(expression, result_name, timeout=180, tty=False):
    started = time.monotonic()
    # No credentials are passed in argv or printed; all guest stdout stays private.
    code = ('import sys,json;from pathlib import Path;sys.path.insert(0,"/root/pilot");'
            'Path("/root/pilot/dns-diagnostics.jsonl").unlink(missing_ok=True);'
            f'Path("/root/pilot/{result_name}.json").unlink(missing_ok=True);'
            f'print({GUEST_EVIDENCE_READY!r},flush=True);'
            'import checks,install;result='+expression+';'
            'Path("/root/pilot/'+result_name+'.json").write_text(json.dumps(result))')
    result, ready = guest_call(result_name, code, timeout, tty)
    if phase == 'debian-restore':
        for message in (
                'Debian Restore: clean amd64 guest, gpgv absent',
                'Debian Restore: gpgv missing at AGH preflight, managed state untouched',
                'Debian Restore: Restore SUCCESS, Overall SUCCESS, gpgv installed'):
            if message.encode() in result.stdout.splitlines():
                print(message, flush=True)
    if phase == 'debian-target-cold-boot':
        message = 'Debian Restore: inbound counters increased after traffic'
        if message.encode() in result.stdout.splitlines():
            print(message, flush=True)
    if phase == 'update-failure-and-recovery':
        cases = update_recovery_results(result.stdout)
        report['update_recovery'] = cases
        evidence = update_recovery_evidence(result.stdout)
        if evidence:
            report['update_recovery_evidence'] = evidence
        for name, status in cases.items():
            print(f'Update recovery {name}: {status}', flush=True)
    if result_name == 'update':
        status = re.search(rb'^CI Update saved profile HTTP: ([1-5][0-9]{2})\r?$', result.stdout, re.M)
        if status:
            report['update_saved_profile_http'] = int(status[1])
        evidence = update_recovery_evidence(result.stdout + result.stderr)
        if 'certbot' in evidence:
            report['update_certbot_failure'] = evidence['certbot']
            print('Update Certbot failure:', evidence['certbot'], flush=True)
    if ready:
        # Keep the existing validation on success, without masking a guest failure.
        with suppress(Exception) if result.returncode else nullcontext():
            diagnostics = ssh('cat /root/pilot/dns-diagnostics.jsonl', 15)
            if diagnostics.returncode == 0:
                probes = [json.loads(line) for line in diagnostics.stdout.splitlines()]
                allowed = {'probe','rcode','transaction_id_match','answer_records','expected_a',
                           'response_length','elapsed_seconds','parse_valid','transport_error'}
                for probe in probes:
                    assert set(probe) <= allowed and probe['probe'] in ('native_udp','doh_get','doh_post')
                    assert probe['rcode'] is None or type(probe['rcode']) is int and 0 <= probe['rcode'] <= 15
                    for key in ('transaction_id_match','expected_a','parse_valid'):
                        assert type(probe[key]) is bool
                    for key in ('answer_records','response_length','elapsed_seconds'):
                        assert type(probe[key]) in (int, float) and probe[key] >= 0
                    if 'transport_error' in probe: assert type(probe['transport_error']) is bool
                report[phase+'_dns_probes'] = probes
    if result.returncode:
        if ready and phase == 'reinstall-prepare':
            labels = [name for name in (*BACKUP_FAILURES, 'x-ui-start-limit', 'AdGuardHome-start-limit')
                      if ('CI Backup failure: '+name).encode() in result.stdout.splitlines()]
            if labels:
                report['reinstall_backup_failure'] = labels
                print('Pre-reinstall Backup failure: '+', '.join(labels), flush=True)
        if (ready and phase in ('restore-before-domains', 'native-agh-update')
                and b'CI Pre-Change Domains Restore failed' in result.stdout.splitlines()):
            private = read_guest_diagnostics('restore-before-domains.private.log')
            if private is not None:
                stage, reason = restore_failure(private)
                report['restore_before_domains_failure'] = dict(stage=stage, reason=reason)
                print(f'Pre-Change Domains Restore failure: {stage} / {reason}', flush=True)
            for event, milliseconds in re.findall(rb'^CI Restore service event: ([a-z-]+) ([0-9]{1,7})\r?$',
                                                   result.stdout, re.M):
                if event.decode() in PANEL_RESTORE_EVENTS:
                    print(f'Restore service event: {event.decode()} +{int(milliseconds)}ms', flush=True)
        if phase == 'native-agh-update':
            failed_operation = agh_operation_failure(result.stdout)
            if failed_operation:
                name, exit_code = failed_operation
                if exit_code is None:
                    report['agh_operation_failure'] = dict(name=name, category='timeout')
                    print(f'AGH operation timed out: {name}', flush=True)
                else:
                    report['agh_operation_failure'] = dict(name=name, exit_code=exit_code)
                    print(f'AGH operation failed: {name} exit={exit_code}', flush=True)
                if ready and name == 'restore-historical':
                    historical = read_guest_diagnostics('agh-update-acceptance/restore-historical.private.log')
                    if historical is not None:
                        stage, reason = restore_failure(historical)
                        print(f'AGH historical Restore failure: {stage} / {reason}', flush=True)
        for detail in public_service_diagnostics(result.stdout+b'\n'+result.stderr):
            print(phase+' '+detail, flush=True)
        if b'CI AWG transfer failure:' in result.stdout:
            awg = awg_transfer_failure(result.stdout)
            if awg:
                report['awg_transfer_failure'] = awg
                print('::notice title=Full Fresh AWG::'+json.dumps(awg), flush=True)
        if result_name == 'target-retained-idle':
            evidence = update_recovery_evidence(result.stdout+b'\n'+result.stderr)
            if idle := evidence.get('idle-after-start'):
                report['update_idle_failure'] = idle
                print('::notice title=Full Fresh idle-after-start::'+json.dumps(idle), flush=True)
        if phase == 'dot-clean-target':
            failure = re.search(rb'^DoT Restore failure stage: (manager|preflight|packages|archive|replace|startup|health|unknown)\r?$', result.stdout, re.M)
            if failure:
                report['dot_restore_failure_stage'] = failure[1].decode()
                if failure[1] == b'packages':
                    packages = dot_restore_package_report(result.stdout)
                    if packages is not None:
                        report['dot_restore_package_diagnostics'] = packages
        if ready and phase in ('change-domains', 'dot-change-panel', 'native-agh-update'):
            log = domain_failure_log(result.stdout+b'\n'+result.stderr)
            if log and (private := read_guest_diagnostics(log)) is not None:
                with suppress(Exception):
                    failure = domain_failure(private, (REPO/'assets/domains/managed.py').read_text())
                    if failure is not None:
                        report[phase+'_failure'] = failure
        raise AssertionError('Guest phase failed; private output is not published')
    try:
        assert ready, 'Guest evidence reset was not confirmed'
        data = ssh('cat /root/pilot/'+result_name+'.json', 15)
        assert data.returncode == 0, 'Guest result unavailable'
        values = json.loads(data.stdout)
        assert isinstance(values, dict) and values and all(v is True for v in values.values())
        if phase == 'update-failure-and-recovery':
            assert all(status == 'PASS' for status in cases.values()), 'Update recovery case results incomplete'
    except (OSError, subprocess.SubprocessError, ValueError, AssertionError):
        report.update(failure_operation=result_name, failure_category='invalid-result')
        raise
    report[phase] = 'PASS'
    report[phase+'_seconds'] = round(time.monotonic()-started, 2)
    print(phase+': PASS', flush=True)


def install(scenario, ref, *, update_base=False):
    code = ('import sys;from pathlib import Path;sys.path.insert(0,"/root/pilot");'
            'Path("/root/pilot/install-result.json").unlink(missing_ok=True);'
            'Path("/root/pilot/installer.raw.log").unlink(missing_ok=True);'
            'Path("/root/pilot/api-restarts.metrics").unlink(missing_ok=True);'
            f'print({GUEST_EVIDENCE_READY!r},flush=True);'
            'import install;install.install('+repr(scenario)+','+repr(ref)+')')
    operation = 'install-'+scenario
    result, ready = guest_call(operation, code, 1320)
    if result.returncode and scenario == 'dot-outage':
        for detail in public_service_diagnostics(result.stderr):
            print(phase+' '+detail, flush=True)
    if ready:
        with suppress(Exception):
            if result.returncode:
                private = ssh('cat /root/pilot/installer.raw.log', 20)
                if private.returncode == 0:
                    output = private.stdout.decode(errors='replace')
                    if phase == 'install-update-base':
                        report['update_base_failure'] = update_base_failure(output)
                    detail = vision_detail(output, (REPO/'assets/vision/managed.py').read_text())
                    if detail is not None: report[phase+'_vision_detail'] = detail
                nginx = ssh('tail -n 100 /var/log/nginx/error.log', 20)
                if nginx.returncode == 0:
                    report[phase+'_api_nginx_errors'] = api_restart_nginx_errors(nginx.stdout.decode(errors='replace'))
            metrics = ssh('cat /root/pilot/api-restarts.metrics', 20)
            if metrics.returncode == 0:
                report[phase+'_api_restarts'] = api_restart_metrics(metrics.stdout.decode(errors='replace'))
    if result.returncode:
        if ready:
            with suppress(Exception):
                install_result(scenario)
        raise AssertionError('Unexpected real-main result')
    try:
        assert ready, 'Install evidence reset was not confirmed'
        values = install_result(scenario)
        assert values['passed'] is True, 'Unexpected real-main result'
        main_exit, main_seconds = values['main_exit'], values['main_seconds']
        if scenario == 'reinstall':
            assert values['scenario'] == scenario and main_exit == 0, 'Full reinstall did not complete'
        installer = ROOT/'base-installer' if update_base else REPO/'x-ui-latest.sh'
        assert values['installer_sha256'] == hashlib.sha256(installer.read_bytes()).hexdigest()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, AssertionError):
        report.update(failure_operation=operation, failure_category='invalid-result')
        raise
    report[phase] = 'PASS'
    print(f'{phase}: PASS (main exit {main_exit}, {main_seconds}s)', flush=True)


def install_result(scenario):
    data = ssh('cat /root/pilot/install-result.json', 20)
    if data.returncode:
        raise AssertionError('Install result unavailable')
    values = json.loads(data.stdout)
    assert isinstance(values, dict), 'Invalid install result'
    (ROOT/(phase+'-result.json')).write_bytes(data.stdout)
    vision = values.get('vision_failure')
    if vision is not None:
        assert isinstance(vision, dict) and set(vision) == {'stage','exit_code','rollback'}
        assert vision['stage'] in set(VISION_STAGES.values()) | {'unknown'}
        assert type(vision['exit_code']) is int and 0 <= vision['exit_code'] <= 999
        assert vision['rollback'] in ('failed_rolled_back','failed_unverified','unknown')
        report[phase+'_vision_failure'] = vision
    flags = values.get('components', {})
    allowed = {'core_running','dot_configured','fail2ban_configured','apt_configured','vision_ready',
               'awg_configured','xhttp_cdn_disabled','agh_running','client_created','subscription_ready','dns_rollback_verified',
               'rollback_unverified','core_health_unverified','xray_runtime_failure'}
    if values.get('passed') is False:
        allowed.update(EARLY_INSTALL_STAGES, EARLY_INSTALL_ERRORS)
    assert isinstance(flags, dict) and set(flags) <= allowed and all(type(v) is bool for v in flags.values())
    report[phase+'_components'] = flags
    print(phase+' components: '+json.dumps(flags, sort_keys=True), flush=True)
    for key in ('main_seconds', 'trust_seconds', 'main_exit'):
        if key in values:
            assert type(values[key]) in (int, float)
            report[phase+'_'+key] = values[key]
    if scenario == 'debian':
        evidence = {key: values[key] for key in ('gpgv_absent_before', 'gpgv_installed_after',
                                                 'gpgv_missing_at_verification', 'agh_rolled_back')
                    if key in values}
        assert all(type(v) is bool for v in evidence.values())
        report[phase+'_dependencies'] = evidence
        print(phase+' dependencies: '+json.dumps(evidence, sort_keys=True), flush=True)
    return values


def fresh_disk():
    assert vm is None or vm.poll() is not None
    subprocess.run(['cp', '--reflink=auto', '--sparse=always', '/pilot/clean.raw', '/pilot/disk.raw'],
                   check=True, timeout=60)


def fixtures():
    # Reuse the existing services suite's authoritative public artifact pin.
    constants = {}
    for node in ast.parse((REPO/'tests/test_real_services.py').read_text()).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in ('PEBBLE_VERSION', 'PEBBLE_SHA'):
                constants[node.targets[0].id] = ast.literal_eval(node.value)
    archive = ROOT/'pebble.tar.gz'
    url = ('https://github.com/letsencrypt/pebble/releases/download/'
           +constants['PEBBLE_VERSION']+'/pebble-linux-amd64.tar.gz')
    subprocess.run(['curl', '-q', '-fLsS', '--retry', '3', '--connect-timeout', '15',
                    '--max-time', '180', url, '-o', str(archive)], check=True, timeout=600,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == constants['PEBBLE_SHA']
    import tarfile
    with tarfile.open(archive) as tar:
        source = tar.extractfile('pebble-linux-amd64/linux/amd64/pebble')
        assert source is not None
        (ROOT/'pebble').write_bytes(source.read())
    (ROOT/'pebble').chmod(0o700)
    launch(['python3', '/repo/tests/fresh/fixtures.py'], 'external-fixtures')
    config = {'pebble': {'listenAddress': '0.0.0.0:14000',
        'managementListenAddress': '127.0.0.1:15000', 'certificate': '/pilot/fixture.crt',
        'privateKey': '/pilot/fixture.key', 'httpPort': 18080, 'tlsPort': 15001,
        'ocspResponderURL': '', 'externalAccountBindingRequired': False,
        'retryAfter': {'authz': 1, 'order': 1}}}
    (ROOT/'pebble.json').write_text(json.dumps(config))
    launch(['/pilot/pebble', '-config', '/pilot/pebble.json', '-dnsserver', '127.0.0.1:1053'],
        'pebble', {**os.environ, 'PEBBLE_VA_NOSLEEP': '1', 'PEBBLE_VA_ALWAYS_VALID': '0',
            'PEBBLE_WFE_NONCEREJECT': '0', 'PEBBLE_AUTHZREUSE': '0', 'NO_PROXY': 'localhost,127.0.0.1'})
    deadline = time.monotonic()+20
    for port in (53, 443, 853, 1053, 14000, 15000, 18081):
        while True:
            assert all(p.poll() is None for p in processes), 'External fixture exited'
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=.3):
                    break
            except OSError:
                if time.monotonic() >= deadline:
                    raise RuntimeError('External fixture readiness deadline')
                time.sleep(.05)


def boot_restore_pair(ref, scenario, target_phase):
    global phase
    dot = scenario == 'dot-restore-source'
    phase = scenario if dot else 'minimal-source'
    fresh_disk(); boot(); install(scenario, ref)
    invoke('checks.restore_source(dot='+repr(dot)+')', 'restore-source', 180)
    boot_restore_target(target_phase)


def boot_restore_target(target_phase):
    global phase
    for source, target in (('$(cat /root/pilot/restore-archive-path)', 'restore.tar.gz'),
                           ('/root/pilot/restore-expected.json', 'restore-expected.json')):
        result = ssh('cat '+source, 90)
        assert result.returncode == 0
        (ROOT/target).write_bytes(result.stdout)
    poweroff()
    phase = target_phase
    fresh_disk(); boot()
    for name in ('restore.tar.gz', 'restore-expected.json'):
        result = ssh('cat > /root/pilot/'+name, 90, input=(ROOT/name).read_bytes())
        assert result.returncode == 0


def debian_acceptance(ref):
    global phase
    phase = 'debian-installation'
    fresh_disk()
    boot()
    install('debian', ref)
    phase = 'debian-installed'
    invoke('checks.debian_stack()', 'debian-installed', 600)
    phase = 'debian-backup'
    invoke('checks.restore_source(dot=True, debian=True)', 'debian-backup', 180)
    phase = 'backup-service-policy'
    invoke('checks.cold_backup()', 'backup-policy', 180)
    poweroff()
    boot()
    invoke('checks.cold_backup(cold=True)', 'backup-policy-cold', 180)
    phase = 'debian-interrupted'
    invoke('checks.interrupted_stack()', 'debian-interrupted', 480)
    poweroff()
    phase = 'debian-source-cold-boot'
    boot()
    invoke('checks.interrupted_stack(cold=True)', 'debian-recovery', 180)
    invoke('checks.debian_stack(cold=True)', 'debian-source-cold', 600)
    boot_restore_target('debian-restore')
    invoke('checks.restore_dot_target(debian=True)', 'debian-restore', 1800)
    assert ssh('true').returncode == 0, 'New SSH connection failed after Debian Restore'
    phase = 'debian-restored'
    invoke('checks.debian_stack(restored=True)', 'debian-restored', 600)
    poweroff()
    phase = 'debian-target-cold-boot'
    boot()
    invoke('checks.debian_stack(cold=True, restored=True)', 'debian-target-cold', 600)
    poweroff()


def restore_acceptance(ref):
    """One minimal source and one clean target, using the same QEMU/SSH harness."""
    global phase
    boot_restore_pair(ref, 'restore-source', 'clean-target-restore-security')
    invoke('checks.restore_target()', 'restore-target', 1800)
    assert ssh('true', port=22221).returncode == 0, 'New external SSH connection failed after UFW enable'
    report['new_external_ssh_after_ufw'] = 'PASS'
    invoke('checks.restore_verified()', 'restore-verified')
    poweroff()
    phase = 'restored-cold-boot'
    boot()
    assert ssh('true', port=22221).returncode == 0, 'New external SSH connection failed after cold boot'
    invoke('checks.restore_verified(cold=True)', 'restore-cold')
    poweroff()


def external_update_write():
    import importlib.util
    spec = importlib.util.spec_from_file_location('session', REPO/'assets/amneziawg/managed.py')
    session = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(session)
    private = ssh("""cd /root/pilot && python3 -c 'import update,json; print(json.dumps(update.credentials()))'""")
    private.check_returncode()
    cred = json.loads(private.stdout)
    cert = ssh('cat /etc/letsencrypt/live/panel.example.test/fullchain.pem')
    cert.check_returncode()
    (ROOT/'update-ca.pem').write_bytes(cert.stdout)
    panel = session.Panel(cred['url'],cred['username'],cred['password'],ROOT,
              ['--connect-to','panel.example.test:443:127.0.0.1:18443','--cacert',str(ROOT/'update-ca.pem')])
    role = ssh("python3 -c \"import json; print(json.load(open('/etc/x-ui/auto-nginx-managed.json'))['inbound_roles']['xhttp'])\"")
    role.check_returncode()
    panel.request('panel/api/hosts/add',dict(inboundIds=[int(role.stdout)], remark='external-update-case',
                                              hosts=['external.example'], port=443, security='same'))


def fresh_acceptance(ref, group='all'):
    """Run positive with native AGH update, project Update recovery, and/or clean-disk negative cases."""
    global phase
    if group == 'debian':
        debian_acceptance(ref)
        return
    if group not in ('all','positive','agh','negative'):
        raise ValueError('Invalid fresh scenario group')
    if group in ('all','positive'):
        fresh_disk()
        phase = 'maximum-install'
        boot()
        (ROOT/'agh-dns-outage').touch()
        try:
            install('positive', ref)
            phase = 'fresh-agh-external-outage'
            invoke('checks.fresh_agh_external_outage()', 'fresh-agh-external-outage')
        finally:
            (ROOT/'agh-dns-outage').unlink(missing_ok=True)
        phase = 'maximum-install'
        invoke('checks.installed()', 'installed')
        phase = 'manager-backup'
        invoke('checks.manager_backup()', 'manager-backup', 150, tty=True)
        phase = 'transport-consumers'
        invoke('checks.transports()', 'transports', 300)
        phase = 'AWG-payload'
        invoke('checks.amneziawg()', 'awg', 120)
        phase = 'tech0-RED-GREEN'
        invoke('checks.search_domain_regression()', 'tech0', 120)
        phase = 'installed-renewal-hooks'
        invoke('checks.renewal()', 'renewal', 300)
        identity = ssh('cat /proc/sys/kernel/random/boot_id', 10)
        assert identity.returncode == 0 and re.fullmatch(rb'[a-f0-9-]{36}\n', identity.stdout)
        # The second QEMU process boots exactly the same installed disk.
        command = "tr -d '-' < /proc/sys/kernel/random/boot_id > /root/pilot/first-boot-id"
        assert ssh(command, 10).returncode == 0
        invoke('checks.disabled_cold_boot(prepare=True)', 'disabled-before-boot', 120)
        poweroff()
        phase = 'cold-boot'
        boot()
        invoke('checks.disabled_cold_boot()', 'disabled-after-boot', 120)
        invoke('checks.installed(cold=True)', 'cold')
        phase = 'cold-transport-consumers'
        invoke('checks.transports()', 'cold-transports', 300)
        phase = 'change-domains'
        invoke('checks.change_domains()', 'change-domains', 1200, tty=True)
        phase = 'restore-before-domains'
        invoke('checks.restore_before_domains()', 'restore-before-domains', 600, tty=True)
        # Separate independent phases on this disk. Restore and Backup both
        # restart the panel and can otherwise exhaust the same start budget.
        def reset_active_panel_counter():
            reset = ssh('systemctl is-active --quiet x-ui.service && systemctl reset-failed x-ui.service')
            assert reset.returncode == 0, 'Cannot reset the start counter of the active x-ui service'
        reset_active_panel_counter()
        phase = 'native-agh-update'
        invoke('checks.native_agh_update()', 'native-agh-update', 1200, tty=True)
        started = time.monotonic()
        phase = 'reinstall-prepare'
        reset_active_panel_counter()
        invoke('checks.prepare_reinstall()', 'reinstall-prepare')
        phase = 'reinstall-main'
        install('reinstall', ref)
        phase = 'reinstall-verify'
        assert ssh('true').returncode == 0, 'New SSH connection failed after reinstall'
        invoke('checks.verify_reinstall()', 'reinstall-verify', 300)
        assert all(report.get('reinstall-'+part)=='PASS' for part in ('prepare','main','verify'))
        report['full_reinstall_seconds'] = round(time.monotonic()-started, 2)
        report['full_reinstall'] = 'PASS'
        print(f"Full reinstall: PASS ({report['full_reinstall_seconds']}s, same disk, new client and proxy traffic, old sites and Backup verified)", flush=True)
        poweroff()
        boot_restore_pair(ref, 'dot-restore-source', 'dot-clean-target')
        invoke('checks.restore_dot_target()', 'dot-restore-target', 1800)
        phase = 'dot-change-panel'
        invoke('checks.change_dot_panel()', 'dot-change-panel', 400)
        poweroff()
    if group in ('all','agh'):
        # Needs only an installed system; the phase restores its own state.
        fresh_disk()
        phase = 'install-update-base'
        boot()
        assert ssh('cp /root/pilot/base-installer /root/pilot/x-ui-latest.sh').returncode == 0
        base = (ROOT/'update-base-ref').read_text().strip()
        install('positive', base, update_base=True)
        assert ssh('cp /root/pilot/current-manager /root/pilot/x-ui-latest.sh').returncode == 0
        phase = 'prepare-update-base-cdn'
        invoke('__import__("update").prepare_base_cdn()', 'update-base-cdn', 120)
        phase = 'backup-previous-release'
        invoke('__import__("update").save_previous_release_backup()', 'backup-previous-release', 180)
        phase = 'update-failure-and-recovery'
        invoke('__import__("update").rollback_cases()', 'update-rollback', 1200)
        phase = 'interrupted-file-switch'
        invoke('__import__("update").interrupt_switch()', 'interrupted-update', 600)
        vm.kill()
        vm.wait(timeout=30)
        boot()
        phase = 'blocked-cold-recovery'
        invoke('__import__("update").failed_boot()', 'recovery-gated', 180)
        poweroff()
        boot()
        phase = 'update-after-cold-recovery'
        invoke('__import__("update").verify_cold_recovery()', 'cold-update-recovery', 240)
        phase = 'legacy-installation'
        (ROOT/'agh-dns-outage').touch()
        try:
            invoke('__import__("update").prepare_legacy_installation()', 'update', 1200, tty=True)
        finally:
            (ROOT/'agh-dns-outage').unlink(missing_ok=True)
        invoke('checks.installed(legacy=True)', 'installed')
        invoke('checks.transports(positive_only=True, edge_profiles="pre-update-edge-profiles.json")',
               'updated-transports', 300)
        phase = 'mtr-start-intent-recovery'
        invoke('__import__("update").verify_mtr_recovery()', 'updated-mtr', 240)
        phase = 'restore-fixture-routes'
        invoke('__import__("update").remove_customer_fixture()', 'end-update-fixture')
        # Exercise both retention cases from the same pre-fault guest state.
        poweroff()
        checkpoint = ROOT / 'before-retention.raw'
        subprocess.run(['cp', '--reflink=auto', '--sparse=always', '/pilot/disk.raw', checkpoint],
                       check=True, timeout=60)
        phase = 'post-start-failure-without-user-write'
        boot()
        invoke('__import__("update").retained_without_user_write()', 'target-retained-idle', 520)
        phase = 'restore-after-native-xray-failure'
        invoke('__import__("update").restore_previous_release(native=True)', 'restore-after-native-xray-failure', 920)
        poweroff()
        checkpoint.replace(ROOT / 'disk.raw')
        phase = 'external-write-before-commit'
        boot()
        invoke('__import__("update").await_external()', 'actual-panel-running', 480)
        external_update_write()
        invoke('__import__("update").retained()', 'verified-external-write', 180)
        poweroff()
        phase = 'restore-previous-release'
        boot()
        invoke('__import__("update").restore_previous_release()', 'restore-previous-release', 920)
        phase = 'native-panel-upgrade'
        invoke('__import__("update").native_panel_upgrade()', 'native-panel-upgrade', 720, tty=True)
        phase = 'restore-pair-interruption'
        invoke('__import__("update").cold_restore_pair()', 'restore-pair', 480)
        poweroff()
        phase = 'restore-pair-cold'
        boot()
        invoke('__import__("update").cold_restore_pair(cold=True)', 'restore-pair-cold', 480)
        poweroff()
    if group in ('all','negative'):
        phase = 'mandatory-dependency-negative'
        fresh_disk()
        boot()
        install('dependency', ref)
        poweroff()
        phase = 'DoT-outage-partial-install'
        fresh_disk()
        (ROOT/'dot-outage').touch()
        boot()
        install('dot-outage', ref)
        phase = 'DoT-outage-core-consumers'
        invoke('checks.transports(vision=False, ws_grpc=False)', 'partial-transports', 240)
        phase = 'DoT-outage-vpm-backup'
        invoke('__import__("update").dot_outage_backup()', 'partial-backup', 690, tty=True)
        phase = 'DoT-outage-backup-consumers'
        invoke('checks.transports(vision=False, ws_grpc=False)', 'post-backup-partial-transports', 240)
        poweroff()


if __name__ == '__main__':
    ref = os.environ['XUI_AUTO_REF']
    assert re.fullmatch('[0-9a-f]{40}', ref)
    sampling = threading.Event()
    def sample():
        while not sampling.wait(.5):
            try:
                if vm is not None and vm.poll() is None:
                    status = Path(f'/proc/{vm.pid}/status').read_text()
                    rss = int(next(l.split()[1] for l in status.splitlines() if l.startswith('VmHWM:')))*1024
                    report['qemu_peak_rss_bytes'] = max(report.get('qemu_peak_rss_bytes', 0), rss)
                disk = ROOT/'disk.raw'
                if disk.exists():
                    report['disk_allocated_bytes'] = max(report.get('disk_allocated_bytes', 0), disk.stat().st_blocks*512)
            except (OSError, StopIteration):
                pass
    sampler = threading.Thread(target=sample, daemon=True)
    sampler.start()
    try:
        report['image_prepare_seconds'] = int((ROOT/'images.ready').read_text())-int((ROOT/'started').read_text())
        report['disk_prepare_seconds'] = int((ROOT/'disk.ready').read_text())-int((ROOT/'images.ready').read_text())
        report.update(preflight())
        report['guest_cpus'] = 4
        report['guest_memory_mib'] = 4096
        fixtures()
        if os.environ.get('XUI_RESTORE_ACCEPTANCE') == '1':
            restore_acceptance(ref)
        else:
            group = os.environ.get('XUI_FRESH_GROUP', 'all')
            report['scenario_group'] = group
            fresh_acceptance(ref, group)
            if group in ('positive', 'all'):
                assert report.get('full_reinstall') == 'PASS'
        report['result'] = 'PASS'
    except Exception as error:
        record_failure(error)
        print(phase+': FAIL; private logs/images are never uploaded', flush=True)
        raise SystemExit(1)
    finally:
        sampling.set()
        sampler.join(timeout=2)
        for process in reversed(processes):
            with suppress(OSError, subprocess.SubprocessError) if report.get('result') == 'FAIL' else nullcontext():
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)
        with suppress(OSError, ValueError, KeyError):
            peak = Path('/sys/fs/cgroup/memory.peak')
            if peak.exists():
                report['container_peak_bytes'] = int(peak.read_text())
            events = Path('/sys/fs/cgroup/memory.events')
            if events.exists():
                counters = dict(line.split() for line in events.read_text().splitlines())
                report['container_oom_events'] = {key:int(counters[key]) for key in ('oom','oom_kill') if key in counters}
            for filename in ('cpu.max', 'memory.max'):
                path = Path('/sys/fs/cgroup')/filename
                if path.exists(): report['container_'+filename.replace('.', '_')] = path.read_text().strip()
            cpu = Path('/sys/fs/cgroup/cpu.stat')
            if cpu.exists():
                counters = dict(line.split() for line in cpu.read_text().splitlines())
                report['container_cpu_throttling'] = {k:int(counters[k]) for k in ('nr_periods','nr_throttled','throttled_usec') if k in counters}
            report['total_seconds'] = round(time.time()-float((ROOT/'started').read_text()), 2)
        with suppress(OSError) if report.get('result') == 'FAIL' else nullcontext():
            (ROOT/'summary.json').write_text(json.dumps(report))
        print(json.dumps(report, sort_keys=True), flush=True)
