"""Exercise the Bash utility on private fixtures, with host services mocked.

Only filesystem roots are relocated in a temporary copy of the source. tar/gzip,
SQLite and (when NGINX_BIN is set) nginx are real; no installer is executed.
"""
import copy
import hashlib
import io
import json
import os
import pwd
from pathlib import Path
import re
import shutil
import signal
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import unittest
from configobj import ConfigObj
from certificate_fixtures import certificates

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "assets/backup/x-ui-backup.sh").read_text()
INSTALLER = (ROOT / "x-ui-latest.sh").read_text()
CRON = ('@monthly certbot renew --non-interactive --pre-hook "systemctl stop nginx" '
        '--post-hook "systemctl start nginx" > /dev/null 2>&1')
PARAMS = [
    "net.core.default_qdisc=fq", "net.ipv4.tcp_congestion_control=bbr", "fs.file-max=2097152",
    "net.ipv4.tcp_timestamps=1", "net.ipv4.tcp_sack=1", "net.ipv4.tcp_window_scaling=1",
    "net.core.rmem_max=16777216", "net.core.wmem_max=16777216",
    "net.ipv4.tcp_rmem=4096 87380 16777216", "net.ipv4.tcp_wmem=4096 65536 16777216",
]


# User-facing refusal texts, Russian first and English second. Kept in one place for the helper and menu tests.
TWPM_RESTORE_RU = ('На сервере найден Telegram Web Proxy Manager (TWPM). Восстановление заменяет настройки nginx, и его работа нарушилась бы. '
                   'Удалите его вручную: в главном меню 3X-UI откройте Telegram Web Proxy Manager, выберите «Удалить Telegram-прокси» '
                   'и на вопрос про сертификат ответьте y (удалить). Затем повторите восстановление. После восстановления переустановите TWPM. '
                   'После новой установки TWPM ссылка подключения изменится. На данный момент на сервере ничего не изменено.')
TWPM_RESTORE_EN = ('Telegram Web Proxy Manager (TWPM) was found on this server. Restore replaces the nginx configuration and would break it. '
                   'Remove it manually: in the 3X-UI main menu open Telegram Web Proxy Manager, choose "Uninstall Telegram proxy" and answer y '
                   'when asked whether to delete the certificate. Then run Restore again. After Restore, install TWPM again. '
                   'The connection link will change after TWPM is installed again. Nothing has been changed on the server so far.')
TWPM_BACKUP_RU = ('Telegram Web Proxy Manager (TWPM) подключён по старой схеме (старая версия), Backup с ней не поддерживается. '
                  'Удалите его (в главном меню 3X-UI откройте Telegram Web Proxy Manager, «Удалить Telegram-прокси», на вопрос про сертификат ответьте y), '
                  'затем установите TWPM заново и повторите Backup. Если это сообщение появится снова, оставьте TWPM удалённым: Backup работает только без него. '
                  'Ссылка подключения после новой установки изменится. На данный момент на сервере ничего не изменено.')
TWPM_BACKUP_EN = ('Telegram Web Proxy Manager (TWPM) is connected using an old layout (old version) that Backup does not support. '
                  'Remove it (3X-UI main menu, Telegram Web Proxy Manager, "Uninstall Telegram proxy", answer y to the certificate question), '
                  'then install TWPM again and repeat Backup. If this message appears again, leave TWPM uninstalled: Backup works only without it. '
                  'The connection link will change after TWPM is installed again. Nothing has been changed on the server so far.')
TWPM_OLD_ARCHIVE_RU = ('Архив создан, когда на сервере был Telegram Web Proxy Manager (TWPM), подключённый по старой схеме (старая версия). '
                       'Такой архив не восстанавливается. На исходном сервере удалите TWPM: в главном меню 3X-UI откройте Telegram Web Proxy Manager, '
                       'выберите «Удалить Telegram-прокси» и на вопрос про сертификат ответьте y. Затем сделайте на нём новый Backup '
                       'и восстановите этот новый архив. После этого TWPM можно установить заново, ссылка подключения изменится. '
                       'Восстановление не выполнялось, данные на сервере не изменены.')
TWPM_OLD_ARCHIVE_EN = ('This archive was created while Telegram Web Proxy Manager (TWPM) was connected using an old layout (old version). '
                       'Such an archive cannot be restored. On the original server remove TWPM: in the 3X-UI main menu open Telegram Web Proxy Manager, '
                       'choose "Uninstall Telegram proxy" and answer y when asked whether to delete the certificate. '
                       'Then create a new Backup there and restore that new archive. After that you can install TWPM again; '
                       'the connection link will change. Nothing was restored and the server data was not changed.')
RULE = '=' * 60
def wrapped(text):
    # The frame width: whole words, 60 characters per line.
    return textwrap.fill(text, 60, break_long_words=False, break_on_hyphens=False)
def flat(text):
    return ' '.join(text.split())
# The refusal block without colours (stderr is not a terminal): red [FAIL] label, Russian, an empty line, English.
# Without python3 (before Restore installs it) the text is not wrapped.
def refusal(russian, english, wrap=True):
    if wrap:
        russian, english = wrapped(russian), wrapped(english)
    return f'\n{RULE}\n  [FAIL]\n{RULE}\n{russian}\n\n{english}\n{RULE}\n'
REFUSE_RESTORE = refusal(TWPM_RESTORE_RU, TWPM_RESTORE_EN)
REFUSE_RESTORE_NO_PYTHON = refusal(TWPM_RESTORE_RU, TWPM_RESTORE_EN, wrap=False)
REFUSE_BACKUP = refusal(TWPM_BACKUP_RU, TWPM_BACKUP_EN)
REFUSE_OLD_ARCHIVE = refusal(TWPM_OLD_ARCHIVE_RU, TWPM_OLD_ARCHIVE_EN)

def relocated(source, root):
    # Apply a single pass so replacements cannot recursively match themselves.
    return re.sub(r"/(?:proc|opt|etc|root|var|usr/local|usr/bin/x-ui|dev/shm)(?=[/\s\"';,)}]|$)",
                  lambda m: str(root) + m[0], source)


def function(name):
    matches = re.findall(r"^" + re.escape(name) + r"\(\)\s*\{.*?^\}", INSTALLER, re.M | re.S)
    if len(matches) != 1:
        raise AssertionError(f"Expected one {name} function")
    body = matches[0]
    return (function('ui_text') + '\n' if name != 'ui_text' and 'ui_text ' in body else '') + body


# These stubs model outcomes/record calls, not production systemd or firewall.
MOCK = r'''#!/usr/bin/env python3
import json, os, pathlib, sys
name = pathlib.Path(sys.argv[0]).name
args = sys.argv[1:]
root = pathlib.Path(os.environ['FIXTURE_ROOT'])
with open(root / 'commands', 'a') as log:
    log.write(json.dumps([name, *args]) + '\n')
def fault():
    if os.environ.get('FAIL_ONCE'):
        (root/'fault-used').touch()
if os.environ.get('FAIL_ONCE') and (root/'fault-used').exists():
    for key in ('FAIL_NGINX','FAIL_HEALTH_SERVICE','CORRUPT_RUNNING_DB','MISSING_SOCKET','FAIL_SYSCTL',
                'FAIL_CERTBOT_ENABLE','FAIL_CRON_WRITE','BREAK_FINAL_RENEWAL'):
        os.environ.pop(key, None)
installed_path = root / 'installed-packages'
installed = set(installed_path.read_text().split()) if installed_path.exists() else set()
if name in ('python3', 'gzip', 'tar') and name in os.environ.get('MISSING_PACKAGES', '').split() and name not in installed:
    sys.exit(127)
if name == 'systemctl':
    path = root / 'services.json'
    services = json.loads(path.read_text())
    command, service = args[0], args[-1]
    enabled_path = root / 'enabled.json'
    enabled = json.loads(enabled_path.read_text()) if enabled_path.exists() else {}
    if command == 'enable':
        if service == 'certbot.timer' and os.environ.get('FAIL_CERTBOT_ENABLE'):
            fault(); sys.exit(1)
        enabled[service] = True
        enabled_path.write_text(json.dumps(enabled))
        if '--now' in args:
            services[service] = 'active'
            path.write_text(json.dumps(services))
        if service == 'certbot.timer' and '--now' in args:
            broken = os.environ.get('BREAK_FINAL_RENEWAL')
            if broken:
                fault()
                with open(root/'commands','a') as log: log.write(json.dumps(['fault','renewal',broken])+'\n')
            if broken == 'active':
                services[service] = 'inactive'
                path.write_text(json.dumps(services))
            elif broken == 'enabled':
                enabled[service] = False
                enabled_path.write_text(json.dumps(enabled))
            elif broken == 'hook':
                (root / 'etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx').unlink(missing_ok=True)
            elif broken == 'authenticator':
                conf = root / 'etc/letsencrypt/renewal/example.com.conf'
                conf.write_text(conf.read_text().replace('authenticator = webroot', 'authenticator = standalone'))
            elif broken == 'legacy':
                with open(root / 'crontab', 'a') as out:
                    out.write('@monthly certbot renew --non-interactive --pre-hook "systemctl stop nginx" --post-hook "systemctl start nginx" > /dev/null 2>&1\n')
    if command == 'is-enabled':
        if '--quiet' not in args: print('enabled' if enabled.get(service) else 'disabled')
        sys.exit(0 if enabled.get(service) else 1)
    if command == 'is-active':
        state = services.get(service, 'inactive')
        active = state == 'active'
        if '--quiet' in args and os.environ.get('FAIL_HEALTH_SERVICE') == service:
            fault(); active = False
            if os.environ.get('CONCURRENT_ACME'):
                (root/'var/www/acme/.well-known/independent-file').write_text('keep independent data')
            if os.environ.get('CONCURRENT_CRON'):
                with open(root/'crontab','a') as out: out.write('@daily administrator-change\n')
        if '--quiet' not in args:
            print(state)
        sys.exit(0 if active else 3)
    loaded = root/'loaded-override'
    if command == 'start' and service == 'AdGuardHome' and loaded.exists():
        (root/'overridden-command-started').touch()
    if service == 'AdGuardHome' and command in ('start', 'show'):
        unit = root / 'etc/systemd/system/AdGuardHome.service'
        workdir = next((line.partition('=')[2] for line in unit.read_text().splitlines()
                        if line.startswith('WorkingDirectory=')), '') if unit.exists() else ''
        if command == 'start':
            if workdir.startswith('/') and not pathlib.Path(workdir).is_dir():
                sys.exit(1)
        elif 'WorkingDirectory' in args:
            print(os.environ.get('SHOW_WORKDIR', workdir))
            sys.exit(int(os.environ.get('SHOW_WORKDIR_STATUS', '0')))
        elif 'ExecStart' in args:
            argv = (loaded.read_text() if loaded.exists() else unit.read_text().split('ExecStart=')[-1]).strip().splitlines()[0]
            print('ExecStart={ path='+argv.split()[0]+' ; argv[]='+argv+' ; ignore_errors=no ; status=0 }')
            print('NeedDaemonReload=no')
        else:
            print(str(unit) if 'FragmentPath' in ' '.join(args) else '12345')
    if command == 'show' and service == 'x-ui':
        print('54321')
    if command == 'disable':
        enabled[service] = False; enabled_path.write_text(json.dumps(enabled))
        if '--now' in args:
            services[service] = 'inactive'
            path.write_text(json.dumps(services))
    if command == 'cat':
        if service == 'AdGuardHome' and (root / 'etc/systemd/system/AdGuardHome.service').exists():
            print((root / 'etc/systemd/system/AdGuardHome.service').read_text())
            for drop in sorted((root/'etc/systemd/system/AdGuardHome.service.d').glob('*.conf')):
                print(drop.read_text())
        sys.exit(0 if (root / ('etc/systemd/system/' + service + '.service')).exists() or service == 'nginx' else 1)
    if command in ('start', 'stop'):
        if command == 'start' and service == 'x-ui' and (os.environ.get('FAIL_XUI_START') or
            (os.environ.get('FAIL_INCOMING_XUI') and (root/'var/www/html/recovery-marker').read_text() == 'incoming')):
            sys.exit(1)
        if service == 'certbot.timer' and os.environ.get('FAIL_TIMER_OPERATION') == command:
            sys.exit(1)
        services[service] = 'active' if command == 'start' else 'inactive'
        path.write_text(json.dumps(services))
        if command == 'start' and service == 'x-ui':
            sock = root / 'dev/shm/uds2023.sock'
            sock.parent.mkdir(parents=True, exist_ok=True)
            sock.unlink(missing_ok=True)
            if os.environ.get('MISSING_SOCKET'):
                fault()
                with open(root/'commands','a') as log: log.write(json.dumps(['fault','missing-socket'])+'\n')
            if not os.environ.get('MISSING_SOCKET'):
                import socket
                s = socket.socket(socket.AF_UNIX)
                s.bind(str(sock))
                s.close()
            if os.environ.get('CORRUPT_RUNNING_DB'):
                fault()
                with open(root/'commands','a') as log: log.write(json.dumps(['fault','running-db'])+'\n')
                (root / 'etc/x-ui/x-ui.db').write_bytes(b'corrupt')
elif name == 'ss':
    if '-ltnp' in args:
        if os.environ.get('PANEL_LISTENER') == 'delayed':
            probes = sum(json.loads(line)[:3] == ['ss', '-H', '-ltnp']
                         for line in (root/'commands').read_text().splitlines())
            if probes <= 10:
                sys.exit(0)
        if os.environ.get('PANEL_LISTENER') != 'missing':
            address = '0.0.0.0' if os.environ.get('PANEL_LISTENER') == 'public' else '127.0.0.1'
            pid = 99999 if os.environ.get('PANEL_LISTENER') == 'foreign' else 54321
            print(f'LISTEN 0 128 {address}:10002 0.0.0.0:* users:(("x-ui",pid={pid},fd=1))')
        sys.exit(0)
    services = json.loads((root/'services.json').read_text())
    if services.get('x-ui') == 'active':
        broken = os.environ.get('DEAD_XRAY') or (os.environ.get('FAIL_INCOMING_XRAY') and
                    (root/'var/www/html/recovery-marker').read_text() == 'incoming')
        if not broken:
            if '-lxnp' in args:
                if not os.environ.get('MISSING_SOCKET') and (not os.environ.get('FAIL_ONCE') or (root/'dev/shm/uds2023.sock').exists()):
                    print(f'u_str LISTEN 0 128 {root}/dev/shm/uds2023.sock 0 users:(("xray",pid=43210,fd=1))')
            else:
                print('tcp LISTEN 0 128 127.0.0.1:8443 0.0.0.0:* users:(("xray",pid=43210,fd=2))')
                print('udp UNCONN 0 128 *:443 *:* users:(("xray",pid=43210,fd=3))')
    if (root / 'opt/AdGuardHome/managed.json').exists() and '-lxnp' not in args:
        m=json.loads((root / 'opt/AdGuardHome/managed.json').read_text())
        listeners = [('tcp', 'web_port'), ('udp', 'dns_port')]
        if (root / 'etc/nginx/stream-dot.d/adguard-dot.conf').is_file():
            listeners.append(('tcp', 'dns_port'))
        for protocol, key in listeners:
            print(f'{protocol} LISTEN 0 128 127.0.0.1:{m[key]} 0.0.0.0:* users:(("AdGuardHome",pid=12345,fd=5))')
elif name == 'crontab':
    path = root / 'crontab'
    if args == ['-l']:
        if not path.exists():
            print('no crontab for root', file=sys.stderr)
            sys.exit(1)
        print(path.read_text(), end='')
    elif args == ['-']:
        if os.environ.get('FAIL_CRON_WRITE') or (os.environ.get('FAIL_CRON_RECOVERY') and (root/'fault-used').exists()):
            fault(); sys.exit(1)
        path.write_text(sys.stdin.read())
    else:
        sys.exit(2)
elif name == 'ip':
    if os.environ.get('NO_IP'):
        sys.exit(1)
    print('8.8.8.8 via 192.0.2.1 src ' + os.environ.get('TEST_IPV4', '192.0.2.10'))
elif name == 'curl':
    if os.environ.get('FAIL_ACME'):
        sys.exit(1)
    url = args[-1]
    if '/dns-query?' in url:
        if os.environ.get('FAIL_AGH_HEALTH'): sys.exit(1)
        pathlib.Path(args[args.index('-D') + 1]).write_text('Content-Type: application/dns-message\r\n')
        pathlib.Path(args[args.index('-o') + 1]).write_bytes(bytes.fromhex('000080000001000100000000'))
        print('200', end=''); sys.exit(0)
    if '/login.html' in url:
        print('<html><script src="login.fixture.js"></script></html>'); sys.exit(0)
    if url == 'https://vision.example.com/' and os.environ.get('FAIL_VISION_TLS'):
        print('curl: (35) TLS unexpected eof while reading',file=sys.stderr); sys.exit(35)
    if url == 'https://vision.example.com/':
        print('vision cover'); sys.exit(0)
    if url.startswith('http://127.0.0.1/'):
        if '/.well-known/acme-challenge/' in url:
            print((root / 'var/www/acme/.well-known/acme-challenge' / url.rsplit('/', 1)[1]).read_text(), end='')
        else:
            host = next(a[6:] for a in args if a.startswith('Host: '))
            print('301 https://' + host + '/', end='')
    else:
        sys.exit(1)
elif name == 'dpkg-query':
    if args[-1] in os.environ.get('MISSING_PACKAGES', '').split() and args[-1] not in installed:
        sys.exit(1)
    print('install ok installed', end='')
elif name == 'apt-get':
    if os.environ.get('FAIL_APT') and (os.environ['FAIL_APT'] != 'install' or args[0] == 'install'):
        print('E: Unable to locate package fixture-failure', file=sys.stderr); sys.exit(1)
    counter = root / 'apt-lock-count'
    held = int(counter.read_text()) if counter.exists() else 0
    if held < int(os.environ.get('APT_LOCK_FAILURES', '0')):
        counter.write_text(str(held + 1))
        # A localized apt does not print the English text the wrapper searches for.
        # The English lines are the real LC_ALL=C text of apt: "update" holds the lists lock, "install" the dpkg frontend lock.
        if os.environ.get('LC_ALL') != 'C':
            print('E: Sperre /var/lib/dpkg/lock-frontend konnte nicht angefordert werden', file=sys.stderr)
        elif args[0] == 'update':
            print('E: Could not get lock /var/lib/apt/lists/lock. It is held by process 28214 (python3)\n'
                  'E: Unable to lock directory /var/lib/apt/lists/', file=sys.stderr)
        else:
            print('E: Could not get lock /var/lib/dpkg/lock-frontend. It is held by process 1 (apt)\n'
                  'E: Unable to acquire the dpkg frontend lock (/var/lib/dpkg/lock-frontend), is another process using it?', file=sys.stderr)
        sys.exit(100)
    if args[0] == 'install':
        words = iter(args[1:])
        for arg in words:
            if arg == '-o': next(words, None)
            elif not arg.startswith('-'): installed.add(arg)
        installed_path.write_text('\n'.join(sorted(installed)))
        print('Setting up fixture-package (1.0) ...')
elif name in ('python3', 'gzip'):
    if name == 'python3' and args == ['-c', 'import configobj, cryptography'] and os.environ.get('FAIL_PYTHON_IMPORT'):
        sys.exit(1)
    os.execv(os.environ['REAL_' + name.upper()], [os.environ['REAL_' + name.upper()], *args])
elif name == 'ufw':
    if args == ['status']:
        print('Status: ' + os.environ.get('UFW_STATE', 'inactive'))
    elif args == ['show', 'added']:
        if os.environ.get('REINSTALL_FIXTURE_RULES'):
            rules = (root/'etc/ufw/user.rules').read_text().splitlines()
            print('\n'.join('ufw '+rule for rule in rules if rule.startswith(('allow ','deny ','reject ','limit '))))
        else:
            print(os.environ.get('UFW_ADDED', ''))
    elif args[:1] == ['allow'] and os.environ.get('SCOPED_EFFECTS'):
        for name in ('user.rules','user6.rules'):
            with open(root/'etc/ufw'/name,'a') as out: out.write('allow '+args[1]+(" comment '"+args[3]+"'" if len(args)>2 else "")+'\n')
    elif args[:2] == ['delete', 'allow'] and os.environ.get('REINSTALL_FIXTURE_RULES'):
        for name in ('user.rules', 'user6.rules'):
            path = root/'etc/ufw'/name
            if path.exists():
                rules = path.read_text().splitlines(keepends=True)
                path.write_text(''.join(rule for rule in rules if rule.split()[:2] != ['allow',args[2]]))
    elif args == ['reload'] and os.environ.get('FAIL_UFW_RECOVERY'):
        sys.exit(1)
elif name == 'nginx':
    if os.environ.get('FAIL_NGINX'):
        fault(); sys.exit(1)
    if os.environ.get('NGINX_BIN') and '-c' in args:
        os.execv(os.environ['NGINX_BIN'], [os.environ['NGINX_BIN'], *args])
    if os.environ.get('NGINX_BIN'):
        os.execv(os.environ['NGINX_BIN'], [os.environ['NGINX_BIN'], *args, '-p', str(root) + '/',
                                 '-c', str(root / 'etc/nginx/nginx.conf')])
elif name == 'cp':
    if os.environ.get('FAIL_AGH_COPY') and any(a == str(root / 'opt/AdGuardHome') for a in args):
        sys.exit(1)
    if os.environ.get('FAIL_COPY') and any(a == str(root / 'usr/local/x-ui') for a in args):
        sys.exit(1)
    os.execv(os.environ['REAL_CP'], [os.environ['REAL_CP'], *args])
elif name == 'truncate':
    if os.environ.get('FAIL_TRUNCATE_AFTER_FAULT') and (root/'fault-used').exists():
        sys.exit(1)
    os.execv(os.environ['REAL_TRUNCATE'], [os.environ['REAL_TRUNCATE'], *args])
elif name == 'install':
    # Non-root runs keep real copy/mode semantics while skipping root chown.
    filtered = []
    while args:
        arg = args.pop(0)
        if arg in ('-o', '-g'):
            args.pop(0)
        else:
            filtered.append(arg)
    os.execv(os.environ['REAL_INSTALL'], [os.environ['REAL_INSTALL'], *filtered])
elif name == 'tar':
    import subprocess
    result = subprocess.call([os.environ['REAL_TAR'], *args])
    if not result and args[0] == '-czf' and os.environ.get('CORRUPT_ARCHIVE'):
        pathlib.Path(args[1]).write_bytes(b'bad archive')
    sys.exit(result)
elif name == 'id':
    sys.exit(1 if os.environ.get('MTR_ABSENT') else 0)
elif name == 'sysctl':
    state=root/'runtime-sysctl.json'
    values=json.loads(state.read_text()) if state.exists() else {}
    if args[0] == '-n':
        if args[1] == os.environ.get('UNSUPPORTED_KEY'): sys.exit(1)
        print(values.get(args[1],'1'))
    elif args[:2] == ['-q', '-w']:
        key, value = args[2].split('=', 1)
        if key == os.environ.get('FAIL_SYSCTL'): fault(); sys.exit(1)
        if key == 'net.netfilter.nf_conntrack_max':
            if os.environ.get('FAIL_CONNTRACK_WRITE'): sys.exit(1)
            (root/'proc/sys/net/netfilter/nf_conntrack_max').write_text(value + '\n')
        else:
            if os.environ.get('FAIL_SYSCTL_RECOVERY'): sys.exit(1)
            values[key] = value
            state.write_text(json.dumps(values))
    sys.exit(0)
elif name == 'setcap':
    sys.exit(1 if pathlib.Path(args[-1]).name in os.environ.get('FAIL_SETCAP', '').split() else 0)
# useradd and non-root chown only record calls; no host mutation.
'''


class PersonalBackup(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="personal-backup-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "host"
        self.root.mkdir()
        self.bin = Path(self.temp.name) / "mock-bin"
        self.bin.mkdir()
        commands = ['systemctl', 'crontab', 'ip', 'curl', 'dpkg-query', 'apt-get',
                    'ufw', 'nginx', 'ss', 'cp', 'truncate', 'tar', 'python3', 'id', 'useradd', 'setcap', 'modprobe', 'sysctl', 'mtr', 'mtr-packet']
        if os.geteuid() != 0:
            commands += ['chown', 'install']
        for name in commands:
            path = self.bin / name
            # Only the stdlib mock skips site initialization; exec'd real Python
            # keeps its normal dependencies and all fault/call recording stays.
            path.write_text(MOCK.replace('#!/usr/bin/env python3', '#!' + sys.executable + ' -S', 1))
            path.chmod(0o755)
        sqlite = os.environ.get('SQLITE3_BIN') or shutil.which('sqlite3')
        if not sqlite:
            self.fail('sqlite3 CLI is required (CI installs it; local runs may set SQLITE3_BIN).')
        (self.bin / 'sqlite3').symlink_to(sqlite)
        self.script = Path(self.temp.name) / 'backup.sh'
        script=relocated(SOURCE, self.root)
        lock=re.search(r'^acquire_stack_lock\(\) \{.*?^\}',script,re.M|re.S)[0]
        script=script.replace(lock,lock.replace(str(self.root)+'/proc','/proc').replace('/run/3x-ui-auto-nginx',str(self.root)+'/run/3x-ui-auto-nginx'))
        (self.root/'run').mkdir()
        self.script.write_text(script)
        self.env = {**os.environ, 'PATH': str(self.bin) + ':' + os.environ['PATH'],
                    'FIXTURE_ROOT': str(self.root), 'REAL_CP': shutil.which('cp'),
                    'REAL_PYTHON3': sys.executable,
                    'REAL_TRUNCATE': shutil.which('truncate'), 'REAL_INSTALL': shutil.which('install'), 'REAL_TAR': shutil.which('tar')}
        self.write('/etc/os-release', Path('/etc/os-release').read_text())
        self.write('/etc/nginx/nginx.conf', f'pid {self.root}/nginx.pid;\nerror_log stderr;\nevents {{}}\nhttp {{}}\n')
        for path in ('/usr/local/x-ui/bin', '/etc/letsencrypt/live/example.com',
                     '/root/cert/example.com', '/var/www/html', '/var/www/subpage',
                     '/etc/nginx/stream-sni.d', '/etc/nginx/stream-upstreams.d'):
            self.path(path).mkdir(parents=True)
        db = self.path('/etc/x-ui/x-ui.db')
        db.parent.mkdir(parents=True)
        with sqlite3.connect(db) as conn:
            conn.execute('CREATE TABLE settings (key TEXT, value TEXT)')
            conn.execute('INSERT INTO settings VALUES (?, ?)',
                         ('webCertFile', str(self.path('/root/cert/example.com/fullchain.pem'))))
            conn.executemany('INSERT INTO settings VALUES (?,?)', [
                ('webListen','127.0.0.1'), ('webPort','10002'), ('webBasePath','/panel/'),
                ('webKeyFile',str(self.path('/root/cert/example.com/privkey.pem'))),
                ('subListen','127.0.0.1'), ('subPort','10003'), ('subPath','/subscription/'),
                ('subJsonEnable','true'), ('subJsonPath','/jsonsub/'),
                ('subJsonURI','https://example.com/jsonsub/'),
                ('subCertFile',str(self.path('/root/cert/example.com/fullchain.pem'))),
                ('subKeyFile',str(self.path('/root/cert/example.com/privkey.pem')))])
            conn.execute('CREATE TABLE clients (uuid TEXT)')
            conn.execute("INSERT INTO clients VALUES ('fixture-secret-not-for-output')")
            # Real installer-derived managed transport/Host state, as restored on a v1.6 host.
            from test_personal_xhttp import seed, legacy_hysteria_source
            inbounds, hosts = seed(source=legacy_hysteria_source(),domain='example.com', reality_domain='reality.example.com')
            for table, records in (('inbounds', list(inbounds.values())), ('hosts', hosts)):
                keys = list(records[0])
                conn.execute('CREATE TABLE '+table+' ('+','.join(keys)+')')
                for row in records:
                    conn.execute('INSERT INTO '+table+' VALUES ('+','.join('?' for _ in keys)+')',
                                 [relocated(value, self.root) if isinstance(value,str) else value
                                  for value in row.values()])
        self.write('/usr/local/x-ui/x-ui', '#!/bin/sh\necho 3.9.0\n', 0o755)
        self.path('/proc/54321').mkdir(parents=True)
        self.path('/proc/54321/exe').symlink_to(self.path('/usr/local/x-ui/x-ui'))
        self.write('/usr/local/x-ui/bin/xray-linux-amd64', '#!/bin/sh\necho Xray 26.9.30\n', 0o755)
        self.write('/usr/bin/x-ui', '#!/bin/sh\necho 3.9.0\n', 0o755)
        self.write('/usr/local/lib/3x-ui-pro/mtr-backend.py', '# backend\n', 0o755)
        self.write('/etc/systemd/system/x-ui.service', '[Service]\nExecStart=/usr/local/x-ui/x-ui\n')
        self.write('/etc/systemd/system/mtr-backend.service', '[Service]\nNoNewPrivileges=yes\n')
        for name in ('fullchain.pem', 'privkey.pem'):
            self.write('/etc/letsencrypt/live/example.com/' + name, 'fixture-cert\n', 0o600)
            self.path('/root/cert/example.com/' + name).symlink_to(self.path('/etc/letsencrypt/live/example.com/' + name))
        certificates(self.root)
        locations = ('/subscription/', '= /subscription', '~ ^/subscription/(?<clash_sub_id>[^/]+)$',
                     '/assets', '/assets/', '/jsonsub', '/jsonsub/')
        includes = '\n'.join('location ' + name + ' { proxy_pass https://127.0.0.1:10003; }' for name in locations)
        self.write('/etc/nginx/snippets/includes.conf', includes + '\n')
        from test_personal_xhttp import render
        self.write('/etc/nginx/sites-available/reality.example.com', relocated(
            render('cat > "/etc/nginx/sites-available/${reality_domain}"',
                   domain='example.com', reality_domain='reality.example.com'), self.root))
        self.write('/etc/nginx/nginx.conf', f'pid {self.root}/nginx.pid;\nerror_log stderr;\nevents {{}}\nhttp {{ server {{ listen 127.0.0.1:10080; include {self.root}/etc/nginx/snippets/includes.conf; location /panel/ {{ proxy_pass https://127.0.0.1:10002; }} }} }}\n')
        self.write('/var/www/html/index.html', '192.0.2.10 unchanged')
        self.write('/var/www/subpage/clash.yaml', '192.0.2.10 unchanged')
        self.write('/var/www/diagnostics/index.html',
                   '<span id="server-ip">192.0.2.10</span><code id="server-ip-step">192.0.2.10</code>'
                   '<a href="https://192.0.2.10/">unchanged</a>')
        for name in ('speedtest.js', 'speedtest_worker.js'):
            self.write('/var/www/diagnostics/' + name, 'fixture-js')
        for name, size in (('test-1g.bin', 1024**3), ('test-512m.bin', 512*1024**2)):
            path = self.path('/var/www/diagnostics/testfiles/' + name)
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'wb') as f:
                f.truncate(size)
        self.write('/etc/sysctl.d/99-3x-ui-pro.conf', '\n'.join(PARAMS) + '\n')
        self.write('/etc/sysctl.d/99-proms-network.conf', 'bootstrap preserved\n')
        self.write('/etc/sysctl.conf', 'legacy sysctl preserved\n')
        self.write('/etc/ssh/sshd_config', 'bootstrap preserved\n')
        self.write('/etc/ufw/user.rules', 'SSH preserved\n')
        self.write('/etc/cron.d/unrelated', 'unrelated preserved\n')
        (self.root / 'crontab').write_text('@hourly /opt/unrelated\n')
        (self.root / 'services.json').write_text(json.dumps({'x-ui': 'active', 'nginx': 'active', 'mtr-backend': 'active',
                                                          'certbot.timer': 'active', 'certbot.service': 'inactive'}))
        (self.root / 'enabled.json').write_text(json.dumps({name: True for name in
                                                          ('x-ui','nginx','mtr-backend','certbot.timer')}))

    def test_mock_exec_preserves_real_python_dependencies_and_exit_status(self):
        code=f'import sys,configobj; assert sys.executable=={sys.executable!r}; raise SystemExit(17)'
        result=subprocess.run([str(self.bin/'python3'),'-c',code],env=self.env,
                              text=True,capture_output=True,timeout=10)
        self.assertEqual(result.returncode,17,result.stderr)
        self.assertIn(['python3','-c',code],self.commands())

    def path(self, absolute):
        return self.root / absolute.lstrip('/')

    def write(self, path, contents, mode=0o644):
        path = self.path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents)
        path.chmod(mode)

    def run_tool(self, *args, merge_output=False, cwd=None, **env):
        # Sourcing allows a root-check stub for unprivileged fixture execution.
        result = subprocess.run(['bash', '-c', 'source "$1"; shift; require_root() { :; }; '+('acquire_stack_lock() { :; }; ' if os.geteuid()!=0 else '')+'main "$@"',
                                 'fixture', str(self.script), *map(str, args)],
                                cwd=cwd, env={**self.env, **env}, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT if merge_output else subprocess.PIPE)
        self.assertNotIn('fixture-secret-not-for-output', result.stdout + (result.stderr or ''))
        return result

    def commands(self):
        path = self.root / 'commands'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def backup(self, **env):
        result = self.run_tool('backup', **env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Backup completed successfully.', result.stdout)
        return next(self.path('/var/backups/x-ui').glob('*.tar.gz'))

    def member(self, path):
        return 'files/' + str(self.path(path)).lstrip('/')

    def seed_cover_rate(self, *, vision=False):
        from test_personal_xhttp import ACME, cover_rate_snippets, render

        nginx = self.path('/etc/nginx/nginx.conf')
        cover_rate_snippets(nginx.parent)
        acme = relocated(render(ACME, domain='example.com', reality_domain='reality.example.com',
                                ipv6_listen=''), self.root)
        self.write('/etc/nginx/sites-available/80.conf', acme)
        includes = ['sites-available/80.conf']
        if vision:
            from test_integrated_features import helper

            renderer = helper('vision')
            domain = 'vision.example.com'
            self.write('/etc/nginx/sites-available/vision.conf', relocated(
                renderer.fallback_config(domain, 12001, '/var/www/html/cover-vision', rate_limit=True), self.root))
            self.write('/etc/nginx/sites-available/vision-acme.conf', relocated(
                renderer.acme_config(domain, ipv6=False), self.root))
            includes.extend(('sites-enabled/vision.conf', 'sites-available/vision-acme.conf'))
        directives=''.join(f'include {name};\n' for name in includes)
        nginx.write_text(nginx.read_text().replace('http {','http {\n'+directives,1))

    def seed_telemt(self, includes=False, layout='legacy', modern=False, manifest=False, site_port=18081):
        from telemt_fixtures import VHOSTS, ACME, HOOK
        from test_personal_xhttp import render, legacy_hysteria_source
        stream = render('cat > /etc/nginx/stream-enabled/stream.conf',source=INSTALLER if modern else legacy_hysteria_source(),
                        domain='example.com', reality_domain='reality.example.com')
        row = '    telegram.example.com twm_frontend; # telemt-web-manager\n'
        upstream = '\n# telemt-web-manager\nupstream twm_frontend { server 127.0.0.1:7444; }\n'
        close = stream.index('}')
        if includes:
            if 'include /etc/nginx/stream-sni.d/*.conf;' not in stream:
                stream = (stream[:close] + '    include /etc/nginx/stream-sni.d/*.conf;\n' + stream[close:close+1]
                          + '\ninclude /etc/nginx/stream-upstreams.d/*.conf;\n' + stream[close+1:])
            self.write('/etc/nginx/stream-sni.d/telemt-web-manager.conf', row)
            self.write('/etc/nginx/stream-upstreams.d/telemt-web-manager.conf', upstream)
        else:
            stream = stream[:close] + row + stream[close:close+1] + upstream + stream[close+1:]
        self.write('/etc/nginx/stream-enabled/stream.conf', relocated(stream, self.root))
        nginx = self.path('/etc/nginx/nginx.conf')
        nginx.write_text('load_module /usr/lib/nginx/modules/ngx_stream_module.so;\n' +
            nginx.read_text().replace('http {', 'http { include '+str(self.path('/etc/nginx/conf.d/*.conf'))+';') +
            '\nstream { include '+str(self.path('/etc/nginx/stream-enabled/*.conf'))+'; }\n')
        vhost = VHOSTS[layout]
        if layout == 'site':
            vhost = vhost.replace('    listen 127.0.0.1:18081;', f'    listen 127.0.0.1:{site_port};')
        self.write('/etc/nginx/conf.d/telemt-web-manager.conf', relocated(vhost, self.root))
        self.write('/etc/nginx/conf.d/telemt-web-manager-acme.conf', relocated(ACME, self.root))
        self.write('/etc/letsencrypt/renewal-hooks/deploy/telemt-web-manager', HOOK, 0o755)
        # Real key/certificate and ordinary Certbot versioned archive/link layout.
        certificates(self.root, extra=('telegram.example.com',))
        live = self.path('/etc/letsencrypt/live/telegram.example.com')
        archive = self.path('/etc/letsencrypt/archive/telegram.example.com')
        archive.mkdir(parents=True)
        for stem in ('cert', 'chain', 'fullchain', 'privkey'):
            data = (live/('privkey.pem' if stem == 'privkey' else 'fullchain.pem')).read_bytes()
            (archive/(stem+'1.pem')).write_bytes(data)
        for path in live.iterdir(): path.unlink()
        for stem in ('cert', 'chain', 'fullchain', 'privkey'):
            (live/(stem+'.pem')).symlink_to('../../archive/telegram.example.com/'+stem+'1.pem')
        cfg = ConfigObj(str(self.path('/etc/letsencrypt/renewal/telegram.example.com.conf')))
        for stem in ('cert','chain','fullchain','privkey'): cfg[stem] = str(live/(stem+'.pem'))
        cfg['archive_dir'] = str(archive)
        cfg['renewalparams']['webroot_path'] = [str(self.path('/var/lib/telemt-web-manager-acme'))]
        cfg['renewalparams']['webroot_map'] = {'telegram.example.com':str(self.path('/var/lib/telemt-web-manager-acme'))}
        cfg.write()
        if manifest:
            vhost = self.path('/etc/nginx/conf.d/telemt-web-manager.conf')
            self.write('/var/lib/telemt-web-manager/manifest.json', json.dumps({
                'schema':1, 'domain':'telegram.example.com', 'public_ip':'192.0.2.10',
                'unit_sha256':'a'*64, 'nginx_sha256':hashlib.sha256(vhost.read_bytes()).hexdigest(),
                'acme_webroot':str(self.path('/var/lib/telemt-web-manager-acme'))}), 0o600)
            self.path('/var/lib/telemt-web-manager').chmod(0o700)
        if layout == 'site':
            self.write('/var/www/telemt-web-manager/index.html', 'TWPM-owned site outside Backup v3')

    def test_telemt_backup_is_independent_and_source_is_unchanged(self):
        self.seed_telemt(True)
        self.write('/var/lib/telemt/runtime.json','private Telemt DATA',0o600)
        self.write('/etc/telemt/telemt.toml','private Telemt config',0o600)
        services = json.loads((self.root/'services.json').read_text())
        services['telemt.service'] = 'active'
        (self.root/'services.json').write_text(json.dumps(services))
        # Distinct subdomains are not shared identities merely because one
        # hostname contains another as a suffix.
        self.write('/etc/nginx/conf.d/foreign.conf','server { listen 127.0.0.1:11080; server_name nested.telegram.example.com; }\n')
        stream = self.path('/etc/nginx/stream-enabled/stream.conf')
        original = stream.read_bytes()
        archive = self.backup()
        with tarfile.open(archive) as bundle:
            self.assertNotIn(b'twm_frontend', bundle.extractfile(self.member('/etc/nginx/stream-enabled/stream.conf')).read())
            self.assertFalse(any('telemt-web-manager' in p or 'telegram.example.com' in p for p in bundle.getnames()))
        self.assertEqual(stream.read_bytes(), original)
        self.assertTrue(self.path('/etc/nginx/conf.d/telemt-web-manager.conf').exists())
        self.assertEqual(self.path('/var/lib/telemt/runtime.json').read_text(),'private Telemt DATA')
        self.assertEqual(self.path('/etc/telemt/telemt.toml').read_text(),'private Telemt config')
        self.assertEqual(json.loads((self.root/'services.json').read_text())['telemt.service'],'active')
        self.assertFalse(any(c[:2] == ['systemctl','stop'] and 'telemt' in c[-1] for c in self.commands()))

    def test_twpm_sites_enabled_acme_excludes_private_lineage(self):
        self.seed_hysteria_cover()
        self.seed_telemt(True,'site',modern=True)
        enabled=self.path('/etc/nginx/sites-enabled'); enabled.mkdir(exist_ok=True)
        self.path('/etc/nginx/conf.d/telemt-web-manager-acme.conf').rename(enabled/'zz-telemt-web-manager-acme.conf')
        services=self.root/'services.json'
        services.write_text(json.dumps({**json.loads(services.read_text()),'telemt.service':'active'}))
        self.check_twpm_private_backups()

    def retain_twpm_certificate(self):
        # TWPM v2.0.0 uninstall_manager without delete_managed_certificate.
        # The stream uninstall plan removes HTTPS and both routing includes.
        for folder in ('conf.d','stream-sni.d','stream-upstreams.d'):
            self.path('/etc/nginx/'+folder+'/telemt-web-manager.conf').unlink()
        self.write('/var/lib/telemt-web-manager/certificate.json','{"domain":"telegram.example.com"}',0o600)
        self.path('/var/lib/telemt-web-manager').chmod(0o700)
        self.path('/var/lib/telemt-web-manager-acme/.well-known/acme-challenge').mkdir(parents=True)

    def check_twpm_private_backups(self):
        key=self.path('/etc/letsencrypt/archive/telegram.example.com/privkey1.pem').read_bytes()
        self.assertTrue(key)
        live=self.telemt_live_state()
        services=self.root/'services.json'
        before=json.loads(services.read_text())
        self.assertNotEqual(self.run_tool('backup',FAIL_COPY='1').returncode,0)
        self.assertEqual(json.loads(services.read_text()),before)
        self.assertTrue(live==self.telemt_live_state())
        for _ in range(2):
            result=self.run_tool('backup')
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn('Backup completed successfully.',result.stdout)
            archive,=self.path('/var/backups/x-ui').glob('*.tar.gz')
            with tarfile.open(archive) as bundle:
                names=bundle.getnames()
                self.assertIn(self.member('/etc/x-ui/x-ui.db'),names)
                self.assertEqual(dict(config=any('telemt-web-manager' in p for p in names),
                                      renewal=self.member('/etc/letsencrypt/renewal/telegram.example.com.conf') in names,
                                      lineage=any('telegram.example.com' in p for p in names),
                                      key=any(key==bundle.extractfile(m).read() for m in bundle if m.isfile() and m.size==len(key))),
                                 dict(config=False,renewal=False,lineage=False,key=False))
            self.assertNotIn('Cannot determine the TWPM domain',result.stderr)
            self.assertTrue(live==self.telemt_live_state())
            self.assertEqual(json.loads(services.read_text()),before)
            archive.rename(self.root/'checked.tar.gz')
        self.assertFalse(any(c[:2]==['systemctl','stop'] and 'telemt' in c[-1] for c in self.commands()))
        return self.root/'checked.tar.gz'

    def test_twpm_retained_certificate_after_uninstall(self):
        for location in ('conf.d','sites-enabled'):
            with self.subTest(location=location):
                f=PersonalBackup('runTest'); f.setUp()
                try:
                    f.seed_hysteria_cover()
                    f.seed_telemt(True,'keepalive',modern=True)
                    if location=='sites-enabled':
                        f.path('/etc/nginx/conf.d/telemt-web-manager-acme.conf').rename(
                            f.path('/etc/nginx/sites-enabled/zz-telemt-web-manager-acme.conf'))
                    f.retain_twpm_certificate()
                    f.write('/etc/letsencrypt/archive/telegram.example.com/privkey2.pem','second fixture key',0o600)
                    archive=f.check_twpm_private_backups()
                    f.clear_telemt_restore_target()
                    shutil.rmtree(f.path('/var/lib/telemt-web-manager'))
                    shutil.rmtree(f.path('/var/lib/telemt-web-manager-acme'))
                    result=f.run_tool('restore',archive)
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertTrue(f.path('/etc/x-ui/x-ui.db').is_file())
                    self.assertTrue(f.path('/etc/letsencrypt/live/example.com/fullchain.pem').is_file())
                    self.assertFalse(f.path('/etc/letsencrypt/archive/telegram.example.com').exists())
                finally: f.doCleanups()

    def test_restore_twpm_sites_enabled_residue_from_old_backup(self):
        self.seed_hysteria_cover()
        self.seed_telemt(True,modern=True)
        enabled=self.path('/etc/nginx/sites-enabled'); enabled.mkdir(exist_ok=True)
        acme='/etc/nginx/sites-enabled/zz-telemt-web-manager-acme.conf'
        self.path('/etc/nginx/conf.d/telemt-web-manager-acme.conf').rename(self.path(acme))
        # The previous filter had already removed HTTPS, both stream files and the hook.
        for path in self.path('/etc/nginx').glob('*/telemt-web-manager.conf'): path.unlink()
        self.path('/etc/letsencrypt/renewal-hooks/deploy/telemt-web-manager').unlink()
        archive=self.historical_telemt_archive()
        original=hashlib.sha256(archive.read_bytes()).digest()
        with tarfile.open(archive) as bundle:
            for name in (acme,'/etc/letsencrypt/archive/telegram.example.com/privkey1.pem'):
                self.assertGreater(bundle.getmember(self.member(name)).size,0)
        self.clear_telemt_restore_target()
        result=self.run_tool('restore',archive)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(hashlib.sha256(archive.read_bytes()).digest(),original)
        self.assertTrue(self.path('/etc/x-ui/x-ui.db').is_file())
        for tree in ('/etc/nginx','/etc/letsencrypt'):
            self.assertFalse(any('telemt-web-manager' in p.name or 'telegram.example.com' in p.name
                                 for p in self.path(tree).rglob('*')))

    def test_twpm_changed_vhost_is_excluded_by_name(self):
        for case in ('extra-directive','site-port','empty-map','no-manifest','other-format','no-domain',
                     'conflicting-acme','late-https','late-both','retained-no-name','retained-ambiguous'):
            with self.subTest(case=case):
                f=PersonalBackup('runTest'); f.setUp()
                try:
                    f.seed_telemt(True, 'site' if case == 'site-port' else 'keepalive', modern=True,
                                  manifest=case not in ('site-port','no-manifest') and not case.startswith('retained-'), site_port=18082)
                    vhost=f.path('/etc/nginx/conf.d/telemt-web-manager.conf')
                    if case == 'extra-directive':
                        vhost.write_text(vhost.read_text().replace('    access_log off;','    access_log off;\n    add_header X-Custom twpm;',1))
                    elif case == 'empty-map':
                        cfg=ConfigObj(str(f.path('/etc/letsencrypt/renewal/telegram.example.com.conf')))
                        cfg['renewalparams']['webroot_map']={}; cfg.write()
                    elif case == 'other-format':
                        vhost.write_text(re.sub(r'\s+',' ',vhost.read_text().split('\n',1)[1]).replace('server_name ','server_name\t'))
                    elif case == 'no-domain':
                        vhost.write_text(re.sub(r'server_name [^;]+;','',vhost.read_text()))
                    elif case == 'conflicting-acme':
                        acme=f.path('/etc/nginx/conf.d/telemt-web-manager-acme.conf')
                        acme.write_text(acme.read_text().replace('telegram.example.com','other.example.com'))
                    elif case in ('late-https','late-both'):
                        enabled=f.path('/etc/nginx/sites-enabled');enabled.mkdir(exist_ok=True)
                        vhost.rename(enabled/'zz-telemt-web-manager.conf')
                        if case=='late-both':
                            f.path('/etc/nginx/conf.d/telemt-web-manager-acme.conf').rename(enabled/'zz-telemt-web-manager-acme.conf')
                    elif case.startswith('retained-'):
                        f.retain_twpm_certificate()
                        acme=f.path('/etc/nginx/conf.d/telemt-web-manager-acme.conf')
                        name='' if case=='retained-no-name' else 'server_name telegram.example.com other.example.com;'
                        acme.write_text(re.sub(r'server_name [^;]+;',name,acme.read_text()))
                    live=f.telemt_live_state()
                    result=f.run_tool('backup')
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    self.assertTrue(live==f.telemt_live_state(),'Backup changed live TWPM state')
                    with tarfile.open(next(f.path('/var/backups/x-ui').glob('*.tar.gz'))) as bundle:
                        names=bundle.getnames()
                    self.assertFalse(any('telemt-web-manager' in name for name in names))
                    ambiguous=case in ('no-domain','conflicting-acme','retained-no-name','retained-ambiguous')
                    self.assertEqual(any('telegram.example.com' in name for name in names), ambiguous)
                    self.assertEqual(f.member('/etc/letsencrypt/archive/telegram.example.com/privkey1.pem') in names, ambiguous)
                    if ambiguous: self.assertIn('Cannot determine the TWPM domain',result.stderr)
                    self.assertFalse(any(c[:2] == ['systemctl','stop'] and 'telemt' in c[-1] for c in f.commands()))
                finally: f.doCleanups()

    def test_twpm_inline_stream_rows_stop_backup_and_restore(self):
        self.seed_telemt()
        live=self.telemt_live_state()
        result=self.run_tool('backup')
        self.assertNotEqual(result.returncode,0)
        self.assertIn(REFUSE_BACKUP,result.stderr)
        # The failing stage follows the block after an empty line.
        self.assertRegex(result.stderr,re.escape(RULE)+r'\n\n\[FAIL\] Operation failed during: ')
        self.assertIn(TWPM_BACKUP_RU,flat(result.stderr))
        self.assertIn(TWPM_BACKUP_EN,flat(result.stderr))
        self.assertLess(flat(result.stderr).index(TWPM_BACKUP_RU),flat(result.stderr).index(TWPM_BACKUP_EN))
        self.assertNotIn('Update TWPM',result.stderr)
        self.assertFalse(list(self.path('/var/backups/x-ui').glob('*.tar.gz')))
        self.assertTrue(live==self.telemt_live_state(),'Refusal changed live files')
        archive=self.historical_telemt_archive(); original=archive.read_bytes()
        self.clear_telemt_restore_target()
        (self.root/'commands').write_text('')
        result=self.run_tool('restore',archive)
        self.assertNotEqual(result.returncode,0)
        self.assertIn(REFUSE_OLD_ARCHIVE,result.stderr)
        self.assertRegex(result.stderr,re.escape(RULE)+r'\n\n\[FAIL\] Operation failed during: Проверка архива / Checking the archive\n')
        self.assertNotIn('updating TWPM',result.stderr)
        self.assertFalse(any(c[0] == 'cp' or c[:2] == ['systemctl','stop'] for c in self.commands()))
        self.assertEqual(archive.read_bytes(),original)

    def test_twpm_domain_shared_with_project_keeps_lineage(self):
        for shared in ('panel-cert','project-hook','other-vhost','vision-hook','other-tls','retained-tls'):
            with self.subTest(shared=shared):
                f=PersonalBackup('runTest'); f.setUp()
                try:
                    f.seed_telemt(True, modern=True)
                    if shared == 'panel-cert':
                        f.write('/root/cert/telegram.example.com/README','project certificate link directory\n')
                    elif shared == 'other-vhost':
                        f.write('/etc/nginx/conf.d/administrator.conf','server { server_name telegram.example.com; }\n')
                    elif shared in ('other-tls','retained-tls'):
                        if shared=='retained-tls': f.retain_twpm_certificate()
                        f.write('/etc/nginx/conf.d/administrator.conf',
                                'server { server_name other.example.com; ssl_certificate /etc/letsencrypt/live/telegram.example.com/fullchain.pem; }\n')
                    elif shared == 'vision-hook':
                        f.write('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision','VISION_DOMAIN=telegram.example.com\n')
                    else:
                        hook=f.path('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx')
                        hook.write_text(hook.read_text()+'# telegram.example.com\n')
                    result=f.run_tool('backup')
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    self.assertIn('[WARN] TWPM domain telegram.example.com is also used outside TWPM; its Certbot lineage stays in the archive.',result.stderr)
                    with tarfile.open(next(f.path('/var/backups/x-ui').glob('*.tar.gz'))) as bundle:
                        names=bundle.getnames()
                    self.assertFalse(any('telemt-web-manager' in name for name in names))
                    for path in ('/etc/letsencrypt/renewal/telegram.example.com.conf','/etc/letsencrypt/live/telegram.example.com',
                                 '/etc/letsencrypt/archive/telegram.example.com/fullchain1.pem',
                                 '/etc/letsencrypt/archive/telegram.example.com/privkey1.pem'):
                        self.assertIn(f.member(path),names)
                finally: f.doCleanups()

    def test_twpm_staged_symlink_parent_never_removes_live_files(self):
        for linked in ('/etc/nginx/conf.d','/etc/nginx/sites-enabled','/etc/letsencrypt'):
            with self.subTest(linked=linked):
                f=PersonalBackup('runTest'); f.setUp()
                try:
                    f.seed_telemt(True, modern=True)
                    live=f.path(linked); outside=f.root/'outside'/live.name
                    if live.name=='sites-enabled':
                        live.mkdir(exist_ok=True)
                        f.path('/etc/nginx/conf.d/telemt-web-manager-acme.conf').rename(live/'zz-telemt-web-manager-acme.conf')
                    outside.parent.mkdir(); shutil.move(live,outside); live.symlink_to(outside)
                    tree=lambda: {p:(os.readlink(p) if p.is_symlink() else p.read_bytes()) for p in outside.rglob('*') if p.is_file() or p.is_symlink()}
                    before=tree()
                    result=f.run_tool('backup')
                    self.assertNotEqual(result.returncode,0,result.stdout+result.stderr)
                    self.assertIn('Cannot remove',result.stderr)
                    self.assertIn('staged parent is a symlink outside private staging. Live state was not changed.',result.stderr)
                    self.assertTrue(before==tree(),'Backup removed live files through a staged symlink')
                finally: f.doCleanups()

    def test_restore_preserves_old_and_new_reality_proxy_contracts(self):
        from test_personal_xhttp import render
        old=subprocess.check_output(['git','-c','safe.directory='+str(ROOT),'show',
                    'f7f5cbbb2d00c1c0cdb2749745e2b4ff2aaf00c1:x-ui-latest.sh'],cwd=ROOT,text=True)
        for xver in (0,1):
            with self.subTest(xver=xver):
                f=PersonalBackup('runTest');f.setUp()
                try:
                    with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                        db.execute("UPDATE inbounds SET stream_settings=json_set(stream_settings,'$.realitySettings.xver',?) WHERE json_extract(stream_settings,'$.security')='reality'",(xver,))
                    vhost=render('cat > "/etc/nginx/sites-available/${reality_domain}"',old if xver==0 else INSTALLER,
                                 domain='example.com',reality_domain='reality.example.com')
                    f.write('/etc/nginx/sites-available/reality.example.com',relocated(vhost,f.root))
                    expected=f.path('/etc/nginx/sites-available/reality.example.com').read_bytes()
                    archive=f.backup();original=archive.read_bytes()
                    result=f.run_tool('restore',archive)
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                        values=db.execute("SELECT json_extract(stream_settings,'$.realitySettings.xver') FROM inbounds WHERE json_extract(stream_settings,'$.security')='reality'").fetchall()
                    self.assertEqual(values,[(xver,)])
                    self.assertEqual(f.path('/etc/nginx/sites-available/reality.example.com').read_bytes(),expected)
                    self.assertEqual(archive.read_bytes(),original)
                finally:f.doCleanups()

    def historical_telemt_archive(self):
        # Exercise today's Restore on the old v3 contract; preserve actual tar,
        # metadata and validation, bypassing only the newly added staged filter.
        source = self.script.read_text()
        try:
            self.script.write_text(source + '\nexclude_staged_telemt() { :; }\n')
            return self.backup()
        finally:
            self.script.write_text(source)

    def telemt_live_state(self):
        return {p:(p.lstat().st_mode, p.lstat().st_uid, p.lstat().st_gid,
                   os.readlink(p) if p.is_symlink() else p.read_bytes())
                for tree in ('/etc/nginx','/etc/letsencrypt','/var/lib/telemt-web-manager',
                             '/var/www/telemt-web-manager')
                for p in self.path(tree).rglob('*') if p.is_file() or p.is_symlink()}

    def test_twpm_canonical_layouts_preserve_modern_stack(self):
        for layout in ('legacy', 'keepalive', 'site'):
            for includes in (True,):
                with self.subTest(layout=layout, includes=includes):
                    f=PersonalBackup('runTest'); f.setUp()
                    try:
                        f.seed_hysteria_cover()
                        f.seed_telemt(includes, layout, modern=True, manifest=True,
                                     site_port=18082 if layout == 'site' and includes else 18081)
                        stream=f.path('/etc/nginx/stream-enabled/stream.conf')
                        if layout == 'site' and includes:
                            # One combined optional-profile case, not a matrix.
                            source=stream.read_text()
                            f.seed_vision()
                            stream.write_text(source.replace('    hostnames;',
                                '    hostnames;\n    vision.example.com vision;') +
                                '\nupstream vision { server 127.0.0.1:12000; }\n')
                            from test_integrated_features import helper
                            snippet=f.path('/etc/nginx/snippets/includes.conf')
                            snippet.write_text(snippet.read_text()+helper('xhttp-cdn').nginx(12443,'/Independent12345/cookie'))
                        foreign={'/etc/nginx/conf.d/administrator.conf':
                                 'server { listen 127.0.0.1:11081; server_name other.example.com; }\n',
                                 '/etc/letsencrypt/renewal-hooks/deploy/foreign':'administrator hook\n',
                                 '/etc/letsencrypt/accounts/foreign/dir/private_key.json':'unrelated account\n'}
                        for path,content in foreign.items(): f.write(path,content)
                        backend=f.path('/etc/nginx/sites-available/hysteria-cover.conf')
                        preserved={p:p.read_bytes() for p in (backend, f.path('/etc/x-ui/x-ui.db'),
                            f.path('/etc/x-ui/cover-sites.json'), f.path('/var/www/html/cover-reality/index.html'))}
                        live=f.telemt_live_state()
                        with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                            state=[db.execute(query).fetchall() for query in (
                                'SELECT id,enable,settings,stream_settings FROM inbounds ORDER BY id',
                                'SELECT inbound_id,address,port FROM hosts ORDER BY inbound_id', 'SELECT * FROM clients')]
                        expected=stream.read_text().replace(
                            '    telegram.example.com twm_frontend; # telemt-web-manager\n','').replace(
                            '\n# telemt-web-manager\nupstream twm_frontend { server 127.0.0.1:7444; }\n','')
                        archive=f.backup()
                        self.assertTrue(live==f.telemt_live_state(),'Live TWPM/Nginx/Certbot state changed')
                        self.assertTrue(preserved=={p:p.read_bytes() for p in preserved},'Managed data changed')
                        with tarfile.open(archive) as bundle:
                            self.assertEqual(bundle.extractfile(f.member('/etc/nginx/stream-enabled/stream.conf')).read(),expected.encode())
                            self.assertEqual(bundle.extractfile(f.member('/etc/nginx/sites-available/hysteria-cover.conf')).read(),preserved[backend])
                            self.assertFalse(any('telemt-web-manager' in p or 'telegram.example.com' in p for p in bundle.getnames()))
                            for path,content in foreign.items():
                                self.assertEqual(bundle.extractfile(f.member(path)).read(),content.encode())
                        self.assertIn('server 127.0.0.1:8443 max_fails=0;',expected)
                        self.assertIn('server 127.0.0.1:9443 backup;',expected)
                        self.assertFalse(any(c[:2]==['systemctl','stop'] and 'telemt' in c[-1] for c in f.commands()))
                        before=set(f.path('/var/backups/x-ui').glob('*.tar.gz'))
                        f.historical_telemt_archive()
                        historical=next(iter(set(f.path('/var/backups/x-ui').glob('*.tar.gz'))-before))
                        self.assertTrue(live==f.telemt_live_state(),'Historical fixture creation changed live state')
                        # Simulate a separate clean target, never live cleanup.
                        shutil.rmtree(f.path('/var/lib/telemt-web-manager'))
                        if layout == 'site': shutil.rmtree(f.path('/var/www/telemt-web-manager'))
                        for candidate in (archive,historical):
                            original=hashlib.sha256(candidate.read_bytes()).digest()
                            f.clear_telemt_restore_target()
                            result=f.run_tool('restore',candidate)
                            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                            self.assertEqual(hashlib.sha256(candidate.read_bytes()).digest(),original)
                            self.assertEqual(stream.read_text(),expected)
                            for path in preserved:
                                if path.name != 'x-ui.db': self.assertEqual(path.read_bytes(),preserved[path])
                            with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                                restored=[db.execute(query).fetchall() for query in (
                                    'SELECT id,enable,settings,stream_settings FROM inbounds ORDER BY id',
                                    'SELECT inbound_id,address,port FROM hosts ORDER BY inbound_id', 'SELECT * FROM clients')]
                            self.assertTrue(state==restored,'Restore changed roles, clients or Hysteria2 TLS/masquerade')
                            for tree in ('/etc/nginx','/etc/letsencrypt'):
                                self.assertFalse(any('telemt-web-manager' in p.name or 'telegram.example.com' in p.name
                                                     for p in f.path(tree).rglob('*')))
                    finally:
                        f.doCleanups()

    def clear_telemt_restore_target(self):
        for path in ('/etc/nginx','/etc/letsencrypt','/root/cert','/etc/x-ui',
                     '/usr/local/x-ui','/usr/local/lib/3x-ui-pro','/var/www/html','/var/www/subpage'):
            shutil.rmtree(self.path(path))
        for path in ('/usr/bin/x-ui','/etc/systemd/system/x-ui.service','/etc/systemd/system/mtr-backend.service'):
            self.path(path).unlink()

    def test_twpm_site_target_refuses_files_directories_and_links_before_changes(self):
        archive=self.backup()
        path=self.path('/var/www/telemt-web-manager')
        external=Path(self.temp.name)/'unmanaged'; external.write_text('unmanaged content')
        for kind in ('file','directory','symlink','dangling-symlink'):
            with self.subTest(kind=kind):
                if kind == 'file': path.write_text('TWPM-owned content')
                elif kind == 'directory': path.mkdir(); (path/'index.html').write_text('TWPM-owned content')
                else: path.symlink_to(external if kind=='symlink' else external.with_name('absent'))
                before=(path.lstat().st_mode,os.readlink(path) if path.is_symlink() else
                        (path/'index.html' if path.is_dir() else path).read_bytes())
                (self.root/'commands').write_text('')
                result=self.run_tool('restore',archive,MISSING_PACKAGES='python3 gzip tar',FAIL_APT='1')
                self.assertNotEqual(result.returncode,0)
                self.assertIn(REFUSE_RESTORE_NO_PYTHON,result.stderr)
                self.assertFalse(any(c[0] in ('apt-get','cp','tar','gzip') or c[:2]==['systemctl','stop'] for c in self.commands()))
                self.assertFalse(list(self.path('/var/backups/x-ui').glob('.rollback-*')))
                after=(path.lstat().st_mode,os.readlink(path) if path.is_symlink() else
                       (path/'index.html' if path.is_dir() else path).read_bytes())
                self.assertEqual(after,before)
                self.assertEqual(external.read_text(),'unmanaged content')
                if kind == 'directory': shutil.rmtree(path)
                else: path.unlink()

    def test_telemt_new_and_historical_archives_restore_without_telemt(self):
        for includes in (True,):
            for historical in (False, True):
                with self.subTest(includes=includes, historical=historical):
                    f = PersonalBackup('runTest'); f.setUp()
                    try:
                        f.seed_telemt(includes)
                        # Exercise optional profile data in the same round trip.
                        f.seed_vision()
                        # seed_vision owns stream.conf in its older fixture: put
                        # the actual combined stream back with Vision's row.
                        from test_personal_xhttp import render, legacy_hysteria_source
                        stream = render('cat > /etc/nginx/stream-enabled/stream.conf',source=legacy_hysteria_source(),
                                        domain='example.com', reality_domain='reality.example.com')
                        stream = stream.replace('    hostnames;','    hostnames;\n    vision.example.com vision;')
                        stream += '\nupstream vision { server 127.0.0.1:12000; }\n'
                        row = ('' if includes else
                               '    telegram.example.com twm_frontend; # telemt-web-manager\n')
                        backend = ('' if includes else
                                   '\n# telemt-web-manager\nupstream twm_frontend { server 127.0.0.1:7444; }\n')
                        close = stream.index('}')
                        f.write('/etc/nginx/stream-enabled/stream.conf', relocated(stream[:close]+row+stream[close:close+1]+backend+stream[close+1:],f.root))
                        from test_integrated_features import helper
                        cdn = helper('xhttp-cdn').nginx(12443,'/Independent12345/cookie')
                        snippet = f.path('/etc/nginx/snippets/includes.conf')
                        snippet.write_text(snippet.read_text()+cdn)
                        f.write('/etc/letsencrypt/accounts/foreign.example/dir/unused/private_key.json','unrelated account')
                        f.write('/etc/letsencrypt/renewal-hooks/deploy/foreign','administrator hook')
                        source_state = {str(p):os.readlink(p) if p.is_symlink() else p.read_bytes()
                                        for tree in ('/etc/nginx','/etc/letsencrypt')
                                        for p in f.path(tree).rglob('*') if p.is_file() or p.is_symlink()}
                        archive = f.historical_telemt_archive() if historical else f.backup()
                        self.assertEqual(source_state,{p:os.readlink(p) if Path(p).is_symlink() else Path(p).read_bytes() for p in source_state})
                        original = archive.read_bytes()
                        if not historical:
                            with tarfile.open(archive) as bundle:
                                self.assertIn(f.member('/etc/letsencrypt/renewal-hooks/deploy/foreign'),bundle.getnames())
                                self.assertIn(f.member('/etc/letsencrypt/accounts/foreign.example/dir/unused/private_key.json'),bundle.getnames())
                        f.clear_telemt_restore_target()
                        (f.root/'commands').write_text('')
                        result = f.run_tool('restore',archive)
                        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                        self.assertEqual(archive.read_bytes(),original)
                        self.assertNotIn('twm_frontend',f.path('/etc/nginx/stream-enabled/stream.conf').read_text())
                        self.assertIn(cdn,f.path('/etc/nginx/snippets/includes.conf').read_text())
                        self.assertTrue(f.path('/etc/letsencrypt/live/vision.example.com/fullchain.pem').is_file())
                        for tree in ('/etc/nginx','/etc/letsencrypt'):
                            self.assertFalse(any('telemt-web-manager' in p.name or 'telegram.example.com' in p.name for p in f.path(tree).rglob('*')))
                        self.assertFalse(any(c[:2] == ['systemctl','stop'] and 'telemt' in c[-1] for c in f.commands()))
                    finally:
                        f.doCleanups()

    def test_restore_ignores_empty_twpm_acme_tree(self):
        archive = self.backup()
        root = self.path('/var/lib/telemt-web-manager-acme')
        def metadata():
            return {p: (p.stat().st_mode, p.stat().st_uid, p.stat().st_gid, p.stat().st_mtime_ns)
                    for p in (root, *root.rglob('*')) if p.exists()}
        for relative in (None, '.', '.well-known', '.well-known/acme-challenge'):
            with self.subTest(relative=relative):
                if relative is not None:
                    (root / relative).mkdir(mode=0o750, parents=True, exist_ok=True)
                if self.path('/etc/x-ui').exists():
                    self.clear_telemt_restore_target()
                before = metadata()
                result = self.run_tool('restore', archive)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('Restore completed successfully.', result.stdout)
                self.assertEqual(self.run_tool('telemt-check').returncode, 0)
                self.assertEqual(metadata(), before)

    def test_restore_refuses_nonempty_or_unknown_twpm_acme_tree(self):
        archive = self.backup()
        root = self.path('/var/lib/telemt-web-manager-acme')
        external = Path(self.temp.name)/'unmanaged'
        external.mkdir()
        for relative, kind in (
            ('.ownership', 'file'), ('.well-known/acme-challenge/token', 'file'),
            ('.well-known', 'file'), ('unknown', 'directory'), ('.well-known/unknown', 'fifo'),
            ('.', 'symlink'), ('.well-known', 'symlink'), ('.well-known/acme-challenge', 'symlink'),
        ):
            with self.subTest(relative=relative, kind=kind):
                indicator = root / relative
                indicator.parent.mkdir(parents=True, exist_ok=True)
                if kind == 'file':
                    indicator.write_bytes(b'TWPM fixture')
                elif kind == 'directory':
                    indicator.mkdir()
                elif kind == 'fifo':
                    os.mkfifo(indicator)
                else:
                    indicator.symlink_to(external, target_is_directory=True)
                before = {p: p.lstat() for p in (root, *root.rglob('*'))}
                self.assertEqual(self.run_tool('telemt-check').returncode, 10)
                (self.root/'commands').write_text('')
                result = self.run_tool('restore', archive, MISSING_PACKAGES='python3 gzip tar', FAIL_APT='1')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(REFUSE_RESTORE_NO_PYTHON, result.stderr)
                self.assertFalse(any(c[0] in ('apt-get','cp','tar','gzip') or c[:2] == ['systemctl','stop']
                                     for c in self.commands()))
                self.assertEqual(before.keys(), {root, *root.rglob('*')})
                for path, saved in before.items():
                    current = path.lstat()
                    self.assertEqual((current.st_mode, current.st_uid, current.st_gid, current.st_mtime_ns),
                                     (saved.st_mode, saved.st_uid, saved.st_gid, saved.st_mtime_ns))
                if kind == 'file':
                    self.assertEqual(indicator.read_bytes(), b'TWPM fixture')
                elif kind == 'symlink':
                    self.assertEqual(indicator.readlink(), external)
                root.unlink() if root.is_symlink() else shutil.rmtree(root)
                self.assertFalse(list(external.iterdir()))

    def test_telemt_target_refuses_before_packages_or_service_changes(self):
        archive = self.backup()
        acme_root = self.path('/var/lib/telemt-web-manager-acme')
        (acme_root/'.well-known/acme-challenge').mkdir(parents=True)
        for path in ('/etc/telemt/telemt.toml','/etc/systemd/system/telemt.service','/usr/local/bin/telemt',
                     '/var/lib/telemt-web-manager/manifest.json','/var/lib/telemt/state',
                     '/etc/nginx/conf.d/telemt-web-manager.conf','/etc/nginx/conf.d/telemt-web-manager-acme.conf',
                     '/etc/nginx/sites-enabled/zz-telemt-web-manager.conf','/etc/nginx/sites-enabled/zz-telemt-web-manager-acme.conf',
                     '/etc/nginx/stream-sni.d/telemt-web-manager.conf','/etc/nginx/stream-upstreams.d/telemt-web-manager.conf',
                     '/etc/letsencrypt/renewal-hooks/deploy/telemt-web-manager', '/etc/nginx/partial-route'):
            with self.subTest(path=path):
                content='partial' if '/sites-enabled/' in path else 'twm_frontend private Telemt state'
                self.write(path, content)
                (self.root/'commands').write_text('')
                result = self.run_tool('restore', archive, MISSING_PACKAGES='python3 gzip tar', FAIL_APT='1')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(REFUSE_RESTORE_NO_PYTHON, result.stderr)
                self.assertFalse(any(c[0] in ('apt-get','cp','tar','gzip') or c[:2] == ['systemctl','stop'] for c in self.commands()))
                self.assertFalse(list(self.path('/var/backups/x-ui').glob('.rollback-*')))
                self.assertEqual(self.path(path).read_text(), content)
                self.path(path).unlink()
                if path.startswith(('/etc/telemt/','/var/lib/telemt')): self.path(path).parent.rmdir()
        services = json.loads((self.root/'services.json').read_text())
        services['telemt.service'] = 'active'
        (self.root/'services.json').write_text(json.dumps(services))
        (self.root/'commands').write_text('')
        result = self.run_tool('restore', archive)
        self.assertNotEqual(result.returncode,0)
        self.assertIn(REFUSE_RESTORE,result.stderr)
        self.assertEqual(json.loads((self.root/'services.json').read_text()),services)
        self.assertFalse(any(c[:2] == ['systemctl','stop'] for c in self.commands()))

    def test_restore_refuses_twpm_certificate_with_retained_renewal(self):
        archive = self.backup()
        name = 'telegram.example.com'
        certificates(self.root, extra=(name,))
        renewal = self.path(f'/etc/letsencrypt/renewal/{name}.conf')
        cfg = ConfigObj(str(renewal))
        root = self.path('/var/lib/telemt-web-manager-acme')
        cfg['renewalparams']['webroot_map'][name] = str(root)
        cfg.write()
        certificate = self.path(f'/etc/letsencrypt/live/{name}/fullchain.pem')
        before = (renewal.read_bytes(), certificate.read_bytes())
        self.assertFalse(root.exists())
        self.assertEqual(self.run_tool('telemt-check').returncode, 10)
        (self.root/'commands').write_text('')
        result = self.run_tool('restore', archive, MISSING_PACKAGES='python3 gzip tar', FAIL_APT='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(REFUSE_RESTORE_NO_PYTHON, result.stderr)
        self.assertFalse(any(c[0] in ('apt-get','cp','tar','gzip') or c[:2] == ['systemctl','stop']
                             for c in self.commands()))
        self.assertEqual((renewal.read_bytes(), certificate.read_bytes()), before)

    def changed_archive(self, archive, metadata=None, extra=None, db=None, omit=None, omit_metadata=()):
        fd, target = tempfile.mkstemp(dir=self.temp.name, suffix='.tar.gz')
        os.close(fd)
        target = Path(target)
        with tarfile.open(archive) as src, tarfile.open(target, 'w:gz') as dst:
            for item in src:
                if omit and (item.name == omit or item.name.startswith(omit + '/')):
                    continue
                data = src.extractfile(item).read() if item.isfile() else None
                if item.name == 'meta.json' and (metadata or omit_metadata):
                    meta = json.loads(data)
                    meta.update(metadata or {})
                    for key in omit_metadata: meta.pop(key, None)
                    data = json.dumps(meta).encode()
                if item.name == self.member('/etc/x-ui/x-ui.db') and db is not None:
                    data = db
                item = copy.copy(item)
                if data is not None:
                    item.size = len(data)
                dst.addfile(item, io.BytesIO(data) if data is not None else None)
            if extra:
                dst.addfile(extra, io.BytesIO(b'bad') if extra.isfile() else None)
        return target

    def test_restore_ignores_foreign_archived_certbot_objects(self):
        for vision in (False,True):
            with self.subTest(vision=vision):
                if vision: self.seed_vision()
                imported=('/etc/letsencrypt/renewal-hooks/deploy/foreign-import',
                          '/etc/letsencrypt/renewal-hooks/pre/foreign-import',
                          '/etc/letsencrypt/renewal-hooks/post/foreign-import',
                          '/etc/letsencrypt/live/foreign-import.example/fullchain.pem',
                          '/etc/letsencrypt/renewal/foreign-import.example.conf',
                          '/etc/letsencrypt/accounts/foreign.example/dir/unused/private_key.json',
                          '/etc/letsencrypt/cli.ini')
                for name in imported: self.write(name,'foreign archived artifact\n',0o755)
                archive=self.backup()
                for name in imported: self.path(name).unlink()
                preserved=('/etc/letsencrypt/renewal-hooks/deploy/target-admin',
                           '/etc/letsencrypt/live/target-admin.example/fullchain.pem',
                           '/etc/letsencrypt/renewal/target-admin.example.conf',
                           '/etc/letsencrypt/cli.ini')
                for name in preserved: self.write(name,'target administrator data\n',0o600)
                before={name:self.path(name).read_bytes() for name in preserved}
                result=self.run_tool('restore',archive)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                for name in imported:
                    if name not in preserved: self.assertFalse(self.path(name).exists(),'Foreign archived object imported: '+name)
                self.assertEqual({name:self.path(name).read_bytes() for name in preserved},before)
                for name in ('example.com','reality.example.com')+ (('vision.example.com',) if vision else ()):
                    self.assertTrue(self.path('/etc/letsencrypt/live/'+name+'/fullchain.pem').is_file())
                self.assertTrue(self.path('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx').is_file())
                self.assertEqual(self.path('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision').is_file(),vision)
                archive.unlink()

    def test_restore_account_conflict_refuses_before_service_stop(self):
        account='a'*32
        account_root='/etc/letsencrypt/accounts/acme.example.test/dir/'+account
        for name in ('meta.json','private_key.json','regr.json'):
            self.write(account_root+'/'+name,'{}\n',0o600)
        for name in ('example.com','reality.example.com'):
            cfg=ConfigObj(str(self.path('/etc/letsencrypt/renewal/'+name+'.conf')))
            cfg['renewalparams']['server']='https://acme.example.test/dir'
            cfg['renewalparams']['account']=account; cfg.write()
        archive=self.backup()
        self.write(account_root+'/private_key.json','{"target":true}\n',0o600)
        self.write('/etc/x-ui/marker','keep target')
        (self.root/'commands').write_text('')
        result=self.run_tool('restore',archive)
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(self.path(account_root+'/private_key.json').read_text(),'{"target":true}\n')
        self.assertEqual(self.path('/etc/x-ui/marker').read_text(),'keep target')
        self.assertFalse(any(c[:2]==['systemctl','stop'] for c in self.commands()))

    def test_restore_preserves_foreign_certificate_lineages(self):
        archive = self.backup()
        foreign = self.path('/etc/letsencrypt/live/administrator.example/fullchain.pem')
        foreign.parent.mkdir(parents=True); foreign.write_text('administrator-owned certificate')
        result = self.run_tool('restore', str(archive))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(foreign.exists(), 'Restore deleted a foreign target lineage')
        self.assertEqual(foreign.read_text(), 'administrator-owned certificate')

    def test_old_archive_custom_vision_remark_is_not_project_ownership(self):
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            db.execute("UPDATE inbounds SET remark='vision' WHERE id=(SELECT id FROM inbounds LIMIT 1)")
        archive=self.backup()
        result=self.run_tool('restore',archive)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM inbounds WHERE remark='vision'").fetchone()[0],1)

    def test_restore_refuses_foreign_project_named_deploy_hook_before_change(self):
        archive=self.backup()
        hook=self.path('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision')
        hook.write_text('#!/bin/sh\n# administrator hook\nexit 0\n'); hook.chmod(0o755)
        self.write('/etc/x-ui/marker','keep-target')
        (self.root/'commands').write_text('')
        result=self.run_tool('restore',archive)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('administrator hook',hook.read_text())
        self.assertEqual(self.path('/etc/x-ui/marker').read_text(),'keep-target')
        self.assertFalse(any(c[:2]==['systemctl','stop'] for c in self.commands()))

    def test_historical_hooks_restore_as_current_without_changing_archive(self):
        import hashlib
        from certificate_fixtures import historical_hook
        for mode in ('legacy','previous','current'):
            with self.subTest(mode=mode):
                f=PersonalBackup('runTest');f.setUp();self.addCleanup(f.doCleanups);f.seed_vision()
                hooks={kind:f.path('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx'+
                    ('-vision' if kind=='vision' else '')) for kind in ('panel','vision')}
                expected={kind:path.read_bytes() for kind,path in hooks.items()}
                if mode!='current':
                    for kind,path in hooks.items():path.write_text(historical_hook(f.root,kind,mode=='legacy'))
                with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                    original=db.execute('SELECT * FROM inbounds ORDER BY id').fetchall()
                archive=f.backup();digest=hashlib.sha256(archive.read_bytes()).hexdigest()
                f.write('/etc/letsencrypt/renewal-hooks/deploy/administrator','# administrator hook\n',0o755)
                result=f.run_tool('restore',archive)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                for kind,path in hooks.items():self.assertEqual(path.read_bytes(),expected[kind])
                self.assertNotIn(b'check_xray_runtime',hooks['panel'].read_bytes())
                self.assertNotIn(b'curl',hooks['vision'].read_bytes())
                self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),digest)
                with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                    self.assertEqual(db.execute('SELECT * FROM inbounds ORDER BY id').fetchall(),original)
                self.assertEqual(f.path('/etc/letsencrypt/renewal-hooks/deploy/administrator').read_text(),'# administrator hook\n')

    def test_update_hooks_is_scoped_idempotent_and_rolls_back_write_failure(self):
        from certificate_fixtures import historical_hook
        for scenario in ('legacy','previous','current','no-vision','unknown','symlink','mode','owner','write'):
            with self.subTest(scenario=scenario):
                f=PersonalBackup('runTest');f.setUp();self.addCleanup(f.doCleanups)
                if scenario!='no-vision':f.seed_vision()
                hooks=[f.path('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx')]
                if scenario!='no-vision':hooks.append(f.path('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision'))
                expected={path:path.read_bytes() for path in hooks}
                if scenario!='current':
                    for path,kind in zip(hooks,('panel','vision')):
                        path.write_text(historical_hook(f.root,kind,scenario=='legacy'))
                if scenario=='unknown':hooks[-1].write_text(hooks[-1].read_text()+'\necho executed > "$FIXTURE_ROOT/untrusted-executed"\n')
                if scenario=='symlink':
                    target=f.root/'administrator-hook';target.write_bytes(hooks[-1].read_bytes());hooks[-1].unlink();hooks[-1].symlink_to(target)
                if scenario=='mode':hooks[-1].chmod(0o644)
                if scenario=='owner':os.chown(hooks[-1],1000,1000)
                if scenario=='write':
                    # One real rename fails after the first hook replacement; recovery must restore both.
                    wrapper=f.bin/'mv';wrapper.write_text('#!/bin/bash\nif [[ "${!#}" == *-vision && ! -e "$FIXTURE_ROOT/rename-failed" ]]; then touch "$FIXTURE_ROOT/rename-failed"; exit 1; fi\nexec /bin/mv "$@"\n');wrapper.chmod(0o755)
                before={path:path.read_bytes() for path in hooks}
                services=(f.root/'services.json').read_bytes();enabled=(f.root/'enabled.json').read_bytes()
                db=f.path('/etc/x-ui/x-ui.db').read_bytes();(f.root/'commands').write_text('')
                result=f.run_tool('update-hooks')
                if scenario in ('unknown','symlink','mode','owner','write'):
                    self.assertNotEqual(result.returncode,0)
                    self.assertEqual({p:p.read_bytes() for p in hooks},before)
                    self.assertNotIn('Hooks updated successfully',result.stdout)
                    if scenario=='write':self.assertTrue((f.root/'rename-failed').exists(),'Failure must reach second replacement')
                    if scenario=='symlink':self.assertTrue(hooks[-1].is_symlink())
                else:
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    self.assertEqual({p:p.read_bytes() for p in hooks},expected)
                    stamps={p:p.stat().st_mtime_ns for p in hooks}
                    result=f.run_tool('update-hooks');self.assertEqual(result.returncode,0,result.stderr)
                    self.assertEqual({p:p.stat().st_mtime_ns for p in hooks},stamps)
                    for p in hooks:self.assertEqual(p.stat().st_mode & 0o777,0o755)
                self.assertEqual((f.root/'services.json').read_bytes(),services)
                self.assertEqual((f.root/'enabled.json').read_bytes(),enabled)
                self.assertEqual(f.path('/etc/x-ui/x-ui.db').read_bytes(),db)
                self.assertFalse((f.root/'untrusted-executed').exists())
                self.assertFalse(any(c[0] in ('systemctl','curl','nginx','ss') for c in f.commands()))
                if scenario=='no-vision':self.assertFalse(f.path('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision').exists())

    def seed_vision(self, extra=()):
        from test_integrated_features import helper
        vision = helper('vision')
        certificates(self.root, extra=('vision.example.com', *extra))
        row = vision.inbound('vision.example.com', 12000, 12001,
                str(self.path('/etc/letsencrypt/live/vision.example.com/fullchain.pem')),
                str(self.path('/etc/letsencrypt/live/vision.example.com/privkey.pem')))
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            iid = db.execute('SELECT max(id)+1 FROM inbounds').fetchone()[0]
            db.execute('INSERT INTO inbounds(id,user_id,remark,enable,listen,port,protocol,settings,stream_settings,tag,sniffing) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                (iid,1,'vision',1,row['listen'],row['port'],row['protocol'],json.dumps(row['settings']),json.dumps(row['streamSettings']),row['tag'],json.dumps(row['sniffing'])))
            columns = {r[1] for r in db.execute('PRAGMA table_info(hosts)')}
            for column in ('sni', 'allow_insecure'):
                if column not in columns: db.execute('ALTER TABLE hosts ADD COLUMN '+column)
            db.execute('INSERT INTO hosts(inbound_id,sort_order,remark,address,port,security,sni,alpn,allow_insecure) VALUES(?,?,?,?,?,?,?,?,?)',
                (iid,0,'vision','vision.example.com',443,'same','vision.example.com','["http/1.1"]',0))
        self.write('/etc/nginx/sites-available/vision.conf', vision.fallback_config('vision.example.com',12001,str(self.path('/var/www/html'))))
        self.path('/etc/nginx/sites-enabled').mkdir(exist_ok=True)
        self.path('/etc/nginx/sites-enabled/vision.conf').symlink_to(self.path('/etc/nginx/sites-available/vision.conf'))
        self.write('/etc/nginx/sites-available/vision-acme.conf', '# Managed by 3x-ui Auto Nginx: Vision\n')
        self.write('/etc/nginx/stream-enabled/stream.conf','map $ssl_preread_server_name $sni_name {\n    hostnames;\n    vision.example.com vision;\n}\nupstream vision { server 127.0.0.1:12000; }\n')
        source = relocated(function('render_vision_hook'),self.root)
        body = subprocess.check_output(['bash','-c',source+'\nrender_vision_hook vision.example.com'],text=True)
        self.write('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision',body,0o755)

    def test_vision_backup_round_trip_and_missing_third_certificate_rejected(self):
        from test_integrated_features import helper

        db_path = self.path('/etc/x-ui/x-ui.db')
        core_db = db_path.read_bytes()
        self.seed_vision(extra=('telegram.example.com',))
        self.seed_cover_rate(vision=True)
        _, awg = self.seed_amneziawg()
        self.write('/etc/x-ui/auto-nginx-managed.json', json.dumps({
            'format': 1, 'layout': 'nginx-stream-v1',
            'features': {'amneziawg': True}, 'inbound_roles': {'amneziawg': awg['id']},
        }), 0o600)
        domain = 'vision.example.com'
        certroot = self.path('/etc/letsencrypt')
        live = certroot/'live'/domain
        renewal = certroot/'renewal'/(domain+'.conf')
        vision_archive = certroot/'archive'/domain
        vision_archive.mkdir(parents=True)
        cfg = ConfigObj(str(renewal))
        for stem in ('cert', 'chain', 'fullchain', 'privkey'):
            path = live/(stem+'.pem')
            archived = vision_archive/(stem+'1.pem')
            archived.write_bytes((live/('privkey.pem' if stem == 'privkey' else 'fullchain.pem')).read_bytes())
            path.unlink(missing_ok=True)
            path.symlink_to(Path('../../archive')/domain/archived.name)
            cfg[stem] = str(path)
        cfg['archive_dir'] = str(vision_archive)
        cfg.write()
        foreign = certroot/'live/telegram.example.com/fullchain.pem'
        foreign_certificate = foreign.read_bytes()
        rules = '/etc/ufw/user.rules'
        administrator_rule = 'allow from 192.0.2.1 to any port 8443 proto udp'
        managed_rule = "allow 8443/udp comment '3x-ui-auto-nginx'"
        self.write(rules, f'{administrator_rule}\n{managed_rule}\n')
        archive = self.backup()
        hook = certroot/'renewal-hooks/deploy/3x-ui-auto-nginx-vision'
        current = hook.read_bytes()
        vision = helper('vision')
        self.write('/etc/nginx/sites-available/vision.conf', vision.fallback_config(domain, 12001))
        self.write('/etc/nginx/sites-available/vision-acme.conf', vision.acme_config(domain, ipv6=False))
        stage = self.root/'stage'
        stage.mkdir()
        shutil.copyfile(ROOT/'assets/vision/managed.py', stage/'managed-vision.py')
        installer = self.root/'installer.sh'
        installer.write_text(relocated(INSTALLER, self.root))
        cleanup = '''
source "$1"
certbot() {
    [[ ! -e "$CERTROOT/renewal-hooks/deploy/3x-ui-auto-nginx-vision" ]] || return 1
    command certbot --config-dir "$CERTROOT" --work-dir "$FIXTURE_ROOT/certbot-work" \\
        --logs-dir "$FIXTURE_ROOT/certbot-logs" "$@"
}
INSTALL_VISION=n INSTALL_AWG=n domain=example.com reality_domain=reality.example.com
confirm_destructive_reinstall && preflight_vision_artifacts && clean_previous_install
'''
        result = subprocess.run(['bash', '-eu', '-c', cleanup, 'fixture', str(installer)], input='YES\n',
                                env={**self.env, 'CERTROOT': str(certroot), 'PANEL_STAGE': str(stage),
                                     'REINSTALL_FIXTURE_RULES': '1'}, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        before_restore = (hook.exists(), live.exists(), renewal.exists(), vision_archive.exists(),
                          self.path(rules).read_text())
        db_path.parent.mkdir(parents=True, exist_ok=True)
        db_path.write_bytes(core_db)
        self.path('/etc/ufw/user6.rules').touch()
        result = self.run_tool('restore', archive, SCOPED_EFFECTS='1')
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(before_restore, (False, False, False, False, administrator_rule+'\n'))
        self.assertEqual(foreign.read_bytes(), foreign_certificate)
        self.assertIn(managed_rule, self.path(rules).read_text().splitlines())
        self.assertEqual(hook.read_bytes(), current)
        self.assertTrue(self.path('/etc/letsencrypt/live/vision.example.com/fullchain.pem').is_file())
        source = relocated(function('render_vision_hook'), self.root)
        hook.write_text(subprocess.check_output(['bash','-c',source+'\nrender_vision_hook vision.example.com legacy'],text=True))
        archive = self.backup()
        result = self.run_tool('restore',str(archive))
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(hook.read_bytes(),current,'Old canonical archives must restore the ready-checking hook')
        broken = self.changed_archive(archive,omit=self.member('/etc/letsencrypt/live/vision.example.com/fullchain.pem'))
        marker = self.path('/etc/x-ui/preserved'); marker.write_text('current healthy state')
        result = self.run_tool('restore',str(broken))
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(marker.read_text(),'current healthy state')

    def test_vision_restore_uses_trusted_host_not_display_name(self):
        self.seed_vision()
        archive = self.backup()
        original = self.path('/etc/x-ui/x-ui.db').read_bytes()
        for remark, fault in (('vision',None),('🇷🇺 XTLS',None),('🇫🇮 XTLS',None),('🌐 XTLS',None),
                              ('🌐 XTLS','additional-host'),('🌐 XTLS','edited-inbound')):
            with self.subTest(remark=remark, fault=fault):
                edited = Path(self.temp.name)/'edited.db'; edited.write_bytes(original)
                with sqlite3.connect(edited) as db:
                    db.execute("UPDATE inbounds SET remark=? WHERE tag='inbound-12000'", (remark,))
                    columns = [r[1] for r in db.execute('PRAGMA table_info(inbounds)')]
                    row = dict(zip(columns,db.execute("SELECT * FROM inbounds WHERE tag='inbound-12000'").fetchone()))
                    row.update(id=200,remark='🇷🇺 XTLS',tag='administrator-inbound',port=12002)
                    db.execute('INSERT INTO inbounds ('+','.join(columns)+') VALUES ('+','.join('?' for _ in columns)+')',
                               [row[k] for k in columns])
                    if fault == 'additional-host':
                        db.execute("INSERT INTO hosts(inbound_id,address,port,security,sni,alpn,allow_insecure) VALUES(200,'vision.example.com',443,'same','vision.example.com','[\"http/1.1\"]',0)")
                    elif fault == 'edited-inbound':
                        db.execute("UPDATE inbounds SET protocol='trojan',enable=0 WHERE tag='inbound-12000'")
                candidate = self.changed_archive(archive, db=edited.read_bytes())
                marker = self.path('/etc/x-ui/preserved'); marker.write_text('target state')
                (self.root/'commands').write_text('')
                result = self.run_tool('restore',candidate)
                # Additional Hosts and a user-edited protocol do not establish ownership.
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                with sqlite3.connect(edited) as before, sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as after:
                    for table in ('inbounds','hosts'):
                        self.assertEqual(after.execute('SELECT * FROM '+table).fetchall(),
                                         before.execute('SELECT * FROM '+table).fetchall())

    def test_installer_integration(self):
        tuning = function('tune_system')
        self.assertNotIn('/etc/sysctl.conf', SOURCE)
        self.assertNotIn('sysctl --system', SOURCE)
        self.assertIn('/etc/sysctl.d/99-3x-ui-pro.conf', SOURCE)
        (self.root/'x-ui-backup.sh').symlink_to(self.script)
        # Supported-kernel fixture; unavailable keys/BBR are covered separately.
        (self.root/'runtime-sysctl.json').write_text(json.dumps({'net.ipv4.tcp_available_congestion_control':'reno cubic bbr'}))
        run = 'msg_warn() { echo "$*" >&2; };\n' + relocated(tuning, self.root) + '\ntune_system; echo TUNING=$TUNING_RESULT\n'
        result = subprocess.run(['bash', '-eu', '-c', run], env={**self.env,'PANEL_STAGE':str(self.root)}, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        path = self.path('/etc/sysctl.d/99-3x-ui-pro.conf')
        self.assertEqual(path.read_text().splitlines(), PARAMS)
        self.assertIn('TUNING=applied',result.stdout)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o644)
        self.assertEqual([c for c in self.commands() if c[0] == 'sysctl'],
                         [['sysctl','-n','net.ipv4.tcp_available_congestion_control']] +
                         [call for line in PARAMS for call in
                          (['sysctl','-n',line.split('=',1)[0]],['sysctl','-q','-w',line])])
        tool = function('install_backup_tool')
        self.assertIn('${GITHUB_RAW}/assets/backup/x-ui-backup.sh', tool)
        self.assertNotIn('mozaroc', tool)
        self.assertRegex(function('main'), r'    install_backup_tool \|\| \{ msg_err [^\n]*; exit 1; \}')
        download = Path(self.temp.name) / 'x-ui-backup.sh'
        download.write_text('#!/bin/bash\necho \"xui-backup:1 inspect backup-json lock-fd9\"\n')
        mock = ('backup_helper_compatible() { :; }; curl() { [[ "$*" == *"$GITHUB_RAW/assets/backup/x-ui-backup.sh"* ]] || return 9; '
                'cp "$DOWNLOAD" "${@: -1}"; }\nmsg_err() { echo "$*" >&2; }\n')
        install = relocated(function('backup_helper_path_safe')+'\n'+tool, self.root)
        result = subprocess.run(['bash', '-eu', '-c', mock + install + '\ninstall_backup_tool\n'],
                                env={**self.env, 'GITHUB_RAW': 'https://fixture.example/personal', 'PANEL_STAGE':self.temp.name, 'DOWNLOAD': str(download)},
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        binary = self.path('/usr/local/bin/x-ui-backup')
        self.assertEqual(binary.read_text(), download.read_text())
        self.assertEqual(stat.S_IMODE(binary.stat().st_mode), 0o755)
        # Failed downloads preserve an already installed executable.
        result = subprocess.run(['bash', '-eu', '-c', mock + install + '\ncurl() { return 22; }; install_backup_tool optional\n'],
                                env={**self.env, 'GITHUB_RAW': 'https://fixture.example/personal'},
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(binary.read_text(), download.read_text())

    def sandbox_archive(self):
        path = '/etc/systemd/system/x-ui.service.d/10-xui-sandbox.conf'
        local = self.path(path).with_name('20-local.conf')
        paths = ' '.join('-' + str(self.path(p)) for p in
                         ('/etc/x-ui', '/var/log/x-ui', '/usr/local/x-ui/bin', '/usr/local/x-ui'))
        sandbox = (f'[Service]\nReadWritePaths={paths}\nReadWriteDirectories={paths}\n'
                   'SystemCallFilter=@system-service\nSystemCallErrorNumber=EPERM\n')
        self.write(path, sandbox)
        local.write_text('[Service]\nNice=5\n')
        archive = self.backup()
        with tarfile.open(archive) as tar:
            self.assertIn(self.member(path), tar.getnames())
            self.assertFalse(any(name.endswith('/20-local.conf') for name in tar.getnames()))
        self.path(path).unlink()
        return archive, self.path(path), local, sandbox

    def test_updater_sandbox_round_trip_preserves_local_dropins(self):
        legacy = self.backup().rename(self.root/'without-sandbox.tar.gz')
        archive, path, local, sandbox = self.sandbox_archive()
        failed = self.run_tool('restore', archive, FAIL_HEALTH_SERVICE='mtr-backend', FAIL_ONCE='1')
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn('Previous managed state/service states restored and checked', failed.stderr)
        self.assertFalse(path.exists())
        self.assertEqual(local.read_text(), '[Service]\nNice=5\n')
        for index, source in enumerate((archive, archive, legacy)):
            result = self.run_tool('restore', source)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(path.read_text(), sandbox)
            self.assertEqual(local.read_text(), '[Service]\nNice=5\n')
            self.assertEqual(path.stat().st_nlink, 1)
            if index == 0:
                sandbox = '# Local comment\n' + sandbox
                path.write_text(sandbox)
        foreign = '[Service]\nEnvironment=XUI_DB_FOLDER=/other\n'
        path.write_text(foreign)
        result = self.run_tool('restore', archive)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(path.read_text(), foreign)

    def interrupt_sandbox(self, archive, fault):
        # Interpose only in the relocated script. Exercise the real copy destination
        # and the command creating the active name, including the original direct cp.
        source = self.script.read_text()
        injected = source
        if fault == 'early':
            anchor = '    snapshot_restore_target\n'
            self.assertEqual(source.count(anchor), 1)
            injected = source.replace(anchor, '    cp -aT -- "$STAGING/files$XUI_SANDBOX" "$XUI_SANDBOX"\n'+anchor)
        self.script.write_text(injected + r"""
sandbox_io() {
    local dest=${!#}
    if [[ $1 == cp && ${dest%/*} == "${XUI_SANDBOX%/*}" && $FAULT =~ ^[0-9]+$ ]]; then
        head -c "$FAULT" "$STAGING/files$XUI_SANDBOX" > "$dest"
        stat -c %s "$dest" > "$FIXTURE_ROOT/interrupted-size"
        kill -KILL "$BASHPID"
    fi
    if [[ $dest == "$XUI_SANDBOX" ]]; then
        case "$FAULT" in
            before) kill -KILL "$BASHPID" ;;
            identical) command cp -aT "$STAGING/files$XUI_SANDBOX" "$dest" ;;
            symlink) command ln -s 20-local.conf "$dest" ;;
        esac
        command "$@" || return 1
        if [[ $FAULT == after ]]; then kill -KILL "$BASHPID"; fi
    else
        command "$@"
    fi
}
cp() { sandbox_io cp "$@"; }
ln() { sandbox_io ln "$@"; }
""")
        try:
            return self.run_tool('restore', archive, FAULT=fault)
        finally:
            self.script.write_text(source)

    def test_interrupted_sandbox_publication_recovers_installation(self):
        for fault in ('0', '64', 'before', 'after'):
            with self.subTest(fault=fault):
                f = PersonalBackup('runTest')
                f.setUp()
                self.addCleanup(f.doCleanups)
                archive, path, local, sandbox = f.sandbox_archive()
                db = f.path('/etc/x-ui/x-ui.db')
                with sqlite3.connect(db) as connection:
                    connection.execute("INSERT INTO settings VALUES ('restore-crash', 'previous')")
                previous = db.read_bytes()
                states, enabled = f.root/'services.json', f.root/'enabled.json'
                states.write_text(json.dumps({**json.loads(states.read_text()), 'mtr-backend': 'inactive'}))
                enabled.write_text(json.dumps({**json.loads(enabled.read_text()), 'mtr-backend': False}))
                old = [json.loads(p.read_text()) for p in (states, enabled)]
                pending = f.path('/var/backups/x-ui/.restore-pending')
                result = f.interrupt_sandbox(archive, fault)
                self.assertEqual(result.returncode, -signal.SIGKILL)
                self.assertTrue(pending.exists())
                if fault.isdigit():
                    self.assertEqual((f.root/'interrupted-size').read_text().strip(), fault)
                active_size = path.stat().st_size if path.exists() else None
                if fault == 'after':
                    self.assertEqual(path.read_text(), sandbox)
                    source = f.script.read_text()
                    anchor = '        sync && write_restore_phase effects 0'
                    self.assertEqual(source.count(anchor), 1)
                    f.script.write_text(source.replace(anchor, '        kill -KILL "$$" "$BASHPID"\n'+anchor))
                    self.assertEqual(f.run_tool('backup').returncode, -signal.SIGKILL)
                    self.assertTrue(pending.read_text().startswith('rolling-back '))
                    self.assertFalse(path.exists())
                    f.script.write_text(source)
                (f.root/'commands').write_text('')
                recovered = f.run_tool('backup')
                self.assertNotEqual(recovered.returncode, 0)
                started = [s for s in ('nginx', 'x-ui') if ['systemctl', 'start', s] in f.commands()]
                self.assertIn('Interrupted Restore recovery completed and verified', recovered.stderr,
                              f'active bytes={active_size}, restarted={len(started)}/2')
                self.assertEqual(active_size, len(sandbox) if fault == 'after' else None)
                self.assertEqual(len(started), 2)
                self.assertNotIn(['systemctl', 'start', 'mtr-backend'], f.commands())
                self.assertEqual([json.loads(p.read_text()) for p in (states, enabled)], old)
                self.assertTrue(db.read_bytes() == previous)
                self.assertFalse(pending.exists())
                self.assertFalse(list(pending.parent.glob('.rollback-*')))
                self.assertEqual(list(path.parent.glob('*.conf')), [local])
                self.assertEqual(local.read_text(), '[Service]\nNice=5\n')
                self.assertNotIn('Backup completed', recovered.stdout)
                if fault == 'after':
                    f.check_manager_after_recovery(archive, path, sandbox)

    def check_manager_after_recovery(self, archive, path, expected):
        from test_manager import tty_run
        # Other root shards scan /proc for the production helper's basename.
        helper = '/usr/local/bin/fixture-backup'
        self.write(helper, self.script.read_text(), 0o755)
        manager = self.root/'menu.sh'
        source = relocated(INSTALLER.replace('/usr/local/bin/x-ui-backup', helper), self.root)
        source = source.replace(str(self.root)+'/proc/', '/proc/')
        source = source.replace('/run/3x-ui-auto-nginx', str(self.root/'run/3x-ui-auto-nginx'))
        manager.write_text(source.replace(' /usr ', ' '+str(self.root/'usr')+' '))
        code, output = tty_run(manager, b'1\n3\n1\n0\n0\n', timeout=60, env=self.env)
        self.assertEqual(code, 0)
        self.assertIn('Archive created and verified', output)
        self.assertEqual(len(list(archive.parent.glob('*.tar.gz'))), 2)
        code, output = tty_run(manager, b'1\n3\n3\n'+os.fsencode(archive)+b'\nn\nn\nYES\n', timeout=90, env=self.env)
        self.assertEqual(code, 0)
        self.assertIn('Restore: SUCCESS', output)
        self.assertEqual(path.read_text(), expected)
        self.assertFalse((archive.parent/'.restore-pending').exists())

    def test_sandbox_publication_preserves_conflicts_and_edits(self):
        for fault in ('early', 'identical', 'symlink', 'after'):
            with self.subTest(fault=fault):
                f = PersonalBackup('runTest')
                f.setUp()
                self.addCleanup(f.doCleanups)
                archive, path, local, sandbox = f.sandbox_archive()
                result = f.interrupt_sandbox(archive, fault)
                if fault == 'after':
                    self.assertEqual(result.returncode, -signal.SIGKILL)
                    path.write_text('# administrator edit\n'+sandbox)
                    result = f.run_tool('recover-restore')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Cannot roll back x-ui sandbox', result.stderr)
                self.assertIn('Changes are blocked', result.stderr)
                self.assertTrue((archive.parent/'.restore-pending').is_file())
                if fault == 'symlink':
                    self.assertEqual(os.readlink(path), local.name)
                else:
                    self.assertEqual(path.read_text(), ('# administrator edit\n' if fault == 'after' else '')+sandbox)
                self.assertEqual(local.read_text(), '[Service]\nNice=5\n')

    def test_archive_scope_permissions_and_active_service(self):
        archive = self.backup()
        self.assertEqual(stat.S_IMODE(archive.parent.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(archive.stat().st_mode), 0o600)
        if os.geteuid() == 0:
            self.assertEqual((archive.stat().st_uid, archive.stat().st_gid), (0, 0))
            self.assertEqual((archive.parent.stat().st_uid, archive.parent.stat().st_gid), (0, 0))
        with tarfile.open(archive) as tar:
            names = tar.getnames()
            for path in ('/etc/x-ui/x-ui.db', '/usr/local/x-ui/x-ui', '/usr/bin/x-ui',
                         '/etc/nginx/nginx.conf', '/root/cert/example.com/privkey.pem',
                         '/etc/systemd/system/mtr-backend.service', '/etc/sysctl.d/99-3x-ui-pro.conf'):
                self.assertIn(self.member(path), names)
            self.assertFalse(any('testfiles' in n or '/etc/ufw' in n or '/etc/cron.d' in n or '/etc/ssh' in n
                                 or '99-proms-network' in n for n in names))
            self.assertNotIn('managed-root-cron', names)
            self.assertIn(self.member('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx'), names)
            self.assertFalse(any('/var/www/acme/' in n for n in names))
            self.assertEqual(json.load(tar.extractfile('meta.json'))['format_version'], 3)
        calls = self.commands()
        stop = calls.index(['systemctl', 'stop', 'x-ui'])
        start = calls.index(['systemctl', 'start', 'x-ui'])
        later_copy = next(i for i, c in enumerate(calls) if c[0] == 'cp' and str(self.path('/etc/nginx')) in c)
        self.assertLess(stop, start)
        self.assertLess(start, later_copy)
        self.assertEqual(json.loads((self.root / 'services.json').read_text())['x-ui'], 'active')
        self.assertEqual(self.run_tool('list').returncode, 0)

    def test_interrupted_restore_replays_each_durable_phase(self):
        for phase in ('snapshot-incomplete', 'snapshot-ready', 'replacing', 'rolling-back', 'committed'):
            with self.subTest(phase=phase):
                f = PersonalBackup('runTest')
                f.setUp()
                self.addCleanup(f.doCleanups)
                archive = f.backup()
                store = f.path('/var/backups/x-ui')
                pending = store / '.restore-pending'
                database = f.path('/etc/x-ui/x-ui.db')
                with sqlite3.connect(database) as db:
                    db.execute("INSERT INTO settings VALUES ('restore-crash', 'previous')")
                previous = database.read_bytes()
                identity = database.stat().st_ino
                states = f.root / 'services.json'
                enabled = f.root / 'enabled.json'
                states.write_text(json.dumps(dict(json.loads(states.read_text()), **{'x-ui': 'inactive'})))
                enabled.write_text(json.dumps(dict(json.loads(enabled.read_text()), **{'mtr-backend': False})))
                old_states, old_enabled = map(lambda path: json.loads(path.read_text()), (states, enabled))
                source = f.script.read_text()
                anchors = {
                    'snapshot-incomplete': '    mkdir "$ROLLBACK_DIR/files" || die',
                    'snapshot-ready': '    write_restore_phase replacing 0 || die',
                    'replacing': '        mkdir -p "$(dirname "$path")"\n        if [[ -e "$source" ]]; then',
                    'committed': '    finish_committed_restore "$BACKUP_STORE/.restore-pending" || {',
                }
                anchor = anchors['replacing' if phase == 'rolling-back' else phase]
                self.assertEqual(source.count(anchor), 1)
                f.script.write_text(source.replace(anchor, '        kill -KILL "$BASHPID"\n' + anchor, 1))
                interrupted = f.run_tool('restore', archive)
                self.assertEqual(interrupted.returncode, -signal.SIGKILL, interrupted.stderr + interrupted.stdout)
                self.assertEqual(pending.stat().st_mode & 0o777, 0o600)
                saved_phase, rollback, *_ = pending.read_text().splitlines()[0].split()
                self.assertEqual(saved_phase, 'services' if phase.startswith('snapshot-') else
                                 'committed' if phase == 'committed' else 'replacing')
                snapshot = store / rollback
                self.assertEqual(snapshot.stat().st_mode & 0o777, 0o700)
                self.assertEqual((snapshot/'ready').exists(), phase != 'snapshot-incomplete')
                if phase in ('replacing', 'rolling-back'):
                    self.assertFalse(database.exists())
                if phase == 'rolling-back':
                    anchor = '        verify_restored_path "$path" ||'
                    f.script.write_text(source.replace(anchor, '        kill -KILL "$$" "$BASHPID"\n' + anchor, 1))
                    interrupted_again = f.run_tool('backup')
                    self.assertEqual(interrupted_again.returncode, -signal.SIGKILL, interrupted_again.stderr)
                    self.assertTrue(pending.read_text().startswith('rolling-back '))
                    self.assertEqual(database.read_bytes(), previous)
                    self.assertTrue((snapshot/'ready').is_file())
                f.script.write_text(source)
                (f.root/'commands').write_text('')
                recovered = f.run_tool('backup')
                self.assertNotEqual(recovered.returncode, 0)
                self.assertIn('Interrupted Restore recovery completed and verified', recovered.stderr)
                self.assertNotIn('Backup completed', recovered.stdout)
                self.assertFalse(pending.exists())
                self.assertFalse(snapshot.exists())
                if phase == 'committed':
                    kept, = store.glob('.previous-*')
                    self.assertEqual((kept / f.member('/etc/x-ui/x-ui.db')).read_bytes(), previous)
                    with sqlite3.connect(database) as db:
                        self.assertIsNone(db.execute("SELECT value FROM settings WHERE key='restore-crash'").fetchone())
                else:
                    self.assertEqual(database.read_bytes(), previous)
                    if phase.startswith('snapshot-'):
                        self.assertEqual(database.stat().st_ino, identity)
                    actual_states, actual_enabled = map(lambda path: json.loads(path.read_text()), (states, enabled))
                    self.assertEqual(actual_states, old_states)
                    self.assertEqual(actual_enabled, old_enabled)
                    self.assertNotIn(['systemctl', 'start', 'x-ui'], f.commands())

    def interrupt_restore(self, archive, anchor):
        source = self.script.read_text()
        self.assertEqual(source.count(anchor), 1)
        self.script.write_text(source.replace(anchor, '    kill -KILL "$BASHPID"\n' + anchor))
        try:
            result = self.run_tool('restore', archive, SCOPED_EFFECTS='1')
            self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr)
        finally:
            self.script.write_text(source)
        return archive.parent / '.restore-pending'

    def test_interrupted_path_change_blocks_backup_until_reconciled(self):
        from test_client_restore import restore, reader, FORMATS, ARCHIVED
        from unittest.mock import Mock, patch
        root=self.root
        (root/'var/lib').mkdir(exist_ok=True)
        self.write('/var/www/subpage/clash.yaml.tpl',(ROOT/'assets/clash/clash.yaml').read_text()
                   .replace('${DOMAIN}','example.com').replace('${SUB_PATH}','subscription'))
        panel=Mock()
        panel.request.side_effect=lambda *args,**kw:{'obj':{**FORMATS,**restore.local_settings(root)}}
        active={'x-ui':True,'nginx':True}
        def command(_,action,name):
            if action in ('start','stop'): active[name]=action=='start'
        with sqlite3.connect(root/restore.DB) as db:
            db.execute('ALTER TABLE settings ADD COLUMN id INTEGER')
            db.execute('UPDATE settings SET id=rowid')
        before=self.backup()
        for cut in ('database','first','second','start','reload'):
            with self.subTest(cut=cut), patch.object(restore,'service_active',side_effect=active.__getitem__), \
                    patch.object(restore,'candidate_nginx'), patch.object(restore,'run',side_effect=command):
                write=restore.atomic_write
                def save_file(path,*args):
                    if cut=='database': os.kill(os.getpid(),signal.SIGKILL)
                    write(path,*args)
                    if cut=='first' or (cut=='second' and path.name==restore.CLASH.name):
                        os.kill(os.getpid(),signal.SIGKILL)
                def fault(_,action,name):
                    command(_,action,name)
                    if action==cut: os.kill(os.getpid(),signal.SIGKILL)
                pid=os.fork()
                if not pid:
                    try:
                        with patch.object(restore,'atomic_write',save_file), patch.object(restore,'run',fault):
                            restore.apply_paths(root,reader,panel,'https://example.com',ARCHIVED,
                                                restore.local_settings(root),FORMATS,[])
                    finally: os._exit(3)
                self.assertEqual(os.waitpid(pid,0)[1],signal.SIGKILL)
                active['x-ui']=cut in ('start','reload')
                for op in (('backup','--json'),('restore',before)):
                    blocked=self.run_tool(*op)
                    self.assertNotEqual(blocked.returncode,0)
                    self.assertIn('[3]',blocked.stderr)
                self.assertEqual(set(before.parent.glob('*.tar.gz')),{before})
                self.assertEqual(self.run_tool('list').returncode,0)
                self.assertEqual(restore.recover_paths(root),[])
        after=self.backup()
        result=self.run_tool('restore',after)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_certbot_rechecks_each_destination_before_publication(self):
        # Interpose only on the fixture's cp. Change B after the bulk check,
        # either during the first copy or after preparing B itself.
        copy = self.root/'cp-during-restore'
        copy.write_text("""#!/bin/bash
set -eu
/bin/cp "$@"
[[ ${!#} == */.xui-cert-*/file && ${3##*/} == "$TRIGGER" ]] || exit 0
case $EVENT in
    parent)
        mv "$SECOND" "$SECOND.moved"
        ln -s "$SECOND.moved" "$SECOND" ;;
    reached) /bin/cp -aT -- "$EXPECTED" "$SECOND"; ln "$SECOND" "$SECOND.proof" ;;
    symlink) mv "${SECOND%/*}" "${SECOND%/*}.moved"; ln -s "${SECOND%/*}.moved" "${SECOND%/*}" ;;
    *) printf operator > "$SECOND" ;;
esac
""")
        copy.chmod(0o755)
        for mode in ('apply','rollback'):
            for event in ('before','first','second','delete','reached','symlink','unchanged','again','parent','kill'):
                with self.subTest(mode=mode,event=event), tempfile.TemporaryDirectory(dir=self.root) as directory:
                    work=Path(directory)
                    live=work/'live-root'
                    snapshot=work/'snapshot'
                    old=snapshot/'files'/live.relative_to('/')
                    new=snapshot/'files/certbot.next'
                    source,target=(old,new) if mode=='apply' else (new,old)
                    for base in (old,new,live):
                        (base/'renewal').mkdir(parents=True)
                        (base/'archive/a.test').mkdir(parents=True)
                        (base/'renewal/a.test.conf').write_text('lineage')
                    a,b=(('archive/a.test/cert1.pem','archive/a.test/privkey2.pem') if event=='delete'
                         else ('renewal/a.test.conf','renewal/b.test.conf'))
                    for base in (source,live):
                        for name in (a,b): (base/name).write_text('original')
                    (target/a).write_text('desired')
                    if event!='delete': (target/b).write_text('desired')
                    if event=='before': (live/b).write_text('operator')
                    if event=='unchanged': (live/b).write_text('desired')
                    if event=='parent':
                        (old/'archive/a.test').rmdir()
                        (old/'archive').rmdir()
                        (new/'archive/a.test/privkey3.pem').write_text('incoming')
                        if mode=='apply':
                            (live/'archive/a.test/privkey3.pem').write_text('incoming')
                    changed = live/('archive' if event=='parent' else a if event=='again' else b)
                    script=work/'helper'
                    script.write_text(self.script.read_text().replace(str(self.path('/etc/letsencrypt')),str(live)))
                    if event=='kill':
                        script.write_text(script.read_text().replace('prepared.replace(path)',
                            'prepared.replace(path); os.kill(os.getpid(), 9)'))
                    def execute(change):
                        return subprocess.run(['bash','-c','source "$1"; ROLLBACK_DIR=$2; reconcile_certbot "$3"',
                            'fixture',script,snapshot,mode],
                            env={**self.env,'REAL_CP':str(copy) if change else self.env['REAL_CP'],
                                 'SECOND':str(changed),'EXPECTED':str(target/b),'EVENT':event,
                                 'TRIGGER':Path(b if event in ('second','symlink','again') else a).name},
                            capture_output=True,text=True)
                    result=execute(event!='kill')
                    if event=='reached':
                        self.assertEqual(result.returncode,0,result.stderr)
                        self.assertTrue((live/b).samefile(str(live/b)+'.proof'))
                        continue
                    self.assertNotEqual(result.returncode,0)
                    if event=='kill':
                        self.assertIn(result.returncode,(-signal.SIGKILL,128+signal.SIGKILL))
                        self.assertEqual((live/a).read_text(),'desired')
                        self.assertEqual((live/b).read_text(),'original')
                        script.write_text(script.read_text().replace('; os.kill(os.getpid(), 9)',''))
                    elif event=='parent':
                        self.assertIn(str(changed),result.stderr)
                        self.assertTrue((changed/'a.test').exists())
                        changed.unlink()
                        changed.with_suffix('.moved').rename(changed)
                    elif event=='symlink':
                        self.assertIn(str((live/b).parent),result.stderr)
                        parent=(live/b).parent
                        self.assertTrue(parent.is_symlink())
                        parent.unlink()
                        parent.with_suffix('.moved').rename(parent)
                    else:
                        self.assertIn(str(changed),result.stderr)
                        self.assertEqual(changed.read_text(),'operator')
                        if event!='again':
                            self.assertEqual((live/a).read_text(),'original' if event=='before' else 'desired')
                        changed.write_text('desired' if event=='unchanged' else 'original')
                    for _ in range(2):
                        result=execute(False)
                        self.assertEqual(result.returncode,0,result.stderr)
                        self.assertEqual((live/a).read_text(),'desired')
                        self.assertEqual((live/b).exists(),event!='delete')
                        if event!='delete': self.assertEqual((live/b).read_text(),'desired')

    def test_certbot_distinguishes_live_names_and_numbered_archive_versions(self):
        cert=self.path('/etc/letsencrypt')
        versions=cert/'archive/example.com'
        versions.mkdir(parents=True,exist_ok=True)
        first=versions/'fullchain1.pem'
        first.write_text('incoming')
        archive=self.backup()
        link=versions/'privkey9.pem'
        link.symlink_to('operator.key')
        extras=[cert/'live/example.com/privkey2.pem', versions/'privkey.pem',
                cert/'accounts/other/private_key.json',cert/'renewal-hooks/deploy/personal']
        for early in (True,False):
            with self.subTest(early=early):
                first.write_text('previous')
                old=versions/'privkey12.pem'
                old.write_text('old version')
                for file in extras:
                    file.parent.mkdir(parents=True,exist_ok=True)
                    file.write_text('unchanged')
                if early:
                    self.interrupt_restore(archive,"    cleanup_adguard || die 'Cannot clean target")
                    for file in extras: file.unlink()
                else:
                    self.interrupt_restore(archive,"    stage 'Restoring saved service states'")
                    self.assertEqual(first.read_text(),'incoming')
                    self.assertFalse(old.exists())
                    for file in extras:
                        self.assertEqual(file.read_text(),'unchanged')
                        file.write_text('late edit')
                for _ in range(2):
                    result=self.run_tool('recover-restore')
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertEqual(first.read_text(),'previous')
                    self.assertEqual(old.read_text(),'old version')
                    for file in extras:
                        if early:self.assertFalse(file.exists())
                        else:self.assertEqual(file.read_text(),'late edit')
        result=self.run_tool('restore',archive)
        self.assertEqual(result.returncode,0,result.stderr)
        for file in extras:self.assertEqual(file.read_text(),'late edit')
        self.assertTrue(link.is_symlink())
        self.assertFalse(old.exists())
        self.assertEqual(first.read_text(),'incoming')
        first.unlink()
        first.symlink_to('operator.key')
        result=self.run_tool('restore',archive)
        self.assertNotEqual(result.returncode,0)
        self.assertIn(first.name,result.stderr)
        self.assertTrue(first.is_symlink())
        self.assertFalse((archive.parent/'.restore-pending').exists())

    def test_early_rollback_preserves_independent_certbot_files(self):
        archive = self.backup()
        for cut in ('early','after','retry'):
            with self.subTest(cut=cut):
                cert = self.path('/etc/letsencrypt')
                hooks = cert/'renewal-hooks/deploy'
                removed = hooks/'removed'
                removed.write_text('old')
                changed = [hooks/'operator',cert/'renewal/other.test.conf',cert/'archive/other.test/privkey1.pem']
                for file in changed:
                    file.parent.mkdir(parents=True,exist_ok=True)
                    file.write_text('before')
                own=cert/'renewal/example.com.conf'
                original = own.read_bytes()+b'\n# target\n'
                own.write_bytes(original)
                pending = self.interrupt_restore(archive, "    cleanup_adguard || die 'Cannot clean target" if cut=='early'
                                                 else "    stage 'Restoring saved service states'")
                if cut=='retry':
                    source=self.script.read_text()
                    anchor='            returned=$((returned + 1))'
                    self.script.write_text(source.replace(anchor,anchor+'\n            if (( returned == 3 )); then kill -KILL "$$" "$BASHPID"; fi'))
                    self.assertEqual(self.run_tool('recover-restore').returncode,-signal.SIGKILL)
                    self.script.write_text(source)
                removed.unlink()
                for file in [*changed,hooks/'new']: file.write_text(cut)
                result=self.run_tool('recover-restore')
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertFalse(pending.exists())
                self.assertEqual(own.read_bytes(),original)
                self.assertFalse(removed.exists())
                for file in [*changed,hooks/'new']: self.assertEqual(file.read_text(),cut)

    def test_certbot_rollback_keeps_conflict_and_snapshot(self):
        archive=self.backup()
        own=self.path('/etc/letsencrypt/renewal/example.com.conf')
        incoming=own.read_bytes()
        old=incoming+b'\n# target\n'
        own.write_bytes(old)
        pending=self.interrupt_restore(archive,"    stage 'Restoring saved service states'")
        own.write_text('independent')
        result=self.run_tool('recover-restore')
        self.assertNotEqual(result.returncode,0)
        self.assertIn(own.name,result.stderr)
        self.assertTrue(pending.exists())
        self.assertEqual(own.read_text(),'independent')
        own.write_bytes(incoming)
        self.assertEqual(self.run_tool('recover-restore').returncode,0)
        self.assertEqual(own.read_bytes(),old)

    def test_panel_pair_cannot_boot_mid_rollback(self):
        archive=self.backup()
        binary=self.path('/usr/local/x-ui/x-ui')
        binary.write_text('#!/bin/sh\necho different\n')
        pending=self.interrupt_restore(archive,"    stage 'Restoring saved service states'")
        source=self.script.read_text()
        anchor='            write_restore_phase rolling-back "$returned" || return 1'
        self.assertEqual(source.count(anchor),1)
        self.script.write_text(source.replace(anchor,anchor+'\n            if (( returned == 1 )); then kill -KILL "$$" "$BASHPID"; fi'))
        self.assertEqual(self.run_tool('recover-restore').returncode,-signal.SIGKILL)
        self.script.write_text(source)
        self.assertIn('v2.1',pending.read_text())
        self.assertFalse(os.access(binary,os.X_OK))
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            db.execute('pragma journal_mode=wal')
            db.execute("INSERT INTO clients VALUES ('late')")
            db.commit()
            self.assertEqual(self.run_tool('recover-restore').returncode,0)
        self.assertIn('different',binary.read_text())
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM clients WHERE uuid='late'").fetchone()[0],1)

    def test_committed_old_sysctl_proof_and_new_damage(self):
        revision=(ROOT/'tests/fresh/legacy-update-ref').read_text().strip()
        legacy=subprocess.check_output(['git','-c','safe.directory='+str(ROOT),'show',
                                       revision+':assets/backup/x-ui-backup.sh'],cwd=ROOT,text=True)
        for case in ('old','renamed','damaged'):
            with self.subTest(case=case):
                f=PersonalBackup('runTest')
                f.setUp()
                self.addCleanup(f.doCleanups)
                archive=f.backup()
                current=f.script.read_text()
                if case!='damaged':
                    old=relocated(legacy,f.root)
                    lock=re.search(r'^acquire_stack_lock\(\) \{.*?^\}',old,re.M|re.S)[0]
                    f.script.write_text(old.replace(lock,lock.replace(str(f.root)+'/proc','/proc').replace(
                        '/run/3x-ui-auto-nginx',str(f.root/'run/3x-ui-auto-nginx'))))
                pending=f.interrupt_restore(archive,'    finish_committed_restore "$BACKUP_STORE/.restore-pending" || {')
                f.script.write_text(current)
                snapshot,=archive.parent.glob('.rollback-*')
                if case=='damaged': f.arm_legacy_sysctl(snapshot)
                self.assertTrue((snapshot/'sysctl.changed').exists())
                if case=='renamed': snapshot.rename(snapshot.with_name(snapshot.name.replace('.rollback-','.previous-')))
                if case=='damaged': (snapshot/'sysctl.after').unlink()
                with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                    db.execute("INSERT INTO clients VALUES ('late')")
                (f.root/'commands').write_text('')
                if case == 'renamed':
                    manager=f.root/'manager.sh'
                    manager.write_text(relocated(INSTALLER,f.root).replace(str(f.root)+'/proc/','/proc/')
                        .replace('/run/3x-ui-auto-nginx',str(f.root/'run/3x-ui-auto-nginx'))
                        .replace(' /usr ', ' '+str(f.root/'usr')+' '))
                    f.write('/usr/local/bin/x-ui-backup',current,0o755)
                    command=['bash','-c','source "$1"; pin_project_source() { return 69; }; acquire_stack_lock','fixture',manager]
                    first=subprocess.run(command,env=f.env,text=True,capture_output=True)
                    self.assertEqual(first.returncode,1)
                    self.assertFalse(pending.exists(),first.stderr)
                    result=subprocess.run(command,env=f.env,text=True,capture_output=True)
                else:
                    result=f.run_tool('recover-restore')
                self.assertEqual(result.returncode==0,case!='damaged',result.stderr)
                self.assertEqual(pending.exists(),case=='damaged')
                self.assertEqual(len(list(archive.parent.glob('.previous-*'))),int(case!='damaged'))
                self.assertFalse(any(c[0] in ('sysctl','cp') for c in f.commands()))
                with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                    self.assertEqual(db.execute('SELECT count(*) FROM clients').fetchone()[0],2)

    def test_failed_effect_retries_preserve_foreign_changes(self):
        archive = self.backup()
        (self.root/'crontab').write_text(CRON+'\n')
        pending = self.interrupt_restore(archive, "    stage 'Restoring saved service states'")
        result = self.run_tool('recover-restore', FAIL_CRON_WRITE='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('crontab', result.stderr)
        self.assertTrue(pending.exists())
        hook = '/etc/letsencrypt/renewal-hooks/deploy/third-party'
        self.write(hook, 'keep')
        self.write('/etc/ufw/user.rules', 'administrator')
        result = self.run_tool('recover-restore')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.path('/etc/ufw/user.rules').read_text(), 'administrator')
        self.assertEqual(self.path(hook).read_text(), 'keep')

    def test_ufw_changed_before_rollback_is_not_overwritten(self):
        archive = self.backup()
        self.interrupt_restore(archive, "    stage 'Restoring saved service states'")
        self.write('/etc/ufw/user.rules', 'administrator')
        result = self.run_tool('recover-restore')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('user.rules', result.stderr)
        self.assertEqual(self.path('/etc/ufw/user.rules').read_text(), 'administrator')

    def test_retry_after_service_failure_preserves_late_writes(self):
        for mode, failure in (('delete', 'certbot.timer'), ('wal', 'nginx'), ('wal', 'mtr-backend'),
                              ('wal', 'kill'), ('delete', 'check'), ('delete', 'retire'), ('wal', 'sync')):
            with self.subTest(mode=mode, failure=failure):
                f = PersonalBackup('runTest')
                f.setUp()
                self.addCleanup(f.doCleanups)
                archive = f.backup()
                pending = f.interrupt_restore(archive, "    stage 'Restoring saved service states'")
                source = f.script.read_text()
                f.script.write_text(source + """
systemctl() {
    if [[ $1 == start && $2 == "$FAIL" ]]; then return 1; fi
    command systemctl "$@" || return $?
    if [[ $1 == start && $2 == x-ui && $FAIL == kill ]]; then kill -KILL "$$" "$BASHPID"; fi
}
sync() {
    if [[ $FAIL == sync && $# == 0 ]] && systemctl is-active --quiet x-ui; then return 1; fi
    command sync "$@"
}
rm() {
    if [[ ${!#} == */.restore-pending && $FAIL == retire ]]; then return 1; fi
    command rm "$@"
}
""")
                result = f.run_tool('backup', FAIL=failure, FAIL_HEALTH_SERVICE='nginx' if failure == 'check' else '')
                self.assertNotEqual(result.returncode, 0)
                self.assertTrue(pending.exists(), result.stderr)
                f.script.write_text(source)
                for path in ('/etc/letsencrypt/renewal-hooks/deploy/independent',
                             '/etc/ufw/user.rules', '/etc/nginx/late.conf', '/crontab'):
                    f.write(path, 'independent')
                db = sqlite3.connect(f.path('/etc/x-ui/x-ui.db'))
                try:
                    db.execute('pragma journal_mode=' + mode)
                    db.execute("UPDATE clients SET uuid='edited'")
                    db.execute("INSERT INTO clients VALUES ('added')")
                    if mode == 'wal':
                        db.execute("DELETE FROM clients WHERE uuid='edited'")
                    db.commit()
                    result = f.run_tool('recover-restore')
                    self.assertEqual(result.returncode, 0, result.stderr)
                finally:
                    db.close()
                with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as check:
                    self.assertEqual(check.execute("SELECT count(*) FROM clients WHERE uuid IN ('added','edited')").fetchone()[0],
                                     1 if mode == 'wal' else 2)
                for path in ('/etc/letsencrypt/renewal-hooks/deploy/independent',
                             '/etc/ufw/user.rules', '/etc/nginx/late.conf', '/crontab'):
                    self.assertEqual(f.path(path).read_text(), 'independent')
                self.assertFalse(pending.exists())

    def test_interrupted_incoming_or_legacy_restore_retains_both_pairs(self):
        for legacy in ('', 'replacing', 'rolling-back'):
            with self.subTest(legacy=legacy):
                f = PersonalBackup('runTest')
                f.setUp()
                self.addCleanup(f.doCleanups)
                archive = f.backup()
                f.write('/etc/x-ui/before', 'original')
                pending = f.interrupt_restore(archive, '    check_health\n')
                snapshot, = archive.parent.glob('.rollback-*')
                if legacy:
                    lines = pending.read_text().splitlines()
                    lines[0] = legacy + ' ' + snapshot.name
                    pending.write_text('\n'.join(lines) + '\n')
                database = f.path('/etc/x-ui/x-ui.db')
                db = sqlite3.connect(database)
                try:
                    db.execute('pragma journal_mode=wal')
                    db.execute("INSERT INTO clients VALUES ('later')")
                    db.commit()
                    result = f.run_tool('recover-restore')
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('WAL', result.stderr)
                    self.assertTrue(Path(str(database)+'-wal').exists())
                    self.assertTrue(pending.exists())
                    self.assertTrue((snapshot / f.member('/etc/x-ui/before')).exists())
                    self.assertFalse(f.path('/etc/x-ui/before').exists())
                finally:
                    db.close()

    def test_restore_stops_active_panel_even_when_cat_fails(self):
        archive = self.backup()
        (self.root/'commands').write_text('')
        self.script.write_text(self.script.read_text()+"""
systemctl() {
    if [[ $1 == cat && $2 == x-ui ]]; then return 1; fi
    command systemctl "$@"
}
""")
        result = self.run_tool('restore', archive)
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.commands()
        self.assertIn(['systemctl', 'stop', 'x-ui'], calls)
        self.assertLess(calls.index(['systemctl', 'stop', 'x-ui']),
                        next(i for i,c in enumerate(calls) if c[0]=='cp' and '.rollback-' in c[-1]))

    def test_backup_signals_resume_only_active_units(self):
        source=self.script.read_text()
        for interrupt in ('INT','TERM'):
            with self.subTest(interrupt=interrupt):
                self.script.write_text(source+"""
systemctl() {
    command systemctl "$@" || return $?
    if [[ $* == 'stop x-ui' ]]; then kill "-$INTERRUPT" "$BASHPID"; fi
}
""")
                result=self.run_tool('backup',INTERRUPT=interrupt)
                self.assertEqual(result.returncode,128+getattr(signal,'SIG'+interrupt),result.stderr)
                for unit in ('x-ui','certbot.timer'):
                    self.assertEqual(json.loads((self.root/'services.json').read_text())[unit], 'active')
                self.assertFalse(self.path('/var/backups/x-ui/.restore-pending').exists())
                self.assertFalse(list(self.path('/var/backups/x-ui').glob('*.tar.gz')))

    def test_previous_backup_journal_respects_current_policy(self):
        store=self.path('/var/backups/x-ui')
        store.mkdir(parents=True,mode=0o700)
        self.write('/var/backups/x-ui/.restore-pending','backup 1 0 1\n',0o600)
        (self.root/'enabled.json').write_text(json.dumps({'x-ui':True,'certbot.timer':False}))
        (self.root/'services.json').write_text(json.dumps({'x-ui':'inactive','certbot.timer':'inactive'}))
        result=self.run_tool('recover-restore')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads((self.root/'services.json').read_text()),{'x-ui':'active','certbot.timer':'inactive'})
        self.assertIn('disabled',result.stderr)
        self.assertFalse((store/'.restore-pending').exists())

    def backup_with_agh(self):
        from test_adguard_backup import AdGuardBackup
        host=AdGuardBackup('runTest')
        host.setUp()
        self.addCleanup(host.doCleanups)
        host.install_fixture()
        return host

    def test_previous_backup_journal_rechecks_only_paused_agh(self):
        host=self.backup_with_agh()
        f=host.fixture
        store=f.path('/var/backups/x-ui')
        store.mkdir(parents=True,mode=0o700)
        pending=store/'.restore-pending'
        host.install_override()
        (host.root/'commands').write_text('')
        # Without a recorded pause the independent AGH is outside recovery.
        f.write('/var/backups/x-ui/.restore-pending','backup 1 0 1\n',0o600)
        self.assertEqual(f.run_tool('recover-restore').returncode,0)
        self.assertFalse(pending.exists())
        self.assertFalse(any(c[0]=='systemctl' and c[-1]=='AdGuardHome' for c in f.commands()))
        f.write('/var/backups/x-ui/.restore-pending','backup 1 1 1\n',0o600)
        states=host.root/'services.json'
        states.write_text(json.dumps(dict.fromkeys(('certbot.timer','x-ui','AdGuardHome'),'inactive')))
        result=f.run_tool('recover-restore')
        self.assertEqual((result.returncode,pending.exists(),host.agh_actions()),(1,True,[]))
        self.assertIn('ExecStart',result.stderr)
        self.assertEqual(pending.read_text(),'backup 0 1 0\n')
        self.assertEqual(json.loads(states.read_text()),{'x-ui':'active','certbot.timer':'active','AdGuardHome':'inactive'})
        # Old records have no proof that the originally active unit was disabled.
        host.set_agh_state('enabled.json',False)
        result=f.run_tool('recover-restore')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('Start skipped',result.stderr)
        self.assertFalse(pending.exists())
        self.assertEqual(host.agh_actions(),[])

    def check_xui_copy_policy(self, active, enabled, change, interrupt):
        states, flags = self.root/'services.json', self.root/'enabled.json'
        initial = {**json.loads(states.read_text()), 'x-ui': active}
        policy = {**json.loads(flags.read_text()), 'x-ui': enabled}
        states.write_text(json.dumps(initial))
        flags.write_text(json.dumps(policy))
        self.script.write_text(self.script.read_text().replace('collect_path() {', '''collect_path() {
    if [[ $1 == "$FIXTURE_ROOT/usr/local/x-ui" ]]; then
        case "$CHANGE" in
            disable) systemctl disable x-ui ;;
            now) systemctl disable --now x-ui ;;
        esac
        if [[ -n "$INTERRUPT" ]]; then kill -s "$INTERRUPT" "$BASHPID"; fi
    fi'''))
        (self.root/'commands').write_text('')
        store = self.path('/var/backups/x-ui')
        pending = store/'.restore-pending'
        result = self.run_tool('backup', CHANGE=change, INTERRUPT=interrupt)
        if interrupt:
            self.assertEqual(result.returncode, -signal.SIGKILL if interrupt == 'KILL' else 143)
            self.assertNotIn('Backup completed', result.stdout)
            self.assertFalse(list(store.glob('*.tar.gz')) or list(store.glob('*.partial')))
            if interrupt == 'KILL':
                self.assertTrue(pending.read_text().startswith('backup '))
                result = self.run_tool('recover-restore')
                self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            archive, = store.glob('*.tar.gz')
            self.assertEqual(stat.S_IMODE(archive.stat().st_mode), 0o600)
            self.assertEqual(self.run_tool('inspect', archive).returncode, 0)
        self.assertFalse(pending.exists())
        calls = self.commands()
        start = ['systemctl', 'start', 'x-ui']
        stop = ['systemctl', 'stop', 'x-ui']
        timer = ['systemctl', 'start', 'certbot.timer']
        self.assertEqual(calls.count(stop), int(active == 'active'))
        self.assertEqual(calls.count(start), int(active == 'active' and not change))
        self.assertEqual(calls.count(timer), 1)
        if change:
            command = ['systemctl', 'disable', *(['--now'] if change == 'now' else []), 'x-ui']
            self.assertLess(calls.index(stop), calls.index(command))
            self.assertIn('x-ui (disabled)', result.stderr)
            self.assertIn('Start skipped', result.stderr)
            initial['x-ui'], policy['x-ui'] = 'inactive', False
        self.assertEqual(json.loads(states.read_text()), initial)
        self.assertEqual(json.loads(flags.read_text()), policy)
        if not interrupt:
            def copied(path):
                return next(i for i,c in enumerate(calls) if c[0] == 'cp' and str(self.path(path)) in c)
            if start in calls:
                self.assertLess(copied('/usr/bin/x-ui'), calls.index(start))
                self.assertLess(calls.index(start), copied('/etc/nginx'))
            if 'AdGuardHome' in initial:
                paused = calls.index(['systemctl', 'stop', 'AdGuardHome'])
                if start in calls:
                    self.assertLess(calls.index(start), paused)
                self.assertLess(paused, copied('/opt/AdGuardHome'))
                resumed = calls.index(['systemctl', 'start', 'AdGuardHome'])
                self.assertLess(copied('/opt/AdGuardHome'), resumed)
                self.assertLess(resumed, calls.index(timer))
            self.assertLess(calls.index(timer), next(i for i,c in enumerate(calls) if c[:2] == ['tar','-czf']))
        elif 'AdGuardHome' in initial:
            self.assertNotIn(['systemctl', 'stop', 'AdGuardHome'], calls)

    def test_xui_policy_during_runtime_copy(self):
        self.check_xui_copy_matrix(with_agh=False)

    def check_xui_copy_matrix(self, with_agh):
        for active, enabled, change in (('active', True, 'disable'), ('active', True, 'now'),
                                        ('active', True, ''), ('active', False, ''),
                                        ('inactive', True, ''), ('inactive', False, '')):
            for interrupt in ('', 'TERM', 'KILL'):
                with self.subTest(active=active, enabled=enabled, change=change, interrupt=interrupt):
                    if with_agh:
                        f = self.backup_with_agh().fixture
                    else:
                        f = PersonalBackup('runTest')
                        f.setUp()
                        self.addCleanup(f.doCleanups)
                    f.check_xui_copy_policy(active, enabled, change, interrupt)

    def test_crashed_backup_observes_changed_enablement(self):
        for service in ('certbot.timer','x-ui','AdGuardHome'):
            for policy in ('disabled','changed','masked','not-found'):
                with self.subTest(service=service,policy=policy):
                    host=self.backup_with_agh()
                    f=host.fixture
                    states=f.root/'services.json'
                    enabled=f.root/'enabled.json'
                    enabled.write_text(json.dumps({**json.loads(enabled.read_text()),service:policy!='disabled'}))
                    f.script.write_text(f.script.read_text()+"""
systemctl() {
    if [[ $1 == is-enabled && ${!#} == "$UNIT" && -n ${POLICY:-} ]]; then echo "$POLICY"; return 1; fi
    command systemctl "$@" || return $?
    if [[ $1 == stop && $2 == "$UNIT" ]]; then kill -KILL "$BASHPID"; fi
}
""")
                    result=f.run_tool('backup',UNIT=service)
                    self.assertEqual(result.returncode,-signal.SIGKILL,result.stderr)
                    enabled.write_text(json.dumps({**json.loads(enabled.read_text()),service:False}))
                    if service=='AdGuardHome' and policy!='disabled':
                        host.install_override()
                    result=f.run_tool('recover-restore',UNIT=service,POLICY=policy if policy in ('masked','not-found') else '')
                    if policy!='disabled':
                        self.assertIn('Start skipped',result.stderr)
                    self.assertFalse(f.path('/var/backups/x-ui/.restore-pending').exists())
                    self.assertEqual(result.returncode,0,result.stderr)
                    self.assertFalse(json.loads(enabled.read_text())[service])
                    self.assertEqual(json.loads(states.read_text())[service],'active' if policy=='disabled' else 'inactive')

    def test_backup_sigkill_recovers_only_paused_services(self):
        for service in ('certbot.timer', 'x-ui', 'AdGuardHome'):
            with self.subTest(service=service):
                f = self.backup_with_agh().fixture
                states = f.root / 'services.json'
                f.script.write_text(f.script.read_text()+"""
systemctl() {
    command systemctl "$@" || return $?
    if [[ $1 == stop && $2 == "${KILL_STOP:-}" ]]; then kill -KILL "$BASHPID"; fi
}
""")
                result = f.run_tool('backup', KILL_STOP=service)
                self.assertEqual(result.returncode, -signal.SIGKILL, result.stderr)
                self.assertEqual(json.loads(states.read_text())[service], 'inactive')
                if service == 'AdGuardHome':
                    states.write_text(json.dumps({**json.loads(states.read_text()), 'x-ui': 'inactive'}))
                result = f.run_tool('backup', FAIL_TIMER_OPERATION='start')
                self.assertNotEqual(result.returncode, 0)
                result = f.run_tool('backup')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('Run the requested command again', result.stderr)
                self.assertEqual(json.loads(states.read_text())[service], 'active')
                if service == 'AdGuardHome':
                    self.assertEqual(json.loads(states.read_text())['x-ui'], 'inactive')
                self.assertFalse(list(f.path('/var/backups/x-ui').glob('*.tar.gz')))

    def test_interrupted_restore_retains_unverified_recovery_materials(self):
        archive = self.backup()
        source = self.script.read_text()
        store = self.path('/var/backups/x-ui')
        pending = store / '.restore-pending'
        anchor = '        mkdir -p "$(dirname "$path")"\n        if [[ -e "$source" ]]; then'
        self.assertEqual(source.count(anchor), 1)
        self.script.write_text(source.replace(anchor, '        kill -KILL "$BASHPID"\n' + anchor, 1))
        interrupted = self.run_tool('restore', archive)
        self.assertEqual(interrupted.returncode, -signal.SIGKILL, interrupted.stderr + interrupted.stdout)
        self.script.write_text(source)
        original = pending.read_bytes()
        snapshot, = store.glob('.rollback-*')
        ready = snapshot/'ready'
        previous_file = snapshot / self.member('/etc/x-ui/x-ui.db')
        for command, damage, message in (
            (('backup',), ready, 'snapshot incomplete'),
            (('restore', archive), snapshot, 'snapshot missing or unsafe'),
            (('backup',), previous_file, 'snapshot failed integrity check'),
        ):
            with self.subTest(message=message):
                moved = damage.with_name(damage.name+'.saved')
                parent_times = damage.parent.stat()
                damage.rename(moved)
                if damage == previous_file:
                    damage.write_bytes(b'corrupted fixture')
                result = self.run_tool(*command)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertIn('Changes are blocked', result.stderr)
                self.assertIn(str(snapshot), result.stderr)
                self.assertEqual(pending.read_bytes(), original)
                self.assertTrue(moved.exists())
                self.assertFalse(self.path('/etc/x-ui/x-ui.db').exists())
                moved.replace(damage)
                os.utime(damage.parent, ns=(parent_times.st_atime_ns, parent_times.st_mtime_ns))
        failed = self.run_tool('restore', archive, FAIL_TIMER_OPERATION='start')
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn('Cannot verify certbot.timer is active', failed.stderr)
        self.assertIn('Changes are blocked', failed.stderr)
        self.assertTrue(pending.read_text().startswith('services '))
        self.assertTrue(ready.is_file())
        self.assertTrue(previous_file.is_file())
        for args in (('list',), ('inspect', archive)):
            result = self.run_tool(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
        resumed = self.run_tool('backup')
        self.assertNotEqual(resumed.returncode, 0)
        self.assertIn('Interrupted Restore recovery completed and verified', resumed.stderr)
        self.assertFalse(pending.exists())
        self.assertFalse(snapshot.exists())

    def test_same_host_restore_keeps_existing_cutover_snapshots(self):
        archive = self.backup()
        database = self.path('/etc/x-ui/x-ui.db')
        store = self.path('/var/backups/x-ui')
        previous = set(store.glob('.previous-*'))
        snapshots = {}
        for value in ('first-late-write', 'second-late-write'):
            with sqlite3.connect(database) as db:
                db.execute("INSERT INTO settings(key,value) VALUES('restore-fixture',?)", (value,))
            result = self.run_tool('restore', archive)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertFalse((store / '.restore-pending').exists())
            kept, = set(store.glob('.previous-*')) - previous
            previous.add(kept)
            self.assertEqual(kept.stat().st_mode & 0o777, 0o700)
            snapshots[kept / self.member('/etc/x-ui/x-ui.db')] = value
            with sqlite3.connect(database) as db:
                self.assertIsNone(db.execute("SELECT value FROM settings WHERE key='restore-fixture'").fetchone())
        self.assertEqual(set(store.glob('.previous-*')), previous)
        for path, value in snapshots.items():
            self.assertTrue(path.is_file())
            with sqlite3.connect(path.as_uri() + '?mode=ro', uri=True) as db:
                self.assertEqual(db.execute("SELECT value FROM settings WHERE key='restore-fixture'").fetchone(),
                                 (value,))

    def test_service_states_survive_backup_and_repeated_restore(self):
        for service, active, enabled in (('x-ui','inactive',True), ('x-ui','active',False),
                ('x-ui','failed',False), ('nginx','inactive',False),
                ('mtr-backend','inactive',False), ('certbot.timer','inactive',False)):
            with self.subTest(service=service,active=active,enabled=enabled):
                f=PersonalBackup('runTest');f.setUp();self.addCleanup(f.doCleanups)
                states=json.loads((f.root/'services.json').read_text());states[service]=active
                flags=json.loads((f.root/'enabled.json').read_text());flags[service]=enabled
                (f.root/'services.json').write_text(json.dumps(states))
                (f.root/'enabled.json').write_text(json.dumps(flags))
                with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                    expected={name:db.execute('SELECT * FROM "'+name+'" ORDER BY rowid').fetchall()
                        for name, in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                archive=f.backup(DEAD_XRAY='1',FAIL_ACME='1',FAIL_NGINX='1')
                original=archive.read_bytes();digest=hashlib.sha256(original).digest()
                self.assertEqual(json.loads((f.root/'services.json').read_text()),states)
                for _ in range(2):
                    (f.root/'services.json').write_text(json.dumps({name:'active' for name in flags} | {'certbot.service':'inactive'}))
                    (f.root/'enabled.json').write_text(json.dumps({name:True for name in flags}))
                    (f.root/'commands').write_text('')
                    result=f.run_tool('restore',archive,DEAD_XRAY='1',FAIL_ACME='1',FAIL_VISION_TLS='1')
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    restored=json.loads((f.root/'services.json').read_text())
                    for name,state in states.items():
                        self.assertEqual(restored.get(name,'inactive'),'inactive' if state=='failed' else state)
                    self.assertEqual(json.loads((f.root/'enabled.json').read_text()),flags)
                    if active!='active':self.assertNotIn(['systemctl','start',service],f.commands())
                    self.assertFalse(any(c[0] == 'curl' for c in f.commands()))
                    for call in f.commands():
                        if call[0] == 'ss':
                            self.assertEqual(call, ['ss','-H','-ltnp','sport = :10002'])
                    if states['x-ui'] != 'active':
                        self.assertFalse(any(c[0] == 'ss' for c in f.commands()))
                    with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                        self.assertEqual(db.execute('PRAGMA quick_check').fetchone()[0],'ok')
                        self.assertEqual({name:db.execute('SELECT * FROM "'+name+'" ORDER BY rowid').fetchall()
                            for name in expected},expected)
                    self.assertEqual(archive.read_bytes(),original)
                    self.assertEqual(hashlib.sha256(archive.read_bytes()).digest(),digest)
                with tarfile.open(archive) as saved:
                    meta=json.load(saved.extractfile('meta.json'))
                self.assertEqual(meta['format_version'],3)
                self.assertEqual(meta['service_states'],{name:{'active':states[name],'enabled':value} for name,value in flags.items()})
                if service=='x-ui' and active=='inactive':
                    target={name:'active' for name in flags} | {'certbot.service':'inactive'}
                    target_enabled={name:name=='certbot.timer' for name in flags}
                    (f.root/'services.json').write_text(json.dumps(target))
                    (f.root/'enabled.json').write_text(json.dumps(target_enabled))
                    f.write('/etc/x-ui/target-only','previous target')
                    result=f.run_tool('restore',archive,FAIL_HEALTH_SERVICE='mtr-backend',FAIL_ONCE='1')
                    self.assertNotEqual(result.returncode,0,result.stdout+result.stderr)
                    self.assertNotIn('Restore completed successfully.',result.stdout)
                    self.assertTrue((f.root/'fault-used').exists(),'Intended service-health fault was not reached')
                    self.assertEqual(f.path('/etc/x-ui/target-only').read_text(),'previous target')
                    self.assertEqual(json.loads((f.root/'services.json').read_text()),target)
                    self.assertEqual(json.loads((f.root/'enabled.json').read_text()),target_enabled)
                    self.assertIn('Previous managed state/service states restored and checked',result.stderr)
                    self.assertFalse(list(f.path('/var/backups/x-ui').glob('.rollback-*')))
                    self.assertEqual(archive.read_bytes(),original)

    def test_service_metadata_rejects_invalid_state_before_target_mutation(self):
        archive=self.backup()
        valid={name:{'active':'active','enabled':True} for name in ('x-ui','nginx','mtr-backend','certbot.timer')}
        for bad in (None, [], {}, {**valid,'ssh':{'active':'active','enabled':True}},
                    {**valid,'x-ui':{'active':'activating','enabled':True}},
                    {**valid,'x-ui':{'active':'active','enabled':'false'}},
                    {**valid,'x-ui':{'active':'active','enabled':True,'command':'arbitrary'}}):
            with self.subTest(metadata=bad):
                candidate=self.changed_archive(archive,metadata={'service_states':bad})
                before=self.path('/etc/x-ui/x-ui.db').read_bytes()
                states=(self.root/'services.json').read_bytes();enabled=(self.root/'enabled.json').read_bytes()
                (self.root/'commands').write_text('')
                result=self.run_tool('restore',candidate)
                self.assertNotEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertIn('service-state metadata',result.stderr)
                self.assertEqual(self.path('/etc/x-ui/x-ui.db').read_bytes(),before)
                self.assertEqual((self.root/'services.json').read_bytes(),states)
                self.assertEqual((self.root/'enabled.json').read_bytes(),enabled)
                self.assertFalse(any(c[:2]==['systemctl','stop'] for c in self.commands()))

    def test_legacy_v3_without_service_metadata_keeps_original_startup_contract(self):
        archive=self.changed_archive(self.backup(),omit_metadata=('service_states',))
        with tarfile.open(archive) as saved:self.assertNotIn('service_states',json.load(saved.extractfile('meta.json')))
        original=archive.read_bytes()
        (self.root/'services.json').write_text(json.dumps({'certbot.service':'inactive'}))
        (self.root/'enabled.json').write_text('{}')
        result=self.run_tool('restore',archive)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        states=json.loads((self.root/'services.json').read_text());enabled=json.loads((self.root/'enabled.json').read_text())
        for name in ('x-ui','nginx','mtr-backend','certbot.timer'):
            self.assertEqual(states[name],'active');self.assertIs(enabled[name],True)
        self.assertEqual(archive.read_bytes(),original)

    def test_recreatable_cert_links_are_optional_but_original_data_is_required(self):
        for name in ('fullchain.pem','privkey.pem'):self.path('/root/cert/example.com/'+name).unlink()
        archive=self.backup();result=self.run_tool('restore',archive)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        for name in ('fullchain.pem','privkey.pem'):self.assertTrue(self.path('/root/cert/example.com/'+name).is_file())
        self.path('/usr/bin/x-ui').unlink()
        result=self.run_tool('backup')
        self.assertNotEqual(result.returncode,0);self.assertIn('Required managed path is missing',result.stderr)
        self.assertNotIn('Backup completed successfully.',result.stdout)

    def test_inactive_service_is_not_started(self):
        state = self.root / 'services.json'
        services=json.loads(state.read_text());services['x-ui']='inactive';state.write_text(json.dumps(services))
        self.backup()
        self.assertNotIn(['systemctl', 'start', 'x-ui'], self.commands())
        self.assertNotIn(['systemctl', 'stop', 'x-ui'], self.commands())
        self.assertEqual(json.loads(state.read_text())['x-ui'], 'inactive')

    def test_incomplete_final_archive_is_not_kept(self):
        result = self.run_tool('backup', CORRUPT_ARCHIVE='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('Backup completed successfully.', result.stdout)
        self.assertEqual(list(self.path('/var/backups/x-ui').iterdir()), [])
        self.assertEqual(json.loads((self.root / 'services.json').read_text())['x-ui'], 'active')

    def test_backup_failures_restore_service_and_remove_archive(self):
        for failure in ('collection', 'database'):
            with self.subTest(failure=failure):
                if failure == 'database':
                    self.path('/etc/x-ui/x-ui.db').write_bytes(b'corrupt')
                result = self.run_tool('backup', FAIL_COPY='1' if failure == 'collection' else '')
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('Backup completed successfully.', result.stdout)
                self.assertEqual(json.loads((self.root / 'services.json').read_text())['x-ui'], 'active')
                self.assertIn(['systemctl', 'start', 'x-ui'], self.commands())
                self.assertEqual(list(self.path('/var/backups/x-ui').iterdir()), [])

    def test_restore_accepts_managed_dev_null_error_log_with_real_nginx(self):
        import hashlib
        self.assertTrue(os.environ.get('NGINX_BIN'), 'This regression requires real nginx -t')
        config = self.path('/etc/nginx/nginx.conf')
        original = config.read_text().replace('error_log stderr;', 'error_log /dev/null crit;')
        config.write_text(original)
        archive = self.backup()
        digest = hashlib.sha256(archive.read_bytes()).digest()
        result = self.run_tool('restore', archive)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual(config.read_text(), original, 'Preflight must only change its private nginx representation')
        self.assertEqual(hashlib.sha256(archive.read_bytes()).digest(), digest)

    def test_restore_preflight_rejects_before_replacement(self):
        archive = self.backup()
        corrupt = Path(self.temp.name) / 'corrupt.tar.gz'
        corrupt.write_bytes(b'not gzip')
        cases = [(corrupt, {}), (archive, {'format_version': 1}), (archive, {'format_version': 2}), (archive, {'os_id': 'other'}),
                 (archive, {'os_version': '99'}), (archive, {'arch': 'other'})]
        cases.append((self.changed_archive(archive, omit=self.member('/usr/local/x-ui/bin/xray-linux-amd64')), {}))
        unsafe_location = self.path('/etc/nginx/input.tar.gz')
        shutil.copy2(archive, unsafe_location)
        cases.append((unsafe_location, {}))
        marker = self.path('/etc/x-ui/preserved')
        marker.write_text('untouched')
        pending = self.path('/var/backups/x-ui/.restore-pending')
        for file, meta in cases:
            with self.subTest(metadata=meta, file=file.name):
                (self.root / 'commands').write_text('')
                candidate = self.changed_archive(file, metadata=meta) if meta else file
                result = self.run_tool('restore', candidate)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(marker.read_text(), 'untouched')
                self.assertFalse(pending.exists())
                self.assertFalse(any(c[:2] == ['systemctl', 'stop'] or c[0] == 'apt-get' for c in self.commands()))
        bad_db = self.changed_archive(archive, db=b'corrupt')
        result = self.run_tool('restore', bad_db)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(marker.read_text(), 'untouched')
        self.assertFalse(pending.exists())

    def test_archive_paths_and_links_are_validated(self):
        archive = self.backup()
        for name, target in (('../escape', None), ('managed-root-cron', None), ('files/etc/ssh/injected', None),
                             (self.member('/etc/nginx/evil'), '/etc/ssh')):
            with self.subTest(name=name):
                extra = tarfile.TarInfo(name)
                if target:
                    extra.type = tarfile.SYMTYPE
                    extra.linkname = target
                else:
                    extra.size = 3
                result = self.run_tool('restore', self.changed_archive(archive, extra=extra))
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('Restore completed successfully.', result.stdout)

    def seed_amneziawg(self):
        import base64
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
        from cryptography.hazmat.primitives.serialization import Encoding, PrivateFormat, PublicFormat, NoEncryption
        key = X25519PrivateKey.generate()
        server = {
            'privateKey':base64.b64encode(key.private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())).decode(),
            'publicKey':base64.b64encode(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).decode(),
            'headerProtectionKey':base64.b64encode(os.urandom(32)).decode(),
            'subnetIp':'10.8.1.0','subnetCidr':24,'primaryDns':'8.8.8.8','secondaryDns':'8.8.4.4',
            'jc':4,'jmin':60,'jmax':180,'s1':30,'s2':40,'s3':20,'s4':15,
            'h1':'12345','h2':'600000000','h3':'1200000000','h4':'1800000000','i1':'<r 64>',
            'contentPaddingAddition':'12-24','rekeyAfterTime':'110-130','rejectAfterTime':'170-220',
            'rekeyTimeout':'4-7','keepaliveTimeout':'10-16','maxHandshakeAttempts':'20-30',
            'randomTrailers':True,'disableCookies':True,'ipv6Enabled':False,'routeThroughXray':False,
        }
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            keys = [row[1] for row in db.execute('PRAGMA table_info(inbounds)')]
            row = dict(zip(keys,db.execute('SELECT * FROM inbounds LIMIT 1').fetchone()))
            row.update(id=db.execute('SELECT max(id)+1 FROM inbounds').fetchone()[0], tag='inbound-8443-udp',protocol='amneziawg',port=8443,
                       listen='0.0.0.0',enable=1,settings=json.dumps({'server':server,'clients':[]}))
            db.execute('INSERT INTO inbounds ('+','.join(keys)+') VALUES ('+','.join('?' for _ in keys)+')',
                       [row[k] for k in keys])
        return keys, row

    def test_optional_firewall_ownership_survives_reinstall(self):
        from test_integrated_features import helper
        from unittest.mock import Mock, patch
        awg=helper('amneziawg')
        installer=self.root/'installer.sh'
        installer.write_text(relocated(INSTALLER,self.root))
        rules=self.path('/etc/ufw/user.rules')
        env={**self.env,'INSTALL_AWG':'n','INSTALL_AGH_DOT':'y','REINSTALL_FIXTURE_RULES':'1','SCOPED_EFFECTS':'1'}
        def run(action):
            return subprocess.run(['bash','-eu','-c','source "$1"; has_managed_awg_inbound() { return 0; }; '+action,
                                   'fixture',installer],env=env,capture_output=True,text=True,check=True)
        native=subprocess.run
        def firewall(argv,**kwargs):
            kwargs['env']=env
            return native(argv,**kwargs)
        for kind in ('allow','deny','reject','limit','commented','new','mixed'):
            with self.subTest(kind=kind):
                self.write('/etc/nginx/stream-dot.d/adguard-dot.conf','# installed')
                ports=('853/tcp','8443/udp')
                original='allow 2222/tcp\n'
                for port in ports:
                    if kind=='commented': original+=f"allow {port} comment 'local policy'\n"
                    elif kind=='mixed': original+=f"allow {port} comment '3x-ui-auto-nginx'\nallow {port}\n"
                    elif kind!='new': original+=f'{kind} {port}\n'
                rules.write_text(original)
                run('setup_firewall adguard-dot')
                with patch.object(awg.subprocess,'run',side_effect=firewall):
                    awg.configure(Mock(),'example.com')
                if kind!='new': self.assertEqual(rules.read_text(),original)
                else: self.assertEqual(rules.read_text().count('3x-ui-auto-nginx'),2)
                result=run('INSTALL_AGH_DOT=n; clean_previous_install')
                self.assertEqual(rules.read_text(),original)
                if kind=='allow': self.assertIn('853/tcp',result.stdout+result.stderr)

    def test_amneziawg_backup_restore_preserves_state_and_firewall(self):
        import hashlib
        keys, row = self.seed_amneziawg()
        archive = self.backup()
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        for _ in range(2):
            result = self.run_tool('restore',archive)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
                restored = dict(zip(keys,db.execute("SELECT * FROM inbounds WHERE tag='inbound-8443-udp'").fetchone()))
                self.assertTrue(restored == row,"AWG settings changed during restore")
                self.assertEqual(db.execute('PRAGMA quick_check').fetchone(),('ok',))
            self.assertIn(['ufw','allow','8443/udp','comment','3x-ui-auto-nginx'],self.commands())
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),digest)
        db_path = self.path('/etc/x-ui/x-ui.db')
        awg_db = db_path.read_bytes()
        installer = self.root/'installer.sh'
        installer.write_text(relocated(INSTALLER, self.root))
        for case, selected, inbound, rule in (
                ('keep AWG', 'y', row['id'], 'allow 8443/udp'),
                ('foreign inbound', 'n', row['id'] + 1, 'allow 8443/udp'),
                ('administrator rule', 'n', row['id'], 'allow 8443/udp'),
                ('commented rule', 'n', row['id'], "allow 8443/udp comment 'administrator VPN'"),
                ('mixed rules', 'n', row['id'], "allow 8443/udp\nallow 8443/udp comment 'administrator VPN'")):
            with self.subTest(case=case):
                db_path.parent.mkdir(parents=True, exist_ok=True)
                db_path.write_bytes(awg_db)
                self.write('/etc/x-ui/auto-nginx-managed.json', json.dumps({
                    'format': 1, 'layout': 'nginx-stream-v1',
                    'features': {'amneziawg': True}, 'inbound_roles': {'amneziawg': inbound},
                }), 0o600)
                rules = self.path('/etc/ufw/user.rules')
                rules.write_text(rule+'\n')
                result = subprocess.run(['bash', '-eu', '-c', 'source "$1"; clean_previous_install', 'fixture', str(installer)],
                                        env={**self.env, 'INSTALL_AWG': selected, 'REINSTALL_FIXTURE_RULES': '1'},
                                        capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
                self.assertEqual(rules.read_text(), rule+'\n')

    def test_native_awg_empty_stream_survives_restore(self):
        self.seed_amneziawg()
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            db.execute("UPDATE inbounds SET stream_settings='' WHERE protocol='amneziawg'")
            saved = db.execute("SELECT * FROM inbounds WHERE protocol='amneziawg'").fetchall()
        archive = self.backup()
        result = self.run_tool('restore', archive)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            self.assertEqual(db.execute("SELECT * FROM inbounds WHERE protocol='amneziawg'").fetchall(), saved)
            db.execute("UPDATE inbounds SET protocol='hysteria2' WHERE protocol='amneziawg'")
        archive.unlink()
        invalid = self.backup()
        (self.root/'commands').write_text('')
        result = self.run_tool('restore', invalid)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(any(c[:2] == ['systemctl','stop'] and c[-1] == 'x-ui' for c in self.commands()))

    def test_panel_listener_failure_recovers_and_stopped_panel_stays_stopped(self):
        archive = self.backup()
        self.write('/etc/x-ui/target-marker', 'previous target')
        for fault in ('missing', 'foreign', 'public'):
            with self.subTest(fault=fault):
                result = self.run_tool('restore', archive, PANEL_LISTENER=fault)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('Previous managed state/service states restored and checked', result.stderr)
                self.assertEqual(self.path('/etc/x-ui/target-marker').read_text(), 'previous target')
        (self.root/'commands').write_text('')
        result = self.run_tool('restore', archive, PANEL_LISTENER='delayed')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(sum(call[:3] == ['ss', '-H', '-ltnp'] for call in self.commands()), 11)
        states = json.loads((self.root/'services.json').read_text())
        states['x-ui'] = 'inactive'
        (self.root/'services.json').write_text(json.dumps(states))
        archive.unlink()
        archive = self.backup()
        result = self.run_tool('restore', archive, PANEL_LISTENER='missing')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads((self.root/'services.json').read_text())['x-ui'], 'inactive')

    def run_conntrack(self, **env):
        return subprocess.run(['bash', '-c', 'source "$1"; tune_conntrack', 'fixture', str(self.script)],
                              env={**self.env, **env}, capture_output=True, text=True, check=True)

    def test_conntrack_thresholds_and_repeat_keep_the_runtime_limit(self):
        config = self.path('/etc/sysctl.d/zz-3x-ui-conntrack.conf')
        key = '/proc/sys/net/netfilter/nf_conntrack_max'
        for kib, minimum in ((524288, 32768), (973107, 32768), (1048576, 32768), (1048577, 131072),
                             (2097152, 131072), (4194304, 131072), (4194305, 262144), (8388608, 262144)):
            with self.subTest(kib=kib):
                self.write('/proc/meminfo', f'MemTotal: {kib} kB\n')
                self.write(key, '7680\n')
                result = self.run_conntrack()
                self.assertEqual(self.path(key).read_text().strip(), str(minimum), result.stderr)
                self.assertTrue(config.read_text().endswith(f'= {minimum}\n'))
                self.assertEqual((config.stat().st_uid, config.stat().st_gid, stat.S_IMODE(config.stat().st_mode)),
                                 (0, 0, 0o644))
        self.write(key, '300000\n')
        (self.root/'commands').write_text('')
        self.run_conntrack()
        self.assertTrue(config.read_text().endswith('= 300000\n'))
        modified = config.stat().st_mtime_ns
        self.run_conntrack()
        self.assertEqual(config.stat().st_mtime_ns, modified)
        self.assertEqual(self.path(key).read_text(), '300000\n')
        self.assertFalse(any(c[0] == 'sysctl' for c in self.commands()))

    def test_conntrack_floor_also_applies_to_persistent_limits(self):
        key = '/proc/sys/net/netfilter/nf_conntrack_max'
        config = self.path('/etc/sysctl.d/zz-3x-ui-conntrack.conf')
        for kib, current, limit, file in (
            (973107, 500, 32768, '/etc/sysctl.conf'),
            (1048576, 8192, 32768, '/etc/sysctl.d/99-host.conf'),
            (2097152, 65536, 131072, '/etc/sysctl.d/99-host.conf'),
            (4194304, 1048576, 1048576, '/etc/sysctl.d/99-host.conf'),
        ):
            with self.subTest(kib=kib, current=current):
                assignment = f'net.netfilter.nf_conntrack_max = {current}\n'
                self.write(file, assignment)
                self.write('/proc/meminfo', f'MemTotal: {kib} kB\n')
                self.write(key, f'{current}\n')
                (self.root/'commands').write_text('')
                result = self.run_conntrack()
                self.assertEqual(self.path(file).read_text(), assignment)
                self.assertEqual(self.path(key).read_text(), f'{limit}\n', result.stderr)
                self.assertTrue(config.read_text().endswith(f'net.netfilter.nf_conntrack_max = {limit}\n'))
                writes = [call for call in self.commands() if call[:3] == ['sysctl', '-q', '-w']]
                self.assertEqual(len(writes), int(current < limit))
                self.path(file).unlink()

    def test_conntrack_unavailable_and_write_failures_report_no_success(self):
        key = '/proc/sys/net/netfilter/nf_conntrack_max'
        config = self.path('/etc/sysctl.d/zz-3x-ui-conntrack.conf')
        rule = self.path('/etc/udev/rules.d/60-3x-ui-conntrack.rules')
        for failure, message in (
            ('missing parameter', 'nf_conntrack_max'),
            ('bad MemTotal', 'cannot determine MemTotal'),
            ('sysctl write', 'returned non-zero exit status'),
            ('persistence', 'sysctl.d'),
        ):
            with self.subTest(failure=failure):
                if failure != 'missing parameter':
                    self.write(key, '7680\n')
                self.write('/proc/meminfo', 'MemTotal: ' + ('bad' if failure == 'bad MemTotal' else '973107 kB') + '\n')
                if failure == 'persistence':
                    shutil.rmtree(config.parent)
                result = self.run_conntrack(FAIL_CONNTRACK_WRITE='1' if failure == 'sysctl write' else '')
                self.assertIn('[WARN] Conntrack:', result.stderr)
                self.assertIn(message, result.stderr)
                self.assertEqual(result.stdout, '')
                self.assertFalse(config.exists())
                self.assertFalse(rule.exists())

    def test_full_restore_raises_conntrack_floor_for_target_memory(self):
        key = '/proc/sys/net/netfilter/nf_conntrack_max'
        self.write('/proc/meminfo', 'MemTotal:         973107 kB\n')
        self.write(key, '7680\n')
        archive = self.backup()
        self.assertEqual(self.path(key).read_text().strip(), '7680')

        result = self.run_tool('restore', archive)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.path(key).read_text().strip(), '32768')

    def test_conntrack_is_local_to_committed_full_restore(self):
        key = '/proc/sys/net/netfilter/nf_conntrack_max'
        config = self.path('/etc/sysctl.d/zz-3x-ui-conntrack.conf')
        self.write('/proc/meminfo', 'MemTotal: 8388608 kB\n')
        self.write(key, '7680\n')
        self.run_conntrack()
        self.assertTrue(config.read_text().endswith('= 262144\n'))
        archive = self.backup()
        with tarfile.open(archive) as bundle:
            self.assertFalse(any('3x-ui-conntrack' in name for name in bundle.getnames()))
        config.unlink()
        self.write('/proc/meminfo', 'MemTotal: 973107 kB\n')
        self.write(key, '7680\n')
        for args in (('inspect', archive), ('list',), ('extract', archive, self.root/'extract')):
            with self.subTest(args=args[0]):
                result = self.run_tool(*args)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(self.path(key).read_text(), '7680\n')
                self.assertFalse(config.exists())
        failed = self.run_tool('restore', archive, FAIL_XUI_START='1')
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn('Automatic rollback could not be verified', failed.stderr)
        self.assertEqual(self.path(key).read_text(), '7680\n')
        self.assertFalse(config.exists())

        recovery = self.run_tool('restore', archive, FAIL_CONNTRACK_WRITE='1')
        self.assertNotEqual(recovery.returncode, 0)
        self.assertIn('Interrupted Restore recovery completed and verified', recovery.stderr)
        self.assertNotIn('Restore completed successfully.', recovery.stdout)
        self.assertEqual(self.path(key).read_text(), '7680\n')
        self.assertFalse(config.exists())

        restored = self.run_tool('restore', archive, FAIL_CONNTRACK_WRITE='1')
        self.assertEqual(restored.returncode, 0, restored.stdout + restored.stderr)
        self.assertIn('Restore completed successfully.', restored.stdout)
        self.assertIn('[WARN] Conntrack:', restored.stderr)
        self.assertEqual(self.path(key).read_text(), '7680\n')
        self.assertFalse(config.exists())

        restored = self.run_tool('restore', archive)
        self.assertEqual(restored.returncode, 0, restored.stdout + restored.stderr)
        self.assertTrue(config.read_text().endswith('= 32768\n'))

    def test_round_trip_cron_firewall_diagnostics_and_sysctl(self):
        self.write('/var/www/acme/.well-known/acme-challenge/stale', 'stale challenge must not be archived')
        archive = self.backup()
        self.write('/var/www/html/index.html', 'modified')
        self.write('/etc/nginx/stale', 'stale')
        self.path('/root/cert/example.com/fullchain.pem').unlink()
        preserved = {p: self.path(p).read_bytes() for p in ('/etc/ssh/sshd_config', '/etc/ufw/user.rules',
                    '/etc/cron.d/unrelated', '/etc/sysctl.d/99-proms-network.conf', '/etc/sysctl.conf',
                    '/etc/systemd/system/mtr-backend.service')}
        (self.root / 'crontab').write_text('@hourly /opt/current-unrelated\n' + CRON + '\n')
        (self.root / 'commands').write_text('')
        (self.root/'runtime-sysctl.json').write_text(json.dumps({'net.ipv4.tcp_available_congestion_control':'reno cubic bbr'}))
        self.path('/etc/sysctl.d/99-3x-ui-pro.conf').unlink()
        result = self.run_tool('restore', archive, TEST_IPV4='198.51.100.20', MTR_ABSENT='1')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Restore completed successfully.', result.stdout)
        self.assertFalse(self.path('/etc/nginx/stale').exists())
        self.assertEqual(self.path('/var/www/html/index.html').read_text(), '192.0.2.10 unchanged')
        self.assertEqual(self.path('/var/www/subpage/clash.yaml').read_text(), '192.0.2.10 unchanged')
        for path, content in preserved.items():
            self.assertEqual(self.path(path).read_bytes(), content)
        self.assertEqual((self.root / 'crontab').read_text(), '@hourly /opt/current-unrelated\n')
        self.assertTrue(self.path('/var/www/acme/.well-known/acme-challenge').is_dir())
        self.assertEqual(list(self.path('/var/www/acme/.well-known/acme-challenge').iterdir()), [])
        html = self.path('/var/www/diagnostics/index.html').read_text()
        self.assertIn('id="server-ip">198.51.100.20<', html)
        self.assertIn('id="server-ip-step">198.51.100.20<', html)
        self.assertIn('https://192.0.2.10/', html)
        for name, size in (('test-15k.bin', 15*1024), ('test-17k.bin', 17*1024),
                           ('test-100m.bin', 100*1024**2), ('test-1g.bin', 1024**3)):
            self.assertEqual(self.path('/var/www/diagnostics/testfiles/' + name).stat().st_size, size)
        self.assertFalse(self.path('/var/www/diagnostics/testfiles/test-512m.bin').exists())
        calls = self.commands()
        self.assertEqual([c for c in calls if c[0] == 'ufw'], [
            ['ufw','show','added'], ['ufw', 'status'], ['ufw', 'allow', '80/tcp'], ['ufw', 'allow', '443/tcp'], ['ufw', 'allow', '443/udp'], ['ufw', 'status']])
        self.assertEqual([c[3] for c in calls if c[:3] == ['sysctl','-q','-w']], PARAMS)
        self.assertEqual(self.path('/etc/sysctl.d/99-3x-ui-pro.conf').read_text().splitlines(), PARAMS)
        previous, = archive.parent.glob('.previous-*')
        self.assertFalse(list(previous.glob('sysctl.*')))
        self.assertFalse(any(c[0] == 'apt-get' for c in calls))
        self.assertIn(['useradd', '--system', '--no-create-home', '--shell', '/usr/sbin/nologin', 'mtr-backend'], calls)
        self.assertEqual(len([c for c in calls if c[0] == 'setcap']), 2)
        self.assertEqual(stat.S_IMODE(self.path('/etc/sysctl.d/99-3x-ui-pro.conf').stat().st_mode), 0o644)
        if os.geteuid() == 0:
            managed = self.path('/etc/sysctl.d/99-3x-ui-pro.conf').stat()
            self.assertEqual((managed.st_uid, managed.st_gid), (0, 0))
            diagnostics = self.path('/var/www/diagnostics/index.html').stat()
            self.assertEqual(diagnostics.st_uid, pwd.getpwnam('www-data').pw_uid)
        self.assertTrue(stat.S_ISSOCK(self.path('/dev/shm/uds2023.sock').stat().st_mode))
        self.assertIn('[WARN] UFW is inactive', result.stderr)
        # Same archive is safe to apply twice, and is never modified.
        digest = archive.read_bytes()
        again = self.run_tool('restore', archive, TEST_IPV4='198.51.100.20')
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertEqual(archive.read_bytes(), digest)

    def test_package_failure_is_before_managed_replacement(self):
        archive = self.backup()
        self.write('/etc/x-ui/marker', 'preserve')
        (self.root / 'commands').write_text('')
        result = self.run_tool('restore', archive, MISSING_PACKAGES='sqlite3 mtr-tiny', FAIL_APT='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(self.path('/etc/x-ui/marker').exists())
        self.assertFalse(any(c[:2] == ['systemctl', 'stop'] for c in self.commands()))
        result = self.run_tool('restore', archive, MISSING_PACKAGES='sqlite3 mtr-tiny')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        installs = [c for c in self.commands() if c[:2] == ['apt-get', 'install']]
        self.assertEqual(installs, [['apt-get', 'install', '-y', '--no-install-recommends', 'sqlite3', 'mtr-tiny']])

    def test_apt_lock_is_awaited_in_any_locale_before_packages_are_installed(self):
        # Called directly: main() forces LC_ALL=C and would hide a wrapper that forgot it.
        (self.root / 'commands').write_text('')
        script = 'source "$1"; stage() { :; }; sleep() { echo "$1" >> "$FIXTURE_ROOT/sleeps"; }; install_missing_packages sqlite3'
        result = subprocess.run(['bash', '-c', script, 'fixture', str(self.script)], text=True, capture_output=True,
                                env={**self.env, 'LC_ALL': 'de_DE.UTF-8', 'MISSING_PACKAGES': 'sqlite3', 'APT_LOCK_FAILURES': '2'})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = [c for c in self.commands() if c[0] == 'apt-get']
        # Two refused updates, one successful update, and only then the package installation.
        self.assertEqual([c[1] for c in calls], ['update', 'update', 'update', 'install'])
        # apt-get is not given its own silent 5-minute lock wait: the retry loop and its block do the waiting.
        self.assertFalse(any('DPkg::Lock::Timeout=300' in c for c in calls), calls)
        self.assertEqual((self.root / 'sleeps').read_text().split(), ['10', '10'])
        self.assertEqual(result.stdout.count('СЕРВЕР УСТАНАВЛИВАЕТ ОБНОВЛЕНИЯ СИСТЕМЫ'), 1, result.stdout)
        self.assertEqual(result.stdout.count('SERVER IS INSTALLING SYSTEM UPDATES'), 1, result.stdout)
        self.assertLess(result.stdout.index('СЕРВЕР УСТАНАВЛИВАЕТ'), result.stdout.index('SERVER IS INSTALLING'))
        self.assertIn('НЕ ПЕРЕЗАГРУЖАЙТЕ', result.stdout)
        self.assertIn('DO NOT reboot', result.stdout)

    def test_apt_wait_shows_one_block_minute_progress_and_ok_without_raw_apt_lock_lines(self):
        def wait(failures):
            (self.root / 'commands').write_text(''); (self.root / 'apt-lock-count').unlink(missing_ok=True)
            (self.root / 'sleeps').unlink(missing_ok=True); (self.root / 'installed-packages').unlink(missing_ok=True)
            script = 'source "$1"; stage() { :; }; sleep() { echo "$1" >> "$FIXTURE_ROOT/sleeps"; }; install_missing_packages sqlite3'
            return subprocess.run(['bash', '-c', script, 'fixture', str(self.script)], text=True, capture_output=True,
                                  env={**self.env, 'LC_ALL': 'C', 'NO_COLOR': '1', 'MISSING_PACKAGES': 'sqlite3',
                                       'APT_LOCK_FAILURES': str(failures)})
        # 13 refused "apt-get update" attempts = 13 sleeps of 10 s: two full minutes of progress.
        result = wait(13); everything = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, everything)
        for raw in ('Could not get lock', 'Unable to lock directory', 'Unable to acquire', 'held by process'):
            self.assertNotIn(raw, everything)
        for text in ('СЕРВЕР УСТАНАВЛИВАЕТ ОБНОВЛЕНИЯ СИСТЕМЫ', 'SERVER IS INSTALLING SYSTEM UPDATES',
                     'НЕ ПЕРЕЗАГРУЖАЙТЕ', 'DO NOT reboot'):
            self.assertEqual(everything.count(text), 1, (text, everything))
        self.assertEqual(everything.count('Ctrl+C'), 2, everything)  # once in Russian, once in English
        for minute in (1, 2):
            self.assertEqual(everything.count(f'Ожидание конца обновления: {minute} из 60 мин.'), 1, everything)
            self.assertEqual(everything.count(f'Waiting for the system update: {minute} of 60 min.'), 1, everything)
        self.assertNotIn('из 60 мин.', everything.split('Ожидание конца обновления: 2 из 60 мин.')[1])
        # Russian before English, and [OK] comes last, once per language.
        self.assertLess(everything.index('СЕРВЕР УСТАНАВЛИВАЕТ'), everything.index('SERVER IS INSTALLING'))
        self.assertLess(everything.index('[OK] Обновление системы завершено'), everything.index('[OK] System update finished'))
        self.assertEqual(everything.count('[OK] Обновление системы завершено'), 1)
        # The package [OK] follows the update [OK]; apt's own output and [FAIL] are not shown.
        self.assertLess(everything.index('[OK] System update finished. Continuing Restore.'),
                        everything.index('[OK] Программы установлены / Packages installed'))
        self.assertTrue(everything.rstrip().endswith('[OK] Программы установлены / Packages installed'), everything)
        self.assertNotIn('Setting up', everything); self.assertNotIn('[FAIL]', everything)
        self.assertLessEqual(max(map(len, everything.splitlines())), 60, everything)
        calls = [c for c in self.commands() if c[0] == 'apt-get']
        self.assertEqual([c[1] for c in calls], ['update'] * 14 + ['install'])
        self.assertFalse(any('DPkg::Lock::Timeout=300' in c for c in calls), calls)
        self.assertEqual((self.root / 'sleeps').read_text().split(), ['10'] * 13)
        # Still locked after 60 minutes: the last apt output is shown once, then the operation fails.
        result = wait(1000); everything = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len((self.root / 'sleeps').read_text().split()), 360)
        self.assertEqual(everything.count('Could not get lock'), 1, everything)
        self.assertEqual(everything.count('Ожидание конца обновления: 60 из 60 мин.'), 1)
        self.assertNotIn('[OK] System update finished', everything)
        # One [FAIL] frame on stderr: the busy-server advice in Russian then English, the packages, the last apt output.
        frame = refusal('Сервер всё ещё занят обновлением системы. Данные проекта не изменены. Подождите и запустите Restore снова, не перезагружая сервер.',
                        'The server is still busy with a system update. Project data has not been changed. Wait and run Restore again without rebooting the server.')
        frame = frame[:-len(RULE) - 1] + '\nПакеты / Packages: sqlite3\nE: Could not get lock'
        self.assertEqual(result.stderr.count('[FAIL]'), 2, result.stderr)  # the frame and the unchanged die message
        self.assertIn(frame, result.stderr)
        self.assertLess(result.stderr.index('Unable to lock directory'), result.stderr.rindex(RULE))
        self.assertTrue(result.stderr.endswith(RULE + '\n[FAIL] Cannot update package lists; managed files have not been replaced.\n'), result.stderr)

    def test_frames_wrap_words_to_rule_width_in_c_and_utf8_locales(self):
        helper = str(ROOT / 'assets/backup/x-ui-backup.sh')
        long_path = '/var/backups/x-ui/' + 'x' * 70 + '.tar.gz'
        blocks = ((TWPM_RESTORE_RU, TWPM_RESTORE_EN), (TWPM_BACKUP_RU, TWPM_BACKUP_EN),
                  (TWPM_OLD_ARCHIVE_RU, TWPM_OLD_ARCHIVE_EN), ('Архив ' + long_path + ' не найден.', 'Archive ' + long_path + ' not found.'))
        for locale in ('C', 'C.UTF-8'):
            for russian, english in blocks:
                with self.subTest(locale=locale, text=english[:40]):
                    result = subprocess.run(['bash', '-c', 'source "$1"; refusal_block "$2" "$3"', 'fixture', helper, russian, english],
                                            capture_output=True, env={**os.environ, 'LC_ALL': locale, 'NO_COLOR': '1'})
                    self.assertEqual(result.returncode, 0, result.stderr)
                    text = result.stderr.decode('utf-8')
                    self.assertNotIn('\x1b', text)
                    head, label, body, tail = text.split(RULE + '\n')
                    self.assertEqual((head, label, tail), ('\n', '  [FAIL]\n', ''))
                    # Russian, an empty line, English; no word lost or split; lines counted in characters.
                    ru_part, en_part = body.rstrip('\n').split('\n\n')
                    self.assertEqual((flat(ru_part), flat(en_part)), (russian, english))
                    for line in body.splitlines():
                        self.assertTrue(len(line) <= 60 or line == long_path, (locale, line))
                    if long_path in russian:
                        self.assertIn('\n' + long_path + '\n', body)
                notice = subprocess.run(['bash', '-c', 'source "$1"; apt_wait_notice', 'fixture', helper],
                                        capture_output=True, env={**os.environ, 'LC_ALL': locale, 'NO_COLOR': '1'})
                lines = notice.stdout.decode('utf-8').splitlines()
                self.assertEqual(lines[:4], ['', RULE, '  СЕРВЕР УСТАНАВЛИВАЕТ ОБНОВЛЕНИЯ СИСТЕМЫ', '  SERVER IS INSTALLING SYSTEM UPDATES'])
                self.assertLessEqual(max(map(len, lines)), 60, lines)
                self.assertIn('НЕ ПЕРЕЗАГРУЖАЙТЕ и не выключайте сервер - это может сломать систему.', flat(notice.stdout.decode()))
        # On a terminal every wrapped line carries its own colour, so a broken line keeps the orange text.
        master, slave = os.openpty()
        process = subprocess.Popen(['bash', '-c', 'source "$1"; refusal_block "$2" "$3"', 'fixture', helper, TWPM_RESTORE_RU, TWPM_RESTORE_EN],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=slave,
                                   env={k: v for k, v in {**os.environ, 'TERM': 'xterm', 'LC_ALL': 'C'}.items() if k != 'NO_COLOR'})
        os.close(slave); output = bytearray()
        while True:
            try: chunk = os.read(master, 65536)
            except OSError: break
            if not chunk: break
            output.extend(chunk)
        process.wait(timeout=10); os.close(master)
        lines = output.decode('utf-8').replace('\r\n', '\n').split('\n')
        self.assertIn('  \x1b[1;31m[FAIL]\x1b[0m', lines)
        text_lines = [line for line in lines[4:] if line and line != RULE]
        self.assertGreater(len(text_lines), 10)
        for line in text_lines:
            self.assertTrue(line.startswith('\x1b[38;5;208m') and line.endswith('\x1b[0m'), repr(line))
            self.assertLessEqual(len(line) - len('\x1b[38;5;208m\x1b[0m'), 60)

    def test_apt_success_hides_raw_output_and_failure_shows_it_once_in_frame(self):
        script = 'source "$1"; sleep() { :; }; install_missing_packages sqlite3 mtr-tiny'
        def run(**env):
            (self.root / 'commands').write_text(''); (self.root / 'installed-packages').unlink(missing_ok=True)
            return subprocess.run(['bash', '-c', script, 'fixture', str(self.script)], text=True, capture_output=True,
                                  env={**self.env, 'LC_ALL': 'C', 'NO_COLOR': '1', 'MISSING_PACKAGES': 'sqlite3 mtr-tiny', **env})
        result = run()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, '\n==> Установка нужных программ / Installing required packages\n'
                                        '[OK] Программы установлены / Packages installed\n')
        self.assertEqual(result.stderr, '')
        self.assertTrue(all(len(line) <= 60 for line in result.stdout.splitlines()))
        for failing, message in (('1', 'Cannot update package lists'), ('install', 'Dependency installation failed')):
            with self.subTest(failing=failing):
                result = run(FAIL_APT=failing)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, '\n==> Установка нужных программ / Installing required packages\n')
                self.assertEqual(result.stderr, f'\n{RULE}\n  [FAIL]\n{RULE}\nПакеты / Packages: sqlite3 mtr-tiny\n'
                                                f'E: Unable to locate package fixture-failure\n{RULE}\n'
                                                f'[FAIL] {message}; managed files have not been replaced.\n')
                self.assertNotIn('Сервер всё ещё занят', result.stderr)

    def test_apt_lock_error_other_than_a_lock_is_not_retried(self):
        (self.root / 'commands').write_text('')
        script = 'source "$1"; stage() { :; }; sleep() { echo "$1" >> "$FIXTURE_ROOT/sleeps"; }; install_missing_packages sqlite3'
        result = subprocess.run(['bash', '-c', script, 'fixture', str(self.script)], text=True, capture_output=True,
                                env={**self.env, 'MISSING_PACKAGES': 'sqlite3', 'FAIL_APT': '1'})
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / 'sleeps').exists())
        self.assertEqual(len([c for c in self.commands() if c[0] == 'apt-get']), 1)
        self.assertIn('Cannot update package lists', result.stderr)

    def test_foreign_nginx_rules_do_not_make_backup_detect_adguard(self):
        self.write('/etc/nginx/sites-available/foreign.example.com',
                   'server { location /dns-query { proxy_pass http://127.0.0.1:9; } location ^~ /adg-foreign/ { return 404; } }\n')
        self.write('/etc/nginx/snippets/foreign.conf', 'location /dns-query { return 404; }\n')
        archive = self.backup()
        with tarfile.open(archive) as tar:
            self.assertIs(json.load(tar.extractfile('meta.json'))['adguard_home'], False)

    def test_restore_refuses_twpm_with_russian_then_english_text_and_changes_nothing(self):
        archive = self.backup()
        for marker in ('/var/lib/telemt-web-manager/manifest.json', '/etc/nginx/conf.d/telemt-web-manager.conf'):
            with self.subTest(marker=marker):
                self.write(marker, '')
                (self.root / 'commands').write_text('')
                self.write('/etc/x-ui/marker', 'unchanged')
                found = self.run_tool('telemt-check')
                self.assertEqual(found.returncode, 10, found.stderr)
                result = self.run_tool('restore', archive)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(REFUSE_RESTORE, result.stderr)
                self.assertLess(flat(result.stderr).index(TWPM_RESTORE_RU), flat(result.stderr).index(TWPM_RESTORE_EN))
                self.assertEqual(self.path('/etc/x-ui/marker').read_text(), 'unchanged')
                self.assertFalse(any(c[0] in ('apt-get', 'cp', 'tar', 'gzip') or c[:2] == ['systemctl', 'stop'] for c in self.commands()))
                shutil.rmtree(self.path(marker).parent) if marker.startswith('/var/lib') else self.path(marker).unlink()
        clear = self.run_tool('telemt-check')
        self.assertEqual(clear.returncode, 0, clear.stderr)
        self.assertEqual(self.run_tool('restore', archive).returncode, 0)

    def test_speedtest_replaces_short_files_atomically_and_sparsely(self):
        directory = self.path('/var/www/diagnostics/testfiles')
        test = directory/'test-1g.bin'
        test.write_bytes(b'partial')
        script = 'source "$1"; create_diagnostics_testfiles'
        for fail in (True, False):
            command = ('truncate() { return 1; }; ' if fail else '') + script
            result = subprocess.run(['bash','-c',command,'fixture',self.script],env=self.env,capture_output=True)
            self.assertEqual(result.returncode==0,not fail)
            if fail:
                self.assertEqual(test.read_bytes(),b'partial')
        for label, size in (('15k',15360),('17k',17408),('100m',104857600),('1g',1073741824)):
            path=directory/f'test-{label}.bin'
            info=path.stat()
            self.assertEqual(info.st_size,size)
            self.assertLess(info.st_blocks*512, size)
            self.assertEqual(stat.S_IMODE(info.st_mode),0o644)
            self.assertEqual(info.st_uid,pwd.getpwnam('www-data').pw_uid)
            with path.open('rb') as f:
                self.assertEqual(f.read(512), bytes(512))
                f.seek(-512,2)
                self.assertEqual(f.read(), bytes(512))

    def test_rollback_snapshot_skips_testfiles_and_recreates_them(self):
        archive = self.backup()
        self.write('/etc/x-ui/target-marker', 'previous target')
        diagnostics = self.path('/var/www/diagnostics')
        if os.geteuid() == 0:
            os.chown(diagnostics, 12360, 12370)
        diagnostics.chmod(0o755)
        before = (diagnostics.stat().st_uid, diagnostics.stat().st_gid, stat.S_IMODE(diagnostics.stat().st_mode))
        (self.root / 'commands').write_text('')
        result = self.run_tool('restore', archive, FAIL_HEALTH_SERVICE='mtr-backend', FAIL_ONCE='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.root / 'fault-used').exists(), 'Intended service-health fault was not reached')
        self.assertIn('Previous managed state/service states restored and checked', result.stderr)
        copies = [c for c in self.commands() if c[0] == 'cp']
        self.assertFalse(any('testfiles' in arg for c in copies for arg in c), 'Rollback snapshot copied testfiles')
        snapshot = [c for c in copies if any('.rollback-' in arg for arg in c)]
        for name in ('index.html', 'speedtest.js', 'speedtest_worker.js'):
            self.assertTrue(any(arg.endswith('/var/www/diagnostics/' + name) for c in snapshot for arg in c), name)
        self.assertEqual(self.path('/etc/x-ui/target-marker').read_text(), 'previous target')
        self.assertIn('192.0.2.10', self.path('/var/www/diagnostics/index.html').read_text())
        self.assertEqual(self.path('/var/www/diagnostics/speedtest.js').read_text(), 'fixture-js')
        self.assertEqual(self.path('/var/www/diagnostics/testfiles/test-1g.bin').stat().st_size, 1024**3)
        self.assertFalse(self.path('/var/www/diagnostics/testfiles/test-512m.bin').exists())
        self.assertNotIn('speedtest files were not recreated', result.stderr)
        after = diagnostics.stat()
        self.assertEqual((after.st_uid, after.st_gid, stat.S_IMODE(after.st_mode)), before)

    def test_rollback_only_warns_when_testfiles_cannot_be_recreated(self):
        archive = self.backup()
        self.write('/etc/x-ui/target-marker', 'previous target')
        result = self.run_tool('restore', archive, FAIL_HEALTH_SERVICE='mtr-backend', FAIL_ONCE='1', FAIL_TRUNCATE_AFTER_FAULT='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Previous managed state/service states restored and checked', result.stderr)
        self.assertNotIn('Automatic rollback could not be verified', result.stderr)
        self.assertEqual(self.path('/etc/x-ui/target-marker').read_text(), 'previous target')
        self.assertEqual(result.stderr.count('speedtest files were not recreated'), 1, result.stderr)
        self.assertEqual(result.stderr.count('Файлы для speedtest не созданы заново'), 1, result.stderr)
        self.assertLess(result.stderr.index('Файлы для speedtest'), result.stderr.index('speedtest files were not recreated'))
        self.assertFalse(self.path('/var/www/diagnostics/testfiles/test-1g.bin').exists())

    def test_restore_keeps_installed_mtr_tiny_without_installing_mtr(self):
        archive=self.backup();(self.root/'commands').write_text('')
        result=self.run_tool('restore',archive,MISSING_PACKAGES='mtr')
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertFalse(any(c[:2]==['apt-get','install'] for c in self.commands()),'Restore installed packages although mtr-tiny was present')

    def test_clean_host_restore_repairs_missing_panel_links(self):
        archive = self.changed_archive(self.backup(), omit=self.member('/root/cert'))
        for path in ('/etc/x-ui', '/usr/local/x-ui', '/etc/nginx', '/etc/letsencrypt', '/root/cert',
                     '/usr/local/lib/3x-ui-pro', '/var/www/html', '/var/www/subpage', '/var/www/diagnostics'):
            shutil.rmtree(self.path(path))
        for path in ('/usr/bin/x-ui', '/etc/systemd/system/x-ui.service', '/etc/systemd/system/mtr-backend.service'):
            self.path(path).unlink()
        (self.root / 'crontab').unlink()
        result = self.run_tool('restore', archive, NO_IP='1', MTR_ABSENT='1')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.path('/root/cert/example.com/fullchain.pem').is_symlink())
        self.assertTrue(self.path('/root/cert/example.com/privkey.pem').exists())
        self.assertIn('192.0.2.10', self.path('/var/www/diagnostics/index.html').read_text())
        self.assertIn('Cannot detect current IPv4', result.stderr)
        self.assertFalse((self.root / 'crontab').exists())

    def test_restore_dependencies_and_timer_contract(self):
        archive = self.backup()
        missing = 'certbot python3-configobj python3-cryptography procps iproute2 tar gzip tzdata'
        (self.root / 'commands').write_text('')
        (self.root / 'crontab').write_text('@hourly /opt/unrelated\n' + CRON + '\n' + CRON + '\n')
        result = self.run_tool('restore', archive, MISSING_PACKAGES=missing)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = self.commands()
        packages = [package for c in calls if c[:2] == ['apt-get', 'install'] for package in c[4:]]
        self.assertCountEqual(packages, missing.split())
        self.assertNotIn('cron', packages)
        self.assertNotIn('python3-certbot-nginx', packages)
        activation = calls.index(['systemctl', 'enable', '--now', 'certbot.timer'])
        self.assertGreater(activation, calls.index(['systemctl', 'start', 'nginx']))
        for command in ('is-active', 'is-enabled'):
            self.assertIn(['systemctl', command, '--quiet', 'certbot.timer'], calls)
        self.assertEqual((self.root / 'crontab').read_text(), '@hourly /opt/unrelated\n')
        self.assertEqual(json.loads((self.root / 'services.json').read_text())['certbot.timer'], 'active')
        self.assertTrue(json.loads((self.root / 'enabled.json').read_text())['certbot.timer'])

    def test_restore_bootstraps_archive_tools_before_first_use(self):
        archive = self.backup()
        saved_archive = archive.read_bytes()
        self.write('/etc/x-ui/marker', 'unchanged')
        for name in ('python3', 'gzip'):
            wrapper = self.bin / name
            wrapper.write_text(MOCK.replace('#!/usr/bin/env python3', '#!' + sys.executable + ' -S', 1))
            wrapper.chmod(0o755)
        self.env.update(REAL_PYTHON3=sys.executable, REAL_GZIP=shutil.which('gzip'))
        for failed in (True, False):
            with self.subTest(bootstrap_failure=failed):
                (self.root / 'commands').write_text('')
                result = self.run_tool('restore', archive, MISSING_PACKAGES='python3 gzip tar',
                                       FAIL_APT='install' if failed else '')
                calls = self.commands()
                self.assertEqual(archive.read_bytes(), saved_archive)
                if failed:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertNotIn('Restore completed successfully.', result.stdout)
                    self.assertEqual(self.path('/etc/x-ui/marker').read_text(), 'unchanged')
                    # python3 -I only formats the [FAIL] frame text and falls back to unwrapped text while missing.
                    self.assertFalse(any(c[0] in ('python3', 'gzip', 'tar') and c[:3] != ['python3', '-I', '-c']
                                         or c[:2] == ['systemctl', 'stop'] for c in calls))
                    self.assertIn('Пакеты / Packages: python3 gzip tar\nE: Unable to locate package fixture-failure\n', result.stderr)
                else:
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn('Restore completed successfully.', result.stdout)
                    install = calls.index(['apt-get', 'install', '-y', '--no-install-recommends', 'python3', 'gzip', 'tar'])
                    gzip_test = next(i for i, c in enumerate(calls) if c[:2] == ['gzip', '-t'])
                    validation = next(i for i, c in enumerate(calls) if c[:3] == ['python3', '-', str(archive)])
                    extraction = next(i for i, c in enumerate(calls) if c[:2] == ['tar', '-xzf'])
                    self.assertLess(install, gzip_test)
                    self.assertLess(gzip_test, validation)
                    self.assertLess(validation, extraction)

    def test_restore_renewal_failures_never_report_success(self):
        for env in ({'FAIL_CERTBOT_ENABLE': '1'}, {'FAIL_CRON_WRITE': '1'}, {'FAIL_HEALTH_SERVICE': 'certbot.timer'},
                    *({'BREAK_FINAL_RENEWAL': state} for state in ('active', 'enabled'))):
            with self.subTest(failure=env):
                f = PersonalBackup('runTest'); f.setUp()
                self.addCleanup(f.doCleanups)
                archive = f.backup()
                f.write('/etc/x-ui/target-marker', 'previous target')
                initial_services = json.loads((f.root/'services.json').read_text())
                initial_enabled = json.loads((f.root/'enabled.json').read_text())
                (f.root / 'commands').write_text('')
                (f.root / 'crontab').write_text((CRON+'\n' if 'FAIL_CRON_WRITE' in env else '')+'@daily unrelated\n')
                result = f.run_tool('restore', archive, FAIL_ONCE='1', **env)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('Restore completed successfully.', result.stdout)
                self.assertIn('[FAIL]', result.stderr)

                calls = f.commands()
                self.assertEqual(f.path('/etc/x-ui/target-marker').read_text(), 'previous target')
                self.assertEqual(json.loads((f.root/'services.json').read_text()), initial_services)
                self.assertEqual({k for k,v in json.loads((f.root/'enabled.json').read_text()).items() if v},
                                 {k for k,v in initial_enabled.items() if v})
                self.assertFalse(list(f.path('/var/backups/x-ui').glob('.restore-*')))
                if 'FAIL_CRON_WRITE' in env:
                    self.assertIn(['crontab','-'], calls)
                else:
                    self.assertIn(['systemctl','enable','--now','certbot.timer'], calls)
                if 'BREAK_FINAL_RENEWAL' in env:
                    self.assertIn(['fault','renewal',env['BREAK_FINAL_RENEWAL']], calls)
                retained = False
                self.assertEqual(bool(list(f.path('/var/backups/x-ui').glob('.rollback-*'))), retained)
                self.assertIn('Automatic rollback could not be verified' if retained else
                              'Previous managed state/service states restored and checked', result.stderr)
                self.assertIn('@daily unrelated\n', (f.root/'crontab').read_text())
                with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                    self.assertEqual(db.execute('PRAGMA quick_check').fetchone()[0], 'ok')

    def test_v2_is_explicitly_rejected_without_extraction(self):
        archive = self.changed_archive(self.backup(), metadata={'format_version': 2})
        (self.root / 'commands').write_text('')
        self.write('/etc/x-ui/marker', 'unchanged')
        result = self.run_tool('restore', archive)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Legacy backup format 2 is not supported', result.stderr)
        self.assertIn('matching older x-ui-backup version', result.stderr)
        self.assertEqual(self.path('/etc/x-ui/marker').read_text(), 'unchanged')
        self.assertFalse(any(c[:2] == ['tar', '-xzf'] or c[:2] == ['systemctl', 'stop'] for c in self.commands()))

    def test_backup_host_support_matrix(self):
        result = subprocess.run(['bash','-c','source "$1"; dpkg() { echo riscv64; }; host_identity',
                                 'fixture',str(self.script)],env=self.env,text=True,capture_output=True)
        self.assertEqual(result.returncode,1)
        self.assertIn('riscv64',result.stderr)
        for os_id,version,accepted in (('ubuntu','24.04',True),('ubuntu','26.04',True),('debian','13',True),('debian','12',False),('ubuntu','22.04',False)):
            with self.subTest(os_id=os_id,version=version):
                self.write('/etc/os-release', f'ID={os_id}\nVERSION_ID="{version}"\n')
                result = subprocess.run(['bash','-c','source "$1"; host_identity; echo accepted','fixture',str(self.script)],
                                        env=self.env,text=True,capture_output=True)
                self.assertEqual(result.returncode,0 if accepted else 1,result.stderr)
                self.assertEqual('accepted' in result.stdout,accepted)

    def test_backup_preserves_unhealthy_or_inactive_user_state(self):
        for scenario in ('tls-eof','vision-disabled','transports-disabled','timer-disabled',
                         'timer-inactive','acme','nginx','stopped','renewal-config'):
            with self.subTest(scenario=scenario):
                f=PersonalBackup('runTest'); f.setUp(); self.addCleanup(f.doCleanups)
                if scenario in ('tls-eof','vision-disabled'): f.seed_vision()
                with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                    if scenario=='vision-disabled': db.execute("UPDATE inbounds SET enable=0 WHERE tag='inbound-12000'")
                    if scenario=='transports-disabled': db.execute("UPDATE inbounds SET enable=0 WHERE protocol IN ('vless','hysteria')")
                    expected=db.execute('SELECT id,enable,settings,stream_settings FROM inbounds ORDER BY id').fetchall()
                services=json.loads((f.root/'services.json').read_text())
                if scenario=='stopped': services['x-ui']='inactive'
                if scenario=='timer-inactive': services['certbot.timer']='inactive'
                (f.root/'services.json').write_text(json.dumps(services))
                enabled={'certbot.timer':scenario!='timer-disabled'}
                (f.root/'enabled.json').write_text(json.dumps(enabled))
                if scenario=='renewal-config':
                    conf=f.path('/etc/letsencrypt/renewal/example.com.conf')
                    conf.write_text(conf.read_text().replace('authenticator = webroot','authenticator = standalone'))
                flags={'FAIL_VISION_TLS':'1'} if scenario=='tls-eof' else {}
                if scenario=='transports-disabled': flags['DEAD_XRAY']='1'
                if scenario=='acme': flags['FAIL_ACME']='1'
                if scenario=='nginx': flags['FAIL_NGINX']='1'
                archive=f.backup(**flags)
                self.assertEqual(json.loads((f.root/'services.json').read_text()),services)
                self.assertEqual(json.loads((f.root/'enabled.json').read_text()),enabled)
                calls=f.commands()
                self.assertFalse(any(c[0] in ('curl','ss','nginx') for c in calls),calls)
                if scenario=='stopped': self.assertNotIn(['systemctl','start','x-ui'],calls)
                with tarfile.open(archive) as saved:
                    copied=Path(f.temp.name)/'archived.db'
                    copied.write_bytes(saved.extractfile(f.member('/etc/x-ui/x-ui.db')).read())
                with sqlite3.connect(copied) as db:
                    self.assertEqual(db.execute('PRAGMA quick_check').fetchone()[0],'ok')
                    self.assertEqual(db.execute('SELECT id,enable,settings,stream_settings FROM inbounds ORDER BY id').fetchall(),expected)

    def seed_hysteria_cover(self):
        from test_personal_xhttp import seed, render
        f=self
        rows,hosts=seed(domain='example.com',reality_domain='reality.example.com')
        with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
            for row in rows.values():
                db.execute('UPDATE inbounds SET listen=?,port=?,stream_settings=?,enable=0 WHERE id=?',
                    (relocated(row['listen'],f.root),int(row['port']),relocated(row['stream_settings'],f.root),row['id']))
            for host in hosts:db.execute('UPDATE hosts SET address=? WHERE id=?',(host['address'],host['id']))
        f.write('/etc/nginx/stream-enabled/stream.conf',relocated(render('cat > /etc/nginx/stream-enabled/stream.conf',domain='example.com',reality_domain='reality.example.com'),f.root))
        backend='/etc/nginx/sites-available/hysteria-cover.conf'
        enabled='/etc/nginx/sites-enabled/hysteria-cover.conf'
        text=relocated(render('cat > /etc/nginx/sites-available/hysteria-cover.conf',domain='example.com',reality_domain='reality.example.com'),f.root)
        f.write(backend,text,0o600);f.path(enabled).parent.mkdir(parents=True,exist_ok=True)
        f.path(enabled).symlink_to(f.path(backend))
        f.write('/var/www/html/cover-reality/index.html','independent cover\n')
        f.write('/etc/x-ui/cover-sites.json','{"reality":{"template":"B1"}}\n',0o600)
        return backend, text

    def add_node_inbound_fixture(self, protocol, node_id, enabled, *, masquerade=False, remote_tls=False):
        """Copy a supported local role into a distinct 3x-ui node without changing it."""
        port = 8443 if protocol == 'vless' else 443
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            db.row_factory = sqlite3.Row
            if not any(row[1] == 'node_id' for row in db.execute('PRAGMA table_info(inbounds)')):
                db.execute('ALTER TABLE inbounds ADD COLUMN node_id INTEGER')
            source = db.execute('SELECT * FROM inbounds WHERE protocol=? AND CAST(port AS INTEGER)=? AND node_id IS NULL',
                                (protocol, port)).fetchone()
            self.assertIsNotNone(source)
            record = dict(source)
            del record['id']
            record.update(node_id=node_id, enable=enabled, remark=f'node-{node_id}-{protocol}',
                          tag=f'node-{node_id}-{protocol}')
            stream = json.loads(record['stream_settings'])
            if masquerade:
                stream['hysteriaSettings']['masquerade'] = {
                    'type':'proxy', 'url':'unix:/run/3x-ui-hysteria-cover.sock', 'rewriteHost':False}
            if remote_tls:
                for cert in stream.get('tlsSettings',{}).get('certificates',[]):
                    cert['certificateFile'] = '/remote-node/fullchain.pem'
                    cert['keyFile'] = '/remote-node/privkey.pem'
            record['stream_settings'] = json.dumps(stream)
            columns = list(record)
            db.execute('INSERT INTO inbounds ('+','.join(columns)+') VALUES ('+
                       ','.join('?' for _ in columns)+')', [record[column] for column in columns])

    def test_backup_inspect_restore_installer_layout_without_ws_grpc(self):
        from test_personal_xhttp import MAIN, SHARED, cover_rate_snippets, render, seed

        self.seed_hysteria_cover()
        variables = dict(domain='example.com', reality_domain='reality.example.com', sub_port='10003', INSTALL_WS_GRPC='n')
        rows, hosts = seed(**variables)
        self.assertEqual(set(rows), {'reality', 'xhttp', 'hysteria2'})
        shared = relocated(render(SHARED, **variables), self.root)
        self.write('/etc/nginx/snippets/includes.conf', shared)
        self.write('/etc/nginx/sites-available/example.com', relocated(render(MAIN, **variables), self.root))
        nginx = self.path('/etc/nginx/nginx.conf')
        zones=cover_rate_snippets(nginx.parent)
        nginx.write_text(nginx.read_text().replace('http {',f'http {{\n{zones}\n',1)
                         .replace('server { listen','server { set $hack 0; set $serve_clash_yaml 0; listen',1))
        path = self.path('/etc/x-ui/x-ui.db')
        with sqlite3.connect(path) as db:
            db.execute('DELETE FROM hosts')
            db.execute('DELETE FROM inbounds')
            for table, records in (('inbounds', rows.values()), ('hosts', hosts)):
                for row in records:
                    if table == 'inbounds':
                        row = {**row, 'port': int(row['port']), 'enable': int(row['enable'])}
                    keys = tuple(row)
                    db.execute('INSERT INTO '+table+' ('+','.join(keys)+') VALUES ('+','.join('?' for _ in keys)+')',
                               [relocated(value, self.root) if isinstance(value, str) else value for value in row.values()])

        def state():
            with sqlite3.connect(path) as db:
                return {table: db.execute('SELECT * FROM '+table+' ORDER BY id').fetchall()
                        for table in ('inbounds', 'hosts')}

        original = state()
        archive = self.backup()
        inspected = self.run_tool('inspect', archive)
        self.assertEqual(inspected.returncode, 0, inspected.stderr)
        self.assertEqual(json.loads(inspected.stdout)['format_version'], 3)
        with sqlite3.connect(path) as db:
            db.execute("UPDATE hosts SET remark='replaced'")
        result = self.run_tool('restore', archive)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertEqual(state(), original)
        self.assertEqual(self.path('/etc/nginx/snippets/includes.conf').read_text(), shared)

    def test_hysteria_cover_restore_ignores_remote_nodes(self):
        from test_personal_xhttp import PANEL_DEFAULT_MASQUERADE

        self.seed_hysteria_cover()
        # Remote Hysteria2 can share UDP/443; remote REALITY can share :8443.
        # Their TLS files belong to other servers, not the backed-up local VPS.
        self.add_node_inbound_fixture('hysteria', 2, 1, remote_tls=True)
        self.add_node_inbound_fixture('hysteria', 3, 0, remote_tls=True)
        self.add_node_inbound_fixture('vless', 4, 1)
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            iid, value = db.execute("SELECT id,stream_settings FROM inbounds WHERE protocol='hysteria' AND node_id IS NULL").fetchone()
            stream = json.loads(value)
            masq = stream['hysteriaSettings']['masquerade']
            stream['hysteriaSettings']['masquerade'] = {**PANEL_DEFAULT_MASQUERADE, **masq, 'xForwarded': False}
            db.execute('UPDATE inbounds SET stream_settings=? WHERE id=?', (json.dumps(stream), iid))
            before = db.execute('SELECT id,node_id,enable,protocol,stream_settings FROM inbounds ORDER BY id').fetchall()
        archive = self.backup()
        saved_archive = archive.read_bytes()
        result = self.run_tool('restore', archive)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with sqlite3.connect(self.path('/etc/x-ui/x-ui.db')) as db:
            after = db.execute('SELECT id,node_id,enable,protocol,stream_settings FROM inbounds ORDER BY id').fetchall()
        self.assertEqual(after, before)
        self.assertEqual(archive.read_bytes(), saved_archive)

    def test_legacy_local_hysteria_ignores_remote_masquerade(self):
        from test_personal_xhttp import PANEL_DEFAULT_MASQUERADE

        # The old local layout must not be mistaken for a new local HTTP/3 cover.
        self.add_node_inbound_fixture('hysteria', 2, 0, masquerade=True)
        for masq in (None, PANEL_DEFAULT_MASQUERADE):
            with self.subTest(default_404=masq is not None):
                path = self.path('/etc/x-ui/x-ui.db')
                with sqlite3.connect(path) as db:
                    if masq is not None:
                        db.execute("""UPDATE inbounds SET stream_settings=json_set(
                            stream_settings, '$.hysteriaSettings.masquerade', json(?))
                            WHERE protocol='hysteria' AND node_id IS NULL""", (json.dumps(masq),))
                    original = db.execute('SELECT * FROM inbounds ORDER BY id').fetchall()
                archive = self.backup()
                result = self.run_tool('restore', archive)
                archive.unlink()
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                with sqlite3.connect(path) as db:
                    self.assertEqual(db.execute('SELECT * FROM inbounds ORDER BY id').fetchall(), original)

    def test_hysteria_cover_still_rejects_conflicting_local_roles(self):
        self.seed_hysteria_cover()
        self.add_node_inbound_fixture('hysteria', 0, 0)
        archive = self.backup()
        (self.root / 'commands').write_text('')
        result = self.run_tool('restore', archive)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Ambiguous staged Hysteria cover', result.stdout + result.stderr)
        self.assertFalse(any(c[:2] == ['systemctl', 'stop'] for c in self.commands()))

    def test_hysteria_cover_restore_after_panel_save(self):
        self.seed_hysteria_cover()
        path = self.path('/etc/x-ui/x-ui.db')
        with sqlite3.connect(path) as db:
            db.execute("""UPDATE inbounds SET stream_settings=json_set(
                stream_settings, '$.hysteriaSettings.masquerade.insecure', json('false'))
                WHERE protocol='hysteria'""")
            original = db.execute("SELECT * FROM inbounds ORDER BY id").fetchall()
        archive = self.backup()
        with sqlite3.connect(path) as db:
            db.execute("UPDATE inbounds SET enable=1 WHERE protocol='hysteria'")
        result = self.run_tool('restore', archive)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("SELECT * FROM inbounds ORDER BY id").fetchall(), original)

    def test_hysteria_cover_restore_refuses_invalid_inbound_before_cutover(self):
        self.seed_hysteria_cover()
        path = self.path('/etc/x-ui/x-ui.db')
        with sqlite3.connect(path) as db:
            original, = db.execute("SELECT stream_settings FROM inbounds WHERE protocol='hysteria'").fetchone()
        for field, value, cause in (
            ('hysteriaSettings.masquerade.url', 'unix:/wrong.sock', 'cover backend'),
            ('hysteriaSettings.masquerade.type', 'file', 'requires proxy mode'),
            ('hysteriaSettings.masquerade.type', '', 'requires proxy mode'),
            ('hysteriaSettings.masquerade.rewriteHost', True, 'must preserve Host'),
            ('security', 'none', 'requires TLS'),
            ('tlsSettings.rejectUnknownSni', False, 'SNI policy'),
            ('tlsSettings.serverName', 'example.com', 'SNI policy'),
            ('tlsSettings.certificates[0].certificateFile', '/root/cert/example.com/fullchain.pem',
             'Unowned Hysteria REALITY certificate'),
        ):
            with self.subTest(field=field, cause=cause):
                with sqlite3.connect(path) as db:
                    db.execute("""UPDATE inbounds SET stream_settings=json_set(?, ?, json(?))
                        WHERE protocol='hysteria'""", (original, '$.'+field, json.dumps(value)))
                archive = self.backup()
                with sqlite3.connect(path) as db:
                    db.execute("UPDATE inbounds SET stream_settings=? WHERE protocol='hysteria'", (original,))
                before = path.read_bytes()
                (self.root / 'commands').write_text('')
                result = self.run_tool('restore', archive)
                archive.unlink()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(cause, result.stderr)
                self.assertFalse(any(c[:2] == ['systemctl', 'stop'] for c in self.commands()))
                self.assertEqual(path.read_bytes(), before)

    def test_hysteria_cover_restore_and_unknown_backend_refusal(self):
        f=self
        backend,text=self.seed_hysteria_cover()
        archive=f.backup();original=archive.read_bytes()
        # Staged validation must use the archive DB, never target/live state.
        with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
            db.execute("UPDATE inbounds SET stream_settings=json_set(stream_settings,'$.hysteriaSettings.masquerade.url','unix:/wrong.sock') WHERE protocol='hysteria'")
        result=f.run_tool('restore',archive)
        self.assertEqual(result.returncode,0,result.stderr)
        with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
            self.assertTrue(all(value==0 for value, in db.execute('SELECT enable FROM inbounds')))
        self.assertEqual(f.path(backend).read_text(),text)
        self.assertEqual(f.path('/var/www/html/cover-reality/index.html').read_text(),'independent cover\n')
        self.assertEqual(archive.read_bytes(),original)
        f.write('/etc/x-ui/target-marker','preserved')
        failed=f.run_tool('restore',archive,FAIL_HEALTH_SERVICE='mtr-backend',FAIL_ONCE='1')
        self.assertNotEqual(failed.returncode,0)
        self.assertIn('Previous managed state/service states restored and checked',failed.stderr)
        self.assertEqual(f.path('/etc/x-ui/target-marker').read_text(),'preserved')
        self.assertEqual(f.path(backend).read_text(),text)
        # Tampered new objects are rejected before stopping the target services.
        for label,changed in (('root',text.replace('/cover-reality','/cover-panel')),
                              ('proxy',text.replace('try_files $uri $uri/ =404;','proxy_pass http://127.0.0.1:10002;'))):
            with self.subTest(fault=label):
                f.write(backend,changed,0o600)
                existing=set(f.path('/var/backups/x-ui').glob('*.tar.gz'));f.backup()
                bad=next(iter(set(f.path('/var/backups/x-ui').glob('*.tar.gz'))-existing))
                (f.root/'commands').write_text('')
                result=f.run_tool('restore',bad)
                self.assertNotEqual(result.returncode,0)
                self.assertFalse(any(c[:2]==['systemctl','stop'] for c in f.commands()))
                self.assertEqual(f.path(backend).read_text(),changed)
                f.write(backend,text,0o600)

    def test_restore_and_rollback_preserve_disabled_transports_without_network(self):
        f=self; f.seed_vision()
        with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
            db.execute("UPDATE inbounds SET enable=0 WHERE protocol IN ('vless','hysteria')")
            expected=db.execute('SELECT id,enable,settings,stream_settings FROM inbounds ORDER BY id').fetchall()
        archive=f.backup()
        original=archive.read_bytes()
        for failure in (False,True):
            with self.subTest(rollback=failure):
                marker=f.path('/etc/x-ui/target-marker'); marker.write_text('previous')
                (f.root/'commands').write_text('')
                result=f.run_tool('restore',archive,DEAD_XRAY='1',FAIL_VISION_TLS='1',FAIL_ACME='1',
                                  FAIL_HEALTH_SERVICE='mtr-backend' if failure else '',FAIL_ONCE='1' if failure else '')
                self.assertEqual(result.returncode,1 if failure else 0,result.stdout+result.stderr)
                if failure:
                    self.assertEqual(marker.read_text(),'previous')
                    self.assertIn('Previous managed state/service states restored and checked',result.stderr)
                else: self.assertIn('Restore completed successfully.',result.stdout)
                with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                    self.assertEqual(db.execute('PRAGMA quick_check').fetchone()[0],'ok')
                    self.assertEqual(db.execute('SELECT id,enable,settings,stream_settings FROM inbounds ORDER BY id').fetchall(),expected)
                self.assertEqual(archive.read_bytes(),original)
                self.assertFalse(any(c[0] == 'curl' for c in f.commands()))
                for call in f.commands():
                    if call[0] == 'ss':
                        self.assertEqual(call, ['ss','-H','-ltnp','sport = :10002'])
                self.assertFalse(list(f.path('/var/backups/x-ui').glob('.rollback-*')))

    def test_backup_still_fails_for_corrupt_db_or_failed_service_resume(self):
        for failure in ('database','resume','copy-cleanup'):
            with self.subTest(failure=failure):
                f=PersonalBackup('runTest'); f.setUp(); self.addCleanup(f.doCleanups)
                flags={}
                if failure=='database': f.path('/etc/x-ui/x-ui.db').write_bytes(b'not sqlite')
                if failure=='resume': flags['FAIL_HEALTH_SERVICE']='x-ui'
                if failure=='copy-cleanup': flags.update(FAIL_COPY='1',FAIL_HEALTH_SERVICE='x-ui')
                result=f.run_tool('backup',**flags)
                self.assertNotEqual(result.returncode,0)
                self.assertNotIn('Backup completed successfully.',result.stdout)
                self.assertFalse(list(f.path('/var/backups/x-ui').glob('*.tar.gz')))
                self.assertFalse(list(f.path('/var/backups/x-ui').glob('*.partial')))
                if failure!='database': self.assertIn('Cannot',result.stderr)

    def test_backup_pauses_certbot_before_collection_and_resumes_on_success(self):
        self.backup()
        calls=self.commands()
        pause=calls.index(['systemctl','stop','certbot.timer'])
        idle=calls.index(['systemctl','is-active','certbot.service'])
        collection=next(i for i,c in enumerate(calls) if c[0]=='cp' and str(self.path('/etc/letsencrypt')) in c)
        resume=calls.index(['systemctl','start','certbot.timer'])
        self.assertLess(pause,idle);self.assertLess(idle,collection);self.assertLess(collection,resume)
        self.assertEqual(json.loads((self.root/'services.json').read_text())['certbot.timer'],'active')
        self.assertTrue(json.loads((self.root/'enabled.json').read_text())['certbot.timer'])
        self.assertNotIn(['systemctl','stop','certbot.service'],calls)

    def test_active_certbot_prevents_backup_and_restore_without_killing_it(self):
        archive=self.backup()
        for operation in ('backup','restore'):
            states=(('active','active'),('activating','active'))
            if operation=='restore':states+=(('active','inactive'),)
            for running,timer_state in states:
                with self.subTest(operation=operation,running=running,timer_state=timer_state):
                    services=json.loads((self.root/'services.json').read_text())
                    services['certbot.service']=running
                    services['certbot.timer']=timer_state
                    (self.root/'services.json').write_text(json.dumps(services))
                    self.write('/etc/x-ui/marker','unchanged')
                    (self.root/'commands').write_text('')
                    args=('backup',) if operation=='backup' else ('restore',archive)
                    result=self.run_tool(*args)
                    self.assertNotEqual(result.returncode,0)
                    self.assertIn('retry after it finishes',result.stderr)
                    self.assertNotIn('completed successfully.',result.stdout)
                    self.assertEqual(self.path('/etc/x-ui/marker').read_text(),'unchanged')
                    calls=self.commands()
                    self.assertFalse(any(c[0]=='cp' for c in calls))
                    self.assertNotIn(['systemctl','stop','certbot.service'],calls)
                    state=json.loads((self.root/'services.json').read_text())
                    self.assertEqual(state['certbot.service'],running)
                    self.assertEqual(state['certbot.timer'],timer_state)
                    self.assertEqual(list(self.path('/var/backups/x-ui').glob('*.tar.gz')),[archive])

    def test_backup_failure_restores_timer_and_resume_failure_is_fatal(self):
        for failure in ({'FAIL_COPY':'1'},{'CORRUPT_ARCHIVE':'1'},{'FAIL_TIMER_OPERATION':'stop'},
                        {'FAIL_TIMER_OPERATION':'start'}):
            with self.subTest(failure=failure):
                services=json.loads((self.root/'services.json').read_text());services['certbot.timer']='active'
                (self.root/'services.json').write_text(json.dumps(services))
                (self.root/'commands').write_text('')
                result=self.run_tool('backup',**failure)
                self.assertNotEqual(result.returncode,0)
                self.assertNotIn('Backup completed successfully.',result.stdout)
                self.assertEqual(['systemctl','start','certbot.timer'] in self.commands(),
                                 failure.get('FAIL_TIMER_OPERATION') != 'stop')
                if failure.get('FAIL_TIMER_OPERATION')!='start':
                    self.assertEqual(json.loads((self.root/'services.json').read_text())['certbot.timer'],'active')
                else:self.assertIn('Cannot restore certbot.timer',result.stderr)
                self.assertFalse(list(self.path('/var/backups/x-ui').glob('*.tar.gz')))

    def test_restore_pauses_certbot_before_replacement_and_validates_after_activation(self):
        archive=self.backup()
        # An unchanged renewal file no longer needs a replacement.
        renewal=self.path('/etc/letsencrypt/renewal/example.com.conf')
        incoming=renewal.read_bytes()
        renewal.write_bytes(incoming+b'\n# different target\n')
        (self.root/'commands').write_text('')
        result=self.run_tool('restore',archive)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        calls=self.commands()
        pause=calls.index(['systemctl','stop','certbot.timer'])
        idle=calls.index(['systemctl','is-active','certbot.service'])
        replacement=next(i for i,c in enumerate(calls) if c[0]=='cp' and
                         c[-2].endswith('/certbot.next/renewal/'+renewal.name) and Path(c[-1]).parent.parent==renewal.parent)
        self.assertEqual(renewal.read_bytes(),incoming)
        activation=calls.index(['systemctl','enable','--now','certbot.timer'])
        health=calls.index(['systemctl','is-enabled','--quiet','certbot.timer'],activation)
        self.assertLess(pause,idle);self.assertLess(idle,replacement)
        self.assertLess(replacement,activation);self.assertLess(activation,health)
        for failure in ({'FAIL_TIMER_OPERATION':'stop'},{'FAIL_PYTHON_IMPORT':'1'}):
            self.write('/etc/x-ui/marker','unchanged')
            (self.root/'commands').write_text('')
            result=self.run_tool('restore',archive,**failure)
            self.assertNotEqual(result.returncode,0)
            self.assertNotIn('Restore completed successfully.',result.stdout)
            self.assertEqual(self.path('/etc/x-ui/marker').read_text(),'unchanged')
            self.assertFalse(any(c[0]=='cp' for c in self.commands()))

    def test_setcap_failure_is_best_effort_but_service_health_is_required(self):
        archive = self.backup()
        expected_calls = [['setcap', 'cap_net_raw+ep', str(self.bin / name)] for name in ('mtr', 'mtr-packet')]
        for binary in ('mtr', 'mtr-packet'):
            with self.subTest(binary=binary):
                (self.root / 'commands').write_text('')
                result = self.run_tool('restore', archive, FAIL_SETCAP=binary)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('Restore completed successfully.', result.stdout)
                self.assertIn(f'[WARN] Could not set CAP_NET_RAW file capability on {binary};', result.stderr)
                self.assertIn('systemd AmbientCapabilities', result.stderr)
                self.assertNotIn('[FAIL]', result.stdout + result.stderr)
                calls = self.commands()
                self.assertEqual([c for c in calls if c[0] == 'setcap'], expected_calls)
                health = calls.index(['systemctl', 'is-active', '--quiet', 'mtr-backend'])
                self.assertGreater(health, calls.index(['systemctl', 'start', 'mtr-backend']))

        result = self.run_tool('restore', archive, FAIL_SETCAP='mtr mtr-packet', FAIL_HEALTH_SERVICE='mtr-backend')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('[FAIL] mtr-backend is not active', result.stderr)
        self.assertNotIn('Restore completed successfully.', result.stdout)

    def test_rollback_preserves_stopped_invalid_nginx_and_active_failure_is_unverified(self):
        self.assertTrue(os.environ.get('NGINX_BIN'),'Real nginx is required for this rollback regression')
        for active in ('inactive','active'):
            with self.subTest(original=active):
                f=PersonalBackup('runTest');f.setUp();self.addCleanup(f.doCleanups)
                archive=f.backup();before=archive.read_bytes()
                states=json.loads((f.root/'services.json').read_text());states['nginx']=active
                (f.root/'services.json').write_text(json.dumps(states))
                f.write('/etc/nginx/nginx.conf','invalid old nginx;\n')
                result=f.run_tool('restore',archive,FAIL_HEALTH_SERVICE='mtr-backend',FAIL_ONCE='1')
                self.assertNotEqual(result.returncode,0)
                self.assertTrue((f.root/'fault-used').exists(),'post-mutation health fault reached')
                self.assertEqual(f.path('/etc/nginx/nginx.conf').read_text(),'invalid old nginx;\n')
                self.assertEqual(archive.read_bytes(),before)
                self.assertNotIn('Restore completed successfully',result.stdout)
                if active=='inactive':
                    self.assertEqual(json.loads((f.root/'services.json').read_text())['nginx'],'inactive')
                    self.assertNotIn(['systemctl','start','nginx'],f.commands())
                    self.assertIn('Previous managed state/service states restored and checked',result.stderr)
                    self.assertFalse(list(f.path('/var/backups/x-ui').glob('.rollback-*')))
                else:
                    self.assertIn('Automatic rollback could not be verified',result.stderr)
                    self.assertTrue(list(f.path('/var/backups/x-ui').glob('.rollback-*')))

    def test_restore_preserves_equivalent_commented_or_blocked_rules(self):
        archive=self.backup()
        result=self.run_tool('restore',archive,UFW_ADDED="ufw allow 80/tcp comment 'keep'\nufw deny 443/udp")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotIn(['ufw','allow','80/tcp'],self.commands())
        self.assertNotIn(['ufw','allow','443/udp'],self.commands())
        self.assertIn(['ufw','allow','443/tcp'],self.commands())

    def test_rollback_restores_ufw_rules_without_enabling_inactive_firewall(self):
        for state,failure in (('inactive',False),('active',False),('active',True)):
            with self.subTest(state=state,recovery_failure=failure):
                f=PersonalBackup('runTest');f.setUp();self.addCleanup(f.doCleanups)
                archive=f.backup()
                for name in ('user.rules','user6.rules'):
                    f.write('/etc/ufw/'+name,'SSH administrator rule\ncustom administrator rule\n',0o640)
                original={name:(f.path('/etc/ufw/'+name).read_bytes(),f.path('/etc/ufw/'+name).stat()) for name in ('user.rules','user6.rules')}
                result=f.run_tool('restore',archive,SCOPED_EFFECTS='1',UFW_STATE=state,
                                  FAIL_UFW_RECOVERY='1' if failure else '',FAIL_HEALTH_SERVICE='mtr-backend',FAIL_ONCE='1')
                self.assertNotEqual(result.returncode,0)
                self.assertTrue((f.root/'fault-used').exists())
                self.assertIn(['ufw','allow','443/udp'],f.commands())
                for name,(data,metadata) in original.items():
                    path=f.path('/etc/ufw/'+name);self.assertEqual(path.read_bytes(),data)
                    self.assertEqual((path.stat().st_uid,path.stat().st_gid,stat.S_IMODE(path.stat().st_mode)),
                                     (metadata.st_uid,metadata.st_gid,stat.S_IMODE(metadata.st_mode)))
                self.assertFalse(any(c[0]=='ufw' and any(v in c for v in ('enable','disable','reset')) for c in f.commands()))
                if state=='active':self.assertIn(['ufw','reload'],f.commands())
                self.assertIn('Automatic rollback could not be verified' if failure else 'Previous managed state/service states restored and checked',result.stderr)
                self.assertEqual(bool(list(f.path('/var/backups/x-ui').glob('.rollback-*'))),failure)
                if failure:
                    recovery=next(f.path('/var/backups/x-ui').glob('.rollback-*'))
                    self.assertEqual(stat.S_IMODE(recovery.stat().st_mode),0o700)
                    saved = recovery/'ufw/user.rules'
                    self.assertEqual(saved.read_bytes(), original['user.rules'][0])
                    saved.rename(recovery/'user.rules.damaged-fixture')
                    retried = f.run_tool('backup', UFW_STATE=state)
                    self.assertNotEqual(retried.returncode, 0)
                    self.assertIn('ufw data failed integrity check', retried.stderr)
                    self.assertIn('Changes are blocked', retried.stderr)
                    self.assertEqual(f.path('/etc/ufw/user.rules').read_bytes(), original['user.rules'][0])
                    self.assertTrue((recovery.parent/'.restore-pending').exists())
                self.assertNotIn('Restore completed successfully',result.stdout)

    def test_rollback_restores_only_its_legacy_cron_edit_and_detects_conflict(self):
        for scenario in ('legacy','unrelated','absent','concurrent','write-failure'):
            with self.subTest(scenario=scenario):
                f=PersonalBackup('runTest');f.setUp();self.addCleanup(f.doCleanups)
                archive=f.backup();cron=f.root/'crontab'
                if scenario=='absent':cron.unlink()
                else:cron.write_text('@hourly unrelated\n'+(CRON+'\n' if scenario in ('legacy','concurrent','write-failure') else ''))
                original=cron.read_bytes() if cron.exists() else None
                result=f.run_tool('restore',archive,FAIL_HEALTH_SERVICE='mtr-backend',FAIL_ONCE='1',CONCURRENT_CRON='1' if scenario=='concurrent' else '',
                                  FAIL_CRON_RECOVERY='1' if scenario=='write-failure' else '')
                self.assertNotEqual(result.returncode,0);self.assertTrue((f.root/'fault-used').exists())
                writes=[c for c in f.commands() if c==['crontab','-']]
                if scenario in ('concurrent','write-failure'):
                    self.assertEqual(cron.read_text(),'@hourly unrelated\n'+('@daily administrator-change\n' if scenario=='concurrent' else ''))
                    self.assertIn('Automatic rollback could not be verified',result.stderr)
                    self.assertTrue(list(f.path('/var/backups/x-ui').glob('.rollback-*')))
                else:
                    self.assertEqual(cron.read_bytes() if cron.exists() else None,original)
                    self.assertEqual(len(writes),2 if scenario=='legacy' else 0)
                    self.assertIn('Previous managed state/service states restored and checked',result.stderr)
                self.assertNotIn('Restore completed successfully',result.stdout)

    def test_failed_restore_leaves_runtime_sysctl_and_previous_file_untouched(self):
        for scenario in ('different','no-old-file'):
            with self.subTest(scenario=scenario):
                f=PersonalBackup('runTest');f.setUp();self.addCleanup(f.doCleanups)
                archive=f.backup();file=f.path('/etc/sysctl.d/99-3x-ui-pro.conf')
                if scenario=='no-old-file':file.unlink()
                else:file.write_text('net.ipv4.tcp_sack=0\n')
                old=file.read_bytes() if file.exists() else None
                runtime={line.split('=',1)[0]:'7' for line in PARAMS};runtime['unrelated.value']='unchanged'
                (f.root/'runtime-sysctl.json').write_text(json.dumps(runtime))
                result=f.run_tool('restore',archive,FAIL_HEALTH_SERVICE='mtr-backend',FAIL_ONCE='1')
                self.assertNotEqual(result.returncode,0);self.assertTrue((f.root/'fault-used').exists())
                self.assertEqual(file.read_bytes() if file.exists() else None,old)
                self.assertFalse(any(c[0]=='sysctl' for c in f.commands()))
                self.assertEqual(json.loads((f.root/'runtime-sysctl.json').read_text()),runtime)
                self.assertIn('Previous managed state/service states restored and checked',result.stderr)
                self.assertFalse(list(archive.parent.glob('.rollback-*')))
                self.assertNotIn('Restore completed successfully',result.stdout)

    def test_rollback_restores_preexisting_acme_challenge_directory(self):
        archive=self.backup();before=archive.read_bytes()
        self.write('/var/www/acme/.well-known/acme-challenge/administrator-token','original challenge',0o640)
        self.write('/var/www/acme/foreign-resource','preserved')
        parents=[self.path('/var/www/acme'),self.path('/var/www/acme/.well-known')]
        for index,parent in enumerate(parents):
            os.chown(parent,12340+index,12350+index);parent.chmod(0o710+index)
        metadata=[(p.stat().st_uid,p.stat().st_gid,stat.S_IMODE(p.stat().st_mode)) for p in parents]
        directory=self.path('/var/www/acme/.well-known/acme-challenge');directory.chmod(0o710)
        result=self.run_tool('restore',archive,FAIL_HEALTH_SERVICE='mtr-backend',FAIL_ONCE='1')
        self.assertNotEqual(result.returncode,0);self.assertTrue((self.root/'fault-used').exists())
        self.assertIn('Previous managed state/service states restored and checked',result.stderr)
        self.assertEqual([(p.stat().st_uid,p.stat().st_gid,stat.S_IMODE(p.stat().st_mode)) for p in parents],metadata)
        self.assertEqual((directory/'administrator-token').read_text(),'original challenge')
        self.assertEqual(self.path('/var/www/acme/foreign-resource').read_text(),'preserved')
        self.assertEqual(stat.S_IMODE(directory.stat().st_mode),0o710)
        self.assertEqual(stat.S_IMODE((directory/'administrator-token').stat().st_mode),0o640)
        self.assertEqual(archive.read_bytes(),before)
        with tarfile.open(archive) as tar:self.assertFalse(any('acme-challenge' in m.name for m in tar))
        self.assertIn('Previous managed state/service states restored and checked',result.stderr)
        self.assertNotIn('Restore completed successfully',result.stdout)

    def test_rollback_removes_only_empty_acme_parents_created_by_restore(self):
        archive=self.backup();before=archive.read_bytes()
        for path in ('/var/www/acme/.well-known/acme-challenge','/var/www/acme/.well-known','/var/www/acme'):
            self.path(path).rmdir()
        self.assertFalse(self.path('/var/www/acme').exists())
        result=self.run_tool('restore',archive,FAIL_HEALTH_SERVICE='mtr-backend',FAIL_ONCE='1')
        self.assertNotEqual(result.returncode,0);self.assertTrue((self.root/'fault-used').exists())
        self.assertIn('Previous managed state/service states restored and checked',result.stderr)
        self.assertFalse(self.path('/var/www/acme').exists())
        self.assertFalse(list(self.path('/var/backups/x-ui').glob('.rollback-*')))
        self.assertEqual(archive.read_bytes(),before)
        self.assertNotIn('Restore completed successfully',result.stdout)

    def test_rollback_preserves_independent_acme_file(self):
        archive=self.backup()
        for path in ('/var/www/acme/.well-known/acme-challenge','/var/www/acme/.well-known','/var/www/acme'):
            self.path(path).rmdir()
        result=self.run_tool('restore',archive,FAIL_HEALTH_SERVICE='mtr-backend',FAIL_ONCE='1',CONCURRENT_ACME='1')
        self.assertNotEqual(result.returncode,0);self.assertTrue((self.root/'fault-used').exists())
        self.assertEqual(self.path('/var/www/acme/.well-known/independent-file').read_text(),'keep independent data')
        self.assertIn('independent contents',result.stderr)
        self.assertIn('Previous managed state/service states restored and checked',result.stderr)
        self.assertFalse(self.path('/var/www/acme/.well-known/acme-challenge').exists())
        self.assertNotIn('Restore completed successfully',result.stdout)
        self.assertFalse((archive.parent/'.restore-pending').exists())
        self.check_manager_after_recovery(archive, self.path('/var/www/acme/.well-known/independent-file'),
                                          'keep independent data')

    def test_restore_skips_unavailable_tuning(self):
        archive = self.backup()
        config = self.path('/etc/sysctl.d/99-3x-ui-pro.conf')
        config.unlink()
        self.write('/etc/x-ui/target-marker', 'previous')
        result = self.run_tool('restore', archive, UNSUPPORTED_KEY='fs.file-max', FAIL_SYSCTL='net.ipv4.tcp_sack')
        self.assertEqual(result.returncode, 0, result.stderr)
        for key in ('BBR', 'fs.file-max', 'net.ipv4.tcp_sack'):
            self.assertIn(key, result.stderr)
        self.assertEqual(config.read_text().splitlines(), [line for line in PARAMS[3:] if 'tcp_sack' not in line])
        self.assertFalse(self.path('/etc/x-ui/target-marker').exists())
        self.assertFalse((archive.parent/'.restore-pending').exists())
        self.assertEqual(json.loads((self.root/'services.json').read_text())['x-ui'], 'active')
        self.backup()

    def test_backup_and_restore_without_tuning(self):
        config = self.path('/etc/sysctl.d/99-3x-ui-pro.conf')
        config.unlink()
        archive = self.backup()
        config.write_text('fs.file-max=987654\n')
        result = self.run_tool('restore', archive)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(config.read_text(), 'fs.file-max=987654\n')
        self.assertFalse(any(c[0] == 'sysctl' for c in self.commands()))

    def arm_legacy_sysctl(self, snapshot):
        (snapshot/'sysctl.before').write_text('fs.file-max=7\n')
        (snapshot/'sysctl.after').write_text('fs.file-max=2097152\n')
        subprocess.run(['bash','-c','source "$1"; ROLLBACK_DIR=$2; arm_restore_effect sysctl',
                        'fixture', self.script, snapshot], env=self.env, check=True)

    def test_legacy_sysctl_recovery_warning_closes_journal(self):
        archive = self.backup()
        pending = self.interrupt_restore(archive, "    stage 'Restoring saved service states'")
        snapshot, = archive.parent.glob('.rollback-*')
        self.arm_legacy_sysctl(snapshot)
        runtime = self.root/'runtime-sysctl.json'
        runtime.write_text(json.dumps({'fs.file-max':'2097152'}))
        result = self.run_tool('recover-restore', FAIL_SYSCTL_RECOVERY='1')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Cannot restore sysctl fs.file-max', result.stderr)
        self.assertFalse(pending.exists())
        self.assertEqual(json.loads(runtime.read_text())['fs.file-max'], '2097152')
        self.backup()

    def test_mandatory_health_failures_never_report_success(self):
        for env in ({'FAIL_NGINX': '1'}, {'FAIL_HEALTH_SERVICE': 'mtr-backend'},
                    {'CORRUPT_RUNNING_DB': '1'}, {'FAIL_HEALTH_SERVICE': 'x-ui'}):
            with self.subTest(failure=env):
                f = PersonalBackup('runTest'); f.setUp()
                self.addCleanup(f.doCleanups)
                archive = f.backup()
                f.write('/etc/x-ui/target-marker', 'previous target')
                initial_services = json.loads((f.root/'services.json').read_text())
                initial_enabled = json.loads((f.root/'enabled.json').read_text())
                (f.root / 'commands').write_text('')
                result = f.run_tool('restore', archive, FAIL_ONCE='1', **env)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('Restore completed successfully.', result.stdout)
                if 'FAIL_NGINX' in env:
                    self.assertNotIn(['systemctl', 'start', 'nginx'], f.commands())

                calls = f.commands()
                self.assertEqual(f.path('/etc/x-ui/target-marker').read_text(), 'previous target')
                self.assertEqual(json.loads((f.root/'services.json').read_text()), initial_services)
                self.assertEqual({k for k,v in json.loads((f.root/'enabled.json').read_text()).items() if v},
                                 {k for k,v in initial_enabled.items() if v})
                self.assertFalse(list(f.path('/var/backups/x-ui').glob('.restore-*')))
                if 'FAIL_NGINX' in env:
                    self.assertTrue(any(c[0]=='nginx' and '-c' in c for c in calls), 'private nginx fault reached')
                    self.assertFalse(any(c[:2]==['systemctl','stop'] for c in calls))
                else:
                    self.assertIn(['systemctl','start','x-ui'], calls)
                    if 'FAIL_HEALTH_SERVICE' in env:
                        self.assertIn(['systemctl','is-active','--quiet',env['FAIL_HEALTH_SERVICE']], calls)
                    if 'CORRUPT_RUNNING_DB' in env:
                        self.assertIn(['fault','running-db'], calls)
                    if 'MISSING_SOCKET' in env:
                        self.assertIn(['fault','missing-socket'], calls)
                    self.assertIn('Previous managed state/service states restored and checked', result.stderr)
                    self.assertFalse(list(f.path('/var/backups/x-ui').glob('.rollback-*')))
                    with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
                        self.assertEqual(db.execute('PRAGMA quick_check').fetchone()[0], 'ok')


from test_adguard_backup import AdGuardBackup

from test_audit_findings import AuditRecovery


if __name__ == '__main__':
    unittest.main(verbosity=2)
