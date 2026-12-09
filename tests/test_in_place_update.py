"""In-place Update cutover and crash recovery, using real SQLite files."""

import importlib.util
import json
import os
import pty
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack, closing, redirect_stdout
from functools import partial
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from release_contract import baseline
from test_domains import DomainFixture

SOURCE = Path(__file__).resolve().parents[1] / 'assets/update/managed.py'
INSTALLER = SOURCE.parents[2] / 'x-ui-latest.sh'
spec = importlib.util.spec_from_file_location('project_update', SOURCE)
update = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update)
database = update.database
resources = sys.modules['resources']


class InPlaceUpdate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.db = self.root / 'x-ui.db'
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        for name, value in [
            ('DB', self.db),
            ('WORK', self.root),
            ('JOURNAL', self.root / 'journal.json'),
            ('MANIFEST', self.root / 'manifest.json'),
        ]:
            self.stack.enter_context(patch.object(update, name, value))
        with closing(sqlite3.connect(self.db)) as db, db:
            db.executescript(
                'CREATE TABLE clients(id INTEGER PRIMARY KEY,sub_id TEXT);'
                'CREATE TABLE client_inbounds(client INTEGER,inbound INTEGER,flow TEXT);'
                "INSERT INTO clients VALUES(1,'first');"
                "INSERT INTO client_inbounds VALUES(1,7,'original flow');"
            )

    def test_health_uses_agh_exit_status_without_dns_warning_in_both_languages(self):
        from unittest.mock import Mock
        with closing(sqlite3.connect(self.db)) as db, db:
            db.executescript("CREATE TABLE settings(key TEXT,value TEXT); INSERT INTO settings VALUES('webBasePath','/panel/'),('subEnable','false');")
        driver = self.root/'driver.sh'
        driver.write_text('[[ "$1" == agh-health ]] || exit 99\nprintf "%s" "$AGH_FIXTURE_OUTPUT"\nexit "$AGH_FIXTURE_STATUS"\n')
        state = {'domains': {'panel': 'panel.example.test'}, 'features': {'adguard': True}}
        original_read = Path.read_text
        def read(path, *args, **kwargs):
            if str(path) == '/sys/fs/cgroup/fixture/cgroup.procs':
                return '456\n'
            return original_read(path, *args, **kwargs)
        def run(*args, **kwargs):
            return resources.run(*args, **kwargs) if args[-1] == 'agh-health' else b''
        domain = Mock()
        domain.Operation.return_value.request.return_value = (200, {}, b'')
        for language, failure in (
            ('en', 'Update failed: driver.sh agh-health exited 17'),
            ('ru', 'Не удалось выполнить обновление: driver.sh agh-health завершилась с кодом 17'),
        ):
            with (
                patch.dict(os.environ, {'UI_LANG':language}),
                patch.object(update, 'DRIVER', driver),
                patch.object(resources, 'DRIVER', driver),
                patch.object(update, 'installation', return_value=({},None,{},[])),
                patch.object(update, 'workers', return_value=True),
                patch.object(update, 'versions', return_value=resources.ComponentVersions(False,False,self.root/'xray')),
                patch.object(update, 'prop', side_effect=lambda unit, key: '123' if key == 'MainPID' else 'fixture' if key == 'ControlGroup' else 'active' if unit == 'AdGuardHome' else 'inactive'),
                patch.object(update.os.path, 'samefile', return_value=True),
                patch.object(update.database, 'holds_database', return_value=True),
                patch.object(Path, 'read_text', read),
                patch.object(update, 'run', side_effect=run) as commands,
                patch.object(update, 'module', return_value=domain),
                patch.object(update, 'subscription_health'),
            ):
                for payload, status in (('', '0'), ('yes\n', '0'), ('no\n', '0'), ('yes\n', '17')):
                    with self.subTest(language=language, payload=payload, status=status):
                        commands.reset_mock()
                        output = StringIO()
                        with (
                            patch.dict(os.environ, {'AGH_FIXTURE_OUTPUT': payload, 'AGH_FIXTURE_STATUS': status}),
                            redirect_stdout(output),
                        ):
                            if status == '0':
                                update.health(state)
                            else:
                                with self.assertRaises(RuntimeError) as error:
                                    update.health(state)
                                update.ui.failed(error.exception)
                        calls = [call for call in commands.call_args_list if call.args[-1] == 'agh-health']
                        self.assertEqual([call.args for call in calls], [('bash', driver, 'agh-health')])
                        if status == '0':
                            self.assertEqual(output.getvalue(), '')
                        else:
                            self.assertIn(failure, output.getvalue())
                            self.assertNotIn('upstream/bootstrap', output.getvalue())

    def test_ui_noop_reports_plan_and_health_without_backup_or_cutover(self):
        for lang, heading, result in (
            ('en', 'UPDATE NOT REQUIRED', 'Result: UP TO DATE'),
            ('ru', 'ОБНОВЛЕНИЕ НЕ ТРЕБУЕТСЯ', 'Результат: UP TO DATE'),
        ):
            with self.subTest(lang=lang):
                output = StringIO()
                state = {'source_ref': 'same'}

                def verify(actual):
                    self.assertIs(actual, state)
                    self.assertIn('[5/5]', output.getvalue())
                    self.assertNotIn(result, output.getvalue())

                with (
                    patch.dict('os.environ', {'UI_LANG': lang}),
                    patch.object(update, 'WORK', self.root / 'work'),
                    patch.object(update, 'metadata', return_value=state),
                    patch.object(update, 'versions', return_value=resources.ComponentVersions(False, False, self.root / 'xray')),
                    patch.object(update, 'make_plan', return_value=([], [], [], {})),
                    patch.object(update, 'verified_health', side_effect=verify) as health,
                    patch.object(update, 'backup') as backup,
                    patch.object(update, 'migrate_schema') as migrate,
                    patch.object(update, 'service') as service,
                    redirect_stdout(output),
                ):
                    update.apply_update('same')
                health.assert_called_once()
                backup.assert_not_called()
                migrate.assert_not_called()
                service.assert_not_called()
                rendered = output.getvalue()
                self.assertIn(heading, rendered)
                self.assertIn(result, rendered)
                for omitted in ('[3/5]', '[4/5]', 'SUCCESS', '\x1b['):
                    self.assertNotIn(omitted, rendered)

    def test_newer_xray_is_preserved_on_an_up_to_date_installation(self):
        release = baseline()
        target = release['xray']
        major, minor, patch_version = target.split('.')
        newer = f'{major}.{minor}.{int(patch_version)+1}'
        for arch, name, lang, warning in (
            ('amd64', 'xray-linux-amd64', 'en', f'Keeping installed Xray {newer}'),
            ('armv7', 'xray-linux-arm32', 'ru', f'Сохраняется установленный Xray {newer}'),
        ):
            with self.subTest(arch=arch, lang=lang):
                def run(command, *args):
                    if command == 'bash':
                        if args[-1] == 'baseline':
                            return json.dumps(release).encode()
                        return arch.encode()
                    if command.name == 'x-ui':
                        return release['version'][1:].encode()
                    self.assertEqual(command.name, name)
                    return f'Xray {newer}'.encode()

                output = StringIO()
                state = {'source_ref': 'same'}
                with (
                    patch.dict(os.environ, {'UI_LANG': lang}),
                    patch.object(resources, 'run', side_effect=run),
                    patch.object(update, 'WORK', self.root / 'work'),
                    patch.object(update, 'metadata', return_value=state),
                    patch.object(update, 'make_plan', return_value=([], [], [], {})),
                    patch.object(update, 'verified_health') as health,
                    patch.object(update, 'backup') as backup,
                    patch.object(update, 'service') as service,
                    redirect_stdout(output),
                ):
                    update.apply_update('same')
                health.assert_called_once_with(state)
                backup.assert_not_called()
                service.assert_not_called()
                self.assertEqual(output.getvalue().count(warning), 1)
                self.assertIn(target, output.getvalue())
                self.assertIn('UP TO DATE', output.getvalue())

    def test_newer_panel_refuses_update_before_preparation(self):
        release = baseline()
        target = release['version'][1:]
        major, minor, patch_version = target.split('.')
        newer = f'{major}.{minor}.{int(patch_version)+1}'
        with (
            patch.object(update, 'metadata', return_value={}),
            patch.object(resources, 'run', side_effect=[
                json.dumps(release).encode(), b'amd64', newer.encode(),
            ]),
            patch.object(update, 'make_plan') as plan,
            patch.object(update, 'service') as service,
            patch.object(update, 'backup') as backup,
        ):
            with self.assertRaises(ValueError) as refusal:
                update.apply_update('new')
        for lang, message, status in (
            ('en', f'Installed 3x-ui {newer} is not supported yet. The project supports {target}. '
             'Wait for a compatible project release. You do not need to downgrade 3x-ui.',
             'Result: FAILED'),
            ('ru', f'Установленная версия 3x-ui {newer} пока не поддерживается. Проект поддерживает версию {target}. '
             'Дождитесь совместимого релиза проекта. Понижать версию 3x-ui не требуется.',
             'Результат: FAILED'),
        ):
            with self.subTest(lang=lang):
                output = StringIO()
                with patch.dict(os.environ, {'UI_LANG': lang}), redirect_stdout(output):
                    update.ui.failed(refusal.exception)
                self.assertIn(message, output.getvalue())
                self.assertIn(status, output.getvalue())
        plan.assert_not_called()
        service.assert_not_called()
        backup.assert_not_called()
        self.assertTrue(self.db.exists())

    def test_certbot_started_after_backup_preserves_cutover_order_and_timer(self):
        sha = 'a' * 40
        archive = self.root / 'verified-backup.tar.gz'
        state = {'source_ref': 'previous', 'features': {}}
        leaf = self.root / 'managed.conf'
        for scenario, initial_timer in (
            ('renewal', True), ('timeout', True), ('unknown', True),
            ('late-start', True), ('idle', False), ('timeout', False),
        ):
            with self.subTest(scenario=scenario, initial_timer=initial_timer):
                timer_active = initial_timer
                now = 0
                reads = 0
                calls = []
                output = StringIO()
                update.MANIFEST.write_text(json.dumps(state))
                leaf.write_text('previous')

                def backup():
                    self.assertEqual(update.record()['phase'], 'prepared')
                    archive.write_bytes(b'verified backup')
                    calls.append('backup')
                    return str(archive)

                def prop(unit, key, **kwargs):
                    nonlocal reads
                    if unit == 'certbot.timer':
                        return 'active' if timer_active else 'inactive'
                    if unit == 'certbot.service':
                        self.assertIn('backup', calls)
                        self.assertFalse(timer_active)
                        reads += 1
                        return {
                            'renewal': 'activating' if reads == 1 else 'inactive',
                            'timeout': 'activating',
                            'unknown': '',
                            'late-start': 'inactive' if reads == 1 else 'activating',
                            'idle': 'failed',
                        }[scenario]
                    return '123' if key == 'MainPID' else 'active'

                def service(action, unit):
                    nonlocal timer_active
                    self.assertEqual(unit, 'certbot.timer')
                    calls.append(action + ' timer')
                    timer_active = action == 'start'

                def sleep(seconds):
                    nonlocal now
                    now += seconds
                    self.assertEqual(update.record()['phase'], 'prepared')
                    self.assertEqual(update.record()['backup'], str(archive))
                    if scenario == 'renewal':
                        update.gate(update.record(), 'x-ui.service')
                        calls.append('deploy hook completed')

                def publish(_, dest):
                    self.assertEqual(dest, leaf)
                    self.assertEqual(update.record()['phase'], 'switching')
                    self.assertGreaterEqual(reads, 2)
                    calls.append('publish')
                    leaf.write_text('updated')

                with ExitStack() as fixtures:
                    for fixture in (
                        patch.dict(os.environ, {'UI_LANG': 'en'}),
                        patch.object(sys, 'argv', ['managed.py', 'worker', sha]),
                        patch.object(update.os, 'umask'),
                        patch.object(update, 'BASE', self.root),
                        patch.object(update, 'WORK', self.root / 'work'),
                        patch.object(update, 'metadata', return_value=state),
                        patch.object(update, 'versions', return_value=resources.ComponentVersions(False, False, self.root / 'xray')),
                        patch.object(update, 'make_plan', return_value=([str(leaf)], [], [], {})),
                        patch.object(update, 'installation', return_value=({}, None, {}, [])),
                        patch.object(update.database, 'holds_database', return_value=True),
                        patch.object(update, 'sync_tree'),
                        patch.object(update, 'create_units'),
                        patch.object(update, 'backup', side_effect=backup),
                        patch.object(update, 'prop', side_effect=prop),
                        patch.object(update, 'service', side_effect=service),
                        patch.object(update.time, 'monotonic', side_effect=lambda: now),
                        patch.object(update.time, 'sleep', side_effect=sleep),
                        patch.object(update, 'publish', side_effect=publish),
                        patch.object(update, 'snapshot_files', return_value={}),
                        patch.object(update, 'run'),
                        patch.object(update, 'SYSTEM', self.root),
                        redirect_stdout(output),
                    ):
                        fixtures.enter_context(fixture)
                    health = fixtures.enter_context(patch.object(update, 'verified_health'))
                    (self.root / 'multi-user.target.wants').mkdir(exist_ok=True)
                    if scenario in ('renewal', 'idle'):
                        update.main()
                        health.assert_called_once_with(state)
                    else:
                        with self.assertRaisesRegex(RuntimeError, 'certbot.service'):
                            update.main()
                        health.assert_called_once_with(state, False)
                self.assertEqual(timer_active, initial_timer)
                self.assertEqual(archive.read_bytes(), b'verified backup')
                self.assertFalse(update.JOURNAL.exists())
                if scenario in ('renewal', 'idle'):
                    self.assertEqual(json.loads(update.MANIFEST.read_text())['source_ref'], sha)
                    self.assertIn('SUCCESS', output.getvalue())
                    self.assertEqual(leaf.read_text(), 'updated')
                    if scenario == 'renewal':
                        self.assertLess(calls.index('deploy hook completed'), calls.index('publish'))
                        self.assertEqual(output.getvalue().count('Waiting for certbot.service'), 1)
                    else:
                        self.assertEqual(calls, ['backup', 'publish'])
                else:
                    self.assertNotIn('publish', calls)
                    self.assertEqual(json.loads(update.MANIFEST.read_text()), state)
                    self.assertEqual(leaf.read_text(), 'previous')
                    self.assertIn('Retry Update after renewal finishes', output.getvalue())
                    self.assertIn(str(archive), output.getvalue())
                    self.assertIn('ROLLBACK VERIFIED', output.getvalue())
                    self.assertEqual(now, 120 if scenario == 'timeout' else 0)

    def test_ui_success_reports_only_after_commit_and_includes_backup(self):
        output = StringIO()
        archive = '/var/backups/x-ui/update-fixture.tar.gz'
        journal = dict(target={'source_ref': 'old'}, sha='new', backup=archive, active={})

        def verify(*args):
            self.assertIn('[5/5] FINAL VERIFICATION', output.getvalue())
            self.assertNotIn('SUCCESS', output.getvalue())

        def clear(j):
            self.assertEqual(j['phase'], 'committed')
            self.assertNotIn('SUCCESS', output.getvalue())

        with (
            patch.dict('os.environ', {'UI_LANG': 'en', 'XUI_UPDATE_COLOR': '1'}),
            patch.object(output, 'isatty', return_value=True),
            patch.object(update, 'restore_services'),
            patch.object(update, 'verified_health', side_effect=verify),
            patch.object(update, 'clear', side_effect=clear) as cleanup,
            redirect_stdout(output),
        ):
            update.commit(journal)
        cleanup.assert_called_once_with(journal)
        self.assertEqual(json.loads(update.MANIFEST.read_text())['source_ref'], 'new')
        rendered = output.getvalue()
        self.assertIn('UPDATE COMPLETE', rendered)
        self.assertIn(archive, rendered)
        self.assertIn('Result: SUCCESS', rendered)
        self.assertIn('\x1b[1;38;5;167m  [5/5] FINAL VERIFICATION\x1b[0m', rendered)
        self.assertIn('\x1b[1;38;5;167m  UPDATE COMPLETE\x1b[0m', rendered)
        self.assertIn('\x1b[38;5;167m============================================================\x1b[0m', rendered)
        self.assertIn('\x1b[1;32m  [✓] Backup created and verified\x1b[0m', rendered)
        self.assertIn('\x1b[38;5;208m  You may need to refresh subscriptions or client profiles.\x1b[0m', rendered)

    def test_ui_up_to_date_uses_installation_palette_only_with_terminal_permission(self):
        for allowed, tty in ((True, True), (True, False), (False, True), (False, False)):
            with self.subTest(allowed=allowed, tty=tty):
                output = StringIO()
                with (
                    patch.dict('os.environ', {'UI_LANG': 'en', 'XUI_UPDATE_COLOR': str(int(allowed))}),
                    patch.object(output, 'isatty', return_value=tty),
                    redirect_stdout(output),
                ):
                    update.ui.up_to_date()
                rendered = output.getvalue()
                if allowed and tty:
                    self.assertIn('\x1b[1;38;5;167m  UPDATE NOT REQUIRED\x1b[0m', rendered)
                    self.assertIn('\x1b[1;32m  [✓] The project is up to date\x1b[0m', rendered)
                else:
                    self.assertNotIn('\x1b[', rendered)

    def test_ui_manager_allows_color_only_on_supported_terminal(self):
        master, terminal = pty.openpty()
        try:
            for tty, settings, allowed in (
                (True, {'TERM': 'xterm-256color'}, True),
                (True, {'TERM': 'dumb'}, False),
                (True, {}, False),
                (True, {'TERM': 'xterm-256color', 'NO_COLOR': ''}, False),
                (False, {'TERM': 'xterm-256color'}, False),
            ):
                with self.subTest(tty=tty, settings=settings):
                    result = subprocess.run(
                        ['bash', '-c', 'source "$1"; msg_color_enabled', 'bash', INSTALLER],
                        env=settings, stdout=terminal if tty else subprocess.PIPE,
                        check=False, timeout=5,
                    )
                    self.assertEqual(result.returncode, 0 if allowed else 1)
        finally:
            os.close(terminal)
            os.close(master)

    def test_ui_worker_refusal_is_localized_and_keeps_nonzero_status(self):
        for lang, result in (({}, 'Result: FAILED'), ({'UI_LANG': 'ru'}, 'Результат: FAILED')):
            with self.subTest(lang=lang):
                worker = subprocess.run(
                    [sys.executable, '-I', SOURCE, 'worker', 'invalid'],
                    env={**lang, 'TERM': 'xterm', 'XUI_UPDATE_COLOR': '1'},
                    capture_output=True, text=True,
                )
                self.assertNotEqual(worker.returncode, 0)
                output = worker.stdout + worker.stderr
                self.assertIn(result, output)
                self.assertIn('SHA', output)
                for omitted in ('ROLLBACK', 'SUCCESS', 'Traceback', '\x1b['):
                    self.assertNotIn(omitted, output)

    def test_ui_manager_prints_progress_before_pinning_source(self):
        manifest = self.root / 'compat.json'
        manifest.write_text(json.dumps(dict(format=1, layout='nginx-stream-v1', update_contract=1)))
        # Relocate only the root/manifest boundary. Stop before using any live path.
        action = INSTALLER.read_text().split('\nupdate_action() (\n', 1)[1].split('\n)\n', 1)[0]
        action = action.replace('(( EUID == 0 ))', ':', 1)
        action = action.replace('manifest=/etc/x-ui/auto-nginx-managed.json', 'manifest="$2"', 1)
        shell = '''
source "$1"
UI_LANG=ru
check_os() { echo checking-os; }
acquire_stack_lock() { :; }
recover_domain_operation() { :; }
curl() { echo fetching-source >&3; return 22; }
PROJECT_REF=main
update_action() (
''' + action + '''
)
update_action "$@"
'''
        result = subprocess.run(
            ['bash', '-c', shell, 'bash', INSTALLER, manifest], input='y\n', text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False, timeout=5,
        )
        self.assertEqual(result.returncode, 69)
        steps = ('[1/5] ПРОВЕРКА СОВМЕСТИМОСТИ', 'checking-os', 'ОС и формат установки поддерживаются',
                 '[2/5] ПОДГОТОВКА ОБНОВЛЕНИЯ', 'fetching-source', 'Результат: FAILED')
        positions = [result.stdout.index(step) for step in steps]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(result.stdout.count('FAILED'), 1)
        self.assertNotIn('[3/5]', result.stdout)

    def test_ui_installation_without_contract_refuses_update_in_both_languages(self):
        manifest = self.root / 'compat.json'
        manifest.write_text(json.dumps(dict(format=1, layout='nginx-stream-v1')))
        action = INSTALLER.read_text().split('\nupdate_action() (\n', 1)[1].split('\n)\n', 1)[0]
        action = action.replace('(( EUID == 0 ))', ':', 1)
        action = action.replace('manifest=/etc/x-ui/auto-nginx-managed.json', 'manifest="$2"', 1)
        action = action.replace('base=/var/lib/3x-ui-auto-nginx', 'base="$3"', 1)
        script = 'source "$1"\nUI_LANG=$4\nacquire_stack_lock() { :; }\nupdate_action() (\n' + action + '\n)\nupdate_action "$@"'
        for language, failed, restore in (
            ('en', 'Result: FAILED', 'Restore clients and subscriptions'),
            ('ru', 'Результат: FAILED', 'Восстановить клиентов и подписки'),
        ):
            with self.subTest(language=language):
                result = subprocess.run(['bash', '-c', script, 'bash', INSTALLER, manifest, self.root, language],
                                        input='y\n', text=True, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 1)
                output = result.stdout + result.stderr
                for message in ('update_contract=1', 'Backup v3', failed, restore):
                    self.assertIn(message, output)
                for absent in ('2.x', '[1/5]', 'ROLLBACK'):
                    self.assertNotIn(absent, output)

    def test_ui_failed_cutover_reports_actual_recovery_and_redacts_errors(self):
        for retained in (False, True):
            with self.subTest(retained=retained):
                output = StringIO()

                def fail(_):
                    update.save({'operation': 'update', 'old': {}, 'active': {}}, 'switching')
                    raise RuntimeError('private update data')

                def rollback(j):
                    if retained:
                        update.save(j, 'target_retained')
                        raise update.problem(
                            RuntimeError, 'Target DB and WAL retained', 'Целевая база и WAL сохранены',
                        )
                    update.save(j, 'old_ready')

                with (
                    patch.dict('os.environ', {'UI_LANG': 'ru', 'XUI_UPDATE_COLOR': '1'}),
                    patch.object(output, 'isatty', return_value=True),
                    patch.object(sys, 'argv', ['managed.py', 'worker', 'a' * 40]),
                    patch.object(update.os, 'umask'),
                    patch.object(update, 'apply_update', side_effect=fail),
                    patch.object(update, 'rollback', side_effect=rollback),
                    patch.object(update, 'run'),
                    patch.object(update, 'restore_services'),
                    patch.object(update, 'verified_health') as health,
                    patch.object(update, 'clear', side_effect=lambda j: update.JOURNAL.unlink()),
                    patch.object(update, 'SYSTEM', self.root),
                    redirect_stdout(output),
                ):
                    with self.assertRaises(RuntimeError):
                        update.main()
                rendered = output.getvalue()
                self.assertNotIn('private update data', rendered)
                self.assertNotIn('SUCCESS', rendered)
                self.assertIn('Результат: FAILED', rendered)
                self.assertIn('\x1b[1;31m  Результат: FAILED\x1b[0m', rendered)
                if retained:
                    health.assert_not_called()
                    self.assertIn('Целевая база и WAL сохранены', rendered)
                    self.assertIn('Результат: ROLLBACK UNVERIFIED', rendered)
                    self.assertIn('\x1b[38;5;208m  Результат: ROLLBACK UNVERIFIED\x1b[0m', rendered)
                    self.assertNotIn('ROLLBACK VERIFIED', rendered)
                    self.assertEqual(update.record()['phase'], 'target_retained')
                else:
                    health.assert_called_once_with({}, False)
                    self.assertIn('Результат: ROLLBACK VERIFIED', rendered)
                    self.assertNotIn('ROLLBACK UNVERIFIED', rendered)

    def test_killed_wal_writer_requires_checkpoint_before_fingerprint(self):
        script = """import os, sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.execute('PRAGMA journal_mode=WAL')
db.execute('PRAGMA wal_autocheckpoint=0')
db.execute("INSERT INTO clients VALUES(2,'last write')")
db.commit()
os._exit(0)
"""
        subprocess.run([sys.executable, '-c', script, self.db], check=True)
        wal = Path(str(self.db) + '-wal')
        self.assertGreater(wal.stat().st_size, 0)
        checks = []
        with database.stopped_database(
            self.db, lambda: checks.append('stopped'), lambda path: checks.append('handles')
        ) as db:
            self.assertEqual(len(checks), 4)
            self.assertEqual(db.execute('SELECT count(*) FROM clients').fetchone(), (2,))
            self.assertEqual(wal.stat().st_size, 0)
            stamp = database.digest(self.db)
        with database.stopped_database(self.db, lambda: None, lambda path: None):
            self.assertEqual(stamp, database.digest(self.db))

    def test_active_sqlite_writer_prevents_hash(self):
        with closing(sqlite3.connect(self.db)) as writer:
            writer.execute('BEGIN IMMEDIATE')
            with self.assertRaises(sqlite3.OperationalError):
                with database.stopped_database(self.db, lambda: None, lambda path: None):
                    self.fail('Fingerprint allowed with a running writer')

    def test_live_holder_refuses_cutover_even_without_sqlite_write_lock(self):
        child = subprocess.Popen(
            [
                sys.executable,
                '-c',
                "import sys; f=open(sys.argv[1],'rb'); print('open',flush=True); sys.stdin.read()",
                self.db,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        try:
            self.assertEqual(child.stdout.readline(), b'open\n')
            original = Path.iterdir
            with patch.object(
                Path, 'iterdir', lambda p: iter([p / str(child.pid)]) if p == Path('/proc') else original(p)
            ):
                with self.assertRaisesRegex(RuntimeError, 'still has'):
                    database.assert_no_holders(self.db)
        finally:
            child.communicate(timeout=5)

    def test_new_link_after_panel_start_keeps_target_and_both_images(self):
        self.stack.enter_context(patch.object(update, 'stopped'))
        self.stack.enter_context(patch.object(update, 'service'))
        self.stack.enter_context(patch.object(update, 'restore_services'))
        real = database.stopped_database
        self.stack.enter_context(
            patch.object(database, 'stopped_database', lambda path, cb: real(path, cb, lambda path: None))
        )
        self.stack.enter_context(patch.object(database, 'assert_no_holders'))
        before = update.capture_db(self.root / 'before.db')
        j = dict(operation='update', db=True, before_sha=before, files={}, active={'x-ui': True})
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute('CREATE TABLE target_schema(id INTEGER)')
        update.start_intent(j, {}, True)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("INSERT INTO client_inbounds VALUES(1,22,'custom')")
        with self.assertRaisesRegex(RuntimeError, 'Target DB remains'):
            update.rollback(j)
        self.assertEqual(update.record()['phase'], 'target_retained')
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM client_inbounds').fetchone(), (2,))
        self.assertEqual(database.digest(self.root / 'before.db'), before)
        update.recover(j, offline=True)
        self.assertFalse(update.MANIFEST.exists())

    def test_close_retained_preserves_latest_pair_and_releases_gates(self):
        for failure in (None, 'copy', 'reload', 'after-journal', 'resume'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory(dir=self.root) as tmp:
                base = Path(tmp)
                work, panel, system = (base / name for name in ('update', 'panel', 'system'))
                for directory in (work / 'before', panel / 'bin', system / 'multi-user.target.wants'):
                    directory.mkdir(parents=True)
                (work / 'before/0').write_text('old panel')
                (panel / 'x-ui').write_text('new panel')
                (panel / 'bin/xray-linux-amd64').write_text('selected core')
                services = {'x-ui': 'active', 'certbot.timer': 'active', 'certbot.service': 'inactive'}
                real = database.stopped_database

                def run(*args, **options):
                    if args[0] == 'systemctl':
                        if failure == 'reload' and update.JOURNAL.exists():
                            raise OSError('interrupted before releasing journal')
                        return b''
                    if failure == 'copy' and args[0] == 'cp' and args[1] == '-aT':
                        raise OSError('copy failed')
                    return subprocess.check_output(args, **options)

                def service(action, unit):
                    services[unit] = 'active' if action == 'start' else 'inactive'

                with (
                    patch.object(update, 'BASE', base),
                    patch.object(update, 'WORK', work),
                    patch.object(update, 'JOURNAL', base / 'journal.json'),
                    patch.object(update, 'PANEL', panel),
                    patch.object(update, 'SYSTEM', system),
                    patch.object(update, 'prop', side_effect=lambda unit, *_, **__: services[unit]),
                    patch.object(update, 'service', side_effect=service),
                    patch.object(update, 'stopped'),
                    patch.object(database, 'stopped_database', side_effect=lambda p, cb: real(p, cb, lambda _: None)),
                    patch.object(update, 'run', side_effect=run),
                    patch.object(update, 'clean_source'),
                    redirect_stdout(StringIO()) as output,
                ):
                    with closing(sqlite3.connect(self.db)) as db, db:
                        db.execute("DELETE FROM clients WHERE id=2")
                    update.capture_db(work / 'before.db')
                    update.create_units()
                    j = dict(operation='update', backup='/archive.tar.gz',
                             active={'x-ui': True, 'certbot.timer': True})
                    update.save(j, 'target_retained')
                    if failure == 'resume':
                        services.update({'x-ui': 'inactive', 'certbot.timer': 'inactive'})
                    with closing(sqlite3.connect(self.db)) as db, db:
                        db.execute("INSERT OR IGNORE INTO clients VALUES(2,'latest')")
                    if failure == 'after-journal':
                        remove = update.shutil.rmtree

                        def interrupt(path, *args, **kwargs):
                            if Path(path) == work:
                                raise OSError('interrupted during cleanup')
                            return remove(path, *args, **kwargs)

                        with patch.object(update.shutil, 'rmtree', side_effect=interrupt), self.assertRaises(OSError):
                            update.close_retained(j)
                    elif failure in ('copy', 'reload'):
                        with self.assertRaises(OSError):
                            update.close_retained(j)
                    else:
                        update.close_retained(j)
                        self.assertIn('Result: FAILED', output.getvalue())
                        self.assertNotIn('Result: SUCCESS', output.getvalue())
                    self.assertEqual(services['x-ui'], 'active')
                    self.assertEqual(services['certbot.timer'], 'active')
                    self.assertEqual(update.JOURNAL.exists(), failure in ('copy', 'reload'))
                    if failure != 'copy':
                        saved, = base.glob('retained-*')
                        self.assertEqual((saved / 'x-ui/x-ui').read_text(), 'new panel')
                        self.assertEqual((saved / 'x-ui/bin/xray-linux-amd64').read_text(), 'selected core')
                        self.assertEqual((saved / 'before/0').read_text(), 'old panel')
                        with closing(sqlite3.connect(saved / 'target.db')) as db:
                            self.assertEqual(db.execute('SELECT sub_id FROM clients WHERE id=2').fetchone(), ('latest',))
                    if failure not in ('copy', 'reload'):
                        for unit in update.GUARDS:
                            self.assertFalse((system / (unit + '.d') / '90-xui-update.conf').exists())
                        self.assertFalse((system / update.BOOT).exists())
                        self.assertFalse((system / update.FINISH).exists())

    def test_failed_actual_start_rolls_back_migrated_database(self):
        for obj, name in (
            (update, 'stopped'),
            (update, 'service'),
            (database, 'assert_no_holders'),
            (update, 'run'),
        ):
            if name != 'run':
                self.stack.enter_context(patch.object(obj, name))
        self.stack.enter_context(
            patch.object(
                update,
                'run',
                wraps=update.run,
                side_effect=lambda *args, **kw: subprocess.check_output(args) if args[0] != 'nginx' else b'',
            )
        )
        real = database.stopped_database
        self.stack.enter_context(
            patch.object(database, 'stopped_database', lambda path, cb: real(path, cb, lambda path: None))
        )
        before = update.capture_db(self.root / 'before.db')
        j = dict(operation='update', db=True, files={}, before_sha=before)
        with closing(sqlite3.connect(self.db)) as db:
            db.execute('ALTER TABLE clients ADD COLUMN target_only')
        update.start_intent(j, {}, True)
        update.rollback(j)
        self.assertEqual(update.record()['phase'], 'old_ready')
        self.assertEqual(database.digest(self.db), before)
        self.assertFalse(update.MANIFEST.exists())

    def test_service_gate_and_failed_boot_recovery_preserve_evidence(self):
        j = {'phase': 'switching', 'db': True, 'before_sha': 'missing', 'files': {}, 'operation': 'update'}
        update.save(j, 'switching')
        self.stack.enter_context(patch.object(update, 'stopped'))
        self.stack.enter_context(patch.object(database, 'assert_no_holders'))
        with self.assertRaises(FileNotFoundError):
            update.recover(j, offline=True)
        j = update.record()
        for unit in ('x-ui.service', 'mtr-backend.service', 'certbot.service'):
            with self.assertRaisesRegex(RuntimeError, 'blocked'):
                update.gate(j, unit)
        with patch.object(update, 'prop', return_value='active'):
            with self.assertRaisesRegex(RuntimeError, 'blocked'):
                update.gate(j, 'nginx.service')
        with patch.object(update, 'prop', return_value='failed'):
            update.gate(j, 'nginx.service')
        self.assertTrue(update.JOURNAL.exists())

        system = self.root / 'system'
        (system / 'multi-user.target.wants').mkdir(parents=True)
        with patch.object(update, 'SYSTEM', system), patch.object(update, 'run'), patch.object(update, 'service'):
            update.create_units()
        nginx = (system / 'nginx.service.d/90-xui-update.conf').read_text()
        panel = (system / 'x-ui.service.d/90-xui-update.conf').read_text()
        self.assertIn(f'Wants={update.BOOT}\nAfter={update.BOOT}\n', nginx)
        self.assertNotIn(f'Requires={update.BOOT}', nginx)
        self.assertIn(f'Requires={update.BOOT}\nAfter={update.BOOT}\n', panel)

    def test_failed_health_does_not_publish_target_ref(self):
        update.MANIFEST.write_text('previous')
        with (
            patch.object(update, 'restore_services'),
            patch.object(update, 'verified_health', side_effect=RuntimeError('offline')),
        ):
            with self.assertRaisesRegex(RuntimeError, 'offline'):
                update.commit(dict(target={}, sha='new', active={}))
        self.assertEqual(update.MANIFEST.read_text(), 'previous')

    def test_audit_preserves_vless_settings_on_existing_roles(self):
        params = dict(domain='panel.example', reality_domain='cover.example', short_ids=[],
                      private_key='private', public_key='public', ws_port=12001, ws_route='/custom-ws',
                      trojan_port=12002, service_name='/custom/grpc|multi', xhttp_route='/xhttp',
                      certificate='cert', key_file='key', INSTALL_WS_GRPC='y', flag='')
        core = update.module('inbounds')
        vision = update.module('vision')
        target = {role: core.core_inbound(role, params) for role in ('reality', 'xhttp', 'ws')}
        target['vision'] = vision.inbound('vision.example', 12003, 12004, 'cert', 'key')
        target['xhttp_cdn'] = update.module('xhttp-cdn').inbound(
            12005, '/CDNFixture123/cookie', '', dict(encryption='pair', decryption='key'))
        with closing(sqlite3.connect(self.db)) as db:
            db.execute('CREATE TABLE inbounds(id INTEGER PRIMARY KEY, settings TEXT)')
            for iid, (role, definition) in enumerate(target.items(), 1):
                saved = dict(encryption='pair', decryption='key', clients=[{'id': 'existing'}])
                row = dict(id=iid, settings=saved, stream_settings=definition['streamSettings'],
                           sniffing=definition['sniffing'], **{key: definition[key] for key in ('listen','port','protocol')})
                db.execute('INSERT INTO inbounds VALUES(?,?)', (iid, json.dumps(saved)))
                database.apply(db, database.changes({role: row}, {role: definition}))
                actual = json.loads(db.execute('SELECT settings FROM inbounds WHERE id=?', (iid,)).fetchone()[0])
                self.assertEqual(actual, saved, role)
        old_fallbacks = [{'dest': '127.0.0.1:12006', 'xver': 1}]
        self.assertEqual(database.merge_vless_settings(
            dict(encryption='none', decryption='none', fallbacks=old_fallbacks), target['vision']['settings']
        )['fallbacks'], old_fallbacks)

    def test_audit_shared_renderer_uses_custom_transport_paths(self):
        from test_personal_xhttp import SHARED, render

        for service, route in (('/custom/rpc|bulk', '/custom/rpc'), ('existing', '/existing/Tun')):
            with self.subTest(service=service):
                snippet = render(SHARED, ws_port='12001', ws_route='/custom-ws',
                                 trojan_port='12002', service_name=service)
                self.assertIn('location = /custom-ws {', snippet)
                self.assertIn('proxy_pass http://127.0.0.1:12001;', snippet)
                self.assertIn(f'location = {route} {{', snippet)
                self.assertIn('grpc_pass grpc://127.0.0.1:12002;', snippet)

    def test_audit_recovery_restarts_changed_mtr_before_health(self):
        for files, active, restart in (({'/usr/local/lib/3x-ui-pro/mtr-backend.py': {}}, True, True),
                                       ({}, True, False),
                                       ({'/usr/local/lib/3x-ui-pro/mtr-backend.py': {}}, False, False)):
            with self.subTest(files=files, active=active):
                j = dict(active={'mtr-backend': active}, files=files, phase='start_intent', target={})
                calls = []
                with (
                    patch.object(update, 'restore_services'),
                    patch.object(update, 'service', side_effect=lambda *args: calls.append(args)),
                    patch.object(update, 'prop', return_value='active' if active else 'inactive'),
                    patch.object(update, 'verified_health', side_effect=lambda *args: calls.append(('health',))),
                    patch.object(update, 'save'),
                    patch.object(update, 'finish_commit'),
                ):
                    update.recover(j)
                self.assertEqual(calls, ([('restart', 'mtr-backend')] if restart else []) + [('health',)])

    def test_audit_mtr_exit_after_restart_prevents_verified_phase(self):
        j = dict(target={}, active={'mtr-backend': True}, files={'/etc/systemd/system/mtr-backend.service': {}})
        with (
            patch.object(update, 'restore_services'),
            patch.object(update, 'service'),
            patch.object(update, 'prop', return_value='failed'),
            patch.object(update, 'verified_health'),
            patch.object(update, 'save') as save,
            patch.object(update, 'finish_commit'),
        ):
            with self.assertRaisesRegex(RuntimeError, 'MTR backend is not active'):
                update.commit(j)
            save.assert_not_called()
    def test_worker_cleans_owned_source_only_after_recovery_dependencies_are_gone(self):
        source = self.root/'source.1234abcd'
        source.mkdir()
        system = self.root/'system'
        system.mkdir()
        guard = system/update.BOOT
        guard.touch()
        args = ['managed.py', 'worker', 'a'*40]
        with (
            patch.object(update, 'ROOT', source),
            patch.object(update, 'BASE', self.root),
            patch.object(update, 'SYSTEM', system),
            patch.object(update, 'apply_update'),
            patch.object(update.os, 'umask'),
            patch.object(sys, 'argv', args),
        ):
            update.main()
            self.assertTrue(source.is_dir())
            guard.unlink()
            update.main()
            self.assertFalse(source.exists())

    def test_subscription_routes_use_unknown_id_and_project_clash_provider(self):
        from types import SimpleNamespace
        from urllib.parse import urlsplit

        settings = dict(subPath='/raw/', subJsonPath='/json/', subEnable='true', subJsonEnable='true')
        seen = []

        def request(panel, path, cert, headers=None):
            route = urlsplit(path)
            if headers['User-Agent'] == 'mihomo' and not route.query:
                return 200, ('proxy-providers:\n  sub:\n    type: http\n    url: https://panel.example'
                             + route.path + '?provider=1\n').encode()
            self.assertRegex(route.path, r'^/(raw|json)/[a-f0-9]{40}$')
            kind = 'Clash provider' if route.query else 'JSON' if route.path.startswith('/json/') else 'RAW'
            seen.append(kind)
            return (500 if kind == fault else 404), b''

        operation = SimpleNamespace(request=request)
        for fault in ('RAW', 'JSON', 'Clash provider'):
            with self.subTest(format=fault), self.assertRaisesRegex(ValueError, fault):
                update.subscription_health(operation, settings, 'panel.example', 'cert', True)
        fault = None
        seen.clear()
        update.subscription_health(operation, settings, 'panel.example', 'cert', True)
        self.assertEqual(seen, ['RAW', 'JSON', 'Clash provider'])
        seen.clear()
        update.subscription_health(operation, dict(settings, subJsonEnable='false'), 'panel.example', 'cert', False)
        self.assertEqual(seen, ['RAW'])
        seen.clear()
        update.subscription_health(operation, dict(settings, subEnable='false'), 'panel.example', 'cert', True)
        self.assertEqual(seen, [])

    def test_schema_migration_uses_normal_init_and_requires_cli_completion(self):
        binary = self.root / 'x-ui'
        with patch.object(update, 'run', return_value=b'current panel settings as follows:\n') as run:
            update.migrate_schema(binary, self.root)
            run.assert_called_once_with(
                'env', 'XUI_DB_TYPE=sqlite', 'XUI_DB_FOLDER=' + str(self.root),
                binary, 'setting', '-show', cwd=self.root, timeout=300,
            )
            run.return_value = b'Database initialization failed\n'
            with self.assertRaisesRegex(RuntimeError, 'did not complete SQLite schema initialization'):
                update.migrate_schema(binary, self.root)

    def test_update_preserves_initial_cdn_host_snapshot(self):
        for custom in (False, True):
            with self.subTest(custom=custom), ExitStack() as fixtures:
                root = self.root / str(custom)
                real_stat = Path.stat

                def fixture_stat(path, **kwargs):
                    info = real_stat(path, **kwargs)
                    if not path.is_relative_to(root):
                        return info
                    fields = {key: getattr(info, key) for key in ('st_atime_ns', 'st_mtime_ns', 'st_ctime_ns')}
                    return os.stat_result((*info[:4], 0, 0, *info[6:]), fields)

                # This nonroot suite emulates root ownership only for the private fixture.
                fixtures.enter_context(patch.object(Path, 'stat', fixture_stat))
                fixtures.enter_context(patch.object(os, 'chown'))
                fixtures.enter_context(patch.object(os, 'fchown'))
                f = DomainFixture(root)
                f.cdn(legacy=True)
                manifest = f.p(f.module.MANIFEST)
                state = json.loads(manifest.read_text())
                state.update(update_contract=1,
                             host_roles={name: row['id'] for name, row in f.operation.discover()['hosts'].items()},
                             diagnostics=dict(diag_path='/fixture/', diag_token='fixture', mtr_backend_port=12345),
                             install_options=dict(adguard_dot=False, security=False))
                manifest.write_text(json.dumps(state))
                original = state['xhttp_cdn']
                hid = original['host']['id']
                iid = state['inbound_roles']['xhttp_cdn']
                port, path = 23456, '/UpdatedEndpoint123/cookie'
                with closing(f.operation.connection()) as db, db:
                    db.execute("UPDATE inbounds SET port=?, stream_settings=json_set(stream_settings,"
                               "'$.xhttpSettings.path', ?) WHERE id=?", (port, path, iid))
                    if custom:
                        db.execute("UPDATE hosts SET address='edge.example', sni='custom.example', "
                                   "host_header='origin.example', fingerprint='chrome' WHERE id=?", (hid,))
                    live_host = dict(db.execute('SELECT * FROM hosts WHERE id=?', (hid,)).fetchone())

                route = f.p('/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf')
                expected_snippet = update.module('xhttp-cdn').nginx(port, path)
                self.assertNotEqual(original['snippet'], expected_snippet)
                system = f.p('/etc/systemd/system')
                (system / 'multi-user.target.wants').mkdir()
                archive = f.p('/var/backups/x-ui/fixture.tar.gz')
                archive.write_bytes(b'fixture backup')
                source = root / 'source'
                source.mkdir()
                services = {**f.services, 'certbot.service': 'inactive'}

                def run(*args, **kwargs):
                    if args[0] == 'systemctl':
                        _, action, *command = args
                        if action == 'show':
                            unit, _, key, _ = command
                            if key == 'MainPID':
                                return b'54321' if services[unit] == 'active' else b'0'
                            if key == 'ControlGroup':
                                return b''
                            return services[unit].encode()
                        if action in ('start', 'stop'):
                            services[command[0]] = 'active' if action == 'start' else 'inactive'
                        return b''
                    if args[0] == 'cp':
                        return resources.run(*args, **kwargs)
                    raise AssertionError('Unexpected Update fixture command')

                def render_cdn(directory, state, rows, params, release, components):
                    # Only the CDN nginx leaf changes in this fixture.
                    staged = directory / 'files' / str(route).lstrip('/')
                    staged.parent.mkdir(parents=True)
                    row = rows['xhttp_cdn']
                    staged.write_text(update.module('xhttp-cdn').nginx(
                        row['port'], row['stream_settings']['xhttpSettings']['path']))
                    return [str(route)]

                db_path = f.p(f.module.DB)
                for target, name, value in (
                    (resources, 'MANIFEST', manifest),
                    (update, 'MANIFEST', manifest),
                    (update, 'DB', db_path),
                    (update, 'NGINX', f.p('/etc/nginx')),
                    (update, 'ROOT', source),
                    (update, 'BASE', root),
                    (update, 'WORK', root / 'update'),
                    (update, 'JOURNAL', root / 'update-journal.json'),
                    (update, 'SYSTEM', system),
                ):
                    fixtures.enter_context(patch.object(target, name, value))
                for boundary in (
                    patch.object(update, 'versions', return_value=resources.ComponentVersions(False, False, root / 'xray')),
                    patch.object(database, 'holds_database', return_value=True),
                    patch.object(database, 'stopped_database',
                                 partial(database.stopped_database, holders=lambda path: None)),
                    patch.object(update, 'backup', return_value=str(archive)),
                    patch.object(update, 'render', side_effect=render_cdn),
                    patch.object(update, 'candidate_nginx'),
                    patch.object(update, 'reload_nginx'),
                    patch.object(update, 'verified_health'),
                    patch.object(update, 'run', side_effect=run),
                    redirect_stdout(StringIO()),
                ):
                    fixtures.enter_context(boundary)

                sha = 'a' * 40
                update.apply_update(sha)
                updated = json.loads(manifest.read_text())
                self.assertEqual(updated['source_ref'], sha)
                self.assertEqual(updated['xhttp_cdn']['host'], original['host'])
                self.assertEqual(updated['xhttp_cdn'], dict(original, snippet=expected_snippet, port=port, path=path))
                self.assertEqual(route.read_text(), expected_snippet)
                with closing(f.operation.connection(True)) as db:
                    self.assertEqual(dict(db.execute('SELECT * FROM hosts WHERE id=?', (hid,)).fetchone()), live_host)

                new_panel = 'second.example'
                f.change(new_panel)
                with closing(f.operation.connection(True)) as db:
                    actual = dict(db.execute('SELECT * FROM hosts WHERE id=?', (hid,)).fetchone())
                self.assertEqual(actual, live_host if custom else dict(live_host, address=new_panel, sni=new_panel))

    def test_update_merges_owned_fields_without_replacing_client_data(self):
        clients = [{'id': 'original', 'flow': 'individual'}]
        row = dict(
            id=7,
            listen='127.0.0.1',
            port=10001,
            protocol='vless',
            enable=0,
            settings={'clients': clients, 'encryption': 'pair', 'fallbacks': [], 'extra': True},
            stream_settings={'xhttpSettings': {'path': '/private', 'extra': True}},
            sniffing={},
        )
        wanted = dict(
            listen=row['listen'],
            port=row['port'],
            protocol=row['protocol'],
            settings={'clients': [], 'encryption': 'pair'},
            sniffing={},
            streamSettings={'xhttpSettings': {'mode': 'packet-up'}},
        )
        edits = database.changes({'xhttp_cdn': row}, {'xhttp_cdn': wanted})
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute(
                'CREATE TABLE inbounds(id INTEGER PRIMARY KEY, settings TEXT,stream_settings TEXT,enable INTEGER)'
            )
            db.execute(
                'INSERT INTO inbounds VALUES(7,?,?,0)',
                (json.dumps(row['settings']), json.dumps(row['stream_settings'])),
            )
            database.apply(db, edits)
            settings, stream, enabled = db.execute(
                'SELECT settings,stream_settings,enable FROM inbounds'
            ).fetchone()
            row.update(settings=json.loads(settings), stream_settings=json.loads(stream))
            self.assertEqual(row['settings'], {'clients': clients, 'encryption': 'pair', 'extra': True})
            self.assertTrue(row['stream_settings']['xhttpSettings']['extra'])
            self.assertEqual(enabled, 0)
            self.assertEqual(database.changes({'xhttp_cdn': row}, {'xhttp_cdn': wanted}), [])

    def test_update_applies_route_only_to_core_roles_idempotently(self):
        core = update.module('inbounds')
        params = dict(
            domain='panel.example', reality_domain='cover.example', private_key='private',
            public_key='public', short_ids=['0123456789abcdef'],
            certificate='cert.pem', key_file='key.pem', xhttp_route='/xhttp',
            INSTALL_WS_GRPC='n', flag='',
        )
        state = {'domains': {'panel': 'panel.example', 'reality': 'cover.example'}}
        roles = ('reality', 'xhttp', 'hysteria2')
        rows = {}
        expected = {}
        for iid, role in enumerate(roles, 1):
            definition = core.core_inbound(role, params)
            sniffing = dict(definition['sniffing'], routeOnly=False, fixture='preserved')
            rows[role] = dict(
                id=iid, listen=definition['listen'], port=definition['port'],
                protocol=definition['protocol'], settings=dict(definition['settings'], clients=[{'id': role}]),
                stream_settings=definition['streamSettings'], sniffing=sniffing,
            )
            expected[role] = dict(rows[role])
            expected[role]['sniffing'] = dict(sniffing, routeOnly=True)

        wanted = database.definitions(update.module, state, rows, params)
        edits = database.changes(rows, wanted)
        self.assertEqual({(iid, column) for iid, column, _old, _new in edits},
                         {(iid, 'sniffing') for iid in range(1, 4)})
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute('''CREATE TABLE inbounds(
                id INTEGER PRIMARY KEY,settings TEXT,stream_settings TEXT,sniffing TEXT,
                listen TEXT,port INTEGER,protocol TEXT)''')
            for role, row in rows.items():
                db.execute('INSERT INTO inbounds VALUES(?,?,?,?,?,?,?)', (
                    row['id'], json.dumps(row['settings']), json.dumps(row['stream_settings']),
                    json.dumps(row['sniffing']), row['listen'], row['port'], row['protocol'],
                ))
            database.apply(db, edits)
            for role, row in rows.items():
                stored = db.execute('SELECT settings,stream_settings,sniffing FROM inbounds WHERE id=?',
                                    (row['id'],)).fetchone()
                actual = dict(row, settings=json.loads(stored[0]), stream_settings=json.loads(stored[1]),
                              sniffing=json.loads(stored[2]))
                self.assertEqual(actual, expected[role], role)
            persisted = {
                role: dict(row, settings=json.loads(db.execute(
                    'SELECT settings FROM inbounds WHERE id=?', (row['id'],)).fetchone()[0]))
                for role, row in rows.items()
            }
            for role, row in persisted.items():
                stored = db.execute('SELECT stream_settings,sniffing FROM inbounds WHERE id=?',
                                    (row['id'],)).fetchone()
                row['stream_settings'], row['sniffing'] = json.loads(stored[0]), json.loads(stored[1])
            self.assertEqual(database.changes(persisted, wanted), [])

    def test_release_definition_can_introduce_a_disabled_role_once(self):
        assets = update.module('inbounds')
        fresh = assets.core_inbound
        params = {
            'domain': 'panel.example',
            'reality_domain': 'cover.example',
            'xhttp_route': '/initial',
            'short_ids': ['original'],
            'flag': '',
            'certificate': 'cert',
            'key_file': 'key',
            'private_key': 'private',
            'public_key': 'public',
            'INSTALL_WS_GRPC': 'n',
        }

        def revised(role, inputs):
            if role == 'test_role':
                result = fresh('xhttp', inputs)
                result.update(port=12040, listen='127.0.0.1')
                return result
            return fresh(role, inputs)

        with closing(sqlite3.connect(self.db)) as db, db:
            db.executescript(
                'CREATE TABLE inbounds(id INTEGER PRIMARY KEY,user_id,up,down,total,remark,enable,'
                'expiry_time,listen,port,protocol,settings,stream_settings,tag UNIQUE,sniffing,node_id);'
                'CREATE TABLE hosts(id INTEGER PRIMARY KEY,inbound_id,sort_order,remark,address,port,'
                'security,fingerprint,alpn,group_id);'
            )
            state = dict(inbound_roles={}, host_roles={})
            for role in assets.core_roles(False):
                iid, hid = assets.insert_core_role(db, role, params, enabled=True, user_id=1)
                state['inbound_roles'][role] = iid
                state['host_roles'][role] = hid
            db.commit()
            roles = (*assets.core_roles(False), 'test_role')
            with (
                patch.object(assets, 'core_roles', return_value=roles),
                patch.object(assets, 'core_inbound', revised),
            ):
                for attempt in range(2):
                    rows = database.read_roles(db, state)
                    wanted = database.definitions(update.module, state, rows, params)
                    database.reconcile(
                        db, update.module, state, rows, params, wanted, database.changes(rows, wanted)
                    )
                    db.commit()
                    iid = state['inbound_roles']['test_role']
                    self.assertEqual(db.execute('SELECT count(*) FROM inbounds').fetchone()[0], len(roles))
                    enabled, settings = db.execute(
                        'SELECT enable,settings FROM inbounds WHERE id=?', (iid,)
                    ).fetchone()
                    self.assertEqual(enabled, 0)
                    self.assertEqual(json.loads(settings)['clients'], [])
                    self.assertEqual(
                        db.execute('SELECT count(*) FROM hosts WHERE inbound_id=?', (iid,)).fetchone()[0], 1
                    )
