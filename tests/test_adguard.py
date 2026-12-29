"""Execute integrated AGH paths only on private fixtures; no live installation."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tarfile
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from certificate_fixtures import function, relocate

ROOT = Path(__file__).resolve().parents[1]
HELPER = (ROOT / 'assets/adguard/managed.sh').read_text()
OFFICIAL_AMD64_SHA = '7e247573e63ce771a5925d16ca4ca9344e6e888673244289dc302f0fdfdfbf4e'
INSTALLER = (ROOT / 'x-ui-latest.sh').read_text()

MOCK = r'''
msg_err() { echo "$*" >&2; }
msg_warn() { echo "$*"; }
msg_ok() { echo "$*"; }
msg_inf() { echo "$*"; }
check_installation() { echo core-health >> "$CALLS"; }
uname() { echo "${TEST_ARCH:-x86_64}"; }
apt-get() { echo "package $*" >> "$CALLS"; [[ "${FAIL:-}" != package ]]; }
chown() { :; }
install() {
    local -a args=()
    while (( $# )); do case "$1" in -o|-g) shift 2 ;; *) args+=("$1"); shift ;; esac; done
    command install "${args[@]}"
}
gen_random_string() {
    [[ "${FAIL:-}" != random-exit ]] || return 1
    [[ "${FAIL:-}" != path || "$1" != 12 ]] || { echo short; return; }
    [[ "${FAIL:-}" != random ]] || { echo short; return; }
    printf '%*s' "$1" '' | tr ' ' A
}
htpasswd() {
    echo "bcrypt $*" >> "$CALLS"
    [[ "$*" == '-niB -C 12 admin' ]] || return 1
    local pass; IFS= read -r pass
    [[ "$pass" == AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA && "${FAIL:-}" != bcrypt ]] || return 1
    printf 'admin:$2y$12$'; printf '%053d\n' 0
}
python3() {
    if [[ "$*" == "- ${AGH_DNS_PORT:-} local" ]]; then
        [[ "${FAIL:-}" != native-dns ]]; return
    fi
    [[ "${FAIL:-}" != extraction || "$*" != *extracted* ]] || return 1
    command python3 "$@"
}
sha256sum() {
    [[ "${FAIL:-}" != checksum ]] || { echo wrong; return; }
    if [[ "$1" == *archive ]]; then
        echo "5e5fefff5b3126b38d5669d8a3b60b3f65d5ad94ba7464f84dd9737d8c3cc2f4  $1"
    else command sha256sum "$@"; fi
}
systemctl() {
    echo "systemctl $*" >> "$CALLS"
    local verb=$1 unit="${!#}" file=$ROOT/etc/systemd/system/AdGuardHome.service args
    case "$verb" in
        cat) [[ -f "$file" ]] || return 1; cat "$file"
            if [[ -f "$file.d/local.conf" ]]; then cat "$file.d/local.conf"; fi ;;
        show)
            if [[ "$*" == *FragmentPath* ]]; then echo "$ROOT/etc/systemd/system/AdGuardHome.service";
            elif [[ $* == *ExecStart* ]]; then
                args=$(sed -nE 's/^[[:space:]]*ExecStart[[:space:]]*=[[:space:]]*//p' "$file" | tail -1)
                if [[ -e "$ROOT/loaded" ]]; then args=$(cat "$ROOT/loaded"); fi
                echo "ExecStart={ path=${args%% *} ; argv[]=$args ; ignore_errors=no ; status=0 }"
                echo NeedDaemonReload=no
            else echo 12345; fi ;;
        is-active) [[ -e "$ROOT/active" ]]; return $? ;;
        is-enabled) [[ -e "$ROOT/enabled" ]]; return $? ;;
        enable) [[ "$unit" == AdGuardHome ]] || return 0
            [[ "${FAIL:-}" != start ]] || return 1; touch "$ROOT/enabled" "$ROOT/active" ;;
        stop) [[ "${FAIL:-}" != cleanup ]] || return 1; rm -f "$ROOT/active" ;;
        disable) rm -f "$ROOT/enabled" ;;
        reload)
            if [[ "${FAIL:-}" == reload && ! -e "$ROOT/reload-failed" ]]; then touch "$ROOT/reload-failed"; return 1; fi ;;
    esac
    return 0
}
test_install_nginx() {
    echo nginx-candidate >> "$CALLS"
    [[ -s $1/snippets/x-ui-auto-optional/adguard.conf && "${FAIL:-}" != nginx ]]
}
nginx() {
    echo nginx-test >> "$CALLS"
    [[ "${FAIL:-}" != nginx || ! -e "$ROOT/etc/nginx/snippets/x-ui-auto-optional/adguard.conf" ]]
}
gpg() {
    if [[ "$*" == *--fingerprint* ]]; then
        printf 'pub::::::::::\nfpr:::::::::28645AC9776EC4C00BCE2AFC0FE641E7235E2EC6:\n'
        return
    fi
    [[ "$*" != *--import* || "${FAIL:-}" != key-import ]] || return 1
    local prev='' key='' part
    for part in "$@"; do [[ "$prev" != --keyring ]] || key=$part; prev=$part; done
    [[ -n "$key" ]] || return 1
    printf 'fixture-key' > "$key"
}
gpgv() {
    [[ "${FAIL:-}" != signature ]] || return 1
    [[ -f "$AGH_DIR/AdGuardHome.sig" && -f "$AGH_DIR/AdGuardHome-public.gpg" ]]
}
ss() {
    echo "tcp LISTEN 0 128 ${LISTEN_WEB:-127.0.0.1}:${AGH_WEB_PORT} 0.0.0.0:* users:((\"AdGuardHome\",pid=${LISTEN_PID:-12345},fd=5))"
    echo "${DNS_PROTOCOL:-udp} UNCONN 0 0 ${LISTEN_DNS:-127.0.0.1}:${AGH_DNS_PORT} 0.0.0.0:* users:((\"AdGuardHome\",pid=${LISTEN_PID:-12345},fd=6))"
    if [[ "${DNS_TCP:-n}" == y ]]; then
        echo "tcp LISTEN 0 128 127.0.0.1:$AGH_DNS_PORT 0.0.0.0:* users:((\"AdGuardHome\",pid=12345,fd=52))"
    fi
    if [[ -n "${EXTRA_AGH_UDP:-}" ]]; then
        echo "udp UNCONN 0 0 ${EXTRA_AGH_UDP} 0.0.0.0:* users:((\"AdGuardHome\",pid=${LISTEN_PID:-12345},fd=51))"
    fi
}
curl() {
    echo "curl $*" >> "$CALLS"
    local arg prev='' output='' headers='' cookies='' session='' payload='' url="${!#}"
    for arg in "$@"; do
        [[ "$prev" != -o ]] || output=$arg
        [[ "$prev" != -D ]] || headers=$arg
        [[ "$prev" != -c ]] || cookies=$arg
        [[ "$prev" != -b ]] || session=$arg
        [[ "$prev" != --data-binary ]] || payload=${arg#@}
        prev=$arg
    done
    if [[ "$*" == *assets/adguard/managed.sh* ]]; then cp "$HELPER_FIXTURE" "$output"; return; fi
    if [[ "$*" == *keys.openpgp.org* ]]; then
        [[ "${FAIL:-}" != key-download ]] || return 1
        printf 'fixture-key' > "$output"; return
    fi
    if [[ "$*" == *AdGuardHome_linux_* ]]; then
        [[ "${FAIL:-}" != download ]] || return 1
        cp "$ARCHIVE_FIXTURE" "$output"; return
    fi
    if [[ "$url" == */control/login ]]; then
        [[ "${FAIL:-}" != login ]] || return 1
        [[ "$(stat -c '%a' "$payload")" == 600 && "$(stat -c '%a' "${payload%/*}")" == 700 ]] || return 1
        python3 -c 'import json,sys; p=json.load(open(sys.argv[1])); sys.exit(0 if p == {"name":"admin","password":"A"*32} else 1)' "$payload" || return 1
        if [[ "${FAIL:-}" == login-status ]]; then printf 403; return; fi
        [[ "${FAIL:-}" != cookie ]] || { printf 200; return; }
        printf '# Netscape HTTP Cookie File\n%s\tFALSE\t/%s/\tTRUE\t9999999999\tagh_session\tfixture-session\n' "$domain" "$AGH_PATH" > "$cookies"
        [[ "${FAIL:-}" != cookie-insecure ]] || sed -i 's/\tTRUE\t/\tFALSE\t/' "$cookies"
        [[ "${FAIL:-}" != cookie-representation ]] || sed -i "s#${domain}#.${domain}#" "$cookies"
        printf 200; return
    fi
    if [[ "$url" == */control/status ]]; then
        [[ "${FAIL:-}" != auth-status ]] || return 1
        # Model the backend requiring a usable curl session, not cookie serialization fields.
        if [[ ! -s "$session" || "${FAIL:-}" == cookie-unusable || "${FAIL:-}" == auth-http ]]; then printf 401; return; fi
        if [[ "${FAIL:-}" == auth-json ]]; then printf invalid > "$output";
        elif [[ "${FAIL:-}" == auth-response ]]; then printf '{}' > "$output";
        else printf '{"version":"v1.0.1","running":true,"http_port":%s,"dns_port":%s}' "$AGH_WEB_PORT" "$AGH_DNS_PORT" > "$output"; fi
        printf 200; return
    fi
    if [[ "$url" == *login.html ]]; then
        [[ "${FAIL:-}" != admin ]] || return 1
        if [[ "${FAIL:-}" == admin-mismatch && "$url" == https:* ]]; then
            echo '<html><script src="login.other.js"></script></html>'; return
        fi
        [[ "${FAIL:-}" != admin-body ]] || { echo '<html>unrelated cover page</html>'; return; }
        echo '<html><script src="login.fixture.js"></script></html>'; return
    fi
    if [[ "$url" == http:* ]]; then [[ "${FAIL:-}" != backend ]] || return 1;
    else [[ "${FAIL:-}" != public ]] || return 1; fi
    printf 'Content-Type: application/dns-message\r\n' > "$headers"
    if [[ $url == *AAABAAABAAAAAAAAC2hlYWx0aGNoZWNr* ]]; then
        command python3 - "$output" "${url##*dns=}" <<'PYDNS'
import base64, pathlib, sys
query = base64.urlsafe_b64decode(sys.argv[2] + '=' * (-len(sys.argv[2]) % 4))
pathlib.Path(sys.argv[1]).write_bytes(query[:2] + bytes.fromhex('81000001000000000000') + query[12:])
PYDNS
    else
        [[ "${FAIL:-}" != upstream-down ]] || return 1
        printf '\000\000\200\000\000\001\000\001\000\000\000\000' > "$output"
    fi
    [[ "${FAIL:-}" != dns-body ]] || printf corrupt > "$output"
    [[ "${FAIL:-}" != local-servfail ]] || printf '\000\000\200\002\000\001\000\000\000\000\000\000' > "$output"
    [[ "${FAIL:-}" != local-wrong-question ]] || printf '\000\000\200\000\000\001\000\000\000\000\000\000unexpected-question' > "$output"
    [[ "${FAIL:-}" != dns-failed || $url == *AAABAAABAAAAAAAAC2hlYWx0aGNoZWNr* ]] || printf '\000\000\200\002\000\001\000\001\000\000\000\000' > "$output"
    if [[ $url != *AAABAAABAAAAAAAAC2hlYWx0aGNoZWNr* ]]; then
        [[ "${FAIL:-}" != dns-refused ]] || printf '\000\000\200\005\000\001\000\000\000\000\000\000' > "$output"
        [[ "${FAIL:-}" != dns-empty ]] || printf '\000\000\200\000\000\001\000\000\000\000\000\000' > "$output"
    fi
    printf 200
}
'''

BINARY = '''#!/bin/bash
echo "binary $*" >> "$CALLS"
if [[ "$*" == --version ]]; then
    [[ "${FAIL:-}" != version ]] || { echo wrong; exit; }
    echo 'AdGuard Home, version v0.107.79'
elif [[ "$*" == *--check-config* ]]; then
    [[ "${FAIL:-}" != config ]] || exit 1
elif [[ "$*" == *'-s install'* ]]; then
    [[ "${FAIL:-}" != service ]] || exit 1
    mkdir -p "$ROOT/etc/systemd/system"
    printf 'ExecStart=%s/opt/AdGuardHome/AdGuardHome -c %s/opt/AdGuardHome/AdGuardHome.yaml -w %s/opt/AdGuardHome -s run --no-check-update\\n' "$ROOT" "$ROOT" "$ROOT" > "$ROOT/etc/systemd/system/AdGuardHome.service"
    printf 'WorkingDirectory=%s\\n' "$(pwd -P)" >> "$ROOT/etc/systemd/system/AdGuardHome.service"
    touch "$ROOT/active"
else exit 1; fi
'''


INSTALL_BINARY = BINARY.replace('v0.107.79', 'v1.0.1').replace(' -s run --no-check-update', ' -s run')
FIXTURE_BINARY_SHA = hashlib.sha256(INSTALL_BINARY.encode()).hexdigest()
LEGACY_FIXTURE_BINARY_SHA = hashlib.sha256(BINARY.encode()).hexdigest()


class AdGuardInstaller(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='agh-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.calls = self.root / 'calls'
        for directory in ('opt', 'usr/local/lib/3x-ui-pro', 'etc/nginx/snippets/x-ui-auto-optional'):
            (self.root / directory).mkdir(parents=True)
        self.helper = self.root / 'managed-adguard.sh'
        # Change only the trusted expected digest in the private test copy, not sha256 execution.
        self.helper.write_text(relocate(HELPER, self.root).replace(OFFICIAL_AMD64_SHA, FIXTURE_BINARY_SHA))
        self.certificate_state = self.root / 'etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx'
        self.certificate_state.parent.mkdir(parents=True)
        self.certificate_state.write_bytes(b'frozen renewal hook fixture')
        self.archive = self.root / 'archive.tar.gz'
        with tarfile.open(self.archive, 'w:gz') as tar:
            d = tarfile.TarInfo('./AdGuardHome'); d.type = tarfile.DIRTYPE; tar.addfile(d)
            f = tarfile.TarInfo('./AdGuardHome/AdGuardHome'); b = INSTALL_BINARY.encode(); f.size = len(b); f.mode = 0o755; tar.addfile(f, io.BytesIO(b))
        self.env = {**os.environ, 'ROOT': str(self.root), 'CALLS': str(self.calls), 'HELPER_FIXTURE': str(self.helper), 'PANEL_STAGE': str(self.root),
                    'ARCHIVE_FIXTURE': str(self.archive), 'GITHUB_RAW': 'https://raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/' + 'a' * 40,
                    'domain': 'example.com', 'INSTALL_AGH': 'n'}

    def run_shell(self, names, body, input=None, **env):
        if 'adguard_stage' in names:
            names = (*names, 'adguard_admin_probe', 'configure_adguard_dot', 'render_adguard_dot', 'setup_firewall')
        source = MOCK + '\n' + '\n'.join(relocate(function(n), self.root) for n in names)
        return subprocess.run(['bash', '-eu', '-c', source + '\n' + body], input=input, text=True,
                              capture_output=True, env={**self.env, **env})

    def test_prompt_default_yes_reprompt_and_arch_gate(self):
        for answer, expected in (('\n','n'),('n\n','n'),('N\n','n'),('','n'),('y\n','y'),('Y\n','y'),('bad\ny\n','y')):
            r = self.run_shell(('select_adguard',), 'select_adguard; echo selection=$INSTALL_AGH', input=answer)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('selection=' + expected, r.stdout)
            self.assertFalse(self.calls.exists())
        r = self.run_shell(('select_adguard',), 'select_adguard; echo destruction', input='y\n', TEST_ARCH='mips64')
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn('destruction', r.stdout)
        r = self.run_shell(('select_adguard',), 'select_adguard', input='n\n', TEST_ARCH='mips64')
        self.assertEqual(r.returncode, 0)
        main = function('main')
        self.assertLess(main.index('select_adguard'), main.index('clean_previous_install'))
        self.assertLess(main.index('check_installation'), main.index('install_adguard'))
        self.assertLess(main.index('install_adguard'), main.index('show_results'))

    def test_pinned_architecture_hashes(self):
        for arch in ('x86_64','amd64','aarch64','arm64'):
            r = subprocess.run(['bash','-eu','-c',HELPER+'\nagh_release "$TEST_ARCH"; echo "$AGH_ARCH $AGH_SHA"'],
                               text=True,capture_output=True,env={**os.environ,'TEST_ARCH':arch})
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertRegex(r.stdout,r'^(amd64|arm64) [0-9a-f]{64}\n$')
        self.assertNotIn('releases/latest', function('adguard_stage'))
        self.assertIn('tar.extractall', function('adguard_stage'))
        self.assertLess(function('adguard_stage').index('sha256sum'), function('adguard_stage').index('tar.extractall'))
        self.assertNotIn('AdGuardHome', function('setup_certificate_renewal'))

    def test_success_config_service_routes_and_password(self):
        with tempfile.TemporaryDirectory(dir=self.root) as launch:
            r = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'),
                               'cd "$LAUNCH"; install_adguard; [[ $PWD == "$LAUNCH" ]]', LAUNCH=launch)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        unit = (self.root/'etc/systemd/system/AdGuardHome.service').read_text()
        self.assertIn(f'WorkingDirectory={self.root}/opt/AdGuardHome', unit.splitlines())
        config = (self.root/'opt/AdGuardHome/AdGuardHome.yaml').read_text()
        self.assertIn('schema_version: 34',config)
        self.assertIn('insecure_enabled: true',config)
        self.assertIn('      - GET /dns-query\n      - POST /dns-query',config)
        self.assertNotIn('allow_unencrypted_doh',config)
        self.assertNotIn('AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA',config)
        m = json.loads((self.root/'opt/AdGuardHome/managed.json').read_text())
        self.assertNotEqual(m['web_port'],m['dns_port'])
        self.assertGreaterEqual(m['web_port'],10000);self.assertGreaterEqual(m['dns_port'],10000)
        self.assertEqual(m['path'],'adg-'+'A'*12)
        self.assertEqual(m['doh_path'], 'dns-'+'A'*12)
        log = self.calls.read_text()
        self.assertNotIn('AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA',log)
        self.assertIn('bcrypt -niB -C 12 admin',log)
        self.assertNotIn(self.env['GITHUB_RAW'], log)
        self.assertLess(log.index('--check-config'),log.index('-s install'))
        self.assertNotIn('--no-check-update',log)
        self.assertIn('--resolve example.com:443:127.0.0.1',log)
        self.assertIn('https://example.com/'+m['doh_path']+'?dns=', log)
        snippet=(self.root/'etc/nginx/snippets/x-ui-auto-optional/adguard.conf').read_text()
        self.assertIn('location = /'+m['doh_path'],snippet)
        self.assertNotIn('location = /dns-query',snippet)
        self.assertIn('location ^~ /adg-'+'A'*12+'/',snippet)
        self.assertNotIn('$fwdport',snippet)
        self.assertNotIn('releases/latest',log)

    def test_fresh_dns_defaults_exclude_unreachable_bootstrap_provider(self):
        r = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'), 'install_adguard')
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
        config = (self.root/'opt/AdGuardHome/AdGuardHome.yaml').read_text()
        self.assertIn('  upstream_dns:\n    - https://dns.cloudflare.com/dns-query\n    - https://dns.google/dns-query\n  bootstrap_dns:\n    - 1.1.1.1\n    - 8.8.8.8\n', config)

    def test_external_servfail_preserves_installation_and_admin_access(self):
        for failure in ('dns-failed', 'dns-refused', 'dns-empty', 'upstream-down'):
            with self.subTest(failure=failure):
                r = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'),
                                   'cleanup_adguard; install_adguard; echo Installation-Complete', FAIL=failure)
                self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
                self.assertIn('Installation-Complete', r.stdout)
                self.assertIn('upstream/bootstrap', r.stdout+r.stderr)
                self.assertTrue((self.root/'opt/AdGuardHome/managed.json').exists())
                self.assertTrue((self.root/'etc/nginx/snippets/x-ui-auto-optional/adguard.conf').exists())
                self.assertTrue((self.root/'active').exists())
                self.assertIn('/control/status', self.calls.read_text())
    def test_failure_matrix_rolls_back_without_false_success(self):
        for failure in ('package','key-download','key-import','download','checksum','extraction','version','random','random-exit','path','bcrypt','config','service','start','nginx','reload','backend','public','native-dns','dns-body','local-servfail','local-wrong-question','admin','admin-body'):
            with self.subTest(failure=failure):
                self.calls.write_text(''); (self.root/'reload-failed').unlink(missing_ok=True)
                r=self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'),
                                 'install_adguard; echo Installation-Complete',FAIL=failure)
                self.assertNotEqual(r.returncode,0,r.stdout+r.stderr)
                self.assertNotIn('Installation-Complete',r.stdout)
                self.assertIn('Core 3X-UI stack remains operational.',r.stdout)
                self.assertFalse((self.root/'opt/AdGuardHome').exists())
                self.assertFalse((self.root/'etc/nginx/snippets/x-ui-auto-optional/adguard.conf').exists())
                self.assertFalse((self.root/'etc/systemd/system/AdGuardHome.service').exists())
                self.assertIn('core-health',self.calls.read_text())
                self.assertEqual(self.certificate_state.read_bytes(), b'frozen renewal hook fixture')
                self.assertNotRegex(self.calls.read_text(), r'systemctl (stop|disable) (x-ui|nginx|mtr-backend|certbot)')
                if failure=='nginx': self.assertNotIn('reload nginx',self.calls.read_text())
        for data in (b'corrupt',None):
            if data is not None:self.archive.write_bytes(data)
            else:
                with tarfile.open(self.archive,'w:gz') as tar:
                    f=tarfile.TarInfo('../escape');f.size=1;tar.addfile(f,io.BytesIO(b'x'))
            r=self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'),'install_adguard; echo Installation-Complete')
            self.assertNotEqual(r.returncode,0)
            self.assertFalse((self.root/'opt/AdGuardHome').exists())
            self.assertNotIn('binary ',self.calls.read_text().split('core-health')[-1])

    def test_unowned_adguard_is_never_stopped_or_removed(self):
        names=('cleanup_adguard','adguard_stage','install_adguard')
        data=self.root/'opt/AdGuardHome'
        unit=self.root/'etc/systemd/system/AdGuardHome.service'
        metadata=data/'managed.json'
        installed=self.run_shell(names,'install_adguard')
        self.assertEqual(installed.returncode,0,installed.stderr)
        original=metadata.read_bytes()
        native=unit.read_bytes()
        for case in ('empty','invalid','mismatch','independent','unit','custom'):
            with self.subTest(case=case):
                metadata.write_bytes(original)
                unit.write_bytes(native)
                if case=='empty': metadata.write_bytes(b'')
                if case=='invalid': metadata.write_bytes(b'{')
                if case=='mismatch': metadata.write_text(json.dumps({**json.loads(original),'web_port':80}))
                if case=='independent': metadata.unlink()
                if case=='unit': unit.write_text('[Service]\nExecStart=/opt/other/AdGuardHome\n')
                if case=='custom':
                    with (data/'AdGuardHome.yaml').open('a') as out: out.write('\n# admin settings\n')
                before=unit.read_bytes()
                self.calls.write_text('')
                result=self.run_shell(('cleanup_adguard',),'cleanup_adguard check')
                self.assertEqual(result.returncode==0,case=='custom',result.stderr)
                self.assertNotIn('systemctl stop',self.calls.read_text())
                self.assertEqual(unit.read_bytes(),before)
                self.assertTrue((data/'AdGuardHome.yaml').exists())

    def test_interrupted_metadata_precedes_publication(self):
        import signal
        names=('cleanup_adguard','adguard_stage','install_adguard')
        result=self.run_shell(names,'''
python3() {
    if [[ ${2:-} == */managed.json ]]; then kill -KILL "$BASHPID"; fi
    command python3 "$@"
}
install_adguard''')
        self.assertEqual(result.returncode,-signal.SIGKILL,result.stderr)
        self.assertFalse((self.root/'opt/AdGuardHome').exists())
        result=self.run_shell(names,'install_adguard')
        self.assertEqual(result.returncode,0,result.stderr)

    def test_cleanup_precedes_core_and_preserves_core_on_failure(self):
        main=function('main')
        self.assertLess(main.index('cleanup_adguard'),main.index('clean_previous_install'))
        r=self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'),'install_adguard')
        self.assertEqual(r.returncode,0,r.stderr)
        r=self.run_shell(('cleanup_adguard',),'cleanup_adguard; echo core-destruction',FAIL='cleanup')
        self.assertNotEqual(r.returncode,0);self.assertNotIn('core-destruction',r.stdout)
        r=self.run_shell(('cleanup_adguard',),'cleanup_adguard')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertFalse((self.root/'opt/AdGuardHome').exists())

    def test_core_first_and_opt_out_has_no_optional_installation(self):
        operations=('setup_swap','preflight_base_os','prepare_base_os','prepare_system_dns','finish_initial_reboot','write_managed_state','select_security','select_vision','select_client','select_xhttp_cdn','preflight_xhttp_cdn','preflight_cover_sites','preflight_integrated_features','select_amneziawg','preflight_amneziawg','preflight_panel_release','make_port','confirm_destructive_reinstall','validate_domains','clean_previous_install','install_packages',
                    'setup_firewall','get_server_ip','setup_acme_http','get_ssl_certs','install_panel','configure_nginx',
                    'configure_xui_db','install_clash_sub','install_fake_site','install_diagnostics','tune_system',
                    'install_backup_tool','setup_certificate_renewal','check_installation','show_results')
        stubs='\n'.join(n+'() { echo '+n+' >> "$CALLS"; }' for n in operations)
        stubs+='\ninstall_adguard() { echo optional-AGH >> "$CALLS"; }\nx-ui() { :; }\n'
        for answer, expected in (('\n',False),('n\n',False),('N\n',False),('y\n',True),('Y\n',True)):
            self.calls.write_text('')
            r=self.run_shell(('select_adguard','select_dot','ui_note','cleanup_adguard','main'),stubs+'\nmain',input=answer)
            self.assertEqual(r.returncode,0,r.stderr)
            log=self.calls.read_text()
            self.assertEqual('optional-AGH' in log,expected)
            self.assertNotIn('apache2-utils',log)
            self.assertFalse((self.root/'opt/AdGuardHome').exists())
            self.assertFalse((self.root/'etc/nginx/snippets/x-ui-auto-optional/adguard.conf').exists())
            if expected:self.assertLess(log.index('check_installation'),log.index('optional-AGH'))

    def test_native_update_signature_and_unit_contract(self):
        r = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'), 'install_adguard')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        binary = self.root/'opt/AdGuardHome/AdGuardHome'
        binary.write_text(INSTALL_BINARY.replace('v1.0.1', 'v1.0.2'))
        (binary.parent/'AdGuardHome.sig').write_text('fixture-signature')
        r = self.run_shell((), 'source "$HELPER_FIXTURE"; agh_config && agh_unit && echo updated')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('updated', r.stdout)
        self.assertNotEqual(self.run_shell((), 'source "$HELPER_FIXTURE"; agh_config', FAIL='signature').returncode, 0)
        (binary.parent/'AdGuardHome.sig').unlink()
        self.assertNotEqual(self.run_shell((), 'source "$HELPER_FIXTURE"; agh_config').returncode, 0)

    def test_initial_version_is_preserved_and_sets_the_downgrade_floor(self):
        r = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'), 'install_adguard')
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
        root = self.root/'opt/AdGuardHome'
        metadata = json.loads((root/'managed.json').read_text())
        (root/'AdGuardHome.sig').write_text('fixture-signature')
        for initial in ('v0.107.79', 'v0.107.80', 'v1.0.1'):
            for running in ('v0.107.78', 'v0.107.79', 'v0.107.80', 'v1.0.0', 'v1.0.1', 'v1.0.2', 'v2.0.0'):
                with self.subTest(initial=initial, running=running):
                    (root/'managed.json').write_text(json.dumps({**metadata, 'version':initial}))
                    (root/'AdGuardHome').write_text(INSTALL_BINARY.replace('v1.0.1', running))
                    result = self.run_shell((), 'source "$HELPER_FIXTURE"; agh_config')
                    numbers = lambda value: tuple(map(int, value.removeprefix('v').split('.')))
                    self.assertEqual(result.returncode == 0, numbers(running) >= numbers(initial), result.stderr)
                    self.assertEqual(json.loads((root/'managed.json').read_text())['version'], initial)

    def test_legacy_binary_accepts_explicit_native_updates(self):
        r = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'), 'install_adguard')
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
        root = self.root/'opt/AdGuardHome'
        (root/'AdGuardHome').write_text(BINARY)
        metadata = json.loads((root/'managed.json').read_text())
        metadata.update(version='v0.107.79', updates_enabled=True)
        (root/'managed.json').write_text(json.dumps(metadata))
        self.helper.write_text(self.helper.read_text().replace(FIXTURE_BINARY_SHA, LEGACY_FIXTURE_BINARY_SHA))
        r = self.run_shell((), 'source "$HELPER_FIXTURE"; agh_config && agh_unit')
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)

    def test_equivalent_service_option_spelling(self):
        r = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'), 'install_adguard')
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
        unit = self.root/'etc/systemd/system/AdGuardHome.service'
        original = unit.read_text()
        for text in (original.replace(' -c ', ' --config=').replace(' -w ', ' --work-dir=').replace('-s run', '--service=run'),
                     original.replace(' -s run', ' --service run'),
                     original+'WorkingDirectory=/root\n'):
            unit.write_text(text)
            r = self.run_shell((), 'source "$HELPER_FIXTURE"; agh_config && agh_unit')
            self.assertEqual(r.returncode, 0, r.stdout+r.stderr)

    def test_effective_unit_with_drop_ins(self):
        result = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'), 'install_adguard')
        self.assertEqual(result.returncode, 0)
        unit = self.root/'etc/systemd/system/AdGuardHome.service'
        override = unit.parent/(unit.name+'.d')/'local.conf'
        override.parent.mkdir()
        original = unit.read_text().splitlines()[0].partition('=')[2].strip()
        for whitespace in ('', ' ', '\t'):
            with self.subTest(whitespace=whitespace):
                key = whitespace+'ExecStart'+whitespace+'='+whitespace
                for disk, loaded, accepted in (('/bin/sleep 600','/bin/sleep 600',False),
                                               ('/bin/sleep 600',original,False),
                                               (original,'/bin/sleep 600',False),
                                               (original,original,True)):
                    override.write_text(f'[Service]\nWorkingDirectory=/tmp\n{key}\n{key}{disk}\n')
                    (self.root/'loaded').write_text(loaded)
                    self.calls.write_text('')
                    result=self.run_shell(('cleanup_adguard',),'cleanup_adguard check')
                    self.assertEqual(result.returncode==0,accepted)
                    self.assertNotIn('/bin/sleep',result.stdout+result.stderr)
                    for action in ('stop','disable','daemon-reload'):
                        self.assertNotIn('systemctl '+action,self.calls.read_text())

    def test_cosmetic_yaml_indentation_and_comments(self):
        r = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'), 'install_adguard')
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        path=self.root/'opt/AdGuardHome/AdGuardHome.yaml'
        text=re.sub(r'(?m)^( +)',lambda match:match[0]*2,path.read_text())
        text=re.sub(r'(?m)^( +address: .*| +port: [0-9]+)$',r'\1 # unchanged endpoint',text)
        path.write_text(text)
        r=self.run_shell((), 'source "$HELPER_FIXTURE"; agh_config')
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)

    def test_enablement_entrypoint_never_falls_through_to_installation(self):
        source = function('entrypoint')+'''
enable_agh_updates() { echo enablement; return "${ENABLE_STATUS:-0}"; }
run_installation() { echo UNEXPECTED_INSTALLATION; return 99; }
msg_err() { echo "$*" >&2; }
entrypoint "$@"
'''
        for arguments, expected in ((('--enable-agh-updates',),0),
                                    (('--enable-agh-updates','-install','y'),2),
                                    (('-install','y','--enable-agh-updates'),2)):
            result = subprocess.run(['bash','-c',source,'fixture',*arguments],capture_output=True,text=True)
            self.assertEqual(result.returncode,expected,result.stdout+result.stderr)
            self.assertNotIn('UNEXPECTED_INSTALLATION',result.stdout)
        result = subprocess.run(['bash','-c',source,'fixture','--enable-agh-updates'],
                                env={**os.environ,'ENABLE_STATUS':'7'},capture_output=True,text=True)
        self.assertEqual(result.returncode,7)
        self.assertNotIn('UNEXPECTED_INSTALLATION',result.stdout)

    def test_optional_summary_and_unit_contract(self):
        for choice in ('n','y'):
            r=self.run_shell(('show_results',), ('AGH_RESULT=installed; ' if choice=='y' else 'AGH_RESULT=not_requested; ') + 'AGH_PATH=adg-ABCDEFGHIJKL; AGH_DOH_PATH=dns-AbCdEf123456; AGH_PASSWORD=single-secret; panel_path=panel; config_username=user; config_password=panel-pass; reality_domain=cover.example; ufw() { echo "Status: active"; }; show_results',INSTALL_AGH=choice)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual('AdGuard Home:' in r.stdout,choice=='y')
            self.assertEqual(r.stdout.count('single-secret'),1 if choice=='y' else 0)
            if choice=='y':self.assertIn('https://example.com/dns-AbCdEf123456',r.stdout)
        r=self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'),'install_adguard')
        self.assertEqual(r.returncode,0,r.stderr)
        unit=self.root/'etc/systemd/system/AdGuardHome.service'
        unit.write_text(unit.read_text().replace('-s run','--no-check-update -s run'))
        r=subprocess.run(['bash','-c',MOCK+'\nsource "$HELPER_FIXTURE"; agh_config && agh_unit'],text=True,capture_output=True,env=self.env)
        self.assertNotEqual(r.returncode,0)

    def test_optimization_preserves_archive_and_port_allocation_checks(self):
        original = self.archive.read_bytes()
        for kind in ('unexpected', 'symlink', 'duplicate', 'wrong-directory-type', 'missing-binary'):
            with self.subTest(kind=kind):
                with tarfile.open(self.archive, 'w:gz') as tar:
                    directory = tarfile.TarInfo('AdGuardHome')
                    directory.type = tarfile.REGTYPE if kind == 'wrong-directory-type' else tarfile.DIRTYPE
                    tar.addfile(directory, io.BytesIO(b'') if directory.isfile() else None)
                    binary = tarfile.TarInfo('AdGuardHome/AdGuardHome')
                    binary.mode = 0o755
                    binary.size = len(BINARY.encode())
                    if kind == 'symlink':
                        binary.type = tarfile.SYMTYPE; binary.linkname = '/tmp/escape'; binary.size = 0
                    if kind != 'missing-binary':
                        tar.addfile(binary, io.BytesIO(BINARY.encode()) if binary.isfile() else None)
                    if kind == 'duplicate': tar.addfile(binary, io.BytesIO(BINARY.encode()))
                    if kind == 'unexpected': tar.addfile(tarfile.TarInfo('AdGuardHome/unknown'))
                self.calls.write_text('')
                r = self.run_shell(('cleanup_adguard', 'adguard_stage', 'install_adguard'),
                                   'install_adguard; echo Installation-Complete', PYTHONOPTIMIZE='1')
                self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertNotIn('Installation-Complete', r.stdout)
                self.assertNotIn('binary ', self.calls.read_text())
                self.assertFalse((self.root/'opt/AdGuardHome').exists())
        self.archive.write_bytes(original)
        allocator = re.search(r"ports=\$\(python3 - <<'PY'\n(.*?)\nPY", function('adguard_stage'), re.S)[1]
        blocked = ('import socket\nclass Busy:\n def __init__(self,*args): pass\n'
                   ' def bind(self,*args): raise OSError("port busy")\n def close(self): pass\n'
                   'socket.socket=Busy\n')
        r = subprocess.run(['python3', '-c', blocked + allocator], capture_output=True, text=True,
                           env={**os.environ, 'PYTHONOPTIMIZE': '1'})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('allocation of two TCP/UDP ports', r.stderr)

    def test_optimization_preserves_config_unit_listener_and_dns_checks(self):
        r = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'), 'install_adguard', PYTHONOPTIMIZE='1')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        yaml = self.root/'opt/AdGuardHome/AdGuardHome.yaml'
        metadata = self.root/'opt/AdGuardHome/managed.json'
        unit = self.root/'etc/systemd/system/AdGuardHome.service'
        original_yaml, original_meta, original_unit = yaml.read_text(), metadata.read_text(), unit.read_text()
        def call(operation, **env):
            return subprocess.run(['bash', '-eu', '-c', MOCK + '\nsource "$HELPER_FIXTURE"; ' + operation],
                                  env={**self.env, 'PYTHONOPTIMIZE': '1', **env}, capture_output=True, text=True)
        self.assertEqual(call('agh_health').returncode, 0)
        # Outbound UDP lookups may create wildcard-bound ephemeral sockets.
        for socket in ('*:34355', '0.0.0.0:35433'):
            self.assertEqual(call('agh_config && agh_listeners', EXTRA_AGH_UDP=socket).returncode, 0)
        # Public native DNS must still be refused, even as an extra socket.
        self.assertNotEqual(call('agh_config && agh_listeners', EXTRA_AGH_UDP='*:53').returncode, 0)
        variants = [original_yaml.replace('address: 127.0.0.1:', 'address: 0.0.0.0:'),
                    original_yaml.replace('    - 127.0.0.1\n', '    - 0.0.0.0\n'),
                    original_yaml.replace('    - 127.0.0.1\n', '    - 127.0.0.2\n'),
                    original_yaml.replace('schema_version: 34', 'schema_version: 33'),
                    original_yaml.replace('  enabled: false', '  enabled: true'),
                    original_yaml.replace('insecure_enabled: true', 'insecure_enabled: false'),
                    original_yaml + 'querylog:\n  dir_path: /tmp/unmanaged\n']
        for invalid in variants:
            with self.subTest(config=invalid):
                yaml.write_text(invalid)
                self.assertNotEqual(call('agh_config').returncode, 0)
        yaml.write_text(original_yaml)
        m = json.loads(original_meta)
        for key, value in (('web_port', 443), ('dns_port', 53), ('dns_port', m['web_port']),
                           ('web_port', '18081'), ('version', 'bad'), ('updates_enabled', 'true'), ('arch', 'bad'),
                           ('path', 'bad'), ('domain', 'bad..domain'), ('doh_path', '/dns-query')):
            with self.subTest(key=key, value=value):
                metadata.write_text(json.dumps({**m, key: value}))
                self.assertNotEqual(call('agh_config').returncode, 0)
        metadata.write_text('invalid JSON')
        self.assertNotEqual(call('agh_config').returncode, 0)
        metadata.write_text(original_meta)
        for invalid in (original_unit.replace('-s run', '--no-check-update -s run'),
                        original_unit.replace('-s run', '-s install'),
                        original_unit.replace(' -w ', ' --wrong-flag ')):
            with self.subTest(unit=invalid):
                unit.write_text(invalid)
                self.assertNotEqual(call('agh_config && agh_unit').returncode, 0)
        unit.write_text(original_unit)
        for env in ({'LISTEN_WEB': '0.0.0.0'}, {'LISTEN_DNS': '0.0.0.0'}, {'LISTEN_DNS': '127.0.0.2'},
                    {'LISTEN_PID': '7777'}, {'DNS_PROTOCOL': 'tcp'}):
            self.assertNotEqual(call('agh_config && agh_listeners', **env).returncode, 0)
        for failure in ('dns-body', 'dns-failed'):
            self.assertNotEqual(call('agh_config && agh_doh_probe "http://127.0.0.1:$AGH_WEB_PORT/dns-query"', FAIL=failure).returncode, 0)

    def test_health_requires_local_dns_and_doh(self):
        result = self.run_shell(('cleanup_adguard', 'adguard_stage', 'install_adguard'), 'install_adguard')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        script = MOCK + r'''
source "$HELPER_FIXTURE"
agh_dns_probe() { printf 'dns %s\n' "$1"; }
agh_doh_probe() { printf 'doh %s\n' "${3:-external}"; }
unset AGH_DNS_READY
agh_health "$@" || exit "$?"
printf 'DNS status: %s\n' "${AGH_DNS_READY-unset}"
'''
        result = subprocess.run(['bash', '-eu', '-c', script, 'fixture'],
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(),
                         ['dns local', 'doh local', 'doh local', 'doh external', 'DNS status: yes'])
        result = subprocess.run(['bash', '-eu', '-c', script, 'fixture', 'unknown'],
                                env=self.env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)

    def test_health_rejects_failed_shared_checks(self):
        result = self.run_shell(('cleanup_adguard', 'adguard_stage', 'install_adguard'), 'install_adguard')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        def health(**env):
            return subprocess.run(['bash', '-eu', '-c', MOCK + '\nsource "$HELPER_FIXTURE"; agh_health'],
                                  env={**self.env, **env}, capture_output=True, text=True)

        self.assertEqual(health().returncode, 0)
        for env in ({'LISTEN_PID': '7777'}, {'FAIL': 'admin'}, {'FAIL': 'admin-mismatch'}):
            with self.subTest(env=env):
                self.assertNotEqual(health(**env).returncode, 0)
        for path, damage in (
            ('active', None),
            ('opt/AdGuardHome/AdGuardHome.yaml', lambda content: content.replace('address: 127.0.0.1:', 'address: 0.0.0.0:')),
            ('etc/nginx/snippets/x-ui-auto-optional/adguard.conf', lambda content: content + '# damaged\n'),
        ):
            with self.subTest(path=path):
                file = self.root/path
                original = file.read_text()
                try:
                    if damage is None:
                        file.unlink()
                    else:
                        file.write_text(damage(original))
                    self.assertNotEqual(health().returncode, 0)
                finally:
                    file.write_text(original)

    def test_authenticated_admin_probe_rolls_back_and_cleans_private_secrets(self):
        for failure in ('', 'login', 'login-status', 'cookie', 'cookie-unusable',
                        'auth-status', 'auth-http', 'auth-json', 'auth-response'):
            with self.subTest(failure=failure):
                self.calls.write_text('')
                r = self.run_shell(('cleanup_adguard','adguard_stage','install_adguard'),
                                   'install_adguard; echo Installation-Complete', FAIL=failure, PYTHONOPTIMIZE='1')
                log = self.calls.read_text()
                self.assertNotIn('A'*32, log + r.stdout + r.stderr)
                self.assertIn('--resolve example.com:443:127.0.0.1', log)
                payload = re.search(r'--data-binary @([^ ]+)/login.json', log)[1]
                self.assertFalse(Path(payload).exists(), 'private login payload/cookies leaked')
                if failure:
                    self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
                    self.assertNotIn('Installation-Complete', r.stdout)
                    self.assertFalse((self.root/'opt/AdGuardHome').exists())
                    self.assertIn('Core 3X-UI stack remains operational.', r.stdout)
                else:
                    self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                    self.assertIn('/control/status', log)
                    self.assertIn(' -b ', log)
                    r = self.run_shell(('cleanup_adguard',), 'cleanup_adguard')
                    self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn('AGH_PASSWORD', HELPER)
        self.assertNotIn('adguard_admin_probe', HELPER)

    def test_authenticated_admin_uses_curl_session_without_metadata_gate(self):
        probe = function('adguard_admin_probe')
        self.assertNotIn('Missing usable Secure AGH session cookie', probe)
        self.assertNotIn('Netscape', probe)
        self.assertNotIn('read_text().splitlines()', probe)
        # Representations rejected by the old parser can still yield authenticated status.
        # Secure/Path policy is independently enforced by the real nginx test below.
        for optimize in ('', '1'):
            for representation in ('cookie-representation', 'cookie-insecure'):
                with self.subTest(optimize=optimize, representation=representation):
                    self.calls.write_text('')
                    r = self.run_shell(('cleanup_adguard', 'adguard_stage', 'install_adguard'),
                                       'install_adguard; echo authenticated-success',
                                       FAIL=representation, PYTHONOPTIMIZE=optimize)
                    self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                    self.assertIn('authenticated-success', r.stdout)
                    log = self.calls.read_text()
                    self.assertIn('/control/status', log)
                    self.assertIn(' -b ', log)
                    self.assertNotIn('A'*32, log + r.stdout + r.stderr)
                    private = re.search(r'--data-binary @([^ ]+)/login.json', log)[1]
                    self.assertFalse(Path(private).exists())
                    self.assertEqual(self.run_shell(('cleanup_adguard',), 'cleanup_adguard').returncode, 0)

    def final_result(self, requested, failure='', unverified=False, dot='n', dns_tcp='y', language='en'):
        # Exercise the actual main, optional install/rollback and summary on private state.
        operations = ('preflight_base_os','prepare_base_os','prepare_system_dns','finish_initial_reboot','write_managed_state','select_security','select_vision','select_client','select_xhttp_cdn','preflight_xhttp_cdn','preflight_cover_sites','preflight_integrated_features','select_amneziawg','preflight_amneziawg','preflight_panel_release','make_port','setup_swap','confirm_destructive_reinstall', 'validate_domains', 'clean_previous_install',
                      'install_packages', 'get_server_ip', 'setup_acme_http',
                      'get_ssl_certs', 'install_panel', 'configure_nginx', 'configure_xui_db',
                      'install_clash_sub', 'install_fake_site', 'install_diagnostics', 'tune_system',
                      'install_backup_tool', 'setup_certificate_renewal')
        stubs = '\n'.join(n + '() { :; }' for n in operations)
        for name in ('var/www/diagnostics/index.html', 'var/www/diagnostics/speedtest.js',
                     'var/www/diagnostics/speedtest_worker.js', 'usr/local/lib/3x-ui-pro/mtr-backend.py',
                     'usr/local/bin/x-ui-backup', 'etc/letsencrypt/live/example.com/fullchain.pem',
                     'etc/letsencrypt/live/example.com/privkey.pem', 'etc/letsencrypt/live/cover.example/fullchain.pem',
                     'etc/letsencrypt/live/cover.example/privkey.pem', 'root/cert/example.com/fullchain.pem',
                     'root/cert/example.com/privkey.pem'):
            path = self.root/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('fixture')
            path.chmod(0o755)
        body = stubs + r'''
msg_err() { echo "$*"; }
select_adguard() { :; }
select_dot() { INSTALL_AGH_DOT=$DOT_CHOICE; }
x-ui() { :; }
stat() {
    if [[ "$*" == "-c %u:%g:%a "*"/stream-dot.d" ]]; then
        printf '0:0:%s\n' "$(command stat -c '%a' "$ROOT/etc/nginx/stream-dot.d")"
    else
        command stat "$@"
    fi
}
ufw() {
    if [[ $* == status ]]; then echo 'Status: active'; return 0; fi
    if [[ $* == 'show added' ]]; then return 0; fi
    if [[ $* == 'allow 853/tcp comment 3x-ui-auto-nginx' ]]; then
        [[ -f "$ROOT/etc/nginx/stream-dot.d/adguard-dot.conf" ]] || return 2
        grep -Fq 'stream-dot.d/*.conf;' "$ROOT/etc/nginx/nginx.conf" || return 2
    fi
    echo "ufw $*" >> "$CALLS"
    [[ "$*" != 'allow 853/tcp comment 3x-ui-auto-nginx' || "$FAIL" != dot-ufw ]]
}
CORE_CHECKS=0
check_installation() {
    CORE_CHECKS=$((CORE_CHECKS+1))
    echo "core-health $CORE_CHECKS" >> "$CALLS"
    [[ "$CORE_CHECKS" == 1 || "$UNVERIFIED" != 1 ]]
}
panel_path=panel
config_username=panel-user
config_password=generated-panel-secret
reality_domain=cover.example
main
'''
        return self.run_shell(('cleanup_adguard', 'adguard_stage', 'install_adguard', 'show_results', 'main'),
                              body, INSTALL_AGH='y' if requested else 'n', FAIL=failure, UI_LANG=language,
                              DOT_CHOICE=dot, DNS_TCP=dns_tcp,
                              UNVERIFIED='1' if unverified else '0', PYTHONOPTIMIZE='1')

    def dot_nginx_fixture(self, ipv6=False):
        nginx = self.root/'etc/nginx'
        router = nginx/'stream-enabled/stream.conf'
        router.parent.mkdir(exist_ok=True)
        router.write_text('server {\n    listen     443;\n' +
                          ('    listen     [::]:443;\n' if ipv6 else '') + '}\n')
        main = nginx/'nginx.conf'
        main.write_text(f'events {{}}\nstream {{ include {router.parent}/*.conf; }}\n')
        return main, router

    def test_dot_install_configuration_and_opt_out(self):
        for requested, choice, ipv6 in ((False, 'n', False), (True, 'n', False),
                                         (True, 'y', False), (True, 'y', True)):
            with self.subTest(requested=requested, dot=choice, ipv6=ipv6):
                self.calls.write_text('')
                main, router = self.dot_nginx_fixture(ipv6)
                previous = main.read_bytes(), router.read_bytes()
                directory = main.parent/'stream-dot.d'
                fragment = directory/'adguard-dot.conf'
                result = self.final_result(requested, dot=choice, language='ru' if ipv6 else 'en')
                self.assertEqual(result.returncode, 0, result.stderr)
                enabled = choice == 'y'
                self.assertEqual(fragment.exists(), enabled)
                firewall = [line for line in self.calls.read_text().splitlines() if line.startswith('ufw ')]
                self.assertEqual(firewall, ['ufw allow 80/tcp', 'ufw allow 443/tcp', 'ufw allow 443/udp']
                                 + (['ufw allow 853/tcp comment 3x-ui-auto-nginx'] if enabled else []))
                self.assertEqual(router.read_bytes(), previous[1])
                if not enabled:
                    self.assertEqual(main.read_bytes(), previous[0])
                    self.assertFalse(directory.exists())
                    self.assertNotIn('DNS-over-TLS:', result.stdout)
                    continue
                self.assertEqual(fragment.stat().st_mode & 0o777, 0o644)
                self.assertEqual(directory.stat().st_mode & 0o777, 0o755)
                include = f'include {directory}/*.conf;'
                self.assertEqual(main.read_text().count(include), 1)
                self.assertEqual(main.read_text(), previous[0].decode().replace('; }', f'; {include} }}'))
                self.assertNotRegex(include, r'[$\\]')
                dns = json.loads((self.root/'opt/AdGuardHome/managed.json').read_text())['dns_port']
                text = fragment.read_text(encoding='utf-8').replace(str(self.root), '')
                ipv6_listener = '    listen [::]:853 ssl;\n' if ipv6 else ''
                self.assertEqual(text, 'limit_conn_zone $binary_remote_addr zone=dot_conn:1m;\n'
                    'server {\n    listen 853 ssl;\n' + ipv6_listener +
                    '    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;\n'
                    '    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;\n'
                    '    ssl_protocols TLSv1.2 TLSv1.3;\n    limit_conn dot_conn 50;\n'
                    f'    proxy_pass 127.0.0.1:{dns};\n}}\n')
                summary = ('DNS-over-TLS: example.com, порт 853 (Android «Частный DNS»)' if ipv6 else
                           'DNS-over-TLS: example.com, port 853 (Android Private DNS)')
                self.assertIn(summary, ' '.join(result.stdout.split()))
                fragment.unlink()
                directory.rmdir()

    def test_dot_ufw_failure_restores_nginx_and_fails_installation(self):
        for preexisting in (False, True):
            with self.subTest(preexisting_directory=preexisting):
                self.calls.write_text('')
                main, router = self.dot_nginx_fixture(ipv6=True)
                previous = main.read_bytes(), router.read_bytes()
                directory = main.parent/'stream-dot.d'
                if preexisting:
                    directory.mkdir()
                    directory.chmod(0o755)
                result = self.final_result(True, 'dot-ufw', dot='y')
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertEqual((main.read_bytes(), router.read_bytes()), previous)
                self.assertFalse((directory/'adguard-dot.conf').exists())
                self.assertEqual(directory.exists(), preexisting)
                log = self.calls.read_text().splitlines()
                failure = log.index('ufw allow 853/tcp comment 3x-ui-auto-nginx')
                self.assertLess(log.index('systemctl reload nginx'), failure)
                self.assertLess(log.index('nginx-test', failure), log.index('systemctl reload nginx', failure))
                self.assertIn('UFW could not allow 853/tcp for DNS-over-TLS.', result.stdout + result.stderr)
                self.assert_core_credentials(result)
                self.assert_no_agh_credentials_or_success(result)
                self.assertRegex(result.stdout, r'AdGuard Home +Failed — rollback not verified')
                self.assertNotIn('DNS-over-TLS:', result.stdout)

    def test_agh_listeners_requires_tcp_dns_only_with_dot_file(self):
        self.assertEqual(self.run_shell(('cleanup_adguard', 'adguard_stage', 'install_adguard'),
                                       'install_adguard').returncode, 0)
        args = 'source "$HELPER_FIXTURE"; agh_config && agh_listeners'
        self.assertEqual(self.run_shell((), args).returncode, 0)
        fragment = self.root/'etc/nginx/stream-dot.d/adguard-dot.conf'
        fragment.parent.mkdir()
        fragment.touch()
        result = self.run_shell((), args)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('TCP DNS', result.stderr)
        self.assertEqual(self.run_shell((), args, DNS_TCP='y').returncode, 0)

    def assert_core_credentials(self, result):
        self.assertIn('3X-UI Auto Nginx — Installation Result', result.stdout)
        self.assertIn('https://example.com/panel/', result.stdout)
        self.assertRegex(result.stdout, r'Username: +panel-user')
        self.assertEqual(len(re.findall(r'Password: +generated-panel-secret', result.stdout)), 1)
        self.assertIn('Save these credentials', result.stdout)
        self.assertIn('core-health 1', self.calls.read_text())

    def test_final_result_agh_success_keeps_both_credentials(self):
        r = self.final_result(True)
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
        self.assert_core_credentials(r)
        self.assertRegex(r.stdout, r'\[✓\] AdGuard Home +Running \(v1\.0\.1\)')
        self.assertRegex(r.stdout, r'\[✓\] DNS-over-HTTPS +Ready')
        self.assertRegex(r.stdout, r'AdGuard Home: +https://example\.com/adg-'+'A'*12+'/')
        self.assertEqual(len(re.findall(r'Password: '+' +'+'A'*32, r.stdout)), 1)
        self.assertNotIn('A'*32, self.calls.read_text())

    def test_final_result_external_failure_keeps_credentials_without_ready_or_failed(self):
        for language in ('en', 'ru'):
            r = self.final_result(True, 'dns-failed', language=language)
            self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
            self.assertIn('https://example.com/panel/', r.stdout)
            self.assertIn('panel-user', r.stdout)
            self.assertEqual(r.stdout.count('generated-panel-secret'), 1)
            self.assertIn('upstream/bootstrap', r.stdout+r.stderr)
            self.assertNotRegex(r.stdout, r'\[✓\] DNS-over-HTTPS +(?:Ready|Готов)')
            self.assertNotIn('FAILED', r.stdout+r.stderr)
            self.assertEqual(r.stdout.count('A'*32), 1)

    def test_final_result_dot_external_failure_keeps_address_without_ready(self):
        self.dot_nginx_fixture()
        r = self.final_result(True, 'dns-failed', dot='y')
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn('DNS-over-TLS:',r.stdout)
        self.assertNotRegex(r.stdout,r'\[✓\] AdGuard Home DoT +Ready')
        self.assertIn('upstream/bootstrap',r.stdout+r.stderr)
        self.assertEqual(r.stdout.count('A'*32),1)

    def test_final_result_opt_out_keeps_only_core_credentials(self):
        r = self.final_result(False)
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
        self.assert_core_credentials(r)
        self.assertNotIn('AdGuard Home:', r.stdout)
        self.assertNotRegex(r.stdout, r'Login: +admin')
        self.assertNotIn('A'*32, r.stdout)
        self.assertNotIn('control/login', self.calls.read_text())

    def test_final_result_verified_rollback_keeps_core_credentials_and_fails(self):
        r = self.final_result(True, 'cookie-unusable')
        self.assertEqual(r.returncode, 1, r.stdout+r.stderr)
        self.assert_core_credentials(r)
        self.assertRegex(r.stdout, r'\[✓\] 3X-UI / Xray +Running')
        self.assertRegex(r.stdout, r'\[!\] AdGuard Home +Failed — rolled back')
        self.assertRegex(r.stdout, r'\[!\] DNS-over-HTTPS +Not installed')
        self.assertIn('The core 3X-UI stack remains operational.', ' '.join(r.stdout.split()))
        self.assert_no_agh_credentials_or_success(r)
        self.assertIn('core-health 2', self.calls.read_text())
        self.assertFalse((self.root/'opt/AdGuardHome').exists())

    def test_final_result_unverified_rollback_keeps_credentials_without_false_health(self):
        r = self.final_result(True, 'auth-http', unverified=True)
        self.assertEqual(r.returncode, 1, r.stdout+r.stderr)
        self.assert_core_credentials(r)
        self.assertIn('Post-rollback core health could not be verified.', r.stdout)
        self.assertRegex(r.stdout, r'\[!\] AdGuard Home +Failed — rollback not verified')
        for label in ('3X-UI / Xray', 'nginx', 'XHTTP', 'Diagnostics', 'Certificate renewal'):
            line = next(l for l in r.stdout.splitlines() if label in l and '[!]' in l)
            self.assertIn('Post-rollback health not verified', line)
            self.assertNotIn('[✓] '+label, r.stdout)
        self.assert_no_agh_credentials_or_success(r)
        self.assertIn('core-health 2', self.calls.read_text())

    def assert_no_agh_credentials_or_success(self, result):
        self.assertNotRegex(result.stdout, r'AdGuard Home: +https://')
        self.assertNotRegex(result.stdout, r'Login: +admin')
        self.assertNotIn('A'*32, result.stdout + result.stderr + self.calls.read_text())
        self.assertNotIn('[✓] AdGuard Home', result.stdout)
        self.assertNotIn('[✓] DNS-over-HTTPS', result.stdout)

    def test_production_python_has_no_assert_and_optional_directory_is_owned(self):
        import ast
        for name in ('x-ui-latest.sh', 'assets/adguard/managed.sh', 'assets/backup/x-ui-backup.sh'):
            source = (ROOT/name).read_text()
            for code in re.findall(r"<<'PY'\n(.*?)^PY$", source, re.M | re.S):
                self.assertFalse(any(isinstance(node, ast.Assert) for node in ast.walk(ast.parse(code))), name)
        self.assertIn('install -d -o root -g root -m 0755', function('activate_install_nginx'))
        self.assertNotIn('mkdir -p /etc/nginx/snippets/x-ui-auto-optional', INSTALLER)
        # Execute the actual directory-creation line under a restrictive umask.
        directory = self.root/'etc/nginx/snippets/x-ui-auto-optional'
        directory.chmod(0o700)
        line = next(l.strip() for l in function('activate_install_nginx').splitlines() if 'install -d' in l and '$tree/snippets/x-ui-auto-optional' in l).replace('$tree','/etc/nginx')
        r = self.run_shell((), 'umask 077; ' + relocate(line, self.root))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(directory.stat().st_mode & 0o777, 0o755)

    def test_live_and_staged_renderers_emit_matching_snippets(self):
        backup = (ROOT / 'assets/backup/x-ui-backup.sh').read_text()

        for path, variant in (('', 'legacy'), ('', 'pre-ip-headers'), ('', ''),
                              ('dns-AbCdEf123456', 'pre-ip-headers'), ('dns-AbCdEf123456', '')):
            with self.subTest(path=path, variant=variant):
                rendered = []
                for source in (HELPER, backup):
                    snippet = source.split('\nagh_snippet() {\n', 1)[1].split('\nEOFNG\n}', 1)[0]
                    command = ('agh_snippet() {\n' + snippet + '\nEOFNG\n}\n'
                               'AGH_PATH=adg-ABCDEFGHIJKL AGH_WEB_PORT=18081 AGH_DOH_PATH=$1 agh_snippet "$2"')
                    rendered.append(subprocess.check_output(['bash', '-c', command, 'fixture', path, variant]))
                self.assertEqual(*rendered)
                self.assertIn(f'location = /{path or "dns-query"} {{\n'.encode(), rendered[0])
                self.assertEqual(b'location ~ ' in rendered[0], variant != 'legacy')
                for header in (b'CF-Connecting-IP', b'True-Client-IP'):
                    self.assertEqual(rendered[0].count(b'proxy_set_header '+header+b' "";'),
                                     0 if variant else 3)

    def test_real_nginx_optional_include_and_exact_routes(self):
        nginx=os.environ.get('NGINX_BIN') or shutil.which('nginx')
        self.assertTrue(nginx, 'Real nginx is required')
        hits=[]
        forwarded=[]
        random_id='client-'+os.urandom(6).hex()
        class Backend(BaseHTTPRequestHandler):
            def record(self, method):
                hits.append((method,self.path))
                forwarded.append(tuple(self.headers.get(name) for name in ('CF-Connecting-IP', 'True-Client-IP')))
            def do_GET(self):
                self.record('GET');self.send_response(200);self.end_headers();self.wfile.write(b'backend')
            def do_POST(self):
                self.record('POST');self.send_response(200)
                self.send_header('Set-Cookie', 'agh_session=fixture; Path=/; HttpOnly; SameSite=Lax')
                self.end_headers();self.wfile.write(b'backend')
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Backend)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        optional=self.root/'optional';optional.mkdir()
        self.root.chmod(0o755)
        config=self.root/'nginx.conf'
        paths='\n'.join(f'{kind}_temp_path {self.root}/{kind};' for kind in ('client_body','proxy','fastcgi','uwsgi','scgi'))
        config.write_text(f'pid {self.root}/nginx.pid;\nerror_log stderr;\nevents {{}}\nhttp {{ access_log off;\n{paths}\nserver {{ listen 127.0.0.1:{port}; include {optional}/*.conf; location / {{ return 404; }} }} }}')
        cmd=[nginx,'-p',str(self.root)+'/', '-c',str(config)]
        for enabled in (False,True):
            public = '/dns-AbCdEf123456'
            if enabled:
                r=subprocess.run(['bash','-c',HELPER+'\nAGH_WEB_PORT=$PORT; AGH_PATH=adg-ABCDEFGHIJKL; AGH_DOH_PATH=$1; agh_snippet',
                                  'fixture', public[1:]], check=True, capture_output=True,text=True,
                                 env={**os.environ,'PORT':str(server.server_port)})
                (optional/'adguard.conf').write_text(r.stdout)
            checked=subprocess.run(cmd+['-t'],capture_output=True,text=True)
            self.assertEqual(checked.returncode,0,checked.stderr)
            subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            try:
                positive=tuple(public+suffix for suffix in ('', '/my-client?dns=fixture&extra=1',
                               '/'+random_id+'?dns=fixture', '/extra', '/A', '/'+'a'*63))
                cases=[(path,method,200 if enabled else 404) for path in positive for method in ('GET','POST')]
                invalid=tuple(public+suffix for suffix in ('/', '/client/extra', '/my-client/',
                              '/-bad', '/bad-', '/bad_id', '/bad.id', '/'+'a'*64,
                              '/adg-ABCDEFGHIJKL/control/status', '/panel/api'))
                invalid += ('/dns-query','/dns-query/my-client','/3000/test','/9090/api')
                cases += [(path,'GET',404) for path in invalid]
                cases += [('/adg-ABCDEFGHIJKL/control/status','GET',200 if enabled else 404)]
                cases += [(path,method,403 if enabled else 404) for path in positive for method in ('DELETE','PUT')]
                for path,method,status in cases:
                    before=len(hits)
                    url=f'http://127.0.0.1:{port}{path}'
                    r=subprocess.run(['curl','--noproxy','*','-s','-o','/dev/null','-w','%{http_code}','-X',method,
                                      '-H','CF-Connecting-IP: 203.0.113.7','-H','True-Client-IP: 203.0.113.8',url],text=True,capture_output=True)
                    self.assertEqual(r.stdout,str(status),(path,method,r.stderr))
                    if status==200:
                        expected='/control/status' if path.startswith('/adg-') else '/dns-query'+path[len(public):]
                        self.assertEqual(hits[before:],[(method,expected)])
                        self.assertEqual(forwarded[before:],[(None,None)])
                    else:self.assertEqual(len(hits),before,(path,method))
                if enabled:
                    response = subprocess.run(['curl', '--noproxy', '*', '-fsS', '-D', '-', '-o', '/dev/null',
                                               '-X', 'POST', f'http://127.0.0.1:{port}/adg-ABCDEFGHIJKL/control/login'],
                                              text=True, capture_output=True)
                    self.assertEqual(response.returncode, 0, response.stderr)
                    cookie = next(line for line in response.stdout.splitlines() if line.lower().startswith('set-cookie:'))
                    parts = [part.strip() for part in cookie.split(':', 1)[1].split(';')]
                    self.assertIn('agh_session=fixture', parts)
                    self.assertIn('Path=/adg-ABCDEFGHIJKL/', parts)
                    self.assertIn('secure', [part.lower() for part in parts])
                    self.assertIn('httponly', [part.lower() for part in parts])
                    self.assertIn('samesite=lax', [part.lower() for part in parts])
                    # The Secure policy is local to the admin prefix, not DoH.
                    doh = subprocess.run(['curl', '--noproxy', '*', '-fsS', '-D', '-', '-o', '/dev/null',
                                          '-X', 'POST', f'http://127.0.0.1:{port}{public}'],
                                         text=True, capture_output=True)
                    self.assertEqual(doh.returncode, 0, doh.stderr)
                    doh_cookie = next(line for line in doh.stdout.splitlines() if line.lower().startswith('set-cookie:'))
                    self.assertNotIn('secure', [part.strip().lower() for part in doh_cookie.split(';')[1:]])
                    self.assertIn(('POST','/control/login'),hits)
                    self.assertIn(('GET','/dns-query'),hits);self.assertIn(('POST','/dns-query'),hits)
                    self.assertIn(('GET','/control/status'),hits)
                else:self.assertEqual(hits,[])
            finally:
                subprocess.run(cmd+['-s','quit'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
                # Wait for pid removal before starting the next isolated instance.
                import time
                for _ in range(50):
                    if not (self.root/'nginx.pid').exists():break
                    time.sleep(.02)


if __name__=='__main__':unittest.main(verbosity=2)
