"""Invoke the unmodified production main() in a clean disposable systemd guest."""
import hashlib
import sqlite3
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.request

from diagnostics import INSTALL_UNITS, vision_failure, api_restart_probe, early_install_flags

ROOT = Path('/root/pilot')


def require_active(unit):
    try:
        subprocess.run(['systemctl', 'is-active', '--quiet', unit], check=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        print(f'CI service: is-active check failed for {unit}', file=sys.stderr, flush=True)
        raise


def mtr_api():
    unit = Path('/etc/systemd/system/mtr-backend.service').read_text()
    owner = subprocess.check_output(
        ['systemctl', 'show', 'mtr-backend', '-p', 'User', '--value'], text=True).strip()
    assert owner == 'mtr-backend'
    port = int(re.search(r'--port ([0-9]+)', unit)[1])
    # A global-looking diagnostic destination entirely inside this disposable VM.
    subprocess.run(['ip', 'addr', 'add', '8.8.8.9/32', 'dev', 'lo'], check=True, timeout=10)
    try:
        request = urllib.request.Request(f'http://127.0.0.1:{port}/api/mtr',
            data=b'{"count":1}', headers={'Content-Type': 'application/json',
                                        'X-Real-IP': '8.8.8.9'})
        with urllib.request.urlopen(request, timeout=45) as response:
            data = json.load(response)
            assert response.status == 200
        assert data['success'] and data['target'] == '8.8.8.9' and '8.8.8.9' in data['output']
    finally:
        subprocess.run(['ip', 'addr', 'del', '8.8.8.9/32', 'dev', 'lo'], check=True, timeout=10)


def install_answers(scenario, upstream):
    if scenario == 'dot-outage':
        return b'y\nn\nn\nn\ny\n'
    if scenario == 'restore-source':
        return b'n\nn\nn\nn\nn\n'
    if scenario == 'dot-restore-source':
        return b'n\nn\nn\ny\ny\nn\n'
    options = b'y\ny\ny\ny\nvision.example.test\ny\n'
    # An explicit historical release cannot select CDN and skips the WARP question.
    if upstream:
        return options + b'n\ny\nn\ny\n'
    confirm = b'YES\n' if scenario == 'reinstall' else b''
    return options + b'y\n' + confirm + b'n\ny\n' + (b'y' if scenario == 'debian' else b'n') + b'\ny\n'


def gpgv_installed():
    result = subprocess.run(['dpkg-query', '-W', '-f=${db:Status-Status}', 'gpgv'],
                            capture_output=True, text=True, timeout=10)
    return result.stdout == 'installed'


def clean_guest(debian=False):
    packages = subprocess.check_output(
        ['dpkg-query', '-W', '-f=${binary:Package}\t${db:Status-Status}\n'], text=True)
    for package in ('nginx', 'nginx-common', 'certbot', 'fail2ban',
                    'unattended-upgrades', 'mtr-tiny', 'ufw'):
        assert package+'\tinstalled' not in packages.splitlines(), 'Application stack preinstalled: '+package
    for path in ('/etc/x-ui', '/usr/local/x-ui', '/opt/AdGuardHome'):
        assert not Path(path).exists(), 'Application state preinstalled: '+path
    if debian:
        release = Path('/etc/os-release').read_text().splitlines()
        assert 'ID=debian' in release and 'VERSION_ID="13"' in release
        assert subprocess.check_output(['dpkg', '--print-architecture']).strip() == b'amd64'
        assert not gpgv_installed() and not shutil.which('gpgv'), 'gpgv preinstalled in Debian guest'


def observe_missing_gpgv(env):
    # Bash preserves the usual missing-command exit. The actual verifier and APT
    # run normally, and the record contains neither arguments nor private output.
    observer = ROOT/'missing-command.sh'
    observer.write_text("""command_not_found_handle() {
    if [[ $1 == gpgv ]]; then
        printf '%s\\n' missing > /root/pilot/gpgv-attempt
    fi
    printf '%s: command not found\\n' "$1" >&2
    return 127
}
""")
    return {**env, 'BASH_ENV': str(observer)}


def seed_pebble_accounts(env):
    # Run only in the positive guest, after checking the clean image and trusting Pebble.
    cli_ini = Path('/etc/letsencrypt/cli.ini')
    pebble_config = cli_ini.read_bytes()
    apt_env = {**env, 'DEBIAN_FRONTEND': 'noninteractive', 'NEEDRESTART_MODE': 'l'}
    subprocess.run(['apt-get', '-o', 'APT::Update::Error-Mode=any', 'update'],
                   env=apt_env, check=True, capture_output=True, timeout=300)
    # The package ships cli.ini too. Keep the guest's existing Pebble configuration.
    subprocess.run(['apt-get', '-o', 'Dpkg::Options::=--force-confold',
                    'install', '-y', '--no-install-recommends', 'certbot'],
                   env=apt_env, check=True, capture_output=True, timeout=300)
    assert cli_ini.read_bytes() == pebble_config, 'Certbot installation changed the Pebble configuration'
    server = 'https://10.0.2.2:14000/dir'
    relative = Path('accounts/10.0.2.2:14000/dir')
    accounts = Path('/etc/letsencrypt')/relative
    for _ in range(2):
        with tempfile.TemporaryDirectory(prefix='pilot-acme-') as directory:
            temp = Path(directory)
            subprocess.run(['certbot', 'register', '--server', server, '--non-interactive',
                            '--agree-tos', '--register-unsafely-without-email', '--config-dir', str(temp/'config'),
                            '--work-dir', str(temp/'work'), '--logs-dir', str(temp/'logs')],
                           env=env, check=True, capture_output=True, timeout=90)
            account, = (temp/'config'/relative).iterdir()
            shutil.copytree(account, accounts/account.name)
    assert len(list(accounts.iterdir())) == 2, 'Expected two Pebble accounts before Installation'
    return accounts, server


def account_digests(accounts):
    return {path.relative_to(accounts): hashlib.sha256(path.read_bytes()).digest()
            for path in accounts.rglob('*.json')}


def install(scenario, ref, upstream=None):
    caller_umask = os.umask(0o077)
    report = {'scenario': scenario, 'passed': False}
    try:
        assert os.geteuid() == 0 and Path('/proc/1/comm').read_text().strip() == 'systemd'
        assert re.fullmatch('[0-9a-f]{40}', ref)
        debian = scenario == 'debian'
        multiple_acme_accounts = scenario == 'positive' and upstream is None
        if scenario == 'reinstall':
            previous = json.loads((ROOT/'pre-reinstall.private.json').read_text())
            assert upstream is None and previous['source_ref'] == ref and Path(previous['archive']).is_file()
        else:
            clean_guest(debian)
        if debian:
            report['gpgv_absent_before'] = True
        subprocess.run(['/usr/sbin/sshd', '-t'], check=True, capture_output=True, timeout=10)
        dns_before = (Path('/etc/resolv.conf').readlink(), Path('/etc/resolv.conf').read_bytes())
        network = Path('/etc/systemd/network/10-pilot.network').read_bytes()
        env = {**os.environ, **json.loads((ROOT/'environment.json').read_text()),
               'XUI_AUTO_REF': ref, 'CURL_CA_BUNDLE': '/etc/ssl/certs/ca-certificates.crt',
               'REQUESTS_CA_BUNDLE': '/etc/ssl/certs/ca-certificates.crt'}
        os.environ.update(env)
        env['PATH'] = str(api_restart_probe(ROOT))+os.pathsep+env['PATH']
        if debian:
            env = observe_missing_gpgv(env)
        started = time.monotonic()
        context = ssl.create_default_context(cafile=str(ROOT/'fixture.crt'))
        with urllib.request.urlopen('https://10.0.2.2:15000/roots/0', context=context, timeout=10) as response:
            Path('/usr/local/share/ca-certificates/pilot-pebble.crt').write_bytes(response.read())
        subprocess.run(['update-ca-certificates'], check=True, capture_output=True, timeout=120)
        report['trust_seconds'] = round(time.monotonic()-started, 2)
        if multiple_acme_accounts:
            accounts, server = seed_pebble_accounts(env)
            selected = min(path.name for path in accounts.iterdir())
            account_files = account_digests(accounts)
        if scenario == 'dependency':
            Path('/etc/apt/preferences.d/pilot-mandatory-failure').write_text(
                'Package: nginx-full\nPin: version *\nPin-Priority: -1\n')
        answers = install_answers(scenario, upstream)
        started = time.monotonic()
        with (ROOT/'installer.raw.log').open('wb') as log:
            result = subprocess.run(['bash', str(ROOT/'x-ui-latest.sh'), *(['-version',upstream] if upstream else []), '-subdomain',
                'panel.example.test', '-reality_domain', 'reality.example.test'],
                input=answers, stdout=log, stderr=subprocess.STDOUT, env=env, umask=caller_umask,
                timeout=1200)
        report.update(main_exit=result.returncode, main_seconds=round(time.monotonic()-started, 2),
                      installer_sha256=hashlib.sha256((ROOT/'x-ui-latest.sh').read_bytes()).hexdigest())
        private = re.sub(r'\x1b\[[0-9;]*m', '', (ROOT/'installer.raw.log').read_text(errors='replace'))
        assert '/premium/#demo' not in private
        vision = vision_failure(private)
        if vision is not None: report['vision_failure'] = vision
        # Public diagnostics are fixed booleans, never log lines or secret URLs.
        patterns = {
            'core_running': r'\[✓\]\s+3X-UI / Xray\s+Running',
            'dot_configured': r'Global DoT +Configured',
            'fail2ban_configured': r'Fail2ban +Configured',
            'apt_configured': r'APT security +Configured',
            'vision_ready': r'\[✓\]\s+VLESS TLS Vision\s+Ready',
            'awg_configured': r'\[✓\]\s+AmneziaWG\s+Configured',
            'xhttp_cdn_disabled': r'\[✓\]\s+XHTTP CDN\s+Created disabled',
            'agh_running': r'\[✓\]\s+AdGuard Home\s+Running',
            'client_created': r'\[✓\]\s+Client\s+Created',
            'subscription_ready': r'\[✓\]\s+Subscription\s+Ready',
            'dns_rollback_verified': r'DoT unavailable; original DNS restored\.',
            'rollback_unverified': r'rollback not verified',
            'core_health_unverified': r'Post-rollback health not verified',
            'xray_runtime_failure': r'Xray must own the REALITY TCP, live XHTTP Unix and Hysteria2 UDP listeners',
        }
        report['components'] = {name: bool(re.search(pattern, private)) for name, pattern in patterns.items()}
        if result.returncode and 'Installation Result' not in private and 'Dependency setup failed.' not in private:
            report['components'].update(early_install_flags(private))
        if debian:
            report['gpgv_installed_after'] = gpgv_installed()
            report['gpgv_missing_at_verification'] = (ROOT/'gpgv-attempt').exists()
            report['agh_rolled_back'] = (
                'AdGuard Home stage failed.' in private
                and not Path('/opt/AdGuardHome').exists()
                and subprocess.run(['systemctl', 'is-active', '--quiet', 'AdGuardHome'], timeout=10).returncode != 0)
            assert result.returncode == 0, 'Debian maximum installation failed'
            assert report['gpgv_installed_after'] and not report['gpgv_missing_at_verification']
        require_active('ssh')
        subprocess.run(['getent', 'ahosts', 'debian.org'], check=True, capture_output=True, timeout=30)
        if scenario == 'dependency':
            assert result.returncode != 0, 'Mandatory dependency failure returned success'
            assert 'Dependency setup failed.' in private, 'Intended dependency fault point not reached'
            assert 'nginx-full' in private and 'no installation candidate' in private.lower()
            assert 'Installation Result' not in private, 'Mandatory failure displayed success summary'
            assert not Path('/usr/local/x-ui/x-ui').exists()
            assert not Path('/etc/x-ui/auto-nginx-managed.json').exists()
        elif scenario in ('restore-source', 'dot-restore-source'):
            assert result.returncode == 0, 'Minimal source installation failed'
            for unit in ('ssh','nginx','x-ui','mtr-backend','certbot.timer'):
                subprocess.run(['systemctl','is-active','--quiet',unit], check=True, timeout=10)
            assert Path('/opt/AdGuardHome').exists() == (scenario == 'dot-restore-source')
            if scenario == 'dot-restore-source':
                subprocess.run(['systemctl','is-active','--quiet','AdGuardHome'], check=True, timeout=10)
            assert not Path('/etc/fail2ban/jail.d/90-3x-ui-auto-nginx.local').exists()
        else:
            required = [u for u in INSTALL_UNITS if scenario in ('positive', 'debian', 'reinstall') or u != 'AdGuardHome']
            for unit in required:
                require_active(unit)
            assert re.search(r'^ +Username: +\S+$', private, re.M)
            assert re.search(r'^ +Password: +\S+$', private, re.M)
            assert re.search(r'\[✓\]\s+Client\s+Created', private)
            assert re.search(r'\[✓\]\s+Subscription\s+Ready', private)
            if scenario in ('positive', 'debian', 'reinstall'):
                assert result.returncode == 0, 'Maximum installation failed'
                if scenario == 'reinstall':
                    assert 'Existing installation detected' in private and 'Historical sites saved' in private
                    assert 'Installation Result' in private and 'Installation completed with warnings.' not in private
                    assert all(report['components'][c] for c in ('core_running', 'vision_ready', 'awg_configured', 'agh_running'))
                if multiple_acme_accounts:
                    from configobj import ConfigObj
                    for role in ('panel', 'reality', 'vision'):
                        params = ConfigObj(f'/etc/letsencrypt/renewal/{role}.example.test.conf',
                                           file_error=True)['renewalparams']
                        assert params.get('server') == server, 'Installation used a different ACME server'
                        assert params.get('account') == selected, 'Installation used a different ACME account'
                    assert account_digests(accounts) == account_files, 'Existing ACME records changed'
                    report['multiple_pebble_accounts'] = True
                metadata = json.loads(Path('/opt/AdGuardHome/managed.json').read_text())
                assert re.fullmatch(r'dns-[A-Za-z0-9]{12}', metadata['doh_path']), 'AGH public path is not random'
                expected_doh = 'DoH: https://'+metadata['domain']+'/'+metadata['doh_path']
                assert any(' '.join(line.split()) == expected_doh for line in private.splitlines()), 'Final summary did not show the managed DoH address'
                assert report['components']['xhttp_cdn_disabled'] == (upstream is None), 'Unexpected XHTTP CDN selection'
                for component in ('Global DoT', 'Fail2ban', 'APT security'):
                    assert re.search(re.escape(component) + r' +Configured', private)
            else:
                assert result.returncode != 0, 'Requested DoT outage reported full success'
                assert 'Installation completed with warnings.' in private
                assert re.search(r'\[✓\]\s+Core stack\s+Running', private)
                assert 'Project Update' not in private
                assert 'DoT unavailable; original DNS restored.' in private
                assert re.search(r'Global DoT +Failed, rolled back / unchanged', private)
                assert report['components']['fail2ban_configured'] and report['components']['apt_configured']
                assert (Path('/etc/resolv.conf').readlink(), Path('/etc/resolv.conf').read_bytes()) == dns_before
                assert Path('/etc/systemd/network/10-pilot.network').read_bytes() == network
                assert not Path('/etc/systemd/resolved.conf.d/90-3x-ui-auto-nginx.conf').exists()
                subprocess.run(['fail2ban-client', 'status', 'sshd'], check=True,
                               capture_output=True, timeout=15)
            mtr_api()
            report['restricted_mtr_http'] = True
        if scenario != 'dependency':
            marker = Path('/etc/x-ui/auto-nginx-managed.json')
            state = json.loads(marker.read_bytes())
            assert marker.stat().st_mode & 0o777 == 0o600 and marker.stat().st_uid == 0
            assert type(state['update_contract']) is int and state['update_contract'] == 1
            assert state['source_ref'] == ref
            assert set(state['host_roles']) == set(state['inbound_roles']) - {'amneziawg','xhttp_cdn'}
            with sqlite3.connect('/etc/x-ui/x-ui.db') as db:
                for role, hid in state['host_roles'].items():
                    assert db.execute('SELECT inbound_id FROM hosts WHERE id=?',(hid,)).fetchone() == (state['inbound_roles'][role],)
            assert state['diagnostics']['mtr_backend_port'] > 0 and state['diagnostics']['diag_token']
            if scenario == 'dot-outage':
                assert state['install_options'] == {'adguard_dot': False, 'security': True}
                assert set(state['inbound_roles']) == {'reality', 'xhttp', 'hysteria2'}
                assert not any(state['features'].values())
                diag = state['diagnostics']
                assert type(diag['mtr_backend_port']) is int
                assert re.fullmatch(r'/net-[A-Za-z0-9]{16}/', diag['diag_path'])
                assert re.fullmatch(r'[A-Za-z0-9]{16}', diag['diag_token'])
                assert f'--port {diag["mtr_backend_port"]}' in Path('/etc/systemd/system/mtr-backend.service').read_text()
                panel_nginx = Path('/etc/nginx/sites-available/panel.example.test').read_text()
                assert f'diag_key={diag["diag_token"]}; Path={diag["diag_path"]};' in panel_nginx
        report['passed'] = True
    finally:
        (ROOT/'install-result.json').write_text(json.dumps(report))
