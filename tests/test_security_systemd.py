"""Native systemd and authenticated DNS-over-TLS in an isolated disposable VM.

No Internet DoT dependency. Production resolver addresses exist only on container
loopback; their TLS servers use a generated test CA in this VM's trust store.
"""
import importlib.util
import base64
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import socket
import ssl
import struct
import subprocess
import tempfile
import threading
import time
import unittest
from urllib.parse import parse_qs, urlsplit


def install_cached_ufw():
    if not Path('/usr/sbin/ufw').exists():
        packages = list(Path('/opt/xui-ci/apt').glob('ufw_*.deb'))
        assert len(packages) == 1, 'Expected one cached UFW package in /opt/xui-ci/apt'
        subprocess.run(['dpkg', '-i', str(packages[0])], check=True, timeout=45)


def nginx_first_install_ipv4():
    """Actual APT postinst + first systemd start, only in the disposable VM."""
    from test_installer_compatibility import complete_function
    assert 'ipv6.disable=1' in Path('/proc/cmdline').read_text().split()
    assert Path('/proc/1/comm').read_text().strip()=='systemd'
    cache=Path('/opt/xui-ci/nginx')
    assert (cache/'Packages').is_file(),'Official nginx APT cache missing'
    assert not Path('/usr/sbin/policy-rc.d').exists(),'APT service activation must be real'
    # The second boot imports only the APT policy from the first guest.
    # UFW normally comes from prepare_base_os, before install_packages.
    install_cached_ufw()
    with tempfile.TemporaryDirectory(prefix='nginx-first-') as directory:
        root=Path(directory);sources=root/'sources.list';config=root/'apt.conf'
        sources.write_text(f'deb [trusted=yes] file:{cache} ./\n')
        config.write_text(f'Dir::Etc::sourcelist "{sources}";\nDir::Etc::sourceparts "-";\n')
        env={**os.environ,'APT_CONFIG':str(config),'INSTALL':'y',
             'domain':'panel.example','reality_domain':'cover.example'}
        subprocess.run(['apt-get','-y','purge','nginx','nginx-common'],env=env,check=True,timeout=90)
        assert not Path('/usr/sbin/nginx').exists(),'nginx must initially be absent'
        assert not list(Path('/etc/nginx/sites-enabled').glob('*')),'Old nginx sites remain'
        script='\n'.join(complete_function(name) for name in
            ('apt_system','install_packages','ipv6_available','prepare_acme_webroot','setup_acme_http'))
        subprocess.run(['bash','-eu','-c','msg_err() { echo "$*" >&2; };\n'+script+
            '\napt_system -o APT::Update::Error-Mode=any update && install_packages && setup_acme_http'],env=env,check=True,timeout=150)
        subprocess.run(['dpkg-query','-W','nginx','nginx-common','nginx-full'],check=True,timeout=10)
        subprocess.run(['nginx','-t'],check=True,timeout=10)
        subprocess.run(['systemctl','is-active','--quiet','nginx'],check=True,timeout=10)
        token=Path('/var/www/acme/.well-known/acme-challenge/nginx-first-install')
        token.write_bytes(os.urandom(32))
        import http.client
        connection=http.client.HTTPConnection('127.0.0.1',80,timeout=5)
        try:
            connection.request('GET','/.well-known/acme-challenge/'+token.name,headers={'Host':'panel.example'})
            response=connection.getresponse()
            assert response.status==200 and response.read()==token.read_bytes()
        finally:connection.close();token.unlink()
    print('REAL first APT nginx install / AF_INET6 disabled / IPv4 HTTP-01: PASS',flush=True)


def nightly_after_cold_boot():
    """Second real kernel/systemd boot; invoked by the existing QEMU harness."""
    run=lambda *a: subprocess.check_output(a,text=True,stderr=subprocess.STDOUT,timeout=90)
    run('modprobe','9pnet_virtio')
    Path('/mnt/xui-ci').mkdir(exist_ok=True)
    run('mount','-t','9p','-o','trans=virtio,version=9p2000.L','xui-ci','/mnt/xui-ci')
    assert Path('/proc/sys/kernel/random/boot_id').read_text()!=Path('/mnt/xui-ci/pre-boot-id').read_text()
    from test_integrated_features import helper
    security=helper('security')
    expected={tuple(v) for v in json.loads(Path('/mnt/xui-ci/expected-origins.json').read_text())}
    os_id = security.preflight()
    security.verify_apt(os_id, expected)
    if 'ipv6.disable=1' in Path('/proc/cmdline').read_text().split():
        try:socket.socket(socket.AF_INET6,socket.SOCK_STREAM)
        except OSError as error:
            import errno
            assert error.errno==errno.EAFNOSUPPORT
        else:raise AssertionError('AF_INET6 unexpectedly available')
        nginx_first_install_ipv4()
        from test_installer_compatibility import nginx_ipv4_acme
        nginx_ipv4_acme()
        print('REAL disabled AF_INET6: production IPv4 main/Vision nginx + HTTP-01 challenge: PASS',flush=True)
    print('REAL second boot: effective APT origins / reboot policy / enabled active local-time timers: PASS',flush=True)


class SecuritySystemd(unittest.TestCase):
    def test_real_nginx_adguard_dot_configuration(self):
        from certificate_fixtures import function, relocate
        from test_installer_compatibility import http_name_certificate
        from test_personal_xhttp import render

        domain = 'panel.example'
        for ipv6 in (False, True):
            with self.subTest(ipv6=ipv6), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                nginx = root/'etc/nginx'
                for name in ('stream-enabled', 'stream-sni.d', 'stream-upstreams.d'):
                    (nginx/name).mkdir(mode=0o755, parents=True)
                live = root/'etc/letsencrypt/live'/domain
                live.mkdir(parents=True)
                http_name_certificate(live)
                (live/'cert.pem').rename(live/'fullchain.pem')
                (live/'key.pem').rename(live/'privkey.pem')
                router = render('cat > /etc/nginx/stream-enabled/stream.conf', domain=domain,
                                reality_domain='cover.example', ipv6_listen='listen [::]:443;' if ipv6 else '')
                (nginx/'stream-enabled/stream.conf').write_text(relocate(router, root))
                config = nginx/'nginx.conf'
                config.write_text('load_module /usr/lib/nginx/modules/ngx_stream_module.so;\n'
                                  f'pid {root}/nginx.pid;\nerror_log stderr;\nevents {{}}\n'
                                  f'stream {{ include {nginx}/stream-enabled/*.conf; }}\n')
                stage = root/'stage'
                stage.mkdir()
                source = '\n'.join(relocate(function(name), root)
                                   for name in ('render_adguard_dot', 'configure_adguard_dot'))
                result = subprocess.run(['bash', '-eu', '-c', source + '''
msg_err() { printf '%s\n' "$*" >&2; }
agh_config() { AGH_DNS_PORT=15453; }
domain=$1
AGH_TEMP=$2
configure_adguard_dot
''', 'fixture', domain, str(stage)], capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                dot_dir = nginx/'stream-dot.d'
                dot_file = dot_dir/'adguard-dot.conf'
                for path, mode in ((dot_dir, 0o755), (dot_file, 0o644)):
                    self.assertFalse(path.is_symlink())
                    info = path.stat()
                    self.assertEqual((info.st_uid, info.st_gid, info.st_mode & 0o777), (0, 0, mode))
                result = subprocess.run(['/usr/sbin/nginx', '-e', 'stderr', '-p', str(root)+'/',
                                         '-c', str(config), '-t'], capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_adguard_dot_reinstall_cleanup_and_nginx(self):
        from certificate_fixtures import relocate
        from test_installer_compatibility import complete_function, http_name_certificate
        from test_personal_xhttp import FIXTURE, render

        cases = ('installed', 'no-dot', 'foreign-file', 'missing-rule', 'dangling-link', 'other-layout', 'commented', 'plain')
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory(prefix='dot-reinstall-') as directory:
                root = Path(directory)
                nginx = root/'etc/nginx'
                for name in ('sites-enabled', 'sites-available', 'stream-enabled', 'stream-sni.d', 'stream-upstreams.d'):
                    (nginx/name).mkdir(parents=True)
                (root/'modules').symlink_to('/usr/lib/nginx/modules', target_is_directory=True)
                for role in ('domain','reality_domain'):
                    live = root/'etc/letsencrypt/live'/FIXTURE[role]
                    live.mkdir(parents=True)
                    http_name_certificate(live)
                    (live/'cert.pem').rename(live/'fullchain.pem')
                    (live/'key.pem').rename(live/'privkey.pem')

                installed = case != 'no-dot'
                dot_dir = nginx/'stream-dot.d'
                dot_file = dot_dir/'adguard-dot.conf'
                foreign = dot_dir/'foreign.conf'
                rule = root/'ufw-853'
                calls = root/'ufw-calls'
                calls.touch()
                if case != 'missing-rule':
                    rule.touch()
                router_include = f'include {nginx}/stream-enabled/*.conf;'
                dot_include = f'include {dot_dir}/*.conf;'
                original = (f'load_module modules/ngx_stream_module.so;\nworker_rlimit_nofile 16384;\n'
                            f'pid {root}/nginx.pid;\nerror_log stderr;\nevents {{}}\n'
                            f'http {{ include {nginx}/sites-enabled/*; }}\n'
                            f'stream {{ {router_include} }}\n\n')
                expanded = original.replace(f'{router_include} }}', f'{router_include} {dot_include} }}')
                if case == 'other-layout':
                    expanded = expanded.replace(f'{router_include} {dot_include}', f'{router_include}\n    {dot_include}')
                config = nginx/'nginx.conf'
                config.write_text(expanded if installed else original)
                config.chmod(0o640)
                info = config.stat()
                router = render('cat > /etc/nginx/stream-enabled/stream.conf', ipv6_listen='')
                (nginx/'stream-enabled/stream.conf').write_text(relocate(router, root))
                stage = root/'stage'
                stage.mkdir()
                source = '\n'.join(relocate(complete_function(name), root) for name in (
                    'render_adguard_dot', 'configure_adguard_dot', 'clean_previous_install',
                    'prepare_acme_webroot', 'setup_acme_http', 'configure_nginx'))
                stubs = '''
systemctl() { :; }
msg_err() { printf '%s\n' "$*" >&2; }
msg_warn() { printf '%s\n' "$*" >&2; }
ipv6_available() { return 1; }
agh_config() { AGH_DNS_PORT=15453; }
nginx() { /usr/sbin/nginx -e stderr -p "$ROOT/" -c "$ROOT/etc/nginx/nginx.conf" "$@"; }
ufw() {
    if [[ $* == 'show added' ]]; then
        if [[ $CASE == commented ]]; then echo "ufw allow 853/tcp comment 'keep'"
        elif [[ $CASE == plain ]]; then echo 'ufw allow 853/tcp'
        elif [[ -f "$ROOT/ufw-853" ]]; then echo "ufw allow 853/tcp comment '3x-ui-auto-nginx'"; fi
        return 0
    fi
    printf '%s\n' "$*" >> "$ROOT/ufw-calls"
    [[ "$*" == 'delete allow 853/tcp comment 3x-ui-auto-nginx' && -f "$ROOT/ufw-853" ]] && rm "$ROOT/ufw-853"
}
'''
                env = {**os.environ, **FIXTURE, 'ROOT': str(root), 'CASE':case, 'AGH_TEMP': str(stage)}

                def run(command):
                    return subprocess.run(['bash', '-eu', '-c', source + stubs + command], env=env,
                                          capture_output=True, text=True, timeout=15)

                if installed:
                    dot_dir.mkdir(mode=0o755)
                    if case == 'dangling-link':
                        dot_file.symlink_to('missing.conf')
                    else:
                        fragment = run('render_adguard_dot "$domain" 15453 n')
                        self.assertEqual(fragment.returncode, 0, fragment.stderr)
                        dot_file.write_text(fragment.stdout)
                    if case == 'foreign-file':
                        foreign.write_text('# local configuration\n')
                cleaned = run('clean_previous_install')
                self.assertEqual(cleaned.returncode, 0, cleaned.stderr)
                cleaned_bytes = config.read_bytes()
                cleaned_info = config.stat()

                if case != 'other-layout':
                    rebuilt = run('setup_acme_http && configure_nginx')
                    self.assertEqual(rebuilt.returncode, 0, rebuilt.stderr)
                    self.assertEqual(config.read_bytes().count(b'stream {'), 1)
                self.assertEqual(cleaned_bytes, (expanded if case == 'other-layout' else original).encode())
                self.assertEqual((cleaned_info.st_ino, cleaned_info.st_mode, cleaned_info.st_uid, cleaned_info.st_gid),
                                 (info.st_ino, info.st_mode, info.st_uid, info.st_gid))
                self.assertFalse(dot_file.exists() or dot_file.is_symlink())
                self.assertEqual(dot_dir.exists(), case == 'foreign-file')
                if case == 'foreign-file':
                    self.assertEqual(foreign.read_bytes(), b'# local configuration\n')
                self.assertEqual(calls.read_text().splitlines(), ['delete allow 853/tcp comment 3x-ui-auto-nginx'] if installed and case not in ('missing-rule','commented','plain') else [])
                self.assertEqual(rule.exists(), case in ('no-dot','commented','plain'))
                if case == 'installed':
                    enabled = run('configure_adguard_dot && nginx -t')
                    self.assertEqual(enabled.returncode, 0, enabled.stderr)
                    self.assertTrue(dot_file.is_file())
                    self.assertEqual(config.read_bytes(), expanded.encode())

    def test_base_os_post_upgrade_ssh_health(self):
        if (Path('/proc/1/comm').read_text().strip() != 'systemd' or
                not Path('/opt/xui-ci/apt/xui-ci-upgrade-1.deb').is_file()):
            self.fail('Requires the existing disposable offline systemd guest')
        from test_personal_xhttp import function, SOURCE
        run=lambda *a: subprocess.check_output(a,text=True,stderr=subprocess.STDOUT,timeout=30)
        ufw_present=Path('/usr/sbin/ufw').exists()
        units=('ssh.service','ssh.socket')
        initial={unit:subprocess.run(['systemctl','is-active','--quiet',unit]).returncode==0 for unit in units}
        before={str(p):p.read_bytes() for p in Path('/etc/ssh').rglob('*') if p.is_file()}
        runtime=Path('/run/sshd')
        names=('ensure_sshd_runtime_dir','check_systemd_manager','preflight_base_os','verify_base_os','prepare_base_os')
        shell='\n'.join(function(n) for n in names if n+'() {' in SOURCE)
        # Real sshd validates a private config; production SSH configuration is never edited.
        shell=shell.replace('/usr/sbin/sshd','fixture_sshd')
        with tempfile.TemporaryDirectory(prefix='os-ssh-health-') as directory:
            root=Path(directory); config=root/'sshd.conf'; marker=root/'upgrade-reached'
            foreign=root/'foreign'; foreign.mkdir(); (foreign/'sentinel').write_bytes(b'keep')
            config_bytes=b'HostKey /etc/ssh/ssh_host_ed25519_key\nLogLevel INFO\n'
            stubs='''msg_err() { echo "$*" >&2; }; msg_warn() { :; }
# External DNS is outside this offline SSH regression; retain a real local NSS lookup.
getent() { command getent passwd root; }
# APT is simulated: satisfy only this unrelated availability check, never operate a firewall.
ufw() { echo 'Unexpected firewall operation in SSH regression' >&2; return 99; }
fixture_sshd() { /usr/sbin/sshd -f "$SSH_TEST_CONFIG" "$@"; }
systemctl() {
    if [[ "$SCENARIO" == manager && -e "$UPGRADE_MARKER" && "$1" == --system ]]; then
        echo 'controlled systemd manager unavailable' >&2; return 1
    fi
    command systemctl "$@"
}
apt_system() {
    [[ "$*" == '-y dist-upgrade' ]] || return 0
    touch "$UPGRADE_MARKER"
    case "$SCENARIO" in
        missing-runtime) rmdir /run/sshd ;;
        symlink) rmdir /run/sshd; ln -s "$FOREIGN_DIR" /run/sshd ;;
        file) rmdir /run/sshd; printf keep > /run/sshd ;;
        invalid-config) printf '\\nXuiInvalidOption yes\\n' >> "$SSH_TEST_CONFIG" ;;
        inactive-unit) command systemctl stop ssh.service ssh.socket ;;
        valid-render-change) sed -i 's/LogLevel INFO/LogLevel VERBOSE/' "$SSH_TEST_CONFIG" ;;
    esac
    if [[ "$SCENARIO" == symlink || "$SCENARIO" == file ]]; then
        stat -c '%d:%i:%u:%g:%a' /run/sshd > "$UPGRADE_MARKER.identity"
    fi
}
'''
            try:
                for unit in units:
                    for case in ('missing-runtime','symlink','file','invalid-config','manager',
                                 'inactive-unit','valid-render-change'):
                        with self.subTest(unit=unit,case=case):
                            run('systemctl','stop',*units)
                            run('systemctl','reset-failed',*units)
                            if runtime.is_symlink() or runtime.is_file(): runtime.unlink()
                            run('install','-d','-o','root','-g','root','-m','0755',str(runtime))
                            run('systemctl','start',unit)
                            config.write_bytes(config_bytes); marker.unlink(missing_ok=True)
                            result=subprocess.run(['bash','-eu','-c',shell+'\n'+stubs+
                                '\npreflight_base_os; prepare_base_os'],env={**os.environ,
                                'SCENARIO':case,'SSH_TEST_CONFIG':str(config),'UPGRADE_MARKER':str(marker),
                                'FOREIGN_DIR':str(foreign)},capture_output=True,text=True,timeout=45)
                            self.assertTrue(marker.exists(),'Must reach the simulated APT upgrade: '+result.stderr)
                            if case in ('missing-runtime','valid-render-change'):
                                self.assertEqual(result.returncode,0,result.stderr)
                                info=runtime.stat()
                                self.assertFalse(runtime.is_symlink())
                                self.assertEqual((info.st_uid,info.st_gid,info.st_mode & 0o7777),(0,0,0o755))
                                run('/usr/sbin/sshd','-t','-f',str(config))
                                run('systemctl','is-active','--quiet',unit)
                            else:
                                self.assertNotEqual(result.returncode,0)
                                message={'symlink':'Unsafe OpenSSH runtime path','file':'Unsafe OpenSSH runtime path',
                                         'invalid-config':'OpenSSH configuration validation failed',
                                         'manager':'systemd manager is unavailable',
                                         'inactive-unit':'Original SSH activation unit is not active'}[case]
                                self.assertIn(message,result.stderr)
                            if case=='symlink':
                                self.assertTrue(runtime.is_symlink())
                                self.assertEqual(runtime.readlink(),foreign)
                            if case=='file': self.assertTrue(runtime.read_bytes()==b'keep')
                            if case in ('symlink','file'):
                                info=runtime.lstat()
                                self.assertEqual(f'{info.st_dev}:{info.st_ino}:{info.st_uid}:{info.st_gid}:{info.st_mode & 0o7777:o}',
                                                 Path(str(marker)+'.identity').read_text().strip())
                            self.assertEqual(sorted(p.name for p in foreign.iterdir()),['sentinel'])
                            self.assertTrue((foreign/'sentinel').read_bytes()==b'keep')
            finally:
                if runtime.is_symlink() or runtime.is_file(): runtime.unlink()
                run('install','-d','-o','root','-g','root','-m','0755',str(runtime))
                run('systemctl','stop',*units)
                for unit in reversed(units):
                    if initial[unit]: run('systemctl','start',unit)
                self.assertTrue(before=={str(p):p.read_bytes() for p in Path('/etc/ssh').rglob('*') if p.is_file()},
                                'OS preparation changed production SSH configuration/keys')
                self.assertEqual(Path('/usr/sbin/ufw').exists(),ufw_present,'SSH fixture changed package state')
    def test_zz_restore_scoped_ufw_and_runtime_sysctl_in_guest(self):
        if Path('/proc/1/comm').read_text().strip() != 'systemd':
            self.fail('Requires the existing disposable systemd VM')
        from certificate_fixtures import function
        import sqlite3
        run=lambda *a: subprocess.check_output(a,text=True,stderr=subprocess.STDOUT,timeout=45)
        source=(Path(__file__).resolve().parents[1]/'assets/backup/x-ui-backup.sh').read_text()
        install_cached_ufw()
        with tempfile.TemporaryDirectory(prefix='rollback-os-') as directory:
            root=Path(directory);db=root/'x-ui.db'
            with sqlite3.connect(db) as conn:conn.execute('CREATE TABLE inbounds (protocol,tag,port,enable,listen)')
            code='set -Eeuo pipefail; die() { echo "$*" >&2; exit 1; }; warn() { echo "$*" >&2; };\n'
            for name in ('restore_snapshot_digest','restore_effect_digest','arm_restore_effect',
                         'snapshot_restore_firewall','restore_allow','restore_dot_firewall','restore_firewall','recover_restore_firewall',
                         'recover_restore_sysctl'):
                code+=function(name,source)+'\n'
            def apply(command,rollback):
                return subprocess.run(['bash','-c',code+'\n'+command],env={**os.environ,'DB':str(db),
                    'ROLLBACK_DIR':str(rollback)},capture_output=True,text=True,timeout=90)
            initial_active=run('ufw','status').startswith('Status: active')
            saved=root/'original';saved.mkdir()
            files=[Path('/etc/ufw/user.rules'),Path('/etc/ufw/user6.rules')]
            for path in files:run('cp','-a',str(path),str(saved/path.name))
            key='net.ipv4.tcp_timestamps';original=run('sysctl','-n',key).strip()
            unrelated=run('sysctl','-n','net.ipv4.tcp_sack').strip()
            try:
                run('ufw','allow','2222/tcp');run('ufw','allow','9000/udp')
                run('ufw','allow','853/tcp','comment','keep-operator-policy')
                for active in (False,True):
                    run('ufw','--force','enable') if active else run('ufw','disable')
                    before={str(p):p.read_bytes() for p in Path('/etc/ufw').rglob('*') if p.is_file()}
                    metadata={p:(p.stat().st_uid,p.stat().st_gid,p.stat().st_mode) for p in files}
                    rollback=root/('active' if active else 'inactive');rollback.mkdir(mode=0o700)
                    result=apply('restore_firewall; rules=$(ufw show added); restore_dot_firewall',rollback)
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertIn('keep-operator-policy',run('ufw','show','added'))
                    changed={str(p) for p in Path('/etc/ufw').rglob('*') if p.is_file() and before.get(str(p))!=p.read_bytes()}
                    self.assertEqual(changed,{str(p) for p in files},'UFW allow changed unexpected persistent files')
                    if active:
                        for tool in ('iptables','ip6tables'):run(tool,'-C','ufw-user-input' if tool=='iptables' else 'ufw6-user-input','-p','tcp','--dport','443','-j','ACCEPT')
                    result=apply('recover_restore_firewall',rollback)
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertEqual({str(p):p.read_bytes() for p in Path('/etc/ufw').rglob('*') if p.is_file()},before)
                    self.assertEqual(run('ufw','status').startswith('Status: active'),active)
                    for path in files:self.assertEqual((path.stat().st_uid,path.stat().st_gid,path.stat().st_mode),metadata[path])
                    if active:
                        for tool,chain in (('iptables','ufw-user-input'),('ip6tables','ufw6-user-input')):
                            run(tool,'-C',chain,'-p','tcp','--dport','2222','-j','ACCEPT')
                            missing=subprocess.run([tool,'-C',chain,'-p','tcp','--dport','443','-j','ACCEPT'],capture_output=True,timeout=10)
                            self.assertNotEqual(missing.returncode,0)
                # Actual UFW rule lifecycle in both families. Relocate only
                # the installer files, keeping UFW and the SSH policy live.
                from certificate_fixtures import relocate
                from test_integrated_features import helper
                from unittest.mock import Mock
                awg=helper('amneziawg')
                install=relocate(function('setup_firewall'),root)
                cleanup=relocate(function('clean_previous_install'),root)
                preamble='msg_warn() { echo "$*" >&2; }; has_managed_awg_inbound() { return 0; };\n'
                dot=root/'etc/nginx/stream-dot.d/adguard-dot.conf'
                ports=('853/tcp','8443/udp')
                run('ufw','delete','allow','853/tcp')
                for active in (False,True):
                    run('ufw','--force','enable') if active else run('ufw','disable')
                    for policy in ('new','allow','deny','reject','limit'):
                        if policy!='new':
                            for port in ports:
                                run('ufw',policy,port)
                        before=[path.read_bytes() for path in files]
                        dot.parent.mkdir(parents=True,exist_ok=True)
                        dot.write_text('# managed DoT')
                        run('bash','-eu','-c',preamble+install+'\nINSTALL_AGH_DOT=y; setup_firewall adguard-dot')
                        awg.configure(Mock(),'panel.example')
                        if policy=='new':
                            self.assertEqual(run('ufw','show','added').count("comment '3x-ui-auto-nginx'"),2)
                        run('bash','-eu','-c',preamble+cleanup+'\nINSTALL_AWG=n; clean_previous_install')
                        if policy!='new':
                            self.assertTrue(before==[p.read_bytes() for p in files], 'Existing UFW policy changed: '+policy)
                            for port in ports:
                                run('ufw','delete',policy,port)
                        else:
                            self.assertNotIn('3x-ui-auto-nginx',run('ufw','show','added'))
                        self.assertIn('ufw allow 2222/tcp',run('ufw','show','added'))
                        self.assertEqual(run('ufw','status').startswith('Status: active'),active)
                rollback=root/'sysctl';rollback.mkdir(mode=0o700)
                (rollback/'sysctl.after').write_text(key+'='+('0' if original=='1' else '1')+'\n')
                (rollback/'sysctl.before').write_text(key+'='+original+'\n')
                result=apply('arm_restore_effect sysctl; sysctl -p "$ROLLBACK_DIR/sysctl.after"; recover_restore_sysctl',rollback)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(run('sysctl','-n',key).strip(),original)
                self.assertEqual(run('sysctl','-n','net.ipv4.tcp_sack').strip(),unrelated)
            finally:
                run('sysctl','-w',key+'='+original)
                for path in files:run('cp','-a',str(saved/path.name),str(path))
                run('ufw','reload') if initial_active else run('ufw','disable')
        print('REAL scoped rollback: UFW '+run('dpkg-query','-W','-f=${Version}','ufw')+', active/inactive IPv4/IPv6 rules, SSH rule, runtime sysctl: PASS',flush=True)

    def test_backup_restore_saved_states_with_native_systemd(self):
        if Path('/proc/1/comm').read_text().strip() != 'systemd':
            self.fail('Requires the existing disposable systemd VM')
        from certificate_fixtures import function
        run=lambda *a: subprocess.check_output(a,text=True,stderr=subprocess.STDOUT,timeout=30)
        source=(Path(__file__).resolve().parents[1]/'assets/backup/x-ui-backup.sh').read_text()
        helper=(Path(__file__).resolve().parents[1]/'assets/adguard/managed.sh').read_text()
        names=('x-ui','nginx','mtr-backend','certbot.timer','AdGuardHome')
        with tempfile.TemporaryDirectory(prefix='restore-systemd-') as directory:
            root=Path(directory);prefix=root.name
            units={name:prefix+'-'+str(i)+('.timer' if name=='certbot.timer' else '.service') for i,name in enumerate(names)}
            paths={name:Path('/run/systemd/system')/unit for name,unit in units.items()}
            timer_service=paths['certbot.timer'].with_suffix('.service')
            unit=units['AdGuardHome']
            drop=paths['AdGuardHome'].with_suffix('.service.d')/'local.conf'
            def cleanup():
                for unit in (*units.values(),timer_service.name):
                    subprocess.run(['systemctl','stop',unit],check=False,capture_output=True)
                    subprocess.run(['systemctl','disable',unit],check=False,capture_output=True)
                    subprocess.run(['systemctl','reset-failed',unit],check=False,capture_output=True)
                drop.unlink(missing_ok=True)
                if drop.parent.exists(): drop.parent.rmdir()
                for path in (*paths.values(),timer_service):path.unlink(missing_ok=True)
                run('systemctl','daemon-reload')
            self.addCleanup(cleanup)
            agh=root/'AdGuardHome';agh.mkdir()
            run('cp','/opt/xui-ci/AdGuardHome',str(agh/'AdGuardHome'))
            for name in ('x-ui','nginx','mtr-backend'):
                paths[name].write_text(f'[Service]\nExecStartPre=/bin/sh -c "touch {root}/{name}-attempt; test ! -e {root}/{name}-fail"\nExecStart=/bin/sleep 600\n[Install]\nWantedBy=multi-user.target\n')
            timer_service.write_text('[Service]\nType=oneshot\nExecStart=/bin/true\n')
            paths['certbot.timer'].write_text('[Timer]\nOnActiveSec=1h\n[Install]\nWantedBy=timers.target\n')
            mapping='systemctl() { local arg; local -a args=(); for arg in "$@"; do case "$arg" in\n'
            mapping+='\n'.join(name+') arg='+unit+';;' for name,unit in units.items())
            mapping+='\nesac; args+=("$arg"); done; command systemctl "${args[@]}"; }\n'
            code='set -Eeuo pipefail\ndie() { echo "$*" >&2; exit 1; };\n'
            code+='declare -A RESTORED_ACTIVE=() RESTORED_ENABLED=(); ADGUARD_HOME=true;\n'
            code+=mapping+'\n'+function('agh_unit',helper)+'\n'
            for name in ('save_backup_services','load_restored_services','restore_service_states','prepare_stopped_adguard_service'):
                code+=function(name,source)+'\n'
            code=code.replace('/etc/systemd/system/AdGuardHome.service',str(paths['AdGuardHome']))
            env={**os.environ,'AGH_DIR':str(agh),'AGH_UPDATES_ENABLED':'no','STAGING':str(root)}
            def apply(command):
                return subprocess.run(['bash','-c',code+'\n'+command],env=env,text=True,capture_output=True,timeout=45)
            result=apply('prepare_stopped_adguard_service')
            self.assertEqual(result.returncode,0,result.stderr)
            run('systemd-analyze','verify',str(paths['AdGuardHome']))
            def check_command(executable, accepted):
                actual=run('systemctl','show',unit,'-p','ExecStart','--value')
                self.assertTrue('path='+str(executable)+' ;' in actual)
                result=apply('agh_unit')
                self.assertEqual(result.returncode==0,accepted)
                self.assertNotIn('/bin/sleep',result.stdout+result.stderr)
            native=agh/'AdGuardHome'
            check_command(native, True)
            drop.parent.mkdir()
            harmless='[Service]\nWorkingDirectory=/tmp\n'
            drop.write_text(harmless)
            run('systemctl','daemon-reload')
            check_command(native, True)
            drop.write_text('[Service]\nExecStart =\nExecStart = /bin/sleep 600\n')
            run('systemctl','daemon-reload')
            check_command('/bin/sleep', False)
            # This guest boots without a NIC. Keep only the temporary sleep
            # process independent of the boot job for network-online.target.
            original=paths['AdGuardHome'].read_text()
            if 'network-online.target' in run('systemctl','list-jobs','--no-legend'):
                print('AGH fixture: network-online.target pending in offline VM',flush=True)
            paths['AdGuardHome'].write_text(original.replace(' network-online.target',''))
            run('systemctl','daemon-reload')
            # The old service was stopped for a snapshot. Real systemd now
            # has a different command ready to start under the same name.
            from test_adguard_backup import adguard_metadata, adguard_yaml
            (agh/'managed.json').write_text(json.dumps(adguard_metadata()))
            (agh/'AdGuardHome.yaml').write_text(adguard_yaml(False))
            installed=root/'managed-adguard.sh'
            installed.write_text('exit 77\n')
            backup=root/'backup.sh'
            backup.write_text(source.replace('/etc/systemd/system/AdGuardHome.service',str(paths['AdGuardHome']))
                              .replace('/opt/AdGuardHome',str(agh))
                              .replace('/usr/local/lib/3x-ui-pro/managed-adguard.sh',str(installed)))
            check_command('/bin/sleep',False)
            def refuse_return():
                refused=apply(f'source {backup}; ROLLBACK_DIR={root}; RESTORE_SERVICES=(AdGuardHome); '
                              'OLD_ACTIVE[AdGuardHome]=active; OLD_ENABLED[AdGuardHome]=0; recover_restore_target services')
                self.assertNotEqual(refused.returncode,0)
                self.assertIn('ExecStart',refused.stderr)
                self.assertNotIn('/bin/sleep',refused.stderr)
            refuse_return()
            self.assertEqual(run('systemctl','show',unit,'-p','ActiveState','--value').strip(),'inactive')
            print('REAL Restore services: loaded AGH override left inactive: PASS',flush=True)
            run('systemctl','start',unit)
            run('systemctl','is-active','--quiet',unit)
            check_command('/bin/sleep', False)
            def actual_service():
                return run('systemctl','show',unit,'-p','MainPID','-p','ActiveState','-p','UnitFileState')
            before=actual_service()
            self.assertIn('ActiveState=active',before)
            self.assertIn('UnitFileState=disabled',before)
            refuse_return()
            self.assertEqual(actual_service(),before)
            # The active unit stays loaded while only the on-disk file changes.
            drop.write_text(harmless)
            check_command('/bin/sleep', False)
            refuse_return()
            self.assertEqual(actual_service(),before)
            print('REAL Restore services: active foreign AGH refused, PID and policy preserved: PASS',flush=True)
            self.assertTrue('path=/bin/sleep ;' in run('systemctl','show',unit,'-p','ExecStart','--value'))
            run('systemctl','stop',unit)
            drop.unlink()
            paths['AdGuardHome'].write_text(original)
            run('systemctl','daemon-reload')
            check_command(native, True)
            print('REAL AGH ExecStart base, harmless drop-in, spaced override, stale manager: PASS',flush=True)
            cases=[{'x-ui':('inactive',True),'nginx':('inactive',False),'mtr-backend':('active',False),
                    'certbot.timer':('inactive',False),'AdGuardHome':('inactive',False)},
                   {name:('failed' if name=='x-ui' else 'inactive' if name=='AdGuardHome' else 'active',True) for name in names},
                   {name:('inactive' if name=='AdGuardHome' else 'active',False) for name in names}]
            for expected in cases:
                with self.subTest(states=expected):
                    for name,(active,enabled) in expected.items():
                        run('systemctl','stop',units[name])
                        run('systemctl','enable' if enabled else 'disable',units[name])
                        if active=='failed':
                            marker=root/(name+'-fail');marker.touch()
                            failure=subprocess.run(['systemctl','start',units[name]],capture_output=True,timeout=30)
                            self.assertNotEqual(failure.returncode,0)
                            marker.unlink()
                        elif active=='active':run('systemctl','start',units[name])
                    result=apply('save_backup_services; printf "%s\\n" "$BACKUP_SERVICE_STATES"')
                    self.assertEqual(result.returncode,0,result.stderr)
                    saved=json.loads(result.stdout)
                    self.assertEqual(saved,{name:dict(active=active,enabled=enabled) for name,(active,enabled) in expected.items()})
                    (root/'meta.json').write_text(json.dumps(dict(adguard_home=True,service_states=saved)))
                    # Target state differs; Restore must use the archive, not current state.
                    for name in names[:-1]:
                        run('systemctl','stop',units[name]);run('systemctl','enable',units[name])
                        run('systemctl','start',units[name])
                    result=apply('load_restored_services; restore_service_states')
                    self.assertEqual(result.returncode,0,result.stderr)
                    for name,(active,enabled) in expected.items():
                        actual=subprocess.run(['systemctl','is-active',units[name]],capture_output=True,text=True,timeout=10)
                        self.assertEqual(actual.stdout.strip(),'active' if active=='active' else 'inactive')
                        actual=subprocess.run(['systemctl','is-enabled','--quiet',units[name]],timeout=10)
                        self.assertEqual(actual.returncode,0 if enabled else 1)
                    self.assertEqual(run('systemctl','show',units['AdGuardHome'],'-p','MainPID','--value').strip(),'0')
            saved['x-ui']=dict(active='active',enabled=True)
            (root/'meta.json').write_text(json.dumps(dict(adguard_home=True,service_states=saved)))
            run('systemctl','stop',units['x-ui']);(root/'x-ui-fail').touch()
            (root/'x-ui-attempt').unlink(missing_ok=True)
            result=apply('load_restored_services; restore_service_states')
            self.assertNotEqual(result.returncode,0,'Native start failure must propagate')
            self.assertIn('Cannot start x-ui',result.stderr)
            self.assertTrue((root/'x-ui-attempt').is_file(),'Native ExecStartPre fault point was not reached')
            self.doCleanups()
        print('REAL Backup/Restore service states: active/inactive/failed, enabled/disabled, stopped AGH, start failure: PASS',flush=True)

    def test_certbot_hooks_use_native_active_only_systemd_operations(self):
        if Path('/proc/1/comm').read_text().strip() != 'systemd':
            self.fail('Requires the existing disposable systemd VM')
        from certificate_fixtures import certificates, function, relocate
        run=lambda *a: subprocess.check_output(a,text=True,stderr=subprocess.STDOUT,timeout=30)
        units={'x-ui':'xui-certbot-fixture.service','nginx':'nginx-certbot-fixture.service'}
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);hook=certificates(root,extra=('vision.example',))
            cfg=root/'nginx.conf';cfg.write_text(f'pid {root}/nginx.pid;\nerror_log stderr;\nevents {{}}\nhttp {{}}\n')
            def cleanup():
                for unit in units.values():
                    subprocess.run(['systemctl','stop',unit],check=False,capture_output=True)
                    (Path('/run/systemd/system')/unit).unlink(missing_ok=True)
                    subprocess.run(['systemctl','reset-failed',unit],check=False,capture_output=True)
                run('systemctl','daemon-reload')
            self.addCleanup(cleanup)
            for service,unit in units.items():
                text=f'[Service]\nExecStartPre=/bin/sh -c "test ! -e {root}/{service}-fail"\nExecStart=/bin/sleep 600\n'
                if service=='nginx':text+=f'ExecReload=/bin/sh -c "test ! -e {root}/reload-fail"\n'
                (Path('/run/systemd/system')/unit).write_text(text)
            run('systemctl','daemon-reload')
            mapping='''systemctl() {
    local arg; local -a args=()
    for arg in "$@"; do
        case "$arg" in x-ui) arg=xui-certbot-fixture.service;; nginx) arg=nginx-certbot-fixture.service;; esac
        args+=("$arg")
    done
    command systemctl "${args[@]}"
}
nginx() { command nginx "$@" -p "$ROOT/" -c "$ROOT/nginx.conf"; }
'''
            env={**os.environ,'ROOT':str(root),'RENEWED_LINEAGE':str(root/'etc/letsencrypt/live/example.com')}
            def apply(path=hook):
                return subprocess.run(['bash','-c',mapping+'\nsource "$1"','fixture',str(path)],
                    env=env,capture_output=True,text=True,timeout=30)
            result=apply();self.assertEqual(result.returncode,0,result.stderr)
            for unit in units.values():self.assertNotEqual(subprocess.run(['systemctl','is-active','--quiet',unit]).returncode,0)
            for unit in units.values():run('systemctl','start',unit)
            invocation=lambda:run('systemctl','show',units['x-ui'],'-p','InvocationID','--value').strip()
            before=invocation();result=apply();self.assertEqual(result.returncode,0,result.stderr)
            self.assertNotEqual(invocation(),before,'Real try-restart must create a new service invocation')
            before=invocation();(root/'reload-fail').touch()
            result=apply();self.assertNotEqual(result.returncode,0);self.assertEqual(invocation(),before)
            (root/'reload-fail').unlink();(root/'x-ui-fail').touch()
            result=apply();self.assertNotEqual(result.returncode,0,'Native failed restart must propagate')
            (root/'x-ui-fail').unlink()
            run('systemctl','stop',units['nginx'])
            result=apply();self.assertEqual(result.returncode,0,result.stderr)
            self.assertNotEqual(subprocess.run(['systemctl','is-active','--quiet',units['x-ui']]).returncode,0)
            vision=root/'vision-hook'
            source=relocate(function('render_vision_hook'),root)
            vision.write_text(run('bash','-c',source+'\nrender_vision_hook vision.example'))
            env['RENEWED_LINEAGE']=str(root/'etc/letsencrypt/live/vision.example')
            result=apply(vision);self.assertEqual(result.returncode,0,result.stderr)
            self.assertNotEqual(subprocess.run(['systemctl','is-active','--quiet',units['x-ui']]).returncode,0)
            self.doCleanups()
        print('REAL systemd deploy: inactive preserved / active try-restart / reload and restart failures: PASS',flush=True)

    def test_verified_panel_native_sandbox_and_initial_configuration(self):
        if Path('/proc/1/comm').read_text().strip() != 'systemd':
            self.fail('Requires the existing disposable systemd VM')
        import stat
        import re
        from test_personal_xhttp import function, FIXTURE, ROOT, SOURCE
        from test_integrated_features import helper
        from release_contract import baseline
        run=lambda *args: subprocess.check_output(args,text=True,stderr=subprocess.STDOUT,timeout=90)
        certdir=Path('/root/cert/deploy.example'); certdir.mkdir(parents=True)
        cert,key=certdir/'fullchain.pem',certdir/'privkey.pem'
        run('openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1','-nodes','-days','1',
            '-subj','/CN=deploy.example','-addext','subjectAltName=DNS:deploy.example,IP:127.0.0.1',
            '-out',str(cert),'-keyout',str(key))
        # Fresh Hysteria2 uses its own REALITY certificate, independently of
        # the panel certificate exercised by the sandboxed HTTPS/API checks.
        reality=FIXTURE['reality_domain']
        reality_cert=Path('/etc/letsencrypt/live')/reality;reality_cert.mkdir(parents=True,exist_ok=True)
        run('openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1','-nodes','-days','1',
            '-subj','/CN='+reality,'-addext','subjectAltName=DNS:'+reality,
            '-out',str(reality_cert/'fullchain.pem'),'-keyout',str(reality_cert/'privkey.pem'))
        Path('/etc/x-ui').mkdir(exist_ok=True); Path('/var/log/x-ui').mkdir(exist_ok=True)
        env={**os.environ,**FIXTURE,'PANEL_TAG':baseline()['version'],'PANEL_ARCHIVE':'/opt/xui-ci/panel.tar.gz',
             'XUIDB':'/etc/x-ui/x-ui.db','config_username':'integration','config_password':'temporary-fixture-password'}
        stage = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (stage/'inbounds.py').write_bytes((ROOT/'assets/inbounds/managed.py').read_bytes())
        env['PANEL_STAGE'] = str(stage)
        code='msg_ok() { :; }; msg_err() { echo "$*" >&2; }; _arch() { echo amd64; }; country_flag() { echo 🌐; }; x-ui() { :; };\n'
        code+='\n'.join(function(n) for n in ('gen_random_string','_panel_initial_config','install_panel'))
        # JSON closing braces inside SQL heredocs are not Bash function ends.
        configure=re.search(r'^configure_xui_db\(\).*?^}\n\n#',SOURCE,re.M|re.S).group().removesuffix('\n\n#')
        code+='\n'+configure
        subprocess.run(['bash','-n','-c',code],check=True,capture_output=True,text=True)
        result=subprocess.run(['bash','-eu','-c',code+'\ninstall_panel && configure_xui_db'],env=env,capture_output=True,text=True,timeout=90)
        self.assertEqual(result.returncode,0,result.stderr)
        run('systemd-analyze','verify','/etc/systemd/system/x-ui.service')
        self.addCleanup(lambda: subprocess.run(['systemctl','stop','x-ui'],check=False))
        run('systemctl','start','x-ui')
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            try:
                response=run('curl','-q','-fsS','--cacert',str(cert),'--connect-timeout','2','--max-time','3',f'https://127.0.0.1:{FIXTURE["panel_port"]}/{FIXTURE["panel_path"]}/')
                if response: break
            except subprocess.CalledProcessError: pass
            time.sleep(.1)
        else: self.fail('Sandboxed panel HTTPS not ready: '+run('journalctl','-u','x-ui','--no-pager','-n','40'))
        run('systemctl','is-active','--quiet','x-ui')
        props=dict(line.split('=',1) for line in run('systemctl','show','x-ui','-p','ProtectSystem','-p','ProtectHome','-p','NoNewPrivileges','-p','SystemCallFilter','-p','SystemCallErrorNumber','-p','ReadWritePaths','-p','CapabilityBoundingSet').splitlines())
        self.assertEqual(props['ProtectSystem'],'full'); self.assertEqual(props['ProtectHome'],'read-only')
        self.assertEqual(props['NoNewPrivileges'],'yes')
        self.assertEqual(props['SystemCallErrorNumber'],'1')  # EPERM, as applied by PID 1.
        # Compare against PID 1's own compilation of the exact upstream policy;
        # CLI group dumps vary by systemd version and implicit @default rules.
        reference='xui-ci-filter-reference.service'
        run('systemd-run','--quiet','--unit='+reference,'-p','SystemCallFilter=@system-service',
            '-p','SystemCallArchitectures=native','-p','NoNewPrivileges=yes','/bin/sleep','60')
        self.addCleanup(lambda: subprocess.run(['systemctl','stop',reference],check=False))
        expected=run('systemctl','show',reference,'-p','SystemCallFilter','--value').strip()
        self.assertTrue(expected,'Reference seccomp allowlist missing')
        self.assertFalse(expected.startswith('~'),'Expected an allowlist')
        self.assertEqual(set(props['SystemCallFilter'].split()),set(expected.split()))
        run('systemctl','stop',reference)
        pid=run('systemctl','show','x-ui','-p','MainPID','--value').strip()
        status=Path('/proc/'+pid+'/status').read_text()
        self.assertRegex(status,r'(?m)^Seccomp:\s+2$')
        self.assertRegex(status,r'(?m)^NoNewPrivs:\s+1$')
        writable={p.removeprefix('-') for p in props['ReadWritePaths'].split()}
        self.assertTrue({'/etc/x-ui','/usr/local/x-ui','/var/log/x-ui'} <= writable)
        self.assertTrue(writable.isdisjoint({'/usr','/etc','/root'}))
        self.assertEqual(set(props['CapabilityBoundingSet'].lower().split()),{'cap_dac_override','cap_net_admin','cap_net_bind_service','cap_net_raw'})
        with tempfile.TemporaryDirectory() as directory:
            panel=helper('amneziawg').Panel(f'https://127.0.0.1:{FIXTURE["panel_port"]}/{FIXTURE["panel_path"]}/','integration','temporary-fixture-password',directory,('--cacert',str(cert)))
            inbound=panel.create('deploy.example')
            # Upstream starts an AWG instance only once it has an enabled peer.
            panel.request('panel/api/clients/add',{'client':{'email':'sandbox-integration','enable':True},
                                                  'inboundIds':[inbound['id']]})
        for restarted in (False,True):
            if restarted: run('systemctl','restart','x-ui')
            deadline=time.monotonic()+45
            while time.monotonic()<deadline:
                sock=Path('/dev/shm/uds2023.sock')
                listeners=run('ss','-H','-lntup')
                if sock.exists() and stat.S_ISSOCK(sock.stat().st_mode) and 'uds2023.sock' in run('ss','-H','-lxnp') and 'xray' in listeners and any(':443 ' in line and line.startswith('udp') for line in listeners.splitlines()) and any(':8443 ' in line and line.startswith('udp') and 'x-ui' in line for line in listeners.splitlines()):
                    break
                time.sleep(.1)
            else: self.fail('Sandboxed Xray/UDS/Hysteria2/AWG not ready: '+run('journalctl','-u','x-ui','--no-pager','-n','40'))
        self.assertEqual(run('sqlite3','/etc/x-ui/x-ui.db','PRAGMA quick_check;').strip(),'ok')
        print('REAL baseline CLI → production SQL/cert → sandboxed HTTPS/Xray/UDS/Hysteria2/AWG/restart: PASS',flush=True)

    def test_real_security_strict_tls_and_rollback(self):
        if Path('/proc/1/comm').read_text().strip() != 'systemd':
            self.fail('Requires real systemd PID 1 in a disposable VM; never mocked PASS')
        from test_integrated_features import helper
        security = helper('security')
        run = lambda *args: subprocess.check_output(args, text=True, stderr=subprocess.STDOUT, timeout=90)
        unit = 'fail2ban.service'
        timers = ('apt-daily.timer', 'apt-daily-upgrade.timer')
        def reset_units(*units):
            # Independent cases must not share a consumed start budget. Preserve
            # native unit limits and every within-operation failure/rollback.
            for name in units:
                try:
                    run('systemctl', 'reset-failed', name)
                except subprocess.CalledProcessError as error:
                    # systemd can unload a stopped unit, including its counters.
                    if f'Unit {name} not loaded.' not in error.output:
                        raise

        def configure_scenario():
            reset_units(unit, *timers)
            return security.configure()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); cert, key = root/'cert.pem', root/'key.pem'
            run('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                '-subj', '/CN=Test DNS CA', '-addext', 'subjectAltName=DNS:one.one.one.one,DNS:dns.google,IP:127.0.0.1',
                '-addext', 'basicConstraints=critical,CA:TRUE', '-out', str(cert), '-keyout', str(key))
            ca = Path('/usr/local/share/ca-certificates/xui-ci-dot.crt'); ca.write_bytes(cert.read_bytes())
            # Offline fixture trusts its generated CA only. Avoid hashing every
            # public CA under TCG; hostname/chain verification stays real.
            Path('/etc/ca-certificates.conf').write_text('')
            run('update-ca-certificates','--fresh')
            # getaddrinfo/resolved need a non-loopback configured address. A
            # guest-only dummy interface supplies it without any outside network.
            run('modprobe','dummy')
            run('ip','link','add','xui-test','type','dummy')
            run('ip','address','add','192.0.2.10/24','dev','xui-test')
            run('ip','link','set','xui-test','up')
            seen, errors, stop = [], [], threading.Event()
            fail_tls=threading.Event()
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); context.load_cert_chain(cert, key)
            servers = []
            for ip in ('1.1.1.1', '1.0.0.1', '8.8.8.8', '8.8.4.4'):
                run('ip', 'address', 'add', ip+'/32', 'dev', 'lo')
                listener = socket.socket(); listener.bind((ip, 853)); listener.listen(); listener.settimeout(.5)
                servers.append(listener)
                def serve(listener=listener):
                    while not stop.is_set():
                        try:
                            conn, _ = listener.accept()
                        except socket.timeout: continue
                        except OSError: return
                        def answer(conn=conn):
                            try:
                                if fail_tls.is_set():
                                    conn.close(); return
                                with context.wrap_socket(conn, server_side=True) as tls:
                                    tls.settimeout(5)
                                    while not stop.is_set():
                                        size = tls.recv(2)
                                        if not size: break
                                        if len(size)!=2: raise ValueError('Short DNS length')
                                        count = struct.unpack('!H', size)[0]; packet = b''
                                        while len(packet)<count: packet += tls.recv(count-len(packet))
                                        if stop.is_set(): break
                                        end=12
                                        while packet[end]: end += packet[end]+1
                                        end += 5
                                        typ=struct.unpack('!H', packet[end-4:end-2])[0]
                                        question=packet[12:end]
                                        addr=socket.inet_aton('203.0.113.7') if typ==1 else socket.inet_pton(socket.AF_INET6, '2001:db8::7') if typ==28 else None
                                        response=packet[:2]+struct.pack('!HHHHH',0x8180,1,int(addr is not None),0,0)+question
                                        if addr: response += b'\xc0\x0c'+struct.pack('!HHIH',typ,1,1,len(addr))+addr
                                        seen.append((tls.version(), question))
                                        tls.sendall(struct.pack('!H',len(response))+response)
                            except (OSError, ssl.SSLError): pass
                            except Exception as exc: errors.append(str(exc))
                        threading.Thread(target=answer, daemon=True).start()
                threading.Thread(target=serve, daemon=True).start()
            self.addCleanup(stop.set)
            for listener in servers: self.addCleanup(listener.close)
            with socket.create_connection(('1.1.1.1',853),timeout=5) as plain:
                with ssl.create_default_context().wrap_socket(plain,server_hostname='one.one.one.one') as tls:
                    self.assertIn(tls.version(),('TLSv1.2','TLSv1.3'))
            # Start from the reported minimum VPS state, not a prepared resolver.
            self.assertFalse(Path('/etc/resolv.conf').is_symlink())
            original_dns=Path('/etc/resolv.conf').read_bytes()
            self.assertEqual(original_dns,b'nameserver 8.8.4.4\nnameserver 8.8.8.8\nnameserver 2001:4860:4860::8844\nnameserver 2001:4860:4860::8888\n')
            original_policy=Path('/etc/systemd/resolved.conf').read_bytes()
            self.assertEqual(original_policy,b'[Resolve]\nDNS=8.8.4.4 8.8.8.8 2001:4860:4860::8844 2001:4860:4860::8888\n')
            original_network=Path('/etc/network/interfaces').read_bytes()
            self.assertIn(b'dns-nameservers 8.8.8.8 2001:4860:4860::8888',original_network)
            self.assertFalse(Path('/usr/bin/resolvectl').exists())
            self.assertFalse(Path('/usr/sbin/ufw').exists())
            self.assertEqual(run('dpkg-query','-W','-f=${Status}','systemd-resolved'),'deinstall ok config-files')
            run('systemctl','enable','--now','ssh.socket')
            with socket.create_connection(('127.0.0.1',22),timeout=5) as ssh:
                self.assertTrue(ssh.recv(200).startswith(b'SSH-2.0-'))
            self.assertEqual(run('systemctl','is-active','ssh.service','ssh.socket').splitlines(),['active','active'])
            # Original plain external DNS works before takeover and after rollback.
            from test_real_services import question
            plain_servers=[]; plain_seen=[]; plain_stop=threading.Event()
            self.addCleanup(plain_stop.set)
            run('ip','address','add','9.9.9.9/32','dev','lo')
            for ip in ('8.8.8.8','8.8.4.4','9.9.9.9'):
                udp=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); udp.bind((ip,53)); udp.settimeout(.5)
                plain_servers.append(udp); self.addCleanup(udp.close)
                def answer_plain(udp=udp):
                    while not plain_stop.is_set():
                        try: packet,peer=udp.recvfrom(4096)
                        except socket.timeout: continue
                        except OSError: return
                        end=12
                        while packet[end]: end+=packet[end]+1
                        end+=5; kind=struct.unpack('!H',packet[end-4:end-2])[0]
                        response=packet[:2]+struct.pack('!HHHHH',0x8180,1,int(kind==1),0,0)+packet[12:end]
                        if kind==1: response+=b'\xc0\x0c'+struct.pack('!HHIH',1,1,1,4)+socket.inet_aton('203.0.113.7')
                        plain_seen.append(packet); udp.sendto(response,peer)
                threading.Thread(target=answer_plain,daemon=True).start()
            # Public DNS stand-ins exist only inside this offline VM.
            production_command=security.command
            plain_at_restart=[]
            def command(*args,**kwargs):
                if args==('systemctl','restart','systemd-resolved.service'):
                    plain_at_restart.append(len(plain_seen))
                result=production_command(*args,**kwargs)
                return result
            security.command=command
            # An offline local APT repository contains real distro resolved/UFW
            # packages and two tiny upgrade/retention packages. No host upgrade.
            run('dpkg','-i','/opt/xui-ci/apt/xui-ci-upgrade-1.deb','/opt/xui-ci/apt/xui-ci-retained-1.deb')
            sources=root/'sources.list'; sources.write_text('deb [trusted=yes] file:/opt/xui-ci/apt ./\n')
            apt_boot=root/'apt.conf'; apt_boot.write_text(f'Dir::Etc::sourcelist "{sources}"; Dir::Etc::sourceparts "{root}/absent";')
            os.environ['APT_CONFIG']=str(apt_boot)
            self.addCleanup(os.environ.pop,'APT_CONFIG',None)
            # Docker disables periodic APT in its image, unlike native distro
            # defaults. Prove preflight accepts it, then use a native numeric
            # provider drop-in so the production managed file takes precedence.
            disabled = Path('/etc/apt/apt.conf.d/docker-disable-periodic-update')
            if disabled.exists():
                security.preflight()
                disabled.unlink()
            disabled=Path('/etc/apt/apt.conf.d/20ci-disabled-periodic')
            disabled_policy=b'APT::Periodic::Enable "0";\nAPT::Periodic::Update-Package-Lists "0";\nAPT::Periodic::Unattended-Upgrade "0";\n'
            disabled.write_bytes(disabled_policy)
            self.addCleanup(disabled.unlink,missing_ok=True)
            stock_origins = security.apt_origins(run('apt-config', 'dump'))
            self.assertTrue(stock_origins, 'Native unattended-upgrades defaults missing')
            admin = Path('/etc/apt/apt.conf.d/51ci-additional-security')
            admin.write_text('Unattended-Upgrade::Origins-Pattern { "origin=Provider,label=Provider-Security"; };\n')
            self.addCleanup(admin.unlink, missing_ok=True)
            expected_origins = security.apt_origins(run('apt-config', 'dump'))
            self.assertTrue(stock_origins <= expected_origins)
            files_before = {str(p): p.read_bytes() for p in Path('/etc/apt/apt.conf.d').glob('*') if p.is_file()}
            prepared_os=security.preflight()
            self.assertEqual({str(p): p.read_bytes() for p in Path('/etc/apt/apt.conf.d').glob('*') if p.is_file()}, files_before)
            effective = run('/usr/sbin/sshd', '-T')
            before = {p: p.read_bytes() for p in Path('/etc/ssh').rglob('*') if p.is_file()}
            from test_personal_xhttp import function
            shell='\n'.join(function(n) for n in ('apt_system','ensure_sshd_runtime_dir','check_systemd_manager','preflight_base_os','verify_base_os','prepare_base_os'))
            run('bash','-eu','-c','msg_err() { echo "$*" >&2; }; msg_warn() { echo "$*"; };\n'+shell+'\npreflight_base_os; prepare_base_os')
            self.assertEqual(run('dpkg-query','-W','-f=${Version}','xui-ci-upgrade'),'2')
            self.assertTrue(run('dpkg-query','-W','-f=${db:Status-Abbrev}','xui-ci-retained').startswith('ii'))
            self.assertTrue(Path('/usr/sbin/ufw').exists())
            self.assertTrue(run('ufw','status').startswith('Status: inactive'))
            self.assertFalse(Path('/usr/bin/resolvectl').exists())
            # Install actual resolved, make strict TLS query fail, and require a
            # verified return to the original regular file and working libc DNS.
            fail_tls.set()
            try: failed=security.prepare_dns()
            finally: fail_tls.clear()
            self.assertEqual(failed['status'],'failed_rolled_back',failed)
            self.assertFalse(Path('/etc/resolv.conf').is_symlink())
            self.assertEqual(Path('/etc/resolv.conf').read_bytes(),original_dns)
            self.assertIn('203.0.113.7',run('getent','ahosts','debian.org'))
            self.assertEqual(Path('/etc/systemd/resolved.conf').read_bytes(),original_policy)
            self.assertEqual(Path('/etc/network/interfaces').read_bytes(),original_network)
            # Failed DoT with verified native DNS recovery cannot block the
            # independently requested APT timers and SSH jail.
            run('systemctl', 'disable', '--now', unit)
            independent=security.Transaction()
            workers = ('apt-daily.service', 'apt-daily-upgrade.service', 'unattended-upgrades.service')
            try:
                # HostUp fixture: both vendor timers are permanently masked.
                run('systemctl', 'disable', '--now', *timers)
                run('systemctl', 'mask', *timers)
                security.preflight()
                for timer in timers:
                    self.assertEqual(security.command('systemctl', 'is-enabled', timer, check=False), 'masked')
                fail_tls.set()
                independent_result=configure_scenario()
                self.assertEqual(independent_result['status'],'configured',independent_result)
                self.assertEqual(independent_result['apt'],'configured')
                self.assertEqual(independent_result['fail2ban'],'configured')
                self.assertEqual(Path('/etc/resolv.conf').read_bytes(),original_dns)
                security.verify_fail2ban([22])
                security.verify_apt(prepared_os,expected_origins)

                # The timers can be active while their target services are masked.
                run('systemctl', 'mask', workers[0], workers[2])
                run('systemctl', 'mask', '--runtime', workers[1])
                for timer in timers:
                    run('systemctl', 'is-active', '--quiet', timer)
                workers_result = configure_scenario()
                self.assertEqual(workers_result['apt'], 'configured', workers_result)
                security.verify_apt(prepared_os, expected_origins)

                # Failure after activation must restore both mask layers, including
                # the hidden timer enablement and the original files.
                run('systemctl', 'stop', *timers)
                run('systemctl', 'disable', timers[1])
                run('systemctl', 'enable', '--runtime', timers[1])
                run('systemctl', 'mask', timers[0], workers[0])
                run('systemctl', 'mask', '--runtime', *timers, workers[1])
                previous = {Path(name): Path(name).read_bytes() for name in security.FILES[1:4]}
                policy = Path(security.FILES[1])
                previous[policy] += b'// previous managed configuration\n'
                policy.write_bytes(previous[policy])
                verify_apt = security.verify_apt
                def fail_apt(*args):
                    verify_apt(*args)
                    raise ValueError('controlled APT verification failure')
                security.verify_apt = fail_apt
                try:
                    failed = configure_scenario()
                finally:
                    security.verify_apt = verify_apt
                self.assertEqual(failed['apt'], 'failed_rolled_back', failed)
                self.assertIn(failed['fail2ban'], ('configured', 'preserved'))
                self.assertTrue(any('controlled APT verification failure' in w for w in failed['warnings']))
                self.assertEqual({p: p.read_bytes() for p in previous}, previous)
                for timer in timers:
                    self.assertEqual(security.command('systemctl', 'is-active', timer, check=False), 'inactive')
                self.assertTrue(Path('/etc/systemd/system/timers.target.wants', timers[0]).is_symlink())
                self.assertTrue(Path('/run/systemd/system/timers.target.wants', timers[1]).is_symlink())
                self.assertFalse(Path('/etc/systemd/system/timers.target.wants', timers[1]).is_symlink())
                for directory, masked in (('/etc', (timers[0], workers[0])),
                                          ('/run', (*timers, workers[1]))):
                    for masked_unit in masked:
                        self.assertEqual(os.readlink(Path(directory, 'systemd/system', masked_unit)), '/dev/null')
                repeated = configure_scenario()
                self.assertEqual(repeated['apt'], 'configured', repeated)
                security.verify_apt(prepared_os, expected_origins)
            finally:
                fail_tls.clear()
                run('systemctl', 'unmask', *timers, *workers)
                run('systemctl', 'unmask', '--runtime', *timers, *workers)
                run('systemctl', 'disable', '--runtime', timers[1])
                independent.rollback(); independent.temp.cleanup()
            print('REAL DoT failure / verified original DNS / independent Fail2ban and APT: PASS',flush=True)
            # Reproduce the administrator's sshd.local with native Fail2ban.
            managed = Path(security.FILES[0])
            custom = managed.with_name('sshd.local')
            self.assertFalse(custom.exists() or custom.is_symlink())
            self.assertFalse(managed.exists() or managed.is_symlink())
            preserved_snapshot = security.Transaction(files=security.FILES[:4], services=security.SERVICES[:3])
            self.addCleanup(preserved_snapshot.temp.cleanup)
            try:
                original_jail = (b'[sshd]\nenabled = true\nmaxretry = 3\nfindtime = 120m\nbantime = 4w\n'
                                 b'backend = systemd\nbanaction = nftables[type=multiport]\n')
                custom.write_bytes(original_jail)
                reset_units(unit)
                run('systemctl', 'enable', '--now', unit)
                # Type=simple reports active before the Fail2ban socket is ready.
                status = ('fail2ban-client', 'status', 'sshd')
                deadline = time.monotonic() + 10
                while subprocess.run(status, capture_output=True, timeout=10).returncode != 0:
                    if time.monotonic() >= deadline:
                        self.fail('Administrator SSH jail did not start')
                    time.sleep(.1)
                expected_jail = {'maxretry': '3', 'findtime': '7200', 'bantime': '2419200'}
                for name, value in expected_jail.items():
                    self.assertEqual(run('fail2ban-client', 'get', 'sshd', name).strip(), value)
                invocation = ('systemctl', 'show', unit, '-p', 'InvocationID', '--value')
                invocation_id = run(*invocation).strip()
                self.assertRegex(invocation_id, r'^(?!0{32}$)[0-9a-f]{32}$')
                reset_units(*timers)
                preserved = security.configure()
                self.assertEqual(run(*invocation).strip(), invocation_id)
                self.assertEqual(preserved['status'], 'configured', preserved)
                self.assertEqual(preserved['fail2ban'], 'preserved', preserved)
                self.assertEqual(preserved['apt'], 'configured', preserved)
                security.verify_apt(prepared_os, expected_origins)
                self.assertEqual(run('systemctl', 'is-active', unit).strip(), 'active')
                self.assertEqual(run('systemctl', 'is-enabled', unit).strip(), 'enabled')
                run(*status)
                for name, value in expected_jail.items():
                    self.assertEqual(run('fail2ban-client', 'get', 'sshd', name).strip(), value)
                self.assertEqual(custom.read_bytes(), original_jail)
                self.assertFalse(managed.exists() or managed.is_symlink())
            finally:
                custom.unlink(missing_ok=True)
                preserved_snapshot.rollback()
            print('REAL administrator SSH jail / unchanged invocation and settings / independent APT: PASS', flush=True)
            # A different provider also passes real preparation and round-trip
            # rollback; no Google/Cloudflare ownership classification remains.
            other_dns=b'nameserver 9.9.9.9\n'
            Path('/etc/resolv.conf').write_bytes(other_dns)
            other_checkpoint=root/'other-dns-checkpoint'
            other=security.prepare_dns(state=other_checkpoint)
            self.assertEqual(other['status'],'configured',other)
            self.assertEqual(len(plain_seen),plain_at_restart[-1],'Plaintext DNS after provider takeover')
            restored=security.rollback_dns_checkpoint(other_checkpoint)
            self.assertEqual(restored['status'],'failed_rolled_back',restored)
            self.assertEqual(Path('/etc/resolv.conf').read_bytes(),other_dns)
            self.assertIn('203.0.113.7',run('getent','ahosts','debian.org'))
            Path('/etc/resolv.conf').write_bytes(original_dns)
            print('REAL other provider DNS / strict DoT / original DNS rollback: PASS',flush=True)
            # Package remains installed by design; remove it only in this VM to
            # recreate the original missing-package state for the success path.
            run('dpkg','-r','systemd-resolved')
            dns_checkpoint=root/'dns-checkpoint'
            success=security.prepare_dns(state=dns_checkpoint)
            self.assertEqual(success['status'],'configured',success)
            security.preflight()
            self.assertEqual(Path('/etc/systemd/resolved.conf').read_bytes(),original_policy)
            self.assertEqual(Path('/etc/network/interfaces').read_bytes(),original_network)
            self.assertTrue(seen,'No authenticated TLS query during preparation')
            self.assertEqual(len(plain_seen),plain_at_restart[-1],'Plaintext DNS after strict preparation')
            print('REAL minimal OS / residual resolved.conf preserved / full upgrade / missing UFW / DNS preparation and rollback: PASS',flush=True)
            # Snapshot before applying the production security function, restore afterwards.
            snapshot = security.Transaction()
            self.addCleanup(snapshot.temp.cleanup)
            capture = subprocess.Popen(['tcpdump','-i','lo','-n','-U','-w',str(root/'dns.pcap'),
                        'dst port 53 and (dst host 1.1.1.1 or dst host 1.0.0.1 or dst host 8.8.8.8 or dst host 8.8.4.4)'],
                        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                result = configure_scenario()
                self.assertEqual(disabled.read_bytes(),disabled_policy)
                if result['status'] != 'configured': print('TLS queries observed:',len(seen),'server errors:',errors,flush=True)
                self.assertEqual(result['status'], 'configured', result)
                self.assertEqual(result['apt'], 'configured')
                self.assertEqual(result['fail2ban'], 'configured')
                self.assertTrue(expected_origins <= security.apt_origins(run('apt-config','dump')))
                self.assertEqual(admin.read_text(),'Unattended-Upgrade::Origins-Pattern { "origin=Provider,label=Provider-Security"; };\n')
                self.assertTrue(seen, 'No actual TLS DNS query observed')
                self.assertFalse(errors, errors)
                self.assertTrue(all(version in ('TLSv1.2','TLSv1.3') for version,_ in seen))
                self.assertEqual(run('/usr/sbin/sshd','-T'), effective)
                self.assertEqual({p:p.read_bytes() for p in before}, before)
                for name,value in (('maxretry','5'),('findtime','1800'),('bantime','3600')):
                    self.assertEqual(run('fail2ban-client','get','sshd',name).strip(),value)
                run('fail2ban-client','status','sshd')
                # Run real AGH alongside strict resolved, with a trusted offline
                # HTTPS DNS upstream. Neither system DNS nor AGH uses the other.
                from test_real_services import question
                doh_queries=[]
                class DoH(BaseHTTPRequestHandler):
                    def do_POST(handler):
                        packet=handler.rfile.read(int(handler.headers['Content-Length']))
                        handler.answer(packet)
                    def do_GET(handler):
                        encoded=parse_qs(urlsplit(handler.path).query)['dns'][0]
                        handler.answer(base64.urlsafe_b64decode(encoded+'='*(-len(encoded)%4)))
                    def answer(handler,packet):
                        doh_queries.append(packet)
                        end=12
                        while packet[end]: end+=packet[end]+1
                        end+=5; kind=struct.unpack('!H',packet[end-4:end-2])[0]
                        response=packet[:2]+struct.pack('!HHHHH',0x8180,1,int(kind==1),0,0)+packet[12:end]
                        if kind==1: response+=b'\xc0\x0c'+struct.pack('!HHIH',1,1,60,4)+socket.inet_aton('203.0.113.7')
                        handler.send_response(200); handler.send_header('Content-Type','application/dns-message')
                        handler.send_header('Content-Length',str(len(response))); handler.end_headers(); handler.wfile.write(response)
                    def log_message(handler,*args): pass
                doh=ThreadingHTTPServer(('127.0.0.1',0),DoH)
                doh.socket=context.wrap_socket(doh.socket,server_side=True)
                threading.Thread(target=doh.serve_forever,daemon=True).start()
                self.addCleanup(doh.server_close); self.addCleanup(doh.shutdown)
                agh_config=root/'AdGuardHome.yaml'
                agh_config.write_text(json.dumps({'schema_version':34,'http':{'address':'127.0.0.1:8383'},
                    'dns':{'bind_hosts':['127.0.0.1'],'port':53,'upstream_dns':[f'https://127.0.0.1:{doh.server_port}/dns-query'],
                           'bootstrap_dns':[],'cache_size':4096},'filters':[],'tls':{'enabled':False}}))
                agh_log=open(root/'agh.log','wb'); self.addCleanup(agh_log.close)
                agh=subprocess.Popen(['/opt/xui-ci/AdGuardHome','-c',str(agh_config),'-w',str(root), '--no-check-update'],
                                     stdout=agh_log,stderr=agh_log)
                def stop_agh():
                    if agh.poll() is None: agh.terminate(); agh.wait(timeout=20)
                self.addCleanup(stop_agh)
                with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as dns:
                    dns.settimeout(2)
                    for attempt in range(15):
                        self.assertIsNone(agh.poll(),'Real AGH exited before DNS readiness: '+(root/'agh.log').read_text())
                        dns.sendto(question('adguard.example'),('127.0.0.1',53))
                        try: reply=dns.recv(4096); break
                        except socket.timeout:
                            if attempt==14: raise
                    self.assertTrue(doh_queries,'AGH did not reach its trusted HTTPS upstream: '+(root/'agh.log').read_text())
                    self.assertEqual(reply[-4:],socket.inet_aton('203.0.113.7'),(root/'agh.log').read_text())
                before_dot,before_doh=len(seen),len(doh_queries)
                run('resolvectl','query','--cache=no','system-with-adguard.example')
                self.assertGreater(len(seen),before_dot)
                self.assertEqual(len(doh_queries),before_doh,'System resolved unexpectedly routed into AGH')
                for link_domain in ('tech0.ru','~corp.example'):
                    link_dns='8.8.8.8'
                    run('resolvectl','dns','xui-test',link_dns)
                    run('resolvectl','domain','xui-test',link_domain)
                    run('resolvectl','default-route','xui-test','yes')
                    before_tls=len(seen)
                    restarts=len(plain_at_restart)
                    route_result=configure_scenario()
                    security.verify_dns()
                    self.assertEqual(len(plain_at_restart),restarts,'Final Security step restarted prepared DNS')
                    self.assertEqual(route_result['status'],'configured',route_result)
                    self.assertGreater(len(seen),before_tls,'No actual TLS DNS query with retained link policy')
                    self.assertTrue(any('link/VPN' in w and 'unencrypted' in w for w in success['warnings']))
                    self.assertIn(link_domain,run('resolvectl','domain','xui-test'))
                    self.assertIn(link_dns,run('resolvectl','dns','xui-test'))
                    self.assertIn('yes',run('resolvectl','default-route','xui-test'))
                    self.assertIsNone(agh.poll())
                    self.assertEqual({p:p.read_bytes() for p in before},before)
                # A provider's loopback DNS is a link server, not a global DNS.
                run('resolvectl','dns','xui-test','127.0.0.1')
                before_tls=len(seen)
                security.verify_dns()
                self.assertGreater(len(seen),before_tls,'No actual TLS DNS query with retained loopback link DNS')
                self.assertIn('127.0.0.1',run('resolvectl','dns','xui-test'))
                self.assertIsNone(agh.poll())
                run('resolvectl','revert','xui-test')
                print('REAL AdGuard Home HTTPS upstream + global DoT / provider search / VPN route preservation: PASS',flush=True)
                # A controlled failure of the real Fail2ban restart must
                # preserve already functioning DoT and APT timers.
                restart_failure=[False]
                def fail_jail(*args,**kwargs):
                    if args==('systemctl','restart','fail2ban.service') and not restart_failure[0]:
                        restart_failure[0]=True
                        raise ValueError('controlled Fail2ban restart failure')
                    return command(*args,**kwargs)
                security.command=fail_jail
                try: partial=configure_scenario()
                finally: security.command=command
                self.assertTrue(restart_failure[0])
                self.assertEqual(partial['status'],'partial',partial)
                self.assertEqual(partial['fail2ban'],'failed_rolled_back',partial)
                self.assertEqual(partial['apt'],'configured',partial)
                security.verify_dns(); security.verify_apt(prepared_os,expected_origins)
                security.verify_fail2ban([22])
                print('REAL independent Fail2ban failure / own rollback / DoT and APT retained: PASS',flush=True)
                # Real socket activation overrides sshd's configured port. This
                # fixture changes only its socket; production must merely detect it.
                socket_drop = Path('/etc/systemd/system/ssh.socket.d/99-xui-ci.conf')
                socket_drop.parent.mkdir(exist_ok=True)
                socket_drop.write_text('[Socket]\nListenStream=\nListenStream=127.0.0.1:2222\n')
                run('systemctl','stop','ssh.socket','ssh.service')
                run('systemctl','daemon-reload')
                run('systemctl','enable','--now','ssh.socket')
                with socket.create_connection(('127.0.0.1',2222),timeout=5) as ssh:
                    self.assertTrue(ssh.recv(200).startswith(b'SSH-2.0-'))
                self.assertEqual(configure_scenario()['status'],'configured')
                self.assertEqual(security.ssh_ports(effective,run('systemctl','show','ssh.socket','-p','Listen','--value')),[2222])
                self.assertIn('2222',run('fail2ban-client','-d'))
                self.assertEqual(run('/usr/sbin/sshd','-T'),effective)
                # Real socket state, private UFW recorder: never enable the
                # guest's firewall or modify its SSH policy for this regression.
                firewall=root/'firewall-calls'
                mock='ufw() { echo "$*" >> "$FIREWALL_LOG"; [[ "$*" != status ]] || echo "Status: inactive"; }; msg_err() { echo "$*" >&2; };\n'
                subprocess.run(['bash','-eu','-c',mock+function('setup_firewall')+'\nsetup_firewall'],check=True,capture_output=True,text=True,timeout=15,
                    env={**os.environ,'SSH_CONNECTION':'','INSTALL_SECURITY':'n','FIREWALL_LOG':str(firewall)})
                calls=firewall.read_text().splitlines()
                self.assertIn('allow 2222/tcp',calls); self.assertNotIn('allow 22/tcp',calls)
                self.assertLess(calls.index('allow 2222/tcp'),calls.index('--force enable'))
                # No silent downgrade when authenticated TLS endpoints become unavailable.
                stop.set()
                for listener in servers: listener.close()
                run('resolvectl','flush-caches')
                failure = subprocess.run(['timeout','20','resolvectl','query','--cache=no','unavailable.example'],capture_output=True)
                self.assertNotEqual(failure.returncode,0)
                capture.terminate(); capture.wait(timeout=10)
                snapshot.rollback()
                self.assertEqual(run('/usr/sbin/sshd','-T'),effective)
                # A late unavailable TLS upstream does not couple final APT/SSH
                # setup to DNS. Explicit DNS recovery still uses its checkpoint.
                failed = configure_scenario()
                self.assertEqual(failed['status'],'configured',failed)
                self.assertEqual(failed['apt'],'configured',failed)
                self.assertEqual(failed['fail2ban'],'configured',failed)
                self.assertTrue(all(Path(name).is_file() for name in security.FILES[:-1]))
                self.assertEqual(Path(security.FILES[-1]).read_text(),security.DOT)
                self.assertEqual(os.readlink('/etc/resolv.conf'),'/run/systemd/resolve/stub-resolv.conf')
                self.assertEqual(run('/usr/sbin/sshd','-T'),effective)
                restored=security.rollback_dns_checkpoint(dns_checkpoint)
                self.assertEqual(restored['status'],'failed_rolled_back',restored)
                self.assertFalse(Path('/etc/resolv.conf').is_symlink())
                self.assertEqual(Path('/etc/resolv.conf').read_bytes(),original_dns)
                self.assertEqual(Path('/etc/systemd/resolved.conf').read_bytes(),original_policy)
                self.assertIn('203.0.113.7',run('getent','ahosts','debian.org'))
                print('REAL late TLS failure: original pre-install DNS checkpoint restored and libc resolution works: PASS',flush=True)
            finally:
                if capture.poll() is None: capture.terminate(); capture.wait(timeout=10)
                if any((Path(name)).exists() for name in security.FILES): snapshot.rollback()
            plaintext = subprocess.check_output(['tcpdump','-nn','-r',str(root/'dns.pcap')],text=True,stderr=subprocess.DEVNULL,timeout=20)
            self.assertEqual(plaintext.strip(),'','Plaintext DNS reached an upstream')
            print('REAL systemd / sshd jail / timers / authenticated TLS DNS / no plaintext / rollback: PASS')
            # Persist only the tested policy into the next disposable boot. This
            # is not a full VPS recovery/reboot acceptance claim.
            for filename,text in ((security.FILES[1],security.apt_config(prepared_os)),
                                  (security.FILES[2],security.timer('02:30')),(security.FILES[3],security.timer('02:50'))):
                path=Path(filename); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(text)
            run('systemctl','daemon-reload')
            run('systemctl','enable','--now','apt-daily.timer','apt-daily-upgrade.timer')
            # Initial reboot is manual even after a failed installation. The
            # harness still cold-boots to verify the independent nightly policy.
            self.assertTrue(Path('/run/reboot-required').exists())
            reboot_shell=function('finish_initial_reboot')
            for code in (0,1):
                notice=run('bash','-eu','-c','msg_warn() { echo "$*"; }; msg_err() { echo "$*" >&2; };\n'+reboot_shell+f'\necho INSTALLATION_REPORT; finish_initial_reboot {code}')
                self.assertIn('sudo reboot',notice)
                self.assertFalse(Path('/run/systemd/shutdown/scheduled').exists(),'Initial installation scheduled a reboot')
            run('modprobe','9pnet_virtio'); Path('/mnt/xui-ci').mkdir(exist_ok=True)
            run('mount','-t','9p','-o','trans=virtio,version=9p2000.L','xui-ci','/mnt/xui-ci')
            Path('/mnt/xui-ci/pre-boot-id').write_text(Path('/proc/sys/kernel/random/boot_id').read_text())
            Path('/mnt/xui-ci/expected-origins.json').write_text(json.dumps(sorted(expected_origins)))
            run('tar','-C','/','-cf','/mnt/xui-ci/reboot-policy.tar',
                *[f.lstrip('/') for f in security.FILES[1:4]], str(admin).lstrip('/'),
                'etc/systemd/system/timers.target.wants/apt-daily.timer',
                'etc/systemd/system/timers.target.wants/apt-daily-upgrade.timer')
