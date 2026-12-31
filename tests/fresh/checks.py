"""Installed-stack, Backup UI and actual subscription consumer checks in the guest."""
from contextlib import contextmanager, suppress
import base64
import hashlib
import http.client
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import sqlite3
import stat
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from urllib.parse import parse_qs, urlsplit
import uuid
import ssl

from diagnostics import (
    check_reset_time,
    backup_failure_labels, require_listener, agh_listener_diagnostics, dot_restore_package_counts, panel_restore_events, probe_dns, restore_failure, validate_dns, wait_awg_client,
)

ROOT = Path('/root/pilot')
os.umask(0o077)

def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT, timeout=45)


def sqlite_evidence(content):
    # Keep the setting's identity in the digest. Its scheduler runs again on boot.
    result = {}
    for row in content['settings']:
        if row['key'] == 'trafficResetsRunAt':
            result['trafficResetsRunAt'] = row.pop('value')
    result['sqlite'] = hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()
    return result


def restore_content(debian=False):
    """Private content digests, never credentials or database rows in reports."""
    with sqlite3.connect('/etc/x-ui/x-ui.db') as db:
        db.row_factory = sqlite3.Row
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        managed = ('settings', 'inbounds', 'users', 'clients')
        if debian:
            managed += ('client_inbounds',)
        content = {name: [dict(row) for row in db.execute('SELECT * FROM '+name+' ORDER BY rowid')]
                   for name in managed if name in tables}
    result = {}
    if debian:
        # The real consumers increase these counters between Restore and reboot.
        result['inbound_traffic'] = {str(row['id']): [row.pop('up'), row.pop('down')]
                                     for row in content['inbounds']}
    result.update(sqlite_evidence(content))
    paths = [Path('/etc/x-ui/pr2-persist'), Path('/etc/x-ui/auto-nginx-managed.json'),
             Path('/root/cert/panel.example.test/fullchain.pem'), Path('/root/cert/panel.example.test/privkey.pem')]
    if debian:
        paths += [Path('/etc/x-ui/initial-client.json')]
        for domain in ('panel', 'reality', 'vision'):
            lineage = Path('/etc/letsencrypt/live')/(domain+'.example.test')
            paths.extend(lineage/name for name in ('fullchain.pem', 'privkey.pem'))
        paths.extend(Path('/opt/AdGuardHome')/name for name in
                     ('AdGuardHome', 'AdGuardHome.sig', 'AdGuardHome-public.gpg', 'managed.json'))
    for path in paths:
        result[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    for path in (Path('/etc/x-ui/cover-sites.json'), *Path('/var/www/html').glob('cover-*/*')):
        if path.is_file(): result[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        elif path.is_dir():
            for item in path.rglob('*'):
                if item.is_file():result[str(item)] = hashlib.sha256(item.read_bytes()).hexdigest()
    return result


def check_restored_content(current, expected):
    if 'trafficResetsRunAt' in expected:
        check_reset_time(expected.pop('trafficResetsRunAt'), current.pop('trafficResetsRunAt'))
    assert current == expected, 'Restored managed data changed'


def restore_source(dot=False, debian=False):
    if dot:
        name = 'dot-'+uuid.uuid4().hex+'.example.test'
        state = adguard_state({'domain':name, 'answer':'203.0.113.7'})
        assert any(item['domain'] == name for item in state['rewrites'])
        dot_verified('panel.example.test', name)
    else:
        core_enable(False,names=('reality','xhttp'))
    Path('/etc/x-ui/pr2-persist').write_text('PR2-lite persistent data\n')
    result = subprocess.run(['bash','/usr/local/bin/x-ui-backup','backup','--json'],
                            capture_output=True, timeout=150)
    (ROOT/'source-backup.private.log').write_bytes(result.stderr)
    assert result.returncode == 0
    archive = json.loads(result.stdout)['archive']
    inspected = json.loads(run('bash','/usr/local/bin/x-ui-backup','inspect',archive))
    assert inspected['format_version'] == 3
    if debian:
        assert inspected['adguard_home'] is True
        assert (inspected['os_id'], inspected['os_version'], inspected['arch']) == ('debian', '13', 'amd64')
    (ROOT/'restore-archive-path').write_text(archive)
    evidence = restore_content(debian)
    if dot:
        import tarfile
        paths = ('/etc/nginx/nginx.conf', '/etc/nginx/stream-dot.d/adguard-dot.conf')
        with tarfile.open(archive) as saved:
            for path in paths:
                assert saved.extractfile('files'+path).read() == Path(path).read_bytes()
        evidence = dict(content=evidence, query=name,
                        nginx={path: hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in paths})
        if debian:
            evidence.update(adguard=state, credentials=test_credentials())
            assert adguard_state() == state
    (ROOT/'restore-expected.json').write_text(json.dumps(evidence))
    return {'real_backup_v3':True, ('maximum_source' if debian else 'minimal_source'):True,
            **({'installed_DoT_verified':True} if dot else {})}


def cold_backup(cold=False):
    helper = '/usr/local/bin/x-ui-backup'
    pending = Path('/var/backups/x-ui/.restore-pending')
    if not cold:
        for service in ('x-ui', 'certbot.timer'):
            run('systemctl','is-active','--quiet',service)
            run('systemctl','is-enabled','--quiet',service)
        run('systemctl','disable','x-ui')
        result = subprocess.run(['bash','-c','''source "$1"
systemctl() {
    command systemctl "$@" || return $?
    if [[ $* == "stop x-ui" ]]; then kill -KILL "$BASHPID"; fi
}
main backup''','fixture',helper],capture_output=True,timeout=120)
        assert result.returncode == -signal.SIGKILL and pending.is_file()
        run('systemctl','disable','certbot.timer')
        return {'interrupted_disabled_service':True}
    run(helper,'recover-restore')
    assert not pending.exists()
    run('systemctl','is-active','--quiet','x-ui')
    assert run('systemctl','show','certbot.timer','-p','ActiveState','--value').strip()=='inactive'
    for service in ('x-ui','certbot.timer'):
        assert run('systemctl','show',service,'-p','UnitFileState','--value').strip()=='disabled'
        run('systemctl','enable','--now',service)
    return {'originally_disabled_resumed':True,'operator_disable_preserved':True}


def interrupted_stack(cold=False):
    # Only in the existing disposable Debian source guest. Use the installed
    # helper, real systemctl and a private archive, without a product failpoint.
    assert Path('/proc/1/comm').read_text().strip() == 'systemd'
    helper = '/usr/local/bin/x-ui-backup'
    store = Path('/var/backups/x-ui')
    journal = store/'.restore-pending'
    database = '/etc/x-ui/x-ui.db'
    if not cold:
        archive = (ROOT/'restore-archive-path').read_text()
        def interrupt(command, *args):
            result = subprocess.run(['bash','-c','source "$1"; shift\n'+command+'\nmain "$@"',
                                     'fixture',helper,*args], capture_output=True,timeout=180)
            assert result.returncode == -signal.SIGKILL, 'Expected fault point not reached in '+args[0]
            assert journal.is_file()
        before = set(store.glob('*.tar.gz'))
        interrupt('''systemctl() {
    command systemctl "$@" || return $?
    if [[ $* == "stop x-ui" ]]; then kill -KILL "$BASHPID"; fi
}''','backup')
        assert run('systemctl','show','x-ui','-p','ActiveState','--value').strip()=='inactive'
        retry = subprocess.run([helper,'backup'],capture_output=True,timeout=90)
        assert retry.returncode == 1 and not journal.exists()
        assert set(store.glob('*.tar.gz')) == before
        for service in ('x-ui','certbot.timer'):
            run('systemctl','is-active','--quiet',service)
        interrupt('''cp() {
    command cp "$@" || return $?
    if [[ ${!#} == /etc/x-ui ]]; then kill -KILL "$BASHPID"; fi
}''','restore',archive)
        assert journal.read_text().startswith('replacing ')
        interrupt('''systemctl() {
    command systemctl "$@" || return $?
    if [[ $* == "start x-ui" ]]; then kill -KILL "$$" "$BASHPID"; fi
}''','recover-restore')
        assert journal.read_text().startswith('services ')
        run('systemctl','is-active','--quiet','x-ui')
        with sqlite3.connect(database,timeout=15) as db:
            db.execute("INSERT INTO clients(email,sub_id,uuid,enable) VALUES (?,?,?,0)",
                       ('cold-recovery-fixture',uuid.uuid4().hex,str(uuid.uuid4())))
        return {'interrupted_backup_recovered':True, 'killed_after_panel_start':True}

    assert journal.read_text().startswith('services ')
    run(helper,'recover-restore')
    assert not journal.exists()
    for service in ('x-ui','nginx','mtr-backend','certbot.timer','AdGuardHome'):
        run('systemctl','is-active','--quiet',service)
    with sqlite3.connect(database,timeout=15) as db:
        assert db.execute("DELETE FROM clients WHERE email='cold-recovery-fixture' AND enable=0").rowcount == 1
        assert db.execute('PRAGMA quick_check').fetchone()==('ok',)
    return {'late_client_survived_cold_recovery':True}


def restore_trust():
    context=ssl.create_default_context(cafile=str(ROOT/'fixture.crt'))
    with urllib.request.urlopen('https://10.0.2.2:15000/roots/0',context=context,timeout=10) as response:
        Path('/usr/local/share/ca-certificates/pilot-pebble.crt').write_bytes(response.read())
    subprocess.run(['update-ca-certificates'], check=True, capture_output=True, timeout=120)
    return {**os.environ, **json.loads((ROOT/'environment.json').read_text()),
            'CURL_CA_BUNDLE':'/etc/ssl/certs/ca-certificates.crt'}


def restore_target():
    assert not Path('/usr/local/x-ui').exists() and not Path('/etc/x-ui').exists()
    fixture = Path('/etc/letsencrypt/cli.ini')
    assert fixture.read_text() == 'server = https://10.0.2.2:14000/dir\n'
    fixture.unlink()
    env = restore_trust()
    # Real socket activation, including a nonstandard port, with both forwarded
    # SSH endpoints checked by the host after UFW and after a fresh QEMU boot.
    drop = Path('/etc/systemd/system/ssh.socket.d/90-pilot.conf'); drop.parent.mkdir(exist_ok=True)
    drop.write_text('[Socket]\nListenStream=\nListenStream=0.0.0.0:22\nListenStream=0.0.0.0:2222\n')
    run('systemctl','daemon-reload')
    run('systemctl','stop','ssh.service','ssh.socket')
    run('systemctl','enable','--now','ssh.socket')
    # Stopping ssh.service removes its RuntimeDirectory. Start the standard
    # socket-backed daemon before validating sshd, even in this retained session.
    run('systemctl','start','ssh.service')
    assert Path('/run/sshd').is_dir()
    log = ROOT/'restore-security.private.log'
    # Retain private progress even if Restore/Security exceeds its deadline.
    with log.open('wb', buffering=0) as output:
        try:
            result = subprocess.run(['bash','-c','source "$1"; backup_action restore','fixture',str(ROOT/'x-ui-latest.sh')],
                                    input=b'/root/pilot/restore.tar.gz\ny\ny\nYES\n', stdout=output,
                                    stderr=subprocess.STDOUT, env=env, timeout=1500)
        finally:
            os.fsync(output.fileno())
    text = log.read_text(errors='replace')
    if result.returncode:
        # Only the helper's fixed statuses/sanitized warnings cross the failure
        # boundary; never publish the installer/Restore log or database contents.
        for line in text.splitlines():
            if line.startswith(('Restore:', 'APT:', 'Fail2ban:', 'UFW:', 'Security:', 'Overall:', 'Security warning:')):
                print(line, flush=True)
    assert result.returncode == 0, 'Restore/Security failed; private log retained'
    for line in ('Restore: SUCCESS','APT: CONFIGURED','Fail2ban: CONFIGURED','UFW: CONFIGURED','Overall: SUCCESS'):
        assert line in text
    check_restored_content(restore_content(), json.loads((ROOT/'restore-expected.json').read_text()))
    (ROOT/'restore-boot-id').write_text(Path('/proc/sys/kernel/random/boot_id').read_text())
    return {'clean_target_restore':True, 'security_without_dot':True, 'socket_and_nonstandard_ssh':True,
            'restored_content_preserved':True}


def restore_verified(cold=False):
    check_restored_content(restore_content(), json.loads((ROOT/'restore-expected.json').read_text()))
    for service in ('x-ui','nginx','mtr-backend','certbot.timer','fail2ban','apt-daily.timer','apt-daily-upgrade.timer'):
        run('systemctl','is-active','--quiet',service)
    assert run('ufw','status').startswith('Status: active')
    assert not Path('/etc/systemd/resolved.conf.d/90-3x-ui-auto-nginx.conf').exists()
    security = load('current-security')
    security.verify_fail2ban([22,2222])
    security.verify_apt('ubuntu', set())
    before = {str(p):p.read_bytes() for p in Path('/etc/ufw').rglob('*') if p.is_file()}
    assert json.loads(run('/usr/bin/python3','-I',str(ROOT/'current-security.py'),'--enable-ufw'))['status'] == 'preserved'
    assert before == {str(p):p.read_bytes() for p in Path('/etc/ufw').rglob('*') if p.is_file()}
    assert core_flags()==dict(reality=False,hysteria2=True,xhttp=False)
    http3_cover()
    domain='reality.example.test'
    assert run('curl','-q','-fsS','--noproxy','*','--resolve',domain+':443:127.0.0.1','https://'+domain+'/')==Path('/var/www/html/cover-reality/index.html').read_text()
    if cold:
        assert Path('/proc/sys/kernel/random/boot_id').read_text() != (ROOT/'restore-boot-id').read_text()
    return {'disabled_roles_and_TCP_HTTP3':True,'services_active':True, 'ufw_active':True, 'restored_content_preserved':True, 'boot_verified':True}

def dot_verified(domain, query):
    fragment = Path('/etc/nginx/stream-dot.d/adguard-dot.conf')
    info = fragment.stat()
    directory = fragment.parent.stat()
    assert (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (0, 0, 0o644)
    assert (directory.st_uid, directory.st_gid, stat.S_IMODE(directory.st_mode)) == (0, 0, 0o755)
    certificate = Path('/etc/letsencrypt/live')/domain/'fullchain.pem'
    assert f'ssl_certificate {certificate};' in fragment.read_text()
    assert f'ssl_certificate_key {certificate.with_name("privkey.pem")};' in fragment.read_text()
    assert 'stream { include /etc/nginx/stream-enabled/*.conf; include /etc/nginx/stream-dot.d/*.conf; }' in (
        Path('/etc/nginx/nginx.conf').read_text().splitlines())
    run('nginx', '-t')
    assert any(line.split()[3].endswith(':853') and '"nginx"' in line
               for line in run('ss', '-H', '-lntp').splitlines())
    assert any(line in ("ufw allow 853/tcp comment '3x-ui-auto-nginx'", 'ufw allow 853/tcp')
               for line in run('ufw', 'show', 'added').splitlines())
    ident = os.urandom(2)
    labels = b''.join(bytes([len(label)])+label.encode() for label in query.split('.'))
    packet = ident+struct.pack('!5H', 0x100, 1, 0, 0, 0)+labels+b'\0'+struct.pack('!HH', 1, 1)
    context = ssl.create_default_context()
    with socket.create_connection(('127.0.0.1', 853), timeout=10) as connection:
        with context.wrap_socket(connection, server_hostname=domain) as dns:
            leaf = certificate.read_text().split('-----END CERTIFICATE-----')[0]+'-----END CERTIFICATE-----'
            assert dns.getpeercert(binary_form=True) == ssl.PEM_cert_to_DER_cert(leaf)
            dns.sendall(struct.pack('!H', len(packet))+packet)
            with dns.makefile('rb') as reply:
                size, = struct.unpack('!H', reply.read(2))
                answer = reply.read(size)
                assert len(answer) == size
    validate_dns(answer, ident, 'dot', 0)
    details = manager_tty(b'1\n6\n0\n', ROOT/'dot-details.private.log', timeout=60)
    assert re.search(rb'DoT:\s+'+re.escape(domain.encode())+rb', port 853', details)


def restore_dot_target(debian=False):
    from install import clean_guest, gpgv_installed, observe_missing_gpgv
    assert not any(Path(path).exists() for path in ('/etc/x-ui', '/usr/local/x-ui', '/opt/AdGuardHome'))
    if debian:
        clean_guest(debian=True)
        print('Debian Restore: clean amd64 guest, gpgv absent', flush=True)
    # Let dpkg configure Certbot on the clean target before setting its ACME server.
    fixture = Path('/etc/letsencrypt/cli.ini')
    pebble_config = fixture.read_text()
    assert pebble_config == 'server = https://10.0.2.2:14000/dir\n'
    fixture.unlink()
    env = restore_trust()
    if debian:
        env = observe_missing_gpgv(env)
    answers = b'/root/pilot/restore.tar.gz\n' + (b'y' if debian else b'n') + b'\nn\nYES\n'
    log = ROOT/'dot-restore.private.log'
    with log.open('wb') as output:
        result = subprocess.run(['bash', '-c', 'source "$1"; backup_action restore',
                                 'fixture', str(ROOT/'x-ui-latest.sh')],
                                input=answers,
                                stdout=output, stderr=subprocess.STDOUT, env=env, timeout=1500)
    text = log.read_text(errors='replace')
    if result.returncode:
        stage, _ = restore_failure(text)
        print('DoT Restore failure stage: '+stage, flush=True)
        if stage == 'packages':
            counts = dot_restore_package_counts(text.rsplit('\n==> ', 1)[-1])
            print('DoT Restore package diagnostics:', result.returncode, *counts.values(), flush=True)
        if (debian and (ROOT/'gpgv-attempt').exists() and not gpgv_installed()
                and 'Staged AdGuard Home executable SHA256 mismatch; target state was not changed.' in text):
            assert 'Stopping services and restoring managed state' not in text
            assert not any(Path(path).exists() for path in ('/etc/x-ui', '/usr/local/x-ui', '/opt/AdGuardHome'))
            print('Debian Restore: gpgv missing at AGH preflight, managed state untouched', flush=True)
    assert result.returncode == 0, 'DoT Restore failed; private log retained'
    assert 'Overall: SUCCESS' in text
    if debian:
        for status in ('Restore: SUCCESS', 'APT: CONFIGURED', 'Fail2ban: CONFIGURED', 'UFW: NOT_REQUESTED'):
            assert status in text
        assert gpgv_installed() and not (ROOT/'gpgv-attempt').exists()
    fixture.write_text(pebble_config)
    checks = restore_dot_verified(debian)
    if debian:
        print('Debian Restore: Restore SUCCESS, Overall SUCCESS, gpgv installed', flush=True)
    return checks


def restore_dot_verified(debian=False, cold=False):
    assert run('ufw', 'status').strip() == 'Status: inactive'
    evidence = json.loads((ROOT/'restore-expected.json').read_text())
    current, expected = restore_content(debian), evidence['content']
    if cold:
        traffic, saved = current.pop('inbound_traffic'), expected.pop('inbound_traffic')
        assert traffic.keys() == saved.keys()
        for inbound, (up, down) in saved.items():
            assert traffic[inbound][0] >= up and traffic[inbound][1] >= down, 'Restored traffic counters decreased'
        if traffic != saved:
            print('Debian Restore: inbound counters increased after traffic', flush=True)
    check_restored_content(current, expected)
    assert all(hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
               for path, digest in evidence['nginx'].items())
    if debian:
        assert adguard_state() == evidence['adguard'], 'Restored AGH upstreams or rewrites changed'
    dot_verified('panel.example.test', evidence['query'])
    return {'clean_target_DoT_verified':True, 'restored_content_preserved':True}


def change_dot_panel():
    target = 'panel-next.example.test'
    log = ROOT/'domains-1.private.log'
    with domain_operation_log(log):
        output = manager_tty(f'1\n2\n1\n{target}\nYES\n0\n'.encode(), log, timeout=360)
        assert ('SUCCESS: Panel='+target).encode() in output
    assert not Path('/var/lib/3x-ui-auto-nginx/change-domains/journal.json').exists()
    evidence = json.loads((ROOT/'restore-expected.json').read_text())
    dot_verified(target, evidence['query'])
    return {'changed_panel_DoT_verified':True}


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def test_credentials():
    log = ROOT/'installer.raw.log'
    if not log.exists():
        return json.loads((ROOT/'restore-expected.json').read_text())['credentials']
    text = re.sub(r'\x1b\[[0-9;]*m', '', log.read_text())
    credentials = {field: re.search(r'^ +'+field.capitalize()+r': +(\S+)$', text, re.M)[1]
                   for field in ('username', 'password')}
    agh = re.search(r'^ +Login: +admin\n +Password: +(\S+)$', text, re.M)
    if agh:
        credentials['adguard'] = agh[1]
    return credentials


def adguard_state(rewrite=None):
    """Private API assertions; never publish AGH credentials or configuration."""
    metadata=json.loads(Path('/opt/AdGuardHome/managed.json').read_text())
    password=test_credentials()['adguard']
    headers={'Authorization':'Basic '+base64.b64encode(('admin:'+password).encode()).decode(),
             'Content-Type':'application/json'}
    def request(path,body=None):
        req=urllib.request.Request(f'http://127.0.0.1:{metadata["web_port"]}/control/'+path,
            data=json.dumps(body).encode() if body is not None else None,headers=headers)
        with urllib.request.urlopen(req,timeout=10) as response:data=response.read()
        return json.loads(data) if data else None
    if rewrite is not None:request('rewrite/add',rewrite)
    dns=request('dns_info')
    # The .79/.80 API spells load balancing as an empty string; 1.0.1 names it.
    if dns.get('upstream_mode') == '':
        dns['upstream_mode'] = 'load_balance'
    return {'upstreams':{k:dns[k] for k in ('upstream_dns','bootstrap_dns','fallback_dns','upstream_mode') if k in dns},
            'rewrites':request('rewrite/list')}

def fresh_agh_external_outage():
    private = re.sub(r'\x1b\[[0-9;]*m', '', (ROOT/'installer.raw.log').read_text())
    assert 'upstream/bootstrap' in private
    assert not re.search(r'\[✓\] (?:DNS-over-HTTPS|AdGuard Home DoT) +Ready', private)
    assert 'FAILED' not in private and 'AdGuard Home stage failed.' not in private
    assert re.search(r'AdGuard Home: +https://', private)
    assert re.search(r'Login: +admin\n +Password: +\S+', private)
    run('systemctl','is-active','--quiet','AdGuardHome')
    run('bash','-c','source /usr/local/lib/3x-ui-pro/managed-adguard.sh; agh_health && [[ $AGH_DNS_READY == no ]]')
    adguard_state()  # Authenticated API remains usable during the outage.
    return dict(local_health_and_admin=True, external_dns_warning=True, credentials_preserved=True)


def cover_sites(domains):
    for role, domain in domains.items():
        site=Path('/var/www/html')/('cover-'+role)
        args=('curl','-q','-sS','--noproxy','*','--resolve',domain+':443:127.0.0.1','--max-time','10')
        assert run(*args,'-f','https://'+domain+'/') == (site/'index.html').read_text()
        headers=run(*args,'-f','-I','https://'+domain+'/')
        assert '200' in headers.splitlines()[0] and '<!doctype' not in headers.lower()
        assert 'text/css' in run(*args,'-f','-I','https://'+domain+'/static/site.css')
        for asset in ('static/site.css', 'static/hero.svg', 'favicon.svg'):
            assert run(*args,'-f','https://'+domain+'/'+asset) == (site/asset).read_text()
        missing = run(*args,'-w','%{http_code}','https://'+domain+'/absent-cover-page')
        assert missing == (site/'404.html').read_text() + '404'


def cover_rate_limits(domains):
    connection=http.client.HTTPConnection('127.0.0.1',80,timeout=5,source_address=('127.0.0.42',0))
    path='/rate-limit-probe?fresh=1'
    try:
        def request(domain):
            connection.request('GET',path,headers={'Host':domain})
            response=connection.getresponse()
            return response.status,dict(response.getheaders()),response.read()

        for role,domain in domains.items():
            status,headers,_=request(domain)
            assert status==301 and headers['Location']=='https://'+domain+path
            expected=(Path('/var/www/html')/('cover-'+role)/'429.html').read_bytes()
            responses=[request(domain) for _ in range(140)]
            rejected=[(headers,body) for status,headers,body in responses if status==429]
            assert rejected and all(headers.get('Cache-Control')=='no-store' and body==expected
                                    for headers,body in rejected)
    finally:
        connection.close()


def release_baseline(*, legacy=False):
    if legacy:
        # Read the exact tree exported by run.sh for the historical worker.
        return json.loads(run('bash', '-c', 'source "$1"; verified_panel_release',
                              'baseline', ROOT/'update-source/x-ui-latest.sh'))
    return json.loads((ROOT/'baseline.json').read_text())


def verify_versions(*, legacy=False):
    expected = release_baseline(legacy=legacy)
    assert run('/usr/local/x-ui/x-ui', '-v').strip() == expected['version'].removeprefix('v')
    assert run('/usr/local/x-ui/bin/xray-linux-amd64', 'version').startswith('Xray ' + expected['xray'] + ' ')


def installed(cold=False, restored=False, *, legacy=False, reinstalled=False):
    root=ROOT; checks={}
    boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
    if cold:
        assert boot!=(root/'first-boot-id').read_text().strip()
        checks['new_boot_id']=True
    units=('ssh','nginx','x-ui','mtr-backend','AdGuardHome','fail2ban','apt-daily.timer','apt-daily-upgrade.timer','certbot.timer','systemd-resolved')
    deadline=time.monotonic()+90
    roles = json.loads(Path('/etc/x-ui/auto-nginx-managed.json').read_text())['inbound_roles']
    with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro', uri=True) as db:
        pair = db.execute('SELECT id,enable,listen,port FROM inbounds WHERE id IN (?,?)', (roles['ws'], roles['grpc'])).fetchall()
    assert len(pair) == 2 and all(enabled == 1 and address == '127.0.0.1' for _, enabled, address, _ in pair)
    while True:
        missing=[u for u in units if subprocess.run(['systemctl','is-active','--quiet',u],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode]
        if not missing:break
        if time.monotonic()>deadline:raise AssertionError('Native boot readiness deadline: '+','.join(missing))
        time.sleep(0.5)
    for unit in units:run('systemctl','is-enabled','--quiet',unit)
    checks['services_enabled_active']=True
    conntrack_key = 'net.netfilter.nf_conntrack_max'
    conntrack = int(run('sysctl', '-n', conntrack_key))
    # The acceptance guest has 4 GiB, including reserved memory.
    assert conntrack >= 131072
    saved_limit = root/'first-conntrack-max'
    if cold:
        assert conntrack == int(saved_limit.read_text())
        if not restored:
            run('ufw', 'reload')
        assert conntrack == int(run('sysctl', '-n', conntrack_key))
    else:
        saved_limit.write_text(str(conntrack))
    checks['nf_conntrack_max_verified'] = True
    if cold:
        fixture=int(run('systemctl','show','pilot-external-network','-p','ActiveEnterTimestampMonotonic','--value'))
        agh=int(run('systemctl','show','AdGuardHome','-p','ActiveEnterTimestampMonotonic','--value'))
        assert 0<fixture<agh,'External DNS fixture must be ready before AGH starts'
        checks['test_DNS_fixture_ready_before_AGH']=True
    run('/usr/sbin/sshd','-t');checks['ssh_configuration']=True
    verify_versions(legacy=legacy)
    checks['installed_verified_baseline']=True
    run('nginx','-t');checks['nginx_syntax']=True
    if restored:
        assert not Path('/etc/systemd/resolved.conf.d/90-3x-ui-auto-nginx.conf').exists()
    else:
        assert run('busctl','get-property','org.freedesktop.resolve1','/org/freedesktop/resolve1','org.freedesktop.resolve1.Manager','DNSOverTLS').strip()=='s "yes"'
    assert 'tech0.ru' in run('resolvectl','domain')
    run('resolvectl','query','--cache=no','cloudflare.com');run('getent','ahosts','debian.org')
    checks['native_DNS_search_domain' if restored else 'native_DNS_DoT_search_domain']=True
    deadline=time.monotonic()+45
    while True:
        try:
            reason = 'x-ui process'
            xui=int(run('systemctl','show','x-ui','-p','MainPID','--value'))
            assert xui > 1
            reason = 'Xray child process'
            children=[int(value) for value in run('pgrep','-P',str(xui)).split()]
            xray=[pid for pid in children if Path(f'/proc/{pid}/exe').readlink().name.startswith('xray-linux-')]
            assert len(xray)==1
            reason = 'TCP/UDP listener enumeration'
            listing=run('ss','-H','-lntup')
            for iid, _, address, port in pair:
                role='WS' if iid==roles['ws'] else 'gRPC'
                require_listener(listing, role, 'tcp', port, xray[0], address)
            for role,protocol,port,pid in (('REALITY','tcp',8443,xray[0]),('Hysteria2','udp',443,xray[0]),('AWG','udp',8443,xui)):
                require_listener(listing, role, protocol, port, pid)
            reason = 'XHTTP Unix socket missing or wrong type'
            assert stat.S_ISSOCK(Path('/dev/shm/uds2023.sock').stat().st_mode)
            reason = 'XHTTP Unix listener enumeration'
            unix=run('ss','-H','-lxnp')
            require_listener(unix,'XHTTP','u_str','/dev/shm/uds2023.sock',xray[0])
            reason = 'AdGuard Home process'
            agh=int(run('systemctl','show','AdGuardHome','-p','MainPID','--value'))
            assert agh > 1
            reason = 'AdGuard Home listener metadata'
            metadata=json.loads(Path('/opt/AdGuardHome/managed.json').read_text())
            for role,protocol,port in (('AGH HTTP','tcp',metadata['web_port']),('AGH DNS','udp',metadata['dns_port'])):
                require_listener(listing,role,protocol,port,agh,'127.0.0.1')
            break
        except (AssertionError, OSError, subprocess.CalledProcessError) as error:
            if time.monotonic()>=deadline:
                if isinstance(error,AssertionError) and error.args:
                    reason=error.args[0]
                print('CI service: readiness '+reason, flush=True)
                raise AssertionError('Installed Xray/AWG listener readiness deadline: '+reason) from None
            time.sleep(.1)
    checks['Xray_and_AWG_listeners']=True
    binary = Path(f'/proc/{xray[0]}/exe').readlink()
    with (root/'xray-config-test.private.log').open('wb') as log:
        subprocess.run([binary, 'run', '-test', '-c', binary.with_name('config.json')], cwd=binary.parent,
                       stdout=log, stderr=subprocess.STDOUT, check=True, timeout=30)
    checks['Xray_WS_and_Trojan_gRPC_config_and_loopback_listeners']=True
    for domain in ('panel.example.test','reality.example.test','vision.example.test'):
        cert=Path('/etc/letsencrypt/live')/domain/'fullchain.pem';key=cert.with_name('privkey.pem')
        run('openssl','x509','-in',str(cert),'-noout','-checkend','0')
        assert 'does match certificate' in run('openssl','x509','-in',str(cert),'-noout','-checkhost',domain)
        assert run('openssl','x509','-in',str(cert),'-noout','-pubkey')==run('openssl','pkey','-in',str(key),'-pubout')
    checks['three_certificate_lineages']=True
    selections=json.loads(Path('/etc/x-ui/cover-sites.json').read_text())
    assert selections['panel']['template'] in ('A1','A2','A3')
    assert selections['reality']['template'] in ('B1','B2','B3')
    assert selections['vision']['template'] in ('B1','B2','B3')
    assert selections['vision']['template'] != selections['reality']['template']
    domains = dict(panel='panel.example.test',reality='reality.example.test',vision='vision.example.test')
    cover_sites(domains)
    checks['independent_static_cover_sites']=True
    cover_rate_limits(domains)
    checks['cover_rate_limits']=True
    credentials=test_credentials()
    with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro',uri=True) as db:
        settings=dict(db.execute('SELECT key,value FROM settings'))
    with tempfile.TemporaryDirectory(prefix='cold-session-') as directory:
        panel=load('session').Panel('https://panel.example.test'+settings['webBasePath'],credentials['username'],credentials['password'],directory,['--resolve','panel.example.test:443:127.0.0.1'])
        client=load('client');rows=client.active_inbounds(panel)
        identity=json.loads(Path('/etc/x-ui/initial-client.json').read_text())['identity']
        client.validate_credentials(rows,identity['email'])
        url = client.subscription(panel,identity['subId'],rows,identity['email'])
        links = [urlsplit(link) for link in client.decode_subscription(client.fetch(panel, url))]
        for scheme, network in (('vless', 'ws'), ('trojan', 'grpc')):
            matching = [link for link in links if link.scheme == scheme and parse_qs(link.query).get('type') == [network]]
            assert len(matching) == 1 and (matching[0].hostname, matching[0].port) == ('panel.example.test', 443)
    checks['panel_login_and_real_RAW_JSON_subscription']=True
    metadata=json.loads(Path('/opt/AdGuardHome/managed.json').read_text())
    ident=os.urandom(2);name='cold-'+os.urandom(6).hex()+'.example.com'
    question=b''.join(bytes([len(label)])+label.encode() for label in name.split('.'))+b'\0'+struct.pack('!HH',1,1)
    packet=ident+struct.pack('!5H',0x100,1,0,0,0)+question
    def publish_dns(metrics):
        with (root/'dns-diagnostics.jsonl').open('a') as output:
            output.write(json.dumps(metrics)+'\n')
    def native_query():
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as dns:
            dns.settimeout(10);dns.sendto(packet,('127.0.0.1',metadata['dns_port']))
            return dns.recv(4096)
    probe_dns('native_udp', ident, native_query, publish_dns)
    context=ssl.create_default_context()
    for method in ('GET','POST'):
        def doh_query():
            url='https://'+metadata['domain']+'/'+metadata.get('doh_path', 'dns-query')
            if method=='GET':url+='?dns='+base64.urlsafe_b64encode(packet).decode().rstrip('=')
            request=urllib.request.Request(url,data=packet if method=='POST' else None,headers={'Content-Type':'application/dns-message'})
            with urllib.request.urlopen(request,context=context,timeout=15) as response:
                assert response.status==200 and response.headers['Content-Type'].startswith('application/dns-message')
                return response.read()
        probe_dns('doh_'+method.lower(), ident, doh_query, publish_dns)
    checks['AGH_native_DNS_and_HTTPS_DoH_GET_POST']=True
    baseline=root/'backup-adguard.private.json'
    if reinstalled:
        previous=json.loads(baseline.read_text())['rewrites']
        current=adguard_state()['rewrites']
        assert previous and not any(entry in current for entry in previous)
        checks['new_AGH_authenticated']=True
    elif baseline.exists():
        saved=json.loads(baseline.read_text())
        current=adguard_state()
        assert current['upstreams'].get('upstream_dns')==saved['upstreams'].get('upstream_dns'), 'AGH upstream_dns changed after Backup or reboot'
        assert current['upstreams'].get('bootstrap_dns')==saved['upstreams'].get('bootstrap_dns'), 'AGH bootstrap_dns changed after Backup or reboot'
        assert current['upstreams'].get('fallback_dns')==saved['upstreams'].get('fallback_dns'), 'AGH fallback_dns changed after Backup or reboot'
        assert current['upstreams'].get('upstream_mode')==saved['upstreams'].get('upstream_mode'), 'AGH upstream_mode changed after Backup or reboot'
        assert current['rewrites']==saved['rewrites'], 'AGH rewrites changed after Backup or reboot'
        assert current==saved, 'AGH DNS state fields changed after Backup or reboot'
        rewrite=next(r for r in saved['rewrites'] if r['domain'].startswith('backup-persist-'))
        question=b''.join(bytes([len(label)])+label.encode() for label in rewrite['domain'].split('.'))+b'\0'+struct.pack('!HH',1,1)
        packet=ident+struct.pack('!5H',0x100,1,0,0,0)+question
        validate_dns(native_query(),ident,'native_udp',0)
        checks['AGH_Backup_upstreams_and_rewrite_persisted']=True
    run('fail2ban-client','status','sshd')
    for unit in ('apt-daily.timer','apt-daily-upgrade.timer'):run('systemctl','is-active','--quiet',unit)
    checks['fail2ban_APT_timers']=True
    from install import mtr_api
    mtr_api();checks['restricted_mtr_http']=True
    assert Path('/usr/local/bin/x-ui-backup').is_file();checks['backup_tool_present']=True
    return checks


def debian_stack(cold=False, restored=False):
    from install import gpgv_installed
    if not cold:
        boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-', '')
        (ROOT/'first-boot-id').write_text(boot)
    checks = installed(cold=cold, restored=restored)
    assert gpgv_installed()
    run('bash', '-c', 'source /usr/local/lib/3x-ui-pro/managed-adguard.sh; '
        'agh_binary && [[ "$AGH_RUNNING_VERSION" == "$AGH_VERSION" ]]')
    security = load('current-security')
    security.verify_apt('debian', set())
    security.verify_fail2ban([22])
    rules = set(run('ufw', 'show', 'added').splitlines())
    ports = {'80/tcp', '443/tcp', '443/udp', '8443/udp', '853/tcp'}
    if not restored:
        ports.add('22/tcp')
        security.verify_dns()
    assert {'ufw allow '+port+(" comment '3x-ui-auto-nginx'" if port in ('8443/udp','853/tcp') else '')
            for port in ports} <= rules
    assert run('ufw', 'status').splitlines()[0] == ('Status: inactive' if restored else 'Status: active')
    if restored and cold:
        checks.update(restore_dot_verified(debian=True, cold=True))
    elif not restored and cold:
        evidence = json.loads((ROOT/'restore-expected.json').read_text())
        assert adguard_state() == evidence['adguard']
        dot_verified('panel.example.test', evidence['query'])
    checks.update(transports(positive_only=True))
    checks.update(amneziawg())
    return dict(checks, signed_AGH=True, debian_APT_security_and_Fail2ban=True, UFW=True)


def core_flags():
    roles=json.loads(Path('/etc/x-ui/auto-nginx-managed.json').read_text())['inbound_roles']
    with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro',uri=True) as db:
        return {name:bool(db.execute('SELECT enable FROM inbounds WHERE id=?',(roles[name],)).fetchone()[0])
                for name in ('reality','hysteria2','xhttp')}


def core_enable(enabled,panel_domain='panel.example.test',names=('reality','hysteria2','xhttp')):
    """Only the official API changes flags, including after an actual cold boot."""
    log=re.sub(r'\x1b\[[0-9;]*m','',(ROOT/'installer.raw.log').read_text())
    username=re.search(r'^ +Username: +(\S+)$',log,re.M)[1];password=re.search(r'^ +Password: +(\S+)$',log,re.M)[1]
    roles=json.loads(Path('/etc/x-ui/auto-nginx-managed.json').read_text())['inbound_roles']
    with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro',uri=True) as db:
        settings=dict(db.execute('SELECT key,value FROM settings'))
    with tempfile.TemporaryDirectory(prefix='enable-core-') as directory:
        api=load('session').Panel('https://'+panel_domain+settings['webBasePath'],username,password,Path(directory),
            ['--resolve',panel_domain+':443:127.0.0.1'])
        before=core_flags()
        for name,value in before.items():
            if name in names and value!=enabled:api.request('panel/api/inbounds/setEnable/'+str(roles[name]),{'enable':enabled})
    expected={name:enabled if name in names else value for name,value in before.items()}
    assert core_flags()==expected
    deadline=time.monotonic()+15
    while True:
        tcp=run('ss','-H','-lnt');udp=run('ss','-H','-lnu');unix=run('ss','-H','-lxnp')
        present=('127.0.0.1:8443' in tcp,bool(re.search(r'(?:\*|0\.0\.0\.0|\[::\]|:::):443\s',udp)),
                 '/dev/shm/uds2023.sock' in unix)
        if present==tuple(expected[name] for name in ('reality','hysteria2','xhttp')):break
        assert time.monotonic()<deadline,'Native enable/listener convergence failed'
        time.sleep(.1)
    return {'native_flags_and_listeners':True}


def disabled_cold_boot(prepare=False):
    if prepare:
        core_enable(False)
        with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro',uri=True) as db:
            saved={table:db.execute('SELECT * FROM '+table+' ORDER BY rowid').fetchall() for table in ('clients','client_inbounds','hosts')}
        (ROOT/'disabled-cold.private.json').write_text(json.dumps(saved))
    else:
        deadline=time.monotonic()+90
        while subprocess.run(['systemctl','is-active','--quiet','x-ui','nginx'],capture_output=True).returncode:
            assert time.monotonic()<deadline,'Disabled-role boot services failed'
            time.sleep(.5)
        assert core_flags()==dict(reality=False,hysteria2=False,xhttp=False)
        with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro',uri=True) as db:
            current={table:db.execute('SELECT * FROM '+table+' ORDER BY rowid').fetchall() for table in ('clients','client_inbounds','hosts')}
        assert json.loads(json.dumps(current))==json.loads((ROOT/'disabled-cold.private.json').read_text())
    assert '127.0.0.1:8443' not in run('ss','-H','-lnt')
    assert not re.search(r'(?:\*|0\.0\.0\.0|\[::\]|:::):443\s',run('ss','-H','-lnu'))
    assert '/dev/shm/uds2023.sock' not in run('ss','-H','-lxnp')
    domain='reality.example.test'
    assert run('curl','-q','-fsS','--noproxy','*','--resolve',domain+':443:127.0.0.1','https://'+domain+'/')==Path('/var/www/html/cover-reality/index.html').read_text()
    result=subprocess.run(['bash','-c','source "$1"; domain=panel.example.test; reality_domain=reality.example.test; check_installation maintenance','fixture',str(ROOT/'x-ui-latest.sh')],capture_output=True,timeout=90)
    assert result.returncode==0,'Maintenance rejected disabled roles'
    if not prepare:core_enable(True)
    result={'disabled_roles_preserved':True,'TCP_cover_without_REALITY':True}
    if not prepare:result['native_Enable_after_boot']=True
    return result


def http3_cover():
    import asyncio
    from http3 import request
    state=json.loads(Path('/etc/x-ui/auto-nginx-managed.json').read_text())
    domain=state['domains']['reality'];site=Path('/var/www/html/cover-reality')
    ca='/usr/local/share/ca-certificates/pilot-pebble.crt'
    headers,body,_=asyncio.run(request('127.0.0.1',443,domain,ca))
    assert headers[b':status']==b'200' and body==(site/'index.html').read_bytes()
    # setEnable hot-adds through Xray's API; config.json is a startup snapshot.
    with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro',uri=True) as db:
        row=db.execute('SELECT enable,stream_settings FROM inbounds WHERE id=?',
                       (state['inbound_roles']['hysteria2'],)).fetchone()
    assert row and row[0], 'Managed Hysteria2 is not enabled in SQLite'
    stream=json.loads(row[1])
    assert stream['hysteriaSettings']['masquerade']=={
        'type':'proxy','url':'unix:/run/3x-ui-hysteria-cover.sock','rewriteHost':False}
    assert stream['tlsSettings']['serverName']==domain
    assert stream['tlsSettings']['rejectUnknownSni'] is True
    assert stat.S_ISSOCK(Path('/run/3x-ui-hysteria-cover.sock').stat().st_mode)
    assert Path('/run/3x-ui-hysteria-cover.sock').stat().st_mode&0o777==0o666
    for path in ('/panel/','/diagnostics/','/assets/','/.env'):
        headers,_,_=asyncio.run(request('127.0.0.1',443,domain,ca,path))
        assert headers[b':status']==b'404' and b'set-cookie' not in headers


def transports(vision=True, panel_domain='panel.example.test', positive_only=False, *, ws_grpc=True, edge_profiles=None):
    root=ROOT; results={}
    http3_cover()
    binary=next(Path("/usr/local/x-ui/bin").glob("xray-linux-amd64"))
    rule=["iptables","-t","nat","-A","OUTPUT","-d","8.8.8.9","-p","tcp","--dport","18081","-j","DNAT","--to-destination","10.0.2.2:18081"]
    subprocess.run(rule,check=True,timeout=10)
    try:
        credentials=test_credentials()
        with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro',uri=True) as db:settings=dict(db.execute('SELECT key,value FROM settings'))
        with tempfile.TemporaryDirectory(prefix='installed-consumer-') as directory:
            directory=Path(directory)
            panel=load('session').Panel('https://'+panel_domain+settings['webBasePath'],credentials['username'],credentials['password'],directory,['--resolve',panel_domain+':443:127.0.0.1'])
            client=load('client');identity=json.loads(Path('/etc/x-ui/initial-client.json').read_text())['identity']
            public=panel.request('panel/api/setting/defaultSettings',{})['obj']
            configs=json.loads(client.fetch(panel,public['subJsonURI']+identity['subId']))
            selected={}
            current_edges={}
            paired = set()
            for config in configs:
                out=next(o for o in config['outbounds'] if o['protocol'] in ('vless','hysteria','trojan'))
                stream=out['streamSettings']
                if stream['network'] in ('ws', 'grpc'):
                    kind = (out['protocol'], stream['network'])
                    assert kind not in paired
                    paired.add(kind)
                    if edge_profiles:
                        name = 'Encrypted-WebSocket' if stream['network']=='ws' else 'Custom-gRPC'
                        current_edges[name]=config
                    continue
                name='REALITY' if stream['security']=='reality' else 'XHTTP' if stream['network']=='xhttp' else 'Hysteria2' if out['protocol']=='hysteria' else 'Vision'
                assert name not in selected;selected[name]=config
            assert paired == ({('vless', 'ws'), ('trojan', 'grpc')} if ws_grpc else set())
            assert set(selected)==({'REALITY','XHTTP','Hysteria2','Vision'} if vision else {'REALITY','XHTTP','Hysteria2'})
            consumers=[(name,config,binary) for name,config in selected.items()]
            if edge_profiles:
                previous_edges=json.loads((root/edge_profiles).read_text())
                assert set(current_edges)==set(previous_edges)=={'Encrypted-WebSocket','Custom-gRPC'}
                consumers.extend((name,config,binary) for name,config in current_edges.items())
                # Saved profiles belong to the previous client core. The new core
                # rejects legacy nested outbound settings, even for valid credentials.
                consumers.extend((name+'-previous',config,root/'update-previous-xray')
                                 for name,config in previous_edges.items())
            for name,original,consumer_binary in consumers:
                for variant in (('positive',) if positive_only else ('positive','credentials') if name=='REALITY' else ('positive','credentials','untrusted-ca','wrong-sni')):
                    negative=variant!='positive'
                    config=json.loads(json.dumps(original));out=next(o for o in config['outbounds'] if o['protocol'] in ('vless','hysteria','trojan'));stream=out['streamSettings']
                    if name!='REALITY':
                        tls=stream['tlsSettings']
                        assert tls.get('allowInsecure',False) is False
                        tls['allowInsecure']=False
                        destination=out['settings']
                        destination=destination['vnext'][0] if 'vnext' in destination else destination['servers'][0] if 'servers' in destination else destination
                        expected_sni='vision.example.test' if name=='Vision' else json.loads(Path('/etc/x-ui/auto-nginx-managed.json').read_text())['domains']['reality'] if name=='Hysteria2' else panel_domain
                        assert (tls.get('serverName') or destination['address'])==expected_sni
                        tls['serverName']=expected_sni
                        ca=Path('/usr/local/share/ca-certificates/pilot-pebble.crt')
                        assert ca.is_file()
                        tls['certificates']=[{'certificateFile':str(ca),'usage':'verify'}]
                        if variant=='untrusted-ca':tls['certificates']=[{'certificateFile':'/root/pilot/fixture.crt','usage':'verify'}]
                        if variant=='wrong-sni':tls['serverName']='wrong.example.test'
                    if variant=='credentials':
                        if name=='REALITY':
                            assert stream['realitySettings']['shortId']!='0011223344556677'
                            stream['realitySettings']['shortId']='0011223344556677'
                        elif name=='Hysteria2':stream['hysteriaSettings']['auth']='invalid-fresh-acceptance-auth'
                        else:
                            dest=out['settings'];dest=dest['vnext'][0] if 'vnext' in dest else dest['servers'][0] if 'servers' in dest else dest
                            user=dest['users'][0] if 'users' in dest else dest;user['id']=str(uuid.uuid4())
                    with socket.socket() as probe:probe.bind(('127.0.0.1',0));socks=probe.getsockname()[1]
                    config['inbounds']=[{'listen':'127.0.0.1','port':socks,'protocol':'socks','settings':{'auth':'noauth'}}]
                    path=directory/(name+'-'+variant+'.json');path.write_text(json.dumps(config))
                    subprocess.run([consumer_binary,'run','-test','-c',path],check=True,capture_output=True,timeout=30)
                    with (directory/(path.stem+'.log')).open('wb') as output:
                        process=subprocess.Popen([consumer_binary,'run','-c',path],stdout=output,stderr=subprocess.STDOUT)
                        try:
                            deadline=time.monotonic()+15
                            while True:
                                assert process.poll() is None,'Xray consumer exited before SOCKS readiness'
                                try:
                                    with socket.create_connection(('127.0.0.1',socks),timeout=0.3):break
                                except OSError:
                                    if time.monotonic()>deadline:raise AssertionError('Xray consumer SOCKS readiness deadline')
                                    time.sleep(0.05)
                            request_path='/'+name+'/'+os.urandom(8).hex();expected=('FRESH-INSTALL-'+request_path).encode()
                            response=subprocess.run(['curl','-q','-fsS','--proxy',f'socks5h://127.0.0.1:{socks}','--noproxy','','--connect-timeout','5','--max-time','8' if negative else '30','http://8.8.8.9:18081'+request_path],capture_output=True,timeout=40)
                            mismatch=(response.returncode==0 or expected in response.stdout) if negative else (response.returncode!=0 or response.stdout!=expected)
                            if mismatch:
                                import shutil
                                evidence=root/'transport-first-failure';evidence.mkdir(mode=0o700,exist_ok=True)
                                (evidence/'expected.bin').write_bytes(expected);(evidence/'received.bin').write_bytes(response.stdout)
                                (evidence/'curl-stderr.private.txt').write_bytes(response.stderr)
                                shutil.copy2(path,evidence/'client.private.json');shutil.copy2(directory/(path.stem+'.log'),evidence/'xray-client.private.log')
                            if negative:assert response.returncode!=0 and expected not in response.stdout,'Wrong transport credentials carried origin traffic'
                            else:assert response.returncode==0 and response.stdout==expected,'Installed transport failed byte-exact origin response'
                            results[name+'_'+variant]=True
                        finally:
                            if process.poll() is None:
                                process.terminate()
                                try:process.wait(timeout=5)
                                except subprocess.TimeoutExpired:process.kill();process.wait()
    except Exception as error:
        (root/'transport-error.private.txt').write_text(type(error).__name__+': '+str(error))
        raise
    finally:
        delete=rule.copy();delete[3]='-D';subprocess.run(delete,check=True)
        (root/'transport-result.json').write_text(json.dumps(results))
    return results

def awg_transfer_context(restore, response, process, binary):
    # curl reports pretransfer after SOCKS negotiation. The origin probe
    # bypasses AWG and executes only after the single transfer has failed.
    metrics = re.search(rb'^CI AWG curl: ([0-9]{1,3}\.[0-9]{6}) ([0-9]{3})$', response.stderr, re.M)
    socks = 'unknown' if not metrics else 'connected' if float(metrics[1]) else 'incomplete'
    status = metrics[2].decode() if metrics else '000'
    owner = client = 'unknown'
    with suppress(OSError, subprocess.SubprocessError):
        children = subprocess.run(['pgrep', '-P', str(process.pid)], capture_output=True, timeout=2)
        if children.returncode in (0, 1):
            client = 'missing'
            for pid in children.stdout.split():
                with suppress(FileNotFoundError):
                    if Path(f'/proc/{int(pid)}/exe').samefile(binary):
                        client = 'running'
                        break
    with suppress(OSError, subprocess.SubprocessError):
        result = subprocess.run(
            ['bash', '-c', 'source "$1"; check_awg_reinstall_owner', 'fixture', ROOT/'x-ui-latest.sh'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5,
        )
        owner = 'ok' if result.returncode == 0 else 'failed'
    origin = 'failed'
    connection = http.client.HTTPConnection('10.0.2.2', 18081, timeout=2)
    with suppress(OSError, http.client.HTTPException):
        connection.request('GET', '/AWG-diagnostic')
        reply = connection.getresponse()
        expected = b'FRESH-INSTALL-/AWG-diagnostic'
        if reply.status == 200 and reply.read(len(expected) + 1) == expected:
            origin = 'ok'
    connection.close()
    print(f'CI AWG context: {restore} socks={socks} http={status} origin={origin} '
          f'owner={owner} client-xray={client}', flush=True)


def amneziawg(restore='standalone'):
    root=ROOT; results={}
    with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro', uri=True) as source:
        rows = source.execute("SELECT port,settings FROM inbounds WHERE protocol='amneziawg' AND enable=1").fetchall()
        assert len(rows) == 1 and rows[0][0] == 8443
        settings = json.loads(rows[0][1])
        assert len(settings['clients']) == 1
        peer, server = settings['clients'][0], settings['server']
        with tempfile.TemporaryDirectory(prefix='installed-awg-consumer-') as temporary:
            temporary = Path(temporary)
            for name in ('db', 'bin', 'logs'):
                (temporary / name).mkdir(mode=0o700)
            target = temporary / 'db/x-ui.db'
            with sqlite3.connect(target) as db:
                source.backup(db)
                db.execute('DELETE FROM inbounds')
                # Only private client state changes; the installed server is untouched.
                obfuscation = {k:v for k,v in server.items() if k not in
                    ('privateKey','publicKey','subnetIp','subnetCidr','primaryDns','secondaryDns')}
                outbound = {**obfuscation, 'secretKey':peer['privateKey'], 'address':peer['allowedIPs'],
                    'peers':[{'publicKey':server['publicKey'],'allowedIPs':['0.0.0.0/0'],
                              'endpoint':'127.0.0.1:8443'}]}
                allocated = set()
                def port():
                    for _ in range(100):
                        with socket.socket() as probe:
                            probe.bind(('127.0.0.1',0))
                            value = probe.getsockname()[1]
                        if value not in allocated:
                            allocated.add(value)
                            return value
                    raise RuntimeError('No distinct client port available')
                socks, panel, sub = port(), port(), port()
                template = {'log':{'loglevel':'warning'}, 'inbounds':[
                    {'listen':'127.0.0.1','port':socks,'protocol':'socks',
                     'settings':{'auth':'noauth','udp':True}}], 'outbounds':[
                    {'tag':'installed-awg','protocol':'amneziawg','settings':outbound}]}
                for key,value in {'webListen':'127.0.0.1','webPort':str(panel),
                                  'subPort':str(sub),'subEnable':'false',
                                  'xrayTemplateConfig':json.dumps(template)}.items():
                    db.execute('DELETE FROM settings WHERE key=?',(key,))
                    db.execute('INSERT INTO settings(key,value) VALUES(?,?)',(key,value))
            binary = next(Path('/usr/local/x-ui/bin').glob('xray-linux-amd64'))
            shutil.copy2(binary, temporary / 'bin' / binary.name)
            rule = ['iptables','-t','nat','-A','OUTPUT','-d','8.8.8.9','-p','tcp',
                    '--dport','18081','-j','DNAT','--to-destination','10.0.2.2:18081']
            subprocess.run(rule,check=True,timeout=10)
            try:
                with (temporary/'client.private.log').open('wb') as log:
                    process = subprocess.Popen(['/usr/local/x-ui/x-ui'], stdout=log,stderr=log,
                        start_new_session=True, env={**os.environ,
                            'XUI_DB_FOLDER':str(temporary/'db'),'XUI_BIN_FOLDER':str(temporary/'bin'),
                            'XUI_LOG_FOLDER':str(temporary/'logs')})
                    try:
                        wait_awg_client(process, temporary/'logs/3xui.log', template['outbounds'][0]['tag'], socks, 20)
                        nonce = '/AWG/'+os.urandom(8).hex()
                        response = subprocess.run(['curl','-q','-fsS','--noproxy','',
                            '--proxy',f'socks5h://127.0.0.1:{socks}','--max-time','30',
                            '--write-out','%{stderr}\nCI AWG curl: %{time_pretransfer} %{http_code}\n',
                            'http://8.8.8.9:18081'+nonce],capture_output=True,timeout=40)
                        expected = ('FRESH-INSTALL-'+nonce).encode()
                        if response.returncode or response.stdout != expected:
                            print(f'CI AWG transfer failure: curl={response.returncode} bytes={len(response.stdout)} '
                                  f'expected={len(expected)} client-alive={int(process.poll() is None)}', flush=True)
                            with suppress(Exception):
                                awg_transfer_context(restore, response, process, temporary/'bin'/binary.name)
                            raise AssertionError('Installed AWG did not transfer byte-exact origin response')
                        results['AWG_payload'] = True
                    finally:
                        try: os.killpg(process.pid,signal.SIGTERM)
                        except ProcessLookupError: pass
                        try: process.wait(timeout=5)
                        except subprocess.TimeoutExpired: pass
                        try: os.killpg(process.pid,signal.SIGKILL)
                        except ProcessLookupError: pass
                        process.wait(timeout=5)
            finally:
                rule[3]='-D'
                subprocess.run(rule,check=True,timeout=10)
    return results

def search_domain_regression():
    assert 'tech0.ru' in run('resolvectl','domain')
    try:
        load('old-security').verify_dns()
    except ValueError as error:
        assert str(error)=='Interface/VPN DNS route overrides global DoT; preserved'
    else:
        raise AssertionError('Old tech0.ru failure did not reproduce')
    load('current-security').verify_dns()
    return {'tech0_old_RED':True,'tech0_current_GREEN':True}


@contextmanager
def certbot_saved_lineage():
    # The guest uses a global server override for issuance. With two accounts,
    # renewal needs to take both the server and the account from the lineage.
    config = Path('/etc/letsencrypt/cli.ini')
    original = config.read_bytes()
    assert original == b'server = https://10.0.2.2:14000/dir\n'
    try:
        config.write_bytes(b'')
        yield
    finally:
        config.write_bytes(original)


def renewal():
    from configobj import ConfigObj
    core_enable(False,names=('reality',))
    certificates = [Path('/etc/letsencrypt/live')/domain/'fullchain.pem' for domain in
                    ('panel.example.test','reality.example.test','vision.example.test')]
    before = [run('openssl','x509','-in',str(cert),'-noout','-serial') for cert in certificates]
    server = 'https://10.0.2.2:14000/dir'
    lineages = set(Path('/etc/letsencrypt/renewal').glob('*.conf'))
    assert {path.stem for path in lineages} == {cert.parent.name for cert in certificates}
    accounts = {}
    for path in lineages:
        params = ConfigObj(str(path), file_error=True)['renewalparams']
        assert params['server'] == server and params['account']
        accounts[path] = params['account']

    with certbot_saved_lineage():
        result = subprocess.run(['certbot','renew','--force-renewal','--non-interactive','--no-random-sleep-on-renew'],
                                capture_output=True,timeout=180)
    (ROOT/'renewal.private.log').write_bytes(result.stdout+result.stderr)
    assert result.returncode == 0, 'Installed Certbot renewal/deploy hooks failed'
    for path, account in accounts.items():
        params = ConfigObj(str(path), file_error=True)['renewalparams']
        assert params['server'] == server and params['account'] == account
    after = [run('openssl','x509','-in',str(cert),'-noout','-serial') for cert in certificates]
    assert all(a != b for a,b in zip(before,after)), 'Renewal did not replace every managed certificate'
    assert core_flags()==dict(reality=False,hysteria2=True,xhttp=True)
    http3_cover()
    core_enable(True,names=('reality',))
    return {'three_real_renewals':True,'REALITY_OFF_Hysteria2_ON_preserved':True, **installed()}


def full_installation():
    state=json.loads(Path('/etc/x-ui/auto-nginx-managed.json').read_text())
    assert state['format']==1 and re.fullmatch('[0-9a-f]{40}',state['source_ref'])
    assert state['features']==dict(adguard=True,vision=True,amneziawg=True,xhttp_cdn=True)
    assert set(state['inbound_roles'])=={'reality','ws','xhttp','grpc','hysteria2','vision','amneziawg','xhttp_cdn'}
    return state


def manager_backup():
    """Actual Bash menu on a TTY, actual installed Backup, private raw output."""
    import pty, select
    full_installation()
    agh=adguard_state({'domain':'backup-persist-'+os.urandom(6).hex()+'.example.test','answer':'203.0.113.7'})
    (ROOT/'backup-adguard.private.json').write_text(json.dumps(agh))
    before={unit:run('systemctl','is-active',unit) for unit in ('x-ui','nginx','AdGuardHome','certbot.timer')}
    existing=set(Path('/var/backups/x-ui').glob('*.tar.gz'))
    master,slave=pty.openpty()
    proc=subprocess.Popen(['bash',str(ROOT/'x-ui-latest.sh')],stdin=slave,stdout=slave,stderr=slave,
                          env={**os.environ,**json.loads((ROOT/'environment.json').read_text()),
                               'TERM':'dumb','NO_COLOR':'1'})
    os.close(slave); output=bytearray();deadline=time.monotonic()+120
    os.write(master,b'1\n6\n3\n1\n2\n0\n0\n')
    try:
        while time.monotonic()<deadline:
            if select.select([master],[],[],.2)[0]:
                try:part=os.read(master,65536)
                except OSError:break
                if not part:break
                output.extend(part)
            if proc.poll() is not None:break
        proc.wait(timeout=2)
        assert proc.returncode==0,'Backup menu failed (private output retained in guest)'
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
        os.close(master)
        (ROOT/'manager-backup.private.log').write_bytes(output)
    text=output.decode(errors='replace')
    assert text.count('BACKUPS')>=2 and 'FAILED' not in text
    created=set(Path('/var/backups/x-ui').glob('*.tar.gz'))-existing
    assert len(created)==1
    archive=next(iter(created));assert archive.is_file() and archive.stat().st_mode&0o777==0o600
    assert 'BACKUP CREATED' in text and archive.name in text and re.search(r'(KiB|MiB|GiB)',text)
    assert text.count('[1] Installation')==3, 'Details did not return to menu or Create/List escaped their submenu'
    identity=json.loads(Path('/etc/x-ui/initial-client.json').read_text())['identity']
    assert re.search(r'^    Active:\s+1\r?$', text, re.M), 'Details did not count the live x-ui subscription'
    assert identity['subId'] not in text, 'Details printed a private subscription identifier'
    metadata=json.loads(Path('/opt/AdGuardHome/managed.json').read_text())
    assert ('https://'+metadata['domain']+'/'+metadata['doh_path']) in text, 'Details did not show live AGH DoH'
    inspected=json.loads(run('bash','/usr/local/bin/x-ui-backup','inspect',str(archive)))
    assert inspected['format_version']==3 and inspected['adguard_home'] is True
    for unit,value in before.items():assert run('systemctl','is-active',unit)==value
    assert adguard_state()==agh,'Backup changed AGH upstream/rewrite settings'
    # The next consumer phase verifies that the resumed official Xray still transfers data.
    return {'actual_menu_backup_and_list':True,'service_states_preserved':True,'managed_state':True,
            'details_live_subscription_count_and_private_ids':True,
            'AGH_upstreams_and_nonempty_rewrite_preserved':True}


def manager_tty(answers, log, timeout, *, term='dumb', color=False):
    import pty, select
    env = {**os.environ, **json.loads((ROOT/'environment.json').read_text()), 'TERM': term}
    if color:
        env.pop('NO_COLOR', None)
    else:
        env['NO_COLOR'] = '1'
    master, slave = pty.openpty()
    output = bytearray()
    process = subprocess.Popen(['bash', str(ROOT/'x-ui-latest.sh')], stdin=slave, stdout=slave, stderr=slave, env=env)
    os.close(slave)
    deadline = time.monotonic()+timeout
    try:
        os.write(master, answers)
        while time.monotonic() < deadline:
            if select.select([master], [], [], .2)[0]:
                try:
                    part = os.read(master, 65536)
                except OSError:
                    break
                if not part:
                    break
                output.extend(part)
            if process.poll() is not None:
                break
        process.wait(timeout=2)
        assert process.returncode == 0, 'Manager operation failed; private output retained in guest'
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        os.close(master)
        log.write_bytes(output)
    return output


@contextmanager
def domain_operation_log(log):
    log.unlink(missing_ok=True)
    try:
        yield
    except Exception:
        with suppress(OSError):
            if log.is_file():
                print('CI Change Domains failure log: '+log.name, file=sys.stderr, flush=True)
        raise


def change_domains(single=False, panel_target='panel-next.example.test'):
    """Same installed VM: actual menu, Backup, Pebble, SQL and real consumers."""
    protected=('/etc/nginx/sites-available/vision.conf','/etc/nginx/sites-available/vision-acme.conf',
               '/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision',
               '/etc/letsencrypt/live/vision.example.test/fullchain.pem','/etc/letsencrypt/live/vision.example.test/privkey.pem',
               '/etc/letsencrypt/live/panel.example.test/fullchain.pem','/etc/letsencrypt/live/panel.example.test/privkey.pem',
               '/etc/letsencrypt/live/reality.example.test/fullchain.pem','/etc/letsencrypt/live/reality.example.test/privkey.pem',
               '/etc/ssh/sshd_config','/etc/ufw/user.rules','/etc/ufw/user6.rules','/etc/x-ui/initial-client.json',
               '/usr/local/x-ui/x-ui','/usr/bin/x-ui')
    protected += ('/etc/x-ui/cover-sites.json',) + tuple(str(path) for role in ('panel','reality','vision')
        for path in (Path('/var/www/html')/('cover-'+role)).rglob('*') if path.is_file())
    protected += tuple(map(str,Path('/etc/nginx/snippets').glob('xui-cover-*.conf')))
    def hashes():return {name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in protected}
    def database():
        with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro',uri=True) as db:
            db.row_factory=sqlite3.Row
            return {table:[dict(row) for row in db.execute('SELECT * FROM '+table+' ORDER BY rowid')]
                    for table in ('users','clients','client_inbounds','inbounds','hosts','settings')}
    original_hashes=hashes();agh=adguard_state();result={}
    agh_metadata=Path('/opt/AdGuardHome/managed.json')
    agh_snippet=Path('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf')
    original_metadata=json.loads(agh_metadata.read_text())
    original_snippet=hashlib.sha256(agh_snippet.read_bytes()).hexdigest()
    (ROOT/'before-domains-files.json').write_text(json.dumps(dict(files=original_hashes,adguard=agh,
                                    agh_metadata=original_metadata,agh_snippet=original_snippet)))
    panel,reality='panel.example.test','reality.example.test'
    core_enable(False)
    before=database()
    operations = (('1',panel_target,reality),
                  ('2',panel_target,'reality-next.example.test'),
                  ('3','panel-final.example.test','reality-final.example.test'))
    for choice,new_panel,new_reality in (operations[:1] if single else operations):
        marker=json.loads(Path('/etc/x-ui/auto-nginx-managed.json').read_text());roles=marker['inbound_roles']
        cdn = marker['xhttp_cdn']
        host = cdn['host']
        before_hosts = {row['id']: row for row in before['hosts']}
        assert before_hosts[host['id']] == host, 'Initial CDN Host differs from the manifest'
        assert host['inbound_id'] == roles['xhttp_cdn']
        assert next(row['enable'] for row in before['inbounds'] if row['id'] == host['inbound_id']) == 0
        assert host['address'] == host['sni'] == panel
        names = json.loads(host['snis']) if host.get('snis') not in (None, '') else []
        # Only the single-switch historical scenarios may start without an SNI list.
        assert names == [panel] or (single and names == []), 'Unexpected initial CDN Host SNI list'
        old_certificates={name:hashlib.sha256((Path('/etc/letsencrypt/live')/name/'fullchain.pem').read_bytes()).hexdigest() for name in (panel,reality)}
        original=set(Path('/var/backups/x-ui').glob('*.tar.gz'))
        language='1' if choice=='1' else '2'
        answers=language+'\n2\n'+choice+'\n'+(new_panel+'\n' if choice in ('1','3') else '')+(new_reality+'\n' if choice in ('2','3') else '')+'YES\n0\n'
        log = ROOT/('domains-'+choice+'.private.log')
        with domain_operation_log(log):
            output = manager_tty(answers.encode(), log, timeout=360)
            assert b'ROLLBACK_UNVERIFIED' not in output and b'SUCCESS: Panel=' in output
        created=set(Path('/var/backups/x-ui').glob('*.tar.gz'))-original
        assert len(created)==1 and json.loads(run('bash','/usr/local/bin/x-ui-backup','inspect',str(next(iter(created)))))['format_version']==3
        if choice=='1':(ROOT/'before-domains-archive').write_text(str(next(iter(created))))
        for name,value in old_certificates.items():assert hashlib.sha256((Path('/etc/letsencrypt/live')/name/'fullchain.pem').read_bytes()).hexdigest()==value
        after=database()
        for table in before:assert len(before[table])==len(after[table]),'SQLite row identities changed'
        for table in ('users','clients','client_inbounds'):assert before[table]==after[table],'Client/authentication identity changed'
        old_settings={r['key']:r['value'] for r in before['settings']};new_settings={r['key']:r['value'] for r in after['settings']}
        allowed={'webCertFile','webKeyFile','subCertFile','subKeyFile','subURI','subJsonURI','webDomain','subDomain'} if new_panel!=panel else set()
        for key,value in old_settings.items():
            if key=='trafficResetsRunAt':
                check_reset_time(value,new_settings[key])
            elif key not in allowed:assert new_settings[key]==value,'Unrelated panel setting changed'
        after_hosts = {row['id']: row for row in after['hosts']}
        assert before_hosts.keys() == after_hosts.keys(), 'Host IDs changed'
        for hid, previous in before_hosts.items():
            expected = previous.copy()
            current = after_hosts[hid].copy()
            if hid == host['id'] and new_panel != panel:
                expected.update(address=new_panel, sni=new_panel)
                if names:
                    expected['snis'] = [new_panel]
                    current['snis'] = json.loads(current['snis'])
            elif previous['inbound_id'] == roles['hysteria2']:
                expected['address'] = new_reality
            elif previous['inbound_id'] in (roles['reality'], roles['ws'], roles['grpc'], roles['xhttp']):
                expected['address'] = new_panel
            assert current == expected, 'Unexpected Host address or metadata change'
        changed_roles = set()
        if new_panel != panel:
            changed_roles.update(('ws','grpc','amneziawg'))
        if new_reality != reality:
            changed_roles.update(('reality','hysteria2'))
        changed_inbounds = {roles[role] for role in changed_roles if role in roles}
        for previous,current in zip(before['inbounds'],after['inbounds']):
            for key in previous:
                if key in ('up','down'):
                    assert current[key]>=previous[key],'Traffic counters decreased'
                elif key=='stream_settings':
                    old_stream=json.loads(previous[key] or '{}');new_stream=json.loads(current[key] or '{}')
                    if previous['id']==roles['reality']:
                        assert new_stream['realitySettings']['serverNames']==[new_reality]
                        old_stream['realitySettings'].pop('serverNames');new_stream['realitySettings'].pop('serverNames')
                    elif previous['id']==roles['ws']:
                        assert new_stream['wsSettings']['host']==new_panel
                        old_stream['wsSettings'].pop('host');new_stream['wsSettings'].pop('host')
                    elif previous['id']==roles['grpc']:
                        assert new_stream['grpcSettings']['authority']==new_panel
                        old_stream['grpcSettings'].pop('authority');new_stream['grpcSettings'].pop('authority')
                    elif previous['id']==roles['hysteria2']:
                        assert new_stream['tlsSettings']['serverName']==new_reality
                        for item in new_stream['tlsSettings']['certificates']:
                            assert item['certificateFile']=='/etc/letsencrypt/live/'+new_reality+'/fullchain.pem'
                            assert item['keyFile']=='/etc/letsencrypt/live/'+new_reality+'/privkey.pem'
                        for stream in (old_stream,new_stream):
                            stream['tlsSettings'].pop('serverName')
                            for item in stream['tlsSettings']['certificates']:
                                item.pop('certificateFile');item.pop('keyFile')
                    assert old_stream==new_stream,'Unrelated transport or private key settings changed'
                elif key=='snapshot_revision' and previous['id'] in changed_inbounds:
                    assert current[key] and current[key]!=previous[key], 'Changed inbound revision was not renewed'
                elif key=='share_addr' and previous['id']==roles['amneziawg']:
                    assert current[key]==new_panel
                else:assert previous[key]==current[key],'Unexpected inbound field change: '+key
        marker=json.loads(Path('/etc/x-ui/auto-nginx-managed.json').read_text())
        assert marker['domains']==dict(panel=new_panel,reality=new_reality,vision='vision.example.test')
        assert marker['xhttp_cdn'] == dict(cdn, host=after_hosts[host['id']]), 'CDN snapshot differs from SQLite'
        assert marker['inbound_roles']==roles and not Path('/var/lib/3x-ui-auto-nginx/change-domains/journal.json').exists()
        assert hashes()==original_hashes and adguard_state()==agh,'Vision, binaries, SSH/firewall or AGH state changed'
        assert json.loads(agh_metadata.read_text())==dict(original_metadata,domain=new_panel)
        assert hashlib.sha256(agh_snippet.read_bytes()).hexdigest()==original_snippet
        cover_sites(marker['domains'])
        cover_rate_limits(marker['domains'])
        if choice=='1':core_enable(True,panel_domain=new_panel)
        transports(panel_domain=new_panel,positive_only=True)
        panel,reality=new_panel,new_reality;before=database();result['domains_'+choice]=True
    return {**result,'full_Backup_before_each_switch':True,'client_Host_Vision_AGH_preservation':True,
            'real_Pebble_and_native_services':True,'post_switch_real_consumers':True}


def native_agh_update():
    try:
        return _native_agh_update()
    except Exception:
        with suppress(Exception):
            for line in agh_listener_diagnostics('/opt/AdGuardHome/managed.json'):
                print('CI service: '+line, file=sys.stderr, flush=True)
        raise


def _native_agh_update():
    """Same real systemd guest: historical AGH, enablement, upstream update, v3."""
    import hashlib, shlex, tarfile
    env={**os.environ,**json.loads((ROOT/'environment.json').read_text())}
    os.environ.update(env)
    directory=ROOT/'agh-update-acceptance';directory.mkdir(mode=0o700)
    agh=Path('/opt/AdGuardHome');metadata=agh/'managed.json'
    expected_updated=hashlib.sha256((agh/'AdGuardHome').read_bytes()).digest()
    original_user_state=adguard_state()
    def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    protected=['/usr/local/x-ui/x-ui','/usr/bin/x-ui','/usr/sbin/nginx','/usr/bin/certbot']
    # Native setEnable/restart regenerates this startup snapshot; component
    # executables and all other bin assets must remain byte-identical.
    protected += [str(p) for p in Path('/usr/local/x-ui/bin').glob('*') if p.is_file() and p.name!='config.json']
    unchanged={path:digest(path) for path in protected}
    def download(url,target,sha):
        subprocess.run(['curl','-fLsS','--connect-timeout','15','--max-time','180',url,'-o',str(target)],
                       check=True,capture_output=True,env=env,timeout=190)
        assert digest(target)==sha,'Acceptance download checksum mismatch'
    def private_command(name,args,input=None,timeout=180):
        with (directory/(name+'.private.log')).open('wb') as log:
            try:
                result=subprocess.run(args,input=input,stdout=log,stderr=subprocess.STDOUT,env=env,timeout=timeout)
            except subprocess.TimeoutExpired:
                with suppress(OSError):
                    print(f'CI AGH operation failure: {name} timeout', flush=True)
                raise
        if result.returncode:
            print(f'CI AGH operation failure: {name} {result.returncode}', flush=True)
        assert result.returncode==0,'AGH acceptance operation failed: '+name
    download('https://github.com/AdguardTeam/AdGuardHome/releases/download/v0.107.79/AdGuardHome_linux_amd64.tar.gz',
             directory/'legacy.tar.gz','c48f4a43000665484c5ec28177de11a004759b620dae8f77b2aabefc9ef3687f')
    old_ref='994414f54322712ba30fc03af21bee0a2c2c4f5f'  # published v2.4.0
    for name,path,sha in (
        ('assets/adguard/managed.sh','/usr/local/lib/3x-ui-pro/managed-adguard.sh','7180bab258be58f9d670c786268ef21d63369d9cb8fefa9dea18ba962a10916e'),
        ('assets/backup/x-ui-backup.sh','/usr/local/bin/x-ui-backup','4ddb3fe8b08ac43648181a7fa3ca5595099a67fadb4dc07cdc03e8ce0bef8fa5')):
        download('https://raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/'+old_ref+'/'+name,
                 directory/Path(path).name,sha)
    run('systemctl','stop','AdGuardHome')
    with tarfile.open(directory/'legacy.tar.gz') as archive:
        for name in ('AdGuardHome','AdGuardHome.sig'):
            (agh/name).write_bytes(archive.extractfile('./AdGuardHome/'+name).read())
    (agh/'AdGuardHome').chmod(0o755)
    # Build the historical fixture from the existing initial schema-34 template.
    # v1.0.1 writes schema 35, which the official .79 cannot read. This is
    # fixture preparation, not a downgrade/migration of an installed server.
    from string import Template
    yaml = (agh/'AdGuardHome.yaml').read_text()
    password_hash = re.search(r"(?m)^ +password: ['\"]?(\$2[aby]\$12\$[./A-Za-z0-9]{53})['\"]?\s*$", yaml)[1]
    template = re.search(r'<<EOFAGH\n(.*?)\nEOFAGH',
                         (ROOT/'x-ui-latest.sh').read_text(), re.S)[1]
    ports = json.loads(metadata.read_text())
    fixture_config=Template(template).substitute(
        AGH_WEB_PORT=ports['web_port'], AGH_DNS_PORT=ports['dns_port'], hash=password_hash)+'\n'
    fixture_config=re.sub(r'  upstream_dns:\n.*?(?=  trusted_proxies:)',
        ''.join('  '+key+': '+json.dumps(value)+'\n' for key,value in original_user_state['upstreams'].items()),
        fixture_config, flags=re.S)
    fixture_config=fixture_config.replace('filtering:\n',
        'filtering:\n  rewrites: '+json.dumps(original_user_state['rewrites'])+'\n')
    (agh/'AdGuardHome.yaml').write_text(fixture_config)
    assert digest(agh/'AdGuardHome')=='7e247573e63ce771a5925d16ca4ca9344e6e888673244289dc302f0fdfdfbf4e'
    (agh/'AdGuardHome-public.gpg').unlink()
    state=json.loads(metadata.read_text());state['version']='v0.107.79';state.pop('updates_enabled',None)
    state.pop('doh_path')
    metadata.write_text(json.dumps(state)+'\n')
    snippet=run('bash','-c','source "$1"; AGH_PATH=$2 AGH_WEB_PORT=$3 agh_snippet',
                'historical',str(directory/'managed-adguard.sh'),state['path'],str(state['web_port']))
    Path('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf').write_text(snippet)
    run('nginx','-t');run('systemctl','reload','nginx')
    unit=Path('/etc/systemd/system/AdGuardHome.service')
    lines=unit.read_text().splitlines(keepends=True)
    for index,line in enumerate(lines):
        if line.startswith('ExecStart='):
            args=shlex.split(line.split('=',1)[1]);args.append('--no-check-update')
            lines[index]='ExecStart='+shlex.join(args)+'\n'
    unit.write_text(''.join(lines))
    for path,mode in (('/usr/local/lib/3x-ui-pro/managed-adguard.sh',0o600),('/usr/local/bin/x-ui-backup',0o755)):
        Path(path).write_bytes((directory/Path(path).name).read_bytes());Path(path).chmod(mode)
    run('systemctl','daemon-reload');run('systemctl','start','AdGuardHome');installed()
    user_state=adguard_state()
    assert user_state==original_user_state
    # A genuine old-helper Backup/Restore and Change Domains precede enablement.
    # Restore preserves later certificates as foreign state but restores the
    # old ownership manifest. Each independent scenario needs a fresh target;
    # do not bypass the production refusal of an unowned existing lineage.
    change_domains(single=True,panel_target='panel-legacy.example.test')
    historical_archive=Path((ROOT/'before-domains-archive').read_text())
    historical_digest=digest(historical_archive)
    restore_before_domains('historical-agh')
    enabled_before=run('systemctl','is-enabled','AdGuardHome')
    run('systemctl','stop','AdGuardHome')
    private_command('enable-stopped',['bash',str(ROOT/'x-ui-latest.sh'),'--enable-agh-updates'])
    inactive=subprocess.run(['systemctl','is-active','AdGuardHome'],capture_output=True,text=True)
    assert inactive.stdout.strip()=='inactive' and inactive.returncode==3
    assert run('systemctl','is-enabled','AdGuardHome')==enabled_before
    run('systemctl','start','AdGuardHome');installed()
    for name in ('enable-first','enable-repeat'):
        private_command(name,['bash',str(ROOT/'x-ui-latest.sh'),'--enable-agh-updates'])
        assert run(str(agh/'AdGuardHome'),'--version')=='AdGuard Home, version v0.107.79\n'
        assert json.loads(metadata.read_text())['version']=='v0.107.79'
        assert json.loads(metadata.read_text())['updates_enabled'] is True
        assert '--no-check-update' not in unit.read_text()
        assert adguard_state()==user_state
    change_domains(single=True,panel_target='panel-enabled.example.test');restore_before_domains('enabled-agh')
    # Restore an archive created before enablement with the current trusted tool.
    private_command('restore-historical',['bash','-c','source "$1"; backup_action restore','fixture',str(ROOT/'x-ui-latest.sh')],
                    input=(str(historical_archive)+'\nn\nn\nYES\n').encode(),timeout=480)
    assert digest(historical_archive)==historical_digest
    assert json.loads(metadata.read_text()).get('updates_enabled',False) is False
    assert '--no-check-update' in unit.read_text() and adguard_state()==user_state
    restored_core_flags=core_flags()
    assert restored_core_flags==dict(reality=False,hysteria2=False,xhttp=False)
    private_command('enable-after-restore',['bash',str(ROOT/'x-ui-latest.sh'),'--enable-agh-updates'])
    # The actual API is reached only through the managed nginx admin prefix.
    state=json.loads(metadata.read_text())
    log=re.sub(r'\x1b\[[0-9;]*m','',(ROOT/'installer.raw.log').read_text())
    password=re.search(r'^ +Login: +admin\n +Password: +(\S+)$',log,re.M)[1]
    headers={'Authorization':'Basic '+base64.b64encode(('admin:'+password).encode()).decode(),'Content-Type':'application/json'}
    def request(path,body=None):
        req=urllib.request.Request('https://panel.example.test/'+state['path']+'/control/'+path,
            data=json.dumps(body).encode() if body is not None else None,headers=headers)
        with urllib.request.urlopen(req,timeout=120) as response:
            assert response.status==200
            data=response.read()
        if path=='update':
            assert data==b'OK\n'
            return None
        return json.loads(data) if data else None
    version=request('version.json',{'recheck_now':True})
    assert version['new_version']=='v1.0.1' and version['can_autoupdate'] is True
    pid=int(run('systemctl','show','AdGuardHome','-p','MainPID','--value'))
    request('update',{})
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        try: image=Path('/proc',str(pid),'exe').read_bytes()
        except FileNotFoundError:
            assert Path('/proc',str(pid)).exists(),'Native updater process disappeared'
            image=b''  # The exe link can be absent during the exec transition.
        if hashlib.sha256(image).digest()==expected_updated: break
        time.sleep(.05)
    else: raise AssertionError('Native AGH updater did not exec official 1.0.1')
    private_command('signed-updated-health',['bash','-c',
        'source /usr/local/lib/3x-ui-pro/managed-adguard.sh; '
        'agh_config && agh_unit || exit 1; '
        # The new executable can already be visible before AGH binds DNS.
        'deadline=$((SECONDS + 15)); until agh_listeners 2>/dev/null; do '
        '(( SECONDS < deadline )) || { echo "Updated AGH listeners not ready"; exit 1; }; '
        'sleep 0.1; done; agh_health && agh_dns_probe'])
    assert int(run('systemctl','show','AdGuardHome','-p','MainPID','--value'))==pid
    # This archive deliberately contains disabled core inbounds. AGH's signed
    # health gate above checks its real listeners/DNS/DoH; preserve Disable
    # here. The final Restore consumer phase explicitly enables core roles and
    # performs the unchanged strict installed() check.
    assert core_flags()==restored_core_flags
    assert request('status')['version']=='v1.0.1' and adguard_state()==user_state
    negative=directory/'signed-negative';negative.mkdir(mode=0o700)
    for name in ('AdGuardHome','AdGuardHome.sig','AdGuardHome-public.gpg'):
        shutil.copy2(agh/name,negative/name)
    def verify_negative():
        return subprocess.run(['bash','-c',
            'source /usr/local/lib/3x-ui-pro/managed-adguard.sh; AGH_DIR=$1; agh_verify_binary amd64',
            'fixture',str(negative)],capture_output=True,timeout=30).returncode
    assert verify_negative()==0
    signature=(negative/'AdGuardHome.sig').read_bytes()
    (negative/'AdGuardHome.sig').write_bytes(signature[:-1]+bytes([signature[-1]^1]))
    assert verify_negative()!=0,'Invalid real vendor signature was accepted'
    (negative/'AdGuardHome.sig').write_bytes(signature)
    with (negative/'AdGuardHome').open('ab') as binary: binary.write(b'altered')
    assert verify_negative()!=0,'Altered real executable was accepted'
    change_domains(single=True,panel_target='panel-updated.example.test');restore_before_domains('signed-agh')
    updated_archive=Path((ROOT/'before-domains-archive').read_text())
    assert json.loads(run('bash','/usr/local/bin/x-ui-backup','inspect',str(updated_archive)))['adguard_home'] is True
    with tarfile.open(updated_archive) as saved:
        assert json.load(saved.extractfile('meta.json'))['adguard_version']=='v1.0.1'
    assert {path:digest(path) for path in protected}==unchanged
    return dict(historical_79_Backup_Restore_Change_Domains=True,enablement_idempotent_and_binary_unchanged=True,
                stopped_service_and_autostart_preserved=True,
                historical_archive_restores_disabled_updates=True,native_79_to_101_systemd_exec_and_signed_health=True,
                updated_101_Backup_Restore_Change_Domains=True,unrelated_component_binaries_unchanged=True,
                invalid_real_signature_and_binary_refused_before_execution=True)


def reinstall_identity():
    state=full_installation()
    roles=state['inbound_roles']
    for unit in ('x-ui','nginx','AdGuardHome'):
        run('systemctl','is-active','--quiet',unit)
    client=json.loads(Path('/etc/x-ui/initial-client.json').read_text())['identity']
    with sqlite3.connect('file:/etc/x-ui/x-ui.db?mode=ro',uri=True) as db:
        assert db.execute('PRAGMA quick_check').fetchall()==[('ok',)]
        assert db.execute('SELECT enable FROM inbounds WHERE id=?',(roles['vision'],)).fetchone()==(1,)
        assert db.execute('SELECT enable FROM inbounds WHERE id=?',(roles['xhttp_cdn'],)).fetchone()==(0,)
        assert db.execute('SELECT inbound_id FROM hosts WHERE id=?',
                          (state['xhttp_cdn']['host']['id'],)).fetchone()==(roles['xhttp_cdn'],)
        users=db.execute('SELECT username,password FROM users ORDER BY id').fetchall()
        clients=db.execute("SELECT DISTINCT sub_id FROM clients WHERE sub_id<>''").fetchall()
        assert users and clients==[(client['subId'],)] and client['subId']
    return dict(source_ref=state['source_ref'], users=hashlib.sha256(json.dumps(users).encode()).hexdigest(),
                client=hashlib.sha256(client['subId'].encode()).hexdigest())


def reinstall_files(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
            for role in ('panel','reality','vision') for p in (root/('cover-'+role)).rglob('*') if p.is_file()}


def prepare_reinstall():
    # native_agh_update just exercised the restored stack with real consumers.
    previous=reinstall_identity()
    agh=adguard_state()
    assert agh['rewrites']
    def service_state():
        return {unit:run('systemctl','show','-p','ActiveState','-p','UnitFileState',unit)
                for unit in ('x-ui','AdGuardHome','certbot.timer','nginx','mtr-backend')}
    services=service_state()
    invocation=run('systemctl','show','-p','InvocationID','--value','AdGuardHome').strip()
    assert invocation
    web=Path('/var/www/html')
    selection=Path('/etc/x-ui/cover-sites.json')
    data=json.loads(selection.read_text())
    assert set(data)=={'panel','reality','vision'}
    for role, item in data.items():
        del item['render_seed'], item['render_date']
        (web/('cover-'+role)/'operator.txt').write_bytes(os.urandom(32))
    selection.write_text(json.dumps(data)+'\n')
    run('ufw','allow','from','192.0.2.43','to','any','port','65432','proto','tcp','comment','pilot-operator')
    rule,=[line for line in run('ufw','show','added').splitlines() if 'pilot-operator' in line]
    result=subprocess.run(['bash','/usr/local/bin/x-ui-backup','backup','--json'],
                          cwd='/',capture_output=True,timeout=150)
    if result.returncode:
        error=result.stderr.decode(errors='replace')
        for label in backup_failure_labels(error):
            print('CI Backup failure: '+label,flush=True)
        for unit in ('x-ui','AdGuardHome'):
            if run('systemctl','show',unit,'-p','Result','--value').strip()=='start-limit-hit':
                print('CI Backup failure: '+unit+'-start-limit',flush=True)
        result.check_returncode()
    archive=Path(json.loads(result.stdout)['archive'])
    assert archive.parent==Path('/var/backups/x-ui') and stat.S_IMODE(archive.stat().st_mode)==0o600
    meta=json.loads(run('bash','/usr/local/bin/x-ui-backup','inspect',str(archive)))
    assert meta['format_version']==3 and meta['adguard_home'] is True
    assert archive.stat().st_uid==0 and not (archive.parent/'.restore-pending').exists()
    assert not list(archive.parent.glob('*.partial'))
    assert service_state()==services and reinstall_identity()==previous
    assert run('systemctl','show','-p','InvocationID','--value','AdGuardHome').strip()!=invocation
    assert adguard_state()==agh
    previous.update(archive=str(archive),digest=hashlib.sha256(archive.read_bytes()).hexdigest(),
                    sites=reinstall_files(web),selection=hashlib.sha256(selection.read_bytes()).hexdigest(),
                    saved=[p.name for p in web.parent.glob('.xui-cover-saved-*')],rule=rule)
    (ROOT/'pre-reinstall.private.json').write_text(json.dumps(previous))
    return dict(live_stack=True,legacy_sites=True,backup_v3=True,operator_rule=True,
                agh_api_after_restore_directory_removal_and_backup=True)


def verify_reinstall():
    old=json.loads((ROOT/'pre-reinstall.private.json').read_text())
    new=reinstall_identity()
    assert old['source_ref']==new['source_ref']
    assert old['users']!=new['users'] and old['client']!=new['client']
    web=Path('/var/www/html')
    saved,=[p for p in web.parent.glob('.xui-cover-saved-*') if p.name not in old['saved']]
    assert saved.stat().st_uid==0 and stat.S_IMODE(saved.stat().st_mode)==0o700
    assert hashlib.sha256((saved/'cover-sites.json').read_bytes()).hexdigest()==old['selection']
    assert reinstall_files(saved)==old['sites']
    assert not list(web.glob('cover-*/operator.txt'))
    archive=Path(old['archive'])
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==old['digest']
    assert json.loads(run('bash','/usr/local/bin/x-ui-backup','inspect',str(archive)))['format_version']==3
    assert old['rule'] in run('ufw','show','added').splitlines()
    assert run('ufw','status').startswith('Status: active')
    menu=manager_tty(b'1\n3\n2\n0\n0\n',ROOT/'reinstall-menu.private.log',90)
    assert archive.name.encode() in menu and b'FAILED' not in menu
    checks=installed(reinstalled=True)
    checks.update(transports(positive_only=True))
    checks.update(new_database_and_client=True,old_sites_saved=True,backup_and_manager=True,
                  operator_rule=True,vision_active_cdn_disabled=True)
    return checks


def restore_before_domains(awg_restore='before-domains'):
    """Restore the real pre-switch archive on the same installed, switched VM."""
    import hashlib,tarfile
    archive=Path((ROOT/'before-domains-archive').read_text())
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    source=Path(tempfile.mkdtemp(prefix='before-domains-sqlite-',dir=ROOT))
    with tarfile.open(archive) as saved:
        assert not any('3x-ui-conntrack' in name for name in saved.getnames())
        for suffix in ('','-wal','-shm'):
            try:member=saved.extractfile('files/etc/x-ui/x-ui.db'+suffix)
            except KeyError:
                assert suffix,'Archive SQLite is missing'
                continue
            assert member is not None
            target=source/('x-ui.db'+suffix);target.write_bytes(member.read());target.chmod(0o600)
        manifest=saved.extractfile('files/etc/x-ui/auto-nginx-managed.json').read()
    def database(path):
        with sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True) as db:
            db.row_factory=sqlite3.Row
            names={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            rows = {table:[dict(row) for row in db.execute('SELECT * FROM '+table+' ORDER BY rowid')]
                    for table in ('users','clients','client_inbounds','inbounds','hosts','settings','client_traffics') if table in names}
            triggers = [tuple(row) for row in db.execute(
                "SELECT name,sql FROM sqlite_schema WHERE type='trigger' ORDER BY name"
            )]
            return rows, triggers
    expected,triggers=database(source/'x-ui.db')
    assert {'snapshot_revision_inbounds_insert','snapshot_revision_inbounds_update',
            'snapshot_revision_clients_insert','snapshot_revision_clients_update'} <= {name for name,_ in triggers}
    def mtr_packages():
        assert run('dpkg-query','-W','-f=${Status}','mtr-tiny')=='install ok installed'
        heavy=subprocess.run(['dpkg-query','-W','-f=${Status}','mtr'],capture_output=True,text=True)
        assert heavy.stdout!='install ok installed','Heavy mtr replaced mtr-tiny'
        assert all(shutil.which(name) for name in ('mtr','mtr-packet'))
    mtr_packages()
    env={**os.environ,**json.loads((ROOT/'environment.json').read_text())}
    log=ROOT/'restore-before-domains.private.log'
    run('sysctl', '-q', '-w', 'net.netfilter.nf_conntrack_max=7680')
    launch=Path(tempfile.mkdtemp(prefix='restore-launch-',dir=ROOT))
    started = int(time.time())
    with log.open('wb',buffering=0) as output:
        result=subprocess.run(['bash','-c','source "$1"; backup_action restore','fixture',str(ROOT/'x-ui-latest.sh')],
                              input=(str(archive)+'\nn\nn\nYES\n').encode(),stdout=output,stderr=subprocess.STDOUT,
                              cwd=launch,env=env,timeout=480)
        os.fsync(output.fileno())
    if result.returncode:
        print('CI Pre-Change Domains Restore failed', flush=True)
        with suppress(OSError, subprocess.TimeoutExpired):
            events = subprocess.run(
                ['journalctl', '--since', f'@{started}', '-u', 'x-ui', '-u', 'certbot.service',
                 '-o', 'json', '--no-pager', '-n', '200'],
                capture_output=True, timeout=10,
            )
            for event, milliseconds in panel_restore_events(events.stdout):
                print(f'CI Restore service event: {event} {milliseconds}', flush=True)
    assert result.returncode==0,'Pre-Change Domains Restore failed; private log retained'
    assert 'Restore: SUCCESS' in log.read_text() and 'Overall: SUCCESS' in log.read_text()
    launch.rmdir()
    assert run('systemctl','show','-p','WorkingDirectory','--value','AdGuardHome').strip()=='/opt/AdGuardHome'
    assert not (archive.parent/'.restore-pending').exists()
    assert int(run('sysctl', '-n', 'net.netfilter.nf_conntrack_max')) >= 131072
    actual,restored_triggers=database('/etc/x-ui/x-ui.db')
    assert restored_triggers==triggers
    assert actual.keys()==expected.keys()
    for table,rows in expected.items():
        assert len(actual[table])==len(rows),'Restored row count changed: '+table
        for previous,current in zip(rows,actual[table]):
            for key,value in previous.items():
                if table in ('inbounds','client_traffics') and key in ('up','down'):
                    assert current[key]>=value,'Archived traffic counters decreased'
                elif table=='settings' and key=='value' and previous['key']==current['key']=='trafficResetsRunAt':
                    check_reset_time(value,current[key])
                else:assert current[key]==value,'Restored SQLite field changed: '+table+'.'+key
    assert Path('/etc/x-ui/auto-nginx-managed.json').read_bytes()==manifest
    evidence=json.loads((ROOT/'before-domains-files.json').read_text())
    assert all(hashlib.sha256(Path(name).read_bytes()).hexdigest()==value for name,value in evidence['files'].items())
    assert adguard_state()==evidence['adguard']
    assert json.loads(Path('/opt/AdGuardHome/managed.json').read_text())==evidence['agh_metadata']
    assert hashlib.sha256(Path('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf').read_bytes()).hexdigest()==evidence['agh_snippet']
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==digest
    assert core_flags()==dict(reality=False,hysteria2=False,xhttp=False)
    core_enable(True)
    mtr_packages();installed();transports(positive_only=True);amneziawg(awg_restore)
    return dict(original_Backup_restored_after_Both=True,original_SQLite_clients_keys_Vision_AGH=True,
                native_services_and_consumers=True,mtr_tiny_preserved=True,source_archive_unchanged=True)
