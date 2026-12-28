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
from io import StringIO
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / 'x-ui-latest.sh'


class InPlaceUpdate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Exercise the actual last shipped recovery implementation outside the checkout.
        global update, database
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        ref = (ROOT/'tests/fresh/legacy-update-ref').read_text().strip()
        archive = subprocess.check_output(['git', 'archive', ref, 'assets/update'], cwd=ROOT)
        subprocess.run(['tar', '-xf', '-', '-C', temp.name], input=archive, check=True)
        source = Path(temp.name)/'assets/update/managed.py'
        spec = importlib.util.spec_from_file_location('project_update', source)
        update = importlib.util.module_from_spec(spec)
        with patch.object(sys, 'path', sys.path.copy()):
            spec.loader.exec_module(update)
        database = update.database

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

    def manager_fixture(self):
        state = self.root / 'state'
        self.journal = state / 'change-domains/journal.json'
        self.journal.parent.mkdir(parents=True)
        self.driver = self.root / 'local/assets/update/driver.sh'
        self.driver.parent.mkdir(parents=True)
        (state / 'update').mkdir()
        (state / 'update/source').symlink_to(self.root / 'local')
        self.calls = self.root / 'calls'
        self.lock = self.root / 'lock'
        self.script = self.root / 'manager.sh'
        self.script.write_text(INSTALLER.read_text().replace('/var/lib/3x-ui-auto-nginx', str(state))
                               .replace('/var/backups/x-ui', str(self.root)))
        self.driver.write_text('''set -eu
test -e /proc/self/fd/9
flock -n 9
echo "$1" >> "$CALLS"
if [[ $RESULT != 0 ]]; then exit "$RESULT"; fi
rm "$JOURNAL"
echo "Result: FAILED"
''')

    def manager(self, answers='', *action, lock=0, result=0, race='', lang='en'):
        run = subprocess.run(['bash', '-c', '''
source "$1"
shift
UI_LANG=$LANGUAGE
acquire_stack_lock() {
    [[ /proc/self/fd/9 -ef $LOCK ]] || exec 9>"$LOCK"
    flock -n 9 || return 75
    case $RACE in
        replace) cp "$JOURNAL" "$JOURNAL.new"; mv "$JOURNAL.new" "$JOURNAL" ;;
        change) changed=$(sed 's/"id": 1/"id": 2/' "$JOURNAL"); echo "$changed" > "$JOURNAL" ;;
        remove) rm "$JOURNAL" ;;
    esac
    return "$BUSY"
}
prepare_domains_tools() { echo domains; [[ $RACE != offline ]]; }
domains_tool() { echo "$1"; [[ $RACE != conflict ]] || return 9; }
server_details_action() { echo DETAILS; }
select_backup_archive() { archive=fixture; }
for fn in prepare_backup_helper prepare_cascade_tools check_os pin_project_source curl systemctl telegram_manager_action; do
    eval "$fn() { echo MUTATED; exit 99; }"
done
"$@"
''', 'fixture', self.script, *(action or ['manager_menu'])],
            input=answers, capture_output=True, text=True, timeout=10,
            env={**os.environ, 'LOCK': str(self.lock), 'CALLS': str(self.calls), 'JOURNAL': str(self.journal),
                 'BUSY': str(lock), 'RESULT': str(result), 'RACE': race, 'LANGUAGE': lang})
        self.assertNotIn('MUTATED', run.stdout + run.stderr)
        return run

    def update_journal(self, phase, db=False):
        journal = dict(operation='update', phase=phase)
        if phase in ('switching', 'rollback', 'start_intent', 'compare_target'):
            journal.update(db=db, files={'/config': dict(kind='file', copy='0')})
            if db:
                journal['before_sha'] = database.digest(self.db)
                if phase in ('start_intent', 'compare_target'):
                    journal['stamp'] = database.digest(self.db)
        return journal

    def test_pending_update_allows_independent_views_without_lock(self):
        self.manager_fixture()
        normal = self.manager('0\n', lock=75)
        self.assertEqual(normal.returncode, 0)
        self.assertNotIn('[R]', normal.stdout)
        self.assertNotIn('Update', normal.stdout)
        archive = self.root / 'fixture.tar.gz'
        archive.write_bytes(b'foreign archive')
        before = self.db.read_bytes()
        for phase in ('switching', 'target_retained'):
            for lock, answers in ((0, '0\n'), (75, '7\n1\n2\n0\n0\n3\n2\n0\n0\n')):
                with self.subTest(phase=phase, lock=lock):
                    data = json.dumps(self.update_journal(phase))
                    self.journal.write_text(data)
                    result = self.manager(answers, lock=lock)
                    self.assertEqual(result.returncode, 0)
                    self.assertIn('[R]', result.stdout)
                    self.assertNotIn('Type YES', result.stdout)
                    if lock:
                        for line in ('/premium/#demo', 'TRANSFER CLIENTS', archive.name):
                            self.assertIn(line, result.stdout)
                    self.assertFalse(self.calls.exists() or self.lock.exists())
                    self.assertEqual(self.journal.read_text(), data)
                    self.assertEqual(self.db.read_bytes(), before)
                    self.assertEqual(archive.read_bytes(), b'foreign archive')

    def test_offline_domain_recovery_keeps_information_and_blocks_mutations(self):
        self.manager_fixture()
        archive=self.root/'fixture.tar.gz'
        archive.write_bytes(b'untouched')
        for phase in ('prepared','switching','committed','future','corrupt'):
            journal=json.dumps({'format':1,'phase':phase}) if phase!='corrupt' else '{'
            self.journal.write_text(journal)
            for fault in ('offline','conflict','busy'):
                with self.subTest(phase=phase,fault=fault):
                    options=dict(lock=75 if fault=='busy' else 0,race=fault)
                    result=self.manager('6\n3\n2\n0\n7\n2\n0\n0\n0\n',**options)
                    self.assertIn('DETAILS',result.stdout)
                    self.assertIn(archive.name,result.stdout)
                    self.assertIn('/premium/#demo',result.stdout)
                    self.assertNotIn('[R]',result.stdout)
                    self.assertNotEqual(result.returncode,0)
                    self.assertNotEqual(self.manager('7\n1\n1\n',**options).returncode,0)
                    self.assertEqual(self.journal.read_text(),journal)
                    if phase not in ('corrupt','future'):
                        retry=self.manager('0\n')
                        self.assertEqual(retry.returncode,0)
                        self.assertIn('domains\nrecover',retry.stdout)

    def test_manager_dispatches_only_local_recovery_under_lock(self):
        self.manager_fixture()
        self.journal.write_text('{"format":1,"phase":"switching"}')
        self.assertIn('domains\nrecover', self.manager('0\n').stdout)
        self.assertEqual(self.manager('0\n', lock=75).returncode, 75)
        self.lock.unlink()
        data = '{"operation":"update","phase":"target_retained"}'
        self.journal.write_text(data)
        for response in ('', 'no\n7\n0\n0\n', 'yes\n0\n', 'YES \n0\n'):
            result = self.manager('R\n' + response)
            self.assertEqual(result.returncode, 0)
            self.assertIn('Type YES', result.stdout)
            self.assertFalse(self.calls.exists() or self.lock.exists())
            self.assertEqual(self.journal.read_text(), data)
        self.assertEqual(self.manager('R\nYES\n0\n', lock=75).returncode, 75)
        self.assertFalse(self.calls.exists())
        failure = self.manager('r\nYES\n7\n0\n0\n', result=43)
        self.assertEqual(failure.returncode, 43)
        self.assertIn('/premium/#demo', failure.stdout)
        self.assertEqual(self.journal.read_text(), data)
        result = self.manager('R\nYES\n0\n')
        self.assertIn('Result: FAILED', result.stdout)
        self.assertNotIn('SUCCESS', result.stdout)
        self.assertFalse(self.journal.exists())
        records = [self.update_journal(phase)
                   for phase in ('prepared', 'draining', 'old_ready', 'verified', 'committed')]
        for phase in ('switching', 'rollback', 'start_intent', 'compare_target'):
            for db in (True, False):
                record = self.update_journal(phase, db)
                record['files'].update({'/link': dict(kind='link', copy='1'), '/new': dict(kind='absent')})
                records.append(record)
        # v3.0.x could also reference an executable in the saved Backup.
        archived = self.update_journal('switching', True)
        archived['files']['/panel'] = dict(kind='file', member='files/panel', digest='a' * 64)
        records.append(archived)
        for record in records:
            self.journal.write_text(json.dumps(record))
            self.assertEqual(self.manager('r\nYES\n0\n').returncode, 0)
            self.assertFalse(self.journal.exists())
        self.assertEqual(self.calls.read_text().splitlines(), ['close-retained'] * 2 + ['recover'] * len(records))

    def test_manager_prevents_partial_sqlite_rollback(self):
        self.manager_fixture()
        # Run the shipped record/recover/rollback/publish if the manager dispatches.
        # Redirect only the private paths and the stopped-service checks.
        self.driver.write_text(f'''set -eu
flock -n 9
echo "$1" > "$CALLS"
exec python3 -I - <<'PY'
import os, sys
from pathlib import Path
sys.path.insert(0, {str(Path(update.__file__).parent)!r})
import managed as m
m.JOURNAL = Path(os.environ['JOURNAL'])
m.WORK = Path(os.environ['CALLS']).parent
m.DB = m.WORK / 'x-ui.db'
m.service = lambda action, unit: print(action, unit, flush=True)
m.stopped = lambda: None
m.database.assert_no_holders = lambda path: None
m.recover(m.record())
PY
''')
        before = self.root / 'before.db'
        before.write_bytes(self.db.read_bytes())
        config = self.root / 'config'
        config.write_text('old')
        (self.root / 'before').mkdir()
        files = update.snapshot_files([str(config)])
        config.write_text('new')
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("INSERT INTO clients VALUES(2,'new')")
        current = self.db.read_bytes()
        for phase in ('switching', 'rollback'):
            for missing in ('files', 'copy'):
                with self.subTest(phase=phase, missing=missing):
                    self.db.write_bytes(current)
                    record = dict(operation='update', phase=phase, db=True, before_sha=database.digest(before))
                    if missing == 'copy':
                        record['files'] = {str(config): dict(kind='file')}
                    self.journal.write_text(json.dumps(record))
                    result = self.manager('R\nYES\n0\n')
                    with closing(sqlite3.connect(self.db)) as db:
                        count = db.execute('SELECT count(*) FROM clients').fetchone()[0]
                    self.assertEqual((count, config.read_text(), 'stop x-ui' in result.stdout), (2, 'new', False))
                    self.assertFalse(self.calls.exists())
                    self.assertEqual(self.db.read_bytes(), current)
                    self.assertEqual(json.loads(self.journal.read_text()), record)
                    self.assertEqual((self.root / 'before' / files[str(config)]['copy']).read_text(), 'old')
                    self.assertIn(missing, result.stderr)

    def test_incomplete_update_keeps_wal_snapshots_and_views(self):
        self.manager_fixture()
        snapshot = self.root / 'before.db'
        snapshot.write_bytes(self.db.read_bytes())
        binary = self.root / 'panel'
        binary.write_bytes(b'current')
        archive = self.root / 'fixture.tar.gz'
        archive.write_bytes(b'original')
        db = self.stack.enter_context(closing(sqlite3.connect(self.db)))
        db.execute('PRAGMA journal_mode=WAL')
        db.execute("INSERT INTO clients VALUES(2,'wal-only')")
        db.commit()
        wal = Path(str(self.db) + '-wal')
        self.assertGreater(wal.stat().st_size, 0)
        paths = (self.db, wal, binary, snapshot, archive, self.journal)
        record = self.update_journal('switching', True)
        record['before_sha'] = database.digest(snapshot)
        cases = [('db', dict(db=value)) for value in (None, 1, 'false')]
        cases += [('files', dict(files=value)) for value in ({}, [], {'/file': None})]
        cases.append(('files', dict(db=False, files=None, before_sha=None)))
        for field, entry in (
            ('kind', {}), ('kind', dict(kind='other')), ('copy', dict(kind='link')),
            ('copy', dict(kind='file', copy='')), ('member', dict(kind='file', member='', digest='a'*64)),
            ('member', dict(kind='file', digest='a'*64)),
            ('digest', dict(kind='file', member='files/panel')),
            ('digest', dict(kind='file', member='files/panel', digest='A'*64)),
        ):
            cases.append((field, dict(files={**record['files'], '/panel': entry})))
        for field, phases in (('before_sha', ('rollback',)), ('stamp', ('start_intent', 'compare_target'))):
            for phase in phases:
                for value in (None, 'a'*63, 'g'*64, 42):
                    cases.append((field, dict(phase=phase, **{field: value})))
        for field, changes in cases:
            with self.subTest(field=field, changes=changes):
                data = {k:v for k, v in {**record, **changes}.items() if v is not None}
                self.journal.write_text(json.dumps(data))
                saved = [database.digest(p) for p in paths]
                result = self.manager('R\nYES\n7\n1\n2\n0\n0\n3\n2\n0\n0\n', result=43)
                self.assertFalse(self.calls.exists())
                self.assertEqual(result.returncode, 0)
                self.assertNotIn('[R]', result.stdout)
                self.assertNotIn('Type YES', result.stdout)
                self.assertIn(field, result.stderr)
                for item in ('/premium/#demo', 'TRANSFER CLIENTS', archive.name):
                    self.assertIn(item, result.stdout)
                blocked = self.manager('', 'backup_action', 'backup')
                self.assertNotEqual(blocked.returncode, 0)
                self.assertIn(str(self.journal), blocked.stderr)
                self.assertIn(field, blocked.stderr)
                self.assertEqual([database.digest(p) for p in paths], saved)

    def test_invalid_update_never_dispatches_rollback_or_domains(self):
        self.manager_fixture()
        for data in ['{', '[]', '{}', '{"operation":"update","db":true}',
                     *(json.dumps(dict(operation='update', phase=p, db=True)) for p in ('', None, 'new', []))]:
            with self.subTest(data=data):
                self.journal.write_text(data)
                result = self.manager('R\n7\n0\n0\n')
                self.assertIn('/premium/#demo', result.stdout)
                self.assertNotIn('domains\nrecover', result.stdout)
                self.assertIn('journal.json', result.stderr)
                self.assertNotEqual(self.manager('', 'backup_action', 'backup').returncode, 0)
                self.assertFalse(self.calls.exists())
                self.assertEqual(self.journal.read_text(), data)

    def test_update_confirmation_expires_on_journal_change(self):
        self.manager_fixture()
        for race in ('change', 'replace', 'remove'):
            with self.subTest(race=race):
                self.journal.write_text(json.dumps(dict(self.update_journal('switching'), id=1)))
                result = self.manager('R\nYES\n0\n', race=race)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('changed', result.stderr)
                self.assertFalse(self.calls.exists())
                self.assertEqual(self.journal.exists(), race != 'remove')

    def test_update_blocks_conflicting_actions_without_dispatch(self):
        self.manager_fixture()
        data = json.dumps(self.update_journal('switching'))
        for action in (['entrypoint', '-install', 'y'], ['entrypoint', '--enable-agh-updates'],
                       ['change_domains_action'], ['backup_action', 'backup'], ['backup_action', 'backup', 'vpm'],
                       ['backup_action', 'restore'], ['restore_clients_action'], ['cascade_action', '1'],
                       ['manager_menu']):
            with self.subTest(action=action):
                self.journal.write_text(data)
                self.assertEqual(self.manager('4\n' if action == ['manager_menu'] else 'Y\n', *action).returncode, 1)
                self.assertFalse(self.calls.exists())
                self.assertEqual(self.journal.read_text(), data)

    def test_unavailable_local_update_preserves_recovery_material(self):
        self.manager_fixture()
        self.driver.unlink()
        data = '{"operation":"update","phase":"target_retained"}'
        self.journal.write_text(data)
        saved = self.journal.parents[1] / 'update/before.db'
        saved.write_bytes(self.db.read_bytes())
        for cause in ('driver', 'dependency', 'unsupported'):
            if cause == 'dependency':
                self.driver.write_bytes(subprocess.check_output(
                    ['git', 'show', 'v3.0.0:assets/update/driver.sh'], cwd=ROOT))
            if cause == 'unsupported':
                (self.root / 'local/x-ui-latest.sh').write_bytes(subprocess.check_output(
                    ['git', 'show', 'v3.0.0:x-ui-latest.sh'], cwd=ROOT))
            for lang, notice in (('en', 'Keep the journal'), ('ru', 'Сохраните журнал')):
                with self.subTest(cause=cause, lang=lang):
                    run = self.manager('R\nYES\n7\n0\n0\n', lang=lang)
                    self.assertEqual(run.returncode, 2 if cause == 'unsupported' else 1)
                    self.assertIn('/premium/#demo', run.stdout)
                    self.assertIn(notice, run.stderr)
                    if cause == 'driver':
                        self.assertIn('update/source/assets/update/driver.sh', run.stderr)
                    if cause == 'unsupported':
                        self.assertIn('close-retained', run.stderr)
                    self.assertNotIn('SUCCESS', run.stdout)
                    self.assertEqual(saved.read_bytes(), self.db.read_bytes())
                    self.assertEqual(self.journal.read_text(), data)
