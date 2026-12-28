"""v2 optional features: isolated preflight, protocol validation and failure ownership."""
import importlib.util
import json
import os
import select
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from release_contract import baseline
from test_personal_xhttp import ROOT, function


def helper(name):
    spec = importlib.util.spec_from_file_location('v2_' + name, ROOT / 'assets' / name / 'managed.py')
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def domain_checks(directory):
    """Generate the production Change Domains dispatcher from this checkout."""
    source = function('prepare_domains_tools').replace('/run/xui-domains.XXXXXXXX', directory+'/tools.XXXXXXXX')
    body = '''
set -eu
PROJECT_REF=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
PROJECT_SOURCE_SHA=$PROJECT_REF
GITHUB_RAW=https://fixture
LEGACY_CERTBOT_CRON=fixture
backup_helper_compatible() { return 0; }
curl() {
    local url=${@: -3:1} target=${@: -1}
    cp "$REPOSITORY/${url#https://fixture/}" "$target"
}
'''
    body = 'source "$REPOSITORY/x-ui-latest.sh"\n' + body + source + '\nprepare_domains_tools\n'
    subprocess.run(['bash', '-c', body], capture_output=True, check=True,
                   env={**os.environ, 'REPOSITORY': str(ROOT)})
    checks, = Path(directory).glob('tools.*/checks.sh')
    return checks


class IntegratedFeatures(unittest.TestCase):
    def test_current_adguard_helper_builds_valid_domain_checks(self):
        # Exercise the real generator: standalone bash -n on each download
        # cannot detect a missing separator between concatenated shell files.
        with tempfile.TemporaryDirectory(prefix='domains-tools-') as directory:
            checks = domain_checks(directory)
            result = subprocess.run(['bash', checks, 'baseline'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertEqual(json.loads(result.stdout), baseline())
            from certificate_fixtures import certificates, relocate
            root = Path(directory)
            certificates(root)
            checks.write_text(relocate(checks.read_text(),root))
            def verify():
                return subprocess.run(['bash',checks,'lineage','example.com'],capture_output=True)
            self.assertEqual(verify().returncode,0)
            live=root/'etc/letsencrypt/live'
            (live/'example.com/privkey.pem').write_bytes((live/'reality.example.com/privkey.pem').read_bytes())
            self.assertNotEqual(verify().returncode,0)

    def test_domain_helper_receives_selected_warning_language(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory)/'managed.py').write_text('import os; print(os.environ.get("UI_LANG", "missing"))')
            for language in ('en', 'ru'):
                env = {k:v for k,v in os.environ.items() if k != 'UI_LANG'}
                script = function('domains_tool')+'\nUI_LANG=$1; DOMAINS_STAGE=$2; PROJECT_SOURCE_SHA=fixture; domains_tool inspect'
                result = subprocess.run(['bash','-eu','-c',script,'fixture',language,directory],
                                        env=env,capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(result.stdout.strip(),language)

    def test_xhttp_cdn_prompt_defaults_languages_and_exact_parameters(self):
        cdn = helper('xhttp-cdn')
        for lang, prompt in (('en', 'Add an additional CDN-compatible XHTTP connection?'),
                             ('ru', 'Добавить дополнительное подключение XHTTP, совместимое с CDN?')):
            for answer, expected in (('', 'n'), ('\n', 'n'), ('N\n', 'n'), ('y\n', 'y'), ('bad\nY\n', 'y')):
                script=function('ui_text')+'\n'+function('select_xhttp_cdn')+'\nselect_xhttp_cdn; echo "RESULT:$INSTALL_XHTTP_CDN"'
                result=subprocess.run(['bash','-eu','-c',script],input=answer,text=True,capture_output=True,
                                      env={**os.environ,'UI_LANG':lang})
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn(prompt,result.stdout); self.assertIn('RESULT:'+expected,result.stdout)
        keys = dict(encryption='saved-public', decryption='saved-private')
        row=cdn.inbound(12345,'/RandomPrefix12345/cookie','🇫🇮',keys)
        self.assertIs(row['enable'],False)
        self.assertEqual((row['remark'],row['protocol'],row['listen'],row['port']),('🇫🇮 xhttp CDN','vless','127.0.0.1',12345))
        self.assertEqual(row['settings'],dict(clients=[],**keys))
        self.assertEqual(row['sniffing'],dict(enabled=True,destOverride=['http','tls','quic','fakedns'],routeOnly=False))
        self.assertEqual(row['streamSettings']['network'],'xhttp');self.assertEqual(row['streamSettings']['security'],'none')
        settings=row['streamSettings']['xhttpSettings']
        expected=dict(mode='packet-up',xPaddingBytes='100-1000',xPaddingObfsMode=True,xPaddingKey='_dc',xPaddingHeader='X-Cache',
                      xPaddingPlacement='queryInHeader',xPaddingMethod='tokenish',uplinkDataPlacement='cookie',uplinkDataKey='edge_data',
                      scMaxEachPostBytes='2048',uplinkHTTPMethod='GET',scMaxBufferedPosts=30,scStreamUpServerSecs='20-80',
                      serverMaxHeaderBytes=0,noSSEHeader=False,noGRPCHeader=False,enableXmux=False)
        self.assertEqual({k:settings[k] for k in expected},expected)
        self.assertIsInstance(settings['scMaxEachPostBytes'],str)
        route=cdn.nginx(12345,settings['path'])
        self.assertEqual(route.count('access_log off;'),2)
        self.assertIn('proxy_pass http://127.0.0.1:12345;',route)
        for directive in ('proxy_buffering off;','proxy_request_buffering off;','proxy_cache off;','proxy_http_version 1.1;'):
            self.assertIn(directive,route)
        self.assertNotIn('proxy_set_header Cookie',route)
        for path in ('/bad;cookie','/short/cookie','/validprefix123/other'):
            with self.assertRaises(ValueError): cdn.nginx(12345,path)

    def test_xhttp_cdn_n_and_unknown_version_stop_without_side_effects(self):
        from release_contract import baseline
        for requested,version,expected in (('n','v9.99.0',0),('y','v9.99.0',1),('y','v3.10.2',1),('y','',1)):
            script="ui_text() { printf '%s' \"$1\"; }; msg_err() { :; }; make_port() { echo MUTATION; }; curl() { echo DOWNLOAD; };\n"
            script+="verified_panel_release() { cat <<'CDN_BASELINE'\n"+json.dumps(baseline())+"\nCDN_BASELINE\n}\n"
            script+=function('preflight_xhttp_cdn')+'\npreflight_xhttp_cdn'
            result=subprocess.run(['bash','-eu','-c',script],capture_output=True,text=True,
                                  env={**os.environ,'INSTALL_XHTTP_CDN':requested,'PANEL_TAG':version})
            self.assertEqual(result.returncode,expected,result.stderr)
            self.assertNotIn('MUTATION',result.stdout);self.assertNotIn('DOWNLOAD',result.stdout)

    def test_xhttp_cdn_failure_removes_only_its_new_disabled_inbound_and_route(self):
        import copy
        cdn=helper('xhttp-cdn')
        for stage in ('generation','missing','wrong-mode','create-response','host','nginx-test','nginx-reload','none','rollback'):
            with self.subTest(stage=stage), tempfile.TemporaryDirectory() as directory:
                previous={'id':1,'tag':'core','port':8443}
                rows=[previous];calls=[];used=False
                class Panel:
                    def request(self,path,data=None):
                        nonlocal used
                        if path.endswith('/list'):return {'obj':copy.deepcopy(rows)}
                        if path.endswith('/getNewVlessEnc'):
                            calls.append(('generation',))
                            if stage == 'generation': raise ValueError('API failure')
                            pair = dict(id='mlkem768', encryption='mlkem768x25519plus.native.0rtt.public',
                                        decryption='mlkem768x25519plus.native.600s.private')
                            if stage == 'missing': pair.pop('decryption')
                            if stage == 'wrong-mode': pair['encryption'] = 'mlkem768x25519plus.xorpub.0rtt.public'
                            return {'obj': {'auths': [dict(id='mlkem768_random'), pair]}}
                        if path.endswith('/inbounds/add'):
                            rows.append({'id':2,**copy.deepcopy(data)})
                            if stage=='create-response':raise ValueError('Private API response omitted')
                            return {'obj':copy.deepcopy(rows[-1])}
                        if path.endswith('/hosts/add'):
                            if stage in ('host','rollback'):raise ValueError('Private API response omitted')
                            return {'obj':[dict(inboundId=2,address='panel.example',port=443,security='tls',
                                               fingerprint='firefox',alpn=[],sni='panel.example',hostHeader='',groupId='cdnfixture123456') ]}
                        if '/inbounds/del/' in path:
                            if stage=='rollback':raise ValueError('Private API response omitted')
                            rows[:]=[r for r in rows if r['id']!=2];return {'success':True}
                        raise AssertionError('Unexpected API action')
                def command(*args):
                    nonlocal used
                    calls.append(args)
                    if not used and ((stage=='nginx-test' and args==('nginx','-t')) or
                                     (stage=='nginx-reload' and args==('systemctl','reload','nginx'))):
                        used=True;raise OSError('Injected local command failure')
                route=Path(directory)/'cdn.conf'
                with patch.object(cdn,'run',side_effect=command):
                    result=cdn.configure(Panel(),'panel.example',12345,'/Independent12345/cookie','🇫🇮',route)
                self.assertEqual(result,'configured' if stage=='none' else 'failed_unverified' if stage=='rollback' else 'failed_rolled_back')
                self.assertEqual(rows[0],previous)
                self.assertEqual(calls.count(('generation',)), 1)
                if stage == 'none':
                    self.assertNotIn('fallbacks', rows[1]['settings'])
                    self.assertEqual(rows[1]['settings']['encryption'], 'mlkem768x25519plus.native.0rtt.public')
                    self.assertEqual(rows[1]['settings']['decryption'], 'mlkem768x25519plus.native.600s.private')
                if stage not in ('none','rollback'):
                    self.assertEqual(rows,[previous]);self.assertFalse(route.exists())
                if stage=='none':self.assertIs(rows[1]['enable'],False)

    def test_validate_credentials_vision_eligibility(self):
        client = helper('client')
        identity = {'email': 'test', 'enable': True, 'id': '00000000-0000-4000-8000-000000000001'}
        for network, security, encryption, disabled, vision in (
                ('xhttp', 'none', 'none', False, False),
                ('xhttp', 'none', 'mlkem768x25519plus.native.0rtt.key', False, True),
                ('tcp', 'reality', 'none', False, True),
                ('xhttp', 'none', 'encrypted', True, False),
                ('xdrive', 'none', 'encrypted', False, False)):
            with self.subTest(network=network, disabled=disabled):
                row = {'protocol': 'vless', 'disableFlow': disabled,
                       'settings': {'clients': [{**identity, 'flow': 'xtls-rprx-vision' if vision else ''}],
                                    'encryption': encryption},
                       'streamSettings': {'network': network, 'security': security}}
                client.validate_credentials([row], 'test')
                row['settings']['clients'][0]['flow'] = '' if vision else 'xtls-rprx-vision'
                with self.assertRaises(ValueError): client.validate_credentials([row], 'test')

    def test_xhttp_cdn_preflight_uses_independent_random_path_and_reserved_free_port(self):
        import socket
        from release_contract import baseline
        with tempfile.TemporaryDirectory() as directory, socket.socket() as occupied:
            occupied.bind(('127.0.0.1',0))
            stage=Path(directory)
            for module in ('amneziawg','xhttp-cdn'):
                (stage/f'managed-{module}.py').write_bytes((ROOT/'assets'/module/'managed.py').read_bytes())
            script='source "'+str(ROOT/'x-ui-latest.sh')+'"\n'
            script+='''
get_port() { printf '%s' "$OCCUPIED"; }
curl() {
    local file=$HELPER_SOURCE
    [[ "$*" != *assets/amneziawg/* ]] || file=$API_SOURCE
    cp "$file" "${!#}"
}
make_port core_port
preflight_xhttp_cdn
printf 'RESULT:%s:%s:%s\n' "$core_port" "$xhttp_cdn_port" "$xhttp_cdn_path"
'''
            result=subprocess.run(['bash','-eu','-c',script],capture_output=True,text=True,env={**os.environ,
                'INSTALL_XHTTP_CDN':'y','PANEL_TAG':baseline()['version'],'PANEL_STAGE':str(stage),
                'OCCUPIED':str(occupied.getsockname()[1]),'xhttp_path':'CoreRandomPath123',
                'HELPER_SOURCE':str(ROOT/'assets/xhttp-cdn/managed.py'),'API_SOURCE':str(ROOT/'assets/amneziawg/managed.py')})
            self.assertEqual(result.returncode,0,result.stderr)
            _,core,cdn,path=result.stdout.strip().split(':')
            self.assertNotEqual(core,cdn);self.assertNotIn(str(occupied.getsockname()[1]),(core,cdn))
            self.assertRegex(path,r'^/[A-Za-z0-9]{16}/cookie$');self.assertNotEqual(path,'/CoreRandomPath123/cookie')
            with socket.socket() as probe:probe.bind(('127.0.0.1',int(cdn)))
            self.assertTrue((stage/'managed-xhttp-cdn.py').is_file())

    def test_xhttp_cdn_cli_keeps_credentials_off_argv_and_reports_failed_rollback(self):
        with tempfile.TemporaryDirectory() as directory:
            stage=Path(directory)
            (stage/'managed-xhttp-cdn.py').write_text("import os,sys\nassert not any('fixture-secret' in a for a in sys.argv)\nassert sys.stdin.read().split('\\0')==['fixture-secret-user','fixture-secret-pass']\nstatus=os.environ['FIXTURE_STATUS']\nprint(status)\nsys.exit(0 if status=='configured' else 1)\n")
            for status in ('configured','failed_rolled_back','failed_unverified'):
                result=subprocess.run(['bash','-eu','-c',function('install_xhttp_cdn')+'\ninstall_xhttp_cdn'],
                    capture_output=True,text=True,env={**os.environ,'INSTALL_XHTTP_CDN':'y','PANEL_STAGE':str(stage),
                    'AWG_HELPER':'unused','domain':'panel.example','panel_path':'panel','xhttp_cdn_port':'12345',
                    'xhttp_cdn_path':'/Independent12345/cookie','emoji_flag':'🇫🇮','config_username':'fixture-secret-user',
                    'config_password':'fixture-secret-pass','FIXTURE_STATUS':status})
                self.assertEqual(result.returncode,0 if status=='configured' else 1,result.stderr)
                self.assertNotIn('fixture-secret',result.stdout+result.stderr)

    def test_minimal_ufw_preserves_active_and_refuses_ambiguous_ssh_or_firewall(self):
        import hashlib
        for scenario in ('active', 'service', 'socket', 'missing', 'foreign', 'deny', 'custom-before', 'nft',
                         'legacy', 'enable-fails', 'dot-open', 'dot-closed', 'dot-unconfigured'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as directory:
                security = helper('security'); root = Path(directory); calls = []; active = scenario == 'active'
                for name in ('etc/ufw', 'usr/share/ufw', 'etc/default', 'usr/sbin', 'proc/123'):
                    (root/name).mkdir(parents=True, exist_ok=True)
                (root/'usr/sbin/sshd').touch(); (root/'proc/123/exe').symlink_to(root/'usr/sbin/sshd')
                (root/'etc/os-release').write_text('ID=ubuntu\nVERSION_ID="24.04"\n')
                for name in ('before.rules','before6.rules','after.rules','after6.rules','before.init','after.init'):
                    for folder in ('etc/ufw','usr/share/ufw'): (root/folder/name).write_text('stock\n')
                for name in ('user.rules','user6.rules'): (root/'etc/ufw'/name).write_text('*filter\nCOMMIT\n')
                (root/'etc/ufw/ufw.conf').write_text('ENABLED=no\nLOGLEVEL=low\n')
                if scenario in ('dot-open', 'dot-closed'):
                    dot = root/'etc/nginx/stream-dot.d/adguard-dot.conf'
                    dot.parent.mkdir(parents=True)
                    dot.touch()
                if scenario in ('dot-open', 'dot-unconfigured'):
                    for name, chain in (('user.rules', 'ufw'), ('user6.rules', 'ufw6')):
                        (root/'etc/ufw'/name).write_text(f'-A {chain}-user-input -p tcp --dport 853 -j ACCEPT\n')
                conffiles = ''
                for name in ('etc/default/ufw','etc/ufw/sysctl.conf'):
                    (root/name).write_text('stock\n')
                    conffiles += ' /'+name+' '+hashlib.md5((root/name).read_bytes()).hexdigest()+'\n'
                if scenario == 'deny': (root/'etc/ufw/user.rules').write_text('-A ufw-user-input -p tcp --dport 2222 -j DROP\n')
                if scenario == 'custom-before': (root/'etc/ufw/before.rules').write_text('custom\n')
                if scenario == 'legacy':
                    (root/'proc/net').mkdir()
                    (root/'proc/net/ip_tables_names').write_text('filter\n')
                def command(*args, **kwargs):
                    nonlocal active
                    calls.append(args)
                    if args == ('ufw','status'): return 'Status: active' if active else 'Status: inactive'
                    if args == ('ufw','--force','enable'):
                        active = True
                        if scenario == 'enable-fails': raise ValueError('Injected failure after enable')
                    if args == ('/usr/sbin/sshd','-T'): return 'port 22' if scenario == 'socket' else 'port 2222'
                    if args[:2] == ('systemctl','is-active'):
                        return 'active' if args[-1] == 'ssh.service' or (args[-1] == 'ssh.socket' and scenario == 'socket') else 'inactive'
                    if args[:2] == ('systemctl','show'): return '[::]:2222 (Stream)' if args[-2] == 'Listen' else '123'
                    if args == ('ss','-H','-ltnp'):
                        if scenario == 'missing': return ''
                        pid = '456' if scenario == 'foreign' else '1' if scenario == 'socket' else '123'
                        return f'LISTEN 0 128 0.0.0.0:2222 0.0.0.0:* users:(("sshd",pid={pid},fd=1))'
                    if args[0] == 'dpkg-query': return conffiles.strip()
                    if args[0] == 'nft': return json.dumps({'nftables':[{'rule':{}}] if scenario == 'nft' else []})
                    if args[0] in ('iptables','ip6tables'):
                        return 'iptables v1.8 (nf_tables)' if args[-1] == '--version' else '-P INPUT DROP'
                    return ''
                with patch.object(security,'command',side_effect=command), patch.dict(os.environ, {'SSH_CONNECTION':''}):
                    result = security.enable_ufw(root)
                expected = 'preserved' if scenario == 'active' else 'configured' if scenario in (
                    'service', 'socket', 'dot-open', 'dot-closed') else 'failed_unverified' if scenario == 'enable-fails' else 'failed'
                self.assertEqual(result['status'], expected, result)
                self.assertFalse(any(call[0] == 'ufw' and '853/tcp' in call for call in calls))
                if scenario == 'active': self.assertEqual(calls, [('ufw','status')])
                elif expected == 'failed': self.assertNotIn(('ufw','--force','enable'), calls)
                else:
                    self.assertLess(calls.index(('ufw','allow','2222/tcp')), calls.index(('ufw','--force','enable')))

    def test_ufw_preflight_allows_only_fail2ban_inet_table_among_foreign_nft_objects(self):
        import hashlib
        # Real `nft -j list ruleset` from a server with Fail2ban (banaction = nftables), unchanged.
        real = json.loads('{"nftables": [{"metainfo": {"version": "1.1.6", "release_name": "Commodore Bullmoose #7", "json_schema_version": 1}}, {"table": {"family": "ip", "name": "filter", "handle": 1}}, {"table": {"family": "ip6", "name": "filter", "handle": 2}}, {"table": {"family": "inet", "name": "f2b-table", "handle": 4}}, {"chain": {"family": "inet", "table": "f2b-table", "name": "f2b-chain", "handle": 1, "type": "filter", "hook": "input", "prio": -1, "policy": "accept"}}, {"set": {"family": "inet", "name": "addr-set-sshd", "table": "f2b-table", "type": "ipv4_addr", "handle": 2, "elem": ["45.148.10.157", "199.19.225.232"]}}, {"rule": {"family": "inet", "table": "f2b-table", "chain": "f2b-chain", "handle": 3, "expr": [{"match": {"op": "==", "left": {"payload": {"protocol": "tcp", "field": "dport"}}, "right": 22}}, {"match": {"op": "==", "left": {"payload": {"protocol": "ip", "field": "saddr"}}, "right": "@addr-set-sshd"}}, {"reject": {"type": "icmp", "expr": "port-unreachable"}}]}}]}')
        extra_f2b = [{'set': {'family': 'inet', 'name': 'addr-set-empty', 'table': 'f2b-table', 'type': 'ipv4_addr', 'handle': 5}},
                     {'map': {'family': 'inet', 'name': 'm', 'table': 'f2b-table', 'type': 'ipv4_addr', 'map': 'verdict', 'handle': 6}},
                     {'element': {'family': 'inet', 'name': 'addr-set-sshd', 'table': 'f2b-table', 'elem': ['192.0.2.1']}}]
        chains = [{'chain': {'family': family, 'table': 'filter', 'name': name, 'handle': 9, 'type': 'filter', 'hook': name.lower(), 'prio': 0, 'policy': 'accept'}}
                  for family in ('ip', 'ip6') for name in ('INPUT', 'OUTPUT', 'FORWARD')]
        cases = [('real', real['nftables'], None),
                 ('extra f2b objects', real['nftables'] + extra_f2b + chains, None),
                 ('foreign inet table', real['nftables'] + [{'table': {'family': 'inet', 'name': 'other', 'handle': 7}}], 'table inet other'),
                 ('foreign inet chain', real['nftables'] + [{'chain': {'family': 'inet', 'table': 'other', 'name': 'c'}}], 'chain inet other c'),
                 ('inet filter', real['nftables'] + [{'table': {'family': 'inet', 'name': 'filter'}}], 'table inet filter'),
                 ('ip nat', real['nftables'] + [{'table': {'family': 'ip', 'name': 'nat'}}], 'table ip nat'),
                 ('bare rule', [{'rule': {}}], None)]
        for label, entries, fragment in cases:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as directory:
                security = helper('security'); root = Path(directory); conffiles = ''
                for name in ('etc/ufw', 'usr/share/ufw', 'etc/default'): (root/name).mkdir(parents=True)
                for name in ('before.rules','before6.rules','after.rules','after6.rules','before.init','after.init'):
                    for folder in ('etc/ufw','usr/share/ufw'): (root/folder/name).write_text('stock\n')
                for name in ('user.rules','user6.rules'): (root/'etc/ufw'/name).write_text('*filter\nCOMMIT\n')
                (root/'etc/ufw/ufw.conf').write_text('ENABLED=no\nLOGLEVEL=low\n')
                for name in ('etc/default/ufw','etc/ufw/sysctl.conf'):
                    (root/name).write_text('stock\n')
                    conffiles += ' /'+name+' '+hashlib.md5((root/name).read_bytes()).hexdigest()+'\n'
                def command(*args, **kwargs):
                    if args[0] == 'dpkg-query': return conffiles.strip()
                    if args[0] == 'nft': return json.dumps({'nftables': entries})
                    if args[:2] == ('systemctl','is-active'): return 'inactive'
                    if args[0] in ('iptables','ip6tables'): return 'iptables v1.8 (nf_tables)'
                    return ''
                with patch.object(security, 'command', side_effect=command):
                    if label == 'bare rule':
                        with self.assertRaisesRegex(ValueError, r'^Existing kernel firewall rules are unsupported \(rule\); automatic enable refused$'):
                            security.ufw_preflight(root, [22])
                    elif fragment is None:
                        security.ufw_preflight(root, [22])
                    else:
                        with self.assertRaisesRegex(ValueError, 'unsupported \\('+fragment+'\\); automatic enable refused'):
                            security.ufw_preflight(root, [22])

    def test_xtls_uses_existing_country_flag_without_new_geolocation(self):
        from test_personal_backup import relocated
        vision = helper('vision')
        self.assertEqual(function('configure_xui_db').count('country_flag'),1)
        self.assertNotRegex(function('configure_xui_db'),r'local[^\n]*\bemoji_flag\b')
        for flag in ('🇷🇺','🇫🇮','🌐'):
            row = vision.inbound('vision.example',12000,12001,'/cert.pem','/key.pem',flag)
            self.assertEqual(row['remark'],flag+' XTLS')
            self.assertEqual(row['tag'],'inbound-12000')
            with tempfile.TemporaryDirectory() as directory:
                root=Path(directory)
                for path in ('etc/nginx/sites-available','etc/nginx/sites-enabled','etc/letsencrypt/renewal-hooks/deploy','etc/letsencrypt/live/vision.example'):
                    (root/path).mkdir(parents=True)
                stubs='''test_install_nginx() { :; }; nginx() { :; }; systemctl() { :; }; chown() { :; }; check_webroot_lineage() { :; };
country_flag() { echo SECOND_GEOLOCATION >&2; return 1; }; make_port() { for destination in "$@"; do printf -v "$destination" %s "$((RANDOM+10000))"; done; };
render_vision_hook() { echo '#!/bin/bash'; }; msg_warn() { echo "$*" >&2; };
python3() { if [[ "$*" == *--render-acme* ]]; then echo '# ACME fixture'; else printf '%s' "${!#}" > "$FLAG_FILE"; echo '{"status":"configured"}'; fi; };
'''
                result=subprocess.run(['bash','-eu','-c',stubs+relocated(function('install_vision'),root)+
                    '\nVISION_OWNED_LINEAGE=vision.example; vision_domain=vision.example; domain=panel.example; panel_path=panel; config_username=fixture; config_password=fixture; PANEL_STAGE=/stage; AWG_HELPER=/helper; install_vision'],
                    env={**os.environ,'emoji_flag':flag,'FLAG_FILE':str(root/'flag')},capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual((root/'flag').read_text(),flag)
                self.assertNotIn('SECOND_GEOLOCATION',result.stderr)

    def test_result_subscription_credentials_order_and_optional_states(self):
        stubs='msg_inf() { printf "I:%b\\n" "$*"; }; msg_ok() { echo "$*"; }; msg_warn() { echo "$*"; }; msg_err() { echo "$*"; }; timedatectl() { echo Europe/Helsinki; }; ufw() { echo "Status: active"; };\n'
        output={'url':'https://panel.example/subscription/fixture-id','protocols':['REALITY','XHTTP','Hysteria2','🇫🇮 XTLS']}
        for client_state, enabled in (('configured',True),('not_requested',False),('failed_unverified',False)):
            result=subprocess.run(['bash','-eu','-c',stubs+function('show_results')+
                '\ndomain=panel.example; reality_domain=cover.example; panel_path=panel; config_username=fixture-user; config_password=fixture-pass; vision_domain=vision.example; VISION_RESULT=configured; AGH_PATH=adg-fixture; AGH_PASSWORD=fixture-agh; show_results; echo REMAINING="$CLIENT_OUTPUT"'],
                env={**os.environ,'CLIENT_RESULT':client_state,'CLIENT_OUTPUT':json.dumps(output),'AWG_RESULT':'configured' if enabled else 'not_requested','AGH_RESULT':'installed' if enabled else 'not_requested'},
                capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            text=result.stdout
            self.assertRegex(text, r'VLESS TLS Vision +Ready \(vision\.example:443\)')
            if enabled:
                positions=[text.index(value) for value in ('Panel:','Username:','Password:','Diagnostics:','Subscription:','[✓] AmneziaWG','AdGuard Home:','Backup:')]
                self.assertEqual(positions,sorted(positions))
                self.assertRegex(text, r'Subscription: +https://panel\.example/subscription/fixture-id')
                self.assertEqual(text.count(output['url']),1)
                self.assertLess(text.index('[✓] Subscription'),text.index('Subscription:'))
                self.assertIn(' / '.join(output['protocols']),text)
                self.assertTrue(text.rstrip().endswith('REMAINING='))
            else:
                self.assertNotIn('Subscription:',text)
                self.assertNotIn('AmneziaWG:',text); self.assertNotIn('AdGuard Home:',text)
                # Ignore the fixture's final variable dump when checking displayed credentials.
                self.assertNotIn(output['url'],text.split('REMAINING=')[0])
        for dot,f2ban,apt in (('configured','configured','configured'),('failed_rolled_back','configured','configured'),
                              ('configured','failed_unverified','configured'),('configured','configured','failed_rolled_back')):
            result=subprocess.run(['bash','-eu','-c',stubs+function('show_results')+
                '\ndomain=panel.example; reality_domain=cover.example; panel_path=panel; config_username=fixture-user; config_password=fixture-pass; show_results'],
                env={**os.environ,'DOT_RESULT':dot,'F2BAN_RESULT':f2ban,'APT_RESULT':apt,'TUNING_RESULT':'partially_skipped'},capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            for label,state in (('Global DoT',dot),('Fail2ban',f2ban),('APT security',apt)):
                line=next(line for line in result.stdout.splitlines() if label+' ' in line)
                self.assertEqual('Configured' in line,state=='configured')
                if state=='failed_unverified': self.assertIn('rollback not verified',line)
            self.assertRegex(result.stdout, r'Kernel tuning +Partially skipped')
            self.assertIn('fixture-user',result.stdout); self.assertIn('fixture-pass',result.stdout)


    def test_apt_progress_is_live_and_preserves_failure_status(self):
        with tempfile.TemporaryDirectory() as directory:
            release=Path(directory)/'release'
            script='apt-get() { echo package-output-fixture; while [[ ! -e "$RELEASE" ]]; do sleep .05; done; return 100; };\n'
            script+=function('apt_system')+'\napt_system -y dist-upgrade'
            process=subprocess.Popen(['bash','-eu','-c',script],env={**os.environ,'RELEASE':str(release)},stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                ready=select.select([process.stdout],[],[],2)[0]
                early=process.stdout.readline() if ready else ''
                running=process.poll() is None
            finally:
                release.touch()
                _,errors=process.communicate(timeout=5)
            self.assertIn('package-output-fixture',early,'Real APT output must arrive before completion')
            self.assertNotIn('APT: working',early)
            self.assertTrue(running)
            self.assertEqual(process.returncode,100,errors)
            self.assertNotIn('package-output-fixture',errors)
            broken_capture='apt-get() { echo package-output-fixture; }; tee() { cat >/dev/null; return 73; };\n'
            result=subprocess.run(['bash','-eu','-c',broken_capture+function('apt_system')+'\napt_system -y dist-upgrade'],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,'An output-capture error must not become successful APT')
            self.assertNotIn('package-output-fixture',result.stdout)
            success=subprocess.run(['bash','-eu','-c','apt-get() { echo successful-package-output; };\n'+function('apt_system')+'\napt_system -y dist-upgrade'],capture_output=True,text=True)
            self.assertEqual(success.returncode,0,success.stderr)
            self.assertEqual(success.stdout.count('successful-package-output'),1)
            self.assertNotIn('APT: working',success.stdout)

    def test_security_command_error_includes_stderr_for_sshd_and_resolvectl_only(self):
        security = helper('security')
        for tool, shown in (('/usr/sbin/sshd', True), ('resolvectl', True), ('getent', False)):
            with self.subTest(tool=tool), patch.object(security.subprocess, 'run',
                    return_value=subprocess.CompletedProcess([tool], 255, '', 'a' * 400 + 'TAIL')):
                with self.assertRaises(ValueError) as caught: security.command(tool, '-t')
                message = str(caught.exception)
                self.assertIn('(exit 255)', message)
                self.assertEqual('a' * 400 in message, shown); self.assertNotIn('TAIL', message)

    def test_security_apt_stream_keeps_json_stdout(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); release=root/'release'; apt=root/'apt-get'
            apt.write_text('#!/bin/bash\necho security-package-output\nwhile [[ ! -e "$RELEASE" ]]; do sleep .05; done\n')
            apt.chmod(0o755)
            code="import importlib.util,json; s=importlib.util.spec_from_file_location('security',"+repr(str(ROOT/'assets/security/managed.py'))+"); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); m.command('apt-get'); print(json.dumps({'status':'configured'}))"
            process=subprocess.Popen(['python3','-c',code],env={**os.environ,'PATH':str(root)+os.pathsep+os.environ['PATH'],'RELEASE':str(release)},stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                ready=select.select([process.stderr],[],[],2)[0]
                early=process.stderr.readline() if ready else ''
                running=process.poll() is None
            finally:
                release.touch(); output,errors=process.communicate(timeout=5)
            self.assertIn('security-package-output',early)
            self.assertTrue(running)
            self.assertEqual(process.returncode,0,errors)
            self.assertEqual(json.loads(output),{'status':'configured'})
            self.assertNotIn('security-package-output',output)

    def test_optional_swap_ownership_failures_and_idempotency(self):
        cases=('declined','existing','file','directory','symlink','low-space','unsupported','missing-tool',
               'fallocate','mkswap','swapon','unconfirmed','fstab','fstab-write','fstab-existing','success','xfs','boundary')
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                root=Path(directory); (root/'etc').mkdir(); fstab=root/'etc/fstab'
                original='# administrator entry\nUUID=fixture / ext4 defaults 0 1\n'; fstab.write_text(original)
                swap=root/'swapfile'; active=root/'active'; calls=root/'calls'
                if case=='fstab-existing':
                    original+=str(swap)+' none swap sw 0 0\n'; fstab.write_text(original)
                if case=='existing': active.write_text('/administrator-swap\n')
                if case=='file': swap.write_text('administrator data')
                if case=='directory': swap.mkdir()
                if case=='symlink': swap.symlink_to(root/'absent')
                source=function('setup_swap').replace('/etc/fstab',str(fstab)).replace('/etc/.3x-ui-fstab.',str(root/'etc/.3x-ui-fstab.')).replace('/swapfile',str(swap))
                stubs=r'''
command() { if [[ "$CASE" == missing-tool && "$2" == fallocate ]]; then return 1; fi; builtin command "$@"; }
swapon() { echo "swapon $*" >> "$CALLS"; if [[ "$1" == --show=NAME ]]; then cat "$ACTIVE" 2>/dev/null || :; else [[ "$CASE" != unconfirmed ]] && echo "$1" > "$ACTIVE"; [[ "$CASE" != swapon ]]; fi; }
swapoff() { echo swapoff >> "$CALLS"; rm -f "$ACTIVE"; }
findmnt() { echo findmnt >> "$CALLS"; if [[ "$CASE" == unsupported ]]; then echo btrfs; elif [[ "$CASE" == xfs ]]; then echo xfs; else echo ext4; fi; }
df() { echo df >> "$CALLS"; if [[ "$CASE" == low-space ]]; then echo 'disk 8000000 5000000 3000000 70% /'; elif [[ "$CASE" == boundary ]]; then echo 'disk 8000000 3805696 4194304 40% /'; else echo 'disk 8000000 3000000 5000000 40% /'; fi; }
fallocate() { echo "fallocate $*" >> "$CALLS"; [[ "$CASE" != fallocate ]] || return 1; truncate -s 1G "${@: -1}"; }
mkswap() { echo mkswap >> "$CALLS"; [[ "$CASE" != mkswap ]]; }
printf() { if [[ "$CASE" == fstab-write && "$1" == *' none swap sw 0 0'* ]]; then builtin printf partial; return 1; fi; builtin printf "$@"; }
mv() { echo mv >> "$CALLS"; [[ "$CASE" != fstab ]] || return 1; command mv "$@"; }
'''
                script=stubs+source+'\nINSTALL_SECURITY='+('n' if case=='declined' else 'y')+'; setup_swap; echo RESULT=${SWAP_RESULT:-not_requested}; echo CONTINUED;'
                env={**os.environ,'CASE':case,'ACTIVE':str(active),'CALLS':str(calls)}
                result=subprocess.run(['bash','-eu','-c',script],env=env,capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr); self.assertIn('CONTINUED',result.stdout)
                log=calls.read_text() if calls.exists() else ''
                if case=='declined': self.assertEqual(log,''); self.assertIn('not_requested',result.stdout)
                elif case=='existing': self.assertIn('RESULT=existing',result.stdout); self.assertNotIn('fallocate',log)
                elif case in ('success','xfs','boundary'):
                    self.assertIn('RESULT=created',result.stdout); self.assertEqual(swap.stat().st_size,1073741824)
                    self.assertEqual(swap.stat().st_mode & 0o777,0o600)
                    self.assertEqual(active.read_text().strip(),str(swap))
                    self.assertEqual(fstab.read_text().count(str(swap)+' none swap sw 0 0'),1)
                    again=subprocess.run(['bash','-eu','-c',script],env=env,capture_output=True,text=True)
                    self.assertEqual(again.returncode,0,again.stderr); self.assertIn('RESULT=existing',again.stdout)
                    self.assertEqual(fstab.read_text().count(str(swap)+' none swap sw 0 0'),1)
                else:
                    self.assertIn('RESULT=skipped',result.stdout)
                    if case not in ('file','directory','symlink'): self.assertFalse(swap.exists())
                    if case=='file': self.assertEqual(swap.read_text(),'administrator data')
                    if case=='directory': self.assertTrue(swap.is_dir())
                    if case=='symlink': self.assertTrue(swap.is_symlink())
                    if case in ('swapon','fstab','fstab-write'): self.assertIn('swapoff',log)
                    self.assertFalse(active.exists())
                if case not in ('success','xfs','boundary'): self.assertEqual(fstab.read_text(),original)
                self.assertEqual(list((root/'etc').glob('.3x-ui-fstab.*')),[])
        main=function('main')
        self.assertLess(main.index('preflight_integrated_features'),main.index('setup_swap'))
        self.assertLess(main.index('setup_swap'),main.index('prepare_base_os'))
        self.assertLess(main.index('setup_swap'),main.index('cleanup_adguard'))

    def test_swap_final_status_is_truthful_and_optional(self):
        stubs='msg_inf() { echo "$*"; }; msg_ok() { echo "$*"; }; msg_warn() { echo "$*"; }; timedatectl() { :; }; ufw() { :; };\n'
        for state,text in (('not_requested',None),('created','Created and enabled'),('existing','Already configured'),('skipped','Skipped (insufficient space)')):
            result=subprocess.run(['bash','-eu','-c',stubs+function('show_results')+'\ndomain=panel.example; reality_domain=cover.example; panel_path=panel; config_username=user; config_password=password; show_results'],env={**os.environ,'SWAP_RESULT':state,'SWAP_REASON':'insufficient space'},capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            if text: self.assertIn(text,result.stdout)
            else: self.assertNotIn('SWAP',result.stdout)
            if state!='created': self.assertNotIn('Created and enabled',result.stdout)

    def test_minimal_image_security_preflight_and_dns_rollback(self):
        security=helper('security')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); (root/'etc').mkdir()
            (root/'etc/os-release').write_text('ID=ubuntu\nVERSION_ID="26.04"\n')
            resolv=root/'etc/resolv.conf'; original='nameserver 8.8.4.4\nnameserver 8.8.8.8\nnameserver 2001:4860:4860::8844\nnameserver 2001:4860:4860::8888\n'; resolv.write_text(original)
            global_policy=root/'etc/systemd/resolved.conf'; global_policy.parent.mkdir(parents=True)
            original_policy='[Resolve]\nDNS=8.8.4.4 8.8.8.8 2001:4860:4860::8844 2001:4860:4860::8888\n'
            global_policy.write_text(original_policy)
            network=root/'etc/network/interfaces'; network.parent.mkdir(parents=True)
            network.write_text('iface eth0 inet dhcp\n    dns-nameservers 8.8.8.8 2001:4860:4860::8888\n')
            def command(*args,**kwargs):
                if args[0]=='/usr/sbin/sshd': return 'port 22'
                if args[0]=='journalctl': return 'SSH journal'
                if args[:2]==('systemctl','is-active'): return 'active' if args[-1] in ('ssh.service','ssh.socket') else 'inactive'
                if args[:2]==('systemctl','show'): return '[::]:22 (Stream)'
                if args[:2]==('systemctl','is-enabled'): return 'not-found'
                if args[0]=='dpkg-query': return 'rc '
                if args[0]=='getent': return '203.0.113.7 STREAM debian.org'
                return ''
            actual_stat=Path.stat
            def stat(path,*args,**kwargs):
                value=actual_stat(path,*args,**kwargs)
                fields=list(value); fields[4]=0; fields[5]=0; return os.stat_result(fields)
            with patch.object(Path,'stat',stat), patch.object(security.shutil,'which',side_effect=lambda name:name), patch.object(security,'command',side_effect=command):
                self.assertEqual(security.preflight(root),'ubuntu')
                self.assertEqual(resolv.read_text(),original)
                other='nameserver 9.9.9.9\nsearch provider.example\noptions rotate\n'
                resolv.write_text(other)
                self.assertEqual(security.preflight(root),'ubuntu')
                self.assertEqual(resolv.read_text(),other)
                resolv.write_text(original)
                with patch.object(security,'verify_dns',side_effect=ValueError('TLS unavailable')):
                    result=security.prepare_dns(root)
                self.assertEqual(result['status'],'failed_rolled_back',result)
                self.assertTrue(any('strict DoT verification' in w and 'rollback=failed_rolled_back' in w for w in result['warnings']),result)
                self.assertFalse(resolv.is_symlink()); self.assertEqual(resolv.read_text(),original)
                self.assertFalse((root/security.FILES[4].lstrip('/')).exists())
                self.assertEqual(global_policy.read_text(),original_policy)

    def test_security_preserves_only_working_unmanaged_sshd_jail(self):
        security = helper('security')
        unit = security.SERVICES[0]
        jail_status = ('fail2ban-client', 'status', 'sshd')
        for case, expected in (
            ('working', 'preserved'), ('apt_failure', 'preserved'),
            ('inactive', 'configured'), ('disabled', 'configured'), ('missing_jail', 'configured'),
            ('owned', 'configured'), ('foreign', 'failed_rolled_back'),
            ('unsafe_mode', 'failed_rolled_back'), ('symlink', 'failed_rolled_back'),
        ):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                managed = root / security.FILES[0].lstrip('/')
                managed.parent.mkdir(parents=True)
                (root/'etc/os-release').write_text('ID=ubuntu\nVERSION_ID="26.04"\n')
                custom = managed.with_name('sshd.local')
                custom.write_text('[sshd]\nenabled = true\nmaxretry = 3\nfindtime = 120m\nbantime = 4w\n'
                                  'backend = systemd\nbanaction = nftables[type=multiport]\n')
                original = custom.read_bytes()
                if case == 'symlink':
                    managed.symlink_to(managed.with_name('absent'))
                elif case in ('owned', 'foreign', 'unsafe_mode'):
                    managed.write_text('foreign configuration' if case == 'foreign' else security.MARKER)
                    managed.chmod(0o666 if case == 'unsafe_mode' else 0o644)
                calls = []

                def run(args, **kwargs):
                    calls.append(args)
                    code, output = 0, ''
                    if args == ('systemctl', 'is-active', unit):
                        output = 'inactive' if case == 'inactive' else 'active'
                    elif args == ('systemctl', 'is-enabled', unit):
                        output = 'disabled' if case == 'disabled' else 'enabled'
                    elif args == jail_status and case == 'missing_jail' and ('systemctl', 'restart', unit) not in calls:
                        code, output = 1, 'Sorry but the jail does not exist'
                    elif args[:3] == ('fail2ban-client', 'get', 'sshd'):
                        policy = ('3', '7200', '2419200') if expected == 'preserved' else ('5', '1800', '3600')
                        output = dict(zip(('maxretry', 'findtime', 'bantime'), policy))[args[-1]]
                    elif args == ('fail2ban-client', '-d'):
                        output = 'port 22'
                    elif args == ('/usr/sbin/sshd', '-T'):
                        output = 'port 22\npasswordauthentication yes\nauthenticationmethods any'
                    elif args[0] == 'journalctl':
                        output = 'SSH journal'
                    elif args[0] == 'apt-get' and args[-1] == 'unattended-upgrades' and case == 'apt_failure':
                        code = 1
                    return subprocess.CompletedProcess(args, code, output, '')

                actual_stat = Path.stat

                def stat(path, *args, **kwargs):
                    info = actual_stat(path, *args, **kwargs)
                    return os.stat_result((*info[:4], 0, *info[5:]))

                with patch.object(security.subprocess, 'run', side_effect=run), patch.object(Path, 'stat', stat), \
                        patch.object(security, 'Transaction', wraps=security.Transaction) as transaction, \
                        patch.object(security, 'verify_fail2ban', wraps=security.verify_fail2ban) as verify, \
                        patch.object(security, 'verify_apt'):
                    for _ in range(2 if case == 'working' else 1):
                        result = security.configure(root)
                        self.assertEqual(result['fail2ban'], expected, result)
                        self.assertEqual(result['apt'], 'failed_rolled_back' if case == 'apt_failure' else 'configured')
                        self.assertEqual(result['status'], 'partial' if case == 'apt_failure' or
                                         expected == 'failed_rolled_back' else 'configured')
                    self.assertEqual(custom.read_bytes(), original)
                    jail_txn = any(call.kwargs['files'] == security.FILES[:1] for call in transaction.call_args_list)
                    self.assertEqual(jail_txn, expected == 'configured')
                    self.assertEqual(verify.call_count, int(expected == 'configured'))
                    if expected == 'preserved':
                        self.assertTrue(any('SSH PASSWORD AUTHENTICATION IS ENABLED' in w for w in result['warnings']))
                        self.assertEqual(calls.count(jail_status), 2 if case == 'working' else 1)
                        self.assertFalse(managed.exists() or managed.is_symlink())
                        self.assertFalse(any(
                            args[0] == 'apt-get' and {'fail2ban', 'python3-systemd', 'nftables'}.intersection(args)
                            or args[0] == 'systemctl' and unit in args and args[1] not in ('is-active', 'is-enabled')
                            or args[0] == 'fail2ban-client' and args != jail_status for args in calls))
                    elif expected == 'configured':
                        verify.assert_called_once_with([22])
                        self.assertIn(('systemctl', 'restart', unit), calls)
                    else:
                        self.assertNotIn(jail_status, calls)
                        warning = 'Unsafe owner/permissions' if case == 'unsafe_mode' else 'Unowned project configuration'
                        self.assertTrue(any(warning in w for w in result['warnings']), result)
                        if case == 'symlink':
                            self.assertTrue(managed.is_symlink())

    def test_security_components_are_independent_of_dns_and_each_other(self):
        timers = ('apt-daily.timer', 'apt-daily-upgrade.timer')
        workers = ('apt-daily.service', 'apt-daily-upgrade.service', 'unattended-upgrades.service')
        for fault, masks in (
            ('none', {}), ('fail2ban', {}), ('apt', {}),
            ('none', dict.fromkeys(timers, 'masked')),
            ('none', dict(zip(workers, ('masked', 'masked-runtime', 'masked')))),
            ('blocked', {workers[0]: 'masked'}),
            ('verify', dict(zip(timers + workers, ('masked', 'masked-runtime', 'masked-runtime', 'masked', 'masked')))),
            ('rollback', {timers[0]: 'masked'}),
        ):
            with self.subTest(fault=fault, masks=masks), tempfile.TemporaryDirectory() as directory:
                security=helper('security'); root=Path(directory); (root/'etc').mkdir()
                (root/'etc/os-release').write_text('ID=ubuntu\nVERSION_ID="26.04"\n')
                resolv=root/'etc/resolv.conf'; resolv.write_text('nameserver 9.9.9.9\nsearch tech0.ru\n')
                policy=root/security.FILES[-1].lstrip('/'); policy.parent.mkdir(parents=True)
                policy.write_text(security.DOT)
                original=(resolv.read_bytes(),policy.read_bytes()); calls=[]; reached=[]
                states={service:['inactive','disabled'] for service in security.SERVICES}
                states.update({service:['inactive','static'] for service in workers})
                for service, mask in masks.items():
                    states[service][1] = mask
                states['systemd-resolved.service']=['active','enabled']
                apt='APT::Periodic::Enable "1";\nAPT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\nUnattended-Upgrade::Automatic-Reboot "true";\nUnattended-Upgrade::Automatic-Reboot-WithUsers "true";\nUnattended-Upgrade::Automatic-Reboot-Time "04:38";\nUnattended-Upgrade::Origins-Pattern:: "origin=Ubuntu,archive=${distro_codename}-security";'
                def command(*args,**kwargs):
                    calls.append(args)
                    if args[0] in ('resolvectl','busctl') or 'systemd-resolved' in args or args[-1]=='systemd-resolved.service' and args[1] not in ('is-active','is-enabled'):
                        raise AssertionError('Final Security step touched prepared DNS')
                    if args[0]=='apt-get':
                        component='fail2ban' if 'fail2ban' in args else 'apt'
                        reached.append(component)
                        if fault==component: raise ValueError('controlled '+component+' package failure')
                    if args[0]=='/usr/sbin/sshd': return 'port 22'
                    if args[0]=='journalctl': return 'SSH journal'
                    if args[0]=='apt-config': return apt
                    if args[0]=='fail2ban-client':
                        if args[1]=='get': return {'maxretry':'5','findtime':'1800','bantime':'3600'}[args[-1]]
                        return 'port 22'
                    if args[:2]==('systemctl','show'):
                        if args[2] in workers:
                            return 'masked' if states[args[2]][1].startswith('masked') else 'loaded'
                        if fault in ('verify','rollback'):
                            raise ValueError('controlled '+fault+' timer verification failure')
                        return ('02:50' if args[2]=='apt-daily-upgrade.timer' else '02:30')+':00\nRandomizedDelayUSec=0'
                    if args[0]=='systemctl' and args[-1] in states:
                        state=states[args[-1]]
                        if args[1]=='is-active': return state[0]
                        if args[1]=='is-enabled': return state[1]
                        if args[1] in ('restart','stop'): state[0]='active' if args[1]=='restart' else 'inactive'
                        if args[1] in ('enable','disable'): state[1]='enabled' if args[1]=='enable' else 'disabled'
                        mask = 'masked-runtime' if '--runtime' in args else 'masked'
                        if args[1]=='unmask' and state[1]==mask and fault!='blocked':
                            state[1]='static' if args[-1] in workers else 'disabled'
                        if args[1]=='mask' and fault!='rollback':
                            state[1]=mask
                    return ''
                actual_stat=Path.stat
                def stat(path,*a,**kw):
                    fields=list(actual_stat(path,*a,**kw)); fields[4]=0; fields[5]=0; return os.stat_result(fields)
                with patch.object(Path,'stat',stat), patch.object(security.shutil,'which',side_effect=lambda x:x), patch.object(security,'command',side_effect=command):
                    result=security.configure(root)
                    if masks and fault=='none' and result['apt']=='configured':
                        result=security.configure(root)
                apt_failed=fault in ('apt','blocked','verify','rollback')
                self.assertEqual(result.get('apt'),'failed_unverified' if fault=='rollback' else
                                 'failed_rolled_back' if apt_failed else 'configured',result)
                self.assertEqual(result.get('fail2ban'),'failed_rolled_back' if fault=='fail2ban' else 'configured',result)
                self.assertEqual(result['status'],'partial' if apt_failed or fault=='fail2ban' else 'configured',result)
                self.assertEqual(set(reached),{'apt','fail2ban'})
                self.assertFalse(resolv.is_symlink()); self.assertEqual((resolv.read_bytes(),policy.read_bytes()),original)
                self.assertEqual(states['systemd-resolved.service'],['active','enabled'])
                for name in security.FILES[1:4]: self.assertEqual((root/name.lstrip('/')).exists(),not apt_failed)
                self.assertEqual((root/security.FILES[0].lstrip('/')).exists(),fault!='fail2ban')
                if not apt_failed:
                    for unit in timers: self.assertEqual(states[unit],['active','enabled'])
                    for unit in workers: self.assertEqual(states[unit],['inactive','static'])
                if fault in ('blocked','verify'):
                    for unit, mask in masks.items(): self.assertEqual(states[unit],['inactive',mask])
                self.assertFalse(any(args[:2] in (('systemctl', 'start'), ('systemctl', 'stop'),
                                                 ('systemctl', 'restart')) and args[-1] in workers for args in calls))
                if fault=='blocked':
                    self.assertTrue(any(f'{workers[0]} load state: masked' in w for w in result['warnings']))
                elif fault!='none':
                    rollback = 'failed_unverified' if fault=='rollback' else 'failed_rolled_back'
                    self.assertTrue(any('controlled '+fault in w and 'rollback='+rollback in w for w in result['warnings']))

    def test_sysctl_tuning_skips_unsupported_kernel_settings(self):
        for bbr in (False,True):
            with self.subTest(bbr=bbr), tempfile.TemporaryDirectory() as directory:
                root=Path(directory); calls=root/'calls'; config=root/'etc/sysctl.d/99-3x-ui-pro.conf'
                script=function('tune_system')
                source=(ROOT/'assets/backup/x-ui-backup.sh').read_text()
                (root/'x-ui-backup.sh').write_text(source.replace('/etc/sysctl.d',str(root/'etc/sysctl.d')))
                mocks=r'''
msg_warn() { echo "$*"; }
install() { command install -m 0644 /dev/null "${!#}"; } # Nonroot fixture.
modprobe() { return 1; }
sysctl() {
    echo "$*" >> "$CALLS"
    if [[ "$1" == -n ]]; then
        [[ "$2" != fs.file-max ]] || return 1
        if [[ "$2" == net.ipv4.tcp_available_congestion_control ]]; then
            if [[ "$BBR" == yes ]]; then echo 'reno cubic bbr'; else echo 'reno cubic'; fi
        else echo 1; fi
    elif [[ "$*" == *'-w '* ]]; then
        [[ "$*" != *tcp_sack* ]] || return 1
    else return 1; fi
}
'''
                result=subprocess.run(['bash','-eu','-c',mocks+script+'\ntune_system; echo RESULT=$TUNING_RESULT; echo CORE_CONTINUES'],
                    env={**os.environ,'PANEL_STAGE':directory,'CALLS':str(calls),'BBR':'yes' if bbr else 'no'},capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn('CORE_CONTINUES',result.stdout); self.assertIn('RESULT=partially_skipped',result.stdout)
                text=config.read_text()
                self.assertNotIn('fs.file-max',text); self.assertNotIn('tcp_sack',text)
                self.assertIn('net.core.rmem_max=16777216',text)
                self.assertEqual('tcp_congestion_control=bbr' in text,bbr)
                self.assertEqual('default_qdisc=fq' in text,bbr)
                self.assertNotIn('-p ',calls.read_text())

    def test_new_nightly_update_and_reboot_policy(self):
        security=helper('security')
        for distro in ('ubuntu','debian'):
            config=security.apt_config(distro)
            for setting in ('Automatic-Reboot "true"','Automatic-Reboot-WithUsers "true"','Automatic-Reboot-Time "04:38"'):
                self.assertIn(setting,config)
            self.assertNotIn('#clear',config)
        self.assertIn('02:30:00',security.timer('02:30'))
        self.assertIn('02:50:00',security.timer('02:50'))

    def test_component_failure_preserves_dns_and_original_checkpoint(self):
        import inspect
        security=helper('security')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); (root/'etc').mkdir(); (root/'etc/os-release').write_text('ID=ubuntu\nVERSION_ID="26.04"\n')
            resolv=root/'etc/resolv.conf'; original='nameserver 8.8.4.4\nnameserver 8.8.8.8\nnameserver 2001:4860:4860::8844\nnameserver 2001:4860:4860::8888\n'; resolv.write_text(original)
            global_policy=root/'etc/systemd/resolved.conf'; global_policy.parent.mkdir(parents=True)
            original_policy='[Resolve]\nDNS=8.8.4.4 8.8.8.8 2001:4860:4860::8844 2001:4860:4860::8888\n'
            global_policy.write_text(original_policy)
            checkpoint=root/'checkpoint'; state={'active':False,'enabled':'not-found','installed':False}
            def command(*args,**kwargs):
                if args[0]=='/usr/sbin/sshd': return 'port 22'
                if args[0]=='journalctl': return 'SSH journal'
                if args[0]=='dpkg-query': return 'ii' if state['installed'] and args[-1]=='systemd-resolved' else 'rc'
                if args[0]=='apt-get' and 'systemd-resolved' in args: state['installed']=True
                if args[:2]==('systemctl','is-active'): return 'active' if args[-1]=='systemd-resolved.service' and state['active'] else 'inactive'
                if args[:2]==('systemctl','is-enabled'): return state['enabled'] if args[-1]=='systemd-resolved.service' else 'not-found'
                if args[0]=='systemctl' and args[-1]=='systemd-resolved.service':
                    if args[1]=='enable': state['enabled']='enabled'
                    if args[1]=='disable': state['enabled']='disabled'
                    if args[1]=='restart': state['active']=True
                    if args[1]=='stop': state['active']=False
                if args[0]=='getent': return '203.0.113.7 STREAM debian.org'
                return ''
            actual_stat=Path.stat
            def stat(path,*a,**kw):
                fields=list(actual_stat(path,*a,**kw)); fields[4]=0; fields[5]=0; return os.stat_result(fields)
            with patch.object(Path,'stat',stat), patch.object(security.shutil,'which',side_effect=lambda name:name), patch.object(security,'command',side_effect=command), patch.object(security,'verify_dns'):
                # Compatibility adapter allows the same regression to expose
                # the real missing rollback on the pre-checkpoint implementation.
                options={'state':checkpoint} if 'state' in inspect.signature(security.prepare_dns).parameters else {}
                self.assertEqual(security.prepare_dns(root,**options)['status'],'configured')
                with patch.object(security,'verify_apt'), patch.object(security,'verify_fail2ban',side_effect=ValueError('controlled jail failure')):
                    result=security.configure(root)
                self.assertEqual(result['apt'],'configured',result)
                self.assertEqual(result['fail2ban'],'failed_rolled_back',result)
                self.assertTrue(resolv.is_symlink(),'Fail2ban failure must retain prepared DNS')
                if hasattr(security,'rollback_dns_checkpoint'):
                    metadata=checkpoint/'state.json'; saved_metadata=metadata.read_text()
                    data=json.loads(saved_metadata); data['states']['ssh.service']=['active','enabled']
                    metadata.write_text(json.dumps(data))
                    self.assertEqual(security.rollback_dns_checkpoint(checkpoint,root)['status'],'failed_unverified')
                    self.assertTrue(resolv.is_symlink(),'Invalid checkpoint must not change DNS')
                    metadata.write_text(saved_metadata)
                    policy=root/security.FILES[-1].lstrip('/'); policy.write_text(security.DOT+'# administrator change\n')
                    self.assertEqual(security.rollback_dns_checkpoint(checkpoint,root)['status'],'failed_unverified')
                    self.assertIn('administrator change',policy.read_text())
                    policy.write_text(security.DOT)
                    self.assertEqual(security.rollback_dns_checkpoint(checkpoint,root)['status'],'failed_rolled_back')
                self.assertFalse(resolv.is_symlink(),'Late failure retained the new strict DNS instead of the initial scheme')
                self.assertEqual(resolv.read_text(),original)
                self.assertEqual(global_policy.read_text(),original_policy)
                self.assertFalse((root/security.FILES[-1].lstrip('/')).exists())
                self.assertFalse(state['active']); self.assertTrue(state['installed'],'No claim of package rollback')

    def test_base_preparation_precedes_cleanup_and_reboot_notice_follows_report(self):
        main=function('main')
        self.assertLess(main.index('preflight_base_os'),main.index('prepare_base_os'))
        self.assertLess(main.index('prepare_base_os'),main.index('cleanup_adguard'))
        self.assertLess(main.index('prepare_system_dns'),main.index('cleanup_adguard'))
        self.assertLess(main.index('show_results'),main.index('finish_initial_reboot'))
        preparation=function('prepare_base_os')
        self.assertIn('dist-upgrade',preparation)
        self.assertNotIn('--no-remove',function('apt_system'))
        self.assertIn('--force-confold',function('apt_system'))
        self.assertIn('DPkg::Lock::Timeout',function('apt_system'))

    def test_preparation_errors_preserve_deployment_and_initial_reboot_is_manual(self):
        names=('confirm_destructive_reinstall','validate_domains','select_security','select_vision','select_amneziawg',
               'select_adguard','select_client','preflight_base_os','preflight_panel_release','make_port','preflight_amneziawg',
               'select_xhttp_cdn','preflight_xhttp_cdn','preflight_cover_sites','preflight_integrated_features','setup_swap','prepare_base_os','prepare_system_dns')
        base='\n'.join(n+'() { echo '+n+'; };' for n in names)
        base+='\nINSTALL_AGH=n; msg_err() { echo "$*" >&2; }; msg_warn() { :; }; cleanup_adguard() { echo CLEANUP; exit 19; };\n'
        for failure in ('preflight_base_os','select_xhttp_cdn','preflight_xhttp_cdn','preflight_cover_sites','preflight_integrated_features','prepare_base_os','prepare_system_dns'):
            result=subprocess.run(['bash','-eu','-c',base+function('main')+'\n'+failure+'() { return 1; }; main'],capture_output=True,text=True)
            self.assertEqual(result.returncode,1,result.stderr)
            self.assertNotIn('CLEANUP',result.stdout)
        swap_failure=subprocess.run(['bash','-eu','-c',base+function('main')+'\nsetup_swap() { return 1; }; main'],capture_output=True,text=True)
        self.assertEqual(swap_failure.returncode,19,swap_failure.stderr)
        self.assertIn('CLEANUP',swap_failure.stdout)
        with tempfile.TemporaryDirectory() as directory:
            flag=Path(directory)/'reboot-required'; log=Path(directory)/'calls'
            # Lists-lock errors retry; an ordinary update error fails once.
            apt_mocks='apt-get() { echo "$*" >> "$CALLS"; if [[ ! -f "$STATE" ]]; then touch "$STATE"; echo "$APT_ERROR" >&2; return 100; fi; }; sleep() { :; };\n'
            for message,retries in (('Could not get lock /var/lib/apt/lists/lock',2),('Failed to fetch repository',1)):
                state=Path(directory)/'lock'; state.unlink(missing_ok=True); log.unlink(missing_ok=True)
                result=subprocess.run(['bash','-eu','-c',apt_mocks+function('apt_system')+'\napt_system -o APT::Update::Error-Mode=any update'],env={**os.environ,'CALLS':str(log),'STATE':str(state),'APT_ERROR':message},capture_output=True,text=True)
                self.assertEqual(result.returncode,0 if retries==2 else 100,result.stderr)
                self.assertEqual(len(log.read_text().splitlines()),retries)
            fn=function('finish_initial_reboot').replace('/var/run/reboot-required',str(flag))
            mocks='msg_warn() { echo "$*"; }; msg_err() { echo "$*" >&2; }; shutdown() { echo "$*" >> "$CALLS"; };\n'
            for required,code in ((False,0),(True,1),(True,0)):
                flag.unlink(missing_ok=True); log.unlink(missing_ok=True)
                if required: flag.touch()
                result=subprocess.run(['bash','-eu','-c',mocks+fn+f'\necho REPORT; finish_initial_reboot {code}'],env={**os.environ,'CALLS':str(log)},capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertFalse(log.exists(), 'Initial installation must never schedule reboot')
                self.assertEqual('sudo reboot' in result.stdout, required)
                if required:
                    self.assertLess(result.stdout.index('REPORT'),result.stdout.index('sudo reboot'))
                    self.assertEqual('Post-reboot acceptance is pending' in result.stdout, code==0)

    def test_unrelated_security_configuration_does_not_block_core_preparation(self):
        from test_personal_backup import relocated
        cases = ('jail', 'jail-conf', 'disabled-apt', 'compatible', 'declined')
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                root = Path(directory); (root/'etc').mkdir()
                (root/'etc/os-release').write_text('ID=ubuntu\nVERSION_ID="24.04"\n')
                resolv = root/'etc/resolv.conf'
                resolv.symlink_to('/run/systemd/resolve/stub-resolv.conf')
                if case=='declined':
                    mask = root/'etc/systemd/system/apt-daily.timer'
                    mask.parent.mkdir(parents=True)
                    mask.symlink_to('/dev/null')
                if case in ('jail','jail-conf'):
                    jail=root/('etc/fail2ban/jail.local' if case=='jail' else 'etc/fail2ban/jail.d/provider.conf'); jail.parent.mkdir(parents=True)
                    jail.write_text('[sshd]\nmaxretry=2\n')
                stage=root/'stage'; stage.mkdir()
                source=(ROOT/'assets/security/managed.py').read_text()
                # Execute the real helper CLI against private files and read-only
                # command fixtures. No installer/global paths are executed.
                override = "shutil.which = lambda tool: tool\ndef command(*args, **kwargs):\n    if args[0]=='/usr/sbin/sshd': return 'port 22'\n    if args[0]=='journalctl': return 'SSH journal'\n    if args[:2]==('systemctl','is-active'): return %r if args[-1]=='systemd-resolved.service' else 'inactive'\n    if args[:2]==('systemctl','is-enabled'): return 'enabled'\n    return ''\n" % 'active'
                if case=='disabled-apt': override=override.replace("    return ''\n","    if args[0]=='apt-config': return 'APT::Periodic::Enable \"0\";'\n    return ''\n")
                prefix, cli=source.split("if __name__ == '__main__':",1)
                (root/'helper.py').write_text(prefix.replace("root=Path('/')", 'root=Path('+repr(str(root))+')')+override+"if __name__ == '__main__':"+cli)
                names=('confirm_destructive_reinstall','validate_domains','select_vision','select_amneziawg','select_xhttp_cdn','preflight_xhttp_cdn','preflight_cover_sites','select_adguard','select_client',
                       'preflight_panel_release','make_port','preflight_amneziawg','preflight_vision_artifacts','preflight_base_os','setup_swap','prepare_base_os','prepare_system_dns','finish_initial_reboot','write_managed_state')
                stubs='\n'.join(name+'() { :; }' for name in names)
                stubs+='\nselect_security() { INSTALL_SECURITY='+('n' if case=='declined' else 'y')+'; }; msg_err() { echo "$*" >&2; }; msg_warn() { :; };\n'
                stubs+='curl() { cp "$FIXTURE_HELPER" "${@: -1}"; }; cleanup_adguard() { echo CLEANUP; exit 19; }; clean_previous_install() { echo DESTRUCTION; };\n'
                script=stubs+function('preflight_integrated_features')+'\n'+function('main')+'\nINSTALL_VISION=n; INSTALL_AGH=n; CREATE_CLIENT=n; main'
                env={**os.environ,'PANEL_STAGE':str(stage),'GITHUB_RAW':'https://fixture.invalid','FIXTURE_HELPER':str(root/'helper.py')}
                before={str(p.relative_to(root)):os.readlink(p) if p.is_symlink() else p.read_bytes() for p in (root/'etc').rglob('*') if p.is_file() or p.is_symlink()}
                result=subprocess.run(['bash','-eu','-c',script],env=env,capture_output=True,text=True)
                after={str(p.relative_to(root)):os.readlink(p) if p.is_symlink() else p.read_bytes() for p in (root/'etc').rglob('*') if p.is_file() or p.is_symlink()}
                self.assertEqual(before,after)
                self.assertEqual(result.returncode,19,result.stderr)
                self.assertIn('CLEANUP',result.stdout)

    def test_selected_security_overrides_disabled_periodic_apt(self):
        security=helper('security')
        self.assertIn('APT::Periodic::Enable "1";',security.apt_config('ubuntu'))
        for key in ('Enable','Update-Package-Lists','Unattended-Upgrade'):
            with self.subTest(key=key):
                self.assertEqual(security.apt_origins('APT::Periodic::'+key+' "0";'),set())
        # Managed-file text need not match one canonical serialization. Effective
        # origin preservation is checked by verify_apt(), not a text preflight.
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); (root/'etc').mkdir()
            (root/'etc/os-release').write_text('ID=ubuntu\nVERSION_ID="24.04"\n')
            (root/'etc/resolv.conf').symlink_to('/run/systemd/resolve/stub-resolv.conf')
            owned=root/security.FILES[1].lstrip('/'); owned.parent.mkdir(parents=True)
            owned.write_text(security.apt_config('ubuntu')+'Unattended-Upgrade::Origins-Pattern { "origin=Provider,label=Provider-Security"; };\n')
            actual_stat=Path.stat
            def stat(path,*args,**kwargs):
                value=actual_stat(path,*args,**kwargs)
                if path==owned:
                    fields=list(value); fields[4]=0; return os.stat_result(fields)
                return value
            def command(*args,**kwargs):
                if args[0]=='/usr/sbin/sshd': return 'port 22'
                if args[0]=='journalctl': return 'SSH journal'
                if args[0]=='apt-config': return 'APT::Periodic::Enable "0";'
                if args[:2]==('systemctl','is-active'): return 'active' if args[-1]=='systemd-resolved.service' else 'inactive'
                if args[:2]==('systemctl','is-enabled'): return 'enabled'
                return ''
            with patch.object(Path,'stat',stat), patch.object(security.shutil,'which',side_effect=lambda name:name), patch.object(security,'command',side_effect=command):
                self.assertEqual(security.preflight(root),'ubuntu')
                self.assertIn('origin=Provider',owned.read_text())
                current=security.apt_config('ubuntu')
                previous=current.replace('Automatic-Reboot "true";\nUnattended-Upgrade::Automatic-Reboot-WithUsers "true";\nUnattended-Upgrade::Automatic-Reboot-Time "04:38";', 'Automatic-Reboot "false";')
                legacy=previous.replace('// Add the required distro security origin; retain administrator/distro origins.',
                    '// Reset effective origins in this final managed drop-in; preserve administrator files.\n#clear Unattended-Upgrade::Allowed-Origins;\n#clear Unattended-Upgrade::Origins-Pattern;')
                for canonical in (current,previous,legacy,current.replace('APT::Periodic::Enable "1";\n','')):
                    owned.write_text(canonical); security.preflight(root)
        self.assertEqual(security.apt_origins(''),set())
        self.assertEqual(security.apt_origins('Unattended-Upgrade::Origins-Pattern:: "origin=Provider,label=Provider-Security";'),{('Origins-Pattern','origin=Provider,label=Provider-Security')})

    def test_main_stops_after_mandatory_setup_failure(self):
        names=('confirm_destructive_reinstall','validate_domains','select_security','select_vision','select_amneziawg',
               'select_adguard','select_client','preflight_base_os','preflight_panel_release','make_port','preflight_amneziawg',
               'select_xhttp_cdn','preflight_xhttp_cdn','preflight_cover_sites','preflight_integrated_features','setup_swap','prepare_base_os','prepare_system_dns','cleanup_adguard','clean_previous_install',
               'install_packages','setup_firewall','get_server_ip','setup_acme_http','get_ssl_certs','install_panel',
               'configure_nginx','configure_xui_db','install_clash_sub','install_fake_site','install_diagnostics','tune_system',
               'install_backup_tool','setup_certificate_renewal','check_installation','show_results','finish_initial_reboot','write_managed_state')
        stubs='\n'.join(n+'() { echo '+n+'; };' for n in names)
        stubs+='\nmsg_err() { echo "$*" >&2; }; msg_warn() { :; }; systemctl() { :; }; x-ui() { :; };\n'
        for failed in ('clean_previous_install','get_server_ip','configure_nginx','install_clash_sub','install_fake_site','install_diagnostics','install_backup_tool'):
            with self.subTest(stage=failed):
                script=stubs+function('main')+'\n'+failed+'() { echo FAILURE; return 73; }; main'
                result=subprocess.run(['bash','-u','-c',script],env={**os.environ,'INSTALL_SECURITY':'n','INSTALL_VISION':'n','INSTALL_AWG':'n','INSTALL_AGH':'n','CREATE_CLIENT':'n'},capture_output=True,text=True)
                self.assertNotEqual(result.returncode,0,result.stdout)
                self.assertNotIn('show_results',result.stdout)
                self.assertIn('exit 73',result.stderr)

    def test_required_download_failure_does_not_report_success(self):
        for name in ('install_clash_sub','install_diagnostics'):
            with self.subTest(stage=name), tempfile.TemporaryDirectory() as directory:
                script=function(name)
                for path in ('/var/www','/usr/local/lib','/etc/systemd/system'):
                    script=script.replace(path,directory+path)
                (Path(directory)/'etc/systemd/system').mkdir(parents=True)
                mocks='curl() { echo download-failed >&2; return 73; }; msg_ok() { echo SUCCESS; }; msg_err() { echo "$*" >&2; }; sed() { :; }; dd() { :; }; chown() { :; }; chmod() { :; }; id() { return 0; }; setcap() { :; }; systemctl() { :; };\n'
                result=subprocess.run(['bash','-u','-c',mocks+script+'\n'+name],env={**os.environ,'GITHUB_RAW':'https://fixture.invalid','PANEL_STAGE':directory,'diag_path':'/diagnostics/','domain':'panel.example','IP4':'203.0.113.7','mtr_backend_port':'10005','panel_path':'panel'},capture_output=True,text=True)
                self.assertNotEqual(result.returncode,0,result.stdout)
                self.assertNotIn('SUCCESS',result.stdout)

    def test_runtime_security_repeats_preflight_before_any_mutation(self):
        security=helper('security')
        with patch.object(security,'preflight',side_effect=ValueError('State changed')), patch.object(security,'command') as command, patch.object(security,'Transaction') as transaction:
            result=security.configure()
            self.assertEqual(result['apt'],'failed_rolled_back',result)
            self.assertEqual(result['fail2ban'],'failed_rolled_back',result)
            self.assertTrue(all('State changed' in warning for warning in result['warnings']))
            command.assert_called_once_with('/usr/sbin/sshd','-t'); transaction.assert_not_called()

    def test_apt_dropin_preserves_effective_admin_and_distro_origins(self):
        security=helper('security')
        defaults={
            'ubuntu24': ('ubuntu','Unattended-Upgrade::Allowed-Origins { "${distro_id}:${distro_codename}"; "${distro_id}:${distro_codename}-security"; "${distro_id}ESMApps:${distro_codename}-apps-security"; "${distro_id}ESM:${distro_codename}-infra-security"; };'),
            'ubuntu26': ('ubuntu','Unattended-Upgrade::Allowed-Origins { "${distro_id}:${distro_codename}"; "${distro_id}:${distro_codename}-security"; "${distro_id}ESMApps:${distro_codename}-apps-security"; "${distro_id}ESM:${distro_codename}-infra-security"; };'),
            'empty': ('ubuntu',''),
            'debian13': ('debian','Unattended-Upgrade::Origins-Pattern { "origin=Debian,codename=${distro_codename},label=Debian"; "origin=Debian,codename=${distro_codename},label=Debian-Security"; "origin=Debian,codename=${distro_codename}-security,label=Debian-Security"; };')}
        for label,(os_id,stock) in defaults.items():
            with self.subTest(distro=label), tempfile.TemporaryDirectory() as directory:
                root=Path(directory); parts=root/'parts'; parts.mkdir()
                bootstrap=root/'apt.conf'; bootstrap.write_text(f'Dir::Etc::parts "{parts}"; Dir::Etc::main "{root}/absent";')
                admin=parts/'50unattended-upgrades'; admin.write_text(stock+'\nAPT::Periodic::Enable "0";\nAPT::Periodic::Update-Package-Lists "0";\nAPT::Periodic::Unattended-Upgrade "0";\nUnattended-Upgrade::Origins-Pattern { "origin=Provider,label=Provider-Security"; };\n')
                dump=lambda: subprocess.check_output(['apt-config','dump'],env={**os.environ,'APT_CONFIG':str(bootstrap)},text=True)
                before=dump(); self.assertIn('origin=Provider,label=Provider-Security',before); owned=parts/'99zz-3x-ui-auto-nginx'; owned.write_text(security.apt_config(os_id)); after=dump()
                for line in before.splitlines():
                    if 'Unattended-Upgrade::' in line and ':: "' in line:
                        self.assertIn(line,after,'Existing effective origin removed')
                self.assertIn('origin=Provider,label=Provider-Security',after)
                self.assertIn('Unattended-Upgrade::Automatic-Reboot "true";',after)
                for key in ('Enable','Update-Package-Lists','Unattended-Upgrade'):
                    self.assertIn('APT::Periodic::'+key+' "1";',after)
                owned.write_text(security.apt_config(os_id)); self.assertEqual(dump(),after)
                owned.unlink(); self.assertEqual(dump(),before)

    def test_service_dns_fixture_retries_tcp_udp_port_collision(self):
        import socket
        import test_real_services as services
        blocker=socket.socket(); blocker.bind(('127.0.0.1',0)); blocker.listen()
        self.addCleanup(blocker.close)
        constructor=services.socketserver.ThreadingUDPServer; addresses=[]
        def udp(address,handler):
            chosen=blocker.getsockname() if not addresses else address
            result=constructor(chosen,handler); addresses.append(result.server_address)
            return result
        instance=services.RealServices('test_real_project_deploy_hook_and_nginx_reload')
        instance.agh=Path('/bin/true')
        check_output=services.subprocess.check_output
        def output(args,**kwargs):
            return b'admin:fixture-hash' if args[0]=='htpasswd' else check_output(args,**kwargs)
        try:
            with patch.object(services.socketserver,'ThreadingUDPServer',side_effect=udp), patch.object(services.subprocess,'check_output',side_effect=output), patch.object(instance,'shell'):
                instance.setUp()
            self.assertGreater(len(addresses),1)
            self.assertNotEqual(instance.dns.server_address,blocker.getsockname())
        finally:
            instance.doCleanups()

    def test_fresh_fixture_keeps_production_agh_health_dns_local(self):
        import ast, base64, re, socket, struct
        source = (ROOT/'tests/fresh/fixtures.py').read_text()
        functions = [node for node in ast.parse(source).body
                     if isinstance(node, ast.FunctionDef) and node.name in ('reply', 'answer', 'doh_answer')]
        namespace = {'socket': socket, 'struct': struct}
        exec(compile(ast.Module(body=functions, type_ignores=[]), 'fresh-dns', 'exec'), namespace)
        # Use the production external diagnostic question, not a test-only hostname.
        managed = (ROOT/'assets/adguard/managed.sh').read_text()
        encoded = re.search(r'local query=([A-Za-z0-9_-]+)', managed)[1]
        question = base64.urlsafe_b64decode(encoded+'='*(-len(encoded)%4))
        with patch.object(socket, 'getaddrinfo', side_effect=AssertionError('Public DNS used for managed health')):
            answer = namespace['answer'](question)
        self.assertEqual(answer[:2], question[:2])
        self.assertEqual(struct.unpack('!HHH', answer[2:8]), (0x8180, 1, 1))
        self.assertTrue(answer.endswith(socket.inet_aton('203.0.113.7')))
        with tempfile.TemporaryDirectory() as directory:
            namespace['ROOT'] = Path(directory)
            with patch.object(socket, 'getaddrinfo', side_effect=AssertionError('Public DNS used for AGH outage')):
                self.assertEqual(namespace['doh_answer'](question), answer)
                (Path(directory)/'agh-dns-outage').touch()
                failed = namespace['doh_answer'](question)
                self.assertEqual(failed[:2], question[:2])
                self.assertEqual(struct.unpack('!HHH', failed[2:8]), (0x8182, 1, 0))

        # Package/release hosts still need the real runner resolver.
        download = question[:12]+b'\x06github\x03com\0'+struct.pack('!HH', 1, 1)
        with patch.object(socket, 'getaddrinfo', return_value=[
                (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('198.51.100.10', 443))]) as resolver:
            answer = namespace['answer'](download)
        resolver.assert_called_once_with('github.com', 443, socket.AF_INET, socket.SOCK_STREAM)
        self.assertTrue(answer.endswith(socket.inet_aton('198.51.100.10')))

    def test_concise_installer_question_sequence(self):
        names=('validate_domains','select_security','select_additional_connections','select_adguard','select_client')
        helpers=('ui_note','select_ws_grpc','select_vision','select_amneziawg','select_xhttp_cdn')
        script='domain=; reality_domain=; msg_err() { echo "$*" >&2; }; msg_inf() { echo "$*"; };\n'+function('valid_hostname')+'\n'
        script+='\n'.join(function(name) for name in helpers+names)+'\n'+'; '.join(names)
        result=subprocess.run(['bash','-eu','-c',script],input='panel.example.com\nreality.example.com\ny\ny\nn\ny\nvision.example.com\nn\nn\nn\ny\n',text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(result.stdout.startswith(
            'Enter the domain for your 3X-UI panel:\n> Enter the domain for VLESS REALITY:\n> Enhance VPS security?\n[Y/n]: '))
        self.assertEqual(' '.join(result.stdout.split()),
            'Enter the domain for your 3X-UI panel: > Enter the domain for VLESS REALITY: > Enhance VPS security? [Y/n]: '
            'By default, VLESS Reality, VLESS XHTTP and Hysteria2 will be installed and configured. '
            'Additional connections: VLESS WebSocket, Trojan gRPC, VLESS TCP/TLS (XTLS Vision), AmneziaWG, XHTTP for CDN. '
            'Set up additional connections? '
            'Warning: all optional connections listed above may not work everywhere, it depends on your country and provider. Use at your own risk. If unsure, answer N. [y/N]: '
            'Set up the outdated VLESS WebSocket and Trojan gRPC connections? [y/N]: '
            'Set up an additional VLESS TCP/TLS (XTLS Vision) connection? (requires a separate domain) [y/N]: '
            'Enter the domain for VLESS TLS Vision: (must differ from the panel and REALITY domains) > '
            'Set up an additional AmneziaWG connection? [y/N]: Add an additional CDN-compatible XHTTP connection? [y/N]: '
            'Install and configure AdGuard Home? [y/N]: Create a client in 3X-UI and display a subscription link after installation? [Y/n]:')

    def test_prompt_defaults_decline_and_eof(self):
        for name, variable, default in (('select_security', 'INSTALL_SECURITY', 'y'),
                                         ('select_client', 'CREATE_CLIENT', 'y'),
                                         ('select_vision', 'INSTALL_VISION', 'n'),
                                         ('select_amneziawg', 'INSTALL_AWG', 'n'),
                                         ('select_adguard', 'INSTALL_AGH', 'n')):
            for answer, expected in (('\n', default), ('n\n', 'n'), ('N\n', 'n'), ('', 'n')):
                result = subprocess.run(['bash', '-eu', '-c', function(name) + f'; {name}; echo RESULT=${variable}'],
                                        input=answer, text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('RESULT=' + expected, result.stdout)
                if variable=='INSTALL_VISION' and expected=='n':
                    self.assertNotIn('Enter the domain for VLESS Vision',result.stdout)

    def test_adguard_dot_prompt_defaults_and_order(self):
        main = function('main')
        first, last = main.index('    select_adguard'), main.index('    select_client')
        sequence = main[first:main.index('\n', last)]
        source = 'source "$1"\nuname() { echo x86_64; }\nINSTALL_AGH_DOT=n\n' + sequence
        source += '\nprintf "\\nRESULT:%s:%s\\n" "$INSTALL_AGH_DOT" "$CREATE_CLIENT"'
        prompt = 'Enable DNS-over-TLS (DoT) for your devices?'
        client = 'Create a client in 3X-UI'
        for answers, expected, count in (
            ('n\ny\n', 'n:y', 0), ('y\n', 'n:n', 1), ('y\n\ny\n', 'n:y', 1),
            ('y\nn\ny\n', 'n:y', 1), ('y\nN\ny\n', 'n:y', 1), ('y\ny\nn\n', 'y:n', 1),
            ('y\nbad\nY\nn\n', 'y:n', 2),
        ):
            with self.subTest(answers=answers):
                result = subprocess.run(['bash', '-eu', '-c', source, 'fixture', str(ROOT/'x-ui-latest.sh')],
                                        input=answers, text=True, capture_output=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('RESULT:'+expected, result.stdout)
                self.assertEqual(result.stdout.count(prompt), count, result.stdout)
                if count:
                    plain = ' '.join(result.stdout.split())
                    self.assertLess(plain.index(prompt), plain.index('It opens port 853'))
                    self.assertEqual(result.stdout.count('answer N.\n[y/N]: '), count)
                    self.assertLess(result.stdout.rindex('\n[y/N]: '), result.stdout.index(client))
                self.assertEqual('Please enter y or n.' in result.stdout, count == 2)

    def test_all_choices_and_preflights_before_destruction(self):
        text = function('main')
        for name in ('select_security', 'select_additional_connections', 'select_client', 'select_adguard', 'preflight_integrated_features'):
            self.assertLess(text.index(name), text.index('cleanup_adguard'))
        self.assertLess(text.index('install_vision'), text.index('install_security'))
        self.assertLess(text.index('install_adguard'), text.index('install_security'))
        self.assertLess(text.index('install_security'), text.index('install_initial_client'))

    def test_ssh_ports_and_password_warning(self):
        security = helper('security')
        self.assertEqual(security.ssh_ports('port 2222\nport 2200\n'), [2200, 2222])
        self.assertEqual(security.ssh_ports('port 22\n', '[::]:2222 (Stream) 0.0.0.0:2200 (Stream)'), [2200, 2222])
        for bad in ('', 'port 0', 'port 99999'):
            with self.assertRaises(ValueError): security.ssh_ports(bad)
        for policy in ('passwordauthentication yes\nauthenticationmethods any',
                       'passwordauthentication no\nkbdinteractiveauthentication yes\nauthenticationmethods publickey,keyboard-interactive:pam'):
            self.assertTrue(security.password_warning(policy))
        self.assertFalse(security.password_warning('passwordauthentication yes\nauthenticationmethods publickey'))

    def test_dns_works_if_only_one_name_is_blocked(self):
        security=helper('security')
        for broken in ('cloudflare.com','debian.org','all'):
            def command(*args):
                if args[0]=='busctl': return 's "yes"'
                if args[1]=='--json=short':
                    return json.dumps([{'Server':name,'Type':'system'} for name in security.DOT_SERVERS])
                if args[0]=='getent' or args[1]=='query':
                    if broken=='all' or args[-1]==broken: raise ValueError('DNS failed')
                return 'ok'
            with self.subTest(broken=broken), patch.object(security,'command',side_effect=command):
                if broken=='all':
                    with self.assertRaises(ValueError): security.verify_dns()
                else:
                    security.verify_dns()

    def test_ssh_socket_does_not_claim_other_systemd_listeners(self):
        security=helper('security')
        def command(*args,**kwargs):
            if args[0]=='/usr/sbin/sshd': return 'port 22'
            if args[1]=='is-active': return 'active' if args[2]=='ssh.socket' else 'inactive'
            if args[1]=='show': return '[::]:2222 (Stream) 0.0.0.0:2200 (Stream)' if args[-2]=='Listen' else '0'
            return ('LISTEN 0 128 [::]:2222 *:* pid=1,fd=1\n'
                    'LISTEN 0 128 0.0.0.0:2200 *:* pid=1,fd=2\n'
                    'LISTEN 0 128 127.0.0.1:9000 *:* pid=1,fd=3\n')
        with patch.object(security,'command',side_effect=command), patch.dict(os.environ,{'SSH_CONNECTION':''}):
            self.assertEqual(security.ufw_ssh_ports(Path('/')), [2200,2222])

    def test_dns_routes_preserve_interface_policy_and_warn(self):
        security = helper('security')
        dns=json.dumps([{'Server': address, 'Type': 'system'} for address in (
            '1.1.1.1#one.one.one.one','1.0.0.1#one.one.one.one','8.8.8.8#dns.google','8.8.4.4#dns.google')]
            + [{'Server': '10.0.0.1', 'Type': 'link', 'Interface': 'eth0', 'InterfaceIndex': 2}])
        for domains in ('Link 2 (eth0): tech0.ru', 'Link 3 (vpn): ~corp.example', 'Link 3 (vpn): ~.'):
            with self.subTest(domains=domains):
                calls=[]
                def command(*args,**kwargs):
                    calls.append(args)
                    if args==('resolvectl','--json=short','show-server-state'): return dns
                    if args==('resolvectl','domain'): return domains
                    if args==('resolvectl','status'): return 'DefaultRoute setting: yes'
                    if args[0]=='busctl': return 's "yes"'
                    return ''
                with patch.object(security,'command',side_effect=command):
                    security.verify_dns()
                self.assertIn(('resolvectl','query','--cache=no','debian.org'),calls)
                self.assertIn(('getent','ahosts','debian.org'),calls)
                self.assertFalse(any(a[0]=='resolvectl' and a[1] in ('revert','default-route') or
                                     a[0]=='resolvectl' and a[1] in ('dns','domain') and len(a)>2 for a in calls))

    def test_optional_dns_failure_continues_core_only_after_verified_rollback(self):
        names=('confirm_destructive_reinstall','validate_domains','select_security','select_vision','select_amneziawg',
               'select_adguard','select_client','preflight_base_os','preflight_panel_release','make_port','preflight_amneziawg',
               'select_xhttp_cdn','preflight_xhttp_cdn','preflight_cover_sites','preflight_integrated_features','setup_swap','prepare_base_os','verify_base_os','cleanup_adguard','clean_previous_install',
               'install_packages','setup_firewall','get_server_ip','setup_acme_http','get_ssl_certs','install_panel',
               'configure_nginx','configure_xui_db','install_clash_sub','install_fake_site','install_diagnostics','tune_system',
               'install_backup_tool','setup_certificate_renewal','check_installation','finish_initial_reboot','write_managed_state')
        stubs='\n'.join(n+'() { echo '+n+'; };' for n in names)
        stubs+=r'''
msg_err() { echo "$*" >&2; }; msg_warn() { echo "$*" >&2; }; systemctl() { :; }; x-ui() { :; }
python3() {
    if [[ "$*" == *--prepare-dns* ]]; then
        printf '{"status":"%s","warnings":["controlled DoT unavailable"]}' "$DNS_CASE"; [[ "$DNS_CASE" == configured ]]; return $?
    fi
    if [[ "$1" != -c ]]; then echo SECURITY_COMPONENTS_REACHED >&2; printf '{"status":"%s","apt":"%s","fail2ban":"%s","warnings":[]}' "$COMPONENT_STATUS" "$APT_CASE" "$F2BAN_CASE"; [[ "$COMPONENT_STATUS" == configured ]]; return $?; fi
    command python3 "$@"
}
show_results() { echo "FINAL:$DOT_RESULT:$F2BAN_RESULT:$APT_RESULT:$config_username:$config_password"; echo "FINALIZED=$DNS_FINALIZED"; }
'''
        script=stubs+function('prepare_system_dns')+'\n'+function('install_security')+'\n'+function('main')+'\nmain'
        for status,apt,f2ban in (('configured','configured','configured'),('configured','configured','preserved'),
                                  ('configured','failed_rolled_back','preserved'),('failed_rolled_back','configured','preserved'),
                                  ('failed_rolled_back','configured','configured'),
                                  ('failed_unverified','configured','configured'),('configured','configured','failed_rolled_back'),
                                  ('configured','failed_rolled_back','configured')):
            with self.subTest(dot=status,apt=apt,fail2ban=f2ban):
                result=subprocess.run(['bash','-u','-c',script],capture_output=True,text=True,timeout=10,
                    env={**os.environ,'DNS_CASE':status,'APT_CASE':apt,'F2BAN_CASE':f2ban,
                         'COMPONENT_STATUS':'configured' if apt=='configured' and f2ban in ('configured','preserved') else 'partial',
                         'INSTALL_SECURITY':'y','INSTALL_VISION':'n',
                         'INSTALL_AWG':'n','INSTALL_AGH':'n','CREATE_CLIENT':'n','PANEL_STAGE':'/private-fixture',
                         'config_username':'fixture-user','config_password':'fixture-password'})
                self.assertEqual(result.returncode,0 if status==apt=='configured' and f2ban in ('configured','preserved') else 1,result.stderr)
                if status!='failed_unverified':
                    self.assertIn('install_panel',result.stdout)
                    self.assertIn('SECURITY_COMPONENTS_REACHED',result.stderr)
                    self.assertIn(f'FINAL:{status}:{f2ban}:{apt}:fixture-user:fixture-password',result.stdout)
                    self.assertIn('FINALIZED=y',result.stdout)
                else:
                    self.assertNotIn('cleanup_adguard',result.stdout)
                    self.assertNotIn('FINAL:',result.stdout)

    def test_security_refuses_unsupported_service_enable_state_without_mutation(self):
        security=helper('security')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); (root/'etc').mkdir()
            (root/'etc/os-release').write_text('ID=ubuntu\nVERSION_ID="26.04"\n')
            resolv=root/'etc/resolv.conf'; resolv.symlink_to('/run/systemd/resolve/stub-resolv.conf')
            for unit, state in (('apt-daily.timer', 'enabled-runtime'), ('fail2ban.service', 'masked')):
                with self.subTest(unit=unit, state=state):
                    with patch.object(security,'command',return_value=state) as command:
                        with self.assertRaises(ValueError) as error:
                            security.preflight(root, files=(), services=(unit,))
                        self.assertIn(unit, str(error.exception))
                        command.assert_called_once_with('systemctl', 'is-enabled', unit, check=False)
                    self.assertEqual(os.readlink(resolv),'/run/systemd/resolve/stub-resolv.conf')

    def test_security_snapshot_restores_symlink_file_and_service_states(self):
        security = helper('security')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); (root / 'etc').mkdir()
            resolv = root / 'etc/resolv.conf'; resolv.symlink_to('/run/systemd/resolve/resolv.conf')
            path = root / security.FILES[0].lstrip('/'); path.parent.mkdir(parents=True); path.write_text(security.MARKER + 'original')
            def command(*args, **kwargs):
                if args[1] == 'is-active': return 'active'
                if args[1] == 'is-enabled': return 'enabled'
                return ''
            with patch.object(security, 'command', side_effect=command):
                txn = security.Transaction(root)
                self.addCleanup(txn.temp.cleanup)
                txn.write(security.FILES[0], security.MARKER + 'new')
                txn.write(security.FILES[4], security.DOT)
                resolv.unlink(); resolv.symlink_to('/run/systemd/resolve/stub-resolv.conf')
                txn.rollback()
                self.assertEqual(path.read_text(), security.MARKER + 'original')
                self.assertEqual(os.readlink(resolv), '/run/systemd/resolve/resolv.conf')
                self.assertFalse((root / security.FILES[4].lstrip('/')).exists())

    def test_security_update_origins_and_local_timer_contract(self):
        security = helper('security')
        self.assertIn('archive=${distro_codename}-security', security.apt_config('ubuntu'))
        self.assertIn('label=Debian-Security,codename=${distro_codename}-security', security.apt_config('debian'))
        self.assertIn('Automatic-Reboot "true"', security.apt_config('ubuntu'))
        self.assertIn('OnCalendar=*-*-* 02:30:00', security.timer('02'))
        self.assertNotIn('UTC', security.timer('02'))

    def test_security_waits_for_sshd_jail_after_asynchronous_service_start(self):
        security=helper('security'); attempts=[]; effective='port 22\n'; ssh_checks=[]; invalid=[False]
        dns='Global: 1.1.1.1#one.one.one.one 1.0.0.1#one.one.one.one 8.8.8.8#dns.google 8.8.4.4#dns.google'
        def command(*args,**kwargs):
            if args[0]=='/usr/sbin/sshd':
                ssh_checks.append(args)
                if args[1]=='-t' and invalid[0]: raise ValueError('Invalid SSH configuration')
                return effective+'loglevel VERBOSE\n'
            if args[:2]==('fail2ban-client','status'):
                attempts.append(1)
                if len(attempts)<3: raise ValueError('Socket not ready')
            if args[:2]==('fail2ban-client','get'): return {'maxretry':'5','findtime':'1800','bantime':'3600'}[args[-1]]
            if args[:2]==('fail2ban-client','-d'): return 'port 22'
            if args[0]=='apt-config': return 'APT::Periodic::Enable "1";\nAPT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\nUnattended-Upgrade::Automatic-Reboot "true";\nUnattended-Upgrade::Automatic-Reboot-WithUsers "true";\nUnattended-Upgrade::Automatic-Reboot-Time "04:38";\nUnattended-Upgrade::Origins-Pattern:: "origin=Ubuntu,archive=${distro_codename}-security";'
            if args[:2]==('systemctl','show'): return ('02:50' if args[2]=='apt-daily-upgrade.timer' else '02:30')+':00\nRandomizedDelayUSec=0'
            if args[0]=='busctl': return 's "yes"'
            if args[:2]==('resolvectl','dns'): return dns
            return ''
        with patch.object(security,'command',side_effect=command):
            security.verify_fail2ban([22])
        self.assertEqual(len(attempts),3)
        self.assertIn(('/usr/sbin/sshd','-t'),ssh_checks)
        invalid[0]=True
        with patch.object(security,'command',side_effect=command), self.assertRaisesRegex(ValueError,'Invalid SSH configuration'):
            security.verify_fail2ban([22])

    def test_effective_dot_distinguishes_system_dns_from_link_and_fallback(self):
        security = helper('security')
        expected = ['1.1.1.1#one.one.one.one','1.0.0.1#one.one.one.one',
                    '8.8.8.8#dns.google','8.8.4.4#dns.google']
        system = [{'Server': address, 'Type': 'system'} for address in expected]
        local_link = {'Server': '127.0.0.1', 'Type': 'link', 'Interface': 'eth0', 'InterfaceIndex': 2}
        local_v6 = {'Server': '[::1]:5353', 'Type': 'link', 'Interface': 'vpn', 'InterfaceIndex': 3}
        fallback = {'Server': '9.9.9.9', 'Type': 'fallback'}
        cases = (
            ('normal', system, True),
            ('loopback link', system + [local_link], True),
            ('multiple foreign servers', system + [local_link, local_v6, fallback], True),
            ('extra global loopback', system + [local_link, {'Server': '127.0.0.1', 'Type': 'system'}], False),
            ('extra global server', system + [{'Server': '9.9.9.9', 'Type': 'system'}], False),
            ('wrong TLS name', [{'Server': '1.1.1.1#wrong.example', 'Type': 'system'}] + system[1:], False),
            ('wrong port', [{'Server': '1.1.1.1:53#one.one.one.one', 'Type': 'system'}] + system[1:], False),
            ('missing global', system[1:] + [local_link], False),
            ('link cannot replace global', system[1:] + [dict(local_link, Server=expected[0])], False),
            ('fallback cannot replace global', system[1:] + [dict(fallback, Server=expected[0])], False),
        )
        for name, state, valid in cases:
            with self.subTest(name=name):
                def command(*args, **kwargs):
                    if args[0] == 'busctl': return 's "yes"'
                    if args == ('resolvectl', '--json=short', 'show-server-state'):
                        return json.dumps(state)
                    # Original resolvectl output for the reported VPS, to reproduce
                    # the false rejection by the old global-list comparison.
                    if args == ('resolvectl', 'dns'):
                        return 'Global: ' + ' '.join(expected) + ' 127.0.0.1\nLink 2 (eth0): 127.0.0.1'
                    return ''
                with patch.object(security, 'command', side_effect=command):
                    if valid:
                        security.verify_dns()
                    else:
                        with self.assertRaisesRegex(ValueError, 'Effective TLS names/DNS servers differ'):
                            security.verify_dns()

    def test_vision_domain_stream_and_plaintext_fallback(self):
        vision = helper('vision')
        for bad in ('panel.example/evil', 'bad_name.example', '-bad.example', 'example', 'a..example'):
            with self.assertRaises(ValueError): vision.domain_name(bad)
        text = 'map $ssl_preread_server_name $sni_name {\n    hostnames;\n    panel.example www;\n    reality.example xray;\n}\n'
        rendered = vision.stream_config(text, 'vision.example', 12000)
        self.assertIn('panel.example www;', rendered); self.assertIn('reality.example xray;', rendered)
        self.assertIn('vision.example vision;', rendered)
        with self.assertRaises(ValueError): vision.stream_config(rendered, 'vision.example', 12000)
        fallback = vision.fallback_config('vision.example', 12001)
        self.assertIn('listen 127.0.0.1:12001 proxy_protocol', fallback)
        self.assertNotIn('proxy_pass', fallback); self.assertNotIn('include', fallback)
        row = vision.inbound('vision.example', 12000, 12001, '/cert.pem', '/key.pem')
        self.assertEqual(row['streamSettings']['network'], 'tcp')
        self.assertIs(row['streamSettings'].get('tcpSettings', {}).get('acceptProxyProtocol'), True,
                      'network=tcp requires tcpSettings.acceptProxyProtocol=true')
        self.assertEqual(row['settings']['fallbacks'][0]['dest'], '127.0.0.1:12001')

    def test_wrong_certificate_rejected(self):
        vision = helper('vision')
        with tempfile.TemporaryDirectory() as directory:
            cert, key = (Path(directory) / name for name in ('cert.pem', 'key.pem'))
            subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                            '-subj', '/CN=vision.example', '-addext', 'subjectAltName=DNS:vision.example',
                            '-out', cert, '-keyout', key], check=True, capture_output=True)
            vision.certificate('vision.example', cert, key)
            with self.assertRaises(ValueError): vision.certificate('wrong.example', cert, key)
            with self.assertRaises(OSError): vision.certificate('vision.example', cert, Path(directory) / 'absent')

    def test_vision_acme_exact_legacy_and_hardened_contracts(self):
        vision=helper('vision')
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);site=root/'vision.conf';acme=root/'vision-acme.conf'
            site.write_text(vision.fallback_config('vision.example',14501))
            for ipv6 in (False,True):
                for legacy,rate_limit in ((True,False),(False,False),(False,True)):
                    with self.subTest(ipv6=ipv6,legacy=legacy,rate_limit=rate_limit):
                        text=vision.acme_config('vision.example',ipv6,legacy=legacy,rate_limit=rate_limit)
                        acme.write_text(text)
                        self.assertEqual(vision.nginx_artifact_domain(site,acme),'vision.example')
                        self.assertEqual('server_tokens off;' in text,not legacy)
                        self.assertEqual('^vision\\.example$' in text,not legacy)
            text=vision.acme_config('vision.example',False)
            for text in (text.replace('server_tokens off;','server_tokens on;'),
                         text.replace('^vision\\.example$','^vision.example$'),
                         text.replace('snippets/xui-cover-redirect.conf','snippets/foreign.conf'),
                         vision.acme_config('vision.example',False,rate_limit=False).replace(
                             'https://vision.example','https://$host')):
                acme.write_text(text)
                with self.assertRaises(ValueError):vision.nginx_artifact_domain(site,acme)

    def test_vision_certificate_uses_utc_validity(self):
        import datetime
        vision=helper('vision')
        with tempfile.TemporaryDirectory() as directory:
            cert,key=[Path(directory)/name for name in ('cert','key')]
            subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1',
                '-nodes','-days','1','-subj','/CN=vision.example','-addext','subjectAltName=DNS:vision.example',
                '-out',cert,'-keyout',key],check=True,capture_output=True)
            leaf=vision.x509.load_pem_x509_certificate(cert.read_bytes())
            now=datetime.datetime.now(datetime.timezone.utc)
            class UTCLeaf:
                extensions=leaf.extensions
                not_valid_before_utc=now-datetime.timedelta(minutes=1)
                not_valid_after_utc=now+datetime.timedelta(minutes=1)
                def public_key(self): return leaf.public_key()
                @property
                def not_valid_before(self): raise AssertionError('Deprecated naive certificate property used')
                @property
                def not_valid_after(self): raise AssertionError('Deprecated naive certificate property used')
            value=UTCLeaf()
            with patch.object(vision.x509,'load_pem_x509_certificate',return_value=value):
                vision.certificate('vision.example',cert,key)
                value.not_valid_after_utc=now-datetime.timedelta(seconds=1)
                with self.assertRaisesRegex(ValueError,'validity'): vision.certificate('vision.example',cert,key)
                value.not_valid_after_utc=now+datetime.timedelta(minutes=2)
                value.not_valid_before_utc=now+datetime.timedelta(minutes=1)
                with self.assertRaisesRegex(ValueError,'validity'): vision.certificate('vision.example',cert,key)

    def test_vision_readiness_is_bounded_and_errors_are_private(self):
        vision=helper('vision')
        with patch.object(vision.socket,'create_connection',side_effect=ConnectionRefusedError), \
             patch.object(vision.time,'monotonic',side_effect=[0,0,10]),patch.object(vision.time,'sleep') as sleep:
            with self.assertRaisesRegex(ValueError,'within 10 seconds'): vision.wait_inbound(12000)
            self.assertEqual(sleep.call_count,1)
        private='private-session-cookie https://panel.example/sub/secret'
        for error in (ValueError(private),subprocess.CalledProcessError(35,['curl',private],private,private),
                      subprocess.TimeoutExpired(['curl',private],40,output=private,stderr=private)):
            with self.subTest(error=type(error).__name__):
                message=str(vision.Failure('failed_unverified','restarting Xray',vision.safe_reason(error),
                                          'restoring nginx: '+vision.safe_reason(error)))
                self.assertNotIn(private,message)
                self.assertIn('restarting Xray',message); self.assertIn('rollback failure:',message)

    def test_vision_early_acme_failure_removes_only_new_artifacts(self):
        from test_personal_backup import relocated
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ('etc/nginx/sites-available','etc/nginx/sites-enabled','etc/letsencrypt/renewal-hooks/deploy'):
                (root/path).mkdir(parents=True)
            script = relocated(function('install_vision'),root)
            stubs = 'python3() { [[ $* != *cover-source/managed.py* ]] || return 0; echo \'# render fixture\'; }; ln() { return 1; }; nginx() { :; }; systemctl() { :; }; check_installation() { :; }; msg_warn() { :; }; make_port() { for destination in "$@"; do printf -v "$destination" %s "$((RANDOM+10000))"; done; };\n'
            result = subprocess.run(['bash','-eu','-c',stubs+script+'\nPANEL_STAGE=/stage; vision_domain=vision.example; install_vision || :; echo "$VISION_RESULT"'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stdout.strip(),'failed_rolled_back')
            self.assertFalse((root/'etc/nginx/sites-available/vision-acme.conf').exists())

    def test_vision_unverified_api_rollback_retains_required_certificate(self):
        from test_personal_backup import relocated
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for path in ('etc/nginx/sites-available','etc/nginx/sites-enabled','etc/letsencrypt/renewal-hooks/deploy','etc/letsencrypt/live/vision.example'):
                (root/path).mkdir(parents=True)
            script=relocated(function('install_vision'),root)
            stubs='test_install_nginx() { :; }; nginx() { :; }; systemctl() { :; }; check_installation() { :; }; check_webroot_lineage() { :; }; msg_warn() { :; }; make_port() { for destination in "$@"; do printf -v "$destination" %s "$((RANDOM+10000))"; done; }; render_vision_hook() { echo "#!/bin/bash"; }; chown() { :; }; certbot() { echo CERTIFICATE_DELETED; }; python3() { [[ $* != *cover-source/managed.py* ]] || return 0; if [[ \"$*\" == *--render-acme* ]]; then echo \'# render fixture\'; return 0; fi; echo \'{"status":"failed_unverified"}\'; return 1; };\n'
            result=subprocess.run(['bash','-eu','-c',stubs+script+'\nVISION_OWNED_LINEAGE=vision.example; vision_domain=vision.example; domain=panel.example; panel_path=test; config_username=test; config_password=test; PANEL_STAGE=/stage; AWG_HELPER=/helper; install_vision || :; echo "$VISION_RESULT"'],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertTrue((root/'etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision').exists())
            self.assertTrue((root/'etc/nginx/sites-available/vision-acme.conf').exists())
            self.assertNotIn('CERTIFICATE_DELETED',result.stdout)
            # An interrupted helper may have changed the API but emitted no JSON.
            for name in ('etc/nginx/sites-enabled/vision-acme.conf','etc/nginx/sites-available/vision-acme.conf',
                         'etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision'):
                (root/name).unlink()
            empty=stubs.replace('echo \'{"status":"failed_unverified"}\';',':;')
            result=subprocess.run(['bash','-eu','-c',empty+script+'\nVISION_OWNED_LINEAGE=vision.example; vision_domain=vision.example; domain=panel.example; panel_path=test; config_username=test; config_password=test; PANEL_STAGE=/stage; AWG_HELPER=/helper; install_vision || :; echo "$VISION_RESULT"'],capture_output=True,text=True)
            self.assertEqual(result.stdout.strip(),'failed_unverified',result.stderr)
            self.assertTrue((root/'etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision').exists())
            self.assertNotIn('CERTIFICATE_DELETED',result.stdout)

    def test_vision_fallback_failure_keeps_authenticated_session_for_rollback(self):
        vision=helper('vision'); rows=[]; authenticated=[True]
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); stream,site,enabled=[root/name for name in ('stream','site','enabled')]
            original='map $ssl_preread_server_name $sni_name {\n    hostnames;\n}\n'; stream.write_text(original)
            class Panel:
                def request(self,path,data=None):
                    if not authenticated[0]: raise ValueError('Session invalidated by panel restart')
                    if path.endswith('/inbounds/list'): return {'obj':rows}
                    if path.endswith('/inbounds/add'):
                        rows.append({**data,'id':42}); return {'obj':rows[0]}
                    if path.endswith('/inbounds/del/42'): rows.clear()
                    return {'obj':None}
            def run(*args):
                if args==('systemctl','restart','x-ui'): authenticated[0]=False
                if args[0]=='curl': raise subprocess.CalledProcessError(60,args,output=b'private-response',stderr=b'private-cookie')
            with patch.object(vision,'certificate'),patch.object(vision,'wait_inbound'),patch.object(vision,'run',side_effect=run),self.assertRaises(vision.Failure) as failed:
                vision.configure(Panel(),'vision.example',12000,12001,stream,site,enabled,'/cert','/key')
            self.assertEqual(failed.exception.status,'failed_rolled_back')
            self.assertIn('HTTPS fallback',str(failed.exception))
            self.assertIn('certificate verification',str(failed.exception))
            self.assertNotIn('private-response',str(failed.exception)); self.assertNotIn('private-cookie',str(failed.exception))
            self.assertEqual(rows,[]); self.assertEqual(stream.read_text(),original)

    def test_vision_api_uncertainty_and_failure_respect_artifact_ownership(self):
        vision = helper('vision')
        for changed in (False, True):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory); cert, key = root/'cert.pem', root/'key.pem'
                subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1',
                    '-nodes','-days','1','-subj','/CN=vision.example','-addext','subjectAltName=DNS:vision.example',
                    '-out',cert,'-keyout',key],check=True,capture_output=True)
                stream, site, enabled = [root/name for name in ('stream.conf','site.conf','enabled')]
                original = 'map $ssl_preread_server_name $sni_name {\n    hostnames;\n    panel.example www;\n    reality.example xray;\n}\n'
                stream.write_text(original)
                calls, records = [], []
                class Panel:
                    def request(self,path,data=None):
                        calls.append(path)
                        if path.endswith('/inbounds/list'): return {'obj':records}
                        if path.endswith('/inbounds/add'):
                            records.append({**data,'id':42})
                            if changed: records[0]['settings']['clients']=[{'email':'administrator'}]
                            raise subprocess.TimeoutExpired('curl',25)
                        if path.endswith('/inbounds/del/42'): records.clear()
                        return {'obj':None}
                with patch.object(vision,'run'), self.assertRaises(vision.Failure) as failed:
                    vision.configure(Panel(),'vision.example',12000,12001,stream,site,enabled,cert,key)
                self.assertEqual(failed.exception.status,'failed_unverified' if changed else 'failed_rolled_back')
                self.assertEqual(bool(records),changed)
                self.assertEqual(calls.count('panel/api/inbounds/add'),1)
                self.assertEqual(stream.read_text(),original)
                self.assertFalse(site.exists()); self.assertFalse(enabled.is_symlink())

    def test_vision_reinstall_accepts_owned_files_and_refuses_foreign_files(self):
        from test_personal_backup import relocated
        vision=helper('vision')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); available=root/'etc/nginx/sites-available'; available.mkdir(parents=True)
            enabled=root/'etc/nginx/sites-enabled'; enabled.mkdir()
            site=available/'vision.conf'; valid=vision.fallback_config('vision.example',12001)
            site.write_text(valid); site.chmod(0o644)
            link=enabled/'vision.conf'; link.symlink_to(site)
            # UID/GID fixture only; file modes and symlinks are actually checked.
            stubs='stat() { case "$2" in *%a*) echo "${OWNER:-0}:0:$(/usr/bin/stat -c %a "$3")";; *) echo "${OWNER:-0}:0";; esac; }; msg_err() { echo "$*" >&2; }; msg_warn() { :; };\n'
            script=stubs+relocated(function('preflight_vision_artifacts'),root)+'\npreflight_vision_artifacts'
            env={**os.environ,'PANEL_STAGE':str(ROOT/'assets/vision')}
            # Helper filename follows the staged installer convention.
            stage=root/'stage'; stage.mkdir(); (stage/'managed-vision.py').write_text((ROOT/'assets/vision/managed.py').read_text())
            env['PANEL_STAGE']=str(stage)
            run=lambda: subprocess.run(['bash','-eu','-c',script],env=env,capture_output=True,text=True)
            self.assertEqual(run().returncode,0)
            for bad in (valid.replace(vision.MARKER,'# Administrator config\n'),valid.replace('root /var/www/html;','root /etc;'),valid.replace('set_real_ip_from 127.0.0.1;','set_real_ip_from 0.0.0.0/0;'),valid.replace('try_files $uri $uri/ =404;','proxy_pass http://127.0.0.1:10002;')):
                with self.subTest(content=bad.splitlines()[0]):
                    site.write_text(bad); self.assertNotEqual(run().returncode,0)
                    self.assertEqual(site.read_text(),bad)
            site.write_text(valid); site.chmod(0o666); self.assertNotEqual(run().returncode,0)
            site.chmod(0o644); site.unlink(); site.symlink_to(root/'foreign'); self.assertNotEqual(run().returncode,0)
            site.unlink(); site.write_text(valid); site.chmod(0o644); self.assertEqual(run().returncode,0)
            env['OWNER']='1000'; self.assertNotEqual(run().returncode,0)
            env['OWNER']='0'; self.assertEqual(run().returncode,0)

    def test_vision_runtime_refuses_unapproved_lineage_without_touching_artifacts(self):
        from test_personal_backup import relocated
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            for name in ('etc/nginx/sites-available','etc/nginx/sites-enabled','etc/letsencrypt/live/vision.example','etc/letsencrypt/renewal-hooks/deploy'):
                (root/name).mkdir(parents=True)
            cert=root/'etc/letsencrypt/live/vision.example/fullchain.pem'; cert.write_text('foreign certificate')
            hook=root/'etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision'; hook.write_text('foreign hook')
            script=relocated(function('install_vision'),root)
            stubs='make_port() { for destination in "$@"; do printf -v "$destination" %s "$((RANDOM+10000))"; done; }; python3() { echo "# rendering"; }; ln() { return 1; }; nginx() { :; }; systemctl() { :; }; check_installation() { :; }; msg_warn() { :; }; certbot() { return 1; };\n'
            result=subprocess.run(['bash','-eu','-c',stubs+script+'\nPANEL_STAGE=/stage; vision_domain=vision.example; install_vision'],capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(cert.read_text(),'foreign certificate')
            self.assertTrue(hook.exists(),'Unapproved foreign hook removed on failure')
            self.assertEqual(hook.read_text(),'foreign hook')
            self.assertFalse((root/'etc/nginx/sites-available/vision-acme.conf').exists())

    def test_vision_existing_lineage_requires_complete_project_ownership(self):
        from test_personal_backup import relocated
        vision=helper('vision')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); stage=root/'stage'; stage.mkdir()
            (stage/'managed-vision.py').write_text((ROOT/'assets/vision/managed.py').read_text())
            available=root/'etc/nginx/sites-available'; available.mkdir(parents=True)
            (root/'etc/nginx/sites-enabled').mkdir()
            hook=root/'etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision'; hook.parent.mkdir(parents=True)
            lineage=root/'etc/letsencrypt/live/vision.example'; lineage.mkdir(parents=True)
            (lineage/'fullchain.pem').write_text('administrator certificate')
            stubs='stat() { case "$2" in *%a*) echo "${OWNER:-0}:0:$(/usr/bin/stat -c %a "$3")";; *) echo "${OWNER:-0}:0";; esac; }; msg_err() { echo "$*" >&2; }; msg_warn() { :; };\n'
            functions=relocated('\n'.join(function(name) for name in (
                'render_vision_hook', 'previous_vision_hook_domain', 'preflight_vision_artifacts')),root)
            run=lambda: subprocess.run(['bash','-eu','-c',stubs+functions+'\ncheck_certificate_identity() { :; }; check_webroot_lineage() { :; }; INSTALL_VISION=y; vision_domain=vision.example; preflight_vision_artifacts'],env={**os.environ,'PANEL_STAGE':str(stage)},capture_output=True,text=True)
            for language, message in (
                ('en', 'For Vision domain vision.example, an existing certificate or configuration'),
                ('ru', 'Для домена Vision vision.example на сервере уже есть сертификат или конфигурация'),
            ):
                with self.subTest(language=language):
                    with patch.dict(os.environ, UI_LANG=language):
                        result = run()
                    self.assertNotEqual(result.returncode, 0, 'Foreign existing lineage adopted')
                    self.assertIn(message, result.stderr)
                    self.assertIn('sudo certbot delete --cert-name vision.example --non-interactive', result.stderr)
            hook.write_text(subprocess.check_output(['bash','-c',relocated(function('render_vision_hook'),root)+'\nrender_vision_hook vision.example'],text=True)); hook.chmod(0o755)
            self.assertNotEqual(run().returncode,0,'Incomplete old ownership adopted')
            (available/'vision.conf').write_text(vision.fallback_config('vision.example',12001))
            # The canonical ACME generator is introduced by the ownership fix.
            acme='# Managed by 3x-ui Auto Nginx: Vision\nserver {\n    listen 80;\n    listen [::]:80;\n    server_name vision.example;\n    location ^~ /.well-known/acme-challenge/ { root /var/www/acme; try_files $uri =404; }\n    location / { return 301 https://$host$request_uri; }\n}\n'
            (available/'vision-acme.conf').write_text(acme)
            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            hook.write_text(subprocess.check_output(['bash','-c',relocated(function('render_vision_hook'),root)+'\nrender_vision_hook vision.example legacy'],text=True))
            self.assertEqual(run().returncode,0,'Previous canonical hook must permit a safe reinstall')
            hook.write_text(hook.read_text()+'\n# administrator modification\n')
            self.assertNotEqual(run().returncode,0,'Modified legacy hooks must remain unowned')
            self.assertEqual((lineage/'fullchain.pem').read_text(),'administrator certificate')

    def test_initial_client_random_subscription_and_no_plaintext_success(self):
        client = helper('client')
        ids = {client.random_id() for _ in range(100)}
        self.assertEqual(len(ids), 100)
        for value in ids: self.assertRegex(value, r'^[a-z0-9]{16}$')
        for bad in (b'', b'not-base64', b'vless://abc@host:443?allowInsecure=1'):
            with self.assertRaises(Exception): client.decode_subscription(bad)

    def test_subscription_secret_url_is_not_in_process_arguments(self):
        from types import SimpleNamespace
        client=helper('client'); url='https://panel.example/sub/private-identity'
        with patch.object(client.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=b'profile')) as run:
            self.assertEqual(client.fetch(SimpleNamespace(options=[]),url),b'profile')
            self.assertNotIn(url,run.call_args.args[0])
            self.assertIn(url.encode(),run.call_args.kwargs['input'])

    def test_declined_features_never_mutate_system(self):
        declined=subprocess.run(['bash','-eu','-c','python3() { echo MUTATION; return 1; };\n'+function('prepare_system_dns')+'\nINSTALL_SECURITY=n; prepare_system_dns'],capture_output=True,text=True)
        self.assertEqual(declined.returncode,0,declined.stderr); self.assertNotIn('MUTATION',declined.stdout)
        names = ('confirm_destructive_reinstall', 'validate_domains', 'select_amneziawg', 'select_xhttp_cdn', 'preflight_xhttp_cdn','preflight_cover_sites', 'select_adguard',
                 'preflight_panel_release','make_port', 'preflight_amneziawg', 'cleanup_adguard', 'clean_previous_install',
                 'install_packages', 'setup_firewall', 'get_server_ip', 'setup_acme_http', 'get_ssl_certs',
                 'install_panel', 'configure_nginx', 'configure_xui_db', 'install_clash_sub', 'install_fake_site',
                 'install_diagnostics', 'tune_system', 'install_backup_tool', 'setup_certificate_renewal', 'check_installation', 'show_results', 'preflight_vision_artifacts','preflight_base_os','setup_swap','prepare_base_os','prepare_system_dns','finish_initial_reboot','write_managed_state')
        stubs = '\n'.join(name + '() { :; }' for name in names)
        stubs += '\nmsg_warn() { :; }; select_security() { INSTALL_SECURITY=n; }; select_vision() { INSTALL_VISION=n; }; select_client() { CREATE_CLIENT=n; }; systemctl() { :; }; x-ui() { :; }\n'
        for name in ('install_security', 'install_vision', 'install_initial_client'):
            stubs += name + '() { echo MUTATION; return 1; };\n'
        result = subprocess.run(['bash', '-eu', '-c', stubs + function('preflight_integrated_features') + '\n' + function('main') + '\nINSTALL_AGH=n; main'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('MUTATION', result.stdout)

    def test_client_partial_and_uncertain_api_results_are_reconciled_once(self):
        client = helper('client')
        for uncertain, attach_failure in ((False,False),(True,False),(False,True)):
            calls, records = [], []
            rows = [{'id':i,'enable':True,'protocol':'vless','remark':name,
                     'settings':{'clients':[]},'streamSettings':stream} for i,name,stream in (
                         (1,'reality',{'network':'tcp','security':'reality'}),
                         (2,'xhttp',{'network':'xhttp','security':'none'}))]
            class Panel:
                def request(self,path,data=None):
                    calls.append(path)
                    if path.endswith('/inbounds/list'): return {'obj':rows}
                    if path.endswith('/clients/list'): return {'obj':[r['client'] for r in records]}
                    if path.endswith('/clients/add'):
                        c={**data['client'],'id':'3e967ef2-5fcb-4a2e-88b5-67d6f2489fc3'}
                        rows[0]['settings']['clients']=[c]
                        records.append({'client':{**data['client'],'id':7},'inboundIds':[1]})
                        if uncertain: raise subprocess.TimeoutExpired('curl',20)
                        raise ValueError('Partial failure')
                    if '/clients/get/' in path: return {'obj':records[0]}
                    if path.endswith('/attach'):
                        if attach_failure: raise ValueError('Remaining inbound failed')
                        rows[1]['settings']['clients']=[{**rows[0]['settings']['clients'][0],'flow':''}]
                        records[0]['inboundIds']=[1,2]
                    return {'obj':None}
            with patch.object(client,'subscription',return_value='https://panel.example/sub/id') as sub:
                if attach_failure:
                    with self.assertRaises(ValueError): client.create(Panel())
                    sub.assert_not_called()
                else:
                    result=client.create(Panel())
                    self.assertEqual(result['id'],7)
            self.assertEqual(calls.count('panel/api/clients/add'),1)
            self.assertEqual(sum(path.endswith('/attach') for path in calls),1)
            self.assertFalse(any('/del/' in path for path in calls))

    def test_client_identity_collision_never_posts(self):
        client=helper('client')
        from unittest.mock import Mock
        api=Mock()
        api.request.side_effect=[{'obj':[{'id':1,'enable':True,'protocol':'vless','remark':'reality'}]},
                                 {'obj':[{'email':'administrator','subId':'a'*16}]}]
        with patch.object(client,'random_id',return_value='a'*16), self.assertRaises(ValueError): client.create(api)
        self.assertEqual(api.request.call_count,2)

    def test_six_option_combinations_keep_lifecycle_order(self):
        # Security, Vision, AWG, AGH, Client; exact required six combinations.
        scenarios=('nnnnn','ynnny','nynny','ynnyy','nyyny','yyyyy')
        names=('confirm_destructive_reinstall','validate_domains','select_security','select_vision','select_amneziawg',
               'select_adguard','select_dot','select_client','preflight_panel_release','make_port','preflight_amneziawg','select_xhttp_cdn','preflight_xhttp_cdn','preflight_cover_sites','preflight_integrated_features',
               'cleanup_adguard','clean_previous_install','install_packages','setup_firewall','get_server_ip','setup_acme_http',
               'get_ssl_certs','install_panel','configure_nginx','configure_xui_db','install_clash_sub','install_fake_site',
               'install_diagnostics','tune_system','install_backup_tool','setup_certificate_renewal','check_installation','show_results','preflight_base_os','setup_swap','prepare_base_os','prepare_system_dns','finish_initial_reboot','write_managed_state')
        stubs='\n'.join(name+'() { :; }' for name in names)+'\nmsg_warn() { :; }; systemctl() { :; }; x-ui() { :; }\n'
        for name in ('install_security','install_vision','install_amneziawg','install_adguard','install_initial_client'):
            stubs+=name+'() { echo '+name+'; };\n'
        for flags in scenarios:
            variables=dict(zip(('INSTALL_SECURITY','INSTALL_VISION','INSTALL_AWG','INSTALL_AGH','CREATE_CLIENT'),flags))
            result=subprocess.run(['bash','-eu','-c',stubs+function('main')+'\nmain'],env={**os.environ,**variables},capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            expected=[name for name,key in (('install_vision','INSTALL_VISION'),('install_amneziawg','INSTALL_AWG'),
                ('install_adguard','INSTALL_AGH'),('install_security','INSTALL_SECURITY'),('install_initial_client','CREATE_CLIENT')) if variables[key]=='y']
            lines = result.stdout.splitlines()
            self.assertEqual(lines[lines.index('Preparing system...'):], ['Preparing system...']+expected)
        # An uncertain Vision inbound may still be enabled but lack its SNI
        # route. Do not attach a new client or publish it as ready in that state.
        failure_stubs=stubs+'\ninstall_vision() { VISION_RESULT=failed_unverified; return 1; }; show_results() { echo "$CLIENT_RESULT"; };'
        variables=dict(zip(('INSTALL_SECURITY','INSTALL_VISION','INSTALL_AWG','INSTALL_AGH','CREATE_CLIENT'),'nynny'))
        result=subprocess.run(['bash','-eu','-c',failure_stubs+function('main')+'\nmain'],env={**os.environ,**variables},capture_output=True,text=True)
        self.assertEqual(result.returncode,1,result.stderr)
        self.assertNotIn('install_initial_client',result.stdout)
        self.assertIn('failed_unverified',result.stdout)
