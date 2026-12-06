# 3X-UI AUTO NGINX — Copyright (C) 2026 xPROMSx contributors
# SPDX-License-Identifier: GPL-3.0-only
# Additional attribution terms: see docs/NOTICE.md
"""In-place Update. The journal is write-ahead and lives outside Restore trees."""

import http.client
import json
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import database
import update_ui as ui
from update_ui import problem
from resources import (
    DB,
    DRIVER,
    MANIFEST,
    NGINX,
    PANEL,
    ROOT,
    candidate_nginx,
    ensure_parent,
    file_info,
    fsync,
    metadata,
    module,
    render,
    run,
    sync_tree,
    versions,
)

BASE = Path('/var/lib/3x-ui-auto-nginx')
WORK = BASE / 'update'
JOURNAL = BASE / 'change-domains/journal.json'
SYSTEM = Path('/etc/systemd/system')
COHERENT_PHASES = ('prepared', 'old_ready', 'verified', 'committed', 'target_retained')
BOOT = 'xui-update-files.service'
FINISH = 'xui-update-recover.service'
GUARDS = ('x-ui.service', 'nginx.service', 'mtr-backend.service', 'certbot.service', 'certbot.timer')
CERTBOT_IDLE = ('inactive', 'failed')
CERTBOT_RUNNING = ('active', 'activating', 'deactivating', 'reloading', 'refreshing')
CERTBOT_WAIT = 120


def write(path, data, mode=0o600):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            os.fchmod(f.fileno(), mode)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            os.replace(tmp, path)
            fsync(path.parent)
        finally:
            tmp.unlink(missing_ok=True)


def save(j, phase):
    j['phase'] = phase
    write(JOURNAL, json.dumps(j, separators=(',', ':')).encode())


def record():
    if JOURNAL.exists():
        j = json.loads(JOURNAL.read_text())
        if j.get('operation') == 'update':
            return j
    return None


def prop(unit, key, *, timeout=120):
    return run('systemctl', 'show', unit, '-p', key, '--value', timeout=timeout).decode().strip()


def service(action, unit):
    run('systemctl', action, unit, timeout=150)


def certbot_state(timeout=5):
    try:
        return prop('certbot.service', 'ActiveState', timeout=timeout) or 'unknown'
    except (OSError, RuntimeError, subprocess.TimeoutExpired):
        return 'unknown'


def certbot_not_ready(state, archive, *, expired=False, last=None):
    en = 'Cannot confirm that certbot.service has stopped (state: {state}).'
    ru = 'Не удалось подтвердить остановку certbot.service (состояние: {state}).'
    if expired:
        en = 'Wait for certbot.service exceeded {seconds} seconds (last state: {state}).'
        ru = 'Время ожидания certbot.service превысило {seconds} с (последнее состояние: {state}).'
    elif last:
        en += ' Last known state: {last}.'
        ru += ' Последнее известное состояние: {last}.'
    return problem(
        RuntimeError,
        en + ' Retry Update after renewal finishes. Verified Backup: {archive}',
        ru + ' Повторите обновление после завершения продления. Проверенная резервная копия: {archive}',
        state=state, archive=archive, seconds=CERTBOT_WAIT, last=last,
    )


def wait_for_certbot(archive):
    deadline = time.monotonic() + CERTBOT_WAIT
    state = certbot_state()
    if state in CERTBOT_IDLE:
        return
    if state not in CERTBOT_RUNNING:
        raise certbot_not_ready(state, archive)
    ui.say('  Waiting for certbot.service to finish renewal', '  Ожидание завершения продления в certbot.service')
    while (remaining := deadline - time.monotonic()) > 0:
        time.sleep(min(1, remaining))
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        current = certbot_state(min(5, remaining))
        if current in CERTBOT_IDLE:
            return
        if current not in CERTBOT_RUNNING:
            raise certbot_not_ready(current, archive, last=state)
        state = current
    raise certbot_not_ready(state, archive, expired=True)


def stopped():
    if prop('x-ui', 'ActiveState') not in ('inactive', 'failed') or prop('x-ui', 'MainPID') != '0':
        raise problem(RuntimeError, 'x-ui.service has not stopped', 'Служба x-ui.service не остановилась')
    group = prop('x-ui', 'ControlGroup')
    if group:
        root = Path('/sys/fs/cgroup') / group.lstrip('/')
        if any(p.read_text().strip() for p in root.rglob('cgroup.procs')):
            raise problem(
                RuntimeError,
                'x-ui.service still has running processes',
                'У службы x-ui.service остались работающие процессы',
            )


def connect(ro=True):
    return sqlite3.connect(DB.as_uri() + ('?mode=ro' if ro else '?mode=rw'), uri=True)


def installation(state):
    with closing(connect()) as db:
        rows = database.read_roles(db, state)
        params = database.parameters(state, dict(db.execute('SELECT key,value FROM settings')), rows)
        wanted = database.definitions(module, state, rows, params)
        return rows, params, wanted, database.changes(rows, wanted)


def publish(source, target):
    ensure_parent(target)
    missing = []
    d = target.parent
    while not d.exists():
        missing.append(d)
        d = d.parent
    for d in reversed(missing):
        d.mkdir(mode=0o755)
        d.chmod(0o755)
        fsync(d.parent)
    with tempfile.TemporaryDirectory(prefix='.xui-publish-', dir=target.parent) as tmp:
        p = Path(tmp) / 'leaf'
        run('cp', '-a', '--', source, p)
        if not p.is_symlink():
            fsync(p)
        os.replace(p, target)
    fsync(target.parent)


def snapshot_files(paths):
    files = {}
    for index, name in enumerate(paths):
        path = Path(name)
        kind = file_info(path)[0]
        files[name] = {'kind': kind}
        if kind != 'absent':
            stored = WORK / 'before' / str(index)
            run('cp', '-a', '--reflink=auto', '--', path, stored)
            files[name]['copy'] = stored.name
    sync_tree(WORK / 'before')
    fsync(WORK)
    return files


def tune_runtime(tuning, forward):
    key = tuning['key']
    current = int(run('sysctl', '-n', key))
    desired = tuning['after' if forward else 'before']
    if current == desired:
        return
    if current != tuning['before' if forward else 'after']:
        raise problem(
            RuntimeError,
            '{key} changed independently',
            'Параметр {key} изменился вне операции обновления',
            key=key,
        )
    run('sysctl', '-q', '-w', f'{key}={desired}')
    if int(run('sysctl', '-n', key)) != desired:
        raise problem(RuntimeError, '{key} was not applied', 'Параметр {key} не применён', key=key)


def capture_db(target):
    with database.stopped_database(DB, stopped):
        publish(DB, target)
        return database.digest(DB)


def backup():
    data = run('bash', DRIVER, 'backup', lock=True, timeout=3600)
    result = json.loads(data)
    if result['status'] != 'success':
        raise problem(
            RuntimeError,
            'Backup v3 did not return a verified archive',
            'Backup v3 не вернул проверенный архив',
        )
    archive = Path(result['archive'])
    fsync(archive)
    fsync(archive.parent)
    return str(archive)


def create_units():
    # Installed before the journal or any temporary service stop. Source and
    # recovery tools stay on persistent storage until after journal removal.
    shell = f'/bin/bash {DRIVER}'
    check = f'/usr/bin/python3 -I {Path(__file__).resolve()}'
    write(
        SYSTEM / BOOT,
        f'''[Unit]
Description=Recover coherent x-ui Update files before starting services
After=local-fs.target
DefaultDependencies=no
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart={shell} boot
'''.encode(),
        0o644,
    )
    write(
        SYSTEM / FINISH,
        f'''[Unit]
Description=Finish or roll back x-ui Update
After={BOOT} x-ui.service nginx.service mtr-backend.service
[Service]
Type=oneshot
ExecStart={shell} recover
TimeoutStartSec=20min
'''.encode(),
        0o644,
    )
    for unit in GUARDS:
        folder = SYSTEM / (unit + '.d')
        folder.mkdir(mode=0o755, exist_ok=True)
        # A failed SQLite recovery must not take independent nginx sites down.
        dependency = 'Wants' if unit == 'nginx.service' else 'Requires'
        data = f'[Unit]\n{dependency}={BOOT}\nAfter={BOOT}\n'
        if unit.endswith('.service'):
            data += f'[Service]\nExecStartPre=+{check} gate {unit}\n'
        write(folder / '90-xui-update.conf', data.encode(), 0o644)
    link = SYSTEM / 'multi-user.target.wants' / FINISH
    if not link.exists():
        link.symlink_to(SYSTEM / FINISH)
        fsync(link.parent)
    run('systemctl', 'daemon-reload')
    service('start', BOOT)


def gate(j, unit):
    if not j:
        return
    phase = j['phase']
    if phase in COHERENT_PHASES:
        return
    if phase == 'start_intent' and unit != 'certbot.service':
        return
    if unit == 'nginx.service' and prop(BOOT, 'ActiveState') == 'failed':
        # The distro unit's own ExecStartPre validates the live nginx config.
        return
    raise problem(
        RuntimeError,
        '{unit} start blocked during Update phase {phase}',
        'Запуск {unit} заблокирован на этапе обновления {phase}',
        unit=unit,
        phase=phase,
    )


def clear(j):
    for unit in GUARDS:
        folder = SYSTEM / (unit + '.d')
        (folder / '90-xui-update.conf').unlink(missing_ok=True)
        if folder.exists():
            fsync(folder)
    (SYSTEM / 'multi-user.target.wants' / FINISH).unlink(missing_ok=True)
    (SYSTEM / BOOT).unlink(missing_ok=True)
    (SYSTEM / FINISH).unlink(missing_ok=True)
    fsync(SYSTEM / 'multi-user.target.wants')
    fsync(SYSTEM)
    run('systemctl', 'daemon-reload')
    JOURNAL.unlink()
    fsync(JOURNAL.parent)
    shutil.rmtree(WORK)
    fsync(BASE)
    clean_source()


def clean_source():
    if ROOT.parent == BASE and re.fullmatch(r'source\.[A-Za-z0-9]{8}', ROOT.name) and ROOT.is_dir():
        shutil.rmtree(ROOT)
        fsync(BASE)


def refresh_mtr(j):
    touched = ('/etc/systemd/system/mtr-backend.service', '/usr/local/lib/3x-ui-pro/mtr-backend.py')
    if j['active'].get('mtr-backend') and any(name in j.get('files', {}) for name in touched):
        service('restart', 'mtr-backend')


def restore_services(j):
    for unit, active in j['active'].items():
        if unit == 'certbot.timer' and j.get('phase') == 'start_intent':
            continue
        current = prop(unit, 'ActiveState')
        if active and current != 'active':
            service('start', unit)
        elif not active and current in ('active', 'activating'):
            service('stop', unit)
        if (prop(unit, 'ActiveState') == 'active') != active:
            raise problem(
                RuntimeError,
                'Cannot restore original state of {unit}',
                'Не удалось восстановить исходное состояние {unit}',
                unit=unit,
            )


def workers():
    pid = int(prop('nginx', 'MainPID'))
    if not pid:
        raise problem(RuntimeError, 'nginx master is inactive', 'Главный процесс Nginx неактивен')
    children = Path(f'/proc/{pid}/task/{pid}/children').read_text().split()
    result = set()
    for child in children:
        try:
            if Path(f'/proc/{child}/cmdline').read_bytes().startswith(b'nginx: worker process\0'):
                result.add(child)
        except FileNotFoundError:
            pass
    return result


def reload_nginx():
    run('nginx', '-t')
    previous = workers()
    service('reload', 'nginx')
    until = time.monotonic() + 8
    while time.monotonic() < until:
        if workers() - previous:
            return
        time.sleep(0.1)
    raise problem(
        RuntimeError,
        'nginx master did not start a new worker generation',
        'Главный процесс Nginx не запустил новое поколение рабочих процессов',
    )


def subscription_health(op, settings, panel, cert, clash):
    if settings.get('subEnable', 'true') != 'true':
        return
    unknown = secrets.token_hex(20)

    def checked(format, path, agent, accept):
        try:
            code, _ = op.request(panel, path, cert, headers={'User-Agent': agent, 'Accept': accept})
            if code in (400, 404):
                return
        except (OSError, ValueError, http.client.HTTPException):
            pass
        raise problem(
            ValueError,
            '{format} subscription did not reject an unknown identifier.',
            'Маршрут подписки {format} не отклонил неизвестный идентификатор.',
            format=format,
        ) from None

    for format, uri, path_key, accept in (
        ('RAW', 'subURI', 'subPath', 'text/plain'),
        ('JSON', 'subJsonURI', 'subJsonPath', 'application/json'),
    ):
        if format == 'JSON' and settings.get('subJsonEnable', 'false') != 'true':
            continue
        try:
            configured = urlsplit(settings.get(uri) or settings[path_key])
            route = urlunsplit(('', '', configured.path.rstrip('/') + '/' + unknown, configured.query, ''))
        except ValueError:
            raise problem(
                ValueError, '{format} subscription URI is invalid.', 'Некорректный URI подписки {format}.',
                format=format,
            ) from None
        checked(format, route, 'x-ui-update-health', accept)
    if not clash:
        return
    lookup = settings['subPath'].rstrip('/') + '/' + unknown
    try:
        code, body = op.request(panel, lookup, cert, headers={'User-Agent': 'mihomo'})
        match = re.search(rb'(?m)^proxy-providers:[ \t]*\r?\n  sub:[ \t]*\r?\n'
                          rb'    type: http[ \t]*\r?\n    url: (\S+)[ \t]*\r?$', body)
        if code != 200 or not match:
            raise ValueError
        provider = urlsplit(match[1].decode())
        if (provider.scheme != 'https' or provider.netloc != panel or provider.path != lookup
                or parse_qs(provider.query).get('provider') != ['1']):
            raise ValueError
    except (OSError, ValueError, http.client.HTTPException):
        raise problem(
            ValueError,
            'Managed Clash/Mihomo subscription validation failed.',
            'Не удалось проверить управляемую подписку Clash/Mihomo.',
        ) from None
    provider_route = urlunsplit(('', '', provider.path, provider.query, ''))
    checked('Clash provider', provider_route, 'mihomo', 'text/plain')


def health(state, target=True):
    run('nginx', '-t')
    if target:
        rows, _, wanted, edits = installation(state)
    else:
        with closing(connect()) as db:
            rows = database.read_roles(db, state)
    if target and (edits or wanted.keys() - rows.keys()):
        raise problem(
            ValueError,
            'Managed inbound definitions did not persist',
            'Настройки управляемых входящих подключений не сохранились',
        )
    with closing(connect()) as db:
        if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
            raise problem(
                RuntimeError,
                'Working SQLite quick_check failed',
                'Проверка quick_check рабочей базы SQLite не пройдена',
            )
    if not workers():
        raise problem(RuntimeError, 'nginx has no active workers', 'У Nginx нет активных рабочих процессов')
    components = versions()
    xray = components.xray
    if target and (components.panel_upgrade or components.xray_upgrade):
        raise problem(
            ValueError,
            'Working panel or Xray is older than the verified release',
            'Работающая панель или Xray старее проверенного выпуска',
        )
    pid = prop('x-ui', 'MainPID')
    if not os.path.samefile(f'/proc/{pid}/exe', PANEL / 'x-ui'):
        raise problem(ValueError, 'Unexpected x-ui executable', 'Запущен неожиданный исполняемый файл x-ui')
    if not database.holds_database(Path('/proc') / pid, DB):
        raise problem(
            ValueError,
            'Running panel does not have /etc/x-ui/x-ui.db open',
            'Работающая панель не использует /etc/x-ui/x-ui.db',
        )
    cgroup = Path('/sys/fs/cgroup') / prop('x-ui', 'ControlGroup').lstrip('/')
    pids = (cgroup / 'cgroup.procs').read_text().split()
    xray_pids = []
    for child in pids:
        try:
            if os.path.samefile(f'/proc/{child}/exe', xray):
                xray_pids.append(child)
        except FileNotFoundError:
            continue
    config = xray.with_name('config.json')
    if xray_pids or config.is_file():
        try:
            run(xray, 'run', '-test', '-c', config, cwd=xray.parent)
        except RuntimeError:
            raise problem(
                RuntimeError,
                'Xray rejected the configuration generated by 3x-ui. Check the Xray settings in the panel.',
                'Xray отклонил конфигурацию, созданную 3x-ui. Проверьте настройки Xray в панели.',
            ) from None
    if not xray_pids:
        raise problem(
            RuntimeError,
            'Installed Xray is not running in x-ui.service.',
            'Установленный Xray не запущен в x-ui.service.',
        )
    tcp = run('ss', '-H', '-lntp').decode().splitlines()
    udp = run('ss', '-H', '-lnup').decode().splitlines()
    unix = run('ss', '-H', '-lxnp').decode().splitlines()
    for role, row in rows.items():
        if not row['enable']:
            continue
        if row['listen'].startswith('/'):
            address = row['listen'].split(',')[0]
            listing = [line for line in unix if address in line.split()]
        else:
            lines = udp if role in ('hysteria2', 'amneziawg') else tcp
            listing = [line for line in lines if line.split()[3].rsplit(':', 1)[-1] == str(row['port'])]
        owners = [pid, *xray_pids] if role == 'amneziawg' else xray_pids
        if not any(f'pid={p},' in line for line in listing for p in owners):
            raise problem(
                RuntimeError,
                'Managed {role} listener unavailable',
                'Управляемый слушатель {role} недоступен',
                role=role,
            )
    domains = module('domains')
    op = domains.Operation('', '')
    panel = state['domains']['panel']
    cert = '/etc/letsencrypt/live/' + panel + '/fullchain.pem'
    mtr = prop('mtr-backend', 'ActiveState') == 'active'
    if mtr:
        port = state['diagnostics']['mtr_backend_port']
        if run('curl', '-qfsS', '--noproxy', '*', '--max-time', '5',
               f'http://127.0.0.1:{port}/api/st/getip') != b'127.0.0.1':
            raise problem(
                ValueError,
                'MTR backend HTTP health check failed',
                'Серверная часть MTR не прошла проверку по HTTP',
            )
    with closing(connect()) as db:
        settings = dict(db.execute('SELECT key,value FROM settings'))
        if op.request(panel, settings['webBasePath'], cert)[0] not in (200, 302):
            raise problem(RuntimeError, 'Panel HTTPS unavailable', 'Панель недоступна по HTTPS')
        if settings.get('subEnable', 'true') == 'true' and not any(
            len(line.split()) > 3 and line.split()[3].rsplit(':', 1)[-1] == settings['subPort']
            and f'pid={pid},' in line for line in tcp
        ):
            raise problem(
                RuntimeError,
                'Subscription listener is not owned by the running panel',
                'Слушатель подписок не принадлежит работающей панели',
            )
        subscription_health(op, settings, panel, cert, mtr)
    if state['features'].get('adguard') and prop('AdGuardHome', 'ActiveState') == 'active':
        if run('bash', DRIVER, 'agh-health').splitlines()[-1:] == [b'no']:
            ui.say(
                '  [!] AdGuard Home is running, but external DNS is unverified. Check upstream/bootstrap in the AGH panel.',
                '  [!] AdGuard Home работает, но внешний DNS не подтверждён. Проверьте upstream/bootstrap в панели AGH.',
                ui.WARNING,
            )


def verified_health(state, target=True):
    # systemd Type=simple announces active before the panel and Xray listen.
    until = time.monotonic() + 15
    while True:
        try:
            health(state, target)
            return
        except (OSError, ValueError, RuntimeError) as error:
            if time.monotonic() >= until:
                en_detail, ru_detail = ui.diagnostics(error)
                raise problem(
                    RuntimeError,
                    'Working stack health failed: {en_detail}',
                    'Проверка работоспособности стека не пройдена: {ru_detail}',
                    en_detail=en_detail, ru_detail=ru_detail,
                ) from None
            time.sleep(0.5)


def make_plan(state, release, components):
    directory = WORK / 'stage'
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir()
    rows, params, wanted, edits = installation(state)
    files = render(directory, state, rows, params, release, components)
    candidate_nginx(directory, files)
    return files, edits, list(wanted.keys() - rows.keys()), params


def migrate_schema(binary, db_folder):
    # setting -show runs the same InitDB as normal startup. The migrate
    # subcommand also reimports legacy inbound clients and rewrites timestamps.
    output = run(
        'env', 'XUI_DB_TYPE=sqlite', 'XUI_DB_FOLDER=' + str(db_folder),
        binary, 'setting', '-show', cwd=binary.parent, timeout=300,
    )
    # Upstream setting can return zero on an InitDB error, before printing settings.
    if b'current panel settings as follows:' not in output.splitlines():
        raise problem(
            RuntimeError,
            'The verified panel did not complete SQLite schema initialization',
            'Проверенная панель не завершила инициализацию схемы SQLite',
        )


def start_intent(j, state, change_db):
    if change_db:
        with database.stopped_database(DB, stopped):
            j['stamp'] = database.digest(DB)
    j['target'] = state
    save(j, 'start_intent')


def commit(j):
    ui.final_verification()
    restore_services(j)
    refresh_mtr(j)
    verified_health(j['target'])
    if j['active'].get('mtr-backend') and prop('mtr-backend', 'ActiveState') != 'active':
        raise problem(
            RuntimeError,
            'MTR backend is not active after Update',
            'Серверная часть MTR неактивна после обновления',
        )
    save(j, 'verified')
    finish_commit(j)


def finish_commit(j):
    state = dict(j['target'], source_ref=j['sha'])
    write(MANIFEST, (json.dumps(state) + '\n').encode())
    save(j, 'committed')
    restore_services(j)
    archive = j['backup']
    clear(j)
    ui.verified()
    ui.success(archive)


def apply_update(sha):
    if JOURNAL.exists():
        raise problem(
            RuntimeError,
            'Recover pending operation first',
            'Сначала завершите восстановление незавершённой операции',
        )
    state = metadata()
    components = versions()
    upgrade = components.panel_upgrade or components.xray_upgrade
    if components.newer_xray:
        current, target = components.newer_xray
        ui.say(
            f'  Keeping installed Xray {current} (project-verified version {target})',
            f'  Сохраняется установленный Xray {current} (проверенная проектом версия {target})',
            ui.WARNING,
        )
    if WORK.exists():
        # No journal: a prior preparation stopped before its first stack mutation.
        shutil.rmtree(WORK)
    WORK.mkdir(mode=0o700)
    release = None
    if upgrade:
        if components.panel_upgrade and components.xray_upgrade:
            en, ru = '3x-ui and Xray', '3x-ui и Xray'
        elif components.panel_upgrade:
            en = ru = '3x-ui'
        else:
            en = ru = 'Xray'
        ui.say(f'  Preparing the {en} upgrade', f'  Подготовка обновления {ru}')
        run('bash', DRIVER, 'release', WORK, timeout=600)
        release = WORK / 'x-ui'
    files, edits, missing, params = make_plan(state, release, components)
    if not (
        files
        or edits
        or missing
        or upgrade
        or (WORK / 'stage/sysctl.json').exists()
        or state['source_ref'] != sha
    ):
        ui.checked('Update plan checked', 'План обновления проверен')
        ui.final_verification()
        verified_health(state)
        shutil.rmtree(WORK)
        ui.verified()
        ui.up_to_date()
        return
    (WORK / 'before').mkdir()
    (WORK / 'source').symlink_to(ROOT)
    sync_tree(ROOT)
    fsync(WORK)
    fsync(BASE)
    JOURNAL.parent.mkdir(mode=0o700, exist_ok=True)
    fsync(BASE)
    units = ['x-ui', 'nginx', 'mtr-backend', 'certbot.timer']
    if state['features'].get('adguard'):
        units.append('AdGuardHome')
    j = dict(
        operation='update',
        format=1,
        sha=sha,
        active={u: prop(u, 'ActiveState') == 'active' for u in units},
        old=state,
    )
    if not database.holds_database(Path('/proc') / prop('x-ui', 'MainPID'), DB):
        raise problem(
            RuntimeError,
            'Working panel is not using the installed SQLite database',
            'Работающая панель не использует установленную базу SQLite',
        )
    if not j['active']['nginx'] or not j['active']['x-ui']:
        raise problem(
            RuntimeError,
            'Update requires the installed panel and nginx to be running',
            'Для обновления установленные панель и Nginx должны быть запущены',
        )
    ui.checked('Update plan checked', 'План обновления проверен')
    ui.stage(3, 'CREATING A BACKUP', 'СОЗДАНИЕ РЕЗЕРВНОЙ КОПИИ')
    create_units()
    save(j, 'prepared')
    j['backup'] = backup()
    save(j, 'prepared')
    ui.checked('Backup created and verified', 'Резервная копия создана и проверена')
    ui.stage(4, 'APPLYING THE UPDATE', 'ПРИМЕНЕНИЕ ОБНОВЛЕНИЯ')
    if prop('certbot.timer', 'ActiveState') in ('active', 'activating'):
        service('stop', 'certbot.timer')
    # Keep the prepared gate open while an existing deploy hook can restart x-ui.
    wait_for_certbot(j['backup'])
    save(j, 'draining')
    certbot = certbot_state()
    if certbot not in CERTBOT_IDLE:
        save(j, 'prepared')
        raise certbot_not_ready(certbot, j['backup'])
    # Plan again after Backup, which restarted the panel and admitted writes.
    state = metadata()
    rows, _, wanted, edits = installation(state)
    unit = '/etc/systemd/system/x-ui.service'
    change_db = bool(upgrade or edits or wanted.keys() - rows.keys() or unit in files)
    if change_db:
        service('stop', 'x-ui')
        j['before_sha'] = capture_db(WORK / 'before.db')
    state = metadata()
    files, edits, missing, params = make_plan(state, release, components)
    restart_panel = bool(change_db or edits or missing or unit in files)
    if restart_panel and not change_db:
        service('stop', 'x-ui')
        j['before_sha'] = capture_db(WORK / 'before.db')
        change_db = True
        state = metadata()
        files, edits, missing, params = make_plan(state, release, components)
    j.update(db=change_db, upgrade=upgrade, files=snapshot_files(files + [str(MANIFEST)]))
    tuning = WORK / 'stage/sysctl.json'
    if tuning.exists():
        j['sysctl'] = json.loads(tuning.read_text())
    save(j, 'switching')
    if upgrade:
        ui.say(f'  Updating {en}', f'  Обновление {ru}')
    if 'sysctl' in j:
        tune_runtime(j['sysctl'], True)
    for name in files:
        publish(WORK / 'stage/files' / name.lstrip('/'), Path(name))
    if any(name.startswith('/etc/systemd/system/') for name in files):
        run('systemctl', 'daemon-reload')
    if components.panel_upgrade:
        migrate_schema(PANEL / 'x-ui', DB.parent)
        with database.stopped_database(DB, stopped):
            pass  # Checkpoint and quick_check before the migrated database can be opened by x-ui.
    if change_db:
        rows, params, wanted, edits = installation(state)
        with closing(connect(False)) as db, db:
            database.reconcile(db, module, state, rows, params, wanted, edits)
    if 'xhttp_cdn' in state:
        cdn = state['xhttp_cdn']
        cdn['snippet'] = (NGINX / 'snippets/x-ui-auto-optional/xhttp-cdn.conf').read_text()
        with closing(connect()) as db:
            db.row_factory = sqlite3.Row
            hid = cdn['host']['id']
            cdn['host'] = dict(db.execute('SELECT * FROM hosts WHERE id=?', (hid,)).fetchone())
            row = database.read_roles(db, state)['xhttp_cdn']
            cdn.update(port=row['port'], path=row['stream_settings']['xhttpSettings']['path'])
    if any(Path(n).is_relative_to(NGINX) for n in files):
        reload_nginx()
    start_intent(j, state, change_db)
    if restart_panel:
        service('start', 'x-ui')
    ui.checked('Update applied', 'Обновление применено')
    commit(j)


def rollback(j, offline=False):
    phase = j['phase']
    if phase in ('prepared', 'draining'):
        save(j, 'old_ready')
        return
    if phase in ('committed', 'old_ready'):
        return
    if phase == 'target_retained':
        if not offline:
            restore_services(j)
            raise problem(
                RuntimeError,
                'Target installation retained.',
                'Сохранено состояние установки после применения обновления.',
            )
        return
    if j['db']:
        if phase in ('start_intent', 'compare_target'):
            # Block systemd restarts before stopping the last possible public writer.
            save(j, 'compare_target')
            if not offline:
                service('stop', 'x-ui')
            try:
                with database.stopped_database(DB, stopped):
                    if database.digest(DB) != j['stamp']:
                        save(j, 'target_retained')
                    else:
                        save(j, 'rollback')
            except (RuntimeError, OSError, sqlite3.Error):
                # The live DB and all its sidecars still belong to the target
                # binaries. Keep them in place if we cannot prove a safe copy.
                with closing(connect()) as db:
                    if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                        raise problem(
                            RuntimeError,
                            'Target SQLite integrity unverified. Recovery retained in {WORK}',
                            'Целостность целевой базы SQLite не подтверждена. Данные для восстановления сохранены в {WORK}',
                            WORK=WORK,
                        )
                save(j, 'target_retained')
                if not offline:
                    restore_services(j)
                    raise problem(
                        RuntimeError,
                        'Checkpoint or snapshot unverified. Target DB and WAL retained at {DB}',
                        'Контрольная точка WAL или снимок не подтверждены. Целевая база и WAL сохранены по пути {DB}',
                        DB=DB,
                    )
                return
            if j['phase'] == 'target_retained':
                if offline:
                    return
                restore_services(j)
                raise problem(
                    RuntimeError,
                    'Working SQLite changed after startup. Target DB remains at {db}; the pre-update image is in {WORK}.',
                    'Рабочая база SQLite изменилась после запуска. Целевая база осталась в {db}, снимок до Update сохранён в {WORK}.',
                    WORK=WORK, db=DB,
                )
        save(j, 'rollback')
        if not offline:
            service('stop', 'x-ui')
        stopped()
        database.assert_no_holders(DB)
        if database.digest(WORK / 'before.db') != j['before_sha']:
            raise problem(
                RuntimeError,
                'Damaged SQLite before-image. Recovery files retained.',
                'Снимок SQLite до обновления повреждён. Файлы для восстановления сохранены.',
            )
        # No service has permission to reopen this DB. Rollback may have been
        # interrupted anywhere below, including during a failed upstream migration.
        for suffix in ('-journal', '-wal', '-shm'):
            Path(str(DB) + suffix).unlink(missing_ok=True)
        publish(WORK / 'before.db', DB)
    else:
        save(j, 'rollback')
    for name, entry in reversed(j['files'].items()):
        p = Path(name)
        if entry['kind'] == 'absent':
            p.unlink(missing_ok=True)
            if p.parent.exists():
                fsync(p.parent)
        else:
            publish(WORK / 'before' / entry['copy'], p)
    if 'sysctl' in j:
        tune_runtime(j['sysctl'], False)
    run('nginx', '-t')
    if any(n.startswith('/etc/systemd/system/') for n in j['files']):
        run('systemctl', 'daemon-reload')
    save(j, 'old_ready')


def close_retained(j):
    """Preserve the pair and retire the journal without committing the Update."""
    if not j or j['phase'] != 'target_retained':
        raise problem(
            RuntimeError, 'No retained Update to close.',
            'Нет незавершённого Update с сохранённым целевым состоянием.',
        )
    # Use the original states even when a previous close was interrupted
    # after stopping these services.
    panel_active = j['active']['x-ui']
    timer_active = j['active']['certbot.timer']
    try:
        if prop('certbot.timer', 'ActiveState') in ('active', 'activating'):
            service('stop', 'certbot.timer')
        wait_for_certbot(j['backup'])
        service('stop', 'x-ui')
        with tempfile.TemporaryDirectory(prefix='.closing-', dir=BASE) as directory:
            stage = Path(directory)
            retained = BASE / stage.name.replace('.closing-', 'retained-', 1)
            with database.stopped_database(DB, stopped):
                publish(DB, stage / 'target.db')
                run('cp', '-aT', '--reflink=auto', '--', PANEL, stage / 'x-ui')
                # Reuse immutable cutover files on the same filesystem.
                run('cp', '-al', '--', WORK / 'before', stage / 'before')
                if (WORK / 'before.db').exists():
                    os.link(WORK / 'before.db', stage / 'before.db')
                write(stage / 'journal.json', JOURNAL.read_bytes())
                stopped()
                sync_tree(stage)
                stage.rename(retained)
                fsync(BASE)
    finally:
        try:
            if panel_active and prop('x-ui', 'ActiveState') != 'active':
                try:
                    service('start', 'x-ui')
                except (OSError, RuntimeError, subprocess.TimeoutExpired):
                    ui.say('  x-ui.service did not restart.', '  Не удалось запустить x-ui.service.', ui.WARNING)
        finally:
            if timer_active and prop('certbot.timer', 'ActiveState') != 'active':
                service('start', 'certbot.timer')
    archive = j['backup']
    ui.say(
        f'  Recovery snapshot saved at {retained}.\n  Backup before Update: {archive}',
        f'  Снимок восстановления сохранён в {retained}.\n  Резервная копия до Update: {archive}',
        ui.WARNING,
    )
    clear(j)
    ui.say(
        '  Failed Update closed. Backup and Restore are available.',
        '  Неудачный Update закрыт. Backup и Restore доступны.',
        ui.WARNING,
    )
    ui.result('FAILED', ui.ERROR)


def finish_old(j):
    run('systemctl', 'daemon-reload')
    restore_services(j)
    if any(Path(n).is_relative_to(NGINX) for n in j.get('files', {})):
        reload_nginx()
    refresh_mtr(j)
    verified_health(j['old'], False)
    clear(j)
    ui.checked('Previous installation restored and checked', 'Предыдущая установка восстановлена и проверена')
    ui.result('ROLLBACK VERIFIED')


def recover(j, offline=False):
    if j['phase'] == 'verified':
        if not offline:
            ui.final_verification()
            restore_services(j)
            verified_health(j['target'])
            finish_commit(j)
        return
    if j['phase'] == 'committed':
        if not offline:
            ui.final_verification()
            restore_services(j)
            verified_health(j['target'])
            clear(j)
            ui.verified()
            ui.success(j['backup'])
        return
    if j['phase'] == 'start_intent':
        if offline:
            # All target files and the SQLite transaction were durable before start_intent.
            return
        try:
            commit(j)
            return
        except Exception as error:
            if j['phase'] != 'start_intent':
                raise
            ui.failed(error)
    rollback(j, offline)
    if not offline and j['phase'] == 'old_ready':
        finish_old(j)


def main():
    os.umask(0o077)
    action = sys.argv[1]
    j = record()
    if action == 'boot-ready':
        # A manual recovery may already own fd9 and start a service whose
        # previous boot dependency failed. The file gate can pass without
        # taking the lock once the on-disk pair is coherent.
        sys.exit(0 if j is None or j['phase'] in (*COHERENT_PHASES, 'start_intent') else 1)
    if action == 'gate':
        gate(j, sys.argv[2])
        return
    if action == 'close-retained':
        close_retained(j)
        return
    if action == 'worker':
        if not re.fullmatch(r'[a-f0-9]{40}', sys.argv[2]):
            raise problem(
                ValueError,
                'Expected pinned Update SHA',
                'Ожидается точный SHA коммита для обновления',
            )
        if j:
            raise problem(
                RuntimeError,
                'Recover the pending Update before starting another',
                'Завершите восстановление предыдущего обновления перед запуском нового',
            )
        try:
            apply_update(sys.argv[2])
        except Exception as error:
            ui.failed(error)
            error.update_reported = True
            try:
                j = record()
                if j and j['phase'] not in ('verified', 'committed'):
                    rollback(j)
                    finish_old(j)
            except Exception as recovery_error:
                if JOURNAL.exists():
                    ui.rollback_unverified(recovery_error, WORK, JOURNAL)
                    recovery_error.update_reported = True
                raise
            raise
        finally:
            if not JOURNAL.exists() and not (SYSTEM / BOOT).exists():
                clean_source()
    elif j:
        try:
            recover(j, offline=action == 'boot')
        except Exception as error:
            if j['phase'] not in ('verified', 'committed') and JOURNAL.exists():
                ui.rollback_unverified(error, WORK, JOURNAL)
                error.update_reported = True
            raise


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        if not getattr(error, 'update_reported', False):
            ui.failed(error)
        sys.exit(1)
