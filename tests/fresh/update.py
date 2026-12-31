"""Faults run only in the existing disposable Full Fresh guest."""

import hashlib
import base64
import urllib.request
import importlib.util
import json
import os
import re
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import traceback
import uuid
import zipfile
from contextlib import closing, suppress
from pathlib import Path
from unittest.mock import patch

import checks
from diagnostics import update_recovery_evidence

ROOT = checks.ROOT
SOURCE = ROOT / 'update-source'
DB = Path('/etc/x-ui/x-ui.db')
STATE = DB.with_name('auto-nginx-managed.json')
WORK = Path('/var/lib/3x-ui-auto-nginx/update')
JOURNAL = WORK.parent / 'change-domains/journal.json'
LIMIT = Path('/etc/nginx/snippets/xui-cover-limit.conf')
NGX_RECOVERY_SITE = Path('/etc/nginx/conf.d/pilot-recovery.conf')
NGX_RECOVERY_SOCKET = Path('/run/pilot-recovery-nginx.sock')
COVER = Path('/var/www/html/cover-panel/index.html')
BACKEND = Path('/usr/local/lib/3x-ui-pro/mtr-backend.py')
ROUTES = Path('/etc/nginx/snippets/includes.conf')
FOREIGN = COVER.with_name('customer.txt')
XRAY = Path('/usr/local/x-ui/bin/xray-linux-amd64')
PANEL = XRAY.parents[1] / 'x-ui'
GEO = tuple(XRAY.with_name(name) for name in ('geoip.dat', 'geosite.dat'))
PANEL_CERT = Path('/etc/letsencrypt/live/panel.example.test/fullchain.pem')
RENEWAL_STARTED = ROOT / 'update-renewal-started'
RENEWAL_RELEASE = ROOT / 'update-renewal-release'
ENV = json.loads((ROOT / 'environment.json').read_text())
SHA = ENV['XUI_AUTO_REF']


def cdn_module():
    spec = importlib.util.spec_from_file_location('cdn', SOURCE / 'assets/xhttp-cdn/managed.py')
    cdn = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cdn)
    return cdn


def prepare_base_cdn():
    """Populate the CDN profile for the migration without overriding the installer preflight."""
    old_running()
    manifest = json.loads(STATE.read_bytes())
    if 'xhttp_cdn' in manifest['inbound_roles']:
        with closing(sqlite3.connect(DB)) as db:
            iid = manifest['inbound_roles']['xhttp_cdn']
            assert db.execute('SELECT enable FROM inbounds WHERE id=?', (iid,)).fetchone() == (0,)
        return dict(cdn_fixture_disabled=True)
    cdn = cdn_module()
    cred = credentials()
    domain = manifest['domains']['panel']
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        port = listener.getsockname()[1]
    path = '/UpdateBaseFixture/cookie'
    snippet = Path('/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf')
    with tempfile.TemporaryDirectory() as directory:
        panel = checks.load('session').Panel(
            cred['url'], cred['username'], cred['password'], Path(directory),
            ['--resolve', domain + ':443:127.0.0.1'],
        )
        assert cdn.configure(panel, domain, port, path, '🌐', snippet) == 'configured'
    with closing(sqlite3.connect(DB)) as db:
        db.row_factory = sqlite3.Row
        inbound = db.execute('SELECT id,enable FROM inbounds WHERE tag=?', (f'inbound-{port}',)).fetchone()
        assert not inbound['enable']
        iid = inbound['id']
        host = db.execute('SELECT * FROM hosts WHERE inbound_id=?', (iid,)).fetchone()
    manifest['inbound_roles']['xhttp_cdn'] = iid
    manifest['features']['xhttp_cdn'] = True
    manifest['xhttp_cdn'] = dict(port=port, path=path, host=dict(host), snippet=snippet.read_text())
    STATE.write_text(json.dumps(manifest))
    return dict(cdn_fixture_disabled=True)


def old_running():
    assert json.loads(STATE.read_bytes())['source_ref'] == (ROOT / 'update-base-ref').read_text().strip()
    baseline = json.loads(checks.run(
        'bash', '-c', 'source "$1"; verified_panel_release', 'baseline', ROOT / 'base-installer',
    ))
    assert checks.run(PANEL, '-v').strip() == baseline['version'].removeprefix('v')
    assert checks.run(XRAY, 'version').startswith('Xray ' + baseline['xray'] + ' ')
    assert not JOURNAL.exists()
    for unit in ('x-ui', 'nginx', 'mtr-backend', 'certbot.timer', 'ssh'):
        checks.run('systemctl', 'is-active', '--quiet', unit)


def backup_database_state():
    with closing(sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)) as db:
        assert db.execute('PRAGMA quick_check').fetchone() == ('ok',)
        names = db.execute("SELECT name, sql FROM sqlite_schema WHERE type='trigger' ORDER BY name").fetchall()
        tables = ('users', 'clients', 'client_inbounds', 'settings', 'hosts')
        db.row_factory = sqlite3.Row
        content = {table: [dict(row) for row in db.execute('SELECT * FROM ' + table + ' ORDER BY rowid')]
                   for table in tables}
        return checks.sqlite_evidence(dict(content, triggers=names))


def save_previous_release_backup():
    old_running()
    result = subprocess.run(['bash', '/usr/local/bin/x-ui-backup', 'backup', '--json'],
                            capture_output=True, check=True, timeout=160)
    archive = Path(json.loads(result.stdout)['archive'])
    metadata = json.loads(checks.run('bash', '/usr/local/bin/x-ui-backup', 'inspect', archive))
    assert metadata['format_version'] == 3
    evidence = dict(panel=digest(PANEL), xray=digest(XRAY), archive=digest(archive), db=backup_database_state())
    (ROOT / 'restore-archive-path').write_text(str(archive))
    (ROOT / 'restore-expected.json').write_text(json.dumps(evidence))
    return dict(previous_release_backup_v3=True)


def restore_previous_release(*, native=False):
    assert PANEL.exists() and DB.exists() and not JOURNAL.exists()
    archive = Path((ROOT / 'restore-archive-path').read_text())
    expected = json.loads((ROOT / 'restore-expected.json').read_text())
    current_panel, current_xray = digest(PANEL), digest(XRAY)
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("INSERT INTO settings(key,value) VALUES('lateRestoreFixture','preserve')")
    previous = set(Path('/var/backups/x-ui').glob('.previous-*'))
    with (ROOT / 'restore-previous-release.private.log').open('wb') as output:
        result = subprocess.run(
            ['bash', '-c', 'source "$1"; backup_action restore', 'fixture', str(ROOT / 'x-ui-latest.sh')],
            input=(str(archive) + '\nn\nn\nYES\n').encode(), stdout=output, stderr=subprocess.STDOUT,
            env={**os.environ, **ENV}, timeout=900,
        )
    assert result.returncode == 0, 'Previous release Restore failed'
    assert digest(archive) == expected['archive'] and digest(PANEL) == expected['panel']
    assert digest(XRAY) == expected['xray'] and backup_database_state() == expected['db']
    saved, = set(Path('/var/backups/x-ui').glob('.previous-*')) - previous
    assert digest(saved / 'files' / PANEL.relative_to('/')) == current_panel
    assert digest(saved / 'files' / XRAY.relative_to('/')) == current_xray
    with closing(sqlite3.connect((saved / 'files' / DB.relative_to('/')).as_uri() + '?mode=ro', uri=True)) as db:
        assert db.execute("SELECT value FROM settings WHERE key='lateRestoreFixture'").fetchone() == ('preserve',)
        assert db.execute("SELECT count(*) FROM hosts WHERE remark='external-update-case'").fetchone() == (int(not native),)
        if native:
            template = db.execute("SELECT value FROM settings WHERE key='xrayTemplateConfig'").fetchone()[0]
            assert any(outbound['tag'] == 'incompatible-vless' for outbound in json.loads(template)['outbounds'])
    for unit in ('x-ui', 'nginx', 'AdGuardHome', 'certbot.timer', 'ssh'):
        checks.run('systemctl', 'is-active', '--quiet', unit)
    checks.transports(positive_only=True)
    return dict(previous_release_restored_without_upgrade=True, clients_settings_triggers_preserved=True,
                replaced_stack_and_late_writes_preserved=True)


def cold_restore_pair(cold=False):
    # Reuse the historical Backup and the actual, independently upgraded
    # service from native_panel_upgrade on the very same guest disk.
    helper = '/usr/local/bin/x-ui-backup'
    pending = Path('/var/backups/x-ui/.restore-pending')
    evidence = ROOT/'pair-before-boot.json'
    if not cold:
        expected = json.loads((ROOT/'restore-expected.json').read_text())
        archive = (ROOT/'restore-archive-path').read_text()
        panel = digest(PANEL)
        assert panel != expected['panel']
        def interrupt(command, *args):
            result = subprocess.run(['bash', '-c', 'source "$1"; shift\n'+command+'\nmain "$@"',
                                     'fixture',helper,*args], env={**os.environ,**ENV},
                                    capture_output=True,timeout=240)
            assert result.returncode == -signal.SIGKILL, 'Restore interruption not reached at '+args[0]
        interrupt('''cp() {
    command cp "$@" || return $?
    if [[ ${!#} == /usr/local/x-ui ]]; then kill -KILL "$BASHPID"; fi
}''','restore',archive)
        assert digest(PANEL) == expected['panel']
        interrupt('''eval "$(declare -f write_restore_phase | sed '1s/write_restore_phase/record_phase/')"
write_restore_phase() {
    record_phase "$@" || return $?
    if [[ $* == "rolling-back 1" ]]; then kill -KILL "$$" "$BASHPID"; fi
}''','recover-restore')
        assert pending.read_text().splitlines()[0].endswith(' v2.1')
        assert not PANEL.exists()
        with closing(sqlite3.connect(DB)) as db, db:
            assert db.execute('pragma journal_mode=wal').fetchone()==('wal',)
            db.execute("INSERT INTO settings(key,value) VALUES('pairRecovery','late')")
        evidence.write_text(json.dumps(dict(panel=panel,db=digest(DB),boot=Path('/proc/sys/kernel/random/boot_id').read_text())))
        return dict(different_versions=True, interrupted_after_database=True)
    saved=json.loads(evidence.read_text())
    assert saved['boot']!=Path('/proc/sys/kernel/random/boot_id').read_text()
    assert not PANEL.exists() and digest(DB)==saved['db']
    assert subprocess.run(['systemctl','is-active','--quiet','x-ui']).returncode != 0
    checks.run(helper,'recover-restore')
    assert not pending.exists() and digest(PANEL)==saved['panel']
    checks.run('systemctl','is-active','--quiet','x-ui')
    with closing(sqlite3.connect(DB,timeout=15)) as db:
        assert db.execute('PRAGMA quick_check').fetchone()==('ok',)
        assert db.execute("SELECT value FROM settings WHERE key='pairRecovery'").fetchall()==[('late',)]
        assert db.execute("SELECT count(*) FROM client_inbounds WHERE incarnation='' OR incarnation IS NULL").fetchone()==(0,)
    checks.run(helper,'recover-restore')
    checks.transports(positive_only=True)
    return dict(verified_cold_pair=True, late_write_preserved=True)


def native_panel_upgrade():
    old_running()
    with closing(sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)) as db:
        link_columns = ','.join(row[1] for row in db.execute('PRAGMA table_info(client_inbounds)'))

    def consumers(attachment_columns):
        # 3.12 adds internal client columns. Compare the credentials,
        # subscription IDs, keys and relationships that must carry over.
        with closing(sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)) as db:
            return [db.execute(query).fetchall() for query in (
                'SELECT * FROM users ORDER BY id',
                "SELECT key,value FROM settings WHERE key IN ('webBasePath','webPort','webDomain',"
                "'subEnable','subPath','subPort','subJsonPath','subJsonEnable','subDomain') ORDER BY key",
                'SELECT id,email,sub_id,uuid,password,auth,wg_private_key,wg_public_key,'
                'wg_pre_shared_key,secret FROM clients ORDER BY id',
                'SELECT ' + attachment_columns + ' FROM client_inbounds ORDER BY rowid',
                'SELECT * FROM hosts ORDER BY id',
            )]

    before = consumers(link_columns)
    old_xray = file_identity(XRAY)
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        release = Path(directory)
        # Use the candidate's own pinned archive, sidecar and layout checks.
        subprocess.run(['bash', '-ec', 'source "$1"; unset PANEL_VERSION; PANEL_ARCH=$(_arch); acquire_stack_lock; '
                        'preflight_panel_release; prepare_panel_binaries "$PANEL_ARCHIVE" "$2"',
                        'candidate', ROOT / 'x-ui-latest.sh', release],
                       env={**os.environ, **ENV}, check=True, capture_output=True, timeout=300)
        checks.run('systemctl', 'stop', 'x-ui')
        shutil.copy2(release / 'x-ui/x-ui', PANEL)
        initialized = subprocess.run([PANEL, 'setting', '-show'], cwd=PANEL.parent,
                                     capture_output=True, check=True, timeout=60)
        assert b'current panel settings as follows:' in initialized.stdout.splitlines()
        checks.run('systemctl', 'start', 'x-ui')
    baseline = checks.release_baseline()
    assert checks.run(PANEL, '-v').strip() == baseline['version'].removeprefix('v')
    assert file_identity(XRAY) == old_xray
    checks.run('systemctl', 'is-active', '--quiet', 'x-ui')
    pid = checks.run('systemctl', 'show', 'x-ui', '-p', 'MainPID', '--value').strip()
    assert Path('/proc', pid, 'exe').samefile(PANEL)
    assert json.loads(STATE.read_bytes())['source_ref'] != SHA
    # 3.13 backfills a native membership incarnation. All pre-existing link
    # columns must survive migration, and the new identities must survive manager access.
    assert consumers(link_columns) == before
    with closing(sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)) as db:
        assert db.execute("SELECT count(*) FROM client_inbounds WHERE incarnation='' OR incarnation IS NULL").fetchone() == (0,)
    migrated = consumers('*')
    panel = file_identity(PANEL)
    output = checks.manager_tty(b'1\n7\n1\n2\n0\n0\n0\n', ROOT / 'self-upgraded.private.log', 600)
    assert b'TRANSFER CLIENTS' in output and file_identity(PANEL) == panel
    assert json.loads(STATE.read_bytes())['source_ref'] == (ROOT/'update-base-ref').read_text().strip()
    assert consumers('*') == migrated
    return dict(independently_upgraded_panel_preserved=True)


def invoke_fault(fault, *, background=False):
    # No simulated services. Faults are injected by the guest's test process
    # at the exact systemd/file operation, never through a production option.
    shell = 'source /root/pilot/update-source/x-ui-latest.sh; acquire_stack_lock || exit $?; exec python3 /root/pilot/update.py "$1"'
    cmd = [
        'systemd-run',
        '--unit=xui-update-fixture',
        '--collect',
        '--property=OnFailure=xui-update-recover.service',
    ]
    if not background:
        cmd.append('--wait')
    if fault in ('certbot', 'incompatible-xray', 'idle-after-start'):
        cmd.append('--pipe')
    for key in ('HTTPS_PROXY', 'HTTP_PROXY', 'https_proxy', 'http_proxy'):
        if key in ENV:
            cmd.append('--setenv=' + key)
    result = subprocess.run(
        [*cmd, '/bin/bash', '-c', shell, 'bash', fault],
        env={**os.environ, **ENV},
        timeout=480,
        capture_output=True,
    )
    if fault in ('certbot', 'incompatible-xray', 'idle-after-start'):
        (ROOT / f'update-{fault}.private.log').write_bytes(result.stdout + result.stderr)
    if fault == 'idle-after-start':
        print(f'CI Update exit {fault}: {result.returncode}', flush=True)
        evidence = update_recovery_evidence(result.stdout + b'\n' + result.stderr)
        for kind, value in evidence.get(fault, {}).items():
            print(f'CI Update {kind} {fault}: {value}', flush=True)
    return result.returncode


def inject_nginx_fault(worker, touched):
    journal = worker.record()
    if journal and journal['phase'] == 'switching' and not touched.exists():
        # The native SQLite migration has passed. Fail the live nginx -t.
        LIMIT.write_text('invalid_directive;\n')
        touched.touch()


def update_worker():
    sys.path.insert(0, str(SOURCE / 'assets/update'))
    import managed
    return managed


def worker(fault):
    worker = update_worker()

    sys.argv = [str(worker.__file__), 'worker', (ROOT/'legacy-update-ref').read_text().strip()]
    original = worker.publish
    touched = ROOT / ('hit-' + fault)
    previous_invocation = previous_cert = None

    def publish(source, dest):
        if fault == 'certbot' and not touched.exists() and worker.record()['phase'] == 'switching':
            assert certbot_property('ActiveState') == 'inactive'
            assert certbot_property('Result') == 'success'
            assert digest(PANEL_CERT) != previous_cert
            assert invocation('x-ui') != previous_invocation
            touched.touch()
        original(source, dest)
        if fault == 'nginx' or dest != LIMIT or touched.exists():
            return
        if fault == 'cold':
            (WORK / 'before.db').rename(WORK / 'test-held-before.db')
            # The host kills QEMU without flushing the guest filesystem.
            worker.fsync(WORK)
            touched.touch()
            os.kill(os.getpid(), signal.SIGSTOP)
        touched.touch()
        if fault == 'kill':
            os.kill(os.getpid(), signal.SIGKILL)

    reload = worker.reload_nginx

    def reload_nginx():
        if fault == 'nginx':
            inject_nginx_fault(worker, touched)
        reload()

    check = worker.verified_health

    def verify(state, target=True):
        check(state, target)
        if fault == 'external' and target:
            touched.touch()
            until = time.monotonic() + 120
            while not (ROOT / 'write-completed').exists():
                if time.monotonic() > until:
                    raise RuntimeError('Timed out waiting for external panel client')
                time.sleep(0.2)
            raise RuntimeError('Injected failure after an external write')

    refresh_mtr = worker.refresh_mtr

    def restart_mtr(j):
        if fault == 'mtr':
            assert j['phase'] == 'start_intent'
            touched.touch()
            os.kill(os.getpid(), signal.SIGKILL)
        refresh_mtr(j)

    candidate = worker.candidate_nginx

    def verify_candidate(directory, files):
        if fault == 'candidate':
            (directory / 'files' / str(LIMIT).lstrip('/')).write_text('invalid_candidate_directive;\n')
            touched.touch()
        candidate(directory, files)

    original_backup = worker.backup
    original_prop = worker.prop
    original_run = worker.run

    def backup():
        nonlocal previous_invocation, previous_cert
        archive = original_backup()
        if fault == 'certbot':
            previous_invocation, previous_cert = invocation('x-ui'), digest(PANEL_CERT)
            checks.run('systemctl', 'start', '--no-block', 'certbot.service')
            until = time.monotonic() + 15
            while not RENEWAL_STARTED.exists():
                assert time.monotonic() < until, 'Certbot did not start after Backup'
                time.sleep(0.1)
        return archive

    def prop(unit, key, **options):
        state = original_prop(unit, key, **options)
        if fault == 'certbot' and unit == 'certbot.service' and RENEWAL_STARTED.exists() and not RENEWAL_RELEASE.exists():
            assert state == 'activating' and worker.record()['phase'] == 'prepared'
            RENEWAL_RELEASE.touch()
        return state

    def run(*args, **options):
        if (
            fault == 'incompatible-xray' and args[:4] == (XRAY, 'run', '-test', '-c')
            and worker.record()['phase'] == 'start_intent'
        ):
            touched.touch()
            invalid = ROOT / 'update-incompatible-xray.json'
            invalid.write_text('{"inbounds": [}')
            return original_run(*args[:4], invalid, **options)
        return original_run(*args, **options)

    def trace(error):
        assets = SOURCE / 'assets'
        public = {assets / f'update/{name}.py' for name in ('managed', 'database', 'resources')}
        if fault in ('certbot', 'idle-after-start'):
            public.add(ROOT / 'update.py')
        # The exception text and arguments may contain private data.
        return ','.join([
            f'{Path(frame.filename).name}:{frame.lineno}'
            for cause in (error, error.__cause__ or error.__context__) if cause is not None
            for frame in traceback.extract_tb(cause.__traceback__) if Path(frame.filename) in public
        ][-6:])

    failed = worker.ui.failed
    recorded = False

    def report_failure(error):
        nonlocal recorded
        if fault == 'idle-after-start' and not recorded:
            recorded = True
            # Report the primary phase before main() attempts rollback.
            with suppress(Exception):
                journal = worker.record()
                stage = journal['phase'] if journal else 'before-journal'
                print(f'CI Update journal {fault}: {stage}', flush=True)
                print(f'CI Update trace {fault}: {trace(error)}', flush=True)
                message = worker.ui.diagnostics(error)[0]
                if 'Xray rejected the configuration generated by 3x-ui' in message:
                    reason = 'xray-rejected'
                elif message in ('Working panel is not using the installed SQLite database',
                                 'Running panel does not have /etc/x-ui/x-ui.db open'):
                    reason = 'sqlite-not-open'
                else:
                    reason = 'other'
                print(f'CI Update reason {fault}: {reason}', flush=True)
        failed(error)

    with (
        patch.object(worker, 'publish', publish),
        patch.object(worker, 'reload_nginx', reload_nginx),
        patch.object(worker, 'verified_health', verify),
        patch.object(worker, 'refresh_mtr', restart_mtr),
        patch.object(worker, 'candidate_nginx', verify_candidate),
        patch.object(worker, 'backup', backup),
        patch.object(worker, 'prop', prop),
        patch.object(worker, 'run', run),
        patch.object(worker.ui, 'failed', report_failure),
    ):
        try:
            worker.main()
        except Exception as error:
            with suppress(OSError):
                (ROOT / ('update-trace-' + fault)).write_text(trace(error))
            raise


def rollback_cases():
    old_running()
    WORK.parent.mkdir(mode=0o700, exist_ok=True)
    original = STATE.read_bytes()
    backups = set(Path('/var/backups/x-ui').glob('*.tar.gz'))
    output = checks.manager_tty(b'2\n7\n1\n2\n0\n0\n0\n', ROOT / 'legacy.private.log', 45)
    assert b'/premium/guide/transfer/#auto' in output and b'Update' not in output
    assert STATE.read_bytes() == original and set(Path('/var/backups/x-ui').glob('*.tar.gz')) == backups
    LIMIT.write_bytes(LIMIT.read_bytes().replace(b'burst=80 ', b'burst=79 '))
    old = LIMIT.read_bytes()
    faults = ('candidate', 'nginx', 'start', 'kill')
    for fault in faults:
        try:
            rollback_case(fault, old)
        except Exception:
            print(f'CI Update recovery {fault}: FAIL', flush=True)
            if JOURNAL.exists():
                try:
                    journal_phase = json.loads(JOURNAL.read_text())['phase']
                except (OSError, ValueError, KeyError, TypeError):
                    journal_phase = 'unknown'
                if journal_phase in ('prepared', 'draining', 'switching', 'start_intent', 'compare_target',
                                     'rollback', 'target_retained', 'old_ready', 'verified', 'committed'):
                    print(f'CI Update journal {fault}: {journal_phase}', flush=True)
            trace = ROOT / ('update-trace-' + fault)
            if trace.exists():
                print(f'CI Update trace {fault}: {trace.read_text()}', flush=True)
            raise
        print(f'CI Update recovery {fault}: PASS', flush=True)
    return dict.fromkeys(faults, True)


def rollback_case(fault, old):
    drop = Path('/etc/systemd/system/x-ui.service.d/95-update-test.conf')
    if fault == 'start':
        drop.parent.mkdir(exist_ok=True)
        fail = ROOT / 'fail-target-once'
        fail.write_text(
            '#!/usr/bin/python3\nimport json,sys\nfrom pathlib import Path\n'
            f'j=Path({str(JOURNAL)!r})\n'
            'if j.exists() and json.loads(j.read_bytes()).get("phase")=="start_intent":\n'
            '    Path("/root/pilot/failed-actual-start").touch()\n    sys.exit(1)\n'
        )
        fail.chmod(0o700)
        drop.write_text('[Service]\nExecStartPre=+' + str(fail) + '\n')
        checks.run('systemctl', 'daemon-reload')
    try:
        assert invoke_fault(fault) != 0
        deadline = time.monotonic() + 180
        while JOURNAL.exists() and time.monotonic() < deadline:
            time.sleep(0.5)
        assert (ROOT / ('hit-' + fault)).exists()
        if fault == 'start':
            assert (ROOT / 'failed-actual-start').exists()
        old_running()
        assert LIMIT.read_bytes() == old
    finally:
        if fault == 'start':
            drop.unlink()
            checks.run('systemctl', 'daemon-reload')


def interrupt_switch():
    # This independent vhost must boot even when x-ui remains blocked.
    listener = f'listen unix:{NGX_RECOVERY_SOCKET};'
    NGX_RECOVERY_SITE.write_text(
        'server { '+listener+' location / { return 200 "foreign-site"; } }\n'
    )
    checks.run('sync', str(NGX_RECOVERY_SITE), str(NGX_RECOVERY_SITE.parent))
    assert listener in checks.run('nginx', '-T')
    assert invoke_fault('cold', background=True) == 0
    deadline = time.monotonic() + 300
    while not (ROOT / 'hit-cold').exists() and time.monotonic() < deadline:
        time.sleep(0.2)
    assert (ROOT / 'hit-cold').exists() and json.loads(JOURNAL.read_bytes())['phase'] == 'switching'
    return dict(partially_published=True)


def verify_cold_recovery():
    deadline = time.monotonic() + 180
    while JOURNAL.exists() and time.monotonic() < deadline:
        time.sleep(0.5)
    old_running()
    assert b'burst=79 ' in LIMIT.read_bytes()
    return dict(coherent_old_stack=True)


def verify_recovery_site():
    assert NGX_RECOVERY_SOCKET.is_socket()
    assert checks.run('curl', '-qfsS', '--noproxy', '*', '--unix-socket', str(NGX_RECOVERY_SOCKET),
                      'http://localhost/') == 'foreign-site'


def failed_boot():
    assert (WORK / 'test-held-before.db').is_file() and not (WORK / 'before.db').exists()
    assert NGX_RECOVERY_SITE.is_file()
    until = time.monotonic() + 90
    while (
        checks.run('systemctl', 'show', 'xui-update-files', '-p', 'ActiveState', '--value').strip()
        != 'failed'
    ):
        if time.monotonic() > until:
            raise RuntimeError('Damaged before-image did not stop boot recovery')
        time.sleep(0.2)
    assert (
        JOURNAL.exists()
        and checks.run('systemctl', 'show', 'x-ui', '-p', 'MainPID', '--value').strip() == '0'
    )
    while checks.run('systemctl', 'show', 'nginx', '-p', 'ActiveState', '--value').strip() != 'active':
        if time.monotonic() > until:
            raise RuntimeError('SQLite recovery failure prevented independent nginx startup')
        time.sleep(0.2)
    verify_recovery_site()
    held = WORK / 'test-held-before.db'
    evidence = {path: file_identity(path) for path in (held, JOURNAL, DB, PANEL, XRAY)}
    view = checks.manager_tty(b'1\n7\n1\n2\n0\n0\n3\n2\n0\n0\n', ROOT / 'failed-boot-view.private.log', 45)
    for label in (b'[R]', b'/premium/#demo', b'TRANSFER CLIENTS', b'BACKUP LIST'):
        assert label in view
    assert b'Type YES' not in view and not (WORK / 'before.db').exists()
    assert all(file_identity(path) == original for path, original in evidence.items())
    assert checks.run('systemctl', 'show', 'x-ui', '-p', 'MainPID', '-p',
                      'ExecMainStartTimestampMonotonic', '--value').split() == ['0', '0']
    NGX_RECOVERY_SITE.unlink()
    (WORK / 'test-held-before.db').rename(WORK / 'before.db')
    return dict(unsafe_panel_blocked=True, journal_retained=True, independent_nginx_site=True)


def credentials():
    log = re.sub(r'\x1b\[[0-9;]*m', '', (ROOT / 'installer.raw.log').read_text())
    with closing(sqlite3.connect(DB)) as db:
        path = db.execute("SELECT value FROM settings WHERE key='webBasePath'").fetchone()[0]
    return dict(
        url='https://panel.example.test' + path,
        username=re.search(r'^ +Username: +(\S+)$', log, re.M)[1],
        password=re.search(r'^ +Password: +(\S+)$', log, re.M)[1],
    )


def fixture_panel(directory):
    cred = credentials()
    return checks.load('session').Panel(
        cred['url'], cred['username'], cred['password'], directory,
        ['--resolve', 'panel.example.test:443:127.0.0.1'],
    )


def effective_template(panel):
    reply = panel.request('panel/api/xray/', method='POST')['obj']
    if isinstance(reply, str):
        reply = json.loads(reply)
    template = reply['xraySetting']
    return json.loads(template) if isinstance(template, str) else template


def prepare_target_restart():
    before = json.loads(STATE.read_bytes())
    before['source_ref'] = (ROOT / 'update-base-ref').read_text().strip()
    STATE.write_text(json.dumps(before))
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute(
            "UPDATE inbounds SET stream_settings=json_set(stream_settings,'$.hysteriaSettings.udpIdleTimeout',59) WHERE id=?",
            (before['inbound_roles']['hysteria2'],),
        )


def await_external():
    prepare_target_restart()
    assert invoke_fault('external', background=True) == 0
    until = time.monotonic() + 300
    while not (ROOT / 'hit-external').exists():
        if time.monotonic() > until:
            raise RuntimeError('Target did not reach its working health checks')
        time.sleep(0.2)
    assert json.loads(JOURNAL.read_bytes())['phase'] == 'start_intent'
    return dict(actual_panel_serving=True)


def close_retained_update(journal, *, interrupted=False):
    before = set(WORK.parent.glob('retained-*'))
    active = {name: checks.run('systemctl', 'show', name, '-p', 'ActiveState', '--value').strip()
              for name in ('x-ui', 'certbot.timer', 'nginx', 'ssh')}
    panel, xray = digest(PANEL), digest(XRAY)
    if interrupted:
        # Interrupt the shipped close after publishing its first database image.
        result = subprocess.run(
            ['bash', '-c', 'source ./update-source/x-ui-latest.sh; acquire_stack_lock || exit $?; '
             'exec python3 -'], cwd=ROOT, capture_output=True, timeout=180, input=b'''
import os, update
legacy = update.update_worker()
publish = legacy.publish
def interrupt(source, target):
    publish(source, target)
    if target.name == "target.db":
        os._exit(73)
legacy.publish = interrupt
legacy.close_retained(legacy.record())
''')
        assert result.returncode == 73
        partial, = WORK.parent.glob('.closing-*/target.db')
        assert digest(partial) == digest(DB)
        assert digest(WORK/'before.db') == journal['before_sha']
    cancelled = checks.manager_tty(b'1\nR\nno\n7\n0\n0\n', ROOT / 'cancel-close.private.log', 45)
    assert b'Type YES' in cancelled and b'/premium/#demo' in cancelled
    assert json.loads(JOURNAL.read_bytes()) == journal and set(WORK.parent.glob('retained-*')) == before
    output = checks.manager_tty(b'1\nr\nYES\n3\n2\n0\n0\n', ROOT / 'close-retained.private.log', 300)
    assert b'Failed Update closed.' in output and b'Result: FAILED' in output
    assert b'Result: SUCCESS' not in output
    assert f"Backup before Update: {journal['backup']}".encode() in output
    assert Path(journal['backup']).name.encode() in output.split(b'Failed Update closed.', 1)[1]
    assert not JOURNAL.exists()
    saved, = set(WORK.parent.glob('retained-*')) - before
    assert digest(saved / 'before.db') == journal['before_sha']
    assert digest(saved / 'x-ui/x-ui') == panel
    assert digest(saved / 'x-ui/bin' / XRAY.name) == xray
    assert json.loads((saved / 'journal.json').read_bytes())['phase'] == 'target_retained'
    assert json.loads(STATE.read_bytes())['source_ref'] == (ROOT / 'update-base-ref').read_text().strip()
    assert active == {name: checks.run('systemctl', 'show', name, '-p', 'ActiveState', '--value').strip()
                      for name in active}
    assert not any(Path('/etc/systemd/system').glob('*.d/90-xui-update.conf'))
    for gate in ('xui-update-files.service', 'xui-update-recover.service'):
        assert not (Path('/etc/systemd/system') / gate).exists()
        loaded = subprocess.run(['systemctl', 'show', gate, '-p', 'LoadState', '--value'],
                                capture_output=True, timeout=10)
        assert loaded.stdout.strip() == b'not-found'
    assert Path(journal['backup']).is_file()
    # A real Backup must work after the failed operation, even with a broken core.
    check_vpm_backup()
    if interrupted:
        assert partial.is_file() and digest(partial) == digest(saved/'target.db')
    assert Path(journal['backup']).is_file()
    return saved / 'target.db'


def wait_for_retained_recovery(started):
    # systemd-run --wait joins the failing worker, not its OnFailure unit.
    deadline = time.monotonic() + 45
    while True:
        state = dict(line.split('=', 1) for line in checks.run(
            'systemctl', 'show', 'xui-update-recover.service',
            '-p', 'ActiveState', '-p', 'Result', '-p', 'MainPID',
            '-p', 'ExecMainStatus', '-p', 'ExecMainExitTimestampMonotonic',
        ).splitlines())
        if int(state['ExecMainExitTimestampMonotonic']) >= started and state['ActiveState'] == 'failed':
            assert (state['Result'], state['MainPID'], state['ExecMainStatus']) == ('exit-code', '0', '1'), state
            return
        assert time.monotonic() < deadline, f'OnFailure recovery did not finish: {state}'
        time.sleep(0.1)


def retained_without_user_write():
    # Cold boot waits for SSH. The panel may still be starting when we need its API.
    update_worker().verified_health(json.loads(STATE.read_bytes()), target=True)
    with tempfile.TemporaryDirectory() as tmp:
        template = effective_template(fixture_panel(Path(tmp)))
    template['outbounds'].append({
        'tag': 'incompatible-vless', 'protocol': 'vless',
        'settings': {'address': '100.64.0.1', 'port': 443, 'id': str(uuid.uuid4()), 'encryption': 'none'},
    })
    checks.run('systemctl', 'stop', 'x-ui')
    previous_xray = ROOT / 'update-previous-xray'
    if checks.run(previous_xray, 'version').startswith('Xray 26.10.21 '):
        shutil.copy2(previous_xray, XRAY)
    else:
        # The v3.1.5 base core already rejects this unencrypted VLESS address.
        # Use the historical recovery fixture's core for this intentional fault.
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            extract_xray_release('26.10.21', '0eec3ed4163c273d8c8bf821f7d219e257921cf584aa3fb970715e458e631978',
                                 directory, ('xray',))
            shutil.copyfile(directory / 'xray', XRAY)
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("DELETE FROM settings WHERE key='xrayTemplateConfig'")
        db.execute("INSERT INTO settings(key,value) VALUES('xrayTemplateConfig',?)", (json.dumps(template),))
    prepare_target_restart()
    # Type=simple can return before InitDB. Discard the previous generated
    # config so that even a successful Xray -test must use this invocation.
    config = XRAY.with_name('config.json')
    config.unlink(missing_ok=True)
    checks.run('systemctl', 'start', 'x-ui')
    update_worker().verified_health(json.loads(STATE.read_bytes()), target=False)
    assert any(outbound.get('tag') == 'incompatible-vless'
               for outbound in json.loads(config.read_bytes())['outbounds']), 'Historical Xray fixture was not generated'

    started = time.monotonic_ns() // 1000
    assert invoke_fault('idle-after-start') != 0
    output = (ROOT / 'update-idle-after-start.private.log').read_text()
    assert 'Xray rejected the configuration generated by 3x-ui' in output
    assert 'ROLLBACK UNVERIFIED' in output and 'ROLLBACK VERIFIED' not in output
    journal = json.loads(JOURNAL.read_bytes())
    assert journal['phase'] == 'target_retained' and Path(journal['backup']).is_file()
    # Test the full config emitted by the actual running panel, without printing it.
    failed = subprocess.run([XRAY, 'run', '-test', '-c', config],
                            cwd=XRAY.parent, capture_output=True, timeout=30)
    assert failed.returncode != 0 and b'vless without TLS' in failed.stdout + failed.stderr
    previous = WORK / 'before.db'
    assert digest(previous) == journal['before_sha']
    with (
        closing(sqlite3.connect(previous.as_uri() + '?mode=ro', uri=True)) as before,
        closing(sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)) as after,
    ):
        for db in (before, after):
            assert db.execute('PRAGMA quick_check').fetchone() == ('ok',)
        for table in ('clients', 'client_inbounds', 'hosts', 'users'):
            query = 'SELECT * FROM ' + table + ' ORDER BY rowid'
            assert before.execute(query).fetchall() == after.execute(query).fetchall(), table
        assert before.execute('PRAGMA schema_version').fetchone() != after.execute('PRAGMA schema_version').fetchone()
    driver = WORK / 'source/assets/update/driver.sh'
    checks.run('bash', driver, 'boot')
    wait_for_retained_recovery(started)
    retry = subprocess.run(['bash', driver, 'recover'], capture_output=True, env={**os.environ, 'UI_LANG': 'en'},
                           timeout=45)
    assert retry.returncode == 1, f'Manual recovery exit status: {retry.returncode}'
    assert b'Target installation retained' in retry.stdout + retry.stderr
    assert json.loads(JOURNAL.read_bytes())['phase'] == 'target_retained'
    assert close_retained_update(journal, interrupted=True).is_file()
    return dict(no_user_write=True, native_incompatible_xray=True, both_databases_retained=True,
                manager_available_after_failed_update=True)


def retained():
    started = time.monotonic_ns() // 1000
    (ROOT / 'write-completed').touch()
    until = time.monotonic() + 90
    while json.loads(JOURNAL.read_bytes())['phase'] != 'target_retained':
        if time.monotonic() > until:
            raise RuntimeError('Target was not retained')
        time.sleep(0.2)
    journal = json.loads(JOURNAL.read_bytes())
    wait_for_retained_recovery(started)
    target = close_retained_update(journal)
    for path, count in ((DB, 1), (target, 1), (target.with_name('before.db'), 0)):
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
            assert db.execute(
                "SELECT count(*) FROM hosts WHERE remark='external-update-case'"
            ).fetchone() == (count,)
    return dict(external_write_preserved=True, both_databases_retained=True)


def change_transport_fixture(db, roles, keys):
    replacements = []
    originals = []
    flows = db.execute('SELECT flow_override,client_id,inbound_id FROM client_inbounds WHERE inbound_id=?',
                       (roles['ws'],)).fetchall()
    for role, group, field, value in (
        ('ws', 'wsSettings', 'path', '/custom-ws'),
        ('grpc', 'grpcSettings', 'serviceName', '/audit/custom-rpc|custom-rpc-multi'),
    ):
        iid = roles[role]
        settings, stream = db.execute('SELECT settings,stream_settings FROM inbounds WHERE id=?', (iid,)).fetchone()
        originals.append((settings, stream, iid))
        options, transport = json.loads(settings), json.loads(stream)
        previous = transport[group][field]
        transport[group][field] = value
        replacements.append((previous.split('|')[0], value.split('|')[0]))
        if role == 'ws':
            options.update(keys)
            options.pop('fallbacks', None)
            for client in options['clients']:
                client['flow'] = 'xtls-rprx-vision'
            db.execute("UPDATE client_inbounds SET flow_override='xtls-rprx-vision' WHERE inbound_id=?", (iid,))
        db.execute('UPDATE inbounds SET settings=?,stream_settings=? WHERE id=?',
                   (json.dumps(options), json.dumps(transport), iid))
    (ROOT / 'pre-fixture-inbounds').write_text(json.dumps({
        'inbounds': originals, 'flows': flows, 'routes': replacements,
    }))
    replace_fixture_routes(replacements)


def replace_fixture_routes(replacements):
    changed = ROUTES.read_text()
    for before, after in replacements:
        assert changed.count(f'location = {before} {{') == 1
        changed = changed.replace(f'location = {before} {{', f'location = {after} {{')
    ROUTES.write_text(changed)


def save_transport_profiles(keys):
    sys.path.insert(0, str(SOURCE / 'assets/update'))
    from resources import module
    from urllib.parse import quote, urlsplit

    with closing(sqlite3.connect(DB)) as db:
        settings = dict(db.execute("SELECT key,value FROM settings WHERE key IN ('subJsonURI','subPort')"))
    until = time.monotonic() + 15
    while True:
        try:
            with socket.create_connection(('127.0.0.1', int(settings['subPort'])), timeout=1):
                break
        except OSError:
            if time.monotonic() >= until:
                raise RuntimeError('Historical subscription listener did not start') from None
            time.sleep(0.1)
    sub_id = json.loads(DB.with_name('initial-client.json').read_text())['identity']['subId']
    url = urlsplit(settings['subJsonURI'])
    cert = '/etc/letsencrypt/live/' + url.hostname + '/fullchain.pem'
    op = module('domains').Operation('', '')
    code, body = op.request(url.hostname, url.path + quote(sub_id, safe=''), cert)
    print(f'CI Update saved profile HTTP: {code}', flush=True)
    assert code == 200
    profiles = {}
    for config in json.loads(body):
        out = next((out for out in config['outbounds'] if out.get('protocol') in ('vless', 'trojan')), {})
        network = out.get('streamSettings', {}).get('network')
        if network in ('ws', 'grpc'):
            name = 'Encrypted-WebSocket' if network == 'ws' else 'Custom-gRPC'
            if network == 'ws':
                assert keys['encryption'] in json.dumps(out)
            profiles[name] = config
    assert set(profiles) == {'Encrypted-WebSocket', 'Custom-gRPC'}
    (ROOT / 'pre-update-edge-profiles.json').write_text(json.dumps(profiles))


def verify_mtr_recovery():
    before = BACKEND.read_bytes()
    BACKEND.write_bytes(before + b'\n# Test previous MTR process\n')
    checks.run('systemctl', 'restart', 'mtr-backend')
    previous = invocation('mtr-backend')
    assert invoke_fault('mtr', background=True) == 0
    until = time.monotonic() + 180
    while not (ROOT / 'hit-mtr').exists() or JOURNAL.exists():
        if time.monotonic() > until:
            raise RuntimeError('MTR recovery did not complete')
        time.sleep(0.2)
    assert invocation('mtr-backend') != previous and BACKEND.read_bytes() == before
    checks.run('systemctl', 'is-active', '--quiet', 'mtr-backend')
    return dict(mtr_restarted_after_interrupt=True)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def invocation(unit):
    return checks.run('systemctl', 'show', unit, '-p', 'InvocationID', '--value').strip()


def certbot_property(prop):
    return checks.run('systemctl', 'show', 'certbot.service', '-p', prop, '--value').strip()


def file_identity(path):
    return digest(path), path.stat().st_ino


def extract_xray_release(version, sha256, directory, names):
    asset = 'Xray-linux-64.zip'
    url = f'https://github.com/XTLS/Xray-core/releases/download/v{version}/{asset}'
    bundle = directory / asset
    subprocess.run(['curl', '-qfsSL', '--max-time', '120', '-o', bundle, url],
                   check=True, capture_output=True, timeout=125, env={**os.environ, **ENV})
    assert digest(bundle) == sha256, 'Official Xray archive digest mismatch'
    with zipfile.ZipFile(bundle) as archive:
        for name in names:
            (directory / name).write_bytes(archive.read(name))


def install_independent_xray(previous_xray):
    # This upstream ZIP digest belongs to the Xray at legacy-update-ref.
    version = checks.release_baseline(legacy=True)['xray']
    sha256 = '70d9c5eaee8950b117c1a00ee118ae1e65d3bfd4217c7447a4b37b0cb9d7d34e'
    shutil.copy2(XRAY, previous_xray)
    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        extract_xray_release(version, sha256, directory, ('xray', *(path.name for path in GEO)))
        checks.run('systemctl', 'stop', 'x-ui')
        shutil.copyfile(directory / 'xray', XRAY)
        for path in GEO:
            shutil.copyfile(directory / path.name, path)
        checks.run('systemctl', 'start', 'x-ui')
    assert checks.run(XRAY, 'version').startswith('Xray ' + version + ' ')
    return {path: file_identity(path) for path in (XRAY, *GEO)}


def retry_with_current_panel(previous_ref, retained_xray, backups):
    state = json.loads(STATE.read_bytes())
    installed_panel = file_identity(PANEL)
    previous = dict(state, source_ref=previous_ref)
    STATE.write_text(json.dumps(previous))
    desired = LIMIT.read_bytes()
    drift = desired.replace(b'burst=80 ', b'burst=79 ')
    assert drift != desired
    LIMIT.write_bytes(drift)
    existing = set(backups.glob('*.tar.gz'))

    assert invoke_fault('incompatible-xray') != 0
    output = (ROOT / 'update-incompatible-xray.private.log').read_text()
    assert (ROOT / 'hit-incompatible-xray').exists()
    assert 'Xray rejected the configuration generated by 3x-ui' in output and 'ROLLBACK VERIFIED' in output
    assert 'Result: SUCCESS' not in output and not JOURNAL.exists()
    assert json.loads(STATE.read_bytes()) == previous and LIMIT.read_bytes() == drift
    assert {path: file_identity(path) for path in retained_xray} == retained_xray
    assert len(set(backups.glob('*.tar.gz')) - existing) == 1

    drop_in = Path('/etc/systemd/system/certbot.service.d/95-update-test.conf')
    drop_in.parent.mkdir(exist_ok=True)
    drop_in.write_text(
        '[Service]\n'
        f'ExecStartPre=/usr/bin/timeout 30 /bin/sh -c "touch {RENEWAL_STARTED}; '
        f'until test -f {RENEWAL_RELEASE}; do sleep 1; done"\n'
        'ExecStart=\n'
        'ExecStart=/usr/bin/certbot -q renew --cert-name panel.example.test '
        '--force-renewal --no-random-sleep-on-renew\n'
    )
    checks.run('systemctl', 'daemon-reload')
    try:
        with checks.certbot_saved_lineage():
            status = invoke_fault('certbot')
        if status:
            trace = ROOT / 'update-trace-certbot'
            if trace.exists():
                print('CI Update trace certbot: ' + trace.read_text(), flush=True)
        assert status == 0
    finally:
        drop_in.unlink()
        checks.run('systemctl', 'daemon-reload')
    output = (ROOT / 'update-certbot.private.log').read_text()
    assert output.count('Waiting for certbot.service') == 1 and 'Result: SUCCESS' in output
    assert (ROOT / 'hit-certbot').exists() and not JOURNAL.exists()
    assert json.loads(STATE.read_bytes()) == state and LIMIT.read_bytes() == desired
    assert file_identity(PANEL) == installed_panel
    assert {path: file_identity(path) for path in retained_xray} == retained_xray
    checks.verify_versions(legacy=True)
    assert certbot_property('ActiveState') == 'inactive'
    checks.run('systemctl', 'is-active', '--quiet', 'certbot.timer')
    # Like the other Full Fresh consumer phases, exit before another Update.
    # The consumer process must release its SQLite read handles before cutover.
    with (ROOT / 'update-retained-xray-consumers.private.log').open('wb') as log:
        subprocess.run(
            [sys.executable, '-c',
             'import checks; checks.transports(positive_only=True, edge_profiles="pre-update-edge-profiles.json")'],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=300, check=True,
        )


def check_vpm_backup():
    store = Path('/var/backups/x-ui')
    existing = set(store.glob('*.tar.gz'))
    output = checks.manager_tty(b'1\n7\n1\n1\n1\n0\n0\n0\n', ROOT / 'transfer.private.log', 300)
    archive, = set(store.glob('*.tar.gz')) - existing
    assert archive.name.encode() in output and str(store).encode() in output
    assert b'Archive created and verified' in output and b'TRANSFER CLIENTS' in output
    assert f'({archive.stat().st_size} bytes)'.encode() in output
    assert b'Clients in archive: 1' in output and archive.stat().st_mode & 0o777 == 0o600
    assert json.loads(checks.run('bash', '/usr/local/bin/x-ui-backup', 'inspect', archive))['format_version'] == 3


def dot_outage_backup():
    """Exercise Backup on the partial install without disturbing the recovered DNS."""
    before = json.loads(STATE.read_bytes())
    assert before['source_ref'] == SHA and before['update_contract'] == 1
    initial_client = STATE.with_name('initial-client.json')
    client_identity = initial_client.read_bytes()
    database = backup_database_state()
    with closing(sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)) as db:
        reality = db.execute('SELECT stream_settings FROM inbounds WHERE id=?',
                             (before['inbound_roles']['reality'],)).fetchone()
    keys = json.loads(reality[0])['realitySettings']
    resolv = Path('/etc/resolv.conf')
    network = Path('/etc/systemd/network/10-pilot.network')
    drop_in = Path('/etc/systemd/resolved.conf.d/90-3x-ui-auto-nginx.conf')
    def dns_state():
        info = resolv.lstat()
        return info.st_ino, info.st_ctime_ns, resolv.readlink(), resolv.read_bytes(), network.read_bytes()

    dns = dns_state()
    resolver = checks.run('systemctl', 'show', 'systemd-resolved.service',
                          '-p', 'InvocationID', '-p', 'InactiveEnterTimestampMonotonic')
    assert not drop_in.exists() and not drop_in.is_symlink()

    original = LIMIT.read_bytes()
    assert original.count(b'burst=80 ') == 1
    check_vpm_backup()
    assert LIMIT.read_bytes() == original and not JOURNAL.exists()
    assert json.loads(STATE.read_bytes()) == before
    assert initial_client.read_bytes() == client_identity
    checks.check_restored_content(backup_database_state(), database)
    with closing(sqlite3.connect(DB.as_uri() + '?mode=ro', uri=True)) as db:
        reality = db.execute('SELECT stream_settings FROM inbounds WHERE id=?',
                             (before['inbound_roles']['reality'],)).fetchone()
    assert json.loads(reality[0])['realitySettings'] == keys
    identity = json.loads(client_identity)['identity']
    with tempfile.TemporaryDirectory() as directory:
        panel = fixture_panel(Path(directory))
        client = checks.load('client')
        client.subscription(panel, identity['subId'], client.active_inbounds(panel), identity['email'])
    assert dns_state() == dns
    assert not drop_in.exists() and not drop_in.is_symlink()
    assert checks.run('systemctl', 'show', 'systemd-resolved.service',
                      '-p', 'InvocationID', '-p', 'InactiveEnterTimestampMonotonic') == resolver
    checks.run('getent', 'ahosts', 'debian.org')
    checks.run('fail2ban-client', 'status', 'sshd')
    for unit in ('apt-daily.timer', 'apt-daily-upgrade.timer'):
        checks.run('systemctl', 'is-active', '--quiet', unit)
    return dict(backup=True, client_data=True, dns_preserved=True)


def prepare_legacy_installation():
    """Build a populated v3.3.0 installation with its historical migration."""
    old_running()
    agh = Path('/opt/AdGuardHome')
    agh_files = ('AdGuardHome', 'AdGuardHome.sig', 'managed.json')
    agh_before = {name:(agh/name).read_bytes() for name in agh_files if (agh/name).exists()}
    agh_user = checks.adguard_state()
    agh_yaml = (agh/'AdGuardHome.yaml').read_bytes()
    marker = agh/'data/project-update.fixture'
    marker.write_bytes(b'preserved AGH data')
    agh_unit = Path('/etc/systemd/system/AdGuardHome.service').read_bytes()
    # Backup quiesces/restarts AGH for a consistent snapshot; preserve service state, not its PID.
    agh_service = {key:checks.run('systemctl','show','AdGuardHome','-p',key,'--value')
                   for key in ('ActiveState','UnitFileState')}
    # Clear the fixture's earlier successful response before forcing upstream failure.
    state = json.loads((agh/'managed.json').read_text())
    auth = base64.b64encode(('admin:'+checks.test_credentials()['adguard']).encode()).decode()
    request = urllib.request.Request(f'http://127.0.0.1:{state["web_port"]}/control/cache_clear',
                                     data=b'{}',headers={'Authorization':'Basic '+auth,'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=10) as response:
        assert response.status == 200
    before = json.loads(STATE.read_bytes())
    covers = DB.with_name('cover-sites.json').read_bytes()
    public = COVER.read_bytes()
    old_backend = BACKEND.read_bytes()
    FOREIGN.write_text('private customer content')
    COVER.write_bytes(b'previous template\n')
    BACKEND.write_bytes(old_backend + b'\n# previous integration\n')
    with closing(sqlite3.connect(DB)) as db, db:
        original = db.execute("SELECT value FROM settings WHERE key='xrayTemplateConfig'").fetchone()
        (ROOT / 'pre-fixture-template').write_text(json.dumps(original))
        iid = before['inbound_roles']['hysteria2']
        with tempfile.TemporaryDirectory() as tmp:
            panel = fixture_panel(Path(tmp))
            old_template = effective_template(panel)
            keys = cdn_module().new_vless_keys(panel)
        change_transport_fixture(db, before['inbound_roles'], keys)
        core_ids = {role: before['inbound_roles'][role] for role in ('reality', 'xhttp', 'hysteria2')}
        core_tags = {}
        for role, inbound_id in core_ids.items():
            db.execute("UPDATE inbounds SET sniffing=json_set(sniffing,'$.routeOnly',json('false')) WHERE id=?",
                       (inbound_id,))
            sniffing, tag = db.execute('SELECT sniffing,tag FROM inbounds WHERE id=?', (inbound_id,)).fetchone()
            assert json.loads(sniffing)['routeOnly'] is False, role
            core_tags[role] = tag
        db.execute(
            "UPDATE inbounds SET stream_settings=json_set(stream_settings,'$.hysteriaSettings.udpIdleTimeout',59) WHERE id=?",
            (iid,),
        )
        old_template['outbounds'].append(dict(tag='fixture-cascade', protocol='freedom', settings={}))
        old_template['routing']['rules'].append(
            dict(type='field', domain=['domain:fixture.example'], outboundTag='fixture-cascade')
        )
        db.execute("INSERT INTO settings(key,value) VALUES('updateFixture','preserve')")
        db.execute("DELETE FROM settings WHERE key='xrayTemplateConfig'")
        db.execute(
            "INSERT INTO settings(key,value) VALUES('xrayTemplateConfig',?)", (json.dumps(old_template),)
        )
        address = json.loads(checks.run('ip', '-j', '-4', 'route', 'get', '10.0.2.2'))[0]['prefsrc']
        db.execute(
            """INSERT INTO inbounds(user_id,enable,tag,remark,protocol,listen,port,settings,stream_settings,sniffing)
                      VALUES(1,1,'customer-ip','customer','mixed',?,23988,'{"auth":"noauth"}','{"network":"tcp"}','{}')""",
            (address,),
        )
        db.execute(
            """INSERT INTO hosts(inbound_id,address,port,remark,group_id,is_disabled,verify_peer_cert_by_name)
               VALUES(?, 'custom.example',443,'extra','customer-group',1,'cert.custom.example')""",
            (iid,),
        )
        clients = {}
        for name in ('users', 'clients', 'client_inbounds', 'hosts'):
            columns = [r[1] for r in db.execute('PRAGMA table_info(' + name + ')')]
            clients[name] = (columns, db.execute('SELECT * FROM ' + name + ' ORDER BY rowid').fetchall())
        def traffic_stats(conn):
            return dict((row_id, (up, down)) for row_id, up, down in conn.execute(
                'SELECT id, up, down FROM client_traffics'
            ))

        saved_traffic = traffic_stats(db)
        cdn_id = before['inbound_roles']['xhttp_cdn']
        cdn_before = db.execute('SELECT enable,settings FROM inbounds WHERE id=?', (cdn_id,)).fetchone()
        assert cdn_before[0] == 0
    checks.run('systemctl', 'restart', 'x-ui')
    checks.run('nginx', '-t')
    checks.run('systemctl', 'reload', 'nginx')
    checks.manager_tty(b'1\n7\n0\n0\n', ROOT / 'cancel.private.log', 90)
    assert json.loads(STATE.read_bytes()) == before
    save_transport_profiles(keys)
    with closing(sqlite3.connect(DB)) as db:
        assert all(json.loads(db.execute('SELECT sniffing FROM inbounds WHERE id=?', (inbound_id,)).fetchone()[0])
                   ['routeOnly'] is False for inbound_id in core_ids.values())
    previous_xray = ROOT / 'update-previous-xray'
    retained_xray = install_independent_xray(previous_xray)
    stages = set(WORK.parent.glob('source.*'))
    backups = Path('/var/backups/x-ui')
    existing = set(backups.glob('*.tar.gz'))
    assert invoke_fault('migration') == 0
    assert {name:(agh/name).read_bytes() for name in agh_before} == agh_before
    assert checks.adguard_state() == agh_user and marker.read_bytes() == b'preserved AGH data'
    assert (agh/'AdGuardHome.yaml').read_bytes() == agh_yaml
    assert Path('/etc/systemd/system/AdGuardHome.service').read_bytes() == agh_unit
    assert {key:checks.run('systemctl','show','AdGuardHome','-p',key,'--value') for key in agh_service} == agh_service
    assert len(set(backups.glob('*.tar.gz')) - existing) == 1
    assert set(WORK.parent.glob('source.*')) == stages
    after = json.loads(STATE.read_bytes())
    xray_config = json.loads(XRAY.with_name('config.json').read_bytes())
    actual_sniffing = {inbound['tag']: inbound.get('sniffing') for inbound in xray_config['inbounds']}
    for role, inbound_id in core_ids.items():
        with closing(sqlite3.connect(DB)) as db:
            sniffing = json.loads(db.execute('SELECT sniffing FROM inbounds WHERE id=?', (inbound_id,)).fetchone()[0])
        assert sniffing['routeOnly'] is True, role
        assert actual_sniffing[core_tags[role]]['routeOnly'] is True, role
    assert {path: file_identity(path) for path in retained_xray} == retained_xray
    checks.verify_versions(legacy=True)
    for key in before.keys() - {'source_ref', 'xhttp_cdn'}:
        assert after[key] == before[key]
    assert (
        after['source_ref'] == (ROOT/'legacy-update-ref').read_text().strip() and after['xhttp_cdn']['host']['id'] == before['xhttp_cdn']['host']['id']
    )
    assert DB.with_name('cover-sites.json').read_bytes() == covers and COVER.read_bytes() == public
    assert FOREIGN.read_text() == 'private customer content' and BACKEND.read_bytes() == old_backend
    assert b'burst=80 ' in LIMIT.read_bytes()
    assert address + ':23988' in checks.run('ss', '-H', '-lntp')
    with closing(sqlite3.connect(DB)) as db:
        transport = json.loads(db.execute('SELECT settings FROM inbounds WHERE id=?',
                                         (before['inbound_roles']['ws'],)).fetchone()[0])
        assert all(transport[key] == value for key, value in keys.items()) and 'fallbacks' not in transport
        cdn_after = db.execute('SELECT enable,settings FROM inbounds WHERE id=?', (cdn_id,)).fetchone()
        assert cdn_after[0] == 0 and json.loads(cdn_after[1]) == json.loads(cdn_before[1])
        for name, (columns, values) in clients.items():
            assert (
                db.execute('SELECT ' + ','.join(columns) + ' FROM ' + name + ' ORDER BY rowid').fetchall()
                == values
            )
        migrated_traffic = traffic_stats(db)
        assert saved_traffic and saved_traffic.keys() == migrated_traffic.keys()
        assert all(up <= migrated_traffic[row_id][0] and down <= migrated_traffic[row_id][1]
                   for row_id, (up, down) in saved_traffic.items())
        assert db.execute(
            "SELECT json_extract(stream_settings,'$.hysteriaSettings.udpIdleTimeout') FROM inbounds WHERE id=?",
            (iid,),
        ).fetchone() == (60,)
        assert (
            json.loads(db.execute("SELECT value FROM settings WHERE key='xrayTemplateConfig'").fetchone()[0])
            == old_template
        )
        assert db.execute("SELECT value FROM settings WHERE key='updateFixture'").fetchone() == ('preserve',)

    def starts():
        return [invocation(unit) for unit in ('x-ui', 'nginx', 'mtr-backend')]

    previous = starts()
    existing = set(backups.glob('*.tar.gz'))
    output = checks.manager_tty(b'1\n7\n2\n0\n0\n0\n', ROOT / 'repeat.private.log', 300, term='xterm-256color')
    assert b'VPM Assistant' in output and b'\x1b[' not in output
    assert starts() == previous and set(backups.glob('*.tar.gz')) == existing
    assert json.loads(STATE.read_bytes()) == after
    retry_with_current_panel(before['source_ref'], retained_xray, backups)
    return dict(historical_installation=True, user_data=True, individual_cover=True, no_op=True, migration=True,
                vless_encryption_preserved=True, source_stage_cleaned=True, equal_xray_preserved=True,
                incompatible_xray_rollback=True, certbot_completed_before_switch=True)


def remove_customer_fixture():
    # Change Domains has its own, stricter contract. Return the shared guest
    # to its original topology for the existing Restore scenarios.
    binaries = {path: file_identity(path) for path in (PANEL, XRAY)}
    checks.run('systemctl', 'stop', 'x-ui')
    with closing(sqlite3.connect(DB)) as db, db:
        recorded = json.loads((ROOT / 'pre-fixture-inbounds').read_text())
        db.executemany('UPDATE inbounds SET settings=?,stream_settings=? WHERE id=?',
                       recorded['inbounds'])
        db.executemany('UPDATE client_inbounds SET flow_override=? WHERE client_id=? AND inbound_id=?',
                       recorded['flows'])
        db.execute("DELETE FROM hosts WHERE group_id='customer-group'")
        db.execute("DELETE FROM inbounds WHERE tag='customer-ip'")
        db.execute("DELETE FROM settings WHERE key IN ('xrayTemplateConfig','updateFixture')")
        original = json.loads((ROOT / 'pre-fixture-template').read_text())
        if original:
            db.execute("INSERT INTO settings(key,value) VALUES('xrayTemplateConfig',?)", original)
    FOREIGN.unlink()
    # Undo only the two fixture paths in the migrated configuration. Starting
    # another Update here would require a running panel immediately after start.
    replace_fixture_routes((custom, previous) for previous, custom in recorded['routes'])
    checks.run('nginx', '-t')
    checks.run('systemctl', 'reload', 'nginx')
    checks.run('systemctl', 'start', 'x-ui')
    update_worker().verified_health(json.loads(STATE.read_bytes()), target=True)
    assert not JOURNAL.exists() and {path: file_identity(path) for path in binaries} == binaries
    return dict(customer_fixture_removed=True)


if __name__ == '__main__':
    worker(sys.argv[1])
