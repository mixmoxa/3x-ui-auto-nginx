"""AGH snapshot/restore coverage reuses the existing private Backup fixtures."""
import copy
import io
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import tarfile
import tempfile
import unittest
from certificate_fixtures import relocate
from test_adguard import BINARY, HELPER, OFFICIAL_AMD64_SHA, LEGACY_FIXTURE_BINARY_SHA


# Exact pre-ClientID project snippet; preflight never executes archive helpers.
LEGACY_SNIPPET = r'''agh_snippet() {
    cat <<EOFNG
# Integrated AdGuard Home (project-owned).
location = /dns-query {
    limit_except GET POST { deny all; }
    proxy_pass http://127.0.0.1:${AGH_WEB_PORT};
    proxy_http_version 1.1;
    proxy_set_header Host \$host;
    proxy_set_header X-Real-IP \$remote_addr;
    proxy_set_header X-Forwarded-For \$remote_addr;
    proxy_set_header X-Forwarded-Proto https;
    proxy_buffering off;
    proxy_intercept_errors off;
    access_log off;
}
location = /${AGH_PATH} { return 302 /${AGH_PATH}/; }
location ^~ /${AGH_PATH}/ {
    proxy_pass http://127.0.0.1:${AGH_WEB_PORT}/;
    proxy_redirect / /${AGH_PATH}/;
    proxy_cookie_path / /${AGH_PATH}/;
    proxy_cookie_flags agh_session secure;
    proxy_http_version 1.1;
    proxy_set_header Host \$host;
    proxy_set_header X-Real-IP \$remote_addr;
    proxy_set_header X-Forwarded-For \$remote_addr;
    proxy_set_header X-Forwarded-Proto https;
    proxy_intercept_errors off;
    add_header X-Robots-Tag "noindex, nofollow" always;
}
EOFNG
}'''

AGH_YAML = '''http:
  address: 127.0.0.1:18081
  doh:
    insecure_enabled: true
    routes:
      - GET /dns-query
      - POST /dns-query
users:
  - name: admin
    password: '$2y$12$00000000000000000000000000000000000000000000000000000'
dns:
  bind_hosts:
    - 127.0.0.1
  port: 18082
tls:
  enabled: false
schema_version: 34
'''


def adguard_metadata():
    return dict(version='v0.107.79', arch='amd64', domain='example.com', path='adg-ABCDEFGHIJKL',
                web_port=18081, dns_port=18082)


def adguard_yaml(legacy):
    if legacy:
        return AGH_YAML
    return AGH_YAML.replace('      - POST /dns-query\n',
        '      - POST /dns-query\n      - GET /dns-query/{ClientID}\n      - POST /dns-query/{ClientID}\n')


class AdGuardBackup(unittest.TestCase):
    def enablement_fixture(self, active=True, legacy=False, random_doh=False):
        import re, subprocess
        from unittest.mock import patch
        from test_adguard import AdGuardInstaller, MOCK, INSTALLER, FIXTURE_BINARY_SHA
        fixture = AdGuardInstaller('runTest')
        previous_umask = os.umask(0o077)
        try:
            # The trusted ancestry check starts at /. An intermediate runner mount
            # may be group-writable or noexec.
            with patch('tempfile.tempdir', '/'):
                fixture.setUp()
            self.addCleanup(fixture.doCleanups)
            root = fixture.root
            (root/'usr/local/bin').mkdir(parents=True)
            backup = root/'usr/local/bin/x-ui-backup'
            backup.write_text('#!/bin/bash\nexit 0\n'); backup.chmod(0o755)
            (root/'usr/local/lib/3x-ui-pro/managed-adguard.sh').write_bytes(fixture.helper.read_bytes())
            agh = root/'opt/AdGuardHome'
            agh.mkdir(mode=0o700)
            binary = agh/'AdGuardHome'
            binary.write_text(BINARY); binary.chmod(0o755)
            (agh/'AdGuardHome.yaml').write_text(adguard_yaml(legacy))
            meta = dict(version='v0.107.79', updates_enabled=False, arch='amd64', domain='example.com',
                        path='adg-ABCDEFGHIJKL', web_port=18081, dns_port=18082)
            if random_doh:
                meta['doh_path'] = 'dns-AbCdEf123456'
            (agh/'managed.json').write_text(json.dumps(meta))
            unit = root/'etc/systemd/system/AdGuardHome.service'
            unit.parent.mkdir(parents=True)
            unit.write_text(f'ExecStart={binary} -c {agh}/AdGuardHome.yaml -w {agh} -s run --no-check-update\n')
            if active:
                (root/'active').touch()
            fixture.helper.write_text(fixture.helper.read_text().replace(FIXTURE_BINARY_SHA, LEGACY_FIXTURE_BINARY_SHA) + '\nagh_dns_probe() { echo native-dns-probe >> \"$CALLS\"; }\n')
            variant = ' legacy' if legacy else ''
            result = fixture.run_shell((), 'source "$HELPER_FIXTURE"; agh_config >/dev/null; agh_snippet'+variant)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            (root/'etc/nginx/snippets/x-ui-auto-optional/adguard.conf').write_text(result.stdout)
        finally:
            os.umask(previous_umask)
        (root/'release-backup').write_bytes((Path(__file__).resolve().parents[1]/'assets/backup/x-ui-backup.sh').read_bytes())
        body = re.search(r'^enable_agh_updates\(\) \(\n.*?^\)', INSTALLER, re.M|re.S)[0]
        # Only private relocation.
        body = relocate(body, root).replace('/run/xui-agh-updates.XXXXXXXX', str(root)+'/stage.XXXXXXXX')
        mocks = MOCK.replace('; return\n', '; return 0\n').replace('systemctl() {', 'fixture_systemctl() {').replace('curl() {', 'fixture_curl() {')
        source = mocks+'\n'+body+'''
acquire_stack_lock() { echo shared-lock >> "$CALLS"; }
pin_project_source() { PROJECT_SOURCE_SHA=$PROJECT_REF; }
dpkg() { echo amd64; }
systemctl() {
    case "$*" in
        'show -p DropInPaths --value AdGuardHome') return 0 ;;
        'is-active AdGuardHome')
            if [[ -e "$ROOT/active" ]]; then echo active; else echo inactive; return 3; fi ;;
        'start AdGuardHome'|'restart AdGuardHome') touch "$ROOT/active" ;;
        *) fixture_systemctl "$@" ;;
    esac
}
curl() {
    if [[ "$*" == *assets/backup/x-ui-backup.sh* ]]; then cp "$ROOT/release-backup" "${@: -1}";
    else fixture_curl "$@"; fi
}
original_install=$(declare -f install)
eval "${original_install/install ()/fixture_install ()}"
install() {
    if [[ "${ENABLE_FAULT:-}" == files && "${@: -1}" == "$ROOT/usr/local/bin/x-ui-backup" && ! -e "$ROOT/fault-used" ]]; then
        touch "$ROOT/fault-used"; return 1
    fi
    fixture_install "$@"
}
PROJECT_REF=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
enable_agh_updates
'''
        def run(**env):
            return subprocess.run(['bash','-c',source],env={**fixture.env,**env},capture_output=True,text=True)
        return fixture, run

    def test_enablement_preserves_legacy_version_data_and_service_state(self):
        for active, legacy, random_doh in ((True,False,False), (False,False,False),
                                            (True,True,False), (True,False,True)):
            with self.subTest(active=active,legacy=legacy,random_doh=random_doh):
                fixture, run = self.enablement_fixture(active,legacy,random_doh)
                root = fixture.root; agh = root/'opt/AdGuardHome'
                before = {name:(agh/name).read_bytes() for name in ('AdGuardHome','AdGuardHome.yaml')}
                snippet=root/'etc/nginx/snippets/x-ui-auto-optional/adguard.conf'
                original_snippet=snippet.read_bytes()
                for _ in range(2):
                    result = run()
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    self.assertEqual({name:(agh/name).read_bytes() for name in before},before)
                    self.assertEqual(snippet.read_bytes(),original_snippet)
                    self.assertEqual((root/'active').exists(),active)
                    meta = json.loads((agh/'managed.json').read_text())
                    self.assertEqual(meta['version'],'v0.107.79'); self.assertIs(meta['updates_enabled'],True)
                    self.assertEqual(meta.get('doh_path'), 'dns-AbCdEf123456' if random_doh else None)
                    self.assertNotIn('--no-check-update',(root/'etc/systemd/system/AdGuardHome.service').read_text())
                    self.assertFalse(list(root.glob('stage.*')), result.stdout+result.stderr)

    def test_enablement_external_dns_failure_keeps_binary_yaml_and_service_state(self):
        for active in (True, False):
            fixture, run = self.enablement_fixture(active=active)
            agh = fixture.root/'opt/AdGuardHome'
            before = {name:(agh/name).read_bytes() for name in ('AdGuardHome','AdGuardHome.yaml')}
            result = run(FAIL='dns-failed')
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('upstream/bootstrap',result.stdout+result.stderr)
            self.assertEqual({name:(agh/name).read_bytes() for name in before},before)
            self.assertEqual((fixture.root/'active').exists(),active)
            self.assertEqual(json.loads((agh/'managed.json').read_text())['version'],'v0.107.79')

    def test_enablement_file_failure_restores_only_touched_state(self):
        for active in (True, False):
            with self.subTest(active=active):
                fixture, run = self.enablement_fixture(active)
                root = fixture.root
                paths = ('opt/AdGuardHome/managed.json','etc/systemd/system/AdGuardHome.service',
                         'usr/local/lib/3x-ui-pro/managed-adguard.sh','usr/local/bin/x-ui-backup',
                         'opt/AdGuardHome/AdGuardHome','opt/AdGuardHome/AdGuardHome.yaml')
                before = {name:(root/name).read_bytes() for name in paths}
                result = run(ENABLE_FAULT='files')
                self.assertNotEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertTrue((root/'fault-used').exists(), 'Fixture did not reach the injected replacement failure')
                self.assertEqual({name:(root/name).read_bytes() for name in before},before)
                self.assertEqual((root/'active').exists(),active)
                self.assertFalse((root/'opt/AdGuardHome/AdGuardHome-public.gpg').exists())
                self.assertFalse(list(root.glob('stage.*')), result.stdout+result.stderr)

    def test_enablement_refuses_incomplete_corrupt_or_unverified_payloads(self):
        for failure in ('missing-config', 'binary'):
            with self.subTest(failure=failure):
                fixture, run = self.enablement_fixture()
                root = fixture.root
                if failure == 'missing-config': (root/'opt/AdGuardHome/AdGuardHome.yaml').unlink()
                else: (root/'opt/AdGuardHome/AdGuardHome').write_text('#!/bin/sh\necho UNTRUSTED_EXECUTED\n')
                paths = ('opt/AdGuardHome/managed.json','etc/systemd/system/AdGuardHome.service',
                         'usr/local/lib/3x-ui-pro/managed-adguard.sh','usr/local/bin/x-ui-backup')
                before = {name:(root/name).read_bytes() for name in paths}
                result = run()
                self.assertNotEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertNotIn('UNTRUSTED_EXECUTED',result.stdout+result.stderr)
                self.assertEqual({name:(root/name).read_bytes() for name in before},before)
                self.assertTrue((root/'active').exists())
                self.assertFalse((root/'opt/AdGuardHome/AdGuardHome-public.gpg').exists())
                self.assertFalse(list(root.glob('stage.*')),result.stdout+result.stderr)

    def setUp(self):
        # Instantiate the fixture, without inheriting/rerunning its 22 tests.
        from test_personal_backup import PersonalBackup
        self.fixture=PersonalBackup('runTest');self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root=self.fixture.root
        self.fixture.env.update(ROOT=str(self.root), CALLS=str(self.root/'binary-calls'))
        # Private trusted fixture digest; actual sha256sum remains unstubbed.
        self.fixture.script.write_text(self.fixture.script.read_text().replace(OFFICIAL_AMD64_SHA, LEGACY_FIXTURE_BINARY_SHA))

    def install_fixture(self, active=True, legacy=False, doh_path=None, variant=''):
        f=self.fixture
        f.write('/opt/AdGuardHome/AdGuardHome',BINARY,0o755)
        f.write('/opt/AdGuardHome/AdGuardHome.yaml', adguard_yaml(legacy), 0o600)
        metadata = adguard_metadata()
        if doh_path is not None:
            metadata['doh_path'] = doh_path
        f.write('/opt/AdGuardHome/managed.json', json.dumps(metadata), 0o600)
        f.write('/opt/AdGuardHome/data/querylog.json','persistent query state')
        start=HELPER.index('agh_snippet() {')
        end=HELPER.index('\nEOFNG\n}',start)+len('\nEOFNG\n}')
        helper=HELPER[:start]+LEGACY_SNIPPET+HELPER[end:] if legacy else HELPER
        f.write('/usr/local/lib/3x-ui-pro/managed-adguard.sh',relocate(helper,self.root).replace(OFFICIAL_AMD64_SHA, LEGACY_FIXTURE_BINARY_SHA),0o600)
        # Generate the exact snippet from the same managed helper.
        import subprocess
        r=subprocess.run(['bash','-c','source "$1"; AGH_WEB_PORT=18081; AGH_PATH=adg-ABCDEFGHIJKL; AGH_DOH_PATH=$2; agh_snippet "$3"',
                          'fixture',str(f.path('/usr/local/lib/3x-ui-pro/managed-adguard.sh')),doh_path or '',variant],
                         capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        f.write('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf',r.stdout,0o600)
        f.write('/etc/systemd/system/AdGuardHome.service',f'ExecStart={self.root}/opt/AdGuardHome/AdGuardHome -c {self.root}/opt/AdGuardHome/AdGuardHome.yaml -w {self.root}/opt/AdGuardHome -s run --no-check-update\n')
        services=json.loads((self.root/'services.json').read_text());services['AdGuardHome']='active' if active else 'inactive';(self.root/'services.json').write_text(json.dumps(services))
        enabled=json.loads((self.root/'enabled.json').read_text());enabled['AdGuardHome']=True;(self.root/'enabled.json').write_text(json.dumps(enabled))

    def dot_archive(self, foreign=False):
        import subprocess
        from certificate_fixtures import function
        f = self.fixture
        self.install_fixture(doh_path='dns-AbCdEf123456')
        main = f.path('/etc/nginx/nginx.conf')
        main.write_text('load_module /usr/lib/nginx/modules/ngx_stream_module.so;\n'
                        + main.read_text() + f'stream {{ include {f.root}/etc/nginx/stream-enabled/*.conf; '
                                              f'include {f.root}/etc/nginx/stream-dot.d/*.conf; }}\n')
        f.path('/etc/nginx/stream-enabled').mkdir(exist_ok=True)
        dot_name = '/etc/nginx/stream-dot.d/adguard-dot.conf'
        body = subprocess.check_output(['bash', '-c', function('render_adguard_dot')
                                        + '\nrender_adguard_dot example.com 18082 n'], text=True)
        f.write(dot_name, relocate(body, f.root), 0o644)
        if foreign:
            f.write('/etc/nginx/stream-dot.d/foreign.conf', '# foreign source\n')
        return f.backup(), f.path(dot_name), main

    def test_dot_backup_and_restore_leave_foreign_fragment_in_place(self):
        f = self.fixture
        archive, dot, main = self.dot_archive(foreign=True)
        saved_dot, saved_main = dot.read_bytes(), main.read_bytes()
        with tarfile.open(archive) as tar:
            self.assertEqual(tar.extractfile(f.member('/etc/nginx/stream-dot.d/adguard-dot.conf')).read(), saved_dot)
            self.assertEqual(tar.extractfile(f.member('/etc/nginx/nginx.conf')).read(), saved_main)
            self.assertNotIn(f.member('/etc/nginx/stream-dot.d/foreign.conf'), tar.getnames())
        dot.unlink()
        foreign = dot.with_name('foreign.conf')
        foreign.write_text('# foreign target\n')
        inode = foreign.stat().st_ino
        result = f.run_tool('restore', archive)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual((dot.read_bytes(), main.read_bytes()), (saved_dot, saved_main))
        self.assertEqual(dot.stat().st_mode & 0o777, 0o644)
        self.assertEqual((foreign.read_text(), foreign.stat().st_ino), ('# foreign target\n', inode))
        self.assertIn(['ufw', 'allow', '853/tcp', 'comment', '3x-ui-auto-nginx'], f.commands())

    def test_dot_firewall_rollback_restores_rules_and_nginx(self):
        f = self.fixture
        archive, dot, main = self.dot_archive()
        dot.unlink()
        foreign = dot.with_name('foreign.conf')
        foreign.write_text('# administrator\n')
        before_main, inode = main.read_bytes(), foreign.stat().st_ino
        os.setxattr(main, 'user.fixture', b'rollback metadata')
        rules = [f.path('/etc/ufw/'+name) for name in ('user.rules', 'user6.rules')]
        for path in rules:
            path.write_text('original administrator rule\n')
        original = [path.read_bytes() for path in rules]
        result = f.run_tool('restore', archive, UFW_STATE='active', SCOPED_EFFECTS='1',
                            FAIL_HEALTH_SERVICE='mtr-backend', FAIL_ONCE='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(['ufw', 'allow', '853/tcp', 'comment', '3x-ui-auto-nginx'], f.commands())
        self.assertIn(['ufw', 'reload'], f.commands())
        self.assertIn('Previous managed state/service states restored and checked', result.stderr)
        self.assertEqual([path.read_bytes() for path in rules], original)
        self.assertEqual(main.read_bytes(), before_main)
        self.assertEqual(os.getxattr(main, 'user.fixture'), b'rollback metadata')
        self.assertFalse(dot.exists())
        self.assertEqual((foreign.read_text(), foreign.stat().st_ino), ('# administrator\n', inode))

    def test_dot_restore_respects_admin_ufw_rule_and_warns_last(self):
        f = self.fixture
        archive, dot, _ = self.dot_archive()
        for action in ('deny', 'reject', 'limit'):
            with self.subTest(action=action):
                (f.root/'commands').unlink(missing_ok=True)
                dot.unlink(missing_ok=True)
                # Capture the exact administrator rule separately from additions to other ports.
                rules = [f.path('/etc/ufw/'+name) for name in ('user.rules', 'user6.rules')]
                existing = action+' 853/tcp # administrator\n'
                for path in rules:
                    path.write_text(existing)
                result = f.run_tool('restore', archive, merge_output=True,
                                    UFW_ADDED=f"ufw {action} 853/tcp comment 'administrator'",
                                    UFW_STATE='active', SCOPED_EFFECTS='1')
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertIn('Restore completed successfully.', result.stdout)
                self.assertTrue(dot.is_file())
                self.assertFalse(any(c[:3]==['ufw','allow','853/tcp'] for c in f.commands()))
                self.assertTrue(all(path.read_text().startswith(existing) for path in rules))
                warning = result.stdout.strip().splitlines()[-1]
                self.assertIn('Private DNS' if action == 'limit' else 'firewall rule blocks 853/tcp', warning)
                self.assertIn(f'ufw delete {action} 853/tcp', warning)
                self.assertIn('ufw allow 853/tcp', warning)

    def test_legacy_and_clientid_archives_restore_without_upgrading_state(self):
        import hashlib
        f=self.fixture
        for legacy, doh_path, variant in ((True, None, ''), (False, None, 'pre-ip-headers'),
                                          (False, 'dns-AbCdEf123456', 'pre-ip-headers'), (False, 'dns-AbCdEf123456', '')):
            with self.subTest(legacy=legacy, doh_path=doh_path, variant=variant):
                self.install_fixture(legacy=legacy, doh_path=doh_path, variant=variant)
                snippet=f.path('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf')
                metadata=f.path('/opt/AdGuardHome/managed.json')
                saved={path:path.read_bytes() for path in (snippet,
                    metadata,
                    f.path('/opt/AdGuardHome/AdGuardHome.yaml'),
                    f.path('/usr/local/lib/3x-ui-pro/managed-adguard.sh'))}
                if not legacy:self.assertIn(b'location ~',saved[snippet])
                archive=f.backup();digest=hashlib.sha256(archive.read_bytes()).digest()
                self.assertIn(f'location = /{doh_path or "dns-query"} {{'.encode(), saved[snippet])
                for _ in range(2):
                    result=f.run_tool('restore',archive)
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    self.assertEqual({path:path.read_bytes() for path in saved},saved)
                    self.assertEqual(hashlib.sha256(archive.read_bytes()).digest(),digest)
                archive.unlink()

    def test_80_and_101_backup_restore_preserve_initial_version_yaml_and_data(self):
        import hashlib
        f = self.fixture
        trusted_script = f.script.read_text()
        for version in ('v0.107.80', 'v1.0.1'):
            with self.subTest(version=version):
                self.install_fixture(doh_path='dns-AbCdEf123456')
                binary = BINARY.replace('v0.107.79', version)
                digest = hashlib.sha256(binary.encode()).hexdigest()
                f.write('/opt/AdGuardHome/AdGuardHome', binary, 0o755)
                f.write('/opt/AdGuardHome/AdGuardHome.sig', 'fixture-signature', 0o600)
                f.write('/opt/AdGuardHome/AdGuardHome-public.gpg', 'fixture-key', 0o600)
                f.script.write_text(trusted_script.replace(LEGACY_FIXTURE_BINARY_SHA, digest))
                helper = f.path('/usr/local/lib/3x-ui-pro/managed-adguard.sh')
                helper.write_text(helper.read_text().replace(LEGACY_FIXTURE_BINARY_SHA, digest))
                metadata = f.path('/opt/AdGuardHome/managed.json')
                metadata.write_text(json.dumps({**json.loads(metadata.read_text()), 'version':version}))
                yaml = f.path('/opt/AdGuardHome/AdGuardHome.yaml')
                yaml.write_text(yaml.read_text()+'  # custom YAML preserved\ndns_user_fixture: preserved\n')
                paths = (metadata, yaml, f.path('/opt/AdGuardHome/AdGuardHome'), f.path('/opt/AdGuardHome/data/querylog.json'))
                expected = {p:p.read_bytes() for p in paths}
                archive = f.backup()
                with tarfile.open(archive) as saved:
                    self.assertEqual(json.load(saved.extractfile('meta.json'))['adguard_version'],version)
                f.path('/opt/AdGuardHome/data/querylog.json').write_text('changed')
                result = f.run_tool('restore',archive)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertEqual({p:p.read_bytes() for p in paths},expected)
                archive.unlink()

    def test_absent_metadata_and_restore_remove_target_adguard(self):
        f=self.fixture;archive=f.backup()
        with tarfile.open(archive) as tar:
            self.assertIs(json.load(tar.extractfile('meta.json'))['adguard_home'],False)
            self.assertFalse(any('/opt/AdGuardHome' in m.name for m in tar))
        self.install_fixture()
        r=f.run_tool('restore',archive)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertFalse(f.path('/opt/AdGuardHome').exists())
        self.assertFalse(f.path('/etc/systemd/system/AdGuardHome.service').exists())
        self.assertFalse(f.path('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf').exists())
        self.assertFalse(any(c[:3]==['ufw','allow','853/tcp'] for c in f.commands()))
        self.assertNotIn('binary -c', (self.root/'binary-calls').read_text() if (self.root/'binary-calls').exists() else '')

    def target_archives(self):
        plain = self.fixture.backup()
        plain = plain.rename(plain.with_suffix('.without-agh'))
        self.install_fixture()
        return plain, self.fixture.backup()

    def install_override(self):
        path='/etc/systemd/system/AdGuardHome.service.d/local.conf'
        self.fixture.write(path,
                           '[Service]\nExecStart =\nExecStart = /bin/sleep 600\n')
        return self.fixture.path(path)

    def set_agh_state(self, name, value):
        path=self.root/name
        path.write_text(json.dumps({**json.loads(path.read_text()),'AdGuardHome':value}))

    def service_policy(self):
        return [json.loads((self.root/name).read_text()) for name in ('services.json','enabled.json')]

    def agh_actions(self):
        return [c[1] for c in self.fixture.commands() if c[0]=='systemctl' and
                (c[1]=='daemon-reload' or (c[-1]=='AdGuardHome' and
                 c[1] in ('start','restart','stop','enable','disable')))]

    def test_restore_refuses_independent_adguard_before_mutation(self):
        f = self.fixture
        archives = self.target_archives()
        self.trace_mutation_boundaries()
        agh = f.path('/opt/AdGuardHome')
        meta = agh/'managed.json'
        unit = f.path('/etc/systemd/system/AdGuardHome.service')
        helper = f.path('/usr/local/lib/3x-ui-pro/managed-adguard.sh')
        snippet = f.path('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf')
        drop = f.path('/etc/systemd/system/AdGuardHome.service.d/local.conf')
        def snapshot():
            protected = [unit, drop, helper, self.root/'services.json', self.root/'enabled.json']
            for directory in (agh, f.path('/etc/nginx'), f.path('/etc/x-ui')):
                protected.extend(p for p in directory.rglob('*') if p.is_file())
            return {p: (p.stat().st_ino, p.read_bytes()) for p in protected if p.exists()}
        for incoming, archive in enumerate(archives):
            for case, diagnostic in (('directory','managed.json'), ('missing','managed.json'),
                                     ('empty','managed.json'), ('corrupt','managed.json'),
                                     ('mismatch','AdGuardHome.yaml'), ('unit','ExecStart'), ('drop','ExecStart'),
                                     ('route','adguard.conf'), ('missing-data','managed.json')):
                with self.subTest(incoming=incoming, case=case):
                    self.install_fixture()
                    if case in ('directory', 'missing'):
                        meta.unlink()
                    if case == 'directory':
                        for file in (unit, snippet, helper, agh/'AdGuardHome', agh/'AdGuardHome.yaml'):
                            file.unlink()
                        for name in ('services.json','enabled.json'):
                            path = self.root/name
                            records = json.loads(path.read_text())
                            del records['AdGuardHome']
                            path.write_text(json.dumps(records))
                    else:
                        helper.write_text('touch "$ROOT/unknown-executed"\n')
                        (agh/'AdGuardHome').write_text('#!/bin/sh\ntouch "$ROOT/unknown-executed"\n')
                    if case == 'empty': meta.write_bytes(b'')
                    if case == 'corrupt': meta.write_bytes(b'{')
                    if case == 'mismatch':
                        meta.write_text(json.dumps({**json.loads(meta.read_text()), 'dns_port': 18083}))
                    (self.root/'mutation-trace').unlink(missing_ok=True)
                    drop.unlink(missing_ok=True)
                    if case == 'drop': self.install_override()
                    if case == 'unit': unit.write_text('ExecStart=/opt/independent/AdGuardHome\n')
                    if case == 'route': snippet.write_text('# independent route\n')
                    if case == 'missing-data':
                        shutil.rmtree(agh)
                        for name, value in (('services.json','inactive'), ('enabled.json',False)):
                            path = self.root/name
                            path.write_text(json.dumps({**json.loads(path.read_text()), 'AdGuardHome':value}))
                    before = snapshot()
                    (self.root/'commands').write_text('')
                    result = f.run_tool('restore', archive)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(diagnostic, result.stderr)
                    self.assertNotIn('/bin/sleep', result.stdout+result.stderr)
                    self.assertFalse((self.root/'unknown-executed').exists())
                    self.assertFalse((self.root/'mutation-trace').exists())
                    self.assertFalse(any('/opt/independent/' in arg for c in f.commands() for arg in c))
                    self.assertFalse(any(c[:2] in (['systemctl','stop'], ['systemctl','disable'])
                                         for c in f.commands()))
                    self.assertTrue(before == snapshot(), 'Unowned target changed')
                    self.assertFalse((archive.parent/'.restore-pending').exists())

    def test_retry_refuses_already_active_foreign_agh(self):
        self.check_service_retry(True, True, True, True)

    def test_retry_does_not_stop_foreign_agh(self):
        self.check_service_retry(False, True, True, True)

    def test_retry_does_not_enable_foreign_agh(self):
        self.check_service_retry(False, True, False, False)

    def test_retry_does_not_disable_foreign_agh(self):
        self.check_service_retry(False, False, False, True)

    def check_service_retry(self, was_active, was_enabled, active, enabled):
        f=self.fixture
        archive=f.backup()
        self.install_fixture(active=was_active,legacy=True)
        self.set_agh_state('enabled.json',was_enabled)
        old=self.service_policy()
        drop=self.stage_override()
        pending=f.interrupt_restore(archive,'    preflight_target_adguard\n    write_restore_phase replacing 0')
        self.assertTrue(pending.read_text().startswith('services ') and drop.exists())
        snapshot,=archive.parent.glob('.rollback-*')
        self.assertTrue((snapshot/'ready').exists())
        self.assertEqual(self.service_policy()[0]['AdGuardHome'],'inactive')
        self.assertEqual(self.agh_actions().count('stop'),int(was_active))
        self.set_agh_state('services.json','active' if active else 'inactive')
        self.set_agh_state('enabled.json',enabled)
        # New writes after the snapshot must survive both refusal and retry.
        db=f.path('/etc/x-ui/x-ui.db')
        writer=sqlite3.connect(db)
        self.addCleanup(writer.close)
        writer.execute('PRAGMA journal_mode=WAL')
        writer.execute('CREATE TABLE late_write(value TEXT)')
        writer.execute("INSERT INTO late_write VALUES ('keep')")
        writer.commit()
        f.write('/etc/nginx/late.conf','# keep')
        protected=[db,Path(str(db)+'-wal'),f.path('/etc/nginx/nginx.conf'),f.path('/etc/nginx/late.conf'),
                   f.path('/opt/AdGuardHome/data/querylog.json'),archive]
        def files():
            return [(p.stat().st_ino,p.read_bytes()) for p in protected]
        before=files()
        journal=pending.read_bytes()
        saved=(snapshot/'snapshot.sha256').read_bytes()
        disputed=self.service_policy()
        for disk_changed in (True,False):
            if not disk_changed:
                drop.write_text('[Service]\nWorkingDirectory=/tmp\n')
            (self.root/'commands').write_text('')
            result=f.run_tool('recover-restore')
            self.assertEqual((result.returncode,'completed and verified' in result.stdout+result.stderr,
                              pending.exists(),(snapshot/'ready').exists(),self.agh_actions()),(1,False,True,True,[]))
            self.assertIn('ExecStart',result.stderr)
            self.assertIn('recover-restore',result.stderr)
            self.assertNotIn('/bin/sleep',result.stdout+result.stderr)
            self.assertTrue(pending.read_bytes()==journal and (snapshot/'snapshot.sha256').read_bytes()==saved)
            self.assertTrue(files()==before)
            current=self.service_policy()
            for target,actual,foreign in zip(old,current,disputed):
                self.assertEqual(actual,{**target,'AdGuardHome':foreign['AdGuardHome']})
        (self.root/'loaded-override').unlink()
        (self.root/'commands').write_text('')
        result=f.run_tool('recover-restore')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('completed and verified',result.stdout)
        self.assertEqual(self.service_policy(),old)
        expected=[] if was_active==active else ['stop']
        if was_enabled!=enabled: expected.append('enable' if was_enabled else 'disable')
        self.assertEqual(self.agh_actions(),expected)
        self.assertFalse(pending.exists() or snapshot.exists())
        self.assertTrue(files()==before)
        (self.root/'commands').write_text('')
        self.assertEqual(f.run_tool('recover-restore').returncode,0)
        self.assertEqual(self.agh_actions(),[])
        self.assertEqual(self.service_policy(),old)
        self.assertTrue(files()==before)

    def stage_override(self, *, loaded=True, copying=None, extra=''):
        f=self.fixture
        drop=self.install_override()
        drop.rename(self.root/'override')
        start='collect_path() {' if copying else 'snapshot_restore_target() {'
        inject='\n    mv "$ROOT/override" "$ROOT/etc/systemd/system/AdGuardHome.service.d/local.conf"'
        if loaded:
            inject+='\n    echo "/bin/sleep 600" > "$ROOT/loaded-override"'
        if copying:
            inject=f'\n    if [[ $1 == "$ROOT{copying}" ]]; then'+inject+extra+'\n    fi'
        f.script.write_text(f.script.read_text().replace(start,start+inject))
        return drop

    def test_override_while_snapshotting_returns_previous_services(self):
        self.check_late_override()

    def test_loaded_override_during_snapshot_never_starts_on_rollback(self):
        self.check_late_override(loaded=True)

    def test_interrupted_snapshot_rechecks_agh_before_start(self):
        self.check_late_override(loaded=True, interrupted=True)

    def test_override_during_restore_stop_returns_previous_services(self):
        self.check_late_override(during_stop=True)

    def check_late_override(self, during_stop=False, loaded=False, interrupted=False):
        f=self.fixture
        archive=f.backup()
        self.install_fixture()
        if during_stop:
            drop=self.install_override()
            drop.rename(self.root/'override')
            controller=f.bin/'systemctl'
            controller.write_text(controller.read_text().replace(
                "if command in ('start', 'stop'):",
            """if command == 'stop' and service == 'x-ui':
        (root/'override').rename(root/'etc/systemd/system/AdGuardHome.service.d/local.conf')
    if command in ('start', 'stop'):"""))
        else:
            drop=self.stage_override(loaded=loaded)
        protected=[f.path(p) for p in ('/etc/x-ui/x-ui.db','/etc/nginx/nginx.conf',
                                        '/opt/AdGuardHome/data/querylog.json')]
        before=[p.read_bytes() for p in protected]
        old=self.service_policy()
        (self.root/'commands').write_text('')
        if interrupted:
            f.interrupt_restore(archive,'    preflight_target_adguard\n    write_restore_phase replacing 0')
            result=f.run_tool('recover-restore')
        else:
            result=f.run_tool('restore',archive)
        self.assertTrue(drop.is_file())
        self.assertNotEqual(result.returncode,0)
        self.assertIn('ExecStart',result.stderr)
        self.assertEqual(any(c[:3]==['systemctl','stop','AdGuardHome'] for c in f.commands()),not during_stop)
        self.assertTrue(before==[p.read_bytes() for p in protected])
        pending=archive.parent/'.restore-pending'
        if not during_stop:
            self.assertFalse((self.root/'overridden-command-started').exists(),'Started the loaded foreign command')
            self.assertFalse(any(c[:3]==['systemctl','start','AdGuardHome'] for c in f.commands()))
            self.assertNotIn('Previous managed state/service states restored and checked',result.stderr)
            self.assertNotIn('/bin/sleep',result.stderr)
            self.assertTrue(pending.read_text().startswith('services '))
            paused=[{**old[0],'AdGuardHome':'inactive'},old[1]]
            self.assertEqual(self.service_policy(),paused)
            drop.unlink()
            if loaded:
                # Fixing the file alone has not yet changed systemd's command.
                retry=f.run_tool('recover-restore')
                self.assertNotEqual(retry.returncode,0)
                self.assertIn('ExecStart',retry.stderr)
                self.assertFalse((self.root/'overridden-command-started').exists())
                self.assertTrue(pending.exists())
                self.assertEqual(self.service_policy(),paused)
                (self.root/'loaded-override').unlink()
            retry=f.run_tool('recover-restore')
            self.assertEqual(retry.returncode,0,retry.stderr)
            self.assertEqual(f.commands().count(['systemctl','start','AdGuardHome']),1)
            self.assertTrue(before==[p.read_bytes() for p in protected])
        self.assertEqual(old,self.service_policy())
        self.assertFalse(pending.exists())

    def test_restore_accepts_absent_stopped_and_incomplete_owned_adguard(self):
        f = self.fixture
        plain, with_agh = self.target_archives()
        unit = f.path('/etc/systemd/system/AdGuardHome.service')
        for archive in (plain, with_agh):
            for case in ('historical','stopped','legacy-without-unit','before-unit','absent'):
                with self.subTest(archive_has_agh=archive==with_agh, case=case):
                    self.install_fixture(active=case=='historical',
                                         legacy=case in ('historical','stopped','legacy-without-unit'))
                    if case != 'historical':
                        enabled = self.root/'enabled.json'
                        enabled.write_text(json.dumps({**json.loads(enabled.read_text()), 'AdGuardHome':False}))
                    with f.path('/opt/AdGuardHome/AdGuardHome.yaml').open('a') as out:
                        out.write('filtering:\n  protection_enabled: false\n')
                    if case in ('legacy-without-unit','before-unit','absent'):
                        unit.unlink()
                    if case in ('before-unit','absent'):
                        f.path('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf').unlink()
                    if case == 'absent':
                        shutil.rmtree(f.path('/opt/AdGuardHome'))
                        f.path('/usr/local/lib/3x-ui-pro/managed-adguard.sh').unlink()
                    result = f.run_tool('restore', archive)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(unit.exists(), archive == with_agh)
                    self.assertEqual(f.path('/opt/AdGuardHome').exists(), archive == with_agh)

    def test_rollback_owner_check_does_not_use_incoming_helper(self):
        f=self.fixture
        self.install_fixture()
        helper=f.path('/usr/local/lib/3x-ui-pro/managed-adguard.sh')
        helper.write_text(helper.read_text().replace('agh_config() {',
            'agh_config() {\n    if [[ ${1:-} == ownership ]]; then touch "$ROOT/archived-check"; return 1; fi'))
        archive=f.backup()
        self.install_fixture(legacy=True)
        original=helper.read_bytes()
        result=f.run_tool('restore',archive,FAIL_HEALTH_SERVICE='mtr-backend',FAIL_ONCE='1')
        self.assertNotEqual(result.returncode,0)
        self.assertFalse((self.root/'archived-check').exists())
        self.assertIn('Previous managed state/service states restored and checked',result.stderr)
        self.assertTrue(helper.read_bytes()==original)
        self.assertEqual(json.loads((self.root/'services.json').read_text())['AdGuardHome'],'active')
        self.assertFalse((archive.parent/'.restore-pending').exists())

    def test_interruption_after_adguard_cleanup_uses_journal(self):
        f = self.fixture
        for archive in self.target_archives():
            with self.subTest(archive=archive.suffix):
                self.install_fixture()
                f.write('/opt/AdGuardHome/data/operator-data','keep')
                pending = f.interrupt_restore(archive, "    stage 'Stopping services and restoring managed state'")
                self.assertFalse(f.path('/opt/AdGuardHome').exists())
                self.assertTrue(pending.is_file())
                result = f.run_tool('recover-restore')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(pending.exists())
                self.assertEqual(f.path('/opt/AdGuardHome/data/operator-data').read_text(), 'keep')
                self.assertEqual(json.loads((self.root/'services.json').read_text())['AdGuardHome'], 'active')
                result = f.run_tool('restore', archive)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_stopped_adguard_restore_never_starts_it_and_preserves_data(self):
        f=self.fixture;self.install_fixture(active=False)
        enabled=json.loads((self.root/'enabled.json').read_text());enabled['AdGuardHome']=False
        (self.root/'enabled.json').write_text(json.dumps(enabled))
        archive=f.backup();original=archive.read_bytes()
        for _ in range(2):
            states=json.loads((self.root/'services.json').read_text());states['AdGuardHome']='active'
            (self.root/'services.json').write_text(json.dumps(states))
            (self.root/'commands').write_text('');(self.root/'binary-calls').write_text('')
            result=f.run_tool('restore',archive)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(json.loads((self.root/'services.json').read_text())['AdGuardHome'],'inactive')
            self.assertFalse(json.loads((self.root/'enabled.json').read_text())['AdGuardHome'])
            self.assertNotIn(['systemctl','start','AdGuardHome'],f.commands())
            self.assertNotIn(['systemctl','enable','--now','AdGuardHome'],f.commands())
            self.assertNotIn('-s install',(self.root/'binary-calls').read_text(),
                             'Official AGH -s install starts its service as a side effect')
            self.assertEqual(f.path('/opt/AdGuardHome/data/querylog.json').read_text(),'persistent query state')
            self.assertTrue(f.path('/etc/systemd/system/AdGuardHome.service').is_file())
            self.assertEqual(archive.read_bytes(),original)

    def check_restore_workdir(self, legacy):
        f = self.fixture
        self.install_fixture(legacy=legacy)
        if legacy:
            # Freeze the old install behaviour independently of today's helper.
            with f.path('/usr/local/lib/3x-ui-pro/managed-adguard.sh').open('a') as helper:
                helper.write("""
agh_install_service() {
    "$AGH_DIR/AdGuardHome" -c "$AGH_DIR/AdGuardHome.yaml" -w "$AGH_DIR" --no-check-update -s install &&
        systemctl daemon-reload && agh_unit && systemctl enable --now AdGuardHome
}
""")
        self.set_agh_state('enabled.json', False)
        archive = f.backup()
        with tempfile.TemporaryDirectory(dir=self.root) as launch:
            result = f.run_tool('restore', archive, cwd=launch)
            self.assertEqual(result.returncode, 0, result.stderr)
        result = f.run_tool('backup', '--json')
        self.assertEqual(result.returncode, 0, result.stderr)
        unit = f.path('/etc/systemd/system/AdGuardHome.service').read_text()
        self.assertIn(f'WorkingDirectory={self.root}/opt/AdGuardHome', unit.splitlines())
        self.assertNotEqual(json.loads(result.stdout)['archive'], str(archive))
        self.assertEqual([s['AdGuardHome'] for s in self.service_policy()], ['active', False])
        self.assertFalse((archive.parent/'.restore-pending').exists())

    def test_restore_workdir_survives_launch_directory_removal(self):
        self.check_restore_workdir(False)

    def test_legacy_restore_workdir_survives_launch_directory_removal(self):
        self.check_restore_workdir(True)

    def test_backup_missing_workdir_refuses_before_pauses(self):
        self.install_fixture()
        f = self.fixture
        before = self.service_policy()
        missing = str(self.root/'private launch')
        result = f.run_tool('backup', '--json', SHOW_WORKDIR=missing)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('AdGuard Home working directory is missing', result.stderr)
        self.assertIn('Рабочий каталог AdGuard Home отсутствует', result.stderr)
        self.assertNotIn(missing, result.stderr)
        self.assertEqual(result.stdout, '')
        self.assertEqual(self.service_policy(), before)
        self.assertFalse(any(c[:2] == ['systemctl','stop'] for c in f.commands()))
        self.assertFalse(f.path('/var/backups/x-ui').exists())

    def test_backup_allows_optional_or_uncertain_workdir(self):
        f = self.fixture
        missing = str(self.root/'missing')
        f.backup(SHOW_WORKDIR=missing)
        self.install_fixture(active=False)
        f.backup(SHOW_WORKDIR=missing)
        self.assertFalse(any('WorkingDirectory' in c for c in f.commands()))
        self.set_agh_state('services.json', 'active')
        loop = self.root/'loop'
        loop.symlink_to(loop)
        for value, status in ((str(self.root),0), ('!'+missing,0), ('-'+missing,0), ('',0),
                              (missing,1), (missing+'\n/other',0), ('~',0), (str(loop),0)):
            with self.subTest(value=value, status=status):
                f.backup(SHOW_WORKDIR=value, SHOW_WORKDIR_STATUS=str(status))

    def test_agh_start_failure_retains_only_agh_pause(self):
        self.install_fixture()
        f = self.fixture
        store = f.path('/var/backups/x-ui')
        pending = store/'.restore-pending'
        unit = f.path('/etc/systemd/system/AdGuardHome.service')
        original = unit.read_text()
        unit.write_text(original+f'WorkingDirectory={self.root}/missing\n')
        # Property read failed. The actual start still has to honour the unit.
        result = f.run_tool('backup', SHOW_WORKDIR_STATUS='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Cannot restore AdGuardHome after Backup.', result.stderr)
        self.assertEqual(pending.read_text().strip(), 'backup 0 1 0 111')
        self.assertFalse(list(store.glob('*.tar.gz')) or list(store.glob('*.partial')))
        self.assertEqual(self.agh_actions(), ['stop','start'])
        states = self.service_policy()[0]
        self.assertEqual((states['x-ui'],states['certbot.timer'],states['AdGuardHome']),
                         ('active','active','inactive'))
        retry = f.run_tool('recover-restore')
        self.assertNotEqual(retry.returncode, 0)
        for error in (result.stderr, retry.stderr):
            self.assertIn('Service recovery after Backup', error)
            self.assertIn('Возврат служб после Backup', error)
            self.assertNotIn('rollback', error.lower())
            self.assertNotIn('keep the snapshot', error.lower())
        unit.write_text(original)
        self.assertEqual(f.run_tool('recover-restore').returncode, 0)
        self.assertFalse(pending.exists())
        self.assertEqual(self.service_policy()[0]['AdGuardHome'], 'active')

    def test_present_snapshot_order_state_and_workdir(self):
        f=self.fixture
        for active in (True,False):
            self.install_fixture(active);(self.root/'commands').write_text('')
            archive=f.backup();calls=f.commands()
            collect=next(i for i,c in enumerate(calls) if c[:2]==['cp','-a'] and str(f.path('/opt/AdGuardHome')) in c)
            if active:
                self.assertLess(calls.index(['systemctl','stop','AdGuardHome']),collect)
                self.assertGreater(calls.index(['systemctl','start','AdGuardHome']),collect)
            else:self.assertNotIn(['systemctl','start','AdGuardHome'],calls)
            self.assertEqual(json.loads((self.root/'services.json').read_text())['AdGuardHome'],'active' if active else 'inactive')
            with tarfile.open(archive) as tar:
                meta=json.load(tar.extractfile('meta.json'))
                self.assertIs(meta['adguard_home'],True);self.assertEqual(meta['adguard_version'],'v0.107.79')
                self.assertEqual(meta['adguard_arch'],'amd64')
                self.assertIn('files/' + str(f.path('/opt/AdGuardHome/data/querylog.json')).lstrip('/'),tar.getnames())
                self.assertNotIn('files/' + str(f.path('/etc/systemd/system/AdGuardHome.service')).lstrip('/'),tar.getnames())
            archive.unlink()

    def test_backup_override_during_runtime_copy_precedes_agh_pause(self):
        f=self.fixture
        self.install_fixture()
        before=self.service_policy()
        drop=self.stage_override(copying='/etc/x-ui')
        (self.root/'commands').write_text('')
        result=f.run_tool('backup')
        self.assertTrue(drop.exists())
        self.assertIn(['systemctl','stop','x-ui'],f.commands())
        self.assertEqual((result.returncode,self.agh_actions()),(1,[]))
        self.assertIn('ExecStart',result.stderr)
        self.assertEqual(self.service_policy(),before)
        self.assertFalse(f.path('/var/backups/x-ui/.restore-pending').exists())
        self.assertFalse(list(f.path('/var/backups/x-ui').glob('*.tar.gz')))

    def test_xui_policy_before_agh_pause(self):
        self.fixture.check_xui_copy_matrix(with_agh=True)

    def test_xui_journal_failure_resumes_certbot_timer(self):
        for command, arguments, xui_pending in (
            ('mktemp', '$BACKUP_STORE/.restore-pending.XXXXXX', '1'),
            ('sync', '-f -- $BACKUP_STORE', '0'),
        ):
            with self.subTest(command=command):
                host = self.fixture.backup_with_agh()
                f = host.fixture
                old = f.backup()
                store = old.parent
                pending = store/'.restore-pending'
                db = f.path('/etc/x-ui/x-ui.db')
                with sqlite3.connect(db) as conn:
                    self.assertGreater(conn.execute('SELECT count(*) FROM clients').fetchone()[0], 0)
                original = old.read_bytes(), db.read_bytes()
                before = host.service_policy()
                for unit in ('x-ui', 'AdGuardHome', 'certbot.timer'):
                    self.assertEqual(before[0][unit], 'active')
                (f.root/'commands').write_text('')
                # Fail once at the journal write following the verified panel start.
                f.script.write_text(f.script.read_text() + f"""
{command}() {{
    if [[ $* == "{arguments}" && ! -e "$ROOT/fault" ]] &&
       grep -Fxq '["systemctl", "start", "x-ui"]' "$ROOT/commands"; then
        cat "$BACKUP_STORE/.restore-pending" > "$ROOT/fault"
        echo '["fault", "{command}"]' >> "$ROOT/commands"
        return 1
    fi
    command {command} "$@"
}}
""")
                result = f.run_tool('backup')
                calls = f.commands()
                fault = ['fault', command]
                self.assertEqual(calls.count(fault), 1)
                index = calls.index(fault)
                start = ['systemctl', 'start', 'x-ui']
                self.assertEqual(calls[index-2:index], [start, ['systemctl', 'is-active', '--quiet', 'x-ui']])
                self.assertEqual(calls.count(start), 1)
                self.assertTrue((f.root/'fault').read_text().startswith(f'backup {xui_pending} 0 1 '))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Cannot record Backup service recovery for x-ui', result.stderr)
                self.assertNotIn('Backup completed', result.stdout)
                self.assertEqual(list(store.glob('*.tar.gz')), [old])
                self.assertFalse(list(store.glob('*.partial')))
                self.assertTrue((old.read_bytes(), db.read_bytes()) == original)
                self.assertEqual(host.agh_actions(), [])
                self.assertEqual(host.service_policy()[0]['x-ui'], 'active')
                self.assertEqual(host.service_policy()[0]['certbot.timer'], 'active')
                self.assertEqual(calls.count(['systemctl', 'start', 'certbot.timer']), 1)
                self.assertEqual(host.service_policy(), before)
                self.assertFalse(pending.exists())
                self.assertEqual(f.run_tool('backup').returncode, 0)
                new, = set(store.glob('*.tar.gz')) - {old}
                self.assertEqual(new.stat().st_mode & 0o777, 0o600)
                self.assertEqual(f.run_tool('inspect', new).returncode, 0)
                self.assertTrue(old.read_bytes() == original[0])

    def test_failed_xui_start_retains_only_xui_pause(self):
        self.install_fixture()
        f = self.fixture
        store = f.path('/var/backups/x-ui')
        pending = store/'.restore-pending'
        result = f.run_tool('backup', FAIL_XUI_START='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Cannot restore x-ui', result.stderr)
        self.assertNotIn('Backup completed', result.stdout)
        self.assertFalse(list(store.glob('*.tar.gz')) or list(store.glob('*.partial')))
        self.assertEqual(f.commands().count(['systemctl', 'start', 'x-ui']), 1)
        self.assertTrue(pending.read_text().startswith('backup 1 0 0 '))
        self.assertEqual(self.agh_actions(), [])
        self.assertEqual(self.service_policy()[0]['certbot.timer'], 'active')
        self.assertEqual(f.run_tool('recover-restore').returncode, 0)
        self.assertFalse(pending.exists())
        self.assertEqual(self.service_policy()[0]['x-ui'], 'active')

    def test_backup_observes_admin_disable_while_copying(self):
        f=self.fixture
        self.install_fixture()
        (self.root/'changed-policy').write_text(json.dumps({**self.service_policy()[1],'AdGuardHome':False}))
        f.script.write_text(f.script.read_text().replace('collect_path() {','''collect_path() {
    if [[ $1 == "$ROOT/opt/AdGuardHome" ]]; then cp "$ROOT/changed-policy" "$ROOT/enabled.json"; fi'''))
        (self.root/'commands').write_text('')
        result=f.run_tool('backup')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(self.agh_actions(),['stop'])
        self.assertIn('Start skipped',result.stderr)
        self.assertEqual(self.service_policy()[0]['AdGuardHome'],'inactive')
        self.assertFalse(self.service_policy()[1]['AdGuardHome'])
        self.assertFalse(f.path('/var/backups/x-ui/.restore-pending').exists())

    def test_backup_conflict_before_publication(self):
        self.check_backup_conflict('copy')

    def test_backup_cleanup_preserves_foreign_agh(self):
        self.check_backup_conflict('failure')

    def test_backup_recovery_after_kill_preserves_foreign_agh(self):
        self.check_backup_conflict('kill')

    def check_backup_conflict(self,mode):
        for active in (False,True):
            with self.subTest(active=active):
                host=AdGuardBackup('runTest')
                host.setUp()
                self.addCleanup(host.doCleanups)
                host.backup_conflict(mode,active)

    def backup_conflict(self,mode,active):
        f=self.fixture
        archive=f.backup()
        store=archive.parent
        pending=store/'.restore-pending'
        self.install_fixture(legacy=True)
        helper=f.path('/usr/local/lib/3x-ui-pro/managed-adguard.sh')
        helper.write_text(helper.read_text().replace('agh_config() {',
            'agh_config() {\n    if [[ ${1:-} == ownership ]]; then touch "$ROOT/installed-check"; return 1; fi'))
        data=f.path('/opt/AdGuardHome/data/querylog.json')
        protected=[archive,data,helper,f.path('/etc/x-ui/x-ui.db'),f.path('/etc/nginx/nginx.conf')]
        before=[p.read_bytes() for p in protected]
        old=self.service_policy()
        source=f.script.read_text()
        extra=''
        if active:
            (self.root/'restarted').write_text(json.dumps({**old[0],'certbot.timer':'inactive'}))
            extra+='\n        cp "$ROOT/restarted" "$ROOT/services.json"'
        if mode=='kill':
            extra+='\n        kill -KILL "$BASHPID"'
        drop=self.stage_override(copying='/opt/AdGuardHome',extra=extra)
        (self.root/'commands').write_text('')
        result=f.run_tool('backup','--json',FAIL_AGH_COPY='1' if mode=='failure' else '')
        f.script.write_text(source)
        self.assertTrue(drop.is_file())
        self.assertIn(['systemctl','stop','AdGuardHome'],f.commands())
        if mode=='kill':
            self.assertEqual(result.returncode,-signal.SIGKILL)
            self.assertTrue(pending.exists())
            result=f.run_tool('recover-restore')
        actions=self.agh_actions()
        self.assertEqual((result.returncode,'completed' in result.stdout+result.stderr,pending.exists(),
                          actions,len(list(store.glob('*.tar.gz')))),(1,False,True,['stop'],1))
        self.assertIn('ExecStart',result.stderr)
        self.assertIn('recover-restore',result.stderr)
        self.assertFalse(result.stdout.strip(),'No machine-readable archive on failed Backup')
        self.assertFalse((self.root/'installed-check').exists())
        self.assertFalse((self.root/'overridden-command-started').exists())
        self.assertNotIn('/bin/sleep',result.stdout+result.stderr)
        self.assertTrue(pending.read_text().startswith('backup 0 1 0 '))
        self.assertFalse(list(store.glob('*.partial')))
        paused=[{**old[0],'AdGuardHome':'active' if active else 'inactive'},old[1]]
        self.assertEqual(self.service_policy(),paused)
        drop.unlink()
        (self.root/'commands').write_text('')
        retry=f.run_tool('recover-restore')
        self.assertNotEqual(retry.returncode,0)
        self.assertIn('ExecStart',retry.stderr)
        self.assertTrue(pending.exists())
        self.assertEqual(self.agh_actions(),[])
        self.assertEqual(self.service_policy(),paused)
        (self.root/'loaded-override').unlink()
        result=f.run_tool('recover-restore')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertFalse(pending.exists())
        self.assertEqual(self.service_policy(),old)
        self.assertEqual(f.run_tool('recover-restore').returncode,0)
        changes=[c for c in f.commands() if c[0]=='systemctl' and c[1] in ('start','stop','enable','disable','restart','daemon-reload')]
        self.assertEqual(changes,[] if active else [['systemctl','start','AdGuardHome']])
        self.assertFalse(any(c[0] in ('wget','curl') for c in f.commands()))
        self.assertTrue([p.read_bytes() for p in protected]==before)

    def test_backup_failure_recovers_adguard_and_certbot_timer(self):
        f=self.fixture;self.install_fixture()
        r=f.run_tool('backup',FAIL_AGH_COPY='1')
        self.assertNotEqual(r.returncode,0)
        self.assertNotIn('Backup completed successfully.',r.stdout)
        state=json.loads((self.root/'services.json').read_text())
        self.assertEqual(state['AdGuardHome'],'active');self.assertEqual(state['certbot.timer'],'active')
        self.assertFalse(list(f.path('/var/backups/x-ui').glob('*.tar.gz')))

    def test_partial_state_and_conditional_archive_validation(self):
        f=self.fixture
        f.write('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf','partial')
        r=f.run_tool('backup');self.assertNotEqual(r.returncode,0);self.assertNotIn('Backup completed successfully.',r.stdout)
        f.path('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf').unlink()
        archive=f.backup()
        file=tarfile.TarInfo('files/' + str(f.path('/opt/AdGuardHome/unexpected')).lstrip('/'));file.size=3
        bad=f.changed_archive(archive,extra=file)
        r=f.run_tool('restore',bad);self.assertNotEqual(r.returncode,0);self.assertIn('prohibited',r.stderr)
        # Keep this legacy-v3 case focused on missing AGH files, not mismatched service metadata.
        bad=f.changed_archive(archive,metadata={'adguard_home':True,'adguard_version':'v0.107.79','adguard_arch':'amd64'},
                              omit_metadata=('service_states',))
        r=f.run_tool('restore',bad);self.assertNotEqual(r.returncode,0);self.assertIn('missing required',r.stderr)
        bad=f.changed_archive(archive,metadata={'adguard_home':'false'})
        r=f.run_tool('restore',bad);self.assertNotEqual(r.returncode,0);self.assertIn('boolean',r.stderr)

    def staged_archive(self, archive, replacements):
        target = self.root / 'staged-test.tar.gz'
        with tarfile.open(archive) as src, tarfile.open(target, 'w:gz') as dst:
            for original in src:
                item = copy.copy(original)
                data = src.extractfile(original).read() if original.isfile() else None
                if item.name in replacements:
                    data, mode = replacements[item.name]
                    if isinstance(data, str):
                        data = data.encode()
                    if mode is not None:
                        item.mode = mode
                if data is not None:
                    item.size = len(data)
                dst.addfile(item, io.BytesIO(data) if data is not None else None)
        return target

    def assert_staged_rejection_preserves_target(self, archive, replacements=None, **env):
        f = self.fixture
        # Poison only the archived shell helper: preflight must never source it.
        helper = f.path('/usr/local/lib/3x-ui-pro/managed-adguard.sh').read_text()
        replacements = dict(replacements or {})
        replacements[f.member('/usr/local/lib/3x-ui-pro/managed-adguard.sh')] = (
            'echo untrusted-helper >> "$ROOT/mutation-trace"\n' + helper, None)
        bad = self.staged_archive(archive, replacements)
        protected = ('/opt/AdGuardHome', '/etc/x-ui', '/etc/nginx', '/etc/letsencrypt')
        def snapshot():
            return {str(p): p.read_bytes() for directory in protected
                    for p in f.path(directory).rglob('*') if p.is_file()}
        before = snapshot()
        services = (self.root / 'services.json').read_bytes()
        enabled = (self.root / 'enabled.json').read_bytes()
        (self.root / 'commands').write_text('')
        r = f.run_tool('restore', bad, **env)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn('Restore completed successfully.', r.stdout)
        self.assertFalse((self.root / 'mutation-trace').exists())
        self.assertEqual(snapshot(), before)
        self.assertEqual((self.root / 'services.json').read_bytes(), services)
        self.assertEqual((self.root / 'enabled.json').read_bytes(), enabled)
        self.assertTrue(f.path('/etc/systemd/system/AdGuardHome.service').exists())
        calls = f.commands()
        for service in ('AdGuardHome', 'nginx', 'x-ui', 'mtr-backend', 'certbot.timer'):
            self.assertNotIn(['systemctl', 'stop', service], calls)
        return r

    def trace_mutation_boundaries(self):
        # Execution trace, rather than only asserting source ordering.
        script = self.fixture.script.read_text()
        for name in ('pause_certbot_timer', 'cleanup_adguard', 'replace_managed_state'):
            script = script.replace(name + '() {', name + '() {\n    echo ' + name + ' >> "$ROOT/mutation-trace"')
        self.fixture.script.write_text(script)

    def test_staged_corrupt_config_is_rejected_before_target_mutation(self):
        f = self.fixture
        self.install_fixture()
        archive = f.backup()
        self.trace_mutation_boundaries()
        yaml = f.path('/opt/AdGuardHome/AdGuardHome.yaml').read_text()
        for config in (yaml.replace('schema_version: 34', 'schema_version: 33'),
                       yaml.replace('address: 127.0.0.1:', 'address: 0.0.0.0:'),
                       yaml + 'querylog:\n  dir_path: /tmp/external-querylog\n',
                       yaml + 'statistics:\n  dir_path: /tmp/external-statistics\n'):
            with self.subTest(config=config):
                self.assert_staged_rejection_preserves_target(archive, {
                    f.member('/opt/AdGuardHome/AdGuardHome.yaml'): (config, None)})
        self.assert_staged_rejection_preserves_target(archive, FAIL='config')

    def test_staged_wrong_binary_is_rejected_before_target_mutation(self):
        f = self.fixture
        self.install_fixture()
        archive = f.backup()
        self.trace_mutation_boundaries()
        self.assert_staged_rejection_preserves_target(archive, FAIL='version')
        for binary, mode in (('not an executable format', 0o755), (BINARY, 0o600)):
            with self.subTest(binary=binary, mode=mode):
                self.assert_staged_rejection_preserves_target(archive, {
                    f.member('/opt/AdGuardHome/AdGuardHome'): (binary, mode)})

    def test_staged_metadata_and_snippet_rejected_before_target_mutation(self):
        f = self.fixture
        self.install_fixture()
        archive = f.backup()
        self.trace_mutation_boundaries()
        metadata = json.loads(f.path('/opt/AdGuardHome/managed.json').read_text())
        for key, value in (('version', 'v0.107.78'), ('arch', 's390x'), ('arch', 'invalid'),
                           ('domain', 'bad..example.com'), ('path', 'adg-bad'), ('doh_path', 'dns-query'),
                           ('doh_path', 'dns-AbCdEf123456'),
                           ('web_port', 443), ('dns_port', metadata['web_port'])):
            with self.subTest(key=key, value=value):
                self.assert_staged_rejection_preserves_target(archive, {
                    f.member('/opt/AdGuardHome/managed.json'): (json.dumps({**metadata, key: value}), None)})
        self.assert_staged_rejection_preserves_target(archive, {
            f.member('/opt/AdGuardHome/managed.json'): ('invalid JSON', None)})
        self.assert_staged_rejection_preserves_target(archive, {
            f.member('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf'): ('arbitrary nginx snippet', None)})
        snippet=f.path('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf').read_text()
        self.assert_staged_rejection_preserves_target(archive, {
            f.member('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf'): (snippet.replace('^/dns-query/', '^/'), None)})

    def test_restore_uses_the_same_trusted_static_contract(self):
        from test_personal_backup import SOURCE
        def function(source, name):
            start = source.index(name + '() {')
            end = source.index('\nEOFNG\n}', start) + len('\nEOFNG\n}') if name == 'agh_snippet' else source.index('\n}\n', start) + 2
            return source[start:end]
        for name in ('agh_binary_hash', 'agh_trusted_key', 'agh_verify_binary', 'agh_binary', 'agh_config', 'agh_unit', 'agh_snippet'):
            self.assertEqual(function(SOURCE, name), function(HELPER, name))
        start = SOURCE.index('preflight_staged_adguard()')
        preflight = SOURCE[start:SOURCE.index('\n)\n', start) + 2]
        self.assertNotIn('source ', preflight)
        self.assertNotIn('managed-adguard.sh', preflight)

    def test_optimized_staged_public_bind_and_low_ports_preserve_target(self):
        f = self.fixture
        self.install_fixture()
        archive = f.backup()
        self.trace_mutation_boundaries()
        yaml = f.path('/opt/AdGuardHome/AdGuardHome.yaml').read_text()
        metadata = json.loads(f.path('/opt/AdGuardHome/managed.json').read_text())
        variants = [
            {f.member('/opt/AdGuardHome/AdGuardHome.yaml'): (yaml.replace('address: 127.0.0.1:', 'address: 0.0.0.0:'), None)},
            {f.member('/opt/AdGuardHome/AdGuardHome.yaml'): (yaml.replace('    - 127.0.0.1\n', '    - 0.0.0.0\n'), None)},
        ]
        for key, value in (('web_port', 443), ('dns_port', 53)):
            variants.append({f.member('/opt/AdGuardHome/managed.json'): (json.dumps({**metadata, key: value}), None)})
        for invalid in variants:
            with self.subTest(invalid=invalid):
                r = self.assert_staged_rejection_preserves_target(archive, invalid, PYTHONOPTIMIZE='1')
                self.assertIn('configuration/binary contract is invalid', r.stderr)

    def test_staged_malicious_binary_is_not_executed_before_hash_check(self):
        f = self.fixture
        self.install_fixture()
        archive = f.backup()
        self.trace_mutation_boundaries()
        malicious = '#!/bin/bash\ntouch "$ROOT/binary-mutation"\necho "AdGuard Home, version v0.107.79"\n'
        for optimize in ('', '1'):
            with self.subTest(optimize=optimize):
                r = self.assert_staged_rejection_preserves_target(archive, {
                    f.member('/opt/AdGuardHome/AdGuardHome'): (malicious, 0o755)}, PYTHONOPTIMIZE=optimize)
                self.assertIn('executable SHA256 mismatch', r.stderr)
                self.assertFalse((self.root/'binary-mutation').exists())
        # No metadata/helper digest override is accepted by production restore code.
        from test_personal_backup import SOURCE
        start = SOURCE.index('preflight_staged_adguard()')
        preflight = SOURCE[start:SOURCE.index('\n)\n', start) + 2]
        self.assertLess(preflight.index('agh_verify_binary "$ARCH"'), preflight.index('agh_config'))

    def test_verified_fixture_restore_optimized_and_optional_directory_mode(self):
        f = self.fixture
        self.install_fixture()
        archive = f.backup()
        directory = f.path('/etc/nginx/snippets/x-ui-auto-optional')
        directory.chmod(0o700)
        self.trace_mutation_boundaries()
        r = f.run_tool('restore', archive, PYTHONOPTIMIZE='1')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('Restore completed successfully.', r.stdout)
        self.assertEqual((self.root/'mutation-trace').read_text().splitlines(),
                         ['pause_certbot_timer', 'cleanup_adguard', 'replace_managed_state'])
        self.assertEqual(directory.stat().st_mode & 0o777, 0o755)
        self.assertEqual(directory.stat().st_uid, os.geteuid())
        if os.geteuid() == 0:
            self.assertEqual(directory.stat().st_gid, 0)
        else:
            self.assertIn(['install', '-d', '-o', 'root', '-g', 'root', '-m', '0755', str(directory)], f.commands())
        self.assertIn('--check-config', (self.root/'binary-calls').read_text())
        self.assertFalse(any(c[0] == 'curl' for c in f.commands()))

    def test_present_restore_recreates_service_and_requires_health(self):
        f=self.fixture;self.install_fixture();archive=f.backup()
        f.write('/opt/AdGuardHome/data/querylog.json','changed')
        (self.root/'commands').write_text('')
        r=f.run_tool('restore',archive)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn('existing credentials preserved',r.stdout)
        self.assertEqual(f.path('/opt/AdGuardHome/data/querylog.json').read_text(),'persistent query state')
        self.assertTrue(f.path('/etc/systemd/system/AdGuardHome.service').exists())
        calls=f.commands()
        self.assertIn(['systemctl','enable','--now','AdGuardHome'],calls)
        self.assertFalse(any(c[0]=='curl' for c in calls))
        for fail in ({'FAIL':'version'},{'FAIL':'config'},{'FAIL':'service'},{'FAIL_HEALTH_SERVICE':'AdGuardHome'}):
            r=f.run_tool('restore',archive,**fail)
            self.assertNotEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertNotIn('Restore completed successfully.',r.stdout)


if __name__=='__main__':unittest.main(verbosity=2)
