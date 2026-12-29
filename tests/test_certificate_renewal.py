"""Execute guard, Certbot and deploy-hook paths only on private fixtures."""
import http.client
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile
import unittest
from configobj import ConfigObj
from certificate_fixtures import (
    CERTBOT_SERVER, INSTALLER, LEGACY, PEBBLE_SERVER, certbot_config, certbot_records,
    certificates, function, relocate,
)

MOCK = r'''
msg_err() { echo "$*" >&2; }
msg_warn() { echo "$*"; }
msg_inf() { echo "$*"; }
msg_ok() { echo "$*"; }
command() {
    [[ "${NO_CRONTAB:-0}" == 1 && "$*" == '-v crontab' ]] && return 1
    builtin command "$@"
}
systemctl() {
    echo "systemctl $*" >> "$CALLS"
    [[ "$*" != "${FAIL_CERT:-none}" ]]
}
nginx() { echo "nginx $*" >> "$CALLS"; [[ "${FAIL_CERT:-}" != nginx ]]; }
crontab() {
    case "$1" in
        -l)
            [[ "${FAIL_CERT:-}" != cron-read ]] || return 1
            [[ -f "$CRON" ]] || { echo 'no crontab for root' >&2; return 1; }
            cat "$CRON" ;;
        -)
            echo crontab-write >> "$CALLS"
            [[ "${FAIL_CERT:-}" != cron-write ]] || return 1
            cat > "$CRON" ;;
    esac
}
curl() {
    [[ "${FAIL_CERT:-}" != acme ]] || return 1
    local arg host='' url="${!#}"
    for arg in "$@"; do [[ "$arg" != 'Host: '* ]] || host="${arg#Host: }"; done
    if [[ "$url" == *'/.well-known/acme-challenge/'* ]]; then
        cat "$ROOT/var/www/acme/.well-known/acme-challenge/${url##*/}"
    else
        printf '301 https://%s/' "$host"
    fi
}
# Model root-owned deployment metadata for unprivileged CI fixtures; real mode remains checked.
stat() {
    if [[ "$*" == *'%u:%g:%a'* && ( "$EUID" != 0 || "${FAIL_CERT:-}" == owner ) ]]; then
        local mode; mode=$(command stat -c '%a' "${!#}") || return 1
        printf '%s:0:%s\n' "$([[ "${FAIL_CERT:-}" == owner ]] && echo 1000 || echo 0)" "$mode"
    else command stat "$@"; fi
}
install() {
    if [[ "$EUID" == 0 ]]; then command install "$@"; return; fi
    local -a args=()
    while (( $# )); do
        case "$1" in -o|-g) shift 2 ;; *) args+=("$1"); shift ;; esac
    done
    command install "${args[@]}"
}
chown() { [[ "$EUID" != 0 ]] || command chown "$@"; }
'''
RENEWAL = ('check_webroot_lineage', 'check_acme_http', 'check_no_legacy_certbot_cron', 'check_certificate_renewal')


class CertificateRenewal(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='renewal-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.calls = self.root / 'calls'
        self.env = {**os.environ, 'ROOT': str(self.root), 'CALLS': str(self.calls), 'CRON': str(self.root / 'cron'),
                    'PATH':str(self.root/'health-bin')+':'+os.environ['PATH'], 'LEGACY_CERTBOT_CRON': LEGACY, 'domain': 'example.com', 'reality_domain': 'reality.example.com'}

    def run_functions(self, names, body, mock=MOCK, input=None, **env):
        if 'setup_certificate_renewal' in names:
            names = (*names, 'render_certificate_hook', 'check_xray_runtime')
        script = mock + '\n' + '\n'.join(relocate(function(name), self.root) for name in names) + '\n' + body
        return subprocess.run(['bash', '-euo', 'pipefail', '-c', script], input=input, text=True, capture_output=True,
                              env={**self.env, **env})

    def deploy(self, hook, **env):
        # Services are stateful fixtures; certificate parsing stays real.
        self.calls.unlink(missing_ok=True)
        script = r'''
restarted=0
reloaded=0
systemctl() {
    echo "systemctl $*" >> "$CALLS"
    case "$1" in
        is-active)
            [[ "$*" != "${FAIL_DEPLOY:-}" ]] || return 1
            [[ "${FAIL_DEPLOY:-}" != 'post x-ui' || "$restarted" == 0 || "${!#}" != x-ui ]] || return 1
            [[ "${FAIL_DEPLOY:-}" != 'post nginx' || "$reloaded" == 0 || "${!#}" != nginx ]] || return 1
            [[ "${!#}" != x-ui || "$XUI_ACTIVE" == 1 ]] &&
            [[ "${!#}" != nginx || "$NGINX_ACTIVE" == 1 ]] ;;
        restart|try-restart) restarted=1; [[ "$*" != "${FAIL_DEPLOY:-}" ]] ;;
        reload) reloaded=1; [[ "$*" != "${FAIL_DEPLOY:-}" ]] ;;
        *) return 1 ;;
    esac
}
nginx() { echo "nginx $*" >> "$CALLS"; [[ "${FAIL_DEPLOY:-}" != nginx ]]; }
curl() { echo curl >> "$CALLS"; return 35; }
sleep() { :; }
source "$HOOK"
'''
        result = subprocess.run(['bash', '-c', script], text=True, capture_output=True,
            env={**self.env, 'HOOK': str(hook), 'XUI_ACTIVE':'1', 'NGINX_ACTIVE':'1', **env})
        calls = self.calls.read_text().splitlines() if self.calls.exists() else []
        return result, calls

    def test_certificate_reuse_checks_key_and_validity_before_cleanup(self):
        import datetime
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        for case in ('expired','future','wrong-key','valid'):
            with self.subTest(case=case):
                certificates(self.root)
                live = self.root/'etc/letsencrypt/live/example.com'
                if case == 'wrong-key':
                    shutil.copy(live.parent/'reality.example.com/privkey.pem',live/'privkey.pem')
                elif case in ('expired','future'):
                    key = serialization.load_pem_private_key((live/'privkey.pem').read_bytes(),None)
                    cert = x509.load_pem_x509_certificate((live/'fullchain.pem').read_bytes())
                    start = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=-3 if case=='expired' else 1)
                    changed = (x509.CertificateBuilder().subject_name(cert.subject).issuer_name(cert.issuer)
                               .public_key(key.public_key()).serial_number(1).not_valid_before(start)
                               .not_valid_after(start+datetime.timedelta(days=1))
                               .add_extension(x509.SubjectAlternativeName([x509.DNSName('example.com')]),False)
                               .sign(key,hashes.SHA256()))
                    (live/'fullchain.pem').write_bytes(changed.public_bytes(serialization.Encoding.PEM))
                result=self.run_functions(('check_certificate_identity','core_certificate_lineage'),
                                          'core_certificate_lineage example.com')
                self.assertEqual(result.returncode,0 if case=='valid' else 2,result.stderr)

    def test_deploy_is_independent_of_inbounds_and_preserves_stopped_services(self):
        hook = certificates(self.root)
        ss = self.root/'health-bin/ss'
        # Python subprocess must encounter this real executable, not a shell function.
        ss.write_text('''#!/bin/sh
echo ss >> "$CALLS"
case "$DISABLED" in all|custom-only) exit 0;; esac
case "$*" in
 *-lxnp*) [ "$DISABLED" = xhttp ] || echo 'u_str LISTEN 0 128 '''+str(self.root)+'''/dev/shm/uds2023.sock 0 users:(("xray",pid=43210,fd=1))';;
 *)
 [ "$DISABLED" = reality ] || echo 'tcp LISTEN 0 128 127.0.0.1:8443 *:* users:(("xray",pid=43210,fd=2))'
 [ "$DISABLED" = hysteria2 ] || echo 'udp UNCONN 0 128 *:443 *:* users:(("xray",pid=43210,fd=3))';;
esac
exit 0
''')
        for disabled in ('none','reality','xhttp','hysteria2','all','custom-only'):
            with self.subTest(disabled=disabled):
                result,calls = self.deploy(hook, DISABLED=disabled,
                    RENEWED_LINEAGE=str(self.root/'etc/letsencrypt/live/example.com'))
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn('systemctl try-restart x-ui',calls)
                self.assertNotIn('ss',calls)
                self.assertNotIn('curl',calls)
        for nginx,xui in (('1','1'),('1','0'),('0','1'),('0','0')):
            with self.subTest(nginx=nginx,xui=xui):
                result,calls = self.deploy(hook, NGINX_ACTIVE=nginx, XUI_ACTIVE=xui,
                    RENEWED_LINEAGE=str(self.root/'etc/letsencrypt/live/example.com'))
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual('systemctl reload nginx' in calls,nginx=='1')
                self.assertEqual('nginx -t' in calls,nginx=='1')
                self.assertEqual('systemctl try-restart x-ui' in calls,xui=='1')
                self.assertNotIn('systemctl restart x-ui',calls)
        for lineage,domains in (('foreign','example.com reality.example.com'),
                                ('','example.com'),('reality.example.com','example.com')):
            result,calls = self.deploy(hook, RENEWED_DOMAINS=domains,
                RENEWED_LINEAGE=str(self.root/'etc/letsencrypt/live'/lineage) if lineage else '')
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertFalse(any('restart' in c for c in calls),calls)
            if lineage!='reality.example.com':self.assertEqual(calls,[])
        for failure in ('nginx','reload nginx','try-restart x-ui'):
            result,calls = self.deploy(hook, FAIL_DEPLOY=failure,
                RENEWED_LINEAGE=str(self.root/'etc/letsencrypt/live/example.com'))
            self.assertNotEqual(result.returncode,0,failure)
            self.assertIn('nginx -t' if failure=='nginx' else 'systemctl '+failure,calls)
        for failure in ('post nginx','post x-ui'):
            result,calls=self.deploy(hook,FAIL_DEPLOY=failure,
                RENEWED_LINEAGE=str(self.root/'etc/letsencrypt/live/example.com'))
            self.assertNotEqual(result.returncode,0,failure)

    def test_vision_deploy_uses_certificate_and_active_service_only(self):
        certificates(self.root,extra=('vision.example','other.example'))
        result=self.run_functions(('render_vision_hook',),'render_vision_hook vision.example')
        self.assertEqual(result.returncode,0,result.stderr)
        hook=self.root/'vision-hook';hook.write_text(result.stdout)
        lineage=self.root/'etc/letsencrypt/live/vision.example'
        for active in ('1','0'):
            result,calls=self.deploy(hook,XUI_ACTIVE=active,RENEWED_LINEAGE=str(lineage))
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertNotIn('curl',calls,'Unavailable/TLS EOF fallback is not a deployment gate')
            self.assertEqual('systemctl try-restart x-ui' in calls,active=='1')
            self.assertNotIn('systemctl restart x-ui',calls)
        result,calls=self.deploy(hook,RENEWED_LINEAGE=str(lineage),FAIL_DEPLOY='try-restart x-ui')
        self.assertNotEqual(result.returncode,0)
        result,calls=self.deploy(hook,RENEWED_LINEAGE=str(self.root/'etc/letsencrypt/live/other.example'))
        self.assertEqual(result.returncode,0);self.assertEqual(calls,[])
        original={name:(lineage/name).read_bytes() for name in ('fullchain.pem','privkey.pem')}
        for fault in ('missing','invalid','mismatch','hostname'):
            with self.subTest(fault=fault):
                for name,data in original.items():(lineage/name).write_bytes(data)
                if fault=='missing':(lineage/'fullchain.pem').unlink()
                if fault=='invalid':(lineage/'fullchain.pem').write_text('invalid')
                if fault in ('mismatch','hostname'):
                    shutil.copyfile(self.root/'etc/letsencrypt/live/other.example/privkey.pem',lineage/'privkey.pem')
                if fault=='hostname':
                    shutil.copyfile(self.root/'etc/letsencrypt/live/other.example/fullchain.pem',lineage/'fullchain.pem')
                result,calls=self.deploy(hook,RENEWED_LINEAGE=str(lineage))
                self.assertNotEqual(result.returncode,0)
                self.assertFalse(any('restart' in c for c in calls),calls)

    def test_supported_os_rejects_debian12_before_guard(self):
        for distro, version, allowed in (('ubuntu','24.04',True),('ubuntu','26.04',True),('debian','13',True),
                                        ('debian','12',False),('ubuntu','22.04',False),('other','13',False)):
            with self.subTest(distro=distro, version=version):
                path = self.root / 'etc/os-release'; path.parent.mkdir(exist_ok=True)
                path.write_text(f'ID={distro}\nVERSION_ID="{version}"\n')
                result = self.run_functions(('check_os',), 'check_os\necho reached-guard\n')
                self.assertEqual(result.returncode, 0 if allowed else 1, result.stderr)
                self.assertEqual('reached-guard' in result.stdout, allowed)

    def test_guard_detects_existing_installations_and_requires_exact_yes(self):
        indicators = ('/etc/x-ui', '/usr/local/x-ui/x-ui', '/usr/bin/x-ui', '/etc/systemd/system/x-ui.service',
                      '/usr/local/lib/3x-ui-pro', '/usr/local/bin/x-ui-backup', '/etc/systemd/system/mtr-backend.service',
                      '/etc/nginx/nginx.conf', '/etc/nginx/snippets/includes.conf', '/root/cert/example.com/fullchain.pem',
                      '/etc/letsencrypt/live/example.com/fullchain.pem', '/opt/AdGuardHome/AdGuardHome',
                      '/etc/systemd/system/AdGuardHome.service', '/etc/nginx/snippets/adguard.conf',
                      '/etc/nginx/snippets/x-ui-auto-optional/adguard.conf')
        mock = MOCK + '''\nsystemctl() { [[ "${ACTIVE_SERVICE:-}" == "$3" ]]; }
dpkg-query() { [[ "${NGINX_PACKAGE:-0}" == 1 ]] && echo 'install ok installed'; }
'''
        result = self.run_functions(('detect_existing_installation','confirm_destructive_reinstall'),
                                    'confirm_destructive_reinstall\necho continued', mock=mock, input='')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('Type YES', result.stdout)
        for marker in indicators:
            with self.subTest(marker=marker), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); path = root / marker.lstrip('/'); path.parent.mkdir(parents=True); path.touch()
                script = mock + '\n' + '\n'.join(relocate(function(n), root) for n in ('detect_existing_installation','confirm_destructive_reinstall'))
                for answer in ('YES\n','yes\n','Yes\n','Y\n','y\n','1\n','YES \n',' YES\n','\n',''):
                    result = subprocess.run(['bash','-euo','pipefail','-c',script+'\nconfirm_destructive_reinstall\necho mutation\n'],
                                            input=answer,text=True,capture_output=True,env=self.env)
                    self.assertEqual(result.returncode, 0 if answer=='YES\n' else 1, result.stderr)
                    self.assertEqual('mutation' in result.stdout, answer=='YES\n')
                    self.assertIn('Type YES', result.stdout)
                    self.assertEqual(path.read_bytes(), b'')
        for env in ({'ACTIVE_SERVICE':'x-ui'},{'NGINX_PACKAGE':'1'}):
            result = self.run_functions(('detect_existing_installation','confirm_destructive_reinstall'),
                                        'confirm_destructive_reinstall\necho mutation',mock=mock,input='',**env)
            self.assertNotEqual(result.returncode,0)
            self.assertNotIn('mutation',result.stdout)

    def test_foreign_nginx_adguard_like_rules_are_not_an_adguard_installation(self):
        mock = MOCK + '''\nsystemctl() { return 1; }
dpkg-query() { return 1; }
'''
        rule = self.root / 'etc/nginx/sites-available/foreign.example.com'
        rule.parent.mkdir(parents=True)
        rule.write_text('server { location /dns-query { return 404; } location ^~ /adg-foreign/ { return 404; } }\n')
        (self.root / 'etc/nginx/snippets').mkdir()
        (self.root / 'etc/nginx/snippets/foreign.conf').write_text('location /dns-query { return 404; }\n')
        result = self.run_functions(('detect_existing_installation',),
                                    'detect_existing_installation; printf "<%s>\\n" "${EXISTING_INSTALL_CATEGORIES[@]}"', mock=mock)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('<nginx configuration / package>', result.stdout)
        self.assertNotIn('AdGuard Home', result.stdout)

    def test_install_has_no_mutations_before_yes(self):
        (self.root / 'etc/x-ui').mkdir(parents=True)
        guard = ('detect_existing_installation','confirm_destructive_reinstall','valid_hostname','validate_domains',
                 'select_security','select_additional_connections','select_ws_grpc','select_vision',
                 'select_amneziawg','select_xhttp_cdn','ui_note')
        mocks = MOCK + '\nsystemctl() { return 1; }\ndpkg-query() { return 1; }\n'
        operations = ('preflight_base_os','prepare_base_os','prepare_system_dns','finish_initial_reboot','write_managed_state','select_client','preflight_xhttp_cdn','preflight_cover_sites','preflight_integrated_features','preflight_amneziawg','preflight_panel_release','make_port','select_adguard','cleanup_adguard','clean_previous_install','install_packages','setup_firewall','get_server_ip','certbot','ufw',
                      'setup_acme_http','get_ssl_certs','install_panel','configure_nginx','configure_xui_db','install_clash_sub',
                      'install_fake_site','install_diagnostics','tune_system','install_backup_tool','setup_certificate_renewal',
                      'check_installation','show_results','install_vision','install_amneziawg','install_xhttp_cdn')
        mocks += '\n'.join(n+'() { echo '+n+' >> "$CALLS"; }' for n in operations)
        mocks += '\nselect_warp_ru() { :; }; setup_swap() { :; };\n'
        mocks += '\nINSTALL_AGH=n\nsystemctl() { echo "systemctl $*" >> "$CALLS"; [[ "$*" == "is-enabled --quiet x-ui" ]]; }\nx-ui() { echo x-ui >> "$CALLS"; }\n'
        # Detection must see missing service states rather than mutate them.
        for answer in ('YES\n','yes\n','\n',''):
            self.calls.unlink(missing_ok=True)
            body = function('main')+'\nmain'
            result = self.run_functions(guard,body,mock=mocks,input='n\ny\ny\ny\nvision.example.com\ny\ny\n'+answer)
            self.assertIn('Set up additional connections?', result.stdout)
            self.assertIn('Type YES', result.stdout)
            self.assertLess(result.stdout.index('Set up additional connections?'), result.stdout.index('Type YES'))
            mutations = self.calls.read_text().splitlines() if self.calls.exists() else []
            # Read-only systemctl detection queries are allowed before confirmation.
            changes = [c for c in mutations if not c.startswith(('systemctl is-active','systemctl is-enabled'))]
            if answer == 'YES\n':
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn('clean_previous_install',changes)
            else:
                self.assertNotEqual(result.returncode,0)
                self.assertEqual(changes,[])
            self.assertTrue((self.root/'etc/x-ui').exists())

    def test_reinstall_warns_for_the_vision_certificate_selected_for_deletion(self):
        from test_integrated_features import helper

        domain = 'vision.example.com'
        hook = self.root/'etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision'
        certroot = self.root/'etc/letsencrypt'
        cert = certroot/'live'/domain/'fullchain.pem'
        renewal = certroot/'renewal'/(domain+'.conf')
        stage = self.root/'stage'
        stage.mkdir()
        shutil.copyfile(Path(__file__).resolve().parents[1]/'assets/vision/managed.py', stage/'managed-vision.py')
        vision = helper('vision')
        render = relocate(function('render_vision_hook'), self.root)
        owned_hook = subprocess.check_output(['bash', '-c', render+'\nrender_vision_hook "$1"', 'fixture', domain], text=True)
        installer = self.root/'installer.sh'
        installer.write_text(relocate(INSTALLER, self.root))
        stubs = MOCK + '''
systemctl() { return 1; }
certbot() {
    [[ ! -e "$ROOT/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision" ]] || return 2
    printf '%s\\n' "$*" >> "$CALLS"
    return 1
}
confirm_destructive_reinstall && preflight_vision_artifacts && clean_previous_install
'''
        for case, selected, new_domain, language, deletes in (
                ('omit', 'n', '', 'ru', True), ('rename', 'y', 'new-vision.example.com', 'en', True),
                ('same', 'y', domain, 'en', False), ('foreign', 'n', '', 'en', False),
                ('missing', 'n', '', 'en', False), ('foreign archive', 'n', '', 'en', False),
                ('new panel', 'n', '', 'en', False), ('shared TWPM domain', 'n', '', 'en', False),
                ('shared TWPM sites-enabled', 'n', '', 'en', False)):
            with self.subTest(case=case):
                self.calls.unlink(missing_ok=True)
                certificates(self.root, extra=(domain,))
                config = ConfigObj(str(renewal))
                config['cert'] = str(cert.parent/'cert.pem')
                config['chain'] = str(cert.parent/'chain.pem')
                config['archive_dir'] = str(certroot/'archive'/('telegram.example.com' if case == 'foreign archive' else domain))
                config.write()
                hook.unlink(missing_ok=True)
                if case != 'missing':
                    hook.write_text('# administrator hook\n' if case == 'foreign' else owned_hook)
                    hook.chmod(0o755)
                if case == 'same':
                    # The preflight for reusing its existing certificate also requires both managed nginx sites.
                    sites = self.root/'etc/nginx/sites-available'
                    sites.mkdir(parents=True, exist_ok=True)
                    (sites/'vision.conf').write_text(vision.fallback_config(domain, 12001))
                    (sites/'vision-acme.conf').write_text(vision.acme_config(domain, ipv6=False))
                    for site in sites.iterdir():
                        site.chmod(0o644)
                if case.startswith('shared TWPM'):
                    location = 'conf.d/telemt-web-manager.conf' if case == 'shared TWPM domain' else 'sites-enabled/zz-telemt-web-manager.conf'
                    vhost = self.root/'etc/nginx'/location
                    vhost.parent.mkdir(parents=True, exist_ok=True)
                    vhost.write_text(f'ssl_certificate {cert};\n')
                script = '''
source "$1"
INSTALL_VISION=$SELECTED
vision_domain=$NEW_DOMAIN
domain=$NEW_PANEL
reality_domain=reality.example.com
UI_LANG=$LANGUAGE
''' + stubs
                result = subprocess.run(['bash', '-eu', '-c', script, 'fixture', str(installer)],
                                        input='YES\n', text=True, capture_output=True,
                                        env={**self.env, 'SELECTED': selected, 'NEW_DOMAIN': new_domain,
                                             'NEW_PANEL': domain if case == 'new panel' else 'example.com',
                                             'LANGUAGE': language, 'PANEL_STAGE': str(stage)})
                warning = (f'Сертификат Vision для {domain} будет удалён. Вернуть его можно только из Backup, сделанного до переустановки.'
                           if language == 'ru' else f'The Vision certificate for {domain} will be deleted. It can only be restored from a Backup made before reinstalling.')
                prompt = 'введите YES' if language == 'ru' else 'Type YES'
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(warning in ' '.join(result.stdout.split(prompt, 1)[1].split('\n> ', 1)[0].split()), deletes)
                command = f'delete --cert-name {domain} --non-interactive'
                self.assertEqual(self.calls.read_text().splitlines() if self.calls.exists() else [], [command] if deletes else [])
                self.assertEqual(('certbot '+command) in result.stdout, deletes)
                self.assertTrue(cert.is_file())
                self.assertEqual(hook.exists(), case in ('same', 'foreign'))
                if case.startswith('shared TWPM'):
                    vhost.unlink()

    def test_legacy_cron_removal_preserves_unrelated_jobs(self):
        cron = self.root/'cron'
        unrelated = '# admin\n@daily /opt/x-ui-job\n@weekly certbot certificates\n@hourly cloudflareips\n\n'
        cron.write_text(unrelated+LEGACY+'\n'+LEGACY+'\n')
        result = self.run_functions(('remove_legacy_certbot_cron','check_no_legacy_certbot_cron'),
                                    'remove_legacy_certbot_cron\nremove_legacy_certbot_cron\ncheck_no_legacy_certbot_cron')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(cron.read_text(),unrelated)
        self.assertEqual(self.calls.read_text().count('crontab-write'),1)
        for failure in ('cron-read','cron-write'):
            cron.write_text(unrelated+LEGACY+'\n')
            result = self.run_functions(('remove_legacy_certbot_cron',),'remove_legacy_certbot_cron',FAIL_CERT=failure)
            self.assertNotEqual(result.returncode,0)
        for absent_binary in ('0','1'):
            cron.unlink(missing_ok=True)
            result = self.run_functions(('remove_legacy_certbot_cron','check_no_legacy_certbot_cron'),
                                        'remove_legacy_certbot_cron\ncheck_no_legacy_certbot_cron',NO_CRONTAB=absent_binary)
            self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotIn('/etc/cron.d/certbot',INSTALLER)

    def test_webroot_issuance_and_exact_lineage_reconfigure(self):
        template = self.root/'template'; template.mkdir(); certificates(template)
        certbot = r'''
certbot() {
    echo "certbot $*" >> "$CALLS"
    [[ "${FAIL_CERT:-}" != certbot ]] || return 1
    if [[ "$1" == certonly && " $* " == *' --non-interactive '* &&
          ${ACCOUNT_COUNT:-0} -gt 1 && " $* " != *' --account '* ]]; then
        echo 'Please choose an account' >&2
        return 33
    fi
    local d='' previous='' arg
    for arg in "$@"; do [[ "$previous" != --cert-name ]] || d="$arg"; previous="$arg"; done
    python3 - "$ROOT" "$TEMPLATE" "$d" <<'COPY'
from pathlib import Path
import shutil,sys
root,template,domain=map(Path,sys.argv[1:])
live=root/'etc/letsencrypt/live'/domain
live.parent.mkdir(parents=True,exist_ok=True)
shutil.copytree(template/'etc/letsencrypt/live'/domain,live,dirs_exist_ok=True)
conf=root/'etc/letsencrypt/renewal'/(str(domain)+'.conf')
conf.parent.mkdir(parents=True,exist_ok=True)
conf.write_text((template/'etc/letsencrypt/renewal'/(str(domain)+'.conf')).read_text().replace(str(template),str(root)))
COPY
}
'''
        first, second, unrelated = '1' * 32, '2' * 32, '0' * 32
        names=('check_certificate_identity','check_webroot_lineage','prepare_install_acme_account','get_ssl_certs')
        cases = {
            'fresh': ((), (), ''),
            'single': ((second,), (), second),
            'multiple': ((second, first), (), first),
            'configured': ((first, second), ('account = ' + second,), second),
            'pebble': ((first, second), ('server = ' + PEBBLE_SERVER,), first),
            'mixed': ((first, second), (), second),
            'changed-domains': ((first, second), (), second),
            'valid-webroot': ((), ('account = ' + unrelated,), ''),
            'legacy': ((), (), ''),
            'wrong-webroot': ((), (), ''),
        }
        for state, (ids, options, selected) in cases.items():
            shutil.rmtree(self.root/'etc/letsencrypt', ignore_errors=True)
            shutil.rmtree(self.root/'root/cert', ignore_errors=True)
            shutil.rmtree(self.root/'etc/x-ui', ignore_errors=True)
            xdg = certbot_config(self.root, *options)
            server = PEBBLE_SERVER if state == 'pebble' else CERTBOT_SERVER
            certbot_records(self.root, ids, server)
            if state == 'pebble':
                certbot_records(self.root, (unrelated,))
                certbot_records(self.root, (unrelated,), 'https://acme-staging-v02.api.letsencrypt.org/directory')
            reused = state in ('valid-webroot', 'legacy', 'wrong-webroot', 'mixed')
            if reused:
                certificates(self.root)
                if state in ('legacy','wrong-webroot'):
                    for config in (self.root/'etc/letsencrypt/renewal').glob('*.conf'):
                        cfg=ConfigObj(str(config))
                        if state=='legacy':cfg['renewalparams']['authenticator']='standalone'
                        else:
                            name=config.stem
                            cfg['renewalparams']['webroot_map'][name]='/wrong'
                        cfg.write()
            if state in ('mixed', 'changed-domains'):
                existing = 'example.com' if state == 'mixed' else 'previous.example.com'
                if state == 'mixed':
                    shutil.rmtree(self.root/'etc/letsencrypt/live/reality.example.com')
                    (self.root/'etc/letsencrypt/renewal/reality.example.com.conf').unlink()
                else:
                    certificates(self.root, panel=existing, reality='previous-reality.example.com')
                    marker = self.root/'etc/x-ui/auto-nginx-managed.json'
                    marker.parent.mkdir()
                    marker.write_text('{"domains":{"panel":"previous.example.com","reality":"previous-reality.example.com"}}')
                renewal = self.root/'etc/letsencrypt/renewal'/f'{existing}.conf'
                cfg = ConfigObj(str(renewal))
                cfg['renewalparams'].update({'account': second, 'server': server})
                cfg.write()
                original = renewal.read_bytes()
            accounts = self.root/'etc/letsencrypt/accounts'
            before = {p: p.read_bytes() for p in accounts.rglob('*.json')}
            self.calls.unlink(missing_ok=True)
            result=self.run_functions(names,'prepare_install_acme_account && get_ssl_certs',mock=MOCK+certbot,
                                      AUTODOMAIN='n',TEMPLATE=str(template),XDG_CONFIG_HOME=xdg,
                                      ACCOUNT_COUNT=str(len(ids)))
            self.assertEqual(result.returncode,0,state + ': ' + result.stderr)
            calls=self.calls.read_text().splitlines() if self.calls.exists() else []
            expected = () if state == 'valid-webroot' else (
                ('reality.example.com',) if state == 'mixed' else ('example.com','reality.example.com'))
            self.assertEqual(len(calls),len(expected),state)
            for call,domain in zip(calls,expected):
                if reused and state != 'mixed':
                    self.assertIn('certbot reconfigure',call)
                    self.assertNotIn('--account',call)
                else:
                    self.assertIn('certbot certonly',call)
                    self.assertIn('--agree-tos --register-unsafely-without-email',call)
                    if selected:
                        self.assertTrue(call.endswith('--account ' + selected),call)
                    else:
                        self.assertNotIn('--account',call)
                self.assertIn('--cert-name '+domain,call)
                self.assertIn('--webroot --webroot-path '+str(self.root/'var/www/acme'),call)
                self.assertNotIn('--standalone',call)
            self.assertTrue((self.root/'root/cert/example.com/fullchain.pem').is_symlink())
            self.assertFalse((self.root/'root/cert/reality.example.com').exists())
            self.assertEqual({p: p.read_bytes() for p in accounts.rglob('*.json')}, before)
            if state in ('mixed', 'changed-domains'):
                self.assertEqual(renewal.read_bytes(), original)
        cfg=ConfigObj(str(self.root/'etc/letsencrypt/renewal/example.com.conf'))
        cfg['renewalparams']['authenticator']='standalone';cfg.write()
        result=self.run_functions(names,'get_ssl_certs',mock=MOCK+certbot,AUTODOMAIN='n',TEMPLATE=str(template),FAIL_CERT='certbot')
        self.assertNotEqual(result.returncode,0)
        for state in ('numbered', 'incomplete', 'wrong-identity'):
            with self.subTest(state=state):
                shutil.rmtree(self.root/'etc/letsencrypt')
                self.calls.unlink(missing_ok=True)
                if state == 'numbered':
                    (self.root/'etc/letsencrypt/live/example.com-0001').mkdir(parents=True)
                elif state == 'incomplete':
                    (self.root/'etc/letsencrypt/live/example.com').mkdir(parents=True)
                else:
                    certificates(self.root)
                    shutil.copyfile(self.root/'etc/letsencrypt/live/reality.example.com/fullchain.pem',
                                    self.root/'etc/letsencrypt/live/example.com/fullchain.pem')
                result=self.run_functions(names,'get_ssl_certs',mock=MOCK+certbot,AUTODOMAIN='n',TEMPLATE=str(template))
                self.assertNotEqual(result.returncode,0)
                self.assertFalse(self.calls.exists(), 'Ambiguous state must not request or reconfigure certificates')
        # No fallback and no nginx stop/port killing are possible in certificate issuance.
        self.assertNotRegex(function('get_ssl_certs'),r'--standalone|systemctl stop|fuser')

    def test_acme_preflight_failure_stops_installation_before_cleanup(self):
        xdg = certbot_config(self.root, 'account = ' + '9' * 32)
        certbot_records(self.root, ('1' * 32, '2' * 32))
        operations = ('validate_domains', 'select_security', 'select_additional_connections',
                      'confirm_destructive_reinstall', 'select_warp_ru', 'select_adguard', 'select_client',
                      'preflight_base_os', 'preflight_panel_release', 'make_port', 'preflight_cover_sites',
                      'preflight_amneziawg', 'preflight_integrated_features')
        stubs = MOCK + '\n' + '\n'.join(f'{name}() {{ :; }}' for name in operations)
        stubs += '\n' + '\n'.join(f'{name}() {{ echo {name} >> "$CALLS"; }}' for name in
            ('setup_swap', 'prepare_base_os', 'prepare_system_dns', 'prepare_awg_reinstall',
             'cleanup_adguard', 'clean_previous_install', 'certbot'))
        result = self.run_functions(('prepare_install_acme_account', 'main'), 'main', mock=stubs,
                                    INSTALL_AGH='n', AWG_REINSTALL='y', XDG_CONFIG_HOME=xdg)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('Cannot resolve the ACME account', result.stderr)
        self.assertFalse(self.calls.exists(), result.stdout + result.stderr)
        self.assertNotIn('setup_cron()',INSTALLER)
        self.assertNotIn('check_cron()',INSTALLER)

    def test_deploy_hook_decision_matrix_and_fail_closed_order(self):
        hook=certificates(self.root)
        nginx=['systemctl is-active --quiet nginx','nginx -t','systemctl reload nginx','systemctl is-active --quiet nginx']
        panel=nginx+['systemctl is-active --quiet x-ui','systemctl try-restart x-ui','systemctl is-active --quiet x-ui']
        scenarios=(('unrelated.example','unrelated.example',[],''),
                   ('example.com','unrelated.example',[],''),
                   ('','example.com',panel,''),
                   ('reality.example.com','reality.example.com',nginx,''),
                   ('example.com','example.com',panel,''),
                   ('example.com additional.example','example.com',panel,''),
                   ('example.com','example.com',nginx[:2],'nginx'),
                   ('example.com','example.com',nginx[:3],'reload nginx'),
                   ('example.com','example.com',panel[:-1],'try-restart x-ui'),
                   ('example.com','example.com',nginx,'post nginx'),
                   ('example.com','example.com',panel,'post x-ui'))
        for domains,lineage,expected,failure in scenarios:
            result,calls=self.deploy(hook, RENEWED_DOMAINS=domains,
                RENEWED_LINEAGE=str(self.root/'etc/letsencrypt/live'/lineage),FAIL_DEPLOY=failure)
            self.assertEqual(result.returncode,1 if failure else 0,result.stderr)
            self.assertEqual(calls,expected)
        self.assertEqual(hook.stat().st_mode & 0o777,0o755)
        if os.geteuid()==0: self.assertEqual((hook.stat().st_uid,hook.stat().st_gid),(0,0))

    def test_renewal_gate_rejects_broken_timer_hook_config_cron_and_acme(self):
        for mapped in (False,True):
            certificates(self.root,mapped=mapped)
            result=self.run_functions(RENEWAL,'check_certificate_renewal "$domain" "$reality_domain"')
            self.assertEqual(result.returncode,0,result.stderr)
        for failure in ('is-enabled --quiet certbot.timer','is-active --quiet certbot.timer','nginx','acme','owner'):
            certificates(self.root)
            self.calls.unlink(missing_ok=True)
            result=self.run_functions(RENEWAL,'check_certificate_renewal "$domain" "$reality_domain"',FAIL_CERT=failure)
            self.assertNotEqual(result.returncode,0,failure)
            self.assertEqual(list((self.root/'var/www/acme/.well-known/acme-challenge').iterdir()),[])
        for key,value in (('authenticator','standalone'),('webroot_path',['/wrong']),('pre_hook','systemctl stop nginx')):
            certificates(self.root,mapped=False)
            cfg=ConfigObj(str(self.root/'etc/letsencrypt/renewal/example.com.conf'))
            cfg['renewalparams'][key]=value;cfg.write()
            result=self.run_functions(RENEWAL,'check_certificate_renewal "$domain" "$reality_domain"')
            self.assertNotEqual(result.returncode,0)
        certificates(self.root)
        cfg=ConfigObj(str(self.root/'etc/letsencrypt/renewal/example.com.conf'))
        cfg['renewalparams']['webroot_map']['example.com']='/wrong';cfg.write()
        result=self.run_functions(RENEWAL,'check_certificate_renewal "$domain" "$reality_domain"')
        self.assertNotEqual(result.returncode,0)
        certificates(self.root)
        hook=self.root/'etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx'
        for change in ('mode','syntax','missing'):
            certificates(self.root)
            if change=='mode':hook.chmod(0o644)
            if change=='syntax':hook.write_text('if broken')
            if change=='missing':hook.unlink()
            result=self.run_functions(RENEWAL,'check_certificate_renewal "$domain" "$reality_domain"')
            self.assertNotEqual(result.returncode,0)
        certificates(self.root)
        (self.root/'cron').write_text(LEGACY+'\n')
        result=self.run_functions(RENEWAL,'check_certificate_renewal "$domain" "$reality_domain"')
        self.assertNotEqual(result.returncode,0)

    def test_setup_renewal_enables_vendor_timer_and_validates_chain(self):
        certificates(self.root)
        result=self.run_functions((*RENEWAL,'remove_legacy_certbot_cron','setup_certificate_renewal'),
                                  'setup_certificate_renewal')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('systemctl enable --now certbot.timer',self.calls.read_text())
        main=function('main')
        self.assertLess(main.index('confirm_destructive_reinstall'),main.index('clean_previous_install'))
        self.assertLess(main.index('setup_acme_http'),main.index('get_ssl_certs'))
        self.assertIn('check_certificate_renewal',function('check_installation'))
        self.assertIn('Webroot + systemd timer',function('show_results'))

    def test_real_nginx_acme_precedence_self_test_and_redirect(self):
        nginx=os.environ.get('NGINX_BIN') or shutil.which('nginx')
        if not nginx:self.skipTest('nginx binary not available')
        from test_personal_xhttp import cover_rate_snippets, render
        with socket.socket() as s:
            s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        self.root.chmod(0o755)
        cover_rate_snippets(self.root)
        fragment=render('cat > /etc/nginx/sites-available/80.conf')
        fragment=fragment.replace('listen 80;',f'listen 127.0.0.1:{port};').replace('    listen [::]:80;\n','')
        fragment=relocate(fragment,self.root)
        (self.root/'var/www/acme/.well-known/acme-challenge').mkdir(parents=True)
        temp_paths='\n'.join(f'{kind}_temp_path {self.root}/{kind};' for kind in ('client_body','proxy','fastcgi','uwsgi','scgi'))
        conf=self.root/'nginx.conf';conf.write_text(f'pid {self.root}/nginx.pid;\nerror_log stderr;\nevents {{}}\nhttp {{ access_log off;\n{temp_paths}\n{fragment}\n}}\n')
        command=[nginx,'-e','stderr','-p',str(self.root)+'/', '-c',str(conf)]
        syntax=subprocess.run([*command,'-t'],text=True,capture_output=True)
        self.assertEqual(syntax.returncode,0,syntax.stderr)
        proc=subprocess.Popen([*command,'-g','daemon off;'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        try:
            import time
            for _ in range(100):
                try:
                    with socket.create_connection(('127.0.0.1',port),timeout=0.1):break
                except OSError:time.sleep(0.02)
            script=relocate(function('check_acme_http'),self.root).replace('http://127.0.0.1/',f'http://127.0.0.1:{port}/')
            result=subprocess.run(['bash','-eu','-c',script+'\ncheck_acme_http deploy.example cover.example'],text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(list((self.root/'var/www/acme/.well-known/acme-challenge').iterdir()),[])
            challenge=self.root/'var/www/acme/.well-known/acme-challenge/probe'
            challenge.write_text('challenge')
            connection=http.client.HTTPConnection('127.0.0.1',port,timeout=3)
            try:
                def request(path, host='deploy.example'):
                    connection.request('GET',path,headers={'Host':host})
                    response=connection.getresponse()
                    return response.status,dict(response.getheaders()),response.read()

                path='/missing?q=one%20two'
                status,headers,_=request(path)
                self.assertEqual((status,headers['Location']),(301,'https://deploy.example'+path))
                responses=[request(path) for _ in range(140)]
                rejected=[headers for status,headers,_ in responses if status==429]
                self.assertTrue(rejected,'Port 80 redirects must pass through limit_req')
                self.assertTrue(all(headers.get('Cache-Control')=='no-store' for headers in rejected))
                self.assertEqual(request(path,'cover.example')[0],301)
                status,_,body=request('/.well-known/acme-challenge/probe')
                self.assertEqual((status,body),(200,b'challenge'))
                self.assertEqual(request(path,'foreign.example')[0],404)
            finally:
                connection.close()
        finally:
            proc.terminate();proc.communicate(timeout=5)


if __name__=='__main__':unittest.main(verbosity=2)
