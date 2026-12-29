"""Real Git histories exercise the docs exception and private Fresh diagnostics."""
import importlib.util
import json
import os
import re
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT/'.github/workflows/ci.yml'


def workflow():
    # BaseLoader preserves GitHub's "on" key and leaves scalar expressions as text.
    import yaml
    return yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader)


def commands(job):
    return '\n'.join(step.get('run', '') for step in job['steps'])


def png(rgb=b'\xff\xff\xff'):
    def chunk(kind, data):
        return struct.pack('!I', len(data))+kind+data+struct.pack('!I', zlib.crc32(kind+data))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('!IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
            +chunk(b'IDAT', zlib.compress(b'\0'+rgb))+chunk(b'IEND', b''))


class CIScope(unittest.TestCase):
    def test_cdn_documentation_languages_sections_prompts_and_legacy_anchors(self):
        from ci_scope import references, local_path
        for language in ('','EN','AR','ES','FA','TR','ZH_CN'):
            name='README'+('_'+language if language else '')+'.md'
            text=(ROOT/name).read_text()
            self.assertEqual(text.count('<a id="xhttp-cdn"></a>'),1,name)
            heading=re.search(r'(?m)^#### 4\.4\. 🌐 .*VLESS \+ XHTTP.*$',text)
            self.assertIsNotNone(heading,name)
            self.assertIn('### 6. 🛡️ AdGuard Home + DNS-over-HTTPS',text)
            self.assertRegex(text,r'(?m)^### 7\. 👤 ')
            self.assertIn('<a id="6--adguard-home--dns-over-https"></a>',text)
            prompt='Добавить дополнительное подключение XHTTP, совместимое с CDN? [y/N]:' if not language else 'Add an additional CDN-compatible XHTTP connection? [y/N]:'
            self.assertIn('> `'+prompt+'`',text)
            section=heading[0]+re.split(r'(?m)^(?:#{1,4} |---$)',text[heading.end():],maxsplit=1)[0]
            for term in ('VLESS','XHTTP','packet-up','CDN','3X-UI','HTTPS','Host'):
                self.assertIn(term,section,name)
            self.assertRegex(text,r'(?m)^\| VLESS \+ XHTTP \|',name)
            self.assertRegex(text,r'(?m)^\| VLESS \+ XHTTP [^|\n]*CDN[^|\n]* \|',name)
            for link in references(text):
                destination=local_path(ROOT,name,link)
                if destination is not None:
                    self.assertTrue(destination.exists(),name+' references missing file')
        pointer=(ROOT/'README_RU.md').read_text()
        for fragment in ('xhttp-cdn','7--adguard-home--dns-over-https','7--автоматическое-создание-клиента-и-подписки'):
            self.assertIn('README.md#'+fragment,pointer)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Proms')
        self.git('config', 'user.email', '102687702+xPROMSx@users.noreply.github.com')
        self.write('README.md', '# Example\n')
        self.write('docs/SUPPORT.md', '# Support\n')
        self.write('assets/support/qr.png', png())
        self.write('x-ui-latest.sh', '#!/bin/bash\ntrue\n')
        self.write('assets/cover-sites/tools/generate.py', 'print(1)\n')
        self.base = self.commit()

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo, stderr=subprocess.PIPE).decode().strip()

    def write(self, name, data):
        path = self.repo/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode() if isinstance(data, str) else data)

    def commit(self):
        self.git('add', '.')
        self.git('-c', 'commit.gpgsign=false', 'commit', '-qm', 'synthetic fixture', '--allow-empty')
        return self.git('rev-parse', 'HEAD')

    def check(self, event='pull_request', base=None, head=None, repo_id=42, draft=False, action='synchronize'):
        head = head or self.git('rev-parse', 'HEAD')
        event_data = {'repository': {'id': 42}, 'action': action,
                      'pull_request': {'draft': draft, 'base': {'sha': base or self.base},
                                       'head': {'sha': head, 'repo': {'id': repo_id}}},
                      'ref': 'refs/heads/main', 'before': base or self.base, 'after': head}
        path = Path(self.temp.name).parent/(Path(self.temp.name).name+'-event.json')
        self.addCleanup(path.unlink, missing_ok=True)
        path.write_text(json.dumps(event_data))
        return subprocess.run(['python3', str(ROOT/'tests/ci_scope.py')], cwd=self.repo,
            env={**os.environ, 'GITHUB_EVENT_NAME': event, 'GITHUB_EVENT_PATH': str(path),
                 'GITHUB_SHA': head, 'GITHUB_OUTPUT': os.devnull, 'GITHUB_STEP_SUMMARY': os.devnull},
            capture_output=True, text=True, timeout=20)

    def assert_mode(self, result, mode):
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertIn('CI MODE: '+mode, result.stdout)

    def test_documentation_histories_and_push(self):
        cases = [('README.md', '# Revised\n'), ('docs/SUPPORT.md', '# Donate\n'),
                 ('assets/support/qr.png', png(b'\0\0\0')), ('README_EN.md', '# English\n'),
                 ('AGENTS.md', '# Agents\n'), ('CLAUDE.md', '# Claude\n'), ('CONTRIBUTING.md', '# Contributing\n')]
        for name, data in cases:
            with self.subTest(name=name):
                self.git('reset', '--hard', self.base)
                self.write(name, data if name.endswith('.md') else data+b'')
                self.commit()
                self.assert_mode(self.check(), 'docs-only')
                self.assert_mode(self.check('push'), 'docs-only')
        self.write('docs/guide.md', '![QR](../assets/support/qr.png)\n[RU](../README.md)\n')
        self.write('README_AR.md', '# العربية\n')
        self.write('README_EN.md', '# English updated\n')
        self.commit()
        self.assert_mode(self.check(), 'docs-only')
        self.assert_mode(self.check(repo_id=43), 'full')

    def test_site_markdown_and_png_are_docs_only(self):
        for name, content in (
            ('docs-site/index.md', '[Инструкции](guides/index.md)\n'),
            ('docs-site/guides/index.md', '![Схема](../images/setup.png)\n'),
            ('docs-site/images/setup.png', png(b'\xff\0\0')),
        ):
            self.write(name, content)
        self.commit()
        self.assert_mode(self.check(), 'docs-only')
        self.assert_mode(self.check('push'), 'docs-only')

        for name, content in (
            ('docs-site/guides/index.md', '# Инструкции\n![Схема](../images/setup.png)\n'),
            ('docs-site/images/setup.png', png(b'\0\0\0')),
        ):
            with self.subTest(name=name):
                self.base = self.git('rev-parse', 'HEAD')
                self.write(name, content)
                self.commit()
                self.assert_mode(self.check(), 'docs-only')

    def test_bilingual_site_paths_are_docs_only(self):
        cases = (
            ('docs-site-en/guides/new.md', '# English guide\n'),
            ('docs-site-en/nav.toml', 'nav = [{ "Home" = "index.md" }]\n'),
            ('docs-site-overrides/main.html',
             '<a href="{{ config.extra.links[page.url].en }}">EN</a>\n'),
            ('docs-site/google8b3bf29f3d844127.html',
             'google-site-verification: google8b3bf29f3d844127.html\n'),
        )
        self.write('docs-site-en/index.md', '# English home\n')
        self.base = self.commit()
        for name, content in cases:
            with self.subTest(name=name):
                self.git('reset', '--hard', self.base)
                self.write(name, content)
                self.commit()
                self.assert_mode(self.check(), 'docs-only')
                self.assert_mode(self.check('push'), 'docs-only')

        self.git('reset', '--hard', self.base)
        self.write('docs-site-en/index.md', '# Updated home\n')
        self.write('x-ui-latest.sh', '#!/bin/bash\nfalse\n')
        self.commit()
        self.assert_mode(self.check(), 'full')
        self.assert_mode(self.check('push'), 'fast')

    def test_english_site_shared_references(self):
        self.write('docs-site/assets/readme/example.png', png())
        self.write('docs-site/stylesheets/extra.css', 'body {}\n')
        self.write('docs-site/guides/russian-only.md', '# Russian only\n')
        self.write('docs-site-en/index.md', '# English home\n')
        self.base = self.commit()
        self.write('docs-site-en/guides/new.md',
                   '![Image](../assets/readme/example.png)\n'
                   '<link href="../stylesheets/extra.css">\n[Home](../index.md)\n')
        self.commit()
        self.assert_mode(self.check(), 'docs-only')
        self.assert_mode(self.check('push'), 'docs-only')

        cases = (
            ('docs-site-en/guides/new.md', '![Missing](../assets/readme/missing.png)\n'),
            ('docs-site-en/guides/new.md', '<link href="../stylesheets/missing.css">\n'),
            ('docs-site-en/guides/new.md', '[Missing](russian-only.md)\n'),
            ('docs-site-en/guides/new.md', '[Outside](../../../outside.md)\n'),
            ('README.md', '![Not a real file](docs-site-en/assets/readme/example.png)\n'),
        )
        for name, content in cases:
            with self.subTest(name=name, content=content):
                self.git('reset', '--hard', self.base)
                self.write(name, content)
                self.commit()
                result = self.check()
                self.assertIn('CI MODE: docs-only', result.stdout)
                self.assertIn('DOCS SMOKE: FAIL', result.stderr)
                self.assertEqual(result.returncode, 1)

    def test_zensical_config_and_stylesheets_are_docs_only(self):
        cases = (
            ('zensical.toml', '[project]\nsite_name = "Example"\n',
             '[project]\nsite_name = "Updated"\n'),
            ('docs-site/stylesheets/extra.css', 'body { color: black; }\n',
             'body { color: navy; }\n'),
        )
        for name, original, _ in cases:
            self.write(name, original)
        self.base = self.commit()
        for name, _, updated in cases:
            with self.subTest(name=name):
                self.git('reset', '--hard', self.base)
                self.write(name, updated)
                self.commit()
                self.assert_mode(self.check(), 'docs-only')
                self.assert_mode(self.check('push'), 'docs-only')

        self.git('reset', '--hard', self.base)
        for name, _, updated in cases:
            self.write(name, updated)
        self.write('README.md', '# Updated documentation\n')
        self.commit()
        self.assert_mode(self.check(), 'docs-only')

        self.write('x-ui-latest.sh', '#!/bin/bash\nfalse\n')
        self.commit()
        self.assert_mode(self.check(), 'full')

    def test_site_smoke_rejects_invalid_content(self):
        for name, content in (
            ('docs-site/guides/index.md', '[Несуществующая страница](missing.md)\n'),
            ('docs-site/images/setup.png', b'not a png'),
            ('zensical.toml', b'\xff'),
            ('docs-site/stylesheets/extra.css', 'body {} \n'),
            ('docs-site-en/guides/index.md', b'\xff'),
            ('docs-site-en/nav.toml', b'\xff'),
            ('docs-site-overrides/main.html', b'\xff'),
            ('docs-site-overrides/main.html', '<p>Text</p> \n'),
            ('docs-site/google8b3bf29f3d844127.html', b'\xff'),
        ):
            with self.subTest(name=name):
                self.git('reset', '--hard', self.base)
                self.write(name, content)
                self.commit()
                result = self.check()
                self.assertIn('CI MODE: docs-only', result.stdout)
                self.assertIn('DOCS SMOKE: FAIL', result.stderr)
                self.assertEqual(result.returncode, 1)

    def test_draft_and_ready_routes_on_the_same_head(self):
        self.write('assets/cover-sites/tools/generate.py', 'print(2)\n')
        head = self.commit()
        for action in ('opened', 'reopened', 'synchronize'):
            with self.subTest(action=action):
                self.assert_mode(self.check(draft=True, action=action), 'fast')
                self.assert_mode(self.check(action=action), 'full')
        self.assert_mode(self.check(action='ready_for_review'), 'full')
        self.assert_mode(self.check(draft=True, action='ready_for_review'), 'full')
        self.assert_mode(self.check(draft=True, action='unknown'), 'full')
        for draft in (True, False):
            for repo_id in (None, 43):
                self.assert_mode(self.check(repo_id=repo_id, draft=draft), 'full')
        for draft in (None, 'false', 0):
            self.assert_mode(self.check(draft=draft), 'full')
        self.assert_mode(self.check('workflow_dispatch'), 'full')
        self.write('README.md', '# Mixed diff\n')
        self.commit()
        self.assert_mode(self.check(draft=True), 'fast')
        self.assert_mode(self.check(), 'full')
        self.assert_mode(self.check(head=head, draft=True), 'full')

    def test_draft_and_main_run_fast_for_regular_code_including_executables(self):
        for name in ('assets/cover-sites/templates/A1/static/demo.js', 'assets/cover-sites/managed.py',
                     'assets/cover-sites/tools/test_content.py', 'assets/diagnostics/mtr-backend.py',
                     'assets/security/managed.py', 'assets/backup/x-ui-backup.sh', 'assets/client/restore.py',
                     '.github/workflows/ci.yml', 'tests/run_ci.py', 'x-ui-latest.sh', 'unknown.py'):
            with self.subTest(name=name):
                self.write(name, 'original\n')
                self.base = self.commit()
                self.write(name, 'changed\n')
                if name.endswith('.sh'):
                    (self.repo/name).chmod(0o755)
                self.commit()
                self.assert_mode(self.check(draft=True), 'fast')
                self.assert_mode(self.check('push'), 'fast')
                self.assert_mode(self.check(), 'full')
        self.git('rm', name)
        self.commit()
        self.assert_mode(self.check(), 'full')

    def test_docs_smoke_at_both_pr_stages(self):
        self.write('README.md', '# Documentation\n')
        self.commit()
        for draft, action in ((True, 'synchronize'), (False, 'ready_for_review')):
            self.assert_mode(self.check(draft=draft, action=action), 'docs-only')
            self.assert_mode(self.check(draft=draft, action=action, repo_id=43), 'full')
        self.assert_mode(self.check(draft=None), 'full')
        self.write('README.md', '[broken](missing.md)\n')
        self.commit()
        for draft, action in ((True, 'synchronize'), (False, 'ready_for_review')):
            result = self.check(draft=draft, action=action)
            self.assertEqual(result.returncode, 1)
            self.assertIn('DOCS SMOKE: FAIL', result.stderr)

    def test_mixed_and_unknown_files_require_full(self):
        for path in ('x-ui-latest.sh', 'assets/helper.py', 'tests/test_fixture.py',
                     '.github/workflows/example.yml', '.github/workflows/docs-site.yml',
                     'docs-site/logo.svg', 'docs-site/script.js', 'docs/site.css',
                     'docs-site-en/tool.py', 'docs-site-en/script.js', 'docs-site-en/other.toml',
                     'docs-site/other.html', 'docs-site-overrides/other.html',
                     'tools/build_docs.py', 'tools/check_docs.py',
                     'SECURITY.md', 'LICENSE', 'unknown.md', 'docs/run.sh', 'docs/data.yaml',
                     'assets/support/logo.svg', 'assets/support/file.bin', 'tests/ci_scope.py'):
            with self.subTest(path=path):
                self.git('reset', '--hard', self.base)
                self.git('clean', '-fdq')
                self.write('README.md', '# Changed\n'); self.write(path, 'changed\n'); self.commit()
                self.assert_mode(self.check(), 'full')

    def test_rename_symlink_and_executable_are_not_docs(self):
        self.git('mv', 'x-ui-latest.sh', 'docs/install.md'); self.commit()
        self.assert_mode(self.check(), 'full')
        self.git('reset', '--hard', self.base)
        self.git('mv', 'README.md', 'installer.sh'); self.commit()
        self.assert_mode(self.check(), 'full')
        self.git('reset', '--hard', self.base)
        (self.repo/'README.md').unlink(); (self.repo/'README.md').symlink_to('/etc/passwd'); self.commit()
        self.assert_mode(self.check(), 'full')
        self.git('reset', '--hard', self.base)
        (self.repo/'README.md').chmod(0o755); self.commit()
        self.assert_mode(self.check(), 'full')

    def test_unreliable_diff_and_dispatch_are_full(self):
        self.assert_mode(self.check(), 'full')
        self.write('README.md', '# Change\n'); self.commit()
        for event, base in (('workflow_dispatch', self.base), ('pull_request', 'bad'),
                            ('pull_request', 'f'*40), ('push', '0'*40)):
            with self.subTest(event=event, base=base):
                self.assert_mode(self.check(event, base=base), 'full')
        spec = importlib.util.spec_from_file_location('scope', ROOT/'tests/ci_scope.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with self.assertRaises(ValueError): module.changed_paths(b'X\0README.md\0')
        with self.assertRaises(ValueError): module.changed_paths(b'R100\0old.md\0README.md\0')

    def test_whole_history_copy_ambiguity_and_real_main_merge(self):
        self.write('x-ui-latest.sh', '#!/bin/bash\nfalse\n'); self.commit()
        self.write('README.md', '# Last commit is documentation\n'); self.commit()
        self.assert_mode(self.check(), 'full')
        self.git('reset', '--hard', self.base)
        self.write('docs/copied.md', (self.repo/'README.md').read_bytes()); self.commit()
        self.assert_mode(self.check(), 'full')
        self.git('reset', '--hard', self.base)
        self.git('checkout', '-qb', 'docs-fixture')
        self.write('README.md', '# Documentation branch\n'); self.commit()
        self.git('checkout', '-qb', 'main-fixture', self.base)
        self.git('-c', 'commit.gpgsign=false', 'merge', '--no-ff', '-qm', 'synthetic merge', 'docs-fixture')
        self.assert_mode(self.check('push'), 'docs-only')

    def test_smoke_rejects_broken_resources_utf8_and_whitespace(self):
        cases = [('assets/support/qr.png', b'not a png')]
        for name in ('docs/SUPPORT.md', 'README.md', 'AGENTS.md', 'CLAUDE.md', 'CONTRIBUTING.md'):
            cases += [(name, b'\xff'), (name, '[missing](missing.md)\n'),
                      (name, '![bad](../../outside.png)\n'), (name, '# trailing space \n')]
        for name, content in cases:
            with self.subTest(name=name):
                self.git('reset', '--hard', self.base)
                self.write(name, content); self.commit()
                self.assertNotEqual(self.check().returncode, 0)
        spec = importlib.util.spec_from_file_location('scope_png', ROOT/'tests/ci_scope.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        module.validate_png(png())
        for data in (b'', png()[:7], b'GIF89a'+png()[6:], png()+b'\0'*(16*1024*1024)):
            with self.assertRaises(ValueError): module.validate_png(data)

    def test_existing_broken_reference_and_deleted_docs(self):
        self.write('docs/old.md', '[legacy](missing.md)\n'); self.base = self.commit()
        self.write('docs/old.md', '# Added text\n[legacy](missing.md)\n'); self.commit()
        self.assert_mode(self.check(), 'docs-only')
        self.git('rm', 'docs/old.md'); self.commit()
        self.assert_mode(self.check(), 'docs-only')
        self.write('README.md', '![QR](assets/support/qr.png)\n'); self.base = self.commit()
        self.git('rm', 'assets/support/qr.png'); self.write('README.md', '# Removed QR\n'); self.commit()
        self.assert_mode(self.check(), 'docs-only')

    def test_local_reference_cannot_escape_via_symlink(self):
        (self.repo/'docs/escape').symlink_to('/etc')
        self.write('docs/SUPPORT.md', '[escape](escape/passwd)\n'); self.commit()
        self.assert_mode(self.check(), 'full')  # unknown tracked symlink path
        self.base = self.git('rev-parse', 'HEAD')
        self.write('docs/SUPPORT.md', '[escape](escape/passwd)\n# Changed\n'); self.commit()
        self.assertNotEqual(self.check().returncode, 0)

    def diagnostics(self):
        spec = importlib.util.spec_from_file_location('fresh_diagnostics', ROOT/'tests/fresh/diagnostics.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        return module

    def acceptance(self, phase, ssh):
        import ast
        from contextlib import nullcontext, suppress
        import hashlib
        import shlex
        import time
        import traceback

        source = ROOT/'tests/fresh/acceptance.py'
        tree = ast.parse(source.read_text())
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name != 'ssh']
        env = {**vars(self.diagnostics()), '__file__': str(source), 'ROOT': self.repo,
               'REPO': ROOT, 'phase': phase, 'report': {}, 'ssh': ssh,
               'time': time, 'traceback': traceback, 'shlex': shlex, 'hashlib': hashlib,
               'nullcontext': nullcontext, 'suppress': suppress,
               'GUEST_EVIDENCE_READY': 'CI Fresh evidence reset'}
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(source), 'exec'), env)
        return env

    def test_ubuntu_image_apt_uses_one_bounded_fallback(self):
        sources = self.repo/'ubuntu.sources'
        original = ('Types: deb\nURIs: http://archive.ubuntu.com/ubuntu/\n'
                    'Suites: noble noble-updates noble-backports\nComponents: main universe\n'
                    'Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg\n\n'
                    'Types: deb\nURIs: http://security.ubuntu.com/ubuntu/\n'
                    'Suites: noble-security\nComponents: main universe\n'
                    'Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg\n')
        sources.write_text(original)
        mirror = 'https://ubuntu.mirrors.ovh.net/ubuntu/'
        self.write('timeout', '''#!/bin/sh
case "$1:$2:$3" in -k:5s:1m|-k:5s:90s|-k:5s:2m|-k:5s:3m) ;; *) exit 88 ;; esac
shift 3
exec /usr/bin/timeout -k 1s 0.8s "$@"
''')
        self.write('apt-get', '''#!/bin/sh
origin=primary
if grep -Fq 'https://ubuntu.mirrors.ovh.net/ubuntu/' "$CI_IMAGE_APT_SOURCES"; then
    origin=mirror
    cp "$CI_IMAGE_APT_SOURCES" "$trace.sources"
fi
case " $* " in
    *' update '*) operation=update; case " $* " in *' APT::Update::Error-Mode=any '*) ;; *) exit 88 ;; esac ;;
    *' --download-only '*) operation=fetch ;;
    *' --no-download '*) operation=install ;;
    *' download '*) operation=download ;;
    *) exit 88 ;;
esac
printf '%s %s\n' "$origin" "$operation" >> "$trace"
case "$scenario:$origin:$operation" in
    slow:primary:update) while :; do printf '.\n'; sleep 0.05; done ;;
    slow-package:primary:fetch) while :; do printf '.\n'; sleep 0.05; done ;;
    separate:primary:update|separate:primary:fetch) sleep 0.55 ;;
    unavailable:primary:update|reuse:primary:update|both:*:update|package:primary:fetch) exit 100 ;;
    mirror-package:primary:update|mirror-package:mirror:fetch) exit 100 ;;
    dpkg:primary:install) exit 101 ;;
esac
''')
        for executable in ('timeout', 'apt-get'):
            (self.repo/executable).chmod(0o755)
        for scenario, status, calls in (
            ('healthy', 0, 'primary update,primary fetch,primary install'),
            ('slow', 0, 'primary update,mirror update,mirror fetch,mirror install'),
            ('slow-package', 0, 'primary update,primary fetch,mirror update,mirror fetch,mirror install'),
            ('separate', 0, 'primary update,primary fetch,primary install'),
            ('unavailable', 0, 'primary update,mirror update,mirror fetch,mirror install'),
            ('reuse', 0, 'primary update,mirror update,mirror fetch,mirror install,mirror download'),
            ('package', 0, 'primary update,primary fetch,mirror update,mirror fetch,mirror install'),
            ('both', 100, 'primary update,mirror update'),
            ('mirror-package', 100, 'primary update,mirror update,mirror fetch'),
            ('dpkg', 101, 'primary update,primary fetch,primary install'),
        ):
            with self.subTest(scenario=scenario):
                trace = self.repo/scenario
                result = subprocess.run(
                    ['sh', '-ec', '''. "$1"
check_image() {
    ci_image_apt_install yes example &&
        if [ "$scenario" = reuse ]; then ci_image_apt_fetch no download example; fi
}
ci_image_apt check_image''',
                     'sh', str(ROOT/'tests/ci_retry.sh')],
                    env={**os.environ, 'PATH': str(self.repo)+':'+os.environ['PATH'],
                         'CI_IMAGE_APT_SOURCES': str(sources), 'scenario': scenario, 'trace': str(trace)},
                    capture_output=True, text=True, timeout=8,
                )
                self.assertEqual(result.returncode, status, result.stdout+result.stderr)
                self.assertEqual(trace.read_text().splitlines(), calls.split(','))
                self.assertEqual(sources.read_text(), original)
                if 'mirror' in calls:
                    self.assertEqual(trace.with_suffix('.sources').read_text(),
                        original.replace('http://archive.ubuntu.com/ubuntu/', mirror)
                                .replace('http://security.ubuntu.com/ubuntu/', mirror))
                    self.assertIn(mirror, result.stderr)
                if scenario in ('slow', 'slow-package'):
                    self.assertIn('exit 124', result.stderr)
                    self.assertIn('.\n.\n', result.stdout)
                if scenario in ('both', 'mirror-package'):
                    operation = 'update' if scenario == 'both' else 'download (install)'
                    self.assertIn(f'Ubuntu APT {operation} from {mirror} fallback failed (exit 100)',
                                  result.stderr)

    def test_dot_restore_package_diagnostics_publish_only_counts(self):
        diagnostics = self.diagnostics()
        secret = 'https://user:credential@example.invalid/private-package'
        private = f'''E: Failed to fetch {secret} 404 Not Found
E: Failed to fetch {secret} Connection timed out
E: Unable to locate package PRIVATE
E: Could not get lock /var/lib/dpkg/lock-frontend. It is held by process 11
E: Sub-process /usr/bin/dpkg returned an error code (1)
'''
        counts = diagnostics.dot_restore_package_counts(private)
        self.assertEqual(diagnostics.restore_failure(
            '==> Проверка архива / Checking the archive\n'
            '[FAIL] Target Certbot lineage has no project ownership: ' + secret),
            ('archive', 'retained-lineage'))
        self.assertEqual(diagnostics.restore_failure(
            '==> ' + secret + '\nValueError: ' + secret), ('unknown', 'unknown'))
        events = [dict(__MONOTONIC_TIMESTAMP=when, MESSAGE=message) for when, message in (
            ('9000000', 'Started x-ui.service - x-ui Service.'),
            ('9200000', secret),
            ('14500000', 'Web server running HTTPS on ' + secret),
        )]
        self.assertEqual(diagnostics.panel_restore_events('\n'.join(map(json.dumps, events))),
                         [('panel-start', 0), ('panel-web-listener', 5500)])
        self.assertEqual(counts, dict(apt_404=1, apt_failed_to_fetch=2, apt_unable_to_locate=1,
                                      apt_lock_held=1, dpkg_error=1, timeout=1))
        line = 'DoT Restore package diagnostics: 1 ' + ' '.join(map(str, counts.values()))
        self.assertEqual(diagnostics.dot_restore_package_report((line+'\r\n').encode()),
                         dict(restore_exit_code=1, **counts))
        self.assertIsNone(diagnostics.dot_restore_package_report(f'{line} {secret}\n'.encode()))
        self.assertEqual(set(diagnostics.dot_restore_package_counts('private data').values()), {0})

    def test_vision_failure_is_allowlisted_not_raw_log(self):
        diagnostics = self.diagnostics()
        secret = 'PRIVATE-CREDENTIAL-https://secret.invalid/token'
        result = diagnostics.vision_failure('Vision failed during configuring Vision inbound/nginx/HTTPS (exit 1): rollback=failed_rolled_back\n'+secret)
        self.assertEqual(result, {'stage':'configuring_inbound', 'exit_code':1, 'rollback':'failed_rolled_back'})
        unknown = diagnostics.vision_failure('Vision failed during '+secret+' (exit 2): rollback='+secret)
        self.assertEqual(unknown, {'stage':'unknown', 'exit_code':2, 'rollback':'unknown'})
        self.assertNotIn(secret, json.dumps([result, unknown]))
        self.assertIsNone(diagnostics.vision_failure('Vision Ready\n'+secret))

    def test_vision_detail_keeps_only_public_stages_and_failure_categories(self):
        d=self.diagnostics();source=(ROOT/'assets/vision/managed.py').read_text()
        secret='PRIVATE-CREDENTIAL-https://secret.invalid/token'
        line='Vision failed during checking trusted HTTPS fallback: curl exited with 28 (request timed out); rollback=failed_rolled_back'
        self.assertEqual(d.vision_detail(line+'\n'+secret,source),dict(stage='checking trusted HTTPS fallback',
            reason='curl exited with 28 (request timed out)',rollback='failed_rolled_back'))
        unknown=d.vision_detail(line.replace('curl exited with 28 (request timed out)',secret),source)
        self.assertEqual(unknown['reason'],'unknown')
        self.assertIsNone(d.vision_detail(line.replace('checking trusted HTTPS fallback',secret),source))
        self.assertIsNone(d.vision_detail(line.replace('failed_rolled_back',secret),source))
        self.assertNotIn(secret,json.dumps(unknown))

    def test_api_restart_metrics_exclude_private_data_and_invalid_values(self):
        d=self.diagnostics();secret='PRIVATE-SESSION-https://secret.invalid/token'
        result=d.api_restart_metrics('28 000 20.001234 0.000123 0.002345 0.000000\n'+secret+
            '\n22 503 0.123456 0.001234 0.002345 0.003456\n')
        self.assertEqual(result,[dict(curl_exit=28,http_status=0,seconds=20.001234,connect_seconds=.000123,
            tls_seconds=.002345,first_byte_seconds=0),dict(curl_exit=22,http_status=503,seconds=.123456,
            connect_seconds=.001234,tls_seconds=.002345,first_byte_seconds=.003456)])
        for line in ('100 200 1.000000 0.000000 0.000000 0.000000','0 999 1.000000 0.000000 0.000000 0.000000',
                     '0 200 nan 0 0 0','0 200 -1.000000 0.000000 0.000000 0.000000'):
            self.assertEqual(d.api_restart_metrics(line),[])
        self.assertNotIn(secret,json.dumps(result))
        nginx=d.api_restart_nginx_errors('limiting requests, '+secret+' /panel/api/server/restartXrayService\n'+
            'connect() failed, '+secret+' /panel/api/server/restartXrayService\nupstream timed out /other')
        self.assertEqual(nginx,['backend_connect','rate_limit'])
        self.assertEqual(d.api_restart_nginx_errors(secret),[])
        self.assertNotIn(secret,json.dumps(nginx))

    def test_api_restart_probe_preserves_real_curl_body_status_and_other_requests(self):
        from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
        import threading
        d=self.diagnostics();payload=b'PRIVATE-FIXTURE-RESPONSE'
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.send_response(503 if self.path.startswith('/fail/') else 200)
                self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with tempfile.TemporaryDirectory(prefix='api probe ') as directory:
                root=Path(directory);wrapper=d.api_restart_probe(root)/'curl'
                self.assertEqual(wrapper.stat().st_mode & 0o777,0o700)
                subprocess.run(['bash','-n',str(wrapper)],check=True)
                for path in ('/other','/panel/api/server/restartXrayService','/fail/panel/api/server/restartXrayService'):
                    args=['-q','--fail','--silent','--show-error','--noproxy','*','--max-time','2','--data-binary','{}',
                          f'http://127.0.0.1:{server.server_port}'+path]
                    expected=subprocess.run(['/usr/bin/curl',*args],capture_output=True)
                    actual=subprocess.run([str(wrapper),*args],capture_output=True)
                    self.assertEqual((actual.returncode,actual.stdout,actual.stderr),
                                     (expected.returncode,expected.stdout,expected.stderr))
                metrics=(root/'api-restarts.metrics').read_text()
                self.assertNotIn(payload.decode(),metrics)
                self.assertEqual([(r['curl_exit'],r['http_status']) for r in d.api_restart_metrics(metrics)],[(0,200),(22,503)])
        finally:
            server.shutdown();server.server_close();thread.join(timeout=2)

    def test_domain_failure_diagnostics_are_limited_to_public_source_constants(self):
        d=self.diagnostics();source=(ROOT/'assets/domains/managed.py').read_text()
        message='Unknown x-ui service layout.';secret='PRIVATE-SESSION-https://secret.invalid/token'
        self.assertEqual(d.domain_failure('Type YES: Change Domains failed during preflight: '+message+'\r\n'+secret,source),
                         {'stage':'preflight','reason':message})
        result=d.domain_failure('Change Domains failed during PRIVATE-STAGE: '+secret,source)
        self.assertEqual(result,{'stage':'unknown','reason':'unknown'})
        self.assertNotIn(secret,json.dumps(result))
        self.assertIsNone(d.domain_failure(secret,source))
        early='Cannot prepare trusted Change Domains helpers; installation was not changed.'
        for line, expected in (('curl: (22) The requested URL returned error: 503','error_http_5xx'),
                               ('Installer differs from selected source revision','error_source'),('','error_unknown')):
            detail=d.domain_failure(line+'\n'+secret+'\n'+early,source)
            self.assertEqual(detail,{'stage':'preparing_helpers','reason':expected})
        for reason in ('Managed health check failed (exit 1).','command failed (exit 1)',
                       'Required local component is missing/inaccessible (errno 1).'):
            self.assertEqual(d.domain_failure('Change Domains failed during preflight: '+reason,source)['reason'],reason)
        frame = b'  File "\x1b[35m/root/pilot/checks.py\x1b[0m", line \x1b[35m527\x1b[0m, in change_domains\n'
        reads = []

        def ssh(command, *args, **kwargs):
            if command.startswith('python3 -c'):
                return subprocess.CompletedProcess([], 1, b'CI Fresh evidence reset\n'+frame+secret.encode(),
                    b'CI Change Domains failure log: domains-2.private.log\r\n')
            reads.append(command)
            return subprocess.CompletedProcess([], 0,
                ('Change Domains failed during preflight: ' + message + '\n' + secret).encode(), b'')

        env = self.acceptance('change-domains', ssh)
        with self.assertRaisesRegex(AssertionError, 'Guest phase failed'):
            env['invoke']('checks.change_domains()', 'domains', tty=True)
        self.assertEqual(reads, ['cat /root/pilot/dns-diagnostics.jsonl', 'cat /root/pilot/domains-2.private.log'])
        self.assertEqual(env['report']['failure_location'], 'checks.py:527')
        self.assertEqual(env['report']['change-domains_failure'], dict(stage='preflight', reason=message))
        self.assertNotIn(secret, json.dumps(env['report']))
        self.assertIsNone(d.domain_failure_log(b'CI Change Domains failure log: ../../private.log\n'))

    def test_update_base_diagnostics_do_not_publish_installer_output(self):
        d = self.diagnostics()
        private = 'Private installer credentials and paths\n'
        self.assertEqual(d.update_base_failure(private + 'Stable 3X-UI v3.10.2 is unavailable.\n'
                         'Release preflight failed; existing deployment was not removed.\n'),
                         'upstream_release_metadata')
        self.assertEqual(d.update_base_failure(private +
                         'Base OS preflight failed; existing deployment was not removed.\n'), 'base_os')
        self.assertEqual(d.update_base_failure(private + 'Unexpected installer error\n'), 'unknown')

    def test_early_install_failure_publishes_only_known_flags(self):
        d = self.diagnostics()
        private = 'private fixture text'
        log = f'curl: (22) The requested URL returned error: 503 {private}\nRelease preflight failed; {private}'
        flags = d.early_install_flags(log)
        self.assertEqual(flags, {'stage_release': True, 'error_http_5xx': True})
        self.assertEqual(d.early_install_flags(private), {'stage_unknown': True, 'error_unknown': True})
        self.assertEqual(d.early_install_flags('Initial libc DNS resolution failed.\nBase OS preflight failed;'),
                         {'stage_base_os': True, 'error_dns': True})
        self.assertEqual(d.early_install_flags('Failed to fetch '+private+'\nOS preparation failed;'),
                         {'stage_os_upgrade': True, 'error_apt': True})

        def ssh(*args):
            data = json.dumps({'passed': False, 'components': flags}).encode()
            return subprocess.CompletedProcess([], 0, data, b'')

        for phase, scenario in [('mandatory-dependency-negative', 'dependency'),
                                ('install-update-base', 'positive'), ('debian-installation', 'debian')]:
            flags = d.early_install_flags(log)
            env = self.acceptance(phase, ssh)
            env['install_result'](scenario)
            self.assertEqual(env['report'][phase+'_components'], flags)
            for flags in ({'error_http_5xx': private}, {private: True}):
                with self.assertRaises(AssertionError):
                    env['install_result'](scenario)
            self.assertNotIn(private, json.dumps(env['report']))

    def test_update_recovery_reports_each_case_and_only_public_locations(self):
        import contextlib
        import io

        secret = 'PRIVATE-SESSION-https://secret.invalid/token'
        guest = (
            'CI Update recovery candidate: PASS\n'
            'CI Update recovery nginx: FAIL\n'
            'CI Update journal nginx: old_ready\n'
            'CI Update trace nginx: managed.py:423,managed.py:392,resources.py:40\n'
            'CI Update trace start: '+secret+'\n'
            'CI Update journal start: '+secret+'\n'
            'CI Update recovery start: '+secret+'\n'
            'CI Update recovery '+secret+': PASS\n'
            '  File "/root/pilot/update.py", line 198, in rollback_cases\n'
            '  File "/root/pilot/checks.py", line 31, in run\n'
            'ValueError: '+secret+'\n'
        ).encode()
        def ssh(command,*args,**kwargs):
            return subprocess.CompletedProcess([],1,guest if command.startswith('python3 -c') else b'',b'')
        with contextlib.redirect_stdout(io.StringIO()) as output:
            env = self.acceptance('update-failure-and-recovery', ssh)
            with self.assertRaisesRegex(AssertionError, 'Guest phase failed'):
                env['invoke']('update.rollback_cases()', 'update-rollback')
        self.assertEqual(env['report'],{
            'failure_phase':'update-failure-and-recovery', 'failure_operation':'update-rollback',
            'failure_category':'guest-exit', 'failure_exit':1, 'failure_location':'update.py:198',
            'update_recovery':{'candidate':'PASS','nginx':'FAIL','start':'NOT RUN','kill':'NOT RUN'},
            'update_recovery_evidence':{'nginx':{'journal':'old_ready',
                                              'trace':'managed.py:423,managed.py:392,resources.py:40'}},
        })
        self.assertIn('Update recovery candidate: PASS',output.getvalue())
        self.assertIn('Update recovery nginx: FAIL',output.getvalue())
        self.assertIn('Update recovery start: NOT RUN',output.getvalue())
        self.assertEqual(env['update_recovery_evidence'](
            b'CI Update trace certbot: managed.py:700,update.py:209\n'
            + f'CI Update journal certbot: {secret}\n'.encode()),
            {'certbot': {'trace': 'managed.py:700,update.py:209'}})
        self.assertIn('Update recovery kill: NOT RUN',output.getvalue())
        self.assertNotIn(secret,output.getvalue())

    def test_fresh_legacy_and_current_versions_are_not_interchangeable(self):
        import ast
        import shutil
        from types import SimpleNamespace

        ref = (ROOT/'tests/fresh/legacy-update-ref').read_text().strip()
        installer = 'update-source/x-ui-latest.sh'
        self.write(installer, subprocess.check_output(['git', 'show', ref+':x-ui-latest.sh'], cwd=ROOT))
        shipped = json.loads(subprocess.check_output(
            ['bash', '-c', 'source "$1"; verified_panel_release', 'historical', self.repo/installer]))
        current = {'version': 'v90.1.2', 'xray': '91.2.3'}
        self.write('baseline.json', json.dumps(current))
        binary = self.repo/'xray'
        binary.write_text('previous')
        panel = shipped['version'][1:]

        def run(*args):
            if args[0] == 'bash':
                return subprocess.check_output(args, text=True)
            if args[-1] == '-v':
                return panel
            if args[-1] == 'version':
                return 'Xray ' + binary.read_text() + ' fixture'
            self.assertEqual(args[0], 'systemctl')

        def extract(version, digest, directory, names):
            self.assertEqual(version, shipped['xray'])
            self.assertRegex(digest, r'^[0-9a-f]{64}$')
            (directory/'xray').write_text(version)

        env = dict(ROOT=self.repo, run=run, json=json, re=re, Path=Path, shutil=shutil,
                   XRAY=binary, GEO=(), extract_xray_release=extract, tempfile=tempfile, file_identity=lambda p: p.read_bytes())
        for script, names in (('checks', ('release_baseline', 'verify_versions')),
                              ('update', ('install_independent_xray',))):
            tree = ast.parse((ROOT/f'tests/fresh/{script}.py').read_text())
            functions = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name in names]
            exec(compile(ast.Module(body=functions, type_ignores=[]), script+'.py', 'exec'), env)
            if script == 'checks':
                env['checks'] = SimpleNamespace(**env)
        env['install_independent_xray'](self.repo/'previous')
        check = env['verify_versions']
        check(legacy=True)
        with self.assertRaises(AssertionError):
            check()
        panel = current['version'][1:]
        for legacy in (True, False):  # Mixed pair has the wrong panel or the wrong Xray.
            with self.assertRaises(AssertionError):
                check(legacy=legacy)
        binary.write_text(current['xray'])
        check()
        with self.assertRaises(AssertionError):
            check(legacy=True)

    def test_update_nginx_fault_only_fires_during_apply(self):
        import ast
        from types import SimpleNamespace

        tree = ast.parse((ROOT/'tests/fresh/update.py').read_text())
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                        and node.name == 'inject_nginx_fault')
        env = {'LIMIT': self.repo/'nginx.conf'}
        exec(compile(ast.Module(body=[function], type_ignores=[]), 'update.py', 'exec'), env)
        touched = self.repo/'fault'
        journal = {'phase':'old_ready'}
        worker = SimpleNamespace(record=lambda: journal)
        self.write('nginx.conf', 'restored\n')
        env['inject_nginx_fault'](worker, touched)
        self.assertFalse(touched.exists())
        self.assertEqual(env['LIMIT'].read_text(), 'restored\n')
        journal['phase'] = 'switching'
        env['inject_nginx_fault'](worker, touched)
        self.assertTrue(touched.exists())
        self.assertEqual(env['LIMIT'].read_text(), 'invalid_directive;\n')

    def test_legacy_fixture_restores_only_the_two_custom_routes(self):
        import ast
        tree = ast.parse((ROOT/'tests/fresh/update.py').read_text())
        helper = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                      and node.name == 'replace_fixture_routes')
        routes = self.repo/'includes.conf'
        env = {'ROUTES': routes}
        exec(compile(ast.Module(body=[helper], type_ignores=[]), 'update.py', 'exec'), env)
        original = 'location = /ws {}\nlocation = /grpc {}\n'
        routes.write_text(original)
        paths = [('/ws', '/custom-ws'), ('/grpc', '/audit/custom-rpc')]
        env['replace_fixture_routes'](paths)
        self.assertEqual(routes.read_text(), 'location = /custom-ws {}\nlocation = /audit/custom-rpc {}\n')
        routes.write_text(routes.read_text() + 'location = /new {}\n')
        env['replace_fixture_routes']((custom, previous) for previous, custom in paths)
        self.assertEqual(routes.read_text(), original + 'location = /new {}\n')

    def test_retained_recovery_requires_a_current_completed_onfailure_unit(self):
        import ast
        from types import SimpleNamespace

        tree = ast.parse((ROOT/'tests/fresh/update.py').read_text())
        helper = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                      and node.name == 'wait_for_retained_recovery')
        code = compile(ast.Module(body=[helper], type_ignores=[]), 'update.py', 'exec')

        def state(active, finished, pid=0, exit_code=1):
            return (f'ActiveState={active}\nExecMainExitTimestampMonotonic={finished}\n'
                    f'MainPID={pid}\nExecMainStatus={exit_code}\nResult=exit-code\n')

        states = iter((state('failed', 20), state('activating', 0, pid=123), state('failed', 50)))
        sleeps = []
        env = dict(checks=SimpleNamespace(run=lambda *args: next(states)),
                   time=SimpleNamespace(monotonic=lambda: 0, sleep=sleeps.append))
        exec(code, env)
        env['wait_for_retained_recovery'](42)
        self.assertEqual(sleeps, [0.1, 0.1])
        env['checks'].run = lambda *args: state('failed', 50, exit_code=75)
        with self.assertRaisesRegex(AssertionError, '75'):
            env['wait_for_retained_recovery'](42)

    def test_retained_update_cannot_start_from_a_stale_xray_config(self):
        import ast
        from contextlib import closing
        import shutil
        import sqlite3
        from types import SimpleNamespace
        import uuid

        tree = ast.parse((ROOT/'tests/fresh/update.py').read_text())
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                     and node.name == 'retained_without_user_write']
        xray = self.repo/'xray'
        config = xray.with_name('config.json')
        db = self.repo/'x-ui.db'
        state = self.repo/'state.json'
        state.write_text('{}')
        with sqlite3.connect(db) as connection:
            connection.execute('CREATE TABLE settings(key,value)')
        (self.repo/'update-previous-xray').write_text('historical')
        template = {'outbounds': []}
        config.write_text('{"outbounds":[]}')
        ready = []

        def verify(state, *, target):
            if target:
                self.assertFalse(ready)
                ready.append('boot')
                return
            self.assertFalse(config.exists(), 'Previous Xray config survived the stop/start fixture')
            self.assertEqual(xray.read_text(), 'historical')
            with sqlite3.connect(db) as connection:
                saved, = connection.execute('SELECT value FROM settings').fetchone()
            self.assertEqual(json.loads(saved), template)
            config.write_text(saved)
            ready.append('verified')

        class WorkerReached(Exception):
            pass

        def invoke(fault):
            self.assertEqual(fault, 'idle-after-start')
            self.assertEqual(ready, ['boot', 'verified'], 'Worker started while only the stale config passed -test')
            raise WorkerReached()

        downloads = []

        def extract(version, sha256, directory, names):
            downloads.append(version)
            self.assertEqual(names, ('xray',))
            self.assertRegex(sha256, r'^[0-9a-f]{64}$')
            (directory/'xray').write_text('historical')

        env = dict(ROOT=self.repo, DB=db, XRAY=xray, STATE=state, uuid=uuid, tempfile=tempfile,
                   Path=Path, closing=closing, sqlite3=sqlite3, shutil=shutil, json=json,
                   time=__import__('time'), checks=SimpleNamespace(run=lambda *args: None),
                   subprocess=SimpleNamespace(run=lambda *args, **kwargs: SimpleNamespace(returncode=0)),
                   fixture_panel=lambda _: self.assertEqual(ready, ['boot'], 'Panel API used before boot health'),
                   effective_template=lambda _: template,
                   extract_xray_release=extract,
                   prepare_target_restart=lambda: None, invoke_fault=invoke,
                   update_worker=lambda: SimpleNamespace(verified_health=verify))
        exec(compile(ast.Module(body=functions, type_ignores=[]), 'update.py', 'exec'), env)
        for version in ('26.10.21', '26.11.9'):
            with self.subTest(version=version):
                ready.clear(); downloads.clear(); template['outbounds'].clear()
                config.write_text('{"outbounds":[]}')
                env['checks'].run = lambda *args: f'Xray {version} fixture' if args[-1]=='version' else None
                with self.assertRaises(WorkerReached):
                    env['retained_without_user_write']()
                self.assertEqual(downloads, [] if version=='26.10.21' else ['26.10.21'])

    def test_agh_failure_evidence_adds_only_allowlisted_restore_and_update_context(self):
        from contextlib import redirect_stdout
        import io

        d = self.diagnostics()
        awg = b'CI AWG transfer failure: curl=56 bytes=0 expected=35 client-alive=1\n'
        context = b'CI AWG context: enabled-agh socks=connected http=000 origin=ok owner=ok client-xray=missing\n'
        self.assertEqual(d.awg_transfer_failure(awg + context),
            dict(curl_exit=56, body_bytes=0, expected_bytes=35, client_alive=True,
                 restore='enabled-agh', socks='connected', http_status=0, origin='ok',
                 owner='ok', client_xray='missing'))
        self.assertNotIn('restore', d.awg_transfer_failure(awg + context.replace(b'enabled-agh', b'private-url')))
        self.assertNotIn('origin', d.awg_transfer_failure(awg + context.replace(b'origin=ok', b'origin=private-url')))
        env = self.acceptance('post-start-failure-without-user-write',
            lambda command, *args, **kwargs: subprocess.CompletedProcess([], 1, (
                b'CI Update exit idle-after-start: 1\n'
                b'CI Update journal idle-after-start: before-journal\n'
                b'CI Update trace idle-after-start: managed.py:707,database.py:35\n'
                b'CI Update reason idle-after-start: sqlite-not-open\n'
                b'CI Update trace idle-after-start: private-url\n'
                b'CI Update reason idle-after-start: private-url\n'), b''))
        with redirect_stdout(io.StringIO()) as output, self.assertRaisesRegex(AssertionError, 'Guest phase failed'):
            env['invoke']('update.retained_without_user_write()', 'target-retained-idle')
        self.assertEqual(env['report']['update_idle_failure'],
            dict(exit='1', journal='before-journal', trace='managed.py:707,database.py:35',
                 reason='sqlite-not-open'))
        self.assertNotIn('private-url', json.dumps(env['report']))
        self.assertIn('::notice title=Full Fresh idle-after-start::', output.getvalue())
        self.assertNotIn('private-url', output.getvalue())

    def test_agh_native_update_waits_for_listeners_before_health(self):
        import ast

        tree = ast.parse((ROOT/'tests/fresh/checks.py').read_text())
        call = next(node for node in ast.walk(tree)
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == 'private_command' and isinstance(node.args[0], ast.Constant)
                    and node.args[0].value == 'signed-updated-health')
        command = ast.literal_eval(call.args[1])
        with tempfile.TemporaryDirectory() as directory:
            helper = Path(directory)/'managed-adguard.sh'
            helper.write_text(
                'tries=0\nagh_config() { return 0; }\nagh_unit() { return 0; }\n'
                'agh_listeners() { tries=$((tries + 1)); echo listener; (( tries == 2 )); }\n'
                'agh_health() { echo health; (( tries == 2 )); }\n'
                'agh_dns_probe() { echo dns; }\n'
            )
            command[-1] = command[-1].replace('/usr/local/lib/3x-ui-pro/managed-adguard.sh', str(helper))
            result = subprocess.run(command, capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), ['listener', 'listener', 'health', 'dns'])

    def test_native_agh_failure_reports_only_the_current_operation(self):
        import contextlib
        import io

        diagnostics = self.diagnostics()
        restored = 'cat /root/pilot/agh-update-acceptance/restore-historical.private.log'
        dns = 'cat /root/pilot/dns-diagnostics.jsonl'
        secret = 'PRIVATE-SESSION-https://secret.invalid/token'
        frame = b'  File "/root/pilot/checks.py", line 1145, in _native_agh_update\n'
        (self.repo/'failure.private.log').mkdir()
        for name, status, ready, reads in (
                ('enable-repeat', '7', False, []),
                ('enable-repeat', '7', True, [dns]),
                ('enable-repeat', 'timeout', True, [dns]),
                ('restore-historical', '7', True, [dns, restored])):
            commands = []

            def ssh(command, *args, **kwargs):
                if command.startswith('python3 -c'):
                    reset = 'CI Fresh evidence reset\r\n' if ready else ''
                    marker = f'CI AGH operation failure: {name} {status}\r\n'
                    return subprocess.CompletedProcess([], 1, (reset+marker).encode(), frame+secret.encode())
                commands.append(command)
                if command == restored:
                    raise RuntimeError(secret)
                if command == dns and status == '7':
                    raise subprocess.TimeoutExpired(secret, 3)
                return subprocess.CompletedProcess([], 0, secret.encode(), b'')

            with self.subTest(operation=name, status=status, ready=ready), \
                    contextlib.redirect_stdout(io.StringIO()) as output, \
                    contextlib.redirect_stderr(io.StringIO()) as errors:
                env = self.acceptance('native-agh-update', ssh)
                env['report']['native-agh-update'] = 'PASS'
                env['report']['native-agh-update_dns_probes'] = ['stale']
                with self.assertRaisesRegex(AssertionError, 'Guest phase failed') as failure:
                    env['invoke']('checks.native_agh_update()', 'native-agh-update')
                env['record_failure'](failure.exception)
                self.assertEqual(commands, reads)
                report = env['report']
                self.assertEqual(report['failure_location'], 'checks.py:1145')
                self.assertEqual(report['failure_operation'], 'native-agh-update')
                self.assertEqual(report['failure_exit'], 1)
                self.assertEqual(report['failure_category'], 'guest-exit')
                self.assertNotIn('native-agh-update', report)
                self.assertNotIn('native-agh-update_dns_probes', report)
                detail = dict(name=name, category='timeout') if status == 'timeout' else dict(name=name, exit_code=7)
                self.assertEqual(report['agh_operation_failure'], detail)
                self.assertNotIn(secret, output.getvalue()+errors.getvalue()+json.dumps(report))
        self.assertIsNone(diagnostics.agh_operation_failure(b'CI AGH operation failure: unknown-command 11\n'))
        awg = b'CI AWG transfer failure: curl=52 bytes=0 expected=35 client-alive=1'
        self.assertEqual(diagnostics.awg_transfer_failure(awg + b'\r\n'),
                         dict(curl_exit=52, body_bytes=0, expected_bytes=35, client_alive=True))
        self.assertIsNone(diagnostics.awg_transfer_failure(awg + b' private payload\n'))

    def test_fresh_guest_result_must_belong_to_current_successful_call(self):
        for ready, body, expected in ((False, b'{"ok": true}', False),
                                      (True, b'', False), (True, b'{}', False),
                                      (True, b'{"ok": false}', False), (True, b'{"ok": true}', True)):
            reads = []

            def ssh(command, *args, **kwargs):
                if command.startswith('python3 -c'):
                    reset = b'CI Fresh evidence reset\n' if ready else b''
                    return subprocess.CompletedProcess([], 0, reset, b'')
                reads.append(command)
                return subprocess.CompletedProcess([], int('dns-diagnostics' in command), body, b'')

            with self.subTest(ready=ready, body=body):
                env = self.acceptance('legacy-installation', ssh)
                if expected:
                    env['invoke']('checks.installed()', 'installed')
                    self.assertEqual(env['report']['legacy-installation'], 'PASS')
                else:
                    with self.assertRaises((AssertionError, ValueError)):
                        env['invoke']('checks.installed()', 'installed')
                    self.assertNotIn('legacy-installation', env['report'])
                if not ready:
                    self.assertEqual(reads, [])

    def test_install_failure_keeps_first_result_when_ssh_diagnostics_fail(self):
        frame = b'  File "/root/pilot/install.py", line 137, in install\n'
        for ready in (False, True):
            reads = []

            def ssh(command, *args, **kwargs):
                if command.startswith('python3 -c'):
                    reset = b'CI Fresh evidence reset\n' if ready else b''
                    return subprocess.CompletedProcess([], 41, reset, frame)
                reads.append(command)
                raise subprocess.TimeoutExpired('fixture', 5)

            with self.subTest(ready=ready):
                env = self.acceptance('install-update-base', ssh)
                with self.assertRaisesRegex(AssertionError, 'Unexpected real-main result'):
                    env['install']('positive', 'a'*40, update_base=True)
                self.assertEqual(env['report'], dict(failure_phase='install-update-base',
                    failure_operation='install-positive', failure_category='guest-exit',
                    failure_exit=41, failure_location='install.py:137'))
                self.assertEqual(reads, ['cat /root/pilot/installer.raw.log',
                                         'cat /root/pilot/install-result.json'] if ready else [])

        def ssh_timeout(*args, **kwargs):
            raise subprocess.TimeoutExpired('fixture', 5)

        env = self.acceptance('legacy-installation', ssh_timeout)
        try:
            env['invoke']('checks.installed()', 'installed')
        except subprocess.TimeoutExpired as error:
            env['record_failure'](error)
        self.assertEqual(env['report']['error_class'], 'TimeoutExpired')
        self.assertEqual(env['report']['failure_category'], 'timeout')
        self.assertEqual(env['report']['failure_operation'], 'installed')
        self.assertNotIn('failure_exit', env['report'])
        self.assertRegex(env['report']['failure_location'], r'^acceptance\.py:[0-9]+$')

    def test_install_success_requires_current_result_and_matching_installer(self):
        import hashlib

        digest = hashlib.sha256((ROOT/'x-ui-latest.sh').read_bytes()).hexdigest()
        for ready, passed, sha, expected in ((False, True, digest, False),
                (True, False, digest, False), (True, True, '0'*64, False), (True, True, digest, True)):
            reads = []
            report = dict(passed=passed, installer_sha256=sha, main_exit=0, main_seconds=1.0)

            def ssh(command, *args, **kwargs):
                if command.startswith('python3 -c'):
                    reset = b'CI Fresh evidence reset\n' if ready else b''
                    return subprocess.CompletedProcess([], 0, reset, b'')
                reads.append(command)
                if command.endswith('/install-result.json'):
                    return subprocess.CompletedProcess([], 0, json.dumps(report).encode(), b'')
                return subprocess.CompletedProcess([], 1, b'', b'')

            with self.subTest(ready=ready, passed=passed, correct_sha=sha==digest):
                env = self.acceptance('maximum-install', ssh)
                if expected:
                    env['install']('positive', 'a'*40)
                    self.assertEqual(env['report']['maximum-install'], 'PASS')
                else:
                    with self.assertRaises(AssertionError):
                        env['install']('positive', 'a'*40)
                    self.assertNotIn('maximum-install', env['report'])
                if not ready:
                    self.assertEqual(reads, [])

    def test_reinstall_backup_failure_publishes_only_known_labels(self):
        def ssh(command,*args,**kwargs):
            if command.startswith('python3 -c'):
                output = 'CI Fresh evidence reset\n'
                for label in env['backup_failure_labels'](error):
                    output += 'CI Backup failure: '+label+'\n'
                output += 'CI Backup failure: sqlite private\n'
                return subprocess.CompletedProcess([],1,output.encode(),b'private')
            return subprocess.CompletedProcess([],1,b'',b'')
        for message, expected in (
            ('Cannot return x-ui', ['panel-start']),
            ('Cannot recover AdGuard Home', ['agh-start']),
            ('==> Collecting consistent runtime snapshot\n[WARN] Cannot restore x-ui after Backup.',
             ['panel-start','snapshot']),
            ('==> Collecting managed configuration and web content\n[WARN] Cannot restore AdGuardHome after Backup.',
             ['agh-start','collect']),
        ):
            with self.subTest(message=message):
                error = '==> Backup preflight\nprivate\n'+message
                env=self.acceptance('reinstall-prepare',ssh)
                with self.assertRaises(AssertionError):
                    env['invoke']('checks.prepare_reinstall()','reinstall-prepare')
                self.assertEqual(env['report']['reinstall_backup_failure'],[*expected,'preflight'])
                self.assertNotIn('private',json.dumps(env['report']))

    def test_reinstall_rejects_stale_or_failed_main(self):
        import hashlib
        digest=hashlib.sha256((ROOT/'x-ui-latest.sh').read_bytes()).hexdigest()
        for scenario, code in (('positive',0),('reinstall',73)):
            def ssh(command, *args, **kwargs):
                if command.startswith('python3 -c'):
                    return subprocess.CompletedProcess([],0,b'CI Fresh evidence reset\n',b'')
                if command.endswith('/install-result.json'):
                    result=dict(scenario=scenario,main_exit=code,passed=True,installer_sha256=digest,main_seconds=1.0)
                    return subprocess.CompletedProcess([],0,json.dumps(result).encode(),b'')
                return subprocess.CompletedProcess([],1,b'',b'')
            env=self.acceptance('reinstall-main',ssh)
            with self.assertRaisesRegex(AssertionError,'Full reinstall did not complete'):
                env['install']('reinstall','a'*40)
            self.assertNotIn('reinstall-main',env['report'])

    def test_service_diagnostics_publish_only_unit_states_and_ports(self):
        from unittest.mock import patch
        diagnostics = self.diagnostics()
        sample = 'udp UNCONN 0 0 *:53 *:*\ntcp LISTEN 0 1 *:443 *:*'
        metadata = self.repo/'agh.json'
        metadata.write_text(json.dumps({'web_port': 8080, 'dns_port': 53}))
        with patch.object(diagnostics.subprocess, 'run', return_value=subprocess.CompletedProcess([], 3, 'failed\n')), \
                patch.object(diagnostics.subprocess, 'check_output', return_value=sample):
            lines = list(diagnostics.agh_listener_diagnostics(metadata))
        self.assertEqual(lines, ['Expected ports AdGuardHome web tcp/8080, DNS udp/53, nginx tcp/443',
                                 'AdGuardHome is-active=failed', 'nginx is-active=failed',
                                 'x-ui is-active=failed', 'Listening ports tcp/443, udp/53'])
        guest = '\r\n'.join('CI service: '+line for line in lines+[
            'is-active check failed for apt-daily.timer', 'nginx is-active=private-data',
            'Listening ports tcp/443 https://private.invalid/secret', 'is-active check failed for private-unit',
        ])
        self.assertEqual(list(diagnostics.public_service_diagnostics(guest.encode())),
                         lines+['is-active check failed for apt-daily.timer'])

    def test_listener_deadline_identifies_role_and_category_without_raw_output(self):
        check=self.diagnostics().require_listener
        for kind,role,port in (('tcp','WS',12000),('udp','AWG',8443),('u_str','XHTTP','/run/test.sock'),
                               ('tcp','AGH HTTP',12002),('udp','AGH DNS',12003)):
            with self.subTest(role=role):
                endpoint = str(port) if kind=='u_str' else '127.0.0.1:'+str(port)
                row = f'{kind} LISTEN 0 123 {endpoint} *:* sensitive pid=54321,fd=3'
                check(row,role,kind,port,54321)
                for listing,reason in (('', 'missing'),(row.replace('54321','456'),'owner')):
                    with self.assertRaises(AssertionError) as failure:
                        check(listing,role,kind,port,54321)
                    self.assertIn(role,str(failure.exception))
                    self.assertIn(reason,str(failure.exception))
                    self.assertIn('Unix' if kind=='u_str' else kind.upper(),str(failure.exception))
                    self.assertNotIn('sensitive',str(failure.exception))
                    diagnostic='readiness '+str(failure.exception)
                    output=('CI service: '+diagnostic+'\nCI service: '+diagnostic+' private').encode()
                    self.assertEqual(list(self.diagnostics().public_service_diagnostics(output)),[diagnostic])

    def test_dns_wire_contract_and_safe_probe_failures(self):
        d = self.diagnostics()
        ident=b'\x12\x34'
        question=b'\x07private\x07invalid\0'+struct.pack('!HH',1,1)
        answer=b'\xc0\x0c'+struct.pack('!HHIH',1,1,60,4)+bytes([203,0,113,7])
        extra=b'\xc0\x0c'+struct.pack('!HHIH',16,1,60,3)+b'\x02ok'
        packet=ident+struct.pack('!5H',0x8180,1,1,0,1)+question+answer+extra
        self.assertTrue(d.dns_metrics(packet,ident)['expected_a'])  # A need not be the packet suffix
        for probe in ('native_udp','doh_get','doh_post'):
            for data, field in ((b'bad','parse_valid'), (b'xx'+packet[2:],'transaction_id_match'),
                                (packet[:3]+b'\x83'+packet[4:],'rcode'),
                                (packet.replace(bytes([203,0,113,7]),bytes([203,0,113,8])),'expected_a')):
                with self.subTest(probe=probe,field=field):
                    with self.assertRaises(AssertionError):d.validate_dns(data,ident,probe,0.25)
                    payload=json.loads(str(self._read_dns_failure(d,data,ident,probe)))
                    self.assertEqual(payload['probe'],probe)
                    self.assertNotIn('private',json.dumps(payload))
            self.assertTrue(d.validate_dns(packet,ident,probe,0.25)['expected_a'])
        with self.assertRaises(ValueError):d.validate_dns(packet,ident,'secret URL',1)

    def test_dns_probe_records_success_and_failure_without_secret(self):
        diagnostics = self.diagnostics()
        secret = 'PRIVATE-DNS-NAME-https://secret.invalid/token'
        for probe in ('native_udp','doh_get','doh_post'):
            records = []
            def failure(): raise OSError(secret)
            with self.assertRaises(AssertionError) as caught:
                diagnostics.probe_dns(probe, b'aa', failure, records.append)
            self.assertEqual(len(records), 1)
            self.assertTrue(records[0]['transport_error'])
            self.assertEqual(records[0]['probe'], probe)
            self.assertNotIn(secret, str(caught.exception)+json.dumps(records))
            records.clear()
            with self.assertRaises(AssertionError):
                diagnostics.probe_dns(probe, b'aa', lambda:b'bad packet', records.append)
            self.assertEqual(len(records), 1)
            self.assertFalse(records[0]['parse_valid'])

    def _read_dns_failure(self, diagnostics, data, ident, probe):
        try:diagnostics.validate_dns(data,ident,probe,0.25)
        except AssertionError as error:return error
        self.fail('DNS negative unexpectedly passed')


    def test_fresh_scenario_groups_preserve_all_phases_and_native_agh_update(self):
        import ast
        import time
        from types import SimpleNamespace
        tree=ast.parse((ROOT/'tests/fresh/acceptance.py').read_text())
        names = {'fresh_acceptance', 'boot_restore_pair', 'boot_restore_target', 'debian_acceptance'}
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
        positive=['maximum-install','manager-backup','transport-consumers','AWG-payload','tech0-RED-GREEN',
                  'installed-renewal-hooks','cold-boot','cold-transport-consumers','change-domains','restore-before-domains','native-agh-update',
                  'reinstall-prepare','reinstall-main','reinstall-verify']
        agh=['install-update-base','prepare-update-base-cdn','backup-previous-release','update-failure-and-recovery',
             'interrupted-file-switch','blocked-cold-recovery','update-after-cold-recovery',
             'legacy-installation','legacy-installation','legacy-installation','mtr-start-intent-recovery',
             'restore-fixture-routes','post-start-failure-without-user-write',
             'restore-after-native-xray-failure','external-write-before-commit','external-write-before-commit',
             'restore-previous-release','native-panel-upgrade','restore-pair-interruption','restore-pair-cold']
        negative=['mandatory-dependency-negative','DoT-outage-partial-install','DoT-outage-core-consumers',
                  'DoT-outage-vpm-backup','DoT-outage-backup-consumers']
        with tempfile.TemporaryDirectory() as directory:
            for group,disks in (('all',6),('positive',3),('agh',1),('negative',2),('debian',2)):
                events=[];calls=[];group_root=Path(directory)/group;group_root.mkdir()
                env=dict(ROOT=group_root,phase='',re=re,time=time,report={})
                def record(kind):
                    events.append((kind,env['phase']))
                    if kind=='phase':env['report'][env['phase']]='PASS'
                def ssh(command, *args, **kwargs):
                    if command.startswith('systemctl '):
                        calls.append(command)
                    return SimpleNamespace(returncode=0,stdout=b'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa\n')
                if group in ('all','agh'):
                    (group_root/'update-base-ref').write_text('b'*40+'\n')
                def copy_checkpoint(args, *, check, timeout):
                    self.assertEqual(args, ['cp','--reflink=auto','--sparse=always',
                                            '/pilot/disk.raw',group_root/'before-retention.raw'])
                    self.assertTrue(check)
                    self.assertGreater(timeout, 0)
                    args[-1].write_text('private checkpoint')
                    record('checkpoint')
                installs=[];invocations=[]
                env.update(subprocess=SimpleNamespace(run=copy_checkpoint),
                    fresh_disk=lambda:record('disk'),boot=lambda:record('boot'),poweroff=lambda:record('off'),
                    install=lambda scenario,*args,**kwargs:(record('phase'),calls.append(scenario),installs.append((scenario,args,kwargs))),
                    invoke=lambda expression,*args,**kwargs:(record('phase'),calls.append(expression),invocations.append((expression,args,kwargs))),
                    external_update_write=lambda:record('external-write'),
                    vm=SimpleNamespace(kill=lambda:record('kill'),wait=lambda **kwargs:record('wait')),
                    ssh=ssh)
                exec(compile(ast.Module(body=functions,type_ignores=[]),'acceptance.py','exec'),env)
                env['fresh_acceptance']('a'*40,group)
                positive_phases=[positive[0],'fresh-agh-external-outage',*positive[:6],'installed-renewal-hooks','cold-boot',*positive[6:],
                                 'dot-restore-source','dot-restore-source','dot-clean-target','dot-change-panel']
                debian_phases=['debian-installation','debian-installed','debian-backup',
                               'backup-service-policy','backup-service-policy','debian-interrupted',
                               'debian-source-cold-boot','debian-source-cold-boot',
                               'debian-restore','debian-restored','debian-target-cold-boot']
                self.assertEqual([phase for kind,phase in events if kind=='phase'],
                                 (positive_phases if group in ('all','positive') else [])+
                                 (agh if group in ('all','agh') else [])+
                                 (negative if group in ('all','negative') else [])+
                                 (debian_phases if group == 'debian' else []))
                positive_calls=['positive','checks.fresh_agh_external_outage()','checks.installed()','checks.manager_backup()','checks.transports()',
                    'checks.amneziawg()','checks.search_domain_regression()','checks.renewal()',
                    'checks.disabled_cold_boot(prepare=True)','checks.disabled_cold_boot()',
                    'checks.installed(cold=True)','checks.transports()','checks.change_domains()',
                    'checks.restore_before_domains()',
                    'systemctl is-active --quiet x-ui.service && systemctl reset-failed x-ui.service',
                    'checks.native_agh_update()',
                    'systemctl is-active --quiet x-ui.service && systemctl reset-failed x-ui.service',
                    'checks.prepare_reinstall()','reinstall','checks.verify_reinstall()',
                    'dot-restore-source','checks.restore_source(dot=True)',
                    'checks.restore_dot_target()','checks.change_dot_panel()']
                agh_calls=['positive','__import__("update").prepare_base_cdn()',
                    '__import__("update").save_previous_release_backup()',
                    '__import__("update").rollback_cases()','__import__("update").interrupt_switch()',
                    '__import__("update").failed_boot()','__import__("update").verify_cold_recovery()',
                    '__import__("update").prepare_legacy_installation()','checks.installed(legacy=True)',
                    'checks.transports(positive_only=True, edge_profiles="pre-update-edge-profiles.json")',
                    '__import__("update").verify_mtr_recovery()',
                    '__import__("update").remove_customer_fixture()',
                    '__import__("update").retained_without_user_write()',
                    '__import__("update").restore_previous_release(native=True)',
                    '__import__("update").await_external()','__import__("update").retained()',
                    '__import__("update").restore_previous_release()','__import__("update").native_panel_upgrade()',
                    '__import__("update").cold_restore_pair()','__import__("update").cold_restore_pair(cold=True)']
                negative_calls=['dependency','dot-outage','checks.transports(vision=False, ws_grpc=False)',
                    '__import__("update").dot_outage_backup()','checks.transports(vision=False, ws_grpc=False)']
                debian_calls=['debian','checks.debian_stack()','checks.restore_source(dot=True, debian=True)',
                    'checks.cold_backup()','checks.cold_backup(cold=True)','checks.interrupted_stack()','checks.interrupted_stack(cold=True)',
                    'checks.debian_stack(cold=True)','checks.restore_dot_target(debian=True)',
                    'checks.debian_stack(restored=True)','checks.debian_stack(cold=True, restored=True)']
                self.assertEqual(calls,(positive_calls if group in ('all','positive') else [])+
                                       (agh_calls if group in ('all','agh') else [])+
                                       (negative_calls if group in ('all','negative') else [])+
                                       (debian_calls if group == 'debian' else []))
                expected_agh = int(group in ('all','positive'))
                self.assertEqual([entry for entry in invocations if entry[0]=='checks.native_agh_update()'],
                    [('checks.native_agh_update()',('native-agh-update',1200),{'tty':True})] * expected_agh)
                self.assertEqual(calls.count('checks.native_agh_update()'), expected_agh)
                self.assertEqual([phase for kind,phase in events if kind=='phase'].count('native-agh-update'), expected_agh)
                self.assertEqual(sum(kind=='disk' for kind,_ in events),disks)
                if group in ('all', 'negative'):
                    start = events.index(('phase', 'DoT-outage-partial-install'))
                    self.assertEqual(events[start:], [('phase', phase) for phase in negative[1:]] +
                                     [('off', 'DoT-outage-backup-consumers')])
                if group == 'debian':
                    self.assertEqual(installs,[('debian',('a'*40,),{})])
                    self.assertEqual([event for event in events if event[0] in ('disk','boot','off')],
                        [('disk','debian-installation'),('boot','debian-installation'),('off','backup-service-policy'),
                         ('boot','backup-service-policy'),('off','debian-interrupted'),
                         ('boot','debian-source-cold-boot'),('off','debian-source-cold-boot'),
                         ('disk','debian-restore'),('boot','debian-restore'),('off','debian-restored'),
                         ('boot','debian-target-cold-boot'),('off','debian-target-cold-boot')])
                if group=='agh':
                    self.assertEqual(installs,[('positive',('b'*40,),{'update_base':True})])
                    checkpoint=events.index(('checkpoint','restore-fixture-routes'))
                    self.assertEqual(events[checkpoint-1:checkpoint+2],[
                        ('off','restore-fixture-routes'), ('checkpoint','restore-fixture-routes'),
                        ('boot','post-start-failure-without-user-write')])
                    self.assertEqual((group_root/'disk.raw').read_text(),'private checkpoint')
                    restart=events.index(('boot','external-write-before-commit'))
                    self.assertEqual(events[restart-1],('off','restore-after-native-xray-failure'))
                    restore=events.index(('boot','restore-previous-release'))
                    self.assertEqual(events[restore-1:restore+2],[
                        ('off','external-write-before-commit'), ('boot','restore-previous-release'),
                        ('phase','restore-previous-release')])
                    self.assertEqual(events[-1],('off','restore-pair-cold'))
                if group in ('all','negative'):
                    for phase in negative[:2]:
                        boot_index=events.index(('boot',phase))
                        self.assertEqual(events[boot_index-1][0],'disk')
                if group in ('all','positive'):
                    native=events.index(('phase','native-agh-update'))
                    self.assertEqual(events[native-1:native+6], [('phase','restore-before-domains'),
                        ('phase','native-agh-update'), ('phase','reinstall-prepare'), ('phase','reinstall-main'),
                        ('phase','reinstall-verify'), ('off','reinstall-verify'), ('disk','dot-restore-source')])
                    self.assertIn(('reinstall',('a'*40,),{}),installs)
                    self.assertEqual(env['report']['full_reinstall'],'PASS')
                    cold=events.index(('boot','cold-boot'))
                    self.assertEqual(events[cold-1][0],'off')
                    self.assertNotIn(('disk','cold-boot'),events)
                    restored = events.index(('boot', 'dot-clean-target'))
                    self.assertEqual(events[restored-2:restored],
                                     [('off', 'dot-restore-source'), ('disk', 'dot-clean-target')])
            events.clear()
            with self.assertRaises(ValueError):env['fresh_acceptance']('a'*40,'unknown')
            self.assertEqual(events,[])
        main=next(node for node in tree.body if isinstance(node,ast.If) and ast.unparse(node.test)=="__name__ == '__main__'")
        restore=next(node for node in ast.walk(main) if isinstance(node,ast.If) and 'XUI_RESTORE_ACCEPTANCE' in ast.unparse(node.test))
        self.assertEqual(ast.unparse(restore.body[0]),'restore_acceptance(ref)')
        self.assertNotIn('fresh_acceptance',ast.unparse(ast.Module(body=restore.body,type_ignores=[])))

    def test_update_base_answers_match_historical_installer(self):
        import ast
        tree = ast.parse((ROOT/'tests/fresh/install.py').read_text())
        answers = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name=='install_answers')
        env = {}
        exec(compile(ast.Module(body=[answers],type_ignores=[]), 'install.py', 'exec'), env)
        script = r"""
source "$1"
PANEL_VERSION=$2
select_security && select_additional_connections && select_warp_ru && select_adguard && select_dot && select_client || exit 1
if read -r extra; then exit 1; fi
printf 'OPTIONS %s %s %s %s %s %s %s %s %s\n' "$INSTALL_SECURITY" "$INSTALL_WS_GRPC" "$INSTALL_VISION" "$INSTALL_AWG" \
    "$INSTALL_XHTTP_CDN" "$INSTALL_WARP_RU" "$INSTALL_AGH" "$INSTALL_AGH_DOT" "$CREATE_CLIENT"
if [[ -n $PANEL_VERSION ]]; then
    PANEL_TAG=$PANEL_VERSION
    INSTALL_XHTTP_CDN=y
    preflight_xhttp_cdn && exit 1
fi
exit 0
"""
        for scenario, upstream, expected in (('positive', None, b'y y y y y n y n y'),
                ('positive', 'v3.10.2', b'y y y y n n y n y'), ('debian', None, b'y y y y y n y y y')):
            with self.subTest(scenario=scenario, upstream=upstream):
                proc = subprocess.run(['bash','-c',script,'fixture',ROOT/'x-ui-latest.sh',upstream or ''],
                    input=env['install_answers'](scenario,upstream),capture_output=True,timeout=15,check=True)
                self.assertIn(b'OPTIONS '+expected+b'\n',proc.stdout)
                if upstream:
                    self.assertIn(b'XHTTP CDN requires the verified 3X-UI baseline',proc.stdout)

    def test_fresh_final_check_fails_closed_for_all_job_results(self):
        import ast, itertools
        graph = workflow()['jobs']
        script = commands(graph['fresh'])
        code = script.split("python3 - <<'PYRESULT'\n")[1].split('\nPYRESULT')[0]
        function = next(node for node in ast.parse(code).body if isinstance(node, ast.FunctionDef))
        env = {}
        exec(compile(ast.Module(body=[function], type_ignores=[]), 'ci-result', 'exec'), env)
        states = ('success', 'failure', 'cancelled', 'skipped', '')
        groups = ('positive', 'agh', 'negative', 'debian')
        for mode in ('docs-only', 'fast', 'full', '', 'unknown'):
            for scope, fast, *results in itertools.product(states, repeat=6):
                jobs = {'scope': {'outputs': {'mode': mode, 'sha': self.base}, 'result': scope},
                        'fast': {'result': fast}}
                jobs.update({name: {'result': value} for name, value in zip(groups, results)})
                expected = (scope == 'success' and (
                    (mode == 'docs-only' and fast == 'skipped' and results == ['skipped'] * 4)
                    or (mode == 'fast' and fast == 'success' and results == ['skipped'] * 4)
                    or (mode == 'full' and fast == 'success' and results == ['success'] * 4)))
                self.assertEqual(env['verify'](jobs, self.base, True) is None, expected, jobs)

        for job in ('fresh', 'result'):
            self.assertEqual(graph[job]['if'], 'always()')
            self.assertEqual(graph[job]['steps'], graph['fresh']['steps'])
            names = graph[job]['needs']
            heavy = groups if job == 'fresh' else ('xhttp', 'backup', 'services', 'debian-native-api',
                                                    'security-systemd')
            always = ['scope'] if job == 'fresh' else ['scope', 'fresh']
            self.assertCountEqual(names, [*always, 'fast', *heavy])
            for mode in ('docs-only', 'fast', 'full'):
                jobs = {name: {'result': 'success' if name in always else 'skipped'} for name in names}
                jobs['scope']['outputs'] = {'mode': mode, 'sha': self.base}
                if mode != 'docs-only':
                    jobs['fast']['result'] = 'success'
                if mode == 'full':
                    for name in heavy:
                        jobs[name]['result'] = 'success'
                self.assertIsNone(env['verify'](jobs, self.base, True))
                self.assertEqual(env['verify'](jobs, self.base, False) is None, mode != 'fast')
                self.assertIsNotNone(env['verify'](jobs, 'f'*40, True))
                for name in names:
                    for value in states:
                        if value != jobs[name]['result']:
                            changed = {**jobs, name: {**jobs[name], 'result': value}}
                            self.assertIsNotNone(env['verify'](changed, self.base, True), (mode, changed))
                for scope in ('success', 'failure'):
                    jobs['scope']['result'] = scope
                    summary = self.repo/'summary'
                    summary.unlink(missing_ok=True)
                    result = subprocess.run(['python3', '-c', code], text=True, capture_output=True,
                        env={**os.environ, 'GITHUB_JOB': job, 'SHA': self.base, 'JOBS': json.dumps(jobs),
                             'FAST_ALLOWED': 'true', 'GITHUB_STEP_SUMMARY': str(summary)})
                    self.assertEqual(result.returncode == 0, scope == 'success', result.stderr)
                    self.assertEqual(summary.read_text().strip(), result.stdout.strip())
                    if scope == 'success' and job == 'result':
                        self.assertIn(self.base, result.stdout)
                        self.assertIn(mode, result.stdout)
                    if scope == 'success' and job == 'fresh' and mode != 'full':
                        self.assertIn('Full Fresh E2E not executed', result.stdout)
                        self.assertNotIn('Full Fresh E2E: PASS', result.stdout)
                        if mode == 'docs-only':
                            self.assertEqual(result.stdout.strip(),
                                'DOCS-ONLY: Full Fresh E2E not executed; documentation scope verified.')

    def test_hosted_graph_routes_full_and_uses_the_event_revision(self):
        ci = workflow()
        self.assertCountEqual(ci['on'], ('pull_request', 'push', 'workflow_dispatch'))
        self.assertCountEqual(ci['on']['pull_request']['types'],
                              ('opened', 'reopened', 'synchronize', 'ready_for_review'))
        self.assertEqual(ci['on']['pull_request']['branches'], ['main'])
        self.assertEqual(ci['on']['push']['branches'], ['main'])
        self.assertEqual(ci['concurrency']['cancel-in-progress'], "${{ github.event_name == 'pull_request' }}")
        self.assertEqual(ci['permissions'], {'contents': 'read'})
        jobs = ci['jobs']
        result = jobs['result']
        self.assertTrue(any(step.get('if') == 'cancelled()' and step.get('run') == 'exit 1'
                            for step in result['steps']))
        self.assertIn("github.event_name == 'pull_request' && toJSON(github.event.pull_request.draft) == 'false' && 'CI (ready)'",
                      ' '.join(result['name'].split()))
        for stage in ('draft', 'main', 'manual'):
            self.assertIn(f'CI ({stage})', result['name'])
        self.assertEqual([key for key, job in jobs.items() if 'CI (ready)' in job['name']], ['result'])
        sha = '${{ github.event.pull_request.head.sha || github.sha }}'
        env = result['steps'][-1]['env']
        self.assertEqual(env['SHA'], sha)
        self.assertEqual(env['JOBS'], '${{ toJSON(needs) }}')
        self.assertIn('github.event.pull_request.draft == true', env['FAST_ALLOWED'])
        for name, job in jobs.items():
            self.assertNotIn('continue-on-error', job)
            self.assertNotIn('permissions', job)
            for step in job['steps']:
                self.assertNotIn('continue-on-error', step)
            if name not in ('fresh', 'result'):
                checkout = job['steps'][0]
                self.assertTrue(checkout['uses'].startswith('actions/checkout@'))
                self.assertEqual(checkout['with']['ref'], sha)
                self.assertEqual(checkout['with']['fetch-depth'], '0')
                self.assertEqual(checkout['with']['persist-credentials'], 'false')
        scope = commands(jobs['scope'])
        self.assertIn('python3 tests/ci_git_identity.py', scope)
        self.assertIn('python3 tests/ci_scope.py', scope)
        runs = '\n'.join(commands(job) for job in jobs.values())
        self.assertEqual(runs.count('python3 tests/ci_scope.py'), 1)
        self.assertEqual(runs.count('--check-completeness'), 1)
        self.assertEqual(jobs['fast']['if'], "needs.scope.outputs.mode != 'docs-only'")
        for name in ('fast', 'xhttp', 'backup', 'services', 'debian-native-api', 'security-systemd'):
            self.assertIn(jobs[name]['needs'], ('scope', ['scope']))
            if name != 'fast':
                self.assertEqual(jobs[name]['if'], "needs.scope.outputs.mode == 'full'")
        for name, axis, targets in (
                ('services', 'os', ('ubuntu-24.04', 'ubuntu-26.04')),
                ('security-systemd', 'distro', ('ubuntu:24.04', 'ubuntu:26.04', 'debian:13'))):
            strategy = jobs[name]['strategy']
            self.assertEqual(strategy['fail-fast'], 'false')
            self.assertEqual(set(strategy['matrix']), {axis})
            self.assertCountEqual(strategy['matrix'][axis], targets)
        self.assertEqual(jobs['services']['runs-on'], '${{ matrix.os }}')
        self.assertIn('python3 tests/run_ci.py --suite services', commands(jobs['services']))

    def test_addressed_runner_selects_exact_ids_once(self):
        prefix = 'test_ci_auto_rerun.CIAutoRerun'
        selected = prefix + '.test_second_attempt_skips'
        command = ['python3', 'tests/run_ci.py', '--suite', 'nonroot', '--test']
        method = subprocess.run(command + [selected, '--test', selected], cwd=ROOT,
                                text=True, capture_output=True)
        self.assertEqual(method.returncode, 0, method.stdout + method.stderr)
        self.assertIn('COMPLETENESS: PASS', method.stdout)
        self.assertIn('Ran 1 test', method.stderr)
        self.assertIn(selected, method.stderr)
        overlap = subprocess.run(command + [prefix, '--test', selected], cwd=ROOT,
                                 text=True, capture_output=True)
        self.assertEqual(overlap.returncode, 0, overlap.stdout + overlap.stderr)
        self.assertEqual(overlap.stderr.count(selected), 1)
        self.assertIn(prefix + '.test_push_only_on_main', overlap.stderr)

    def test_addressed_runner_rejects_bad_options_and_privileges(self):
        import contextlib
        import io
        import sys
        from unittest.mock import patch
        import run_ci

        valid = 'test_ci_auto_rerun.CIAutoRerun.test_second_attempt_skips'
        for args, message in (
                (['--suite', 'nonroot', '--test', ''], 'Empty test ID'),
                (['--suite', 'nonroot', '--test', valid, '--test', 'missing.*'], 'Unknown test ID'),
                (['--suite', 'nonroot', '--test', 'test_domains.Domains'], 'Unknown test ID'),
                (['--check-completeness', '--test', valid], '--test requires --suite'),
                (['--suite', 'root', '--root-shard', '1', '--test', valid], '--test cannot'),
                (['--suite', 'integration', '--integration-shard', '1', '--test', valid], '--test cannot')):
            with self.subTest(args=args):
                result = subprocess.run(['python3', 'tests/run_ci.py', *args], cwd=ROOT,
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(message, result.stderr)
                self.assertNotIn('Ran ', result.stderr)
        for suite, wrong_euid in (('root', 1000), ('systemd', 1000),
                                  ('nonroot', 0), ('integration', 0), ('services', 0)):
            argv = ['run_ci.py', '--suite', suite, '--test', valid]
            with self.subTest(suite=suite), patch.object(sys, 'argv', argv), \
                    patch.object(run_ci.os, 'geteuid', return_value=wrong_euid), \
                    patch.object(run_ci, 'collect') as collect, contextlib.redirect_stderr(io.StringIO()) as error:
                self.assertEqual(run_ci.main(), 1)
                self.assertIn('PRIVILEGE: FAIL', error.getvalue())
                collect.assert_not_called()

    def test_root_shards_cover_canonical_suite_once(self):
        from run_ci import collect, root_shards
        tests = collect()['root']
        shards = root_shards(tests)
        assigned = [case.id() for shard in shards for case in shard]
        self.assertCountEqual(assigned, [case.id() for case in tests])
        self.assertEqual(len(assigned), len(set(assigned)))
        self.assertTrue(all(shards))
        self.assertTrue(all(type(case).__name__ == 'AuditRecovery' for case in shards[2]))
        self.assertTrue(all(type(case).__name__ == 'ManagerBackup' for case in shards[4]))
        self.assertTrue(any(type(case).__name__ == 'ClientRestoreNginx' for case in shards[3]))
        self.assertTrue(all(type(case).__name__ == 'PersonalBackup'
                            for shard in shards[:2] for case in shard))
        self.assertFalse(any(type(case).__name__ in ('PersonalBackup', 'AuditRecovery', 'ManagerBackup')
                             for case in shards[3]))
        rejected = subprocess.run(
            ['python3', 'tests/run_ci.py', '--suite', 'nonroot', '--root-shard', '1'],
            cwd=ROOT, text=True, capture_output=True)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn('--root-shard requires --suite root', rejected.stderr)

    def test_integration_shards_cover_canonical_suite_once(self):
        from run_ci import collect, integration_shards, INTEGRATION_SHARD_1, INTEGRATION_SHARD_2
        from unittest.mock import patch
        tests = collect()['integration']
        shards = integration_shards(tests)
        assigned = [case.id() for shard in shards for case in shard]
        self.assertCountEqual(assigned, [case.id() for case in tests])
        self.assertEqual(len(assigned), len(set(assigned)))
        self.assertTrue(all(shards))
        self.assertEqual([case.id().rsplit('.', 1)[1] for case in shards[0]], list(INTEGRATION_SHARD_1))
        self.assertCountEqual([case.id().rsplit('.', 1)[1] for case in shards[1]], INTEGRATION_SHARD_2)
        with patch('run_ci.INTEGRATION_SHARD_2', INTEGRATION_SHARD_2 + ('test_renamed_or_removed',)):
            with self.assertRaisesRegex(ValueError, 'missing test: test_renamed_or_removed'):
                integration_shards(tests)
        rejected = subprocess.run(
            ['python3', 'tests/run_ci.py', '--suite', 'nonroot', '--integration-shard', '1'],
            cwd=ROOT, text=True, capture_output=True)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn('--integration-shard requires --suite integration', rejected.stderr)
        self.assertIn('bash tests/ci_suites.sh xhttp', WORKFLOW.read_text())

    def test_parallel_suite_commands_propagate_errors_and_isolate_peer_locks(self):
        runner = self.repo/'.local/bin/auto-nginx-ci'
        self.write('.local/bin/auto-nginx-ci', """#!/bin/bash
set -eu
if [[ $1 == --mount-ns ]]; then
    shift
    [[ $* == 'root --root-shard 4' ]] || exit 2
elif [[ $* == 'root --root-shard 4' ]]; then
    exit 2
fi
if [[ $1 == root && $3 == 5 ]]; then
    for n in 1 2 3 4; do test -f "$HOME/root-$n"; done
fi
touch "$HOME/$1-${3:-all}"
echo "$@"
[[ ${FAIL:-} != "${3:-all}" ]]
""")
        runner.chmod(0o755)
        for command, suite, count in (('xhttp', 'integration', 3), ('integration', 'integration', 3),
                                      ('root', 'root', 5)):
            for fail in ('', '2', str(count)):
                for marker in self.repo.glob(suite+'-*'):
                    marker.unlink()
                result = subprocess.run(['bash', 'tests/ci_suites.sh', command], cwd=ROOT,
                    env={**os.environ, 'HOME': str(self.repo), 'GITHUB_ACTIONS': '', 'FAIL': fail},
                    capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, int(bool(fail)), result.stdout+result.stderr)
                for n in range(1, count+1):
                    self.assertEqual(result.stdout.count(f'{suite} --{suite}-shard {n}'), 1)
                self.assertEqual(result.stdout.count('[nonroot] nonroot'), int(command == 'xhttp'))
        script = (ROOT/'tests/ci_suites.sh').read_text()
        self.assertIn('elif [[ $suite == root ]]; then\n        sudo --preserve-env=NGINX_BIN', script)
        self.assertNotIn('sudo', script.split('    else\n', 1)[1])

    def test_kvm_preflight_requires_actual_vm_creation(self):
        import importlib.util
        from unittest.mock import patch, mock_open
        spec=importlib.util.spec_from_file_location('kvm_probe',ROOT/'tests/kvm.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with patch.object(module.os,'sched_getaffinity',return_value=set(range(4))), \
             patch('builtins.open',mock_open()) as opened, \
             patch.object(module.fcntl,'ioctl',side_effect=[12,123]) as ioctl, \
             patch.object(module.os,'close') as close:
            result=module.preflight()
            self.assertEqual(result['accelerator'],'kvm');self.assertEqual(result['available_cpus'],4)
            self.assertEqual([call.args[1] for call in ioctl.call_args_list],[0xAE00,0xAE01])
            close.assert_called_once_with(123)
        with patch.object(module.os,'sched_getaffinity',return_value={0,1,2,3}), \
             patch('builtins.open',side_effect=PermissionError):
            with self.assertRaisesRegex(RuntimeError,'no TCG fallback'):module.preflight()
        for replies in ([12,PermissionError()], [11]):
            with patch.object(module.os,'sched_getaffinity',return_value={0,1,2,3}), \
                 patch('builtins.open',mock_open()), \
                 patch.object(module.fcntl,'ioctl',side_effect=replies):
                with self.assertRaises(RuntimeError):module.preflight()
        with patch.object(module.os,'sched_getaffinity',return_value={0,1}):
            with self.assertRaisesRegex(RuntimeError,'four available CPUs'):module.preflight()

    def test_fresh_workflow_wires_independent_groups_and_kvm_budgets(self):
        jobs = workflow()['jobs']
        fast = commands(jobs['fast'])
        self.assertIn("git ls-files -z -- '*.py'", fast)
        self.assertIn('python3 -m py_compile', fast)
        self.assertIn('bash -n "$script"', fast)
        self.assertIn('bash tests/ci_suites.sh fast', fast)
        checks = (ROOT/'tests/ci_suites.sh').read_text().split('    fast)')[1].split(';;')[0]
        self.assertIn('run_suite nonroot', checks)
        self.assertIn('--test test_integrated_features.IntegratedFeatures.test_current_adguard_helper_builds_valid_domain_checks', checks)
        self.assertIn('run_suite root', checks)
        self.assertIn('--test test_personal_backup.PersonalBackup.test_same_host_restore_keeps_existing_cutover_snapshots', checks)
        self.assertIn('--test test_cover_sites.CoverResources.test_fixed_variants_of_every_template', checks)
        self.assertNotIn('test_all_supplied_variants_and_local_resources', checks)
        self.assertEqual(jobs['fresh']['name'], 'Full fresh installer (ubuntu-26.04)')
        self.assertEqual(jobs['agh']['name'], 'Fresh legacy recovery (ubuntu-26.04)')
        self.assertEqual(jobs['debian']['name'], 'Fresh compatibility (debian-13)')
        for group in ('positive', 'agh', 'negative', 'debian'):
            job = jobs[group]
            self.assertCountEqual(job['needs'], ('scope', 'fast'))
            self.assertEqual(job['if'], "needs.scope.outputs.mode == 'full'")
            self.assertEqual(job['runs-on'], 'ubuntu-26.04')
            self.assertEqual(job['timeout-minutes'], '60')
            self.assertEqual(job['steps'][0], jobs['scope']['steps'][0])
            self.assertEqual(job['steps'][-1]['env']['XUI_FRESH_GROUP'], group)
            self.assertEqual(job['steps'][-1]['run'], 'bash tests/fresh/run.sh')
        script=(ROOT/'tests/fresh/run.sh').read_text()
        self.assertIn('--device=/dev/kvm',script)
        self.assertNotIn('--cpus=',script);self.assertNotIn('--memory=',script)
        self.assertNotIn('--privileged',script)
        self.assertIn('-e "XUI_FRESH_GROUP=$fresh_group"',script)
        self.assertIn('--build-arg "DISTRO=$distro"',script)
        acceptance=(ROOT/'tests/fresh/acceptance.py').read_text()
        self.assertIn("'-smp', '4'",acceptance)
        self.assertIn("'-accel', 'kvm'",acceptance)
        self.assertIn("'-m', '4096'",acceptance)
        self.assertIn('quiet noresume net.ifnames=0', acceptance)
        boot=(ROOT/'tests/systemd/boot.sh').read_text()
        self.assertEqual(re.findall(r'(?m)^guest_memory_mib=(.*)$',boot),['3072'])
        self.assertEqual(boot.count('qemu-system-x86_64 -accel kvm -m "$guest_memory_mib" -smp 4'),2)
        self.assertEqual(boot.count('qemu-system-x86_64'),2)
        self.assertIn('timeout 15m',boot);self.assertIn('timeout 4m',boot)
        self.assertNotIn('accel=tcg',boot+acceptance)
        systemd=commands(jobs['security-systemd'])
        self.assertIn('--network none --device=/dev/kvm',systemd)
        self.assertNotIn('--privileged',systemd)
        result=subprocess.run(['bash','tests/fresh/run.sh'],cwd=ROOT,text=True,capture_output=True,
                              env={**os.environ,'XUI_FRESH_GROUP':'unsupported','XUI_RESTORE_ACCEPTANCE':'0'})
        self.assertEqual(result.returncode,2);self.assertIn('Invalid fresh scenario group',result.stderr)
        selection = script.split('[[ "$ref"',1)[0] + 'printf "%s %s\\n" "$fresh_group" "$distro"'
        for group,restore,distro,expected in (
                ('all','0','debian:13','all ubuntu:26.04'),
                ('positive','0','debian:13','positive ubuntu:26.04'),
                ('agh','0','debian:13','agh ubuntu:26.04'),
                ('negative','0','debian:13','negative ubuntu:26.04'),
                ('debian','0','ubuntu:24.04','debian debian:13'),
                ('debian','1','ubuntu:24.04','all ubuntu:24.04'),
                ('debian','1','ubuntu:26.04','all ubuntu:26.04')):
            result = subprocess.run(['bash','-c',selection],cwd=ROOT,text=True,capture_output=True,check=True,
                env={**os.environ,'XUI_FRESH_GROUP':group,'XUI_RESTORE_ACCEPTANCE':restore,'XUI_TEST_DISTRO':distro})
            self.assertEqual(result.stdout.strip(),expected)


if __name__ == '__main__':
    unittest.main()
