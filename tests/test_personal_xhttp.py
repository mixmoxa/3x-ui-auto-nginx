"""Validate fresh-install templates without sourcing or running the installer."""

import json
import hashlib
import tarfile
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
import shlex
import shutil
import socket
import ssl
import sqlite3
import subprocess
import tempfile
import threading
import time
import unittest

from certificate_fixtures import function


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "x-ui-latest.sh").read_text()
MONTHLY = ('@monthly certbot renew --non-interactive --pre-hook "systemctl stop nginx" '
           '--post-hook "systemctl start nginx" > /dev/null 2>&1')
FIXTURE = {
    "domain": "deploy.example", "reality_domain": "cover.example",
    "xhttp_path": "Session7AbC", "sub_path": "subscription", "json_path": "jsonsub",
    "panel_path": "panel", "ws_path": "websocket", "trojan_path": "trojan",
    "sub_port": "10001", "panel_port": "10002", "ws_port": "10003",
    "trojan_port": "10004", "mtr_backend_port": "10005",
    "ws_route": "/10003/websocket", "trojan_route": "/10004/trojan",
    "service_name": "/10004/trojan|trojan-multi",
    "diag_path": "/diagnostics/", "diag_token": "test-token", "emoji_flag": "test",
    "private_key": "test-private", "public_key": "test-public",
    "sub_uri": "https://deploy.example/subscription/",
    "json_uri": "https://deploy.example/jsonsub/",
    "gid_col": "", "gid_reality": "", "gid_ws": "", "gid_xhttp": "", "gid_trojan": "", "gid_hysteria": "",
    "INSTALL_WS_GRPC": "y",
    "http2_listen": " http2", "http2_on": "",
}


PANEL_DEFAULT_MASQUERADE = dict(type='', dir='', url='', rewriteHost=False, insecure=False,
                               content='', headers={}, statusCode=0)


def legacy_hysteria_source(source=SOURCE):
    """Deterministic prior Panel profile for legacy v3 fixtures, without Git history."""
    return source.replace('upstream xray {\n    server 127.0.0.1:8443 max_fails=0;\n    server 127.0.0.1:9443 backup;\n}',
                          'upstream xray { server 127.0.0.1:8443; }')


def template(target, source=SOURCE):
    """Extract one original heredoc; never execute its surrounding function."""
    if target.startswith('cat > ') and '/etc/nginx/' in target and 'render_core_nginx()' in source:
        filename = target.removeprefix('cat > ').strip('"').removeprefix('/etc/nginx/')
        target = f'cat > "$stage/{filename}"'
    matches = re.findall(r"^\s*" + re.escape(target) + r" <<(?:EOF|'EOF')\n(.*?)^EOF$", source, re.M | re.S)
    if len(matches) != 1:
        raise AssertionError(f"Expected one heredoc for {target}, found {len(matches)}")
    return matches[0]


def render(target, source=SOURCE, **variables):
    if target.endswith('/hysteria-cover.conf') and 'render_hysteria_cover()' in source:
        return subprocess.check_output(['bash','-eu','-c',function('render_hysteria_cover',source)+
                                        '\nrender_hysteria_cover "$1"', 'fixture',
                                        variables.get('reality_domain',FIXTURE['reality_domain'])], text=True)
    variables.setdefault("ipv6_listen", "listen [::]:80;" if target.endswith("80.conf") else "listen     [::]:443;")
    script = "shor=(a b c d e f g h)\ncat <<EOF\n" + template(target, source) + "EOF\n"
    return subprocess.check_output(
        ["bash", "-eu", "-c", script], text=True,
        env={**os.environ, **FIXTURE, **variables},
    )


def core_params(variables):
    p = {**FIXTURE, **variables}
    return dict(p, flag=p['emoji_flag'], short_ids=list('abcdefgh'), ws_grpc=p['INSTALL_WS_GRPC']=='y',
                ws_route=f"/{p['ws_port']}/{p['ws_path']}", xhttp_route='/'+p['xhttp_path'],
                service_name=f"/{p['trojan_port']}/{p['trojan_path']}|{p['trojan_path']}-multi",
                certificate=f"/etc/letsencrypt/live/{p['reality_domain']}/fullchain.pem",
                key_file=f"/etc/letsencrypt/live/{p['reality_domain']}/privkey.pem")


def seed(group_id=False, source=SOURCE, *, expected_group_ids=None, **variables):
    from unittest.mock import patch
    from test_integrated_features import helper
    if 'core-roles.json' not in source:
        return historical_seed(group_id, source, **variables)
    p = core_params(variables)
    module = helper('inbounds')
    columns = 'user_id up down total remark enable expiry_time listen port protocol settings stream_settings tag sniffing'
    with sqlite3.connect(':memory:') as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('CREATE TABLE inbounds(id INTEGER PRIMARY KEY,'+','.join(k+' TEXT' for k in columns.split())+')')
        db.execute("""CREATE TABLE hosts(id INTEGER PRIMARY KEY, inbound_id INTEGER REFERENCES inbounds(id),
            sort_order INTEGER, remark TEXT, address TEXT, port INTEGER, security TEXT, fingerprint TEXT, alpn TEXT,
            is_disabled INTEGER DEFAULT 0, sni TEXT DEFAULT '', final_mask TEXT DEFAULT '', mux_params TEXT DEFAULT '',
            sockopt_params TEXT DEFAULT '' """+(',group_id TEXT NOT NULL' if group_id else '')+')')
        with patch.object(module, 'new_group_id', wraps=module.new_group_id) as groups:
            module.insert_initial_inbounds(db, p)
            if expected_group_ids is not None and groups.call_count != expected_group_ids:
                raise AssertionError('Unexpected number of generated Host groups')
        rows = {r['remark'].split()[-1]:dict(r) for r in db.execute('SELECT * FROM inbounds')}
        hosts = [dict(h) for h in db.execute('SELECT * FROM hosts')]
    if source == legacy_hysteria_source():
        for name in ('ws','trojan-grpc'):
            rows[name]['enable'] = '0'
        stream = json.loads(rows['hysteria2']['stream_settings'])
        del stream['hysteriaSettings']['masquerade'], stream['tlsSettings']['rejectUnknownSni']
        stream['tlsSettings']['serverName'] = p['domain']
        stream['tlsSettings']['certificates'][0].update(certificateFile='/root/cert/'+p['domain']+'/fullchain.pem',
                                                       keyFile='/root/cert/'+p['domain']+'/privkey.pem')
        rows['hysteria2']['stream_settings'] = json.dumps(stream)
        next(h for h in hosts if h['remark']=='hysteria2')['address'] = p['domain']
    return rows, hosts


def historical_seed(group_id, source, **variables):
    """Execute generated inbound/Host INSERTs against both supported Host schemas."""
    setup = re.search(r"    local gid_col=.*?^    fi", function("configure_xui_db", source), re.M | re.S).group()
    generator = function('gen_group_id', source)
    script = (
        'sqlite3() { echo "$HOST_TEST_SCHEMA"; }\n' + generator +
        '\nemit() {\n' + setup + '\nshor=(a b c d e f g h)\ncat <<EOF\n' +
        template("sqlite3 $XUIDB", source) + 'EOF\n}\nemit\n'
    )
    result = subprocess.run(["bash", "-u", "-c", script], check=True, capture_output=True, text=True, env={
        **os.environ, **FIXTURE, **variables, "XUIDB": "/fixture/x-ui.db",
        "HOST_TEST_SCHEMA": "group_id" if group_id else "id",
    })
    sql = result.stdout
    blocks = re.findall(r'^INSERT INTO "inbounds"\s.*?^\);', sql, re.M | re.S)
    columns = re.search(r'\(("user_id".*?)\)\s*VALUES', blocks[0], re.S).group(1)
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("CREATE TABLE inbounds (id INTEGER PRIMARY KEY," + columns + ")")
        db.execute('''CREATE TABLE hosts (
            id INTEGER PRIMARY KEY, inbound_id INTEGER NOT NULL REFERENCES inbounds(id),
            sort_order INTEGER, remark TEXT, address TEXT, port INTEGER, security TEXT,
            fingerprint TEXT, alpn TEXT, is_disabled INTEGER DEFAULT 0,
            sni TEXT DEFAULT '', final_mask TEXT DEFAULT '', mux_params TEXT DEFAULT '',
            sockopt_params TEXT DEFAULT '' ''' + (", group_id TEXT NOT NULL" if group_id else "") + ")")
        for block in blocks:
            db.execute(block)
        db.execute(re.search(r'^INSERT INTO "hosts".*?;', sql, re.M | re.S).group())
        rows = {row["remark"].split()[-1]: dict(row) for row in db.execute("SELECT * FROM inbounds")}
        return rows, [dict(row) for row in db.execute("SELECT * FROM hosts")]


def inbounds(**variables):
    return seed(**variables)[0]


SHARED = "cat > /etc/nginx/snippets/includes.conf"
MAIN = 'cat > "/etc/nginx/sites-available/${domain}"'
ACME = 'cat > /etc/nginx/sites-available/80.conf'


def cover_rate_snippets(nginx_root):
    """Stage the actual includes next to a private nginx.conf and return the zone declarations."""
    directory = nginx_root / 'snippets'
    directory.mkdir(parents=True, exist_ok=True)
    for name in ('limit', 'error', 'static', 'redirect'):
        filename = f'xui-cover-{name}.conf'
        (directory / filename).write_text(template(f'cat > /etc/nginx/snippets/{filename}'))
    return '\n'.join(line for line in render(ACME).splitlines() if line.startswith('limit_req_zone '))


class PersonalXHTTP(unittest.TestCase):
    def test_additional_connection_questions_and_ports(self):
        script = r'''
source "$1"
confirm_destructive_reinstall() { :; }
validate_domains() { :; }
preflight_base_os() { :; }
preflight_panel_release() { :; }
make_port() {
    printf '\nFLAGS:%s:%s:%s:%s:%s\n' "${INSTALL_WS_GRPC:-n}" "$INSTALL_VISION" "$INSTALL_AWG" "$INSTALL_XHTTP_CDN" "$CREATE_CLIENT"
    printf 'PORTS:%s\n' "$*"
    exit 0
}
main
'''
        questions = (
            'Set up the outdated VLESS WebSocket and Trojan gRPC connections?\n[y/N]: ',
            'Set up an additional VLESS TCP/TLS',
            'Set up an additional AmneziaWG connection?\n[y/N]: ',
            'Add an additional CDN-compatible XHTTP connection?\n[y/N]: ',
        )
        cases = (
            ('n\nN\nn\nn\ny\n', False, 'n:n:n:n:y', 0),
            ('n\n\nn\nn\ny\n', False, 'n:n:n:n:y', 0),
            ('n\n', False, 'n:n:n:n:n', 0),
            ('n\ny\nN\nn\ny\ny\nn\nn\ny\n', True, 'n:n:y:y:y', 0),
            ('n\ny\n\nn\nn\nn\nn\nn\ny\n', True, 'n:n:n:n:y', 0),
            ('n\ny\n', True, 'n:n:n:n:n', 0),
            ('n\nbad\nY\nbad\nY\ny\nvision.example\ny\ny\nn\nn\ny\n', True, 'y:y:y:y:y', 2),
        )
        for answers, additional, flags, invalid in cases:
            with self.subTest(answers=answers):
                result = subprocess.run(['bash', '-eu', '-c', script, 'fixture', str(ROOT/'x-ui-latest.sh')],
                                        input=answers, text=True, capture_output=True, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('Set up additional connections?\n  Warning:', result.stdout)
                self.assertIn('FLAGS:'+flags, result.stdout)
                self.assertEqual(result.stdout.count('Please enter y or n.'), invalid)
                ports = 'sub_port panel_port ' + ('ws_port trojan_port ' if flags.startswith('y') else '') + 'mtr_backend_port'
                self.assertIn('PORTS:'+ports+'\n', result.stdout)
                if additional:
                    order = [result.stdout.index(question) for question in questions]
                    self.assertEqual(order, sorted(order))
                else:
                    for question in questions:
                        self.assertNotIn(question, result.stdout)

    def test_declined_ws_grpc_produce_only_core_artifacts(self):
        for group_id in (False, True):
            with self.subTest(group_id=group_id):
                rows, hosts = seed(group_id=group_id, expected_group_ids=3 if group_id else 0, INSTALL_WS_GRPC='n')
                self.assertEqual(set(rows), {'reality', 'xhttp', 'hysteria2'})
                self.assertEqual({host['remark'] for host in hosts}, set(rows))
        shared = render(SHARED, INSTALL_WS_GRPC='n')
        for route in ('/10003/websocket', '/10004/trojan', '127.0.0.1:10003', '127.0.0.1:10004'):
            self.assertNotIn(route, shared)

    def test_selected_ws_grpc_preserve_exact_artifacts_except_enable(self):
        base = subprocess.check_output(['git', 'show', '661b9f6fd3629efe5cc1187e0bc2bc1a15dbb04e:x-ui-latest.sh'],
                                       cwd=ROOT, text=True)
        selected = {'INSTALL_WS_GRPC': 'y'}
        current_proxies, separator, cover = render(SHARED, **selected).partition('\n    location = /__xui_cover_backend_error {')
        baseline_proxies = render(SHARED, base).rsplit('\n    location / {', 1)[0]
        self.assertEqual(current_proxies, baseline_proxies)
        self.assertTrue(separator)
        self.assertIn('include snippets/xui-cover-static.conf;', cover)
        seed(group_id=True, expected_group_ids=5, **selected)
        for group_id in (False, True):
            current, hosts = seed(group_id, **selected)
            previous, old_hosts = historical_seed(group_id, base)
            for name in ('ws', 'trojan-grpc'):
                self.assertEqual((current[name]['enable'],previous[name]['enable']), ('1','0'))
                previous[name]['enable'] = '1'
            for collection in (current,previous):
                for row in collection.values():
                    for key in ('settings','stream_settings','sniffing'):
                        row[key] = json.loads(row[key])
            for name in ('reality', 'xhttp', 'hysteria2'):
                previous[name]['sniffing']['routeOnly'] = True
            self.assertEqual(current, previous)
            for row in hosts + old_hosts:
                if group_id: self.assertRegex(row.pop('group_id'), '^[a-z0-9]{16}$')
            self.assertEqual(hosts, old_hosts)
            self.assertEqual(render('sqlite3 $XUIDB').strip(),
                             render('sqlite3 $XUIDB',base).split('INSERT INTO "inbounds"')[0].strip())

    def test_installation_summary_reports_ws_grpc_only_when_selected(self):
        script = '''
source "$1"
ufw() { echo 'Status: active'; }
timedatectl() { echo UTC; }
show_results
'''
        for choice in ('n', 'y'):
            with self.subTest(ws_grpc=choice):
                result = subprocess.check_output(['bash', '-eu', '-c', script, 'fixture', str(ROOT/'x-ui-latest.sh')],
                                                 text=True, env={**os.environ, **FIXTURE, 'INSTALL_WS_GRPC': choice,
                                                                 'config_username': 'fixture', 'config_password': 'fixture'})
                result = ' '.join(result.split())
                self.assertIn('Enabled by default: REALITY · XHTTP · Hysteria2', result)
                self.assertEqual('Optional profiles: WS · Trojan gRPC' in result, choice == 'y')

    def test_vless_seed_supplies_json_subscription_encryption(self):
        # v3.9.0 genVless reads the outbound encryption from these inbound settings.
        for name in ('reality', 'ws', 'xhttp'):
            with self.subTest(profile=name):
                self.assertEqual(json.loads(inbounds()[name]['settings']).get('encryption'), 'none')

    def test_panel_directory_errors_abort_before_following_operations(self):
        # Run the original function, including its caller's `||` context (no errexit).
        for failed in (1, 2):
            with self.subTest(cd=failed), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                calls = root/'calls'
                (root/'archive').write_text('verified fixture')
                panel = function('install_panel').replace('/usr/local', str(root/'local'))
                mock = '''
record() { printf '%s\\n' "$*" >> "$CALLS"; }
cd() { (( CD_COUNT+=1 )); record "cd $CD_COUNT"; [[ "$CD_COUNT" != "$FAIL_CD" ]]; }
apt-get() { :; }
curl() { :; }
_validate_panel_version() { :; }
_arch() { echo amd64; }
mktemp() { echo "$ROOT/archive"; }
_download_panel_archive() { record download; }
rm() { record remove; }
tar() { record extract; }
chmod() { record chmod; }
install() { record install-cli; }
_panel_initial_config() { record initial-config; }
cp() { record copy-service; }
systemctl() { record systemctl; }
msg_ok() { record success; }
CD_COUNT=0
'''
                result = subprocess.run(['bash','-u','-c', mock+panel+'\ninstall_panel || exit 1'],
                                        env={**os.environ,'PANEL_VERSION':'v3.9.0','FAIL_CD':str(failed),
                                             'ROOT':str(root),'CALLS':str(calls),'PANEL_TAG':'v3.9.0','PANEL_ARCHIVE':str(root/'archive')}, text=True, capture_output=True)
                events = calls.read_text().splitlines()
                self.assertIn(f'cd {failed}', events, 'chdir failure must actually be reached')
                self.assertNotEqual(result.returncode, 0, f'continued after failed cd: {events}')
                self.assertEqual(events[-1], f'cd {failed}', 'no operation may follow failed chdir')
                self.assertNotIn('success', events)

    def test_shell_syntax(self):
        subprocess.run(["bash", "-n", str(ROOT / "x-ui-latest.sh")], check=True)

    def test_installer_branding_and_domain_prompts(self):
        startup = SOURCE[SOURCE.index("msg_ok()"):SOURCE.index("# ─── Pre-flight checks")]
        result = subprocess.run(["bash", "-eu", "-c", startup], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("ui_header", function("manager_menu"))
        self.assertIn("3X-UI AUTO NGINX", function("ui_header"))
        self.assertNotIn("X-UI-PRO", result.stdout.upper())
        self.assertNotIn("X-UI Secure Panel", SOURCE)
        helpers = '\n'.join(re.findall(r'^msg_\w+\(\).*$', SOURCE, re.M))
        script = helpers + '\n' + function("valid_hostname") + '\n' + function("validate_domains") + '\nvalidate_domains\nprintf "%s|%s" "$domain" "$reality_domain"\n'
        for provided in (False, True):
            with self.subTest(cli_domains=provided):
                result = subprocess.run(["bash", "-eu", "-c", script], capture_output=True, text=True,
                                        input="panel.example.com\nreality.example.com\n", env={**os.environ,
                                        "domain": "panel.example.com" if provided else "",
                                        "reality_domain": "reality.example.com" if provided else ""})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                self.assertTrue(result.stdout.endswith("panel.example.com|reality.example.com"))
                for prompt in ("Enter the domain for your 3X-UI panel:", "Enter the domain for VLESS REALITY:"):
                    self.assertEqual(prompt in result.stdout, not provided)

    def test_cpu_capabilities_are_advisory_and_fixture_driven(self):
        cpu = function("check_cpu")
        self.assertNotIn("This is required for correct operation of the Xray core.", SOURCE)
        self.assertNotRegex(cpu, r"\b(?:exit|read|sleep|msg_err)\b")
        self.assertNotRegex(SOURCE, r"(?<!-)-(?:ignore_qemu|force_cpu|force)\b")
        helpers = '\n'.join(re.findall(r'^msg_\w+\(\).*$', SOURCE, re.M))
        cases = (
            ("qemu-aes", "x86_64", "model name : QEMU Virtual CPU\nflags : fpu\taes\tsse\n", "ok", False),
            ("qemu-no-aes", "x86_64", "model name : QEMU Virtual CPU\nflags : fpu sse\n", "warn", True),
            ("intel-aes", "x86_64", "model name : Intel CPU\nflags : fpu aes\n", "ok", False),
            ("amd-no-aes", "x86_64", "model name : AMD CPU\nflags : fpu sse\n", "warn", False),
            ("arm-aes", "aarch64", "Features : fp asimd aes pmull\n", "ok", False),
            ("arm-no-aes", "aarch64", "Features : fp asimd\n", "warn", False),
            ("no-model", "i686", "flags : aes\n", "ok", False),
            ("no-flags", "x86_64", "model name : QEMU Virtual CPU\n", "info", False),
            ("empty-flags", "x86_64", "flags :  \t\n", "info", False),
            ("no-features", "arm64", "model name : ARM CPU\n", "info", False),
            ("missing-file", "x86_64", None, "info", False),
            ("unreadable-file", "x86_64", "directory", "info", False),
            ("aes-substrings", "x86_64", "flags : vaes aesni not_aes\n", "warn", False),
            ("wrong-field", "aarch64", "flags : aes\n", "info", False),
            ("unassessed-arch", "riscv64", "Features : aes\n", "info", False),
        )
        for name, arch, content, level, qemu_advice in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "cpuinfo"
                if content == "directory":
                    path.mkdir()
                elif content is not None:
                    path.write_text(content)
                script = helpers + '\n' + cpu + r'''
uname() { [[ "$*" == -m ]] && printf '%s\n' "$CPU_ARCH"; }
check_cpu "$CPUINFO"
printf 'CPU_STATE|%s|%s\n' "$CPU_SUPPORT_LEVEL" "$CPU_SUPPORT_TEXT"
'''
                result = subprocess.run(["bash", "-euo", "pipefail", "-c", script], capture_output=True, text=True,
                                        env={**os.environ, "CPU_ARCH": arch, "CPUINFO": str(path)})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                lines = result.stdout.splitlines()
                marker = next(line for line in lines if line.startswith("CPU_STATE|"))
                actual_level, text = marker.split("|", 2)[1:]
                self.assertEqual(actual_level, level)
                expected_text = {"ok": "Compatible (hardware AES available)",
                                 "warn": "Compatible — hardware AES unavailable",
                                 "info": "Compatible (acceleration not assessed)"}
                self.assertEqual(text, expected_text[level])
                self.assertEqual("host-passthrough" in result.stdout, qemu_advice)
                warnings = [line for line in lines if not line.startswith("CPU_STATE|")]
                if level == "warn":
                    self.assertTrue(warnings)
                    self.assertTrue(all("\x1b" not in line for line in warnings))
                    self.assertIn("Xray can run", result.stdout)
                    self.assertIn("Continuing installation.", result.stdout)
                else:
                    self.assertEqual(warnings, [])

    def test_final_summary_is_honest_and_only_follows_health_gate(self):
        summary = function("show_results")
        self.assertNotIn("/root/cert/${reality_domain}", summary)
        self.assertNotRegex(summary, r"\|\s*x-ui\b")
        self.assertNotIn("nginx -t", summary)
        self.assertLess(function("main").index("check_installation"), function("main").index("show_results"))
        helpers = '\n'.join(re.findall(r'^msg_\w+\(\).*$', SOURCE, re.M))
        # Run the actual main ordering/summary on files; installer operations are no-ops.
        mocks = '\n'.join(name + '() { :; }' for name in (
            "preflight_base_os", "prepare_base_os", "prepare_system_dns", "finish_initial_reboot", "write_managed_state",
            "select_security", "select_vision", "select_client", "select_xhttp_cdn","preflight_xhttp_cdn","preflight_cover_sites","preflight_integrated_features", "select_amneziawg", "preflight_amneziawg", "preflight_panel_release", "make_port", "select_adguard", "cleanup_adguard", "validate_domains", "clean_previous_install", "install_packages", "setup_firewall", "get_server_ip",
            "get_ssl_certs", "install_panel", "configure_nginx", "configure_xui_db", "install_clash_sub",
            "install_fake_site", "install_diagnostics", "tune_system", "install_backup_tool", "setup_certificate_renewal", "setup_acme_http", "confirm_destructive_reinstall", "write_managed_state",
        )) + r'''
systemctl() { echo "systemctl $*" >> "$SUMMARY_LOG"; [[ "$*" == 'is-enabled --quiet x-ui' ]]; }
x-ui() { echo "x-ui $*" >> "$SUMMARY_LOG"; [[ "$*" == restart ]]; }
ufw() {
    echo "ufw $*" >> "$SUMMARY_LOG"
    [[ "$*" == status && "$UFW_STATE" != unknown ]] || return 1
    echo "Status: $UFW_STATE"
}
check_installation() { echo health-gate >> "$SUMMARY_LOG"; [[ "$FAIL_GATE" == 0 ]]; }
'''
        certificates = tuple(
            f"etc/letsencrypt/live/{domain}/{name}"
            for domain in (FIXTURE["domain"], FIXTURE["reality_domain"])
            for name in ("fullchain.pem", "privkey.pem")
        ) + tuple(f"root/cert/{FIXTURE['domain']}/{name}" for name in ("fullchain.pem", "privkey.pem"))
        scenarios = (("active", False, False, False, None), ("inactive", False, False, False, None),
                     ("unknown", False, False, False, None), ("active", True, False, False, None),
                     ("active", False, True, False, None), ("active", False, False, True, None))
        scenarios += tuple(("active", False, False, False, path) for path in certificates)
        scenarios = tuple((*scenario, "ok") for scenario in scenarios)
        scenarios += (("active", False, False, False, None, "warn"), ("active", False, False, False, None, "info"))
        for state, missing_assets, failed_version, failed_gate, missing_certificate, cpu_level in scenarios:
            with self.subTest(ufw=state, missing_assets=missing_assets, version_failure=failed_version, gate_failure=failed_gate, missing_certificate=missing_certificate, cpu=cpu_level), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                relocated = summary
                for path in ("/etc/letsencrypt/live", "/root/cert", "/var/www/diagnostics", "/usr/local/lib/3x-ui-pro",
                             "/usr/local/bin/x-ui-backup", "/usr/local/x-ui/x-ui"):
                    relocated = relocated.replace(path, str(root) + path)
                binary = root / "usr/local/x-ui/x-ui"
                binary.parent.mkdir(parents=True)
                binary.write_text('''#!/bin/sh
echo "binary $*" >> "$SUMMARY_LOG"
[ "$FAIL_VERSION" = 0 ] || exit 1
echo 'x-ui 3.9.0'
''')
                binary.chmod(0o755)
                if not missing_assets:
                    for relative in certificates:
                        path = root / relative
                        path.parent.mkdir(parents=True, exist_ok=True)
                        if relative.startswith("root/cert/"):
                            path.symlink_to(root / f"etc/letsencrypt/live/{FIXTURE['domain']}/{path.name}")
                        else:
                            path.write_text("fixture certificate")
                    if missing_certificate:
                        (root / missing_certificate).unlink()
                self.assertFalse((root / f"root/cert/{FIXTURE['reality_domain']}").exists())
                if not missing_assets:
                    for name in ("var/www/diagnostics/index.html", "var/www/diagnostics/speedtest.js",
                                 "var/www/diagnostics/speedtest_worker.js", "usr/local/lib/3x-ui-pro/mtr-backend.py",
                                 "usr/local/bin/x-ui-backup"):
                        path = root / name
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text("fixture file")
                        path.chmod(0o755)
                log = root / "calls"
                cpuinfo = root / "cpuinfo"
                cpuinfo.write_text("model name : QEMU Virtual CPU\n" +
                                   {"ok": "flags : aes\n", "warn": "flags : fpu\n", "info": ""}[cpu_level])
                script = (helpers + '\n' + mocks + '\nuname() { echo x86_64; }\n' + function("check_cpu") +
                          '\ncheck_cpu "$CPUINFO"\n' + relocated + '\n' + function("main") + '\nmain\n')
                environment = {
                    **os.environ, **FIXTURE, "SUMMARY_LOG": str(log), "UFW_STATE": state,
                    "FAIL_GATE": "1" if failed_gate else "0", "FAIL_VERSION": "1" if failed_version else "0",
                    "CPUINFO": str(cpuinfo), "INSTALL_AGH": "n",
                    "config_username": "fixture-user", "config_password": "fixture-password",
                }
                result = subprocess.run(["bash", "-euo", "pipefail", "-c", script], capture_output=True, text=True, env=environment)
                self.assertEqual(result.returncode, 1 if failed_gate else 0, result.stderr)
                text = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout)
                calls = log.read_text().splitlines()
                self.assertEqual(calls[:3], ["systemctl is-enabled --quiet x-ui", "x-ui restart", "health-gate"])
                if failed_gate:
                    self.assertNotIn("Installation Result", text)
                    self.assertNotIn("fixture-password", text)
                    self.assertEqual(len(calls), 3)
                    continue
                self.assertEqual(calls[3:], ["binary -v", "ufw status"])
                for item in ("3X-UI Auto Nginx — Installation Result", "Panel:", "Diagnostics", "Username: fixture-user",
                             "Password: fixture-password", "Backup:", "x-ui-backup backup", "Certificate renewal",
                             "https://deploy.example/panel/", "https://deploy.example/panel/diag",
                             "Enabled by default: REALITY · XHTTP · Hysteria2", "Optional profiles: WS · Trojan gRPC"):
                    self.assertIn(item, ' '.join(text.split()))
                self.assertEqual("(3X-UI 3.9.0)" in text, not failed_version)
                if (state,missing_assets,failed_version,failed_gate,missing_certificate,cpu_level)==('active',False,False,False,None,'ok'):
                    ui_helpers='\n'.join(function(n) for n in ('ui_title',))
                    for language in ('en','ru'):
                        rendered=subprocess.run(['bash','-euo','pipefail','-c',ui_helpers+'\n'+script],capture_output=True,text=True,
                            env={**environment,'UI_INTERACTIVE':'1','UI_LANG':language})
                        self.assertEqual(rendered.returncode,0,rendered.stderr)
                        phases=[int(n) for n in re.findall(r'^  \[(\d+)\] ',rendered.stdout,re.M)]
                        self.assertEqual(phases,list(range(1,9)))
                        self.assertIn('INSTALLATION COMPLETED' if language=='en' else 'УСТАНОВКА ЗАВЕРШЕНА',rendered.stdout)
                        self.assertIn('SYSTEM PREPARATION' if language=='en' else 'ПОДГОТОВКА СИСТЕМЫ',rendered.stdout)
                        self.assertEqual(rendered.stdout.count('fixture-password'),1)
                cpu_line = next(line for line in result.stdout.splitlines() if "CPU support" in line)
                self.assertNotIn("\x1b", cpu_line)
                self.assertIn({"ok": "[✓]", "warn": "[!]", "info": "[i]"}[cpu_level], cpu_line)
                self.assertIn("Compatible", cpu_line)
                self.assertIn({"ok": "hardware AES available", "warn": "hardware AES unavailable",
                               "info": "acceleration not assessed"}[cpu_level], cpu_line)
                self.assertNotRegex(cpu_line, r"Unsupported|Failed|Unsafe")
                self.assertLess(text.index("3X-UI / Xray"), text.index("CPU support"))
                self.assertLess(text.index("CPU support"), text.index("nginx"))
                firewall_line = next(line for line in result.stdout.splitlines() if "Firewall / UFW" in line)
                self.assertNotIn("\x1b", firewall_line)
                self.assertIn("[✓]" if state == "active" else "[!]", firewall_line)
                self.assertIn(state.capitalize(), firewall_line)
                if state != "active":
                    self.assertIn("review firewall settings", firewall_line)
                for label in ("TLS certificates", "Diagnostics", "Backup / Restore"):
                    line = next(line for line in result.stdout.splitlines() if label in line and ("[✓]" in line or "[!]" in line))
                    warning = missing_assets or (label == "TLS certificates" and missing_certificate is not None)
                    self.assertNotIn("\x1b", line)
                    self.assertIn("[!]" if warning else "[✓]", line)
                    if label == "TLS certificates":
                        self.assertIn("Check certificate files" if warning else "Ready", line)

    def firewall(self, status, connection="", sshd="", fail="", sshd_exit="0", socket_state="inactive", socket_listen="", socket_exit="0", added=""):
        # Run only setup_firewall; mock all UFW/sshd operations on private files.
        mock = '''ufw() {
    printf '%s\\n' "$*" >> "$FIREWALL_TEST_ROOT/calls"
    [[ "$*" == "$FAIL_UFW" ]] && return 1
    case "$*" in
        status)
            [[ "$LC_ALL" == C ]] || return 1
            printf 'Status: %s\\n' "$(cat "$FIREWALL_TEST_ROOT/status")" ;;
        'show added') echo "$ADDED" ;;
        allow*)
            grep -qxF "$2" "$FIREWALL_TEST_ROOT/rules" || printf '%s\\n' "$2" >> "$FIREWALL_TEST_ROOT/rules" ;;
        '--force enable') echo active > "$FIREWALL_TEST_ROOT/status" ;;
        *) return 2 ;;
    esac
}
sshd() {
    echo "sshd $*" >> "$FIREWALL_TEST_ROOT/calls"
    printf '%s\\n' "$SSHD_OUTPUT"
    return "$SSHD_EXIT"
}
msg_err() { echo "$1" >&2; }
systemctl() {
    case "$*" in
        'is-active ssh.socket') printf '%s' "$SOCKET_STATE"; [[ "$SOCKET_STATE" == active ]] ;;
        'show ssh.socket -p Listen --value') printf '%s' "$SOCKET_LISTEN"; return "$SOCKET_EXIT" ;;
        *) return 1 ;;
    esac
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "status").write_text(status)
            (root / "rules").write_text("2222/tcp\n")
            result = subprocess.run(
                ["bash", "-u", "-c", mock + function("setup_firewall") + "\nsetup_firewall\n"],
                text=True, capture_output=True, env={
                    **os.environ, "FIREWALL_TEST_ROOT": tmp, "SSH_CONNECTION": connection,
                    "SSHD_OUTPUT": sshd, "SSHD_EXIT": sshd_exit, "FAIL_UFW": fail, "ADDED": added, "panel_port": FIXTURE["panel_port"],
                    "SOCKET_STATE": socket_state, "SOCKET_LISTEN": socket_listen, "SOCKET_EXIT": socket_exit, "INSTALL_SECURITY": "n",
                },
            )
            return result, (root / "calls").read_text().splitlines(), (root / "rules").read_text().splitlines(), (root / "status").read_text().strip()

    def test_firewall_socket_activation_preserves_all_confirmed_ssh_ports(self):
        cases = [('', '127.0.0.1:2222 (Stream)', {2222}),
                 ('', '0.0.0.0:2222 (Stream) [2001:db8::22]:2200 (Stream) 2223 (Stream)', {2222,2200,2223}),
                 ('198.51.100.10 54321 203.0.113.5 2224', '[::]:2222 (Stream)', {2222,2224})]
        for connection, listen, expected in cases:
            with self.subTest(listen=listen):
                result,calls,_,state=self.firewall('inactive',connection,'port 22',socket_state='active',socket_listen=listen)
                self.assertEqual(result.returncode,0,result.stderr)
                ssh={int(call.split()[1].split('/')[0]) for call in calls if call.startswith('allow ') and call.endswith('/tcp') and call not in ('allow 80/tcp','allow 443/tcp')}
                self.assertEqual(ssh,expected)
                self.assertEqual(state,'active')
        for listen in ('','[2001:db8::2222] (Stream)','0.0.0.0:2222 (Stream) unparsed','/run/ssh.sock (Stream)','[::]:65536 (Stream)'):
            result,calls,_,state=self.firewall('inactive','198.51.100.10 54321 203.0.113.5 22','port 22',socket_state='active',socket_listen=listen)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(state,'inactive'); self.assertNotIn('--force enable',calls)
            self.assertIn('WARNING',result.stderr)
        result,calls,_,state=self.firewall('inactive',sshd='port 22',socket_state='active',socket_listen='[::]:2222 (Stream)',socket_exit='1')
        self.assertEqual(state,'inactive'); self.assertNotIn('--force enable',calls)

    def test_firewall_does_not_replace_matching_admin_rules(self):
        result,calls,_,state=self.firewall('inactive',sshd='port 2222',
            added="ufw allow 80/tcp comment 'web'\nufw deny 443/tcp\nufw reject 2222/tcp")
        self.assertNotIn('allow 80/tcp',calls)
        self.assertNotIn('allow 443/tcp',calls)
        self.assertNotIn('allow 2222/tcp',calls)
        self.assertNotIn('--force enable',calls)
        self.assertEqual(state,'inactive')
        self.assertIn('2222',result.stderr)

    def test_firewall_active_preserves_existing_policy(self):
        result, calls, rules, status = self.firewall("active", sshd="port 22")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, ["status", "show added", "allow 80/tcp", "allow 443/tcp", "allow 443/udp"])
        self.assertEqual(rules, ["2222/tcp", "80/tcp", "443/tcp", "443/udp"])
        self.assertEqual(status, "active")

    def test_firewall_inactive_uses_connection_ssh_port(self):
        for port in ("2222", "22", "00022", "65535"):
            with self.subTest(port=port):
                result, calls, _, status = self.firewall("inactive", f"198.51.100.10 54321 203.0.113.5 {port}", "port 9999")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls, ["status", "show added", "allow 80/tcp", "allow 443/tcp", "allow 443/udp", "sshd -T"] + [f"allow {value}/tcp" for value in sorted({int(port),9999})] + ["--force enable"])
                self.assertEqual(status, "active")

    def test_firewall_inactive_falls_back_to_effective_sshd_ports(self):
        for connection in ("", "invalid", "a b c 0", "a b c 65536", "a b c 99999999999999999999", "a b c 22 extra"):
            with self.subTest(connection=connection):
                result, calls, rules, status = self.firewall("inactive", connection, "port 2222\nport 2200\nport 2222\nport 0\nport 65536\nport invalid\npermitrootlogin yes")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls, ["status", "show added", "allow 80/tcp", "allow 443/tcp", "allow 443/udp", "sshd -T", "allow 2200/tcp", "allow 2222/tcp", "--force enable"])
                self.assertNotIn("22/tcp", rules)
                self.assertEqual(status, "active")

    def test_firewall_inactive_unknown_ssh_warns_without_enabling(self):
        for output, code in (("", "0"), ("port 0\nport 65536\nport invalid", "0"), ("port 22", "1")):
            with self.subTest(output=output, code=code):
                result, calls, _, status = self.firewall("inactive", "invalid", output, sshd_exit=code)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls, ["status", "show added", "allow 80/tcp", "allow 443/tcp", "allow 443/udp", "sshd -T"])
                self.assertEqual(status, "inactive")
                self.assertIn("WARNING", result.stderr)
                self.assertIn("SSH port could not be detected", result.stderr)
                self.assertIn("UFW was not enabled automatically", result.stderr)

    def test_firewall_required_operation_failures_are_fatal(self):
        commands = ["status", "show added", "allow 80/tcp", "allow 443/tcp", "allow 443/udp", "sshd -T", "allow 2200/tcp", "--force enable"]
        for command in ("status", "show added", "allow 80/tcp", "allow 443/tcp", "allow 443/udp", "allow 2200/tcp", "--force enable"):
            index = commands.index(command)
            with self.subTest(command=command):
                result, calls, _, _ = self.firewall("inactive", "198.51.100.10 54321 203.0.113.5 2200", sshd="port 2200", fail=command)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(calls, commands[:index + 1])
        result, calls, _, _ = self.firewall("unexpected")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(calls, ["status"])

    def test_firewall_never_disables_resets_or_hardcodes_ssh(self):
        cleanup = function("clean_previous_install")
        cleanup = cleanup[cleanup.index("clean_previous_install() {"):]
        # Only the exact managed DoT and AmneziaWG rules may be deleted during rebuild.
        deletion = 'ufw delete allow "$port" comment 3x-ui-auto-nginx'
        self.assertIn('for port in 8443/udp 853/tcp; do',cleanup)
        self.assertEqual(cleanup.count(deletion),1)
        source = SOURCE.replace(cleanup, cleanup.replace(deletion, "", 1), 1)
        for line in source.splitlines():
            if re.search(r"\bufw\b", line):
                executable = " ".join(shlex.split(line, comments=True))
                self.assertNotRegex(executable, r"\bufw\s+(?:disable|reset|default|delete|allow\s+22/tcp)\b")

    def test_firewall_precedes_certbot_and_stops_installer_on_failure(self):
        main = function("main")
        self.assertEqual(len(re.findall(r"^\s*setup_firewall\b", main, re.M)), 1)
        self.assertLess(main.index("install_packages"), main.index("setup_firewall"))
        self.assertLess(main.index("setup_firewall"), main.index("get_ssl_certs"))
        self.assertRegex(main, r"setup_firewall\s*\|\|[^\n]*exit 1")

    def test_panel_and_cli_download_use_the_same_release_tag(self):
        panel = function("install_panel")
        self.assertNotIn("curl", panel)
        self.assertNotIn("_download_panel_archive", panel)
        self.assertIn('install -m 0755 "$1/x-ui.sh" /usr/bin/x-ui', panel)
        self.assertLess(panel.index("tar zxvf"), panel.index("install -m 0755"))
        self.assertIn('${PANEL_ARCHIVE:?Release preflight is required}', panel)
        preflight = function('preflight_panel_release')
        self.assertIn('https://github.com/MHSanaei/3x-ui/releases/download/${PANEL_TAG}/$asset', preflight)
        self.assertLess(preflight.index('_download_panel_archive'),preflight.index('_validate_panel_archive'))


    def test_ws_host_uses_only_http11_alpn(self):
        for grouped in (False, True):
            with self.subTest(group_id=grouped):
                rows, hosts = seed(group_id=grouped)
                ws = [h for h in hosts if h["inbound_id"] == rows["ws"]["id"]]
                self.assertEqual(len(ws), 1)
                self.assertEqual(json.loads(ws[0]["alpn"]), ["http/1.1"])
                for name in ("xhttp", "trojan-grpc"):
                    host = next(h for h in hosts if h["inbound_id"] == rows[name]["id"])
                    self.assertEqual(json.loads(host["alpn"]), ["h2", "http/1.1"])

    def test_installer_dependencies_are_required(self):
        mock = r'''msg_err() { echo "$*" >&2; }
ipv6_available() { return 0; }
apt() { echo "apt $*" >> "$TEST_LOG"; [[ "$FAIL_DEP" != apt ]]; }
apt-get() { echo "apt-get $*" >> "$TEST_LOG"; [[ "$FAIL_DEP" != apt ]]; }
systemctl() { echo "systemctl $*" >> "$TEST_LOG"; [[ "$FAIL_DEP" != nginx || "$*" != 'enable --now nginx' ]]; }
command() { [[ "$*" != "-v $FAIL_DEP" ]]; }
python3() { echo "python3 $*" >> "$TEST_LOG"; [[ "$FAIL_DEP" != python-import ]]; }
'''
        required = {"openssl", "procps", "iproute2", "tar", "gzip", "tzdata", "ca-certificates",
                    "curl", "wget", "jq", "bash", "sudo", "nginx-full", "certbot",
                    "sqlite3", "ufw", "netcat-openbsd", "mtr-tiny", "python3", "python3-configobj", "python3-cryptography", "libcap2-bin"}
        self.assertRegex(function("main"), r"install_packages\s*\|\|.*exit 1")
        for failure in ("", "apt", "sysctl", "ip", "nginx", "python-import"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as tmp:
                log = Path(tmp) / "calls"
                result = subprocess.run(["bash", "-u", "-c", mock + function("apt_system") + '\n' + function("install_packages") + "\ninstall_packages\n"],
                                        capture_output=True, text=True, env={**os.environ, "Pak": "apt", "INSTALL": "y",
                                                                            "TEST_LOG": str(log), "FAIL_DEP": failure})
                self.assertEqual(result.returncode, 1 if failure else 0, result.stderr)
                if not failure:
                    calls = log.read_text().splitlines()
                    self.assertFalse(any(c.endswith(' update') for c in calls))
                    packages = next(c.split()[c.split().index('install')+1:] for c in calls if ' install bash ' in c)
                    base = function('prepare_base_os').split('install curl ',1)[1].split(' ||',1)[0].replace('\\','')
                    self.assertFalse(set(packages) & set(base.split()))
                    packages += ['curl', *base.split()]
                    self.assertIn('apache2-utils', packages)
                    self.assertTrue(all('--no-remove' not in c for c in calls if c.startswith('apt-get ')))
                    self.assertTrue(required.issubset(packages))
                    self.assertNotIn("cron", packages)
                    self.assertNotIn("python3-certbot-nginx", packages)
                    self.assertIn('python3 -c import configobj, cryptography', calls)

    def test_installer_final_health_gate_precedes_success_output(self):
        main = function("main")
        self.assertRegex(main, r"check_installation\s*\|\|.*exit 1")
        self.assertLess(main.index("check_installation"), main.index("show_results"))
        mock = r'''msg_err() { echo "$*" >&2; }
systemctl() { [[ "$FAIL_HEALTH" != "$1:$3" ]]; }
nginx() { [[ "$FAIL_HEALTH" != nginx-test ]]; }
check_certificate_renewal() { [[ "$FAIL_HEALTH" != renewal ]] && nginx -t; }
check_xray_runtime() { [[ "$FAIL_HEALTH" != socket ]]; }
sqlite3() { [[ "$FAIL_HEALTH" == panel-bind ]] || echo 127.0.0.1; }
sleep() { :; }
'''
        self.assertIn('nginx -t',function('check_certificate_renewal'))
        failures = ("", "is-active:x-ui", "is-active:nginx", "is-active:mtr-backend", "renewal", "nginx-test", "socket", "panel-bind")
        for failure in failures:
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "xhttp.sock"
                with socket.socket(socket.AF_UNIX) as uds:
                    if failure != "socket":
                        uds.bind(str(path))
                    script = mock + function("check_installation").replace("/dev/shm/uds2023.sock", str(path))
                    result = subprocess.run(["bash", "-u", "-c", script + "\ncheck_installation || exit 1\necho final-success\n"],
                                            capture_output=True, text=True, env={**os.environ, **FIXTURE, "XUIDB": "/fixture/db", "FAIL_HEALTH": failure})
                    self.assertEqual(result.returncode, 1 if failure else 0, result.stderr)
                    self.assertEqual("final-success" in result.stdout, not bool(failure))

    def test_inbound_and_sniffing(self):
        expected_roles = {
            "reality": ("vless", True), "ws": ("vless", False),
            "xhttp": ("vless", True), "trojan-grpc": ("trojan", False),
            "hysteria2": ("hysteria", True),
        }
        for choice, names in (("n", {"reality", "xhttp", "hysteria2"}),
                              ("y", set(expected_roles))):
            with self.subTest(ws_grpc=choice):
                rows = inbounds(INSTALL_WS_GRPC=choice)
                self.assertEqual(set(rows), names)
                self.assertEqual({name: row["protocol"] for name, row in rows.items()}, {
                    name: expected_roles[name][0] for name in names
                })
                for name, row in rows.items():
                    json.loads(row["settings"])
                    json.loads(row["stream_settings"])
                    self.assertEqual(json.loads(row["sniffing"]), {
                        "enabled": True, "destOverride": ["http", "tls", "quic", "fakedns"],
                        "metadataOnly": False, "routeOnly": expected_roles[name][1],
                    }, name)
        rows = inbounds()
        self.assertEqual(rows["reality"]["enable"], "1")
        self.assertEqual(rows["ws"]["enable"], "1")
        self.assertEqual(rows["trojan-grpc"]["enable"], "1")
        xhttp = rows["xhttp"]
        self.assertEqual(xhttp["enable"], "1")
        self.assertEqual(xhttp["listen"], "/dev/shm/uds2023.sock,0666")
        self.assertEqual(xhttp["port"], "0")
        self.assertEqual(xhttp["protocol"], "vless")
        # Exact minimal profile also excludes legacy tuning, XMUX and generic Mux.
        self.assertEqual(json.loads(xhttp["stream_settings"]), {
            "network": "xhttp", "security": "none",
            "xhttpSettings": {"path": "/Session7AbC", "mode": "stream-up"},
            "sockopt": {"trustedXForwardedFor": ["X-Forwarded-For"]},
        })

    def test_hysteria2_minimal_server_profile(self):
        row = inbounds()["hysteria2"]
        self.assertEqual({key: row[key] for key in ("enable", "protocol", "listen", "port", "tag")}, {
            "enable": "1", "protocol": "hysteria", "listen": "", "port": "443", "tag": "inbound-443-udp",
        })
        self.assertEqual(json.loads(row["settings"]), {"version": 2, "clients": []})
        # Exact profile excludes auth/useFile/fingerprint, FinalMask and all custom QUIC/mask/hopping tuning.
        self.assertEqual(json.loads(row["stream_settings"]), {
            "network": "hysteria", "security": "tls",
            "hysteriaSettings": {"version": 2, "udpIdleTimeout": 60, "masquerade": {"type":"proxy","url":"unix:/run/3x-ui-hysteria-cover.sock","rewriteHost":False}},
            "tlsSettings": {
                "serverName": "cover.example", "rejectUnknownSni": True, "alpn": ["h3"],
                "certificates": [{
                    "certificateFile": "/etc/letsencrypt/live/cover.example/fullchain.pem",
                    "keyFile": "/etc/letsencrypt/live/cover.example/privkey.pem",
                    "ocspStapling": 0, "oneTimeLoading": False,
                    "usage": "encipherment", "buildChain": False,
                }],
            },
        })
        self.assertNotIn("/root/cert/deploy.example/", row["stream_settings"])

    def test_hysteria2_host_with_and_without_group_id(self):
        for grouped in (False, True):
            with self.subTest(group_id=grouped):
                rows, hosts = seed(group_id=grouped)
                self.assertEqual(len(hosts), 5)
                matched = [host for host in hosts if host["inbound_id"] == rows["hysteria2"]["id"]]
                self.assertEqual(len(matched), 1)
                host = matched[0]
                self.assertEqual({key: host[key] for key in ("remark", "address", "port", "security", "is_disabled")}, {
                    "remark": "hysteria2", "address": "cover.example", "port": 443,
                    "security": "same", "is_disabled": 0,
                })
                self.assertEqual(json.loads(host["alpn"]), [])
                for key in ("fingerprint", "sni", "final_mask", "mux_params", "sockopt_params"):
                    self.assertEqual(host[key], "")
                if grouped:
                    self.assertEqual(len({host["group_id"] for host in hosts}), 5)
                    for host in hosts:
                        self.assertRegex(host["group_id"], r"^[a-z0-9]{16}$")
                else:
                    self.assertNotIn("group_id", host)

    def test_reality_profile_is_preserved(self):
        row = inbounds()["reality"]
        self.assertEqual((row["port"], row["listen"], row["tag"]), ("8443", "127.0.0.1", "inbound-8443"))
        self.assertEqual(json.loads(row["settings"]), {"clients": [], "decryption": "none", "encryption": "none", "fallbacks": []})
        self.assertEqual(json.loads(row["stream_settings"]), {
            "network": "tcp", "security": "reality",
            "realitySettings": {
                "show": False, "xver": 1, "target": "127.0.0.1:9443",
                "serverNames": ["cover.example"], "privateKey": "test-private",
                "minClient": "", "maxClient": "", "maxTimediff": 0,
                "shortIds": list("abcdefgh"),
                "settings": {"publicKey": "test-public", "fingerprint": "firefox", "serverName": "", "spiderX": "/"},
            },
            "tcpSettings": {"acceptProxyProtocol": True, "header": {"type": "none"}},
        })

    def test_nginx_prefix_and_headers(self):
        self.assertIn("xhttp_path=$(gen_random_string 16)", SOURCE)
        for path in ("Session7AbC", "1234567890", "NewSession123456"):
            with self.subTest(path=path):
                shared = render(SHARED, xhttp_path=path)
                location = re.search(r"location \^~ /" + path + r"/ \{([^{}]*)\}", shared)
                self.assertIsNotNone(location, "XHTTP session subpaths need a protected prefix")
                directives = [shlex.split(part.strip()) for part in location[1].split(";") if part.strip()]
                self.assertCountEqual(directives, [
                    ["client_max_body_size", "0"], ["client_body_timeout", "1h"],
                    ["grpc_read_timeout", "1h"], ["grpc_send_timeout", "1h"],
                    ["grpc_set_header", "Connection", ""], ["grpc_set_header", "Host", "$host"],
                    ["grpc_set_header", "X-Real-IP", "$remote_addr"],
                    ["grpc_set_header", "X-Forwarded-For", "$remote_addr"],
                    ["grpc_pass", "unix:/dev/shm/uds2023.sock"],
                ])
                stream = json.loads(inbounds(xhttp_path=path)["xhttp"]["stream_settings"])
                self.assertEqual(stream["xhttpSettings"]["path"] + "/", f"/{path}/")

    def test_http2_and_real_ip_chain(self):
        main = render(MAIN)
        for directive in (
            "http2_max_concurrent_streams 256;", "http2_body_preread_size 128k;",
            "client_body_buffer_size 512k;", "real_ip_header proxy_protocol;",
            "set_real_ip_from 127.0.0.1;", "listen 127.0.0.1:7443 ssl http2 proxy_protocol;",
        ):
            self.assertIn(directive, main)
        stream = render("cat > /etc/nginx/stream-enabled/stream.conf")
        self.assertIn("proxy_protocol on;", stream)
        self.assertIn("cover.example    xray;", stream)
        self.assertIn("deploy.example            www;", stream)

    def test_fixed_transport_routes_and_backend_authorities(self):
        rows = inbounds()
        ws_path = json.loads(rows["ws"]["stream_settings"])["wsSettings"]["path"]
        grpc = json.loads(rows["trojan-grpc"]["stream_settings"])["grpcSettings"]
        self.assertFalse(grpc["multiMode"])
        # Xray 26.9.30 grpc/config.go + encoding/customSeviceName.go:
        # custom /service/method paths are used verbatim, without a /Tun suffix.
        grpc_path, multi_method = grpc["serviceName"].split("|")
        self.assertEqual(multi_method,grpc_path.rsplit("/",1)[1]+"-multi")
        allowed_ports = {FIXTURE[key] for key in ("ws_port", "trojan_port", "panel_port", "sub_port", "mtr_backend_port")}
        source = SOURCE
        shared = render(SHARED, source)
        self.assertNotIn("(?<fwdport>", shared)
        self.assertNotIn("$fwdport", shared)
        fragments = [shared, render(MAIN, source), render('cat > "/etc/nginx/sites-available/${reality_domain}"', source)]
        for fragment in fragments:
            for target in re.findall(r"\b(?:proxy_pass|grpc_pass)\s+([^;]+);", fragment):
                if target.startswith("unix:") or target.startswith("grpc://unix:"):
                    self.assertNotIn("$", target)
                    continue
                authority = re.match(r"^(?:https?|grpc)://127\.0\.0\.1:([0-9]+)(?:/.*)?$", target)
                self.assertIsNotNone(authority, f"Backend authority must be a fixed loopback port: {target}")
                self.assertIn(authority[1], allowed_ports)
        def exact(path):
            matches = re.findall(r"location = " + re.escape(path) + r" \{\n(.*?)\n    \}", shared, re.S)
            self.assertEqual(len(matches), 1)
            return matches[0]
        ws = exact(ws_path)
        for directive in (
            "proxy_pass http://127.0.0.1:10003;", "proxy_http_version 1.1;",
            "proxy_set_header Upgrade $http_upgrade;", 'proxy_set_header Connection "upgrade";',
            "proxy_set_header Host $host;", "proxy_set_header X-Real-IP $remote_addr;",
            "proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;",
            "proxy_buffering off;", "proxy_request_buffering off;",
            "proxy_socket_keepalive on;", "proxy_read_timeout 1d;",
        ):
            self.assertIn(directive, ws)
        trojan = exact(grpc_path)
        for directive in (
            "grpc_pass grpc://127.0.0.1:10004;", "grpc_read_timeout 1d;",
            "grpc_socket_keepalive on;", "client_body_timeout 1d;", "grpc_set_header Host $host;",
        ):
            self.assertIn(directive, trojan)
        # The only regex route remains the existing subscription handler.
        self.assertEqual(re.findall(r"location ~[^\n]+", shared), ["location ~ ^/subscription/(?<clash_sub_id>[^/]+)$ {"])


    def test_subscription_real_nginx_status_and_secret_log_boundaries(self):
        nginx=os.environ.get('NGINX_BIN') or shutil.which('nginx')
        self.assertTrue(nginx,'Real nginx is required for this regression')
        class Handler(BaseHTTPRequestHandler):
            def do_GET(handler):
                status=404 if 'missing-fixture' in handler.path else handler.server.status
                handler.send_response(status); handler.send_header('Content-Length','0'); handler.end_headers()
            def log_message(handler,*args): pass
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); cert=root/'cert.pem'; key=root/'key.pem'
            subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1','-nodes','-days','1','-subj','/CN=localhost','-out',cert,'-keyout',key],check=True,capture_output=True)
            tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); tls.load_cert_chain(cert,key)
            secure=ThreadingHTTPServer(('127.0.0.1',0),Handler); secure.socket=tls.wrap_socket(secure.socket,server_side=True)
            plain=ThreadingHTTPServer(('127.0.0.1',0),Handler)
            for server in (secure,plain):
                server.status=200; threading.Thread(target=server.serve_forever,daemon=True).start()
                self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
            with socket.socket() as reserved:
                reserved.bind(('127.0.0.1',0)); public=reserved.getsockname()[1]
            with socket.socket() as reserved:
                reserved.bind(('127.0.0.1',0)); unavailable=reserved.getsockname()[1]
            config=root/'nginx.conf'; includes=root/'includes.conf'
            zones=cover_rate_snippets(root)
            temp_paths=''.join(f'{kind}_temp_path {root}/{kind};\n' for kind in ('client_body','proxy','fastcgi','uwsgi','scgi'))
            config.write_text(f'pid {root}/nginx.pid; error_log {root}/error.log info; events {{}} http {{ access_log {root}/access.log; '+temp_paths+zones+f'\nmap $http_user_agent $serve_clash_yaml {{ default 0; ~Mihomo 1; }} server {{ listen 127.0.0.1:{public}; set $hack 0; error_page 400 401 403 500 502 503 504 =404 /404; location = /404 {{ return 404; }} include {includes}; }} }}')
            def update(sub,clash):
                shared=render(SHARED,sub_port=str(sub))
                main=render(MAIN,mtr_backend_port=str(clash))
                block=re.search(r'    location = /__clash_api \{.*?^    \}',main,re.M|re.S).group()
                includes.write_text(shared+'\n'+block)
            update(secure.server_port,plain.server_port)
            startup=(root/'nginx-startup.log').open('wb'); self.addCleanup(startup.close)
            process=subprocess.Popen([nginx,'-p',str(root)+'/', '-c',config,'-g','daemon off;'],stdout=subprocess.DEVNULL,stderr=startup)
            self.addCleanup(lambda: (process.terminate(),process.wait(timeout=10)) if process.poll() is None else None)
            for attempt in range(100):
                self.assertIsNone(process.poll(),'nginx did not start')
                try:
                    with socket.create_connection(('127.0.0.1',public),timeout=.1): break
                except OSError: time.sleep(.02)
            else: self.fail('nginx readiness expired')
            cases=('ready','missing','500','503','unavailable','tls-failure')
            for case in cases:
                secure.status=plain.status=int(case) if case.isdigit() else 200
                sub=unavailable if case=='unavailable' else plain.server_port if case=='tls-failure' else secure.server_port
                clash=unavailable if case=='unavailable' else plain.server_port
                update(sub,clash)
                subprocess.run([nginx,'-p',str(root)+'/', '-c',config,'-s','reload'],check=True,capture_output=True)
                time.sleep(.15)
                token='missing-fixture' if case=='missing' else 'private-fixture-'+case
                for route,agent in ((f'/subscription/{token}','RawClient'),(f'/subscription/nested/{token}','RawClient'),(f'/jsonsub/{token}','JsonClient'),(f'/subscription/{token}','Mihomo')):
                    with self.subTest(case=case,route=route,agent=agent):
                        connection=http.client.HTTPConnection('127.0.0.1',public,timeout=5)
                        try:
                            connection.request('GET',route,headers={'User-Agent':agent})
                            response=connection.getresponse(); response.read()
                            expected=404 if case=='missing' else int(case) if case.isdigit() else 502 if case=='unavailable' or (case=='tls-failure' and agent!='Mihomo') else 200
                            self.assertEqual(response.status,expected)
                        finally: connection.close()
                        for log in ('access.log','error.log'):
                            self.assertNotIn(token,(root/log).read_text(),log+' leaked subscription identifier')

    def test_nginx_runtime_rejects_arbitrary_ports_and_preserves_ws(self):
        nginx = os.environ.get("NGINX_BIN") or shutil.which("nginx")
        if not nginx:
            self.skipTest("nginx unavailable; CI requires this runtime check")

        class Backend(ThreadingHTTPServer):
            def get_request(self):
                result = super().get_request()
                self.connections += 1
                return result

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self):
                self.server.hits.append((self.path, self.request_version, dict(self.headers)))
                upgrade = self.headers.get("Upgrade") == "websocket"
                self.send_response(101 if upgrade else 200)
                if upgrade:
                    self.send_header("Upgrade", "websocket")
                    self.send_header("Connection", "upgrade")
                self.send_header("Content-Length", "0")
                self.end_headers()

            do_POST = do_GET

            def log_message(self, *args):
                pass

        allowed = Backend(("127.0.0.1", 0), Handler)
        forbidden = Backend(("127.0.0.1", 0), Handler)
        for backend in (allowed, forbidden):
            backend.hits, backend.connections = [], 0
            threading.Thread(target=backend.serve_forever, daemon=True).start()
        try:
            port = str(allowed.server_port)
            source = SOURCE
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                with socket.socket() as reserved:
                    reserved.bind(("127.0.0.1", 0))
                    public_port = reserved.getsockname()[1]
                shared = render(SHARED, source, ws_port=port, ws_path="websocket", ws_route=f"/{port}/websocket")
                (root / "includes.conf").write_text(shared)
                zones = cover_rate_snippets(root)
                temp_paths = "".join(f"{kind}_temp_path {root}/{kind};\n" for kind in ("client_body", "proxy", "fastcgi", "uwsgi", "scgi"))
                config = root / "nginx.conf"
                config.write_text(
                    f"pid {root}/nginx.pid;\nerror_log stderr;\nevents {{ worker_connections 32; }}\n"
                    "http { access_log off;\n" + temp_paths + zones + "\n" +
                    f"server {{ listen 127.0.0.1:{public_port}; server_name deploy.example cover.example;\n"
                    f"root {root}; set $hack 0; set $serve_clash_yaml 0; include {root}/includes.conf; }} }}\n"
                )
                with (root / "nginx.log").open("w+") as log:
                    process = subprocess.Popen([nginx, "-p", tmp + "/", "-c", str(config), "-g", "daemon off; master_process off;"], stdout=log, stderr=log)
                    try:
                        for _ in range(60):
                            self.assertIsNone(process.poll(), "nginx exited during startup")
                            try:
                                with socket.create_connection(("127.0.0.1", public_port), timeout=0.1):
                                    break
                            except OSError:
                                time.sleep(0.025)
                        else:
                            self.fail("nginx did not start")
                        def request(host, path, method="GET", **headers):
                            connection = http.client.HTTPConnection("127.0.0.1", public_port, timeout=3)
                            try:
                                connection.request(method, path, headers={"Host": host, **headers})
                                response = connection.getresponse()
                                response.read()
                                return response.status
                            finally:
                                connection.close()
                        before = allowed.connections
                        for host in ("deploy.example", "cover.example"):
                            for path in ("/3000/test", "/9090/api", f"/{forbidden.server_port}/api/mtr", f"/{port}/wrong", f"/{port}/websocket/extra", "/10004/trojan/Tun"):
                                for method, headers in (("GET", {}), ("GET", {"Upgrade": "websocket", "Connection": "upgrade"}), ("POST", {"Content-Type": "application/grpc"})):
                                    self.assertEqual(request(host, path, method, **headers), 404)
                        self.assertEqual(forbidden.connections, 0, "Unmanaged backend must never receive a connection")
                        self.assertEqual(allowed.connections, before, "Wrong paths must not reach the managed backend")
                        for host in ("deploy.example", "cover.example"):
                            self.assertEqual(request(host, f"/{port}/websocket?token=test", Upgrade="websocket", Connection="upgrade"), 101)
                            path, version, headers = allowed.hits[-1]
                            self.assertEqual(path, f"/{port}/websocket?token=test")
                            self.assertEqual(version, "HTTP/1.1")
                            self.assertEqual(headers["Host"], host)
                            self.assertEqual(headers["Upgrade"], "websocket")
                            self.assertEqual(headers["Connection"], "upgrade")
                            self.assertEqual(headers["X-Real-IP"], "127.0.0.1")
                            self.assertEqual(headers["X-Forwarded-For"], "127.0.0.1")
                    finally:
                        process.terminate()
                        process.wait(timeout=5)
        finally:
            for backend in (allowed, forbidden):
                backend.shutdown()
                backend.server_close()

    def test_stack_runtime_source(self):
        self.assertEqual(re.findall(r'^\s*GITHUB_RAW="(.*)"$', SOURCE, re.M), [
            "https://raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/${PROJECT_REF}",
        ])
        self.assertIn('PROJECT_REF="${XUI_AUTO_REF:-main}"', SOURCE)
        for line in SOURCE.splitlines():
            if "raw.githubusercontent.com/mozaroc/3x-ui-pro" in line:
                self.assertTrue(line.lstrip().startswith("#"), "Unexpected upstream runtime source")

    def test_project_asset_ref_validation_precedes_downloads(self):
        initialization = SOURCE[SOURCE.index('PROJECT_REF='):SOURCE.index('PROJECT_SOURCE_SHA=')]
        accepted = (None, '', 'main', 'a1' * 20, 'AB' * 20, 'v1.4.1', 'v0.0.0')
        rejected = ('personal', 'feature/path', 'v1.2', 'v1.2.3-rc.1', 'v01.2.3', 'a' * 39,
                    'g' * 40, 'main/../other', ' main', 'main\n', '$(touch forbidden)')
        for ref in (*accepted, *rejected):
            with self.subTest(ref=ref):
                env = {k:v for k,v in os.environ.items() if k != 'XUI_AUTO_REF'}
                if ref is not None: env['XUI_AUTO_REF'] = ref
                script = 'msg_err() { echo "$*" >&2; }\ncurl() { echo downloaded; }\n' + initialization
                script += '\ncurl "$GITHUB_RAW/assets/backup/x-ui-backup.sh"\nprintf "REF|%s|%s\\n" "$PROJECT_REF" "$GITHUB_RAW"\n'
                result = subprocess.run(['bash','-eu','-c',script],env=env,text=True,capture_output=True)
                valid = ref in accepted
                self.assertEqual(result.returncode, 0 if valid else 1, result.stderr)
                self.assertEqual('downloaded' in result.stdout, valid)
                if valid:
                    selected = ref or 'main'
                    self.assertIn(f'REF|{selected}|https://raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/{selected}', result.stdout)
                else: self.assertIn('Invalid XUI_AUTO_REF', result.stderr)
        self.assertLess(SOURCE.index('configure_project_source || return 1'), SOURCE.index('clean_previous_install()'))

    def test_all_project_assets_follow_selected_ref(self):
        from certificate_fixtures import relocate
        for ref in ('main','a1'*20,'v1.4.1'):
            with self.subTest(ref=ref), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root/'etc/systemd/system').mkdir(parents=True)
                (root/'stage').mkdir()
                sha = 'a1'*20
                with tarfile.open(root/'source.tar.gz','w:gz') as archive:
                    for name in ('cover-sites','inbounds','diagnostics','clash','backup','adguard'):
                        archive.add(ROOT/'assets'/name, arcname='3x-ui-auto-nginx-'+sha+'/assets/'+name)
                script = r'''
backup_helper_compatible() { [[ $(bash "$1" capabilities recover-restore) == restore-recovery:3 ]]; }
backup_helper_path_safe() { :; }
msg_err() { echo "$*" >&2; }
msg_ok() { :; }
chown() { :; }
setcap() { :; }
id() { return 0; }
systemctl() { [[ ${!#} != AdGuardHome ]]; }
pin_project_source() { [[ $PROJECT_REF == "$REF" ]] || return 1; PROJECT_SOURCE_SHA=$SHA; PROJECT_REF=$SHA; }
curl() {
    [[ "$*" == *"/tar.gz/$SHA "* ]] || return 1
    echo source >> "$ROOT/urls"
    cp "$ROOT/source.tar.gz" "${!#}"
}
python3() {
    if [[ $1 == -I && $2 == */cover-source/managed.py ]]; then return 0; fi
    command python3 "$@"
}
'''
                names=('preflight_cover_sites','install_clash_sub','install_diagnostics','install_backup_tool')
                script += '\n'.join(relocate(function(name),root) for name in names)
                script += r'''
preflight_cover_sites
[[ ! -e $ROOT/usr/local/bin/x-ui-backup ]]
curl() { echo blocked >> "$ROOT/urls"; return 22; }
install_clash_sub
msg_warn() { echo "$*" >&2; }
if [[ $REF == main ]]; then truncate() { return 1; }; fi
install_diagnostics
install_backup_tool
'''
                result = subprocess.run(['bash','-eu','-c',script],text=True,capture_output=True,env={
                    **os.environ, **FIXTURE,'PANEL_STAGE':str(root/'stage'),'ROOT':tmp,'IP4':'192.0.2.10',
                    'REF':ref,'SHA':sha,'PROJECT_REF':ref,'INSTALL_AGH':'y','GITHUB_RAW':'https://example.invalid/'+sha})
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual((root/'urls').read_text().splitlines(),['source'])
                files = root/'var/www/diagnostics/testfiles'
                if ref == 'main':
                    self.assertIn('Speedtest', result.stderr)
                    self.assertFalse((files/'test-1g.bin').exists())
                else:
                    for label,size in [('15k',15360),('17k',17408),('100m',100*1024**2),('1g',1024**3)]:
                        self.assertEqual((files/f'test-{label}.bin').stat().st_size, size)
                for target,source in (('usr/local/bin/x-ui-backup','backup/x-ui-backup.sh'),
                                      ('usr/local/lib/3x-ui-pro/mtr-backend.py','diagnostics/mtr-backend.py'),
                                      ('stage/managed-adguard.sh','adguard/managed.sh'),
                                      ('var/www/diagnostics/speedtest.js','diagnostics/librespeed/speedtest.js'),
                                      ('var/www/diagnostics/speedtest_worker.js','diagnostics/librespeed/speedtest_worker.js')):
                    self.assertTrue((root/target).read_bytes()==(ROOT/'assets'/source).read_bytes(), target)
                self.assertIn(FIXTURE['domain'],(root/'var/www/subpage/clash.yaml.tpl').read_text())
                self.assertIn(FIXTURE['domain'],(root/'var/www/diagnostics/index.html').read_text())

    def test_panel_bootstrap_uses_final_random_config_without_starting_services(self):
        self.assertNotIn("asdfasdf", SOURCE)
        self.assertNotIn('"2096"', SOURCE)
        initial = function("_panel_initial_config")
        for name in ("install_panel", "configure_xui_db"):
            self.assertNotRegex(function(name), r"(?m)^\s*(?:systemctl\s+(?:start|restart)\s+x-ui|x-ui\s+(?:start|restart))\b")
        main = function("main")
        self.assertEqual(len(re.findall(r"(?m)^\s*x-ui restart\b", main)), 1)
        self.assertGreater(main.index("x-ui restart"), main.index("configure_xui_db"))
        self.assertRegex(main, r"install_panel\s*\|\|\s*\{[^\n]*exit 1;")
        self.assertRegex(main, r"configure_xui_db\s*\|\|\s*\{[^\n]*exit 1;")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / "calls"
            executable = root / "panel"
            executable.write_text('''#!/usr/bin/env python3
import json, os, sqlite3, sys
with open(os.environ["PANEL_TEST_LOG"], "a") as log:
    log.write(json.dumps([sys.argv[1], any('fixture-' in a for a in sys.argv[2:])]) + "\\n")
if sys.argv[1] == os.environ["FAIL_PANEL_COMMAND"]:
    sys.exit(1)
if sys.argv[1] == "setting":
    with sqlite3.connect(os.environ['XUIDB']) as db:
        db.execute("CREATE TABLE users(id INTEGER PRIMARY KEY, username, password)")
        db.execute("CREATE TABLE settings(key,value)")
        if os.environ['FAIL_PANEL_COMMAND'] == 'older':
            db.execute("INSERT INTO users VALUES(1,'old','old')")
        if os.environ['FAIL_PANEL_COMMAND'] != 'unsaved-state':
            db.execute("INSERT INTO settings VALUES('webPort',?)", (sys.argv[sys.argv.index('-port')+1],))
''')
            executable.chmod(0o755)
            script = 'msg_err() { echo "$*" >&2; }\n' + initial.replace('/usr/local/x-ui/x-ui', str(executable)) + '\n_panel_initial_config\n'
            database = root/'db'
            for failed in ('', 'setting', 'migrate', 'unsaved-state', 'older'):
                with self.subTest(failed=failed):
                    database.unlink(missing_ok=True)
                    log.write_text('')
                    env = {**os.environ, 'PANEL_TEST_LOG':str(log), 'FAIL_PANEL_COMMAND':failed,
                           'config_username':'fixture-user', 'config_password':'fixture-secret',
                           'panel_port':'10002','panel_path':'fixture-path','XUIDB':str(database)}
                    result = subprocess.run(['bash','-u','-c',script], capture_output=True, text=True, env=env)
                    calls = [json.loads(line) for line in log.read_text().splitlines()]
                    self.assertFalse(any(secret for _,secret in calls))
                    self.assertFalse('fixture-' in result.stdout + result.stderr)
                    self.assertEqual([name for name,_ in calls], ['setting'] if failed=='setting' else ['setting','migrate'])
                    success = failed in ('','older')
                    self.assertEqual(result.returncode, 0 if success else 1)
                    if success:
                        with sqlite3.connect(database) as db:
                            user, = db.execute('SELECT username,password FROM users').fetchall()
                            self.assertTrue(user[0] == env['config_username'] and user[1].startswith('$2y$10$'))
                            self.assertEqual(dict(db.execute('SELECT * FROM settings')), {
                                'webListen':'127.0.0.1','webPort':'10002','webBasePath':'/fixture-path/'})
                        self.assertEqual(database.stat().st_mode & 0o777, 0o600)
                        before = database.read_bytes()
                        self.assertNotEqual(subprocess.run(['bash','-u','-c',script],capture_output=True,env=env).returncode,0)
                        self.assertTrue(database.read_bytes()==before)

    def test_install_helpers_keep_both_credentials_off_argv(self):
        for name in ('install_amneziawg','install_vision','install_initial_client'):
            body = function(name)
            with self.subTest(name=name):
                self.assertIn(r'''printf '%s\0%s' "$config_username" "$config_password" | python3''', body)
                self.assertEqual(body.count('"$config_username"'), 1)
                self.assertEqual(body.count('"$config_password"'), 1)

    def test_firewall_does_not_open_panel_port_for_mtls_automatically(self):
        for status, connection, expected in (
            ("active", "", ["80/tcp", "443/tcp", "443/udp"]),
            ("inactive", "198.51.100.10 54321 203.0.113.5 2222", ["80/tcp", "443/tcp", "443/udp", "2222/tcp"]),
            ("inactive", "", ["80/tcp", "443/tcp", "443/udp"]),
        ):
            with self.subTest(status=status, connection=connection):
                result, calls, _, _ = self.firewall(status, connection)
                self.assertEqual(result.returncode, 0, result.stderr)
                allowed = [call.split()[1] for call in calls if call.startswith("allow ")]
                self.assertCountEqual(allowed, expected)
                self.assertNotIn(FIXTURE["panel_port"], [rule.split("/")[0] for rule in allowed])

    def test_panel_version_minimum_is_checked_before_destructive_actions(self):
        preflight = function('parse_installation_args')+'\n'+function('_validate_panel_version')
        dispatch=SOURCE.split('run_installation() (')[1].split('manager_menu()')[0]
        self.assertLess(dispatch.index('_validate_panel_version'),dispatch.index('initialize_installation'))
        for version, accepted in (("v3.7.0", False), ("v3.7.99", False), ("v3.8.0", True), ("v3.8.5", True),
                                  ("v3.9.0", True), ("3.10.0", True), ("v4.0.0", True),
                                  ("v3.08.0", False), ("v3.8", False), ("latest", False), ("", False)):
            with self.subTest(version=version):
                script = 'PANEL_VERSION=""\nmsg_err() { echo "$*" >&2; }\n' + preflight + '\nparse_installation_args \"$@\"; _validate_panel_version \"$PANEL_VERSION\" || exit 1; echo destructive-actions\n'
                result = subprocess.run(["bash", "-u", "-c", script, "fixture", "-version", version], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0 if accepted else 1, result.stderr)
                self.assertEqual("destructive-actions" in result.stdout, accepted)

    def test_panel_loopback_bind_and_managed_backend_listeners(self):
        rows = inbounds()
        for name in ("reality", "ws", "trojan-grpc"):
            self.assertEqual(rows[name]["listen"], "127.0.0.1", name)
        self.assertEqual((rows["hysteria2"]["listen"], rows["hysteria2"]["port"], rows["hysteria2"]["enable"]), ("", "443", "1"))
        self.assertEqual(rows["xhttp"]["listen"], "/dev/shm/uds2023.sock,0666")
        sql = render("sqlite3 $XUIDB", XUIDB="/fixture/x-ui.db").split('INSERT INTO "inbounds"', 1)[0]
        with sqlite3.connect(":memory:") as db:
            db.execute('CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT)')
            db.executemany('INSERT INTO settings VALUES (?,?)', [("webListen", "0.0.0.0"), ("subListen", "::")])
            db.executescript(sql)
            values = dict(db.execute('SELECT key,value FROM settings'))
        self.assertEqual(values["webListen"], "127.0.0.1")
        self.assertNotIn("-listenIP", function("_panel_initial_config") + function("configure_xui_db"))
        self.assertEqual(values["subListen"], "127.0.0.1")

    def test_nginx_internal_tls_listeners_are_loopback_only(self):
        for target, port in ((MAIN, "7443"), ('cat > "/etc/nginx/sites-available/${reality_domain}"', "9443")):
            with self.subTest(port=port):
                self.assertEqual(re.findall(r"(?m)^\s*listen\s+(\S+)", render(target)), ["127.0.0.1:" + port])
        stream = render("cat > /etc/nginx/stream-enabled/stream.conf")
        self.assertRegex(stream, r"\blisten\s+443;")
        self.assertIn("127.0.0.1:8443", stream)
        self.assertIn("127.0.0.1:7443", stream)

    def release_stage(self, failure=""):
        # Execute only the isolated download/extraction block, relocated into a
        # private directory. curl/systemctl are mocked; tar and sha256sum are real.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            destination = root / "local"
            destination.mkdir()
            (destination / "x-ui").mkdir()
            (destination / "x-ui" / "old-state").write_text("preserve until verified")
            cli = root / "x-ui.sh"
            cli.write_text("#!/bin/bash\necho verified-release\n")
            archive = root / "fixture.tar.gz"
            with tarfile.open(archive, "w:gz") as bundle:
                for name in ('x-ui.sh','x-ui','x-ui.service.debian','bin/xray-linux-amd64'):
                    bundle.add(cli, arcname="x-ui/"+name)
            checksum = root / "fixture.sha256"
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            checksum.write_text(("0" * 64 if failure == "mismatch" else "bad-hash" if failure == "malformed" else digest) + "  x-ui-linux-amd64.tar.gz\n")
            log = root / "calls"
            log.write_text("")
            panel = function("install_panel")
            block = ('    archive=$(mktemp /usr/local/x-ui-release.XXXXXX.tar.gz) || return 1\n'
                     '    _download_panel_archive "https://github.com/MHSanaei/3x-ui/releases/download/${tag_version}/x-ui-linux-amd64.tar.gz" "$archive" || return 1\n'
                     '    _validate_panel_archive "$archive" amd64 || return 1\n'
                     + panel[panel.index('    prepare_panel_binaries "$archive"'):panel.index('    cd /usr/local/x-ui')])
            block = block.replace("/usr/local", str(destination))
            mock = '''_arch() { echo amd64; }
msg_err() { echo "$*" >&2; }
systemctl() { :; }
curl() {
    local url="" output=""
    while [ "$#" -gt 0 ]; do
        case "$1" in
            -o) output="$2"; shift 2 ;;
            https://*) url="$1"; shift ;;
            *) shift ;;
        esac
    done
    printf '%s\\n' "$url" >> "$RELEASE_LOG"
    if [[ "$url" == *.sha256 ]]; then
        [[ "$RELEASE_FAILURE" != checksum-download ]] || { echo partial > "$output"; return 22; }
        cp "$CHECKSUM_FIXTURE" "$output"
    else
        [[ "$RELEASE_FAILURE" != archive-download ]] || { echo partial > "$output"; return 22; }
        cp "$ARCHIVE_FIXTURE" "$output"
    fi
}
tar() { echo extract >> "$RELEASE_LOG"; command tar "$@"; }
stage() {
'''
            result = subprocess.run(["bash", "-u", "-c", mock + function('prepare_panel_binaries') + '\n' + function("_download_panel_archive") + "\n" + function('_validate_panel_archive') + "\n" + block + "\n}\nstage"],
                                    capture_output=True, text=True, env={**os.environ,
                                    "RELEASE_LOG": str(log), "RELEASE_FAILURE": failure,
                                    "ARCHIVE_FIXTURE": str(archive), "CHECKSUM_FIXTURE": str(checksum), "tag_version": "v3.9.0"})
            calls = log.read_text().splitlines()
            self.assertFalse(list(destination.glob("x-ui-release.*")), "Candidates/sidecars must not survive failure or extraction")
            if failure:
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("extract", calls, "Unverified archive must not reach tar")
                self.assertTrue((destination / "x-ui" / "old-state").exists())
            else:
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual((destination / "x-ui" / "x-ui.sh").read_bytes(), cli.read_bytes())
                self.assertEqual(calls[-1], "extract")
            return calls

    def test_release_checksum_success_extracts_verified_bundled_cli(self):
        self.release_stage()

    def test_release_checksum_mismatch_or_invalid_digest_aborts_before_extraction(self):
        for failure in ("mismatch", "malformed"):
            with self.subTest(failure=failure):
                self.release_stage(failure)

    def test_release_download_failure_aborts_before_extraction(self):
        for failure in ("archive-download", "checksum-download"):
            with self.subTest(failure=failure):
                self.release_stage(failure)

    def test_ip_discovery_fallback_is_https_bounded_and_validated(self):
        self.assertNotRegex(SOURCE, r"(?<!https://)(?:ipv4|ipv6)\.icanhazip\.com")
        declarations = '\n'.join(line for line in SOURCE.splitlines() if line.startswith(('IP4_REGEX=', 'IP6_REGEX=')))
        mock = '''ip() { return 1; }
curl() {
    printf '%s\\n' "$*" >> "$IP_TEST_LOG"
    case "${@: -1}" in
        https://ipv4.icanhazip.com)
            [[ "$IP_BAD_RESULT" != 1 ]] || { echo 'IPv4 discovery failed' >&2; echo invalid; return 22; }
            echo 203.0.113.5 ;;
        https://ipv6.icanhazip.com)
            [[ "$IP_BAD_RESULT" == 0 ]] || { echo 'Optional IPv6 discovery failed' >&2; echo invalid; return 7; }
            echo 2001:db8::5 ;;
        *) return 1 ;;
    esac
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "calls"
            for bad in ("0", "1", "ipv6-only"):
                with self.subTest(bad=bad):
                    log.write_text("")
                    result = subprocess.run(["bash", "-u", "-c", mock + declarations + '\n' + function("get_server_ip") + '\nget_server_ip\nprintf "%s" "$IP4"'],
                                            capture_output=True, text=True, env={**os.environ, "IP_TEST_LOG": str(log), "IP_BAD_RESULT": bad})
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, "203.0.113.5" if bad!="1" else "")
                    self.assertEqual(result.stderr, "IPv4 discovery failed\n" if bad == "1" else "")
                    self.assertEqual(len(log.read_text().splitlines()),1)
                    for call in log.read_text().splitlines():
                        self.assertIn("-fsS", call)
                        self.assertIn("--connect-timeout 5", call)
                        self.assertIn("--max-time 10", call)

    def test_nginx_syntax(self):
        nginx = os.environ.get("NGINX_BIN") or shutil.which("nginx")
        if not nginx:
            self.skipTest("nginx unavailable; CI sets NGINX_BIN to require this check")
        version = subprocess.run([nginx, "-v"], check=True, capture_output=True, text=True)
        number = tuple(map(int, re.search(r"nginx/(\d+)\.(\d+)\.(\d+)", version.stderr).groups()))
        http2 = {"http2_listen": "", "http2_on": "http2 on;"} if number >= (1, 25, 1) else {}
        with tempfile.TemporaryDirectory(prefix="personal-xhttp-") as tmp:
            root = Path(tmp)
            subprocess.run([
                "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                "-subj", "/CN=deploy.example", "-keyout", str(root / "key.pem"),
                "-out", str(root / "cert.pem"),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            source = SOURCE
            (root / "includes.conf").write_text(render(SHARED, source))
            fragments = [cover_rate_snippets(root), render("cat > /etc/nginx/sites-available/00-maps.conf", source)]
            for target in (MAIN, 'cat > "/etc/nginx/sites-available/${reality_domain}"'):
                fragment = render(target, source, **http2)
                fragment = re.sub(r"/etc/letsencrypt/live/[^/]+/fullchain.pem", str(root / "cert.pem"), fragment)
                fragment = re.sub(r"/etc/letsencrypt/live/[^/]+/privkey.pem", str(root / "key.pem"), fragment)
                fragments.append(fragment.replace("/etc/nginx/snippets/includes.conf", str(root / "includes.conf")).replace("/etc/nginx/snippets/x-ui-auto-optional", str(root / "optional")))
            # Relocate only filesystem dependencies; generated HTTP directives stay intact.
            temp_paths = "".join(
                f"{kind}_temp_path {root}/{kind};\n"
                for kind in ("client_body", "proxy", "fastcgi", "uwsgi", "scgi")
            )
            (root / "nginx.conf").write_text(
                f"pid {root}/nginx.pid;\nerror_log stderr;\nevents {{ worker_connections 32; }}\n"
                "http {\naccess_log off;\n" + temp_paths + "\n".join(fragments) + "\n}\n"
            )
            result = subprocess.run(
                [nginx, "-t", "-p", str(root) + "/", "-c", str(root / "nginx.conf")],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            print(f"\nnginx {'.'.join(map(str, number))}: generated HTTP vhosts syntax OK")


from test_certificate_renewal import CertificateRenewal
from test_adguard import AdGuardInstaller

from test_audit_findings import AuditInstaller


if __name__ == "__main__":
    unittest.main(verbosity=2)
