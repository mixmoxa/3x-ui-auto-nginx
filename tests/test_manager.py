"""Actual entrypoint/TTY acceptance and private Backup management contracts."""
import itertools
import json
import os
from pathlib import Path
import pty
import re
import select
import signal
import sqlite3
import subprocess
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


def tty_run(script, answers, timeout=8, env=None, size=None):
    master, slave = pty.openpty()
    if size:
        import termios
        termios.tcsetwinsize(slave, size)
    process = subprocess.Popen(['bash', str(script)], stdin=slave, stdout=slave, stderr=slave,
                               env={k:v for k,v in {**os.environ, 'TERM':'dumb', 'NO_COLOR':'1', **(env or {})}.items() if v is not None})
    os.close(slave)
    output = bytearray()
    os.write(master, answers)
    deadline = time.monotonic()+timeout
    try:
        while time.monotonic()<deadline:
            if select.select([master],[],[],.1)[0]:
                try: chunk=os.read(master,65536)
                except OSError: break
                if not chunk: break
                output.extend(chunk)
            elif process.poll() is not None: break
        process.wait(timeout=2)
    finally:
        if process.poll() is None: process.kill(); process.wait()
        os.close(master)
    return process.returncode, output.decode(errors='replace')


YES_RU = ('Восстановление заменит данные проекта на этом сервере: настройки nginx, панель 3x-ui с базой, сайты (/var/www/html), '
          'сертификаты проекта и /root/cert, AdGuard Home. Всё остальное в этих папках будет удалено. Сертификаты других сайтов не затрагиваются. '
          'Продолжайте только с доверенным архивом.')
YES_EN = ('Restore replaces project data on this server: the nginx configuration, the 3x-ui panel and its database, the websites (/var/www/html), '
          'project certificates and /root/cert, and AdGuard Home. Any other files in these folders will be deleted. '
          'Certificates of other sites are not touched. Trust this archive before continuing.')
YES_RU_PROMPT = 'Для восстановления введите YES:'
YES_EN_PROMPT = 'Type YES to restore:'
FRAME = '=' * 60
PROJECT_FRAME_START = f"{FRAME}\n{'3X-UI AUTO NGINX (dev)':^60}".rstrip() + '\n'
AUTHOR_CREDIT = '© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx'


class Manager(unittest.TestCase):
    def test_vpm_navigation_is_offline_and_iterative(self):
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / 'menu.sh'
            script.write_text(f'source "{ROOT}/x-ui-latest.sh"\n' + '''
FUNCNEST=18
curl() { echo MUTATED; return 99; }
wget() { echo MUTATED; return 99; }
systemctl() { echo MUTATED; return 99; }
systemd-run() { echo MUTATED; return 99; }
acquire_stack_lock() { echo MUTATED; return 99; }
backup_action() { echo MUTATED; return 99; }
run_installation() { echo MUTATED; return 99; }
declare -F update_action && exit 98
entrypoint
''')
            for language, path, errors, guide in (
                    ('1', 'en/', 'Invalid selection.', 'TRANSFER CLIENTS'),
                    ('2', '', 'Неверный выбор.', 'ПЕРЕНОС КЛИЕНТОВ')):
                answers = language + '\n7\n\n9\n2\n1\n0\n' + '1\n2\n1\n0\n' * 6 + '0\n7\n0\n0\n'
                code, text = tty_run(script, answers.encode())
                self.assertEqual(code, 0)
                self.assertNotIn('MUTATED', text)
                self.assertNotIn('Project Update', text)
                self.assertEqual(text.count(errors), 2)
                self.assertEqual(text.count(guide), 6)
                flat = ' '.join(text.split())
                back = '[0] Back to VPM' if language == '1' else '[0] В раздел VPM'
                self.assertIn(('[2] I already have a recent backup' if language == '1'
                               else '[2] Свежая копия уже есть') + ' ' + back, flat)
                for detail in ('root:root', '0700', '0600', '[6] → [4]',
                               'additional connections' if language == '1' else 'дополнительные подключения',
                               'client count' if language == '1' else 'число клиентов'):
                    self.assertIn(detail, flat)
                for suffix in ('#demo', '#compare', 'guide/transfer/#auto'):
                    self.assertIn('https://xpromsx.github.io/3x-ui-auto-nginx/'+path+'premium/'+suffix, text)
                for value in ('https://web.tribute.tg/s/1fBI', 'https://t.me/VPManagerApp',
                              'Backup v3', '3.1.0', '24.04', '26.04', '/var/backups/vpm/', 'AdGuard Home'):
                    self.assertIn(value, text)
                self.assertNotIn('\x1b', text)
            for path in ('7', '7\n1', '7\n2', '7\n1\n2'):
                code, text = tty_run(script, ('1\n'+path+'\n\x04').encode())
                self.assertEqual(code, 0)
                self.assertNotIn('MUTATED', text)

    def test_vpm_backup_errors_stop_before_transfer(self):
        for failure, status in (('acquire_stack_lock', 75), ('recover_domain_operation', 1),
                                ('prepare_backup_helper', 1), ('bash', 42)):
            script = '''
source "$1"
acquire_stack_lock() { :; }
recover_domain_operation() { :; }
prepare_backup_helper() { :; }
''' + failure + '() { echo diagnostic >&2; return '+str(status)+'; }\nUI_INTERACTIVE=1; vpm_menu'
            result = subprocess.run(['bash','-c',script,'fixture',ROOT/'x-ui-latest.sh'],
                                    input='1\n1\n0\n', capture_output=True, text=True)
            self.assertEqual(result.returncode, status)
            self.assertIn('diagnostic', result.stderr)
            self.assertNotIn('Archive created', result.stdout)
            self.assertNotIn('/var/backups/vpm/', result.stdout)

    def test_vpm_actual_pty_geometry_palette_and_locale(self):
        for language, locale in (('ru', 'C'), ('en', 'C.UTF-8')):
            for rows, cols in ((30,120),(24,80),(24,40)):
                for term, no_color in (('dumb', None), ('xterm-256color', ''), ('xterm-256color', None)):
                    with self.subTest(language=language, size=cols, term=term, no_color=no_color):
                        script = f'source "{ROOT}/x-ui-latest.sh"; UI_LANG={language}; manager_home; echo; width=$(ui_columns); vpm_screen info'
                        with tempfile.TemporaryDirectory() as directory:
                            path = Path(directory)/'menu.sh'
                            path.write_text(script)
                            code, text = tty_run(path, b'', env={'TERM':term,'NO_COLOR':no_color,'LC_ALL':locale},
                                                 size=(rows,cols))
                        self.assertEqual(code, 0)
                        color = term != 'dumb' and no_color is None
                        self.assertEqual('\x1b[1;38;5;172m' in text, color)
                        self.assertEqual('\x1b' in text, color)
                        plain = re.sub(r'\x1b\[[0-9;]+m', '', text)
                        home = plain.split('██', 1)[0]
                        self.assertIn(AUTHOR_CREDIT, ' '.join(home.split()))
                        self.assertIn('github.com/xPROMSx/3x-ui-auto-nginx', home)
                        self.assertTrue(all(len(line) <= cols for line in home.splitlines()))
                        self.assertIn('3X-UI AUTO NGINX (dev)', home)
                        self.assertEqual(re.findall(r'\[([0-7])\]',home), list('12345670'))
                        pitch = (('3X-UI, Telegram Proxy и AdGuard Home в одном меню.',
                                  'Единый центр обновлений и резервного копирования.',
                                  'Попробуйте демо в браузере без установки →') if language == 'ru' else
                                 ('3X-UI, Telegram Proxy and AdGuard Home in one menu.',
                                  'One place for updates and backups.',
                                  'Try the demo in your browser. No installation needed →'))
                        self.assertIn('[7] VPS PREMIUM MANAGER ' + ' '.join(pitch), ' '.join(home.split()))
                        lines = home.split('[7] VPS PREMIUM MANAGER', 1)[1].split('[0]', 1)[0].strip('\r\n ').splitlines()
                        self.assertTrue(all(len(line.split()) >= 2 for line in lines))
                        if cols >= 80:
                            for line in pitch:
                                self.assertIn('      ' + line, home.splitlines())
                            if color:
                                self.assertIn('\x1b[1;38;5;172m  [7] VPS PREMIUM MANAGER\x1b[0m', text)
                                self.assertIn('\x1b[38;5;172m      ' + pitch[2] + '\x1b[0m', text)
                                self.assertIn('      ' + pitch[0], text.splitlines())
                        self.assertLessEqual(sum(max(1,(len(line)+cols-1)//cols) for line in home.splitlines()),rows)
                        self.assertEqual('⣤⣀⣀' in plain, cols >= 80)
                        self.assertRegex(plain, r'https://xpromsx.github.io/3x-ui-auto-nginx/(en/)?premium/#demo')

    def test_recovery_menu_fits_pty(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            journal = root/'change-domains/journal.json'
            journal.parent.mkdir()
            script = root/'menu.sh'
            library = root/'library.sh'
            library.write_text((ROOT/'x-ui-latest.sh').read_text().replace('/var/lib/3x-ui-auto-nginx', directory))
            script.write_text(f'source "{library}"; UI_LANG=$LANGUAGE; manager_home "$(pending_operation)"\n')
            valid = dict(operation='update', phase='switching', db=False, files={'/file': dict(kind='file', copy='0')})
            for state, data in (
                ('recover', json.dumps(valid)),
                ('retained', '{"operation":"update","phase":"target_retained"}'),
                ('unknown', '{"operation":"update","phase":"future"}'),
                ('invalid', '{'),
                ('incomplete', json.dumps(dict(valid, files={'/file': dict(kind='file')}))),
            ):
                journal.write_text(data)
                for lang, prompt in (('ru', 'Выберите пункт: '), ('en', 'Select an option: ')):
                    for rows, cols in ((24, 40), (24, 80), (30, 120)):
                        with self.subTest(state=state, lang=lang, cols=cols):
                            code, text = tty_run(script, b'', env={'LANGUAGE': lang}, size=(rows, cols))
                            self.assertEqual(code, 0)
                            lines = text.splitlines()
                            self.assertLessEqual(sum(max(1, (len(line)+cols-1)//cols) for line in lines), rows)
                            self.assertTrue(all(len(line) <= cols for line in lines))
                            self.assertTrue(text.endswith(prompt))
                            self.assertEqual(re.findall(r'\[([0-7])\]', text), list('12345670'))
                            recoverable = state in ('recover', 'retained')
                            self.assertEqual('[R]' in text, recoverable)
                            if not recoverable:
                                self.assertIn('journal.json', text)
                                self.assertIn('Сохраните журнал и снимки' if lang == 'ru' else
                                              'Keep the journal and snapshots', text)
                                self.assertIn('за помощью' if lang == 'ru' else 'support', text)
                            if state == 'incomplete':
                                self.assertIn('copy', text)

    def test_vpm_only_after_successful_interactive_install(self):
        # Exercise the actual post-install branch without running installation.
        source = (ROOT/'x-ui-latest.sh').read_text()
        tail = source[source.index('    show_results "$install_result"'):].split('\n}', 1)[0]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'finish.sh'
            path.write_text(f'source "{ROOT}/x-ui-latest.sh"\n' + '''
show_results() { echo "CREDENTIAL NOTICE $1"; }
finish_initial_reboot() { echo REBOOT; return "$REBOOT_STATUS"; }
finish() {
''' + tail + '''
}
UI_LANG=$LANGUAGE UI_INTERACTIVE=$INTERACTIVE
finish
''')
            for lang in ('ru', 'en'):
                for result, interactive, reboot in ((0,1,0),(0,0,0),(1,1,0),(0,1,1)):
                    code, text = tty_run(path,b'',env=dict(LANGUAGE=lang, INTERACTIVE=str(interactive),
                                                         install_result=str(result), REBOOT_STATUS=str(reboot)))
                    self.assertEqual(code, result or reboot)
                    self.assertIn('CREDENTIAL NOTICE '+str(result)+'\r\nREBOOT',text)
                    self.assertNotIn('Project Update', text)
                    self.assertNotIn('Обновление проекта', text)
                    for old in ('exit country', 'страну выхода', 'Swap the exit', 'замените выходной'):
                        self.assertNotIn(old, text)
                    self.assertEqual('3X-UI, Telegram Proxy' in text, bool(interactive and not code))
                    for suffix in ('#demo', '#compare', 'by xPROMSx'):
                        self.assertEqual(suffix in text, bool(interactive and not code))

    def test_only_vpm_shows_exact_bytes_even_when_short_sizes_match(self):
        for lang, label, unit in (('en', 'Size', 'bytes'), ('ru', 'Размер', 'байт')):
            for size in (13002343, 13002344):
                result = subprocess.check_output(
                    ['bash', '-c', 'source "$1"; UI_LANG=$2; ui_archive /dir/file "$3"; ui_archive /dir/file "$3" vpm',
                     'fixture', ROOT/'x-ui-latest.sh', lang, str(size)], text=True)
                self.assertEqual([line.strip() for line in result.splitlines() if label in line],
                                 [f'{label}: 12.4 MiB', f'{label}: 12.4 MiB ({size} {unit})'])

    def test_installer_wrap_keeps_words_whole(self):
        words = ('сервера ' * 8 + 'обратите путь-с-дефисами ' + '/' + 'x' * 80).split()
        result = subprocess.run(
            ['bash', '-c', 'source "$1"; ui_wrap "38;5;208" "  $2" 76',
             'fixture', str(ROOT/'x-ui-latest.sh'), ' '.join(words)],
            env={**os.environ, 'LC_ALL': 'C', 'TERM': 'xterm'}, capture_output=True, text=True, check=True)
        lines = result.stdout.splitlines()
        self.assertEqual(lines, ['  ' + ' '.join(words[:9]), '  ' + words[9], '  ' + words[10]])

    def test_interrupted_restore_recovers_services_before_next_backup(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = (ROOT/'assets/backup/x-ui-backup.sh').read_text()
            source = source.replace('/var/backups/x-ui', str(root/'backups'))
            source = source.replace('/var/lib/3x-ui-auto-nginx', str(root/'state'))
            script = root/'backup.sh'
            script.write_text(source)
            store = root/'backups'
            store.mkdir(mode=0o700)
            (root/'timer').write_text('active\n')
            lock = source.split('acquire_stack_lock() {', 1)[1].split('\n}', 1)[0]
            guard = lock[lock.rindex('    local pending='):]
            fixture = 'source "$1"; require_root() { :; }; acquire_stack_lock() {\n' + guard + '\n}\n'
            fixture += r"""
systemctl() {
    case "$1:${*: -1}" in
        is-active:certbot.timer)
            if [[ $2 != --quiet ]]; then cat "$FIXTURE/timer"; fi
            [[ $(cat "$FIXTURE/timer") == active ]] ;;
        is-active:*) [[ $2 == --quiet ]] || printf 'inactive\n'; return 3 ;;
        is-enabled:*) return 1 ;;
        start:certbot.timer) printf 'active\n' > "$FIXTURE/timer" ;;
        stop:certbot.timer) printf 'inactive\n' > "$FIXTURE/timer"; kill -KILL "$BASHPID" ;;
        *) return 1 ;;
    esac
}
cmd_restore() { save_restore_services; pause_certbot_timer; }
cmd_backup() { touch "$FIXTURE/backup-started"; }
main "$2"
"""
            def invoke(command):
                return subprocess.run(['bash', '-c', fixture, 'fixture', str(script), command],
                                      env={**os.environ, 'FIXTURE': temporary},
                                      capture_output=True, text=True, timeout=15)
            interrupted = invoke('restore')
            self.assertEqual(interrupted.returncode, -signal.SIGKILL, interrupted.stderr)
            self.assertEqual((root/'timer').read_text(), 'inactive\n')

            recovered = invoke('backup')
            self.assertEqual((root/'timer').read_text(), 'active\n', recovered.stderr)
            self.assertNotEqual(recovered.returncode, 0)
            self.assertFalse((root/'backup-started').exists())
            self.assertIn('Run the requested command again', recovered.stderr)
            self.assertEqual(invoke('backup').returncode, 0)
            self.assertTrue((root/'backup-started').exists())

    def test_server_details_requires_root_in_both_languages(self):
        for language, expected in (('1', 'Root required'), ('2', 'Нужен root')):
            with self.subTest(language=language):
                code, text = tty_run(ROOT/'x-ui-latest.sh', (language+'\n6\n0\n').encode())
                self.assertEqual(code, 0)
                self.assertIn(expected, text)
                self.assertNotIn('https://', text)

    def test_import_has_no_effects_and_preserves_traps(self):
        import re
        pattern=r'^acquire_stack_lock\(\) \{.*?^\}'
        self.assertEqual(re.search(pattern,(ROOT/'x-ui-latest.sh').read_text(),re.M|re.S)[0],
                         re.search(pattern,(ROOT/'assets/backup/x-ui-backup.sh').read_text(),re.M|re.S)[0])
        result=subprocess.run(['bash','-c','trap ":" EXIT; before=$(trap -p); source "$1"; '
            '[[ $(trap -p) == "$before" && -z ${config_password:-} && -z ${IP4:-} ]]',
            'fixture',str(ROOT/'x-ui-latest.sh')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr+result.stdout)
        self.assertEqual(result.stdout,'')
        self.assertNotIn(AUTHOR_CREDIT,result.stderr)

    def test_real_entrypoint_tty_exit_back_invalid_and_no_tty(self):
        for answers in (b'1\n0\n',b'1\n9\n3\n0\n0\n'):
            code,text=tty_run(ROOT/'x-ui-latest.sh',answers)
            self.assertEqual(code,0,text)
            self.assertIn('[1] Installation',text)
            self.assertIn('[3] Backups',text)
            self.assertIn('[4] Telegram Web Proxy Manager',text)
            self.assertNotIn('\x1b',text)
            self.assertIn('[2] Change Domains',text)
        result=subprocess.run(['bash',str(ROOT/'x-ui-latest.sh')],input='1\n',text=True,capture_output=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('TTY',result.stdout+result.stderr)

    def test_language_exit_invalid_and_eof_need_no_external_commands(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);binary=root/'bin';binary.mkdir()
            binary.joinpath('bash').symlink_to('/bin/bash')
            script=root/'entry.sh'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\n'+'''
recover_domain_operation() { printf called > "$MARKER"; return 99; }
acquire_stack_lock() { printf called > "$MARKER"; return 99; }
run_installation() { printf called > "$MARKER"; return 99; }
entrypoint
''')
            for answers,invalid in ((b'3\n',False),(b'wrong\n3\n',True),(b'\x04',False)):
                with self.subTest(answers=answers):
                    code,text=tty_run(script,answers,env={'PATH':str(binary),'MARKER':str(root/'mutated')})
                    self.assertEqual(code,0,text)
                    self.assertIn('SELECT LANGUAGE / ВЫБЕРИТЕ ЯЗЫК',text)
                    if invalid:self.assertIn('Invalid selection / Неверный выбор',text)
                    self.assertNotIn('[1] Installation',text);self.assertNotIn('[1] Установка',text)
                    self.assertFalse((root/'mutated').exists())
            code,text=tty_run(ROOT/'x-ui-latest.sh',b'3\n',env={'PATH':str(binary),'XUI_AUTO_REF':'invalid/ref'})
            self.assertEqual(code,0,text);self.assertNotIn('Invalid XUI_AUTO_REF',text)
            self.assertIn(PROJECT_FRAME_START,text.replace('\r\n','\n'))

    def test_bilingual_main_backup_navigation_and_single_language_choice(self):
        for language,menu,backups in (('1','[1] Installation','BACKUPS'),('2','[1] Установка','РЕЗЕРВНЫЕ КОПИИ')):
            code,text=tty_run(ROOT/'x-ui-latest.sh',(language+'\n9\n3\n0\n0\n').encode())
            self.assertEqual(code,0,text);self.assertIn(menu,text);self.assertIn(backups,text)
            self.assertEqual(text.count('SELECT LANGUAGE / ВЫБЕРИТЕ ЯЗЫК'),1)
            screen_text=text.replace('\r\n','\n')
            for heading in ('SELECT LANGUAGE / ВЫБЕРИТЕ ЯЗЫК','MAIN MENU' if language=='1' else 'ГЛАВНОЕ МЕНЮ'):
                self.assertIn(f'{PROJECT_FRAME_START}      {AUTHOR_CREDIT}\n{FRAME}\n\n  {heading}\n',screen_text)
            for item in (('[2] Change Domains','1. Create backup','2. List backups','3. Restore backup','0. Back','[0] Exit') if language=='1' else
                         ('[2] Смена доменов','1. Создать резервную копию','2. Список резервных копий','3. Восстановить резервную копию','0. Назад','[0] Выход')):
                self.assertIn(item,text)
        code,text=tty_run(ROOT/'x-ui-latest.sh',b'2\n1\n')
        self.assertEqual(code,1,text)
        self.assertIn('Для этой операции нужны права root',text)
        self.assertIn('FAILED (exit 1)',text)

    def test_cli_arguments_stay_english_and_bypass_language_selection(self):
        with tempfile.TemporaryDirectory() as temporary:
            script=Path(temporary)/'entry.sh'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\n'+'''
run_installation() { printf 'CLI:%s|' "$UI_LANG"; printf '<%s>' "$@"; return 37; }
entrypoint "$@"
''')
            for args in (('-install','y'),('-version','v3.11.0'),('-unknown','value')):
                result=subprocess.run(['bash',str(script),*args],input='2\n',capture_output=True,text=True,
                                      env={**os.environ,'UI_LANG':'ru'})
                self.assertEqual(result.returncode,37,result.stderr)
                self.assertEqual(result.stdout,'CLI:en|'+''.join('<'+arg+'>' for arg in args))
                self.assertNotIn('Select language',result.stdout)

    def test_removed_uninstall_option_fails_with_message(self):
        script='source "'+str(ROOT/'x-ui-latest.sh')+'"\nparse_installation_args -uninstall y; echo "RC:$?"\n'
        result=subprocess.run(['bash','-c',script],capture_output=True,text=True)
        self.assertIn('RC:2',result.stdout)
        self.assertIn('The -uninstall option has been removed.',result.stdout+result.stderr)

    def test_russian_install_questions_defaults_and_eof(self):
        library='source "'+str(ROOT/'x-ui-latest.sh')+'"\nUI_LANG=ru\n'
        with tempfile.TemporaryDirectory() as temporary:
            script=Path(temporary)/'questions.sh'
            script.write_text(library+'''
validate_domains && select_security && select_additional_connections && select_adguard && select_client || exit $?
printf 'FLAGS:%s:%s:%s:%s:%s:%s:%s:%s:%s:%s\n' "$INSTALL_SECURITY" "$INSTALL_WS_GRPC" "$INSTALL_VISION" "$INSTALL_AWG" "$INSTALL_XHTTP_CDN" "$INSTALL_AGH" "$CREATE_CLIENT" "$domain" "$reality_domain" "$vision_domain"
''')
            code,text=tty_run(script,b'Panel.Example\nReality.Example\n\ny\ny\ny\nVision.Example\ny\ny\ny\n\n')
            self.assertEqual(code,0,text)
            for prompt in ('домен панели 3X-UI','домен VLESS REALITY','Усилить безопасность VPS?\r\n[Y/n]: ',
                           'Настроить дополнительные подключения?\r\n',
                           'Настроить устаревшие подключения VLESS WebSocket и Trojan gRPC?\r\n[y/N]: ',
                           'дополнительное подключение VLESS TCP/TLS','домен VLESS TLS Vision',
                           'дополнительное подключение AmneziaWG?\r\n[y/N]: ','Установить и настроить AdGuard Home?\r\n[y/N]: ',
                           'Создать клиента в 3X-UI'):
                self.assertIn(prompt,text)
            self.assertIn('Добавить дополнительное подключение XHTTP, совместимое с CDN?\r\n[y/N]: ',text)
            self.assertIn('FLAGS:y:y:y:y:y:y:y:panel.example:reality.example:vision.example',text)
            for name,variable,default in (('select_security','INSTALL_SECURITY','y'),('select_vision','INSTALL_VISION','n'),
                    ('select_amneziawg','INSTALL_AWG','n'),('select_xhttp_cdn','INSTALL_XHTTP_CDN','n'),('select_adguard','INSTALL_AGH','n'),('select_client','CREATE_CLIENT','y')):
                for answers,expected in ((b'\n',default),(b'bad\nn\n','n'),(b'\x04','n')):
                    with self.subTest(question=name,answers=answers):
                        script.write_text(library+name+'; printf "RESULT:%s\\n" "$'+variable+'"\n')
                        code,text=tty_run(script,answers)
                        self.assertEqual(code,0,text);self.assertIn('RESULT:'+expected,text)
                        if answers.startswith(b'bad'):self.assertIn('Введите y или n.',text)

    def test_russian_adguard_dot_prompt_and_eof(self):
        source = (ROOT/'x-ui-latest.sh').read_text()
        first = source.index('    select_adguard || exit 1')
        last = source.index('\n', source.index('    select_client || exit 1', first))
        prompt = 'Включить DNS-over-TLS (DoT) для ваших устройств?'
        client = 'Создать клиента в 3X-UI'
        with tempfile.TemporaryDirectory() as temporary:
            script = Path(temporary)/'questions.sh'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\nUI_LANG=ru\nINSTALL_AGH_DOT=n\n'
                              'uname() { echo x86_64; }\n'+source[first:last]+
                              '\nprintf "\\nRESULT:%s:%s\\n" "$INSTALL_AGH_DOT" "$CREATE_CLIENT"\n')
            for answers, expected in ((b'n\ny\n', 'n:y'), (b'y\n\x04\x04', 'n:n'),
                                      (b'y\n\nn\n', 'n:n'), (b'y\nbad\nY\nn\n', 'y:n')):
                with self.subTest(answers=answers):
                    code, text = tty_run(script, answers, env={'TERM':'xterm', 'NO_COLOR':None})
                    self.assertEqual(code, 0, text)
                    self.assertIn('RESULT:'+expected, text)
                    if answers.startswith(b'n'):
                        self.assertNotIn(prompt, text)
                        continue
                    self.assertLess(text.index('Установить и настроить AdGuard Home'), text.index(prompt))
                    plain = ' '.join(re.sub(r'\x1b\[[0-9;]*m', '', text).split())
                    self.assertLess(plain.index(prompt), plain.index('Он открывает порт 853'))
                    self.assertIn(f'\x1b[1m{prompt}\x1b[0m\r\n\x1b[38;5;208m', text)
                    self.assertIn('ответьте N.\x1b[0m\r\n[y/N]: ', text)
                    self.assertLess(text.rindex('\r\n[y/N]: '), text.index(client))
                    if b'bad' in answers:
                        self.assertEqual(text.count(prompt), 2)
                        self.assertIn('Введите y или n.', text)

    def test_warp_question_and_input_on_terminal_in_both_languages(self):
        with tempfile.TemporaryDirectory() as temporary:
            script = Path(temporary)/'questions.sh'
            script.write_text(f'source "{ROOT / "x-ui-latest.sh"}"\n'
                              'UI_LANG=$LANGUAGE; select_warp_ru; printf "RESULT:%s\\n" "$INSTALL_WARP_RU"\n')
            for language, question, note, hint, default in (
                ('en', 'Route Russian websites through Cloudflare WARP to hide your VPS IP?',
                 'Russian websites will see a Cloudflare IP', '[y/N]', 'n'),
                ('ru', 'Скрыть IP вашего VPS от российских сайтов через Cloudflare WARP?',
                 'Российские сайты будут видеть IP Cloudflare', '[Y/n]', 'y'),
            ):
                with self.subTest(language=language):
                    code, text = tty_run(script, b'\n', env={
                        'TERM': 'xterm', 'NO_COLOR': None, 'LANGUAGE': language})
                    self.assertEqual(code, 0, text)
                    self.assertIn(f'\x1b[1m{question}\x1b[0m\r\n\x1b[38;5;208m  {note}', text)
                    self.assertIn(f'\x1b[0m\r\n{hint}: RESULT:{default}', text)

    def test_russian_destructive_confirmation_still_requires_exact_yes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);script=root/'confirmation.sh';marker=root/'mutated'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\nUI_LANG=ru\n'+'''
detect_existing_installation() { EXISTING_INSTALL_CATEGORIES=('3X-UI'); }
confirm_destructive_reinstall || exit $?
printf permitted > "$MARKER"
''')
            for answer in (b'yes\n','ДА\n'.encode(),b'n\n',b'\x04',b'YES\n'):
                with self.subTest(answer=answer):
                    marker.unlink(missing_ok=True)
                    code,text=tty_run(script,answer,env={'MARKER':str(marker)})
                    self.assertEqual(code,0 if answer==b'YES\n' else 1,text)
                    self.assertEqual(marker.exists(),answer==b'YES\n')
                    self.assertIn('за пределы VPS.\r\n> ', text)
                    for warning in ('полная переустановка, а не обновление','Обновление ОС нельзя откатить','введите YES'):
                        self.assertIn(warning,' '.join(text.split()))

    def test_russian_summary_keeps_credentials_urls_protocols_and_states(self):
        payload={'url':'https://panel.example/subscription/fixture%25id','protocols':['REALITY','XHTTP','Hysteria2','Vision']}
        script='source "'+str(ROOT/'x-ui-latest.sh')+'"\n'+'''
UI_LANG=ru
timedatectl() { printf UTC; }; ufw() { printf 'Status: active'; }
domain=panel.example; reality_domain=reality.example; panel_path=fixture; config_username=fixture-user
config_password=$FIXTURE_PASSWORD; vision_domain=vision.example; VISION_RESULT=configured
AWG_RESULT=configured; CLIENT_RESULT=configured; AGH_RESULT=installed; AGH_PATH=adg-fixture; AGH_PASSWORD=agh-fixture
BASE_OS_RESULT=configured; APT_RESULT=configured; DOT_RESULT=configured; F2BAN_RESULT=configured
show_results
[[ -z "$CLIENT_OUTPUT" && -z "$AGH_PASSWORD" && "$config_password" == "$FIXTURE_PASSWORD" ]]
'''
        password='fixture%25\\n$(literal)'
        result=subprocess.run(['bash','-c',script],capture_output=True,text=True,
                              env={**os.environ,'CLIENT_OUTPUT':json.dumps(payload),'FIXTURE_PASSWORD':password})
        self.assertEqual(result.returncode,0,result.stderr)
        for phrase in ('Результат установки','Часовой пояс','Работает','Готов','Логин: fixture-user',
                       'Подписка:','Сохраните эти учётные данные','configured','перезагрузка 04:38'):
            self.assertIn(phrase,' '.join(result.stdout.split()))
        self.assertNotIn('\x1b', result.stdout)
        for value in (password,payload['url'],'https://panel.example/fixture/',
                      'https://panel.example/fixture/diag','https://panel.example/adg-fixture/',
                      'https://panel.example/dns-query',' / '.join(payload['protocols'])):
            self.assertTrue(value in result.stdout,'A displayed fixture payload changed')
        self.assertEqual(result.stdout.count(password),1)
        self.assertRegex(result.stdout, r'(?m)^ +Флаги подписки: +REALITY / XHTTP / Hysteria2 / Vision$')
        self.assertNotIn('\\n AmneziaWG:',result.stdout)

    def test_successful_installation_ends_at_summary_without_another_menu(self):
        with tempfile.TemporaryDirectory() as temporary:
            script=Path(temporary)/'entry.sh'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\n'+'''
recover_domain_operation() { :; }
run_installation() { printf 'CREDENTIALS_END\\n'; }
entrypoint
''')
            for language,menu in (('1','[1] Installation'),('2','[1] Установка')):
                code,text=tty_run(script,(language+'\n1\n0\n').encode())
                self.assertEqual(code,0,text)
                self.assertEqual(text.count(menu),1,text)
                self.assertTrue(text.rstrip().endswith('CREDENTIALS_END'),text)
                self.assertNotIn('SUCCESS',text)

    def test_domain_and_restore_completion_cancel_and_error_keep_real_exit_codes(self):
        with tempfile.TemporaryDirectory() as temporary:
            script=Path(temporary)/'entry.sh'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\n'+'''
recover_domain_operation() { :; }
fixture_action() {
    printf 'ACTION_END\\n'
    [[ $FIXTURE_CODE == 0 ]] || return "$FIXTURE_CODE"
    [[ $FIXTURE_COMPLETE != y ]] || ui_complete
    return 0
}
change_domains_action() { fixture_action; }
backup_action() { fixture_action; }
entrypoint
''')
            for language,menu,backups in (('1','[1] Installation','BACKUPS'),('2','[1] Установка','РЕЗЕРВНЫЕ КОПИИ')):
                for action in ('2\n','3\n3\n'):
                    for status,complete in ((0,'y'),(0,'n'),(10,'n'),(42,'n'),(75,'n')):
                        with self.subTest(language=language,action=action,status=status,complete=complete):
                            code,text=tty_run(script,(language+'\n'+action+'0\n0\n').encode(),
                                env={'FIXTURE_CODE':str(status),'FIXTURE_COMPLETE':complete})
                            self.assertEqual(code,status,text)
                            if complete=='y':
                                self.assertTrue(text.rstrip().endswith('ACTION_END'),text)
                                self.assertEqual(text.count(menu),1,text)
                            elif status==0:
                                self.assertEqual(text.count(menu),2,text)
                                if action.startswith('3'):self.assertEqual(text.count(backups),2,text)
                            self.assertNotIn('completed',text)
                            self.assertNotIn('SUCCESS',text)

    def test_final_info_rows_use_107_without_changing_other_styles(self):
        with tempfile.TemporaryDirectory() as temporary:
            script = Path(temporary)/'rows.sh'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\n'+"""
msg_inf GLOBAL_INFO
server_details_row '[i] Base OS' 'configured' inf 30
server_details_row '[i] Long information' 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen' inf 30
server_details_row '[✓] Ready' 'running' ok 30
server_details_row '[!] Warning' 'check' warn 30
server_details_row '[!] Error' 'broken' err 30
""")
            for env, colored in (({'TERM':'xterm-256color','NO_COLOR':None},True),
                                 ({'TERM':'xterm','NO_COLOR':''},False),({'TERM':'dumb','NO_COLOR':None},False)):
                code, text = tty_run(script, b'', env=env)
                self.assertEqual(code,0,text)
                plain = re.sub(r'\x1b\[[0-9;]*m','',text).replace('\r','')
                self.assertIn('    [i] Base OS                   configured', plain)
                self.assertTrue(all(len(line) <= 76 for line in plain.splitlines()))
                self.assertIn('                                  nine ten eleven twelve thirteen fourteen\n                                  fifteen', plain)
                if colored:
                    self.assertIn('\x1b[1;38;5;167mGLOBAL_INFO',text)
                    self.assertEqual(text.count('\x1b[1;38;5;107m'),4)
                    for color in ('1;32','1;33','1;31'):
                        self.assertIn('\x1b['+color+'m',text)
                else:
                    self.assertNotIn('\x1b[',text)
            piped = subprocess.run(['bash',script],capture_output=True,text=True)
            self.assertEqual(piped.returncode,0,piped.stderr)
            self.assertNotIn('\x1b[',piped.stdout)

    def test_color_policy_and_ascii_sections(self):
        coral = '\x1b[38;5;167m'
        coral_bold = '\x1b[1;38;5;167m'
        with tempfile.TemporaryDirectory() as temporary:
            script=Path(temporary)/'style.sh'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\n'+'''
ui_header 'MAIN MENU'
msg_ok SUCCESS; msg_warn WARNING; msg_err ERROR; msg_inf INFO
ui_back '0. Back'
''')
            for env,colored in (({'TERM':'xterm-256color','NO_COLOR':None},True),
                                ({'TERM':'xterm','NO_COLOR':''},False),({'TERM':'dumb','NO_COLOR':None},False)):
                code,text=tty_run(script,b'',env=env)
                self.assertEqual(code,0,text)
                self.assertEqual('\x1b[' in text,colored)
                self.assertNotIn('\x1b[1;41m',text)
                if colored:
                    for color in ('1;32','1;33','1;31'):
                        self.assertIn('\x1b['+color+'m',text)
                    self.assertIn(coral,text)
                    self.assertIn(coral_bold+'INFO\x1b[0m',text)
                    self.assertIn('\x1b[2m',text)
                    self.assertIn(coral_bold+'                   3X-UI AUTO NGINX (dev)\x1b[0m',text)
                self.assertIn('='*60,text);self.assertIn('-'*60,text)
            result=subprocess.run(['bash',str(script)],capture_output=True,text=True,
                                  env={**os.environ,'TERM':'xterm'})
            self.assertEqual(result.returncode,0,result.stderr);self.assertNotIn('\x1b',result.stdout)

            menu = Path(temporary)/'menu.sh'
            for language, label, entries in (
                    ('en', 'MAIN MENU', ('[1] Installation', '[7] VPS PREMIUM MANAGER', '[0] Exit')),
                    ('ru', 'ГЛАВНОЕ МЕНЮ', ('[1] Установка', '[7] VPS PREMIUM MANAGER', '[0] Выход'))):
                menu.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\n'
                                'recover_domain_operation() { :; }\n'
                                f'UI_LANG={language}; manager_menu\n')
                code, rendered = tty_run(menu, b'0\n', env={
                    'TERM':'xterm-256color', 'NO_COLOR':None,
                })
                self.assertEqual(code,0,rendered)
                self.assertIn(label,rendered)
                self.assertTrue(all(entry in rendered for entry in entries),rendered)
                self.assertIn(coral_bold+'  '+label+'\x1b[0m',rendered)
                self.assertIn(coral+'============================================================\x1b[0m',rendered)

    def test_backup_list_zero_one_many_sizes_utc_and_safe_filenames(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary)/'backups';directory.mkdir()
            source=(ROOT/'x-ui-latest.sh').read_text()
            body=re.search(r'^backup_list\(\) \{.*?^\}',source,re.M|re.S)[0].replace('/var/backups/x-ui',str(directory))
            script='source "$1"; UI_INTERACTIVE=1; UI_LANG=$2; '+body+'; backup_list; printf "SELECTED:%s\\n" "${BACKUP_CHOICES[@]}"'
            for count in (0,1,3):
                if count:
                    name=directory/('backup-'+str(count)+'.tar.gz');name.touch()
                    with name.open('wb') as file:file.truncate(92*1024*1024+400*1024)
                    os.utime(name,(1793204903,1793204903))
                if count==3:(directory/'unsafe-\x1b[31m\n.tar.gz').touch()
                for language in ('en','ru'):
                    result=subprocess.run(['bash','-c',script,'fixture',str(ROOT/'x-ui-latest.sh'),language],capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,result.stderr)
                    visible=result.stdout.split('SELECTED:')[0]
                    self.assertNotIn('\x1b',visible)
                    self.assertIn(str(directory),visible)
                    self.assertIn(('Archives found: ' if language=='en' else 'Найдено архивов: ')+str(count),visible)
                    if count:
                        self.assertIn('92.3 MiB',visible);self.assertIn('2026-10-28 16:28 UTC',visible)
                        self.assertIn(str(directory/'backup-1.tar.gz'),result.stdout)
                    else:self.assertIn('No backups' if language=='en' else 'нет резервных копий',visible)

    def test_backup_lists_newest_first_equal_times_by_name_and_numbers_match_choice(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary)/'backups';directory.mkdir()
            times={'x-ui-backup-20261001-100000-aaaaaa.tar.gz':1790000000,'copied.tar.gz':1793000000,
                   'x-ui-backup-20261101-100000-bbbbbb.tar.gz':1795000000,'x-ui-backup-20261102-100000-cccccc.tar.gz':1795000000}
            for name,stamp in times.items():
                (directory/name).write_bytes(b'fixture');os.utime(directory/name,(stamp,stamp))
            (directory/'link.tar.gz').symlink_to(directory/'copied.tar.gz')
            (directory/'broken.tar.gz').symlink_to(directory/'absent')
            (directory/'folder.tar.gz').mkdir()
            # Newest first; equal times by name descending (the name holds the UTC creation time).
            expected=['x-ui-backup-20261102-100000-cccccc.tar.gz','x-ui-backup-20261101-100000-bbbbbb.tar.gz',
                      'copied.tar.gz','x-ui-backup-20261001-100000-aaaaaa.tar.gz']
            source=(ROOT/'x-ui-latest.sh').read_text()
            # Restore takes archive [N] from the same array the list is numbered from.
            self.assertIn('archive=${BACKUP_CHOICES[10#$choice-1]}',source)
            body=re.search(r'^backup_list\(\) \{.*?^\}',source,re.M|re.S)[0].replace('/var/backups/x-ui',str(directory))
            for interactive,pattern in (('1',r'\[(\d+)\] [^\n]*\n[^\n]*\n\s+File: ([^\n]+)'),('0',r'^(\d+)\. (\S+)  ')):
                with self.subTest(interactive=interactive):
                    script='source "$1"; UI_INTERACTIVE='+interactive+'; '+body+'; backup_list; printf "SELECTED:%s\\n" "${BACKUP_CHOICES[@]}"'
                    result=subprocess.run(['bash','-c',script,'fixture',str(ROOT/'x-ui-latest.sh')],capture_output=True,text=True)
                    self.assertEqual(result.returncode,0,result.stderr)
                    visible=result.stdout.split('SELECTED:')[0]
                    choices=[Path(line).name for line in result.stdout.splitlines() if line.startswith('SELECTED:')]
                    shown=re.findall(pattern,visible,re.M)
                    self.assertEqual(choices,expected)
                    self.assertEqual([(int(number),Path(name).name) for number,name in shown],list(enumerate(expected,1)))
            # x-ui-backup list keeps every *.tar.gz entry; entries without a file time go last, without failing.
            result=subprocess.run(['bash','-c','source "$1"; BACKUP_STORE=$2; cmd_list',
                                   'fixture',str(ROOT/'assets/backup/x-ui-backup.sh'),str(directory)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual([line.split()[0] for line in result.stdout.splitlines()],
                             expected[:2]+['link.tar.gz']+expected[2:]+['folder.tar.gz','broken.tar.gz'])

    def test_menu_frames_wrap_to_frame_width_in_c_and_utf8_locales(self):
        from test_personal_backup import TWPM_RESTORE_EN, TWPM_RESTORE_RU
        source=(ROOT/'x-ui-latest.sh').read_text()
        warning=re.search(r"^    ui_wrap '38;5;208' \"\$\(ui_text 'Restore replaces.*$",source,re.M)[0]
        with tempfile.TemporaryDirectory() as temporary:
            script=Path(temporary)/'frames.sh'
            script.write_text('source "$1"; UI_LANG=$2; ui_refuse "$3"; ui_frame;'+warning+'\nui_frame\n')
            for locale in ('C','C.UTF-8'):
                for language,refusal,yes in (('en',TWPM_RESTORE_EN,YES_EN),('ru',TWPM_RESTORE_RU,YES_RU)):
                    with self.subTest(locale=locale,language=language):
                        result=subprocess.run(['bash',str(script),str(ROOT/'x-ui-latest.sh'),language,refusal],
                                              capture_output=True,env={**os.environ,'LC_ALL':locale})
                        self.assertEqual(result.returncode,0,result.stderr)
                        text=result.stdout.decode('utf-8')
                        self.assertNotIn('\x1b',text)
                        self.assertLessEqual(max(map(len,text.splitlines())),60,text)
                        flat=' '.join(text.split())
                        self.assertIn(f'{FRAME} [FAIL] {FRAME} {refusal} {FRAME}',flat)
                        self.assertIn(f'{FRAME} {yes} {FRAME}',flat)
            # On a terminal each wrapped line is orange on its own.
            for language,refusal in (('en',TWPM_RESTORE_EN),('ru',TWPM_RESTORE_RU)):
                wrapper=Path(temporary)/('tty-'+language+'.sh')
                wrapper.write_text('bash '+str(script)+' '+str(ROOT/'x-ui-latest.sh')+' '+language+' "$REFUSAL"\n')
                code,text=tty_run(wrapper,b'',env={'TERM':'xterm','NO_COLOR':None,'LC_ALL':'C','REFUSAL':refusal})
                self.assertEqual(code,0,text)
                coral_frame='\x1b[38;5;167m'+FRAME+'\x1b[0m'
                lines=[line for line in text.replace('\r\n','\n').split('\n')
                       if line and line not in (FRAME,coral_frame) and '[FAIL]' not in line]
                self.assertIn(coral_frame,text)
                self.assertGreater(len(lines),8)
                for line in lines:
                    self.assertTrue(line.startswith('\x1b[38;5;208m') and line.endswith('\x1b[0m'),repr(line))

    def test_restore_metadata_uses_inspect_fields_without_raw_json_or_controls(self):
        data=dict(format_version=3,created='2026-10-28T16:28:23+00:00',os_id='ubuntu',os_version='26.04',
                  arch='amd64',x_ui_version='3.11.0',xray_version='26.10.21',adguard_home=True)
        for language in ('en','ru'):
            script='source "$1"; UI_LANG=$2; backup_metadata /private/backup.tar.gz'
            result=subprocess.run(['bash','-c',script,'fixture',str(ROOT/'x-ui-latest.sh'),language],
                                  input=json.dumps(data),capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            for value in ('backup.tar.gz','28.10.2026 16:28 UTC','Backup v3','ubuntu','26.04','amd64','3.11.0','26.10.21'):
                self.assertIn(value,result.stdout)
            self.assertNotIn('"format_version"',result.stdout)
            data['created']='\x1b[31m\nunsafe'
            minimal=subprocess.run(['bash','-c',script,'fixture',str(ROOT/'x-ui-latest.sh'),language],
                input=json.dumps({'format_version':3,'created':data['created']}),capture_output=True,text=True)
            self.assertEqual(minimal.returncode,0,minimal.stderr)
            self.assertNotIn('\x1b',minimal.stdout);self.assertNotIn('Xray:',minimal.stdout)
            data['created']='2026-10-28T16:28:23+00:00'

    def test_interactive_summary_sections_partial_and_final_credential_notice(self):
        script='source "$1"; UI_INTERACTIVE=1; UI_LANG=$2; '+'''
timedatectl() { printf UTC; }; ufw() { printf 'Status: active'; }
domain=panel.example; reality_domain=reality.example; panel_path=fixture
config_username=fixture-user; config_password='fixture%25\\n$(literal)'
AWG_RESULT=configured; CORE_RESULT=${CORE_FIXTURE:-configured}; F2BAN_RESULT=preserved
show_results "$RESULT_FIXTURE"
'''
        for language in ('en','ru'):
            for status in (0,1):
                result=subprocess.run(['bash','-c',script,'fixture',str(ROOT/'x-ui-latest.sh'),language],
                    capture_output=True,text=True,env={**os.environ,'RESULT_FIXTURE':str(status),
                        'CORE_FIXTURE':'failed_unverified' if status else 'configured'})
                self.assertEqual(result.returncode,0,result.stderr)
                for title in (('PANEL ACCESS','CONNECTIONS','COMPONENTS','SECURITY','OTHER INFORMATION') if language=='en' else
                              ('ДОСТУП К ПАНЕЛИ','ПОДКЛЮЧЕНИЯ','КОМПОНЕНТЫ','БЕЗОПАСНОСТЬ','ПРОЧАЯ ИНФОРМАЦИЯ')):
                    self.assertIn(title,result.stdout)
                self.assertNotIn('Project Update',result.stdout)
                self.assertNotIn('Обновление проекта',result.stdout)
                self.assertNotIn('\\n AmneziaWG:',result.stdout)
                self.assertEqual(result.stdout.count('fixture%25\\n$(literal)'),1)
                notice='Save these credentials before closing the terminal.' if language=='en' else 'Сохраните эти учётные данные перед закрытием терминала.'
                self.assertTrue(result.stdout.rstrip().endswith(notice+'\n'+'='*60),result.stdout)
                self.assertEqual('PARTIAL' in result.stdout,bool(status))
                if status:self.assertNotIn('INSTALLATION COMPLETED',result.stdout)
                preserved = 'Existing protection preserved' if language == 'en' else 'Существующая защита сохранена'
                self.assertRegex(result.stdout, r'\[✓\] Fail2ban\s+' + preserved)
                self.assertNotIn('[!] Fail2ban', result.stdout)

    def test_post_restore_security_handles_preserved_fail2ban(self):
        with tempfile.TemporaryDirectory() as directory:
            helper = Path(directory) / 'managed.py'
            helper.write_text('''import json, os, sys
if sys.argv[1:]:
    print(json.dumps({'status': os.environ['UFW_STATE']}))
    sys.exit(int(os.environ['UFW_STATE'] == 'failed'))
apt = os.environ['APT_STATE']
print(json.dumps({'status': 'configured' if apt == 'configured' else 'partial',
                  'apt': apt, 'fail2ban': 'preserved'}))
sys.exit(int(apt != 'configured' or os.environ['HELPER_FAIL'] == '1'))
''')
            for apt, ufw, helper_fail, states, overall in (
                ('configured', 'preserved', '0', ('CONFIGURED', 'PRESERVED', 'PRESERVED'), 'SUCCESS'),
                ('failed_rolled_back', 'preserved', '0', ('FAILED', 'PRESERVED', 'PRESERVED'), 'PARTIAL'),
                ('configured', 'failed', '0', ('CONFIGURED', 'PRESERVED', 'FAILED'), 'PARTIAL'),
                ('configured', 'preserved', '1', ('FAILED_UNVERIFIED', 'FAILED_UNVERIFIED', 'PRESERVED'), 'PARTIAL'),
            ):
                with self.subTest(apt=apt, ufw=ufw, helper_fail=helper_fail):
                    result = subprocess.run(
                        ['bash', '-c', 'source "$1"; post_restore_security "$2" y y',
                         'fixture', str(ROOT/'x-ui-latest.sh'), directory],
                        env={**os.environ, 'APT_STATE':apt, 'UFW_STATE':ufw, 'HELPER_FAIL':helper_fail},
                        capture_output=True, text=True, timeout=10)
                    self.assertEqual(result.returncode, int(overall != 'SUCCESS'), result.stdout + result.stderr)
                    for label, state in zip(('APT', 'Fail2ban', 'UFW', 'Overall'), (*states, overall)):
                        self.assertIn(f'{label}: {state}', result.stdout.splitlines())
                    if overall == 'PARTIAL':
                        self.assertIn('Security: ' + ('STATE_UNVERIFIED' if helper_fail == '1' else 'PARTIAL'),
                                      result.stdout.splitlines())

    def test_language_precedes_required_recovery_and_preserves_failure_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            script=Path(temporary)/'entry.sh'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\n'+'''
recover_domain_operation() { printf 'RECOVERY_REQUIRED\n'; return "${RECOVERY_CODE:-0}"; }
run_installation() { return 42; }
entrypoint
''')
            code,text=tty_run(script,b'2\n1\n')
            self.assertEqual(code,42,text);self.assertIn('FAILED (exit 42)',text)
            self.assertIn('проверьте указанное состояние восстановления',text)
            self.assertLess(text.index('ВЫБЕРИТЕ ЯЗЫК'),text.index('RECOVERY_REQUIRED'))
            self.assertLess(text.index('RECOVERY_REQUIRED'),text.index('[1] Установка'))
            code,text=tty_run(script,b'2\n1\n',env={'RECOVERY_CODE':'75'})
            self.assertEqual(code,75,text);self.assertIn('[1] Установка',text)
            code,text=tty_run(script,b'1\n7\n2\n0\n0\n3\n2\n0\n0\n',env={'RECOVERY_CODE':'75'})
            self.assertEqual(code,75,text)
            self.assertIn('VPS PREMIUM MANAGER',text)
            self.assertIn('List backups',text)
            code,text=tty_run(script,b'3\n',env={'RECOVERY_CODE':'75'})
            self.assertEqual(code,0,text);self.assertNotIn('RECOVERY_REQUIRED',text)

    def test_menu_failure_status_and_mutable_source_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            script=Path(tmp)/'entry.sh'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\nrun_installation() { return 42; }; manager_menu\n')
            code,text=tty_run(script,b'1\n')
            self.assertEqual(code,42,text);self.assertIn('FAILED (exit 42)',text);self.assertNotIn('SUCCESS',text)
            for match in (True,False):
                downloaded=Path(tmp)/'source';downloaded.write_bytes((ROOT/'x-ui-latest.sh').read_bytes() if match else b'wrong source')
                code='source "$1"; curl() { if [[ "$*" == *api.github.com* ]]; then echo \'{"sha":"'+('b'*40)+'"}\'; else command cp "$2" "${@: -1}"; fi; }; pin_project_source'
                # Give curl fixture access to its own source argument through a global.
                code=code.replace('command cp "$2"','command cp "$DOWNLOAD"')
                result=subprocess.run(['bash','-c',code,'fixture',str(ROOT/'x-ui-latest.sh')],capture_output=True,text=True,env={**os.environ,'DOWNLOAD':str(downloaded)})
                self.assertEqual(result.returncode,0 if match else 1,result.stderr)

    def test_change_domains_menu_confirmation_and_domain_pairs(self):
        cases=(('1','next.example','cover.example','YES'),
                                          ('2','deploy.example','next-cover.example','YES'),
                                          ('3','next.example','next-cover.example','YES'),
                                          ('1','next.example','cover.example','yes'))
        for language,(choice,panel,reality,answer) in itertools.product(('en','ru'),cases):
            with self.subTest(language=language,choice=choice,answer=answer),tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary);(root/'db').touch();stage=root/'stage';stage.mkdir()
                source=(ROOT/'x-ui-latest.sh').read_text()
                body=re.search(r'^change_domains_action\(\) \(.*?^\)',source,re.M|re.S).group().replace('/etc/x-ui/x-ui.db',str(root/'db'))
                library='source "'+str(ROOT/'x-ui-latest.sh')+'"\nUI_LANG='+language+'\n'+body+'\n'
                library+='''acquire_stack_lock() { :; }; recover_domain_operation() { :; }; check_os() { :; }
prepare_domains_tools() { DOMAINS_STAGE="$STAGE"; }
domains_tool() {
    if [[ "$1" == inspect ]]; then printf '%s\\n' '{"domains":{"panel":"deploy.example","reality":"cover.example"}}';
    else printf 'SWITCH|%s|%s|%s|%s\\n' "$2" "$3" "$4" "$5"; fi
}
entrypoint
'''
                script=root/'menu.sh';script.write_text(library)
                answers=('2' if language=='ru' else '1')+'\n2\n'+choice+'\n'+(panel+'\n' if choice in ('1','3') else '')+(reality+'\n' if choice in ('2','3') else '')+answer+'\n0\n'
                code,text=tty_run(script,answers.encode(),env={'STAGE':str(stage)})
                self.assertEqual(code,0,text)
                heading='CHANGE DOMAINS' if language=='en' else 'СМЕНА ДОМЕНОВ'
                self.assertIn(f'{PROJECT_FRAME_START}{FRAME}\n\n  {heading}\n',text.replace('\r\n','\n'))
                self.assertIn('Current Panel:   deploy.example' if language=='en' else 'Текущий домен панели:  deploy.example',text)
                self.assertIn('Current REALITY: cover.example' if language=='en' else 'Текущий домен REALITY: cover.example',text)
                self.assertIn('client configurations' if language=='en' else 'Клиентские конфигурации',text)
                self.assertIn('YES',text)
                if answer=='YES':
                    self.assertIn('SWITCH|'+panel+'|'+reality+'|deploy.example|cover.example',text)
                    self.assertEqual(text.count('[1] Installation' if language=='en' else '[1] Установка'),1,text)
                    result=text.split('DOMAINS CHANGED SUCCESSFULLY' if language=='en' else 'СМЕНА ДОМЕНОВ УСПЕШНО ЗАВЕРШЕНА')[1]
                    self.assertEqual('  REALITY:' in result,choice in ('2','3'))
                    self.assertEqual(('  Panel:' if language=='en' else '  Панель:') in result,choice in ('1','3'))
                else:self.assertNotIn('SWITCH|',text);self.assertIn('Cancelled.' if language=='en' else 'Отменено.',text)


    def test_telegram_companion_menu_return_failure_and_languages(self):
        with tempfile.TemporaryDirectory() as temporary:
            script=Path(temporary)/'entry.sh'
            script.write_text('source "'+str(ROOT/'x-ui-latest.sh')+'"\n'+'''
recover_domain_operation() { :; }
telegram_manager_action() { [[ -t 0 && -t 1 ]] || return 90; echo COMPANION; [[ ${COMPANION_EXIT:-0} == 0 ]] && ui_complete; return "${COMPANION_EXIT:-0}"; }
entrypoint
''')
            for language in ('1','2'):
                code,text=tty_run(script,(language+'\n4\n0\n').encode())
                self.assertEqual(code,0,text);self.assertIn('[4] Telegram Web Proxy Manager',text)
                self.assertEqual(text.count('COMPANION'),1)
                self.assertEqual(text.count('[1] Installation' if language=='1' else '[1] Установка'),1)
            code,text=tty_run(script,b'1\n4\n',env={'COMPANION_EXIT':'42'})
            self.assertEqual(code,42,text)


class ManagerBackup(unittest.TestCase):
    def setUp(self):
        from test_personal_backup import PersonalBackup
        self.f=PersonalBackup('runTest');self.f.setUp();self.addCleanup(self.f.doCleanups)

    def backup_manager(self, fixture):
        from test_personal_backup import relocated
        root = fixture.root
        helper = fixture.path('/usr/local/bin/x-ui-backup')
        helper.parent.mkdir(parents=True, exist_ok=True)
        helper.write_bytes(fixture.script.read_bytes())
        helper.chmod(0o755)
        library = relocated((ROOT/'x-ui-latest.sh').read_text(), root)
        library = library.replace(str(root)+'/proc/','/proc/').replace('/run/3x-ui-auto-nginx',str(root)+'/run/3x-ui-auto-nginx')
        library = library.replace(' /usr ', ' '+str(root/'usr')+' ')
        manager = root/'manager.sh'
        manager.write_text(library[:library.rindex('if [[ ${BASH_SOURCE[0]}')] + '''
pin_project_source() { return 69; }
entrypoint
''')
        return manager

    def test_backup_and_vpm_after_restore_directory_removal(self):
        from test_adguard_backup import AdGuardBackup
        agh = AdGuardBackup('runTest')
        agh.setUp()
        self.addCleanup(agh.doCleanups)
        agh.install_fixture()
        f = agh.fixture
        archive = f.backup()
        with tempfile.TemporaryDirectory(dir=f.root) as launch:
            result = f.run_tool('restore', archive, cwd=launch)
            self.assertEqual(result.returncode, 0, result.stderr)
        manager = self.backup_manager(f)
        for route in (b'3\n1\n0\n0\n', b'7\n2\n1\n1\n0\n0\n0\n'):
            before = {p:p.read_bytes() for p in archive.parent.glob('*.tar.gz')}
            code, text = tty_run(manager, b'1\n'+route, env=f.env, timeout=30)
            self.assertEqual(code, 0)
            self.assertIn('Archive created and verified', text)
            created, = set(archive.parent.glob('*.tar.gz')) - before.keys()
            self.assertIn('File: '+created.name, text)
            meta = json.loads(f.run_tool('inspect',created).stdout)
            self.assertEqual(meta['format_version'], 3)
            self.assertTrue(meta['adguard_home'])
            self.assertEqual(created.stat().st_mode & 0o777, 0o600)
            self.assertTrue(all(p.read_bytes()==data for p,data in before.items()))
            self.assertEqual(agh.service_policy()[0]['AdGuardHome'], 'active')
            self.assertFalse((archive.parent/'.restore-pending').exists())

    def test_vpm_backup_uses_one_verified_archive(self):
        manager = self.backup_manager(self.f)
        store = self.f.path('/var/backups/x-ui')
        store.mkdir(parents=True,exist_ok=True,mode=0o700)
        other = store/'other.tar.gz'
        other.write_bytes(b'foreign')
        os.utime(other,(2100000000,2100000000))
        for count in (1, 0, None):
            if count != 1:
                with sqlite3.connect(self.f.path('/etc/x-ui/x-ui.db')) as db:
                    db.execute('DELETE FROM clients' if count == 0 else 'DROP TABLE clients')
            before = set(store.glob('*.tar.gz'))
            code, text = tty_run(manager,b'1\n7\n1\n1\n1\n0\n0\n0\n',env=self.f.env,timeout=30)
            self.assertEqual(code,0,text)
            archive, = set(store.glob('*.tar.gz')) - before
            self.assertEqual(archive.stat().st_mode & 0o777, 0o600)
            self.assertEqual(self.f.run_tool('inspect',archive).returncode,0)
            self.assertIn('Archive created and verified',text)
            self.assertIn('File: '+archive.name,text)
            self.assertIn('Directory: '+str(store),text)
            size = subprocess.check_output(['bash','-c','source "$1"; ui_size "$2"', 'fixture',
                                            ROOT/'x-ui-latest.sh', str(archive.stat().st_size)],text=True)
            self.assertIn(f'Size: {size} ({archive.stat().st_size} bytes)', text)
            if count is None:
                self.assertNotIn('Clients in archive:', text)
            else:
                self.assertIn('Clients in archive: '+str(count), text)
            self.assertIn('TRANSFER CLIENTS', text)
            self.assertNotIn('fixture-secret-not-for-output',text)
            self.assertEqual(other.read_bytes(), b'foreign')

    def server_details_fixture(self):
        root = self.f.root/'details'
        db_path = root/'etc/x-ui/x-ui.db'
        db_path.parent.mkdir(parents=True)
        self.marker = db_path.parent/'auto-nginx-managed.json'
        self.marker.write_text(json.dumps(dict(format=1, layout='nginx-stream-v1', installed_by='source@'+'a'*40,
            domains=dict(panel='panel.example', reality='cover.example', vision='vision.example'),
            inbound_roles=dict(reality=1, vision=2), features=dict(adguard=False))))
        with sqlite3.connect(db_path) as db:
            db.executescript('''
                CREATE TABLE settings(key TEXT, value TEXT);
                CREATE TABLE users(id INTEGER, username TEXT, password TEXT);
                CREATE TABLE inbounds(id INTEGER, protocol TEXT, stream_settings TEXT, enable INTEGER);
                CREATE TABLE clients(id INTEGER, sub_id TEXT, enable INTEGER);
                CREATE TABLE client_inbounds(client_id INTEGER, inbound_id INTEGER);
                INSERT INTO users VALUES (1, 'panel-user', 'private-panel-sentinel');
                INSERT INTO inbounds VALUES
                    (1, 'vless', '{"realitySettings":{"serverNames":["cover.example"]}}', 1),
                    (2, 'vless', '{"tlsSettings":{"serverName":"vision.example"}}', 1),
                    (3, 'trojan', '{}', 0);
                INSERT INTO clients VALUES (1, 'private-sub-id', 1), (2, 'private-sub-id', 1),
                    (3, 'private-disabled-id', 0), (4, 'private-no-route-id', 1), (5, '', 1);
                INSERT INTO client_inbounds VALUES (1,1), (1,2), (2,1), (3,1), (4,3), (5,1);
            ''')
            db.executemany('INSERT INTO settings VALUES (?,?)', dict(
                webCertFile='/root/cert/panel.example/fullchain.pem', webBasePath='/panel/',
                subURI='https://panel.example:443/sub/?token=private-query-sentinel', subPath='/sub/', subEnable='true',
                subJsonURI='https://panel.example/json/', subJsonPath='/json/', subJsonEnable='false').items())
        nginx = root/'etc/nginx'
        for name in ('sites-enabled', 'sites-available', 'snippets/x-ui-auto-optional'):
            (nginx/name).mkdir(parents=True)
        (nginx/'sites-enabled/panel.example').symlink_to('../sites-available/panel.example')
        (nginx/'sites-available/panel.example').write_text('''
location /panel/ {}
location = /panel/diag {}
include /etc/nginx/snippets/includes.conf;
include /etc/nginx/snippets/x-ui-auto-optional/*.conf;
''')
        (nginx/'snippets/includes.conf').write_text('location /sub/ {}\nlocation /json/ {}\n')
        script = self.f.root/'details.sh'
        source = (ROOT/'x-ui-latest.sh').read_text().replace('XUIDB="/etc/x-ui/x-ui.db"', f'XUIDB="{db_path}"')
        source = source.replace('"${2:-/}" <<\'SERVER_DETAILS\'', f'"${{2:-{root}}}" <<\'SERVER_DETAILS\'')
        script.write_text(source)
        return root, db_path, script

    def test_server_details_active_wal_subscriptions_output_and_colors(self):
        import hashlib
        root, path, script = self.server_details_fixture()
        def files():
            return {p.relative_to(root):(hashlib.sha256(p.read_bytes()).digest(),p.stat().st_mtime_ns)
                    for p in root.rglob('*') if p.is_file() and p.name not in ('x-ui.db-wal','x-ui.db-shm')}

        with sqlite3.connect(path) as writer:
            writer.execute('PRAGMA journal_mode=WAL')
            writer.execute("UPDATE clients SET enable=1 WHERE id=3")
            writer.commit()
            self.assertTrue(Path(str(path)+'-wal').is_file())
            before = files()
            for language, env, runs_color in (
                    ('1', {'TERM':'xterm','NO_COLOR':None}, True),
                    ('2', {'TERM':'xterm','NO_COLOR':''}, False),
                    ('1', {'TERM':'dumb','NO_COLOR':None}, False)):
                with self.subTest(language=language, env=env):
                    code, text = tty_run(script, (language+'\n6\n0\n').encode(), env=env)
                    self.assertEqual(code, 0)
                    self.assertEqual('\x1b' in text, runs_color)
                    if runs_color:
                        self.assertIn('Address:      \x1b[38;5;208mhttps://panel.example/panel/\x1b[0m', text)
                        self.assertIn('\x1b[1;38;5;167m  Subscriptions', text)
                        self.assertIn('\x1b[1;33m    not installed', text)
                        self.assertIn('\x1b[2m  Passwords are stored', text)
                    plain = re.sub(r'\x1b\[[0-9;]*m','',text)
                    for value in ('panel-user','https://panel.example/panel/diag','https://panel.example:443/sub/',
                                  'https://panel.example/json/','cover.example','vision.example'):
                        self.assertIn(value, plain)
                    self.assertRegex(plain, r'(?:Active|Активных):\s+2\r?\n')
                    self.assertIn('not enabled' if language == '1' else 'не включён', plain)
                    for secret in ('private-panel-sentinel','private-sub-id','private-disabled-id',
                                   'private-no-route-id','private-query-sentinel','sub_id'):
                        self.assertFalse(secret in text, 'Private field leaked from the details screen')
            env = {k:v for k,v in os.environ.items() if k != 'NO_COLOR'}
            redirected = subprocess.check_output(['bash','-c','source "$1"; server_details_action',
                                                   'fixture',str(script)],env={**env,'TERM':'xterm'},text=True)
            self.assertNotIn('\x1b', redirected)
            self.assertIn('-'*60, redirected)
            self.assertEqual(files(), before)

    def test_server_details_on_installer_layout_without_ws_grpc(self):
        from test_domains import DomainFixture

        fixture = DomainFixture(self.f.root/'details-core', ws_grpc='n')
        db = fixture.p(fixture.module.DB)
        marker = json.loads(fixture.p(fixture.module.MANIFEST).read_text())
        self.assertEqual(set(marker['inbound_roles']), {'reality', 'xhttp', 'hysteria2'})
        with sqlite3.connect(db) as connection:
            connection.execute("INSERT INTO settings(key,value) VALUES ('subEnable','true'),('subJsonEnable','true')")
        script = self.f.root/'details-core.sh'
        source = (ROOT/'x-ui-latest.sh').read_text().replace('XUIDB="/etc/x-ui/x-ui.db"', f'XUIDB="{db}"')
        source = source.replace('"${2:-/}" <<\'SERVER_DETAILS\'', f'"${{2:-{fixture.root}}}" <<\'SERVER_DETAILS\'')
        script.write_text(source)
        before = fixture.state()
        code, output = tty_run(script, b'1\n6\n0\n', env={'NO_COLOR':'1'})
        self.assertEqual(code, 0, output)
        for public in ('https://deploy.example/panel/', 'https://deploy.example/subscription/',
                       'https://deploy.example/jsonsub/'):
            self.assertIn(public, output)
        self.assertRegex(output, r'Active:\s+1\r?\n')
        self.assertFalse(any(secret in output for secret in ('fixture-sub', 'fixture-hash', 'fixture-uuid')))
        self.assertEqual(fixture.state(), before)

    def test_server_details_missing_foreign_and_busy_database(self):
        _, path, script = self.server_details_fixture()
        saved = self.marker.read_bytes()
        path.rename(path.with_suffix('.saved'))
        for language, expected in (('1','3X-UI AUTO NGINX server not found.'),
                                   ('2','Сервер 3X-UI AUTO NGINX не найден.')):
            code, text = tty_run(script, (language+'\n6\n0\n').encode())
            self.assertEqual(code, 0)
            self.assertIn(expected, text)
        path.with_suffix('.saved').rename(path)
        for marker in (None, b'invalid JSON', saved):
            with self.subTest(marker=marker):
                if marker is None:
                    self.marker.unlink()
                else:
                    self.marker.write_bytes(marker)
                if marker == saved:
                    with sqlite3.connect(path) as db:
                        db.execute('ALTER TABLE users RENAME TO foreign_users')
                code, text = tty_run(script, b'2\n6\n0\n')
                self.assertEqual(code, 0)
                plain = ' '.join(text.split())
                self.assertIn('Сервер не распознан как установленный этим проектом.', plain)
                self.assertIn('Установка его сотрёт.', plain)
                self.assertNotIn('https://', text)
        with sqlite3.connect(path) as writer:
            writer.execute('ALTER TABLE foreign_users RENAME TO users')
            writer.execute('BEGIN EXCLUSIVE')
            code, text = tty_run(script, b'1\n6\n0\n')
            self.assertEqual(code, 0)
            self.assertIn('Could not read a consistent view', text)
            self.assertEqual(text.count('[6] My server details'), 2)
            self.assertNotIn('https://', text)

    def test_server_details_adguard_legacy_and_random_paths(self):
        root, path, script = self.server_details_fixture()
        with sqlite3.connect(path) as db:
            db.execute("DELETE FROM settings WHERE key='subJsonURI'")
        state = json.loads(self.marker.read_bytes())
        state['installed_by'] = 'legacy-v2.1.7-layout'
        state['features']['adguard'] = True
        state['domains']['vision'] = None
        state['inbound_roles'].pop('vision')
        self.marker.write_text(json.dumps(state))
        agh = root/'opt/AdGuardHome'
        agh.mkdir(parents=True)
        (agh/'AdGuardHome.yaml').write_text('users:\n  - name: "current-agh-user" # inline comment\n    password: private-agh-sentinel\n')
        helper = root/'usr/local/lib/3x-ui-pro/managed-adguard.sh'
        helper.parent.mkdir(parents=True)
        helper.write_bytes((ROOT/'assets/adguard/managed.sh').read_bytes())
        snippet = root/'etc/nginx/snippets/x-ui-auto-optional/adguard.conf'
        metadata = dict(domain='panel.example', path='adg-AbCdEf123456', web_port=18081)
        for doh, variant in (('dns-query','legacy'), ('dns-query','pre-ip-headers'),
                             ('dns-AbCdEf123456','pre-ip-headers'), ('dns-AbCdEf123456','')):
            with self.subTest(doh=doh, variant=variant):
                (agh/'managed.json').write_text(json.dumps(metadata if doh == 'dns-query' else dict(metadata,doh_path=doh)))
                snippet.write_bytes(subprocess.check_output(['bash','-c',
                    'source "$1"; AGH_PATH=$2 AGH_WEB_PORT=18081 AGH_DOH_PATH=$3 agh_snippet "$4"',
                    'fixture',str(helper),metadata['path'],doh,variant]))
                code, text = tty_run(script, b'2\n6\n0\n')
                self.assertEqual(code, 0)
                self.assertIn('https://panel.example/'+doh, text)
                self.assertIn('current-agh-user', text)
                self.assertNotIn('inline comment', text)
                self.assertFalse('private-agh-sentinel' in text, 'AGH password leaked')
                self.assertRegex(text, r'Адрес JSON:\s+не найдено')
                self.assertRegex(text, r'Vision:\s+не настроен')
        snippet.write_text(snippet.read_text().replace('proxy_buffering off;', 'proxy_buffering on;'))
        code, text = tty_run(script, b'1\n6\n0\n')
        self.assertEqual(code, 0)
        self.assertRegex(text, r'DoH:\s+not found')
        self.assertNotIn('https://panel.example/dns-AbCdEf123456', text)

    def test_server_details_dot_uses_file_and_stays_read_only(self):
        root, db, script = self.server_details_fixture()
        fragment = root/'etc/nginx/stream-dot.d/adguard-dot.conf'
        fragment.parent.mkdir()
        for installed in (False, True):
            if installed:
                fragment.touch()
            before = {p: (p.read_bytes(), p.stat().st_mtime_ns)
                      for p in (db, self.marker, *([fragment] if installed else []))}
            for language, enabled, disabled in (
                (b'1', 'panel.example, port 853', 'not enabled'),
                (b'2', 'panel.example, порт 853', 'не включён'),
            ):
                with self.subTest(installed=installed, language=language):
                    code, text = tty_run(script, language+b'\n6\n0\n')
                    self.assertEqual(code, 0, text)
                    self.assertRegex(text, r'DoT:\s+'+re.escape(enabled if installed else disabled))
                    self.assertNotIn('private-panel-sentinel', text)
            self.assertEqual(fragment.exists(), installed)
            self.assertEqual(before, {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in before})

    def test_telegram_installed_always_refreshes_bootstrap(self):
        root=self.f.root;launcher=root/'launcher';marker=root/'handoff';network=root/'downloads'
        launcher.write_text('#!/bin/bash\nprintf stale > "$MARKER"\n');launcher.chmod(0o755)
        original=launcher.read_bytes()
        manager=root/'telemt-web-manager.sh'
        prologue='#!/usr/bin/env bash\n# Telegram Web Proxy Manager.\nset +x\nset -Eeuo pipefail\numask 077\nexport LC_ALL=C\n'
        manager.write_text(prologue+'readonly SCRIPT_VERSION=1.3.5\nexit 97\n')
        library=root/'library'
        library.write_text((ROOT/'x-ui-latest.sh').read_text().replace('/usr/local/bin/telegram-web-proxy-manager',str(launcher))
                           .replace('/opt/telemt-web-manager/telemt-web-manager.sh',str(manager)))
        script='source "'+str(library)+'"\n'+'''
acquire_stack_lock() { return 99; }
curl() {
    printf '%s\n' "$*" >> "$NETWORK"
    printf '%s' "${BODY-fixture}" > "${@: -1}"
    return "${DOWNLOAD_EXIT:-0}"
}
bash() {
    if [[ $EXPECT_LATEST == yes ]]; then [[ $# == 1 ]] || return 90
    else [[ $# == 3 && $2 == --version && $3 == v1.3.6 ]] || return 91; fi
    cat "$1" > "$MARKER"; return "${BOOTSTRAP_EXIT:-0}"
}
telegram_manager_action
'''
        for body in ('installed-1.x-first-run','installed-1.x-repeat'):
            result=subprocess.run(['bash','-c',script],input='',text=True,capture_output=True,
                env={**os.environ,'MARKER':str(marker),'NETWORK':str(network),'BODY':body})
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(marker.read_text(),body)
            self.assertEqual(launcher.read_bytes(),original)
        self.assertEqual(len(network.read_text().splitlines()),2)
        self.assertTrue(all('https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/852786ebb93c2e6ca0702f34e9da424a512beb3c/install.sh' in line.split() for line in network.read_text().splitlines()))
        for env,code in (({'DOWNLOAD_EXIT':'23'},23),({'BODY':''},1),({'BOOTSTRAP_EXIT':'42'},42)):
            marker.unlink(missing_ok=True)
            result=subprocess.run(['bash','-c',script],text=True,capture_output=True,
                env={**os.environ,'MARKER':str(marker),'NETWORK':str(network),**env})
            self.assertEqual(result.returncode,code)
            self.assertTrue(result.stderr.strip())
            if 'BOOTSTRAP_EXIT' not in env:self.assertFalse(marker.exists())
            self.assertEqual(launcher.read_bytes(),original)
        for version in ('2.0.0','2.1.0','1.3.5-rc.1','1.03.5','1.3.5\nreadonly SCRIPT_VERSION=2.0.0',
                        '1.3.5\nSCRIPT_VERSION=1.3.6','broken'):
            with self.subTest(version=version):
                manager.write_text(prologue+'readonly SCRIPT_VERSION='+version+'\nexit 97\n')
                result=subprocess.run(['bash','-c',script],text=True,capture_output=True,
                    env={**os.environ,'MARKER':str(marker),'NETWORK':str(network),'EXPECT_LATEST':'yes','BOOTSTRAP_EXIT':'43'})
                self.assertEqual(result.returncode,43)
                self.assertEqual(launcher.read_bytes(),original)

    def test_telegram_companion_safe_handoff_and_bootstrap(self):
        root=self.f.root
        launcher=root/'launcher'
        osfile=root/'os-release';osfile.write_text('ID=ubuntu\nVERSION_ID=24.04\n')
        db=root/'db';db.touch();nginx=root/'nginx.conf';nginx.touch();stream=root/'stream.conf';stream.touch()
        marker=root/'external';network=root/'network'
        source=(ROOT/'x-ui-latest.sh').read_text()
        for old,new in (('/usr/local/bin/telegram-web-proxy-manager',str(launcher)),('/etc/os-release',str(osfile)),
                        ('/opt/telemt-web-manager/telemt-web-manager.sh',str(root/'manager')),
                        ('/etc/x-ui/x-ui.db',str(db)),('/etc/nginx/nginx.conf',str(nginx)),
                        ('/etc/nginx/stream-enabled/stream.conf',str(stream))):
            source=source.replace(old,new)
        library=root/'library';library.write_text(source)
        # Download only fixture bytes; bash handoff is intercepted, never installs.
        setup='source "'+str(library)+'"\n'+'''
acquire_stack_lock() { return 99; }
systemctl() { return "${ACTIVE_EXIT:-0}"; }
nginx() {
    [[ $* == '-t -q' ]] || { echo nginx-success-noise; return 92; }
    [[ ${NGINX_EXIT:-0} == 0 ]] || { echo nginx-real-error >&2; return "$NGINX_EXIT"; }
}
curl() { printf '%s\n' "$*" > "$NETWORK"; [[ ${DOWNLOAD_EXIT:-0} == 0 ]] || return "$DOWNLOAD_EXIT"; printf '%s' "${BODY-fixture}" > "${@: -1}"; }
bash() {
    [[ $# == 1 && -s $1 && $(stat -c %a "${1%/*}") == 700 ]] || return 91
    [[ ! -t 0 || -t 1 ]] || return 92
    printf bootstrap > "$MARKER"; return "${EXTERNAL_EXIT:-0}"
}
telegram_manager_action
'''
        def run(answer='y\n',**env):
            marker.unlink(missing_ok=True);network.unlink(missing_ok=True)
            return subprocess.run(['bash','-c',setup],input=answer,text=True,capture_output=True,
                                  env={**os.environ,'MARKER':str(marker),'NETWORK':str(network),**env})
        for answer in ('\n','y\n','Y\n'):
            with self.subTest(answer=answer):
                self.assertEqual(run(answer).returncode,0)
                self.assertTrue(network.exists())
                self.assertEqual(marker.read_text(),'bootstrap')
        self.assertIn('https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/852786ebb93c2e6ca0702f34e9da424a512beb3c/install.sh',network.read_text().split())
        for answer in ('','y','n\n','N\n','unexpected\n'):
            with self.subTest(answer=answer):
                self.assertEqual(run(answer).returncode,0)
                self.assertFalse(network.exists())
                self.assertFalse(marker.exists())
        self.assertNotIn('nginx-success-noise',run().stdout)
        failure=run(NGINX_EXIT='1')
        self.assertNotEqual(failure.returncode,0);self.assertIn('nginx-real-error',failure.stderr)
        entry=root/'tty-entry'
        entry.write_text(setup.removesuffix('telegram_manager_action\n')+"recover_domain_operation() { :; }\nentrypoint\n")
        def menu(answers,code=0,**options):
            marker.unlink(missing_ok=True);network.unlink(missing_ok=True)
            env={'MARKER':str(marker),'NETWORK':str(network),**options}
            result,text=tty_run(entry,answers,env=env)
            self.assertEqual(result,code,text)
            if network.exists():
                self.assertFalse(Path(network.read_text().split()[-1]).parent.exists())
            return text
        for language, menu_label, prompt in (
            ('1','[1] Installation','Would you like to proceed with installing Telegram Web Proxy Manager? [Y/n]:'),
            ('2','[1] Установка','Хотите перейти к установке Telegram Web Proxy Manager? [Y/n]:'),
        ):
            for answer in ('\n','y\n','Y\n','n\n','N\n','unexpected\n','\x04'):
                with self.subTest(language=language,answer=answer):
                    confirmed = answer in ('\n','y\n','Y\n')
                    text=menu((language+'\n4\n'+answer+'0\n').encode())
                    self.assertIn(prompt,text)
                    self.assertEqual(text.count(menu_label),1 if confirmed else 2)
                    self.assertEqual(network.exists(),confirmed)
                    self.assertEqual(marker.exists(),confirmed)

        for env,code in (({'DOWNLOAD_EXIT':'23'},23),({'EXTERNAL_EXIT':'42'},42),({'ACTIVE_EXIT':'1'},1),({'NGINX_EXIT':'1'},1)):
            self.assertEqual(run(**env).returncode,code)
        for osdata in ('ID=debian\nVERSION_ID=13\n','ID=ubuntu\nVERSION_ID=22.04\n'):
            osfile.write_text(osdata);self.assertNotEqual(run().returncode,0);self.assertFalse(network.exists())
        osfile.write_text('ID=ubuntu\nVERSION_ID=26.04\n')
        db.unlink();self.assertNotEqual(run().returncode,0);self.assertFalse(network.exists())
        self.assertIn('Сначала выполните пункт 1',menu(b'2\n4\n',1))
        launcher.write_text('#!/bin/bash\nprintf launcher > "$MARKER"\nexit "${EXTERNAL_EXIT:-0}"\n');launcher.chmod(0o755)
        self.assertEqual(run(ACTIVE_EXIT='1').returncode,0);self.assertEqual(marker.read_text(),'bootstrap');self.assertTrue(network.exists())
        self.assertEqual(run(EXTERNAL_EXIT='43').returncode,43)
        for language in ('1','2'):
            text=menu((language+'\n4\n').encode())
            self.assertEqual(text.count('[1] Installation' if language=='1' else '[1] Установка'),1)
            self.assertNotIn('Telegram Web Proxy Manager? [Y/n]',text)
            self.assertTrue(network.exists())
            self.assertEqual(marker.read_text(),'bootstrap')
        self.assertIn('Cannot download',menu(b'1\n4\n',23,DOWNLOAD_EXIT='23'))
        self.assertIn('пустой bootstrap',menu(b'2\n4\n',1,BODY=''))
        self.assertIn('bootstrap failed',menu(b'1\n4\n',42,EXTERNAL_EXIT='42'))
        for mode in (0o777,0o775,0o644):
            launcher.chmod(mode);self.assertNotEqual(run().returncode,0);self.assertFalse(marker.exists())
        self.assertIn('Unsafe Telegram Manager launcher',menu(b'1\n4\n',1))
        launcher.chmod(0o755);os.chown(launcher,1000,1000)
        self.assertNotEqual(run().returncode,0);self.assertFalse(marker.exists())
        launcher.unlink();launcher.symlink_to('/bin/true')
        self.assertNotEqual(run().returncode,0);self.assertFalse(network.exists())

    def test_standalone_twpm_stops_only_installation_before_changes(self):
        from test_personal_backup import INSTALLER, relocated
        from telemt_fixtures import VHOSTS
        f=self.f
        library=f.root/'library'; library.write_text(relocated(INSTALLER,f.root))
        script=f.root/'install'
        script.write_text(f'source "{library}"\n'+'''
acquire_stack_lock() { :; }
recover_domain_operation() { :; }
check_os() { :; }
check_cpu() { :; }
validate_domains() { echo REACHED; exit 51; }
entrypoint "$@"
''')
        def cli():
            return subprocess.run(['bash',script,'-install','y'],text=True,capture_output=True)
        self.assertEqual(cli().returncode,51)
        f.write('/usr/local/bin/telegram-web-proxy-manager','exit 91',0o755)
        self.assertEqual(cli().returncode,51)
        f.write('/var/lib/telemt/state','fixture',0o600)
        f.write('/etc/letsencrypt/live/telegram.example.com/privkey.pem','fixture',0o600)
        for name in ('conf.d/telemt-web-manager.conf','sites-enabled/zz-telemt-web-manager.conf'):
            path='/etc/nginx/'+name
            with self.subTest(name=name):
                sni=VHOSTS['site']
                direct=sni.replace('127.0.0.1:7444 ssl http2 proxy_protocol','443 ssl http2')
                self.assertNotEqual(sni,direct)
                for text in (sni+'# listen 443 ssl;\n','server { listen 443 ssl; }\n'):
                    f.write(path,text)
                    self.assertEqual(cli().returncode,51)
                f.write(path,direct)
                live=f.telemt_live_state()
                state=[f.path('/var/lib/telemt/state'),f.root/'services.json',f.path('/etc/x-ui/x-ui.db')]
                before=[p.read_bytes() for p in state]
                result=cli()
                self.assertEqual(result.returncode,1)
                for language,words in ((b'1','option 4'),(b'2','пункт 4')):
                    code,output=tty_run(script,language+b'\n1\n')
                    self.assertEqual(code,1)
                    self.assertIn(words,output)
                    self.assertIn('TWPM',output)
                    self.assertIn('443',output)
                    self.assertNotIn('REACHED',output)
                self.assertTrue(live==f.telemt_live_state())
                self.assertTrue(before==[p.read_bytes() for p in state])
                f.path(path).unlink()

    def test_reinstall_keeps_twpm_sites_and_stream_includes(self):
        from test_personal_backup import INSTALLER, relocated
        f=self.f; f.seed_telemt(True,modern=True)
        enabled=f.path('/etc/nginx/sites-enabled');enabled.mkdir(exist_ok=True)
        acme=enabled/'zz-telemt-web-manager-acme.conf'
        f.path('/etc/nginx/conf.d/telemt-web-manager-acme.conf').rename(acme)
        (enabled/'default').touch()
        paths=[acme,*f.path('/etc/nginx').glob('*/telemt-web-manager.conf')]
        before=[p.read_bytes() for p in paths]
        library=f.root/'library';library.write_text(relocated(INSTALLER,f.root))
        subprocess.run(['bash','-c','source "$1"; has_managed_awg_inbound() { return 1; }; clean_previous_install',
                        'fixture',library],check=True)
        self.assertFalse((enabled/'default').exists())
        self.assertTrue(acme.is_file())
        self.assertTrue(before==[p.read_bytes() for p in paths])

    def test_russian_backup_restore_confirmation_status_and_partial_messages(self):
        from test_personal_backup import relocated, TWPM_RESTORE_EN, TWPM_RESTORE_RU
        root=self.f.root;helper=self.f.path('/usr/local/bin/x-ui-backup')
        helper.parent.mkdir(parents=True,exist_ok=True)
        helper.write_text('''#!/bin/bash
case "$1" in
    inspect) printf '{"format_version":3}\\n' ;;
    backup) printf '{"status":"success","archive":"%s/var/backups/x-ui/fixture.tar.gz"}\\n' "$FIXTURE_ROOT" ;;
    restore) printf restored > "$FIXTURE_ROOT/restored"; exit "${RESTORE_EXIT:-0}" ;;
    telemt-check) exit "${TELEMT_CHECK:-0}" ;;
esac
''');helper.chmod(0o755)
        self.f.path('/var/backups/x-ui').mkdir(parents=True,exist_ok=True)
        self.f.path('/var/backups/x-ui/fixture.tar.gz').write_bytes(b'fixture')
        library=relocated((ROOT/'x-ui-latest.sh').read_text(),root)
        library=library.replace(str(root)+'/proc/','/proc/').replace('/run/3x-ui-auto-nginx',str(root)+'/run/3x-ui-auto-nginx')
        script=root/'ru-menu.sh'
        script.write_text(library[:library.rindex('if [[ ${BASH_SOURCE[0]}')]+'''
prepare_backup_helper() { :; }
prepare_restore_security() { :; }
if [[ ${PARTIAL_SECURITY:-0} == 1 ]]; then
    post_restore_security() { printf 'Security: PARTIAL\\nOverall: PARTIAL\\n'; return 1; }
fi
entrypoint
''')
        code,text=tty_run(script,b'2\n3\n1\n0\n0\n',env=self.f.env)
        self.assertEqual(code,0,text);self.assertIn('РЕЗЕРВНАЯ КОПИЯ СОЗДАНА',text);self.assertIn('Архив создан и проверен',text);self.assertEqual(text.count('[1] Установка'),2)
        original=self.f.path('/etc/x-ui/x-ui.db').read_bytes()
        for answers,flags,expected,restored in (
                ('y\ny\nyes\n',{},0,False),('n\nn\nДА\n',{},0,False),
                ('n\nn\n\x04',{},0,False),('n\nn\nYES\n',{},0,True),
                ('n\nn\nYES\n',{'RESTORE_EXIT':'42'},42,True),
                ('y\ny\nYES\n',{'PARTIAL_SECURITY':'1'},1,True)):
            with self.subTest(answers=answers,flags=flags):
                (root/'restored').unlink(missing_ok=True)
                code,text=tty_run(script,('2\n3\n3\n/archive.tar.gz\n'+answers+'0\n0\n').encode(),env={**self.f.env,**flags})
                self.assertEqual(code,expected,text);self.assertEqual((root/'restored').exists(),restored)
                for prompt in ('Номер архива или абсолютный путь','Автоматическая перезагрузка разрешена в 04:38',
                               'Fail2ban для SSH? [y/N]','Включить UFW с защитой доступа по SSH','введите YES'):
                    self.assertIn(prompt,text)
                security, ufw = ('\r\n  '+name+'\r\n\r\n' for name in ('Security', 'UFW'))
                self.assertLess(text.index(security), text.index('Fail2ban для SSH? [y/N]'))
                self.assertLess(text.index('Fail2ban для SSH? [y/N]'), text.index(ufw))
                self.assertLess(text.index(ufw), text.index('Включить UFW с защитой доступа по SSH'))
                self.assertIn('Yes: на Ubuntu 24.04/26.04 попробуем включить UFW', text)
                self.assertIn('No: добавим правила для приложений и сохраним состояние UFW.', text)
                self.assertNotIn('{"format_version":3}',text);self.assertIn('Формат: Backup v3',text)
                self.assertIn(f'{YES_RU} {FRAME} {YES_RU_PROMPT}',' '.join(text.replace(str(root),'').split()))  # the fixture relocates paths into its root
                self.assertEqual(self.f.path('/etc/x-ui/x-ui.db').read_bytes(),original)
                if not restored and '\x04' not in answers:self.assertIn('Отменено.',text)
                if flags.get('RESTORE_EXIT'):
                    self.assertIn('Restore: FAILED (exit 42)',text);self.assertNotIn('Restore: SUCCESS',text)
                elif restored:
                    self.assertIn('Restore: SUCCESS',text)
                    self.assertIn('Overall: PARTIAL' if expected else 'Overall: SUCCESS',text)
                    self.assertEqual(text.count('[1] Установка'),1,text)
                    if expected:self.assertIn('данные сохранены, но настройка Security не завершена',text)

        # TWPM found (helper exit 10): translated refusal before any question; nothing is restored.
        for choice,expected,absent in (('2',TWPM_RESTORE_RU,'Номер архива'),('1',TWPM_RESTORE_EN,'Archive number')):
            with self.subTest(twpm_language=choice):
                (root/'restored').unlink(missing_ok=True)
                code,text=tty_run(script,(choice+'\n3\n3\n0\n0\n').encode(),env={**self.f.env,'TELEMT_CHECK':'10'})
                flat=' '.join(text.split())
                self.assertIn(f'{FRAME} [FAIL] {FRAME} {expected} {FRAME}',flat)
                # One language per choice: the other language's text is absent.
                self.assertNotIn(TWPM_RESTORE_EN if choice=='2' else TWPM_RESTORE_RU,flat)
                self.assertNotIn(absent,text);self.assertFalse((root/'restored').exists())
                self.assertEqual(self.f.path('/etc/x-ui/x-ui.db').read_bytes(),original)
        # Any other helper status (for example an old helper without the command) continues to the archive question.
        code,text=tty_run(script,b'1\n3\n3\n0\n0\n',env={**self.f.env,'TELEMT_CHECK':'1'})
        self.assertIn('Archive number',text);self.assertNotIn('Telegram Web Proxy Manager (TWPM) was found',text)
        code,text=tty_run(script,b'1\n3\n3\n/archive.tar.gz\nn\nn\nyes\n0\n0\n',env=self.f.env)
        self.assertIn(f'{YES_EN} {FRAME} {YES_EN_PROMPT}',' '.join(text.replace(str(root),'').split()));self.assertFalse((root/'restored').exists())

    def test_dot_restore_menu_warns_once_in_selected_language_after_result(self):
        from test_adguard_backup import AdGuardBackup
        from test_personal_backup import relocated

        # This class runs after the parallel root shards because Restore scans
        # process arguments for other Backup utilities.
        adguard = AdGuardBackup('runTest')
        adguard.setUp()
        self.addCleanup(adguard.doCleanups)
        f = adguard.fixture
        archive, _, _ = adguard.dot_archive()
        manager = f.root/'manager.sh'
        manager.write_text(relocated((ROOT/'x-ui-latest.sh').read_text(), f.root))
        f.write('/usr/local/bin/x-ui-backup', f.script.read_text(), 0o755)
        completion = f.root/'restore-completion'
        code = '''
source "$1"
prepare_backup_helper() { :; }
acquire_stack_lock() { :; }
recover_domain_operation() { :; }
UI_LANG=$2 UI_INTERACTIVE=1 UI_COMPLETION_FD=3 backup_action restore 3>"$3"
'''
        messages = {
            'en': ('RESTORE RESULT', 'DoT was restored.', 'firewall rule blocks 853/tcp', 'Phones using Private DNS'),
            'ru': ('РЕЗУЛЬТАТ ВОССТАНОВЛЕНИЯ', 'DoT восстановлен.', 'Порт 853/tcp закрыт', 'Телефоны с частным DNS'),
        }
        for language, (title, start, blocked, limited) in messages.items():
            for action in ('deny', 'reject', 'limit', None):
                with self.subTest(language=language, action=action):
                    result = subprocess.run(
                        ['bash', '-c', code, 'fixture', str(manager), language, str(completion)],
                        input=f'{archive}\nn\nn\nYES\n', text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        env={**f.env, 'NO_COLOR': '1', 'UFW_STATE': 'active',
                             'UFW_ADDED': f'ufw {action} 853/tcp' if action else ''}, timeout=60)
                    output = result.stdout
                    self.assertEqual(result.returncode, 0, output)
                    self.assertEqual(completion.read_text(), 'completed\n')
                    self.assertLess(output.index(title), output.index('Restore: SUCCESS'))
                    self.assertLess(output.index('Restore: SUCCESS'), output.index('Overall: SUCCESS'))
                    other = messages['ru' if language == 'en' else 'en'][1]
                    self.assertNotIn(other, output)
                    self.assertEqual(output.count(start), int(action is not None), output)
                    last = output.strip().splitlines()[-1]
                    if action:
                        self.assertTrue(last.startswith(start), output)
                        self.assertIn(limited if action == 'limit' else blocked, last)
                        self.assertNotIn(blocked if action == 'limit' else limited, last)
                        self.assertIn(f'ufw delete {action} 853/tcp', last)
                        self.assertIn('ufw allow 853/tcp', last)
                    else:
                        self.assertEqual(last, 'Overall: SUCCESS', output)

    def test_post_restore_security_trust_cleanup_status_lock_and_partial_result(self):
        from test_personal_backup import relocated
        root = self.f.root
        library = relocated((ROOT/'x-ui-latest.sh').read_text(), root)
        library = library.replace(str(root)+'/proc/', '/proc/').replace('/run/xui-restore-security', str(root)+'/run/xui-restore-security')
        library = library.replace('/run/3x-ui-auto-nginx', str(root)+'/run/3x-ui-auto-nginx')
        script = root/'manager.sh'; script.write_text(library)
        helper = self.f.path('/usr/local/bin/x-ui-backup'); helper.parent.mkdir(parents=True, exist_ok=True)
        helper.write_text('''#!/bin/bash
case $1 in
 inspect) printf '{"format_version":3}\\n' ;;
 restore)
   printf restored > "$FIXTURE_ROOT/restored"
   mkdir -p "$FIXTURE_ROOT/usr/local/lib/3x-ui-pro"
   printf 'raise RuntimeError("ARCHIVE HELPER EXECUTED")' > "$FIXTURE_ROOT/usr/local/lib/3x-ui-pro/managed-security.py"
   echo 'Restore completed successfully.'
   trap 'exit "${RESTORE_EXIT:-0}"' EXIT ;;
esac
'''); helper.chmod(0o755)
        trusted = root/'trusted.py'
        trusted.write_text('''import json, os, pathlib, subprocess, sys
root = pathlib.Path(os.environ['FIXTURE_ROOT'])
assert sys.flags.isolated and pathlib.Path(__file__).parent.stat().st_mode & 0o777 == 0o700
assert (root/'restored').read_text() == 'restored'
assert subprocess.run(['flock','-n',str(root/'run/3x-ui-auto-nginx/operation.lock'),'true']).returncode != 0
with (root/'security-ran').open('a') as out: out.write('ufw' if sys.argv[1:] else 'apt')
if sys.argv[1:]: result = dict(status='preserved')
else: result = dict(status='partial' if os.environ.get('SECURITY_FAIL') else 'configured',
                   apt='failed_rolled_back' if os.environ.get('SECURITY_FAIL') else 'configured', fail2ban='configured')
print(json.dumps(result))
sys.exit(1 if result['status']=='partial' else 0)
''')
        code = '''source "$1"
prepare_backup_helper() { :; }
pin_project_source() { PROJECT_SOURCE_SHA=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa; PROJECT_REF=$PROJECT_SOURCE_SHA; GITHUB_RAW=https://source.invalid/$PROJECT_SOURCE_SHA; }
curl() { [[ ${PREP_FAIL:-0} != 1 && "$*" == *aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/assets/security/managed.py* ]] || return 1; cp "$TRUSTED_HELPER" "${@: -1}"; touch "$FIXTURE_ROOT/prepared"; }
manager_menu
'''
        for scenario, answers, flags, expected, ran in (
            ('none', 'n\nn\nYES\n', {}, 0, ''),
            ('success', 'y\ny\nYES\n', {}, 0, 'aptufw'),
            ('partial', 'y\ny\nYES\n', {'SECURITY_FAIL':'1'}, 1, 'aptufw'),
            ('cleanup', 'y\ny\nYES\n', {'RESTORE_EXIT':'42'}, 42, ''),
            ('prep-continue', 'y\ny\nYES\ny\n', {'PREP_FAIL':'1'}, 0, ''),
            ('prep-cancel', 'y\ny\nYES\nn\n', {'PREP_FAIL':'1'}, 0, ''),
        ):
            with self.subTest(scenario=scenario):
                for name in ('security-ran', 'prepared', 'restored'): (root/name).unlink(missing_ok=True)
                result = subprocess.run(['bash','-c',code,'fixture',str(script)],
                    input='3\n3\n/archive.tar.gz\n'+answers+'0\n', text=True, capture_output=True,
                    env={**self.f.env, 'TRUSTED_HELPER':str(trusted), 'PYTHONPATH':str(root), **flags})
                self.assertEqual(result.returncode, expected, result.stdout+result.stderr)
                self.assertEqual((root/'security-ran').read_text() if (root/'security-ran').exists() else '', ran)
                self.assertFalse(list((root/'run').glob('xui-restore-security.*')))
                if scenario == 'partial':
                    self.assertIn('Restore: SUCCESS', result.stdout)
                    self.assertIn('Overall: PARTIAL', result.stdout)
                    self.assertNotIn('Overall: SUCCESS', result.stdout)
                    self.assertNotIn('Restore: FAILED', result.stdout)
                    self.assertEqual((root/'restored').read_text(), 'restored')
                elif scenario == 'cleanup':
                    self.assertNotIn('Restore: SUCCESS', result.stdout)
                elif scenario == 'none':
                    self.assertFalse((root/'prepared').exists())
                    self.assertNotIn('UFW:', result.stdout)
                elif scenario == 'prep-cancel': self.assertFalse((root/'restored').exists())

    def test_inherited_backup_json_keeps_default_cli(self):
        result=self.f.run_tool('backup',BACKUP_JSON='1')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('Backup completed successfully.',result.stdout)
        self.assertNotIn('"status": "success"',result.stdout)
        archive=next(self.f.path('/var/backups/x-ui').glob('*.tar.gz'))
        self.assertEqual(self.f.run_tool('inspect',archive).returncode,0)

    def test_helper_refuses_writable_target_ancestry_before_execution_or_replacement(self):
        from test_personal_backup import function, relocated
        names=('backup_helper_path_safe','backup_helper_compatible','install_backup_tool','prepare_backup_helper')
        helpers='\n'.join(relocated(function(n),self.f.root).replace(' /usr ', ' '+str(self.f.root/'usr')+' ')
                          for n in names if n+'() {' in (ROOT/'x-ui-latest.sh').read_text())
        target=self.f.path('/usr/local/bin/x-ui-backup');target.parent.mkdir(parents=True,exist_ok=True)
        executed=self.f.root/'helper-executed'
        source='#!/bin/bash\ntouch "'+str(executed)+'"\ncase $1 in capabilities) echo "xui-backup:1 inspect backup-json lock-fd9";; lock-check) [[ -e /proc/$$/fd/9 ]] || exit 75;; esac\n'
        setup='msg_err() { echo "$*" >&2; }; pin_project_source() { GITHUB_RAW=https://source.invalid/exact; }; curl() { command cp "'+str(self.f.script)+'" "${@: -1}"; };\n'
        for directory in (target.parent,target.parent.parent,self.f.root/'usr'):
            for action in ('backup_helper_compatible','install_backup_tool','prepare_backup_helper'):
                with self.subTest(directory=directory.relative_to(self.f.root),action=action):
                    target.write_text(source);target.chmod(0o755);executed.unlink(missing_ok=True)
                    directory.chmod(0o775)
                    try:
                        result=subprocess.run(['bash','-c',self.lock_script('acquire_stack_lock || exit $?')+'\n'+helpers+'\n'+setup+action],capture_output=True,text=True)
                        self.assertNotEqual(result.returncode,0,result.stderr)
                        self.assertFalse(executed.exists(),'Helper in writable ancestry was executed')
                        self.assertEqual(target.read_text(),source)
                        self.assertEqual(directory.stat().st_mode&0o777,0o775)
                    finally:directory.chmod(0o755)

    def restore_menu_script(self):
        from test_personal_backup import relocated
        helper=self.f.path('/usr/local/bin/x-ui-backup');helper.parent.mkdir(parents=True,exist_ok=True)
        helper.write_bytes(self.f.script.read_bytes());helper.chmod(0o755)
        library=relocated((ROOT/'x-ui-latest.sh').read_text(),self.f.root)
        library=library.replace(str(self.f.root)+'/proc/','/proc/').replace('/run/3x-ui-auto-nginx',str(self.f.root)+'/run/3x-ui-auto-nginx')
        library=library.replace(' /usr ', ' '+str(self.f.root/'usr')+' ')
        script=self.f.root/'menu.sh';script.write_text(library)
        return script

    def test_restore_menu_preserves_independent_adguard(self):
        f = self.f
        archive = f.backup()
        script = self.restore_menu_script()
        f.write('/opt/AdGuardHome/data/operator-data', 'keep')
        f.write('/etc/systemd/system/AdGuardHome.service', 'ExecStart=/opt/AdGuardHome/AdGuardHome')
        services = f.root/'services.json'
        services.write_text(json.dumps({**json.loads(services.read_text()),'AdGuardHome':'active'}))
        self.check_unowned_target(archive, script, 'managed.json')

    def test_restore_menu_preserves_overridden_adguard(self):
        from test_adguard_backup import AdGuardBackup
        host=AdGuardBackup('runTest')
        host.setUp()
        self.addCleanup(host.doCleanups)
        self.f=host.fixture
        archive=self.f.backup()
        host.install_fixture()
        host.install_override()
        self.f.write('/opt/AdGuardHome/data/operator-data', 'keep')
        self.check_unowned_target(archive, self.restore_menu_script(), 'ExecStart')

    def check_unowned_target(self, archive, script, diagnostic):
        f=self.f
        services=f.root/'services.json'
        protected = [services, f.root/'enabled.json', f.path('/etc/x-ui/x-ui.db'),
                     f.path('/etc/nginx/nginx.conf'), f.path('/opt/AdGuardHome/data/operator-data'),
                     f.path('/etc/systemd/system/AdGuardHome.service')]
        before = [(p.stat().st_ino,p.read_bytes()) for p in protected]
        (f.root/'commands').write_text('')
        code, text = tty_run(script, b'1\n3\n3\n'+str(archive).encode()+b'\nn\nn\nYES\n0\n', timeout=90, env=f.env)
        self.assertNotEqual(code, 0)
        self.assertIn(diagnostic, text)
        self.assertNotIn('/bin/sleep', text)
        self.assertIn('Restore: FAILED', text)
        self.assertFalse(any(c[:2] in (['systemctl','stop'],['systemctl','disable']) for c in f.commands()))
        self.assertTrue(before == [(p.stat().st_ino,p.read_bytes()) for p in protected])
        self.assertFalse((archive.parent/'.restore-pending').exists())
        code, text = tty_run(script, b'1\n3\n2\n0\n0\n',timeout=20,env=f.env)
        self.assertEqual(code, 0)
        self.assertIn(archive.name, text)

    def test_restore_menu_failure_stops_session_and_preserves_recovery_contract(self):
        archive=self.f.backup()
        self.f.write('/etc/x-ui/target-marker','previous target')
        before=json.loads((self.f.root/'services.json').read_text())
        script=self.restore_menu_script()
        for scenario,flags in (('pre-mutation',{'FAIL_NGINX':'1'}),
                               ('verified',{'FAIL_HEALTH_SERVICE':'mtr-backend','FAIL_ONCE':'1'}),
                               ('unverified',{'FAIL_HEALTH_SERVICE':'mtr-backend'})):
            with self.subTest(scenario=scenario):
                (self.f.root/'commands').write_text('');(self.f.root/'fault-used').unlink(missing_ok=True)
                code,text=tty_run(script,b'1\n3\n3\n'+str(archive).encode()+b'\nn\nn\nYES\n1\n',timeout=90,env={**self.f.env,**flags})
                self.assertNotEqual(code,0,text)
                self.assertIn('Restore: FAILED (exit ',text);self.assertNotIn('SUCCESS',text)
                self.assertEqual(text.count('[1] Installation'),1)
                self.assertEqual(text.count('BACKUPS'),1)
                self.assertEqual(self.f.path('/etc/x-ui/target-marker').read_text(),'previous target')
                self.assertEqual(json.loads((self.f.root/'services.json').read_text()),before)
                retained=list(self.f.path('/var/backups/x-ui').glob('.rollback-*'))
                self.assertEqual(bool(retained),scenario=='unverified')
                if scenario=='pre-mutation':
                    self.assertIn('Restore stopped before replacing project data. No recovery directory was created.', text)
                    self.assertFalse(any(c[:2]==['systemctl','stop'] for c in self.f.commands()))
                elif scenario=='verified':self.assertIn('Previous managed state/service states restored and checked',text)
                else:
                    self.assertIn('Automatic rollback could not be verified',text)
                    self.assertIn(f'Private recovery directory: {retained[0]}',text)

    def test_inspect_machine_result_marker_and_historical_roundtrip(self):
        import hashlib,json
        marker=self.f.path('/etc/x-ui/auto-nginx-managed.json')
        marker.write_text('{"format":1,"installed_by":"source@fixture"}\n');marker.chmod(0o600)
        result=self.f.run_tool('backup','--json')
        self.assertEqual(result.returncode,0,result.stderr)
        value=json.loads(result.stdout);self.assertEqual(value['status'],'success')
        archive=Path(value['archive']);self.assertTrue(archive.is_file())
        digest=hashlib.sha256(archive.read_bytes()).hexdigest()
        inspect=self.f.run_tool('inspect',archive)
        self.assertEqual(inspect.returncode,0,inspect.stderr)
        self.assertEqual(json.loads(inspect.stdout)['format_version'],3)
        self.assertNotIn('hostname',json.loads(inspect.stdout))
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),digest)
        marker.unlink()
        restore=self.f.run_tool('restore',archive)
        self.assertEqual(restore.returncode,0,restore.stderr)
        self.assertEqual(marker.read_text(),'{"format":1,"installed_by":"source@fixture"}\n')
        self.assertEqual(marker.stat().st_mode&0o777,0o600)

    def test_inspect_untrusted_metadata_and_failure_result_preserves_archive(self):
        import gzip,io,json,tarfile
        archive=self.f.backup();rewritten=archive.with_name('unsafe-display.tar.gz')
        with tarfile.open(archive) as src,tarfile.open(rewritten,'w:gz') as dst:
            for member in src:
                data=src.extractfile(member).read() if member.isfile() else None
                if member.name=='meta.json':
                    meta=json.loads(data);meta['created']='\x1b[31m\nsecret';meta.pop('service_states',None)
                    data=json.dumps(meta).encode();member.size=len(data)
                dst.addfile(member,io.BytesIO(data) if data is not None else None)
        result=self.f.run_tool('inspect',rewritten)
        self.assertEqual(result.returncode,0,result.stderr);self.assertNotIn('\x1b',result.stdout)
        self.assertEqual(json.loads(result.stdout)['created'],'\x1b[31m\nsecret')
        # Close the result writer's descriptor only after archive publication.
        before=set(self.f.path('/var/backups/x-ui').glob('*.tar.gz'))
        script="source \"$1\"; python3() { if [[ $# == 2 && $2 == *.tar.gz ]]; then command python3 -c 'import os,sys; os.close(1); exec(sys.stdin.read())' \"${@:2}\"; else command python3 \"$@\"; fi; }; main backup --json"
        result=subprocess.run(['bash','-c',script,'fixture',str(self.f.script)],env=self.f.env,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        published=set(self.f.path('/var/backups/x-ui').glob('*.tar.gz'))-before
        self.assertEqual(len(published),1)
        self.assertEqual(self.f.run_tool('inspect',published.pop()).returncode,0)

    def lock_script(self,tail):
        from test_personal_backup import function
        lock=function('acquire_stack_lock').replace('/run/3x-ui-auto-nginx',str(self.f.root)+'/run/3x-ui-auto-nginx')
        return lock+'\n'+tail

    def test_pending_restore_never_calls_old_recovery_protocol(self):
        import re
        from test_personal_backup import relocated
        f = self.f
        store = f.path('/var/backups/x-ui')
        store.mkdir(parents=True, mode=0o700)
        pending = store/'.restore-pending'
        pending.write_text('invalid\n')
        pending.chmod(0o600)
        manager = f.root/'menu.sh'
        source = relocated((ROOT/'x-ui-latest.sh').read_text(), f.root)
        manager.write_text(source.replace(str(f.root)+'/proc/', '/proc/').replace(
            '/run/3x-ui-auto-nginx', str(f.root/'run/3x-ui-auto-nginx')).replace(' /usr ', ' '+str(f.root/'usr')+' '))
        helper = '/usr/local/bin/x-ui-backup'
        revision=(ROOT/'tests/fresh/legacy-update-ref').read_text().strip()
        legacy=subprocess.check_output(['git','-c','safe.directory='+str(ROOT),'show',
                                       revision+':assets/backup/x-ui-backup.sh'],cwd=ROOT,text=True)
        for available in ('yes', 'no'):
            for kind in ('old', 'v2', 'legacy', 'corrupt', 'current'):
                with self.subTest(available=available, kind=kind):
                    (f.root/'unsafe').unlink(missing_ok=True)
                    script = f.script.read_text()
                    if kind in ('old','v2','legacy'):
                        script = legacy if kind=='legacy' else re.sub(r'restore-recovery:\d+', 'restore-recovery:2' if kind=='v2' else 'restore-recovery:1', script)
                        script += '\nif [[ $1 == recover-restore ]]; then touch "$FIXTURE_ROOT/unsafe"; exit 1; fi\n'
                        script = script.replace('if [[ ${BASH_SOURCE[0]} == "$0" ]]; then main "$@"; fi',
                                                'if [[ $1 != recover-restore ]]; then main "$@"; fi')
                    elif kind == 'corrupt':
                        script = 'if then'
                    f.write(helper, script, 0o755)
                    result = subprocess.run(['bash', '-c', """
source "$1"
pin_project_source() { GITHUB_RAW=https://fixture.invalid; [[ $AVAILABLE == yes ]]; }
curl() { command cp "$SAFE" "${@: -1}"; }
acquire_stack_lock
""", 'fixture', str(manager)],
                        env={**f.env, 'SAFE': str(f.script), 'AVAILABLE': available}, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse((f.root/'unsafe').exists())
                    self.assertIn('Invalid or unreadable Restore journal' if kind == 'current' or available == 'yes'
                                  else 'helper unavailable', result.stderr)
                    self.assertTrue(pending.exists())

    def test_pending_client_paths_block_writes_before_helper_dispatch(self):
        from test_personal_backup import relocated
        f = self.f
        marker = f.path('/var/lib/xui-client-paths-pending')
        marker.mkdir(mode=0o700, parents=True)
        manager = f.root/'menu.sh'
        source = relocated((ROOT/'x-ui-latest.sh').read_text(), f.root)
        manager.write_text(source.replace(str(f.root)+'/proc/', '/proc/').replace(
            '/run/3x-ui-auto-nginx', str(f.root/'run/3x-ui-auto-nginx')))
        shell = r"""
source "$1"
prepare_backup_helper() { echo MUTATED; return 1; }
check_os() { echo MUTATED; return 1; }
pin_project_source() { echo REACHED; return 1; }
select_backup_archive() { archive=fixture; }
case "$2" in
    backup|restore|list) backup_action "$2" ;;
    vpm) vpm_menu <<< $'1\n1' ;;
    domains) change_domains_action ;;
    install) run_installation -install y ;;
esac
"""
        for action in ('backup','restore','vpm','domains','install','list'):
            with self.subTest(action=action):
                result = subprocess.run(['bash','-c',shell,'fixture',manager,action],
                                        env=f.env, text=True, capture_output=True,timeout=10)
                self.assertNotIn('MUTATED', result.stdout)
                if action == 'list':
                    self.assertEqual(result.returncode,0,result.stderr)
                else:
                    self.assertNotEqual(result.returncode,0)
                    self.assertIn('[3]',result.stderr)
                    self.assertNotIn('REACHED',result.stdout)
                self.assertTrue(marker.exists())

    def client_recovery_fixture(self):
        from test_client_restore import restore
        f = self.f
        self.manager = self.restore_menu_script()
        self.snapshot = f.root/restore.PENDING
        self.snapshot.parent.mkdir(exist_ok=True)
        source = f.root/'restore.py'
        # Relocate the helper's filesystem root. Flag any import or login path.
        body = Path(restore.__file__).read_text().replace("Path('/')", f"Path({str(f.root)!r})")
        for name in ('load_module', 'restore', 'import_clients'):
            body = re.sub(rf'(^def {name}\(.*\):$)', r"\1\n    Path(os.environ['FIXTURE_ROOT'], 'imported').touch()",
                          body, flags=re.M)
        source.write_text(body)
        self.client = restore.load_module(source)
        f.env['XUI_AUTO_REF'] = 'a'*40
        (f.bin/'curl').write_text('''#!/bin/bash
echo request >> "$FIXTURE_ROOT/network"
[[ ${ONLINE:-} == yes ]] || exit 69
case "$*" in
    *"/$XUI_AUTO_REF/x-ui-latest.sh "*) cp "$FIXTURE_ROOT/menu.sh" "${!#}" ;;
    *"/$XUI_AUTO_REF/assets/client/restore.py "*) cp "$FIXTURE_ROOT/restore.py" "${!#}" ;;
    *) exit 98 ;;
esac
''')
        controller = f.bin/'systemctl'
        controller.write_text(controller.read_text().replace("if command == 'enable':", """
    if args[:3] == ['show', '--property=ActiveState', '--value']:
        print(services[service]); sys.exit(0)
    if command == 'enable':"""))
        # The mount namespace is covered separately. Substitute the private
        # include in this fixture and run the real nginx -t on the candidate.
        unshare = f.bin/'unshare'
        unshare.write_text('''#!/bin/bash
set -eu
config="$FIXTURE_ROOT/candidate.conf"
sed "s|${!#}|${@: -2:1}|g" "$FIXTURE_ROOT/etc/nginx/nginx.conf" > "$config"
exec "$NGINX_BIN" -t -c "$config"
''')
        unshare.chmod(0o755)
        f.write('/var/www/subpage/clash.yaml.tpl', (ROOT/'assets/clash/clash.yaml').read_text()
                .replace('${DOMAIN}', 'example.com').replace('${SUB_PATH}', 'subscription'), 0o640)
        with sqlite3.connect(f.root/restore.DB) as db:
            db.execute("INSERT INTO settings VALUES ('subURI','https://example.com/subscription/')")
            db.execute('ALTER TABLE settings ADD COLUMN id INTEGER')
            db.execute('UPDATE settings SET id=rowid')
        self.original = restore.local_settings(f.root)

    def interrupt_client_paths(self, cut='database'):
        from test_client_restore import reader, ARCHIVED, FORMATS
        from unittest.mock import patch
        f, client = self.f, self.client
        pid = os.fork()
        if not pid:
            try:
                def interrupt(*args):
                    if cut == 'file':
                        write(*args)
                    os.kill(os.getpid(), signal.SIGKILL)
                write = client.atomic_write
                with patch.dict(os.environ, f.env), patch.object(client, 'atomic_write', interrupt):
                    client.apply_paths(f.root, reader, None, 'https://example.com', ARCHIVED, self.original, FORMATS, [])
            finally:
                os._exit(3)
        self.assertEqual(os.waitpid(pid, 0)[1], signal.SIGKILL)
        self.assertEqual(json.loads((f.root/'services.json').read_text())['x-ui'], 'inactive')
        self.assertTrue(client.local_settings(f.root)['subPath'] == ARCHIVED['subPath'])

    def client_reentry(self, language=b'1', **env):
        code, text = tty_run(self.manager, language+b'\n3\n4\n0\n0\n', env={**self.f.env, **env})
        self.assertFalse((self.f.root/'imported').exists())
        self.assertNotIn('Archive number', text)
        self.assertNotIn('Номер архива', text)
        self.assertNotIn('Continue?', text)
        self.assertNotIn('Продолжить?', text)
        return code, text

    def test_client_reentry_offline_after_sigkill(self):
        self.client_recovery_fixture()
        f, client = self.f, self.client
        archive = f.backup()
        original = archive.read_bytes()
        files = (f.root/client.INCLUDES, f.root/client.CLASH)
        for cut, language in (('database', b'1'), ('file', b'2')):
            with self.subTest(cut=cut):
                before = [(p.read_bytes(), p.stat().st_mode) for p in files]
                self.interrupt_client_paths(cut)
                self.assertEqual(files[0].read_bytes() != before[0][0], cut == 'file')
                self.assertEqual(f.run_tool('inspect', archive).returncode, 0)
                self.assertNotEqual(f.run_tool('backup').returncode, 0)
                self.assertNotEqual(f.run_tool('restore', archive).returncode, 0)
                saved = archive.rename(f.root/'away')
                with files[0].open('ab') as out:
                    out.write(b'# independent edit\n')
                with sqlite3.connect(f.root/client.DB) as db:
                    db.execute('INSERT INTO clients VALUES (?)', (cut,))
                    clients = db.execute('SELECT * FROM clients').fetchall()
                code, text = self.client_reentry(language)
                self.assertEqual(code, 0)
                self.assertIn('Subscription paths restored' if language == b'1' else 'Пути подписок восстановлены', text)
                self.assertFalse(self.snapshot.exists())
                self.assertFalse((f.root/'network').exists())
                self.assertTrue(client.local_settings(f.root) == self.original)
                self.assertEqual(json.loads((f.root/'services.json').read_text())['x-ui'], 'active')
                with sqlite3.connect(f.root/client.DB) as db:
                    self.assertEqual(db.execute('PRAGMA quick_check').fetchall(), [('ok',)])
                    self.assertTrue(db.execute('SELECT * FROM clients').fetchall() == clients)
                self.assertTrue(saved.rename(archive).read_bytes() == original)
                for path, (data, mode) in zip(files, before):
                    self.assertTrue(path.read_bytes() == data + (b'# independent edit\n' if path == files[0] else b''))
                    self.assertEqual(path.stat().st_mode, mode)

    def test_legacy_client_snapshot_requires_selected_source(self):
        self.client_recovery_fixture()
        self.interrupt_client_paths()
        (self.snapshot/'restore.py').unlink(missing_ok=True)
        code, text = self.client_reentry()
        self.assertNotEqual(code, 0)
        self.assertIn('restore.py', text)
        self.assertTrue(self.snapshot.is_dir())
        code, text = self.client_reentry(ONLINE='yes')
        self.assertEqual(code, 0)
        self.assertIn('Subscription paths restored', text)
        self.assertFalse(self.snapshot.exists())
        self.assertEqual(len((self.f.root/'network').read_text().splitlines()), 3)

    def test_client_recovery_rechecks_pending_under_lock(self):
        self.client_recovery_fixture()
        self.interrupt_client_paths()
        f = self.f
        for name in ('/var/backups/x-ui/.restore-pending', '/var/lib/3x-ui-auto-nginx/change-domains/journal.json'):
            f.write(name, 'conflict', 0o600)
            result = subprocess.run(['bash', '-c', 'source "$1"; restore_clients_action', 'fixture', self.manager],
                                    capture_output=True, env=f.env)
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue(self.snapshot.exists())
            self.assertEqual(f.path(name).read_text(), 'conflict')
            f.path(name).unlink()
        # A concurrent switch published its pending snapshot during archive selection.
        waiting = self.snapshot.rename(f.root/'waiting')
        result = subprocess.run(['bash', '-c', '''
source "$1"
select_backup_archive() { archive=fixture; mv "$WAITING" "$PENDING"; }
restore_clients_action <<< y
''', 'fixture', self.manager],
                                env={**f.env, 'WAITING': str(waiting), 'PENDING': str(self.snapshot)},
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn('Subscription paths restored', result.stdout)
        self.assertFalse(self.snapshot.exists())
        self.assertFalse((f.root/'imported').exists())
        self.assertFalse((f.root/'network').exists())

    def test_client_recovery_rejects_unsafe_helper_and_retries(self):
        self.client_recovery_fixture()
        self.interrupt_client_paths('file')
        helper = self.snapshot/'restore.py'
        original = helper.read_bytes()
        marker = self.f.root/'executed'
        for case in ('mode', 'owner', 'hardlink', 'symlink', 'dangling', 'directory', 'directory-link'):
            with self.subTest(case=case):
                helper.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()")
                other = self.f.root/'other'
                if case == 'mode': helper.chmod(0o644)
                if case == 'owner': os.chown(helper, 1, 1)
                if case == 'hardlink': os.link(helper, other)
                if case in ('symlink', 'dangling'):
                    helper.rename(other)
                    helper.symlink_to(other if case == 'symlink' else 'missing')
                if case == 'directory': self.snapshot.chmod(0o755)
                if case == 'directory-link':
                    self.snapshot.rename(other)
                    self.snapshot.symlink_to(other)
                code, text = self.client_reentry()
                self.assertNotEqual(code, 0)
                self.assertIn('Unsafe', text)
                self.assertFalse(marker.exists())
                if self.snapshot.is_symlink():
                    self.snapshot.unlink()
                    other.rename(self.snapshot)
                self.snapshot.chmod(0o700)
                helper.unlink()
                other.unlink(missing_ok=True)
                helper.write_bytes(original)
                helper.chmod(0o600)
        snippet = self.f.root/self.client.INCLUDES
        edited = snippet.read_bytes()
        snippet.write_bytes(edited + b'invalid_directive;\n')
        code, text = self.client_reentry()
        self.assertNotEqual(code, 0)
        self.assertIn('candidate nginx -t failed', text)
        self.assertTrue(snippet.read_bytes() == edited + b'invalid_directive;\n')
        snippet.write_bytes(edited)
        code, text = self.client_reentry(FAIL_XUI_START='1')
        self.assertNotEqual(code, 0)
        self.assertIn('STATE_UNVERIFIED', text)
        self.assertIn('x-ui', text)
        self.assertTrue(helper.is_file())
        self.assertNotEqual(self.f.run_tool('backup').returncode, 0)
        self.assertEqual(self.client_reentry()[0], 0)
        self.assertFalse(self.snapshot.exists())
        self.assertFalse((self.f.root/'network').exists())

    def test_helper_target_preflight_checks_file_itself(self):
        from test_personal_backup import function, relocated
        target=self.f.path('/usr/local/bin/x-ui-backup')
        target.parent.mkdir(parents=True,exist_ok=True)
        body=relocated(function('backup_helper_path_safe'),self.f.root).replace(' /usr ', ' '+str(self.f.root/'usr')+' ')
        for kind in ('absent','normal','mode','owner','directory','link','dangling'):
            with self.subTest(kind=kind):
                if target.is_symlink() or target.is_file(): target.unlink()
                elif target.is_dir(): target.rmdir()
                if kind == 'directory':
                    target.mkdir()
                elif kind in ('link','dangling'):
                    target.symlink_to(self.f.script if kind=='link' else 'missing')
                    # A stat through this symlink changes atime under relatime.
                    os.utime(target,(1,2),follow_symlinks=False)
                elif kind!='absent':
                    target.write_text('old')
                    target.chmod(0o750 if kind=='mode' else 0o755)
                    if kind=='owner': os.chown(target,1,1)
                before = target.lstat() if kind!='absent' else None
                result=subprocess.run(['bash','-c','msg_err() { echo "$*" >&2; };\n'+body+'\nbackup_helper_path_safe'],
                                      capture_output=True,text=True)
                self.assertEqual(result.returncode==0,kind in ('absent','normal'),result.stderr)
                if before:
                    self.assertEqual(target.lstat(), before)
                    self.assertEqual(target.lstat().st_atime_ns,before.st_atime_ns)
                    target.rmdir() if kind=='directory' else target.unlink()
                else:
                    self.assertFalse(target.exists())

    def test_pending_restore_blocks_all_locked_manager_changes(self):
        store = self.f.path('/var/backups/x-ui')
        store.mkdir(mode=0o700, parents=True)
        pending = store / '.restore-pending'
        pending.write_text('invalid journal fixture\n')
        pending.chmod(0o600)
        helper = self.f.path('/usr/local/bin/x-ui-backup')
        helper.parent.mkdir(parents=True)
        helper.write_bytes(self.f.script.read_bytes())
        helper.chmod(0o755)
        manager = self.f.root/'manager.sh'
        source = (ROOT/'x-ui-latest.sh').read_text()
        source = source.replace('/run/3x-ui-auto-nginx', str(self.f.root/'run/3x-ui-auto-nginx'))
        source = source.replace('/usr/local/bin/x-ui-backup', str(helper))
        source = source.replace('/usr/local/bin;', str(helper.parent)+';')
        source = source.replace('/usr/local ', str(helper.parent.parent)+' ')
        source = source.replace('/var/backups/x-ui', str(store))
        manager.write_text(source)
        shell = r"""
source "$1"
prepare_backup_helper() { echo MUTATED; }
check_os() { echo MUTATED; }
pin_project_source() { echo MUTATED; return 1; }
case "$2" in
    backup|restore|list) backup_action "$2" ;;
    vpm) vpm_menu <<< $'1\n1' ;;
    domains) change_domains_action ;;
    install) run_installation -install y ;;
    agh) enable_agh_updates ;;
esac
"""
        for command in ('backup', 'restore', 'vpm', 'domains', 'install', 'agh', 'list'):
            with self.subTest(command=command):
                result = subprocess.run(['bash', '-c', shell, 'fixture', str(manager), command],
                                        env=self.f.env, text=True, capture_output=True, timeout=15)
                self.assertNotIn('MUTATED', result.stdout)
                if command == 'list':
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn('Invalid or unreadable Restore journal', result.stderr)
                    self.assertIn(str(pending), result.stderr)
                    self.assertIn('Changes are blocked', result.stderr)
                self.assertEqual(pending.read_text(), 'invalid journal fixture\n')

    def test_real_concurrent_operation_pairs_and_nested_ownership(self):
        import itertools,signal
        # Every production mutating dispatcher calls the same boundary.
        from test_personal_backup import function
        self.assertIn('acquire_stack_lock',(ROOT/'x-ui-latest.sh').read_text().split('run_installation() (')[1].split('manager_menu()')[0])
        self.assertIn('acquire_stack_lock',(ROOT/'assets/backup/x-ui-backup.sh').read_text().split('main() {')[1])
        def dispatch(operation, hold):
            action=': > "$READYFILE"; read -r done' if hold else 'echo MUTATED'
            if operation in ('backup','restore'):
                return 'source "'+str(self.f.script)+'"; cmd_backup() { '+action+'; }; cmd_restore() { '+action+'; }; main '+operation
            library=(ROOT/'x-ui-latest.sh').read_text()
            library=library[:library.rindex('if [[ ${BASH_SOURCE[0]}')]
            library=library.replace('/run/3x-ui-auto-nginx',str(self.f.root)+'/run/3x-ui-auto-nginx')
            if operation=='domains':library=library.replace('/etc/x-ui/x-ui.db',str(self.f.path('/etc/x-ui/x-ui.db')))
            copy=self.f.root/'installer.sh';copy.write_text(library)
            if operation=='domains':
                return 'source "'+str(copy)+'"; check_os() { :; }; prepare_domains_tools() { '+action+'; return 1; }; change_domains_action'
            return 'source \"'+str(copy)+'\"; check_os() { :; }; check_cpu() { :; }; initialize_installation() { :; }; ip() { echo \"src 127.0.0.1\"; }; confirm_destructive_reinstall() { :; }; main() { '+action+'; }; run_installation -install y'
        for first,second in itertools.product(('backup','restore','install','domains'),repeat=2):
            with self.subTest(first=first,second=second):
                ready=self.f.root/'ready';ready.unlink(missing_ok=True)
                holder=subprocess.Popen(['bash','-c',dispatch(first,True),'fixture',str(ready)],
                                         stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={**os.environ,'READYFILE':str(ready)})
                try:
                    deadline=time.monotonic()+3
                    while not ready.exists() and holder.poll() is None and time.monotonic()<deadline:time.sleep(.01)
                    self.assertTrue(ready.exists())
                    other=subprocess.run(['bash','-c',dispatch(second,False)],capture_output=True,text=True)
                    self.assertEqual(other.returncode,75,other.stderr);self.assertNotIn('MUTATED',other.stdout)
                finally:holder.communicate('\n',timeout=5)
        # Real nested helper inherits fd 9; an independent open description cannot fake it.
        result=subprocess.run(['bash','-c',self.lock_script('acquire_stack_lock || exit $?; bash "$1" lock-check; exit $?'),
                               'fixture',str(self.f.script)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        # An environment flag never bypasses contention; no such input exists.
        result=subprocess.run(['bash','-c',self.lock_script('acquire_stack_lock || exit $?; bash "$1" lock-check 9>&-; exit $?'),
                               'fixture',str(self.f.script)],capture_output=True,text=True,env={**os.environ,'XUI_SKIP_LOCK':'1'})
        self.assertEqual(result.returncode,75,result.stderr)

    def test_lock_lasts_through_child_failure_and_is_released_by_kernel(self):
        ready=self.f.root/'ready'
        child=self.f.root/'child'
        child.write_text(self.lock_script('acquire_stack_lock || exit $?; : > "$1"; read -r done; exit 42'))
        proc=subprocess.Popen(['bash','-c',self.lock_script('acquire_stack_lock || exit $?; bash "$1" "$2"; exit $?'),
                               'fixture',str(child),str(ready)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        deadline=time.monotonic()+3
        while not ready.exists() and time.monotonic()<deadline:time.sleep(.01)
        self.assertTrue(ready.exists());proc.terminate();proc.wait(timeout=3)
        blocked=self.f.run_tool('lock-check');self.assertEqual(blocked.returncode,75,blocked.stderr)
        proc.stdin.write('\n');proc.stdin.flush();proc.stdin.close()
        # Wait for the inherited writer to finish without arbitrary readiness sleep.
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            result=self.f.run_tool('lock-check')
            if result.returncode==0:break
        self.assertEqual(result.returncode,0,result.stderr)
        proc.stdout.close();proc.stderr.close()

    def test_managed_state_actual_roles_partial_features_and_atomic_failure(self):
        import json,sqlite3
        from test_personal_backup import function
        from test_personal_xhttp import inbounds
        dbpath=self.f.path('/etc/x-ui/x-ui.db')
        with sqlite3.connect(dbpath) as db:
            db.execute('DROP TABLE inbounds');db.execute('DROP TABLE hosts')
            db.execute('CREATE TABLE inbounds(id INTEGER PRIMARY KEY,protocol,listen,port,stream_settings,share_addr_strategy,share_addr)')
            db.execute('CREATE TABLE hosts(inbound_id,address,port)')
            for key,name in (('webCertFile','fullchain.pem'),('webKeyFile','privkey.pem'),('subCertFile','fullchain.pem'),('subKeyFile','privkey.pem')):
                db.execute('UPDATE settings SET value=? WHERE key=?',('/root/cert/example.com/'+name,key))
            for iid,(role,row) in enumerate(inbounds(domain='example.com',reality_domain='reality.example.com').items(),20):
                db.execute('INSERT INTO inbounds VALUES(?,?,?,?,?,?,?)',(iid,row['protocol'],row['listen'],int(row['port']),row['stream_settings'],'',''))
                db.execute('INSERT INTO hosts VALUES(?,?,443)',(iid,'reality.example.com' if role=='hysteria2' else 'example.com'))
        code='CORE_RESULT=configured; PROJECT_SOURCE_SHA='+('a'*40)+'; domain=example.com; reality_domain=reality.example.com; XUIDB="$1"; VISION_RESULT=failed_rolled_back; AWG_RESULT=not_requested; AGH_RESULT=failed_unverified;\n'+function('write_managed_state')+'\nwrite_managed_state'
        result=subprocess.run(['bash','-c',code,'fixture',str(dbpath)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        marker=dbpath.parent/'auto-nginx-managed.json';old=marker.read_bytes();state=json.loads(old)
        self.assertEqual(set(state['inbound_roles']),{'reality','ws','grpc','xhttp','hysteria2'})
        self.assertTrue(all(i>=20 for i in state['inbound_roles'].values()))
        self.assertNotIn('update_contract',state)
        self.assertFalse(any(state['features'].values()));self.assertIsNone(state['domains']['vision'])
        self.assertEqual(marker.stat().st_mode&0o777,0o600)
        # Official 3x-ui normalizes native AWG stream_settings to the empty string.
        with sqlite3.connect(dbpath) as db:
            db.execute('INSERT INTO inbounds VALUES(?,?,?,?,?,?,?)',(777,'amneziawg','0.0.0.0',8443,'','custom','example.com'))
        native=subprocess.run(['bash','-c',code.replace('AWG_RESULT=not_requested','AWG_RESULT=configured'),'fixture',str(dbpath)],capture_output=True,text=True)
        self.assertEqual(native.returncode,0,native.stderr)
        native_state=json.loads(marker.read_bytes())
        self.assertTrue(native_state['features']['amneziawg']);self.assertEqual(native_state['inbound_roles']['amneziawg'],777)
        restored=subprocess.run(['bash','-c',code,'fixture',str(dbpath)],capture_output=True,text=True)
        self.assertEqual(restored.returncode,0,restored.stderr)
        self.assertEqual(marker.read_bytes(),old)
        with sqlite3.connect(dbpath) as db:
            db.execute('ALTER TABLE inbounds DROP COLUMN share_addr_strategy')
            db.execute('ALTER TABLE inbounds DROP COLUMN share_addr')
        legacy=subprocess.run(['bash','-c',code,'fixture',str(dbpath)],capture_output=True,text=True)
        self.assertEqual(legacy.returncode,0,legacy.stderr)
        self.assertEqual(marker.read_bytes(),old)
        fault="python3() { command python3 -c 'import os,sys; os.replace=lambda *a: (_ for _ in ()).throw(OSError(5,\"fixture\")); exec(sys.stdin.read())' \"${@:2}\"; };\n"
        result=subprocess.run(['bash','-c',fault+code,'fixture',str(dbpath)],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertEqual(marker.read_bytes(),old)
        self.assertFalse(list(marker.parent.glob('.managed-*')))
        with sqlite3.connect(dbpath) as db:db.execute("UPDATE hosts SET address='other.example' WHERE inbound_id=?",(state['inbound_roles']['ws'],))
        result=subprocess.run(['bash','-c',code,'fixture',str(dbpath)],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertEqual(marker.read_bytes(),old)

    def test_contract_matches_created_ids_and_keeps_diagnostics_private(self):
        from test_domains import DomainFixture
        from test_personal_backup import function
        fixture = DomainFixture(self.f.root/'contract')
        marker = fixture.p(fixture.module.MANIFEST)
        ctx = fixture.operation.discover()
        created = {role:[ctx['inbound_roles'][role], host['id']] for role,host in ctx['hosts'].items()}
        (fixture.root/'core-roles.json').write_text(json.dumps(created))
        command = function('write_managed_state') + '\nwrite_managed_state 1'
        env = dict(os.environ, CORE_RESULT='configured', PROJECT_SOURCE_SHA='a'*40, PANEL_STAGE=str(fixture.root),
                   XUIDB=str(fixture.p(fixture.module.DB)), domain=fixture.panel,reality_domain=fixture.reality,
                   diag_path='/fixture/', diag_token='fixture-private-token', mtr_backend_port='18081')
        result = subprocess.run(['bash','-eu','-c',command],env=env,capture_output=True)
        self.assertEqual(result.returncode,0)
        self.assertNotIn(env['diag_token'].encode(), result.stdout+result.stderr)
        state = json.loads(marker.read_bytes())
        self.assertEqual(state['update_contract'],1)
        self.assertEqual(state['host_roles'],{role:pair[1] for role,pair in created.items()})
        self.assertTrue(state['diagnostics'] == dict(diag_path=env['diag_path'],diag_token=env['diag_token'],mtr_backend_port=18081))
        self.assertEqual(state['install_options'], dict(adguard_dot=False,security=False))
        self.assertEqual((marker.stat().st_uid, marker.stat().st_gid, marker.stat().st_mode & 0o777),(0,0,0o600))

    def test_managed_state_allows_absent_ws_and_grpc_but_refuses_duplicates(self):
        from test_domains import DomainFixture
        from test_personal_backup import function

        write_state = function('write_managed_state')
        code = write_state + '\n' + '''
CORE_RESULT=configured
PROJECT_SOURCE_SHA=$2
domain=$3
reality_domain=$4
XUIDB=$1
write_managed_state
'''
        for missing in (('ws',), ('grpc',), ('ws', 'grpc')):
            with self.subTest(missing=missing):
                fixture = DomainFixture(self.f.root/('marker-'+'-'.join(missing)))
                db_path = fixture.p(fixture.module.DB)
                marker = fixture.p(fixture.module.MANIFEST)
                original_roles = json.loads(marker.read_text())['inbound_roles']
                fixture.remove_optional_transports(missing)
                marker.unlink()
                command = ['bash', '-c', code, 'fixture', str(db_path), 'a'*40, fixture.panel, fixture.reality]
                result = subprocess.run(command, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                expected = {name: iid for name, iid in original_roles.items() if name not in missing}
                saved = marker.read_bytes()
                self.assertEqual(json.loads(saved)['inbound_roles'], expected)
                self.assertEqual(marker.stat().st_mode & 0o777, 0o600)
                for name in {'ws', 'grpc'} & expected.keys():
                    with sqlite3.connect(db_path) as db:
                        db.row_factory = sqlite3.Row
                        duplicate = dict(db.execute('SELECT * FROM inbounds WHERE id=?', (expected[name],)).fetchone())
                        duplicate['id'] = 999
                        db.execute('INSERT INTO inbounds ('+','.join(duplicate)+') VALUES ('+
                                   ','.join('?' for _ in duplicate)+')', tuple(duplicate.values()))
                    result = subprocess.run(command, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('Ambiguous installed role: '+name, result.stderr)
                    self.assertEqual(marker.read_bytes(), saved)

    def test_compatible_backup_helper_is_refreshed_from_selected_source(self):
        from test_personal_backup import function, relocated
        lock=self.lock_script('acquire_stack_lock || exit $?')
        helpers='\n'.join(relocated(function(n),self.f.root) for n in
                         ('backup_helper_path_safe','backup_helper_compatible','install_backup_tool','prepare_backup_helper'))
        candidate=self.f.script
        old=self.f.path('/usr/local/bin/x-ui-backup')
        old.parent.mkdir(parents=True,exist_ok=True)
        old.write_bytes(candidate.read_bytes()+b'\n# older compatible helper\n')
        old.chmod(0o755)
        self.assertNotEqual(old.read_bytes(),candidate.read_bytes())
        setup=('ui_text() { printf "%s" "$1"; }; msg_err() { echo "$*" >&2; }; msg_warn() { echo "$*" >&2; }; '
               'pin_project_source() { PROJECT_SOURCE_SHA=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa; '
               'PROJECT_REF=$PROJECT_SOURCE_SHA; GITHUB_RAW=https://source.invalid/$PROJECT_SOURCE_SHA; }; '
               'curl() { command cp "$SOURCE_HELPER" "${@: -1}"; };')
        result=subprocess.run(['bash','-c',lock+'\n'+helpers+'\n'+setup+'\nprepare_backup_helper'],
                              capture_output=True,text=True,env={**os.environ,'SOURCE_HELPER':str(candidate)})
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(old.read_bytes(),candidate.read_bytes(),
                         'Compatible but outdated helper was not refreshed')

    def test_legacy_helper_upgrade_offline_reuse_download_and_replace_failure(self):
        from test_personal_backup import function, relocated
        # Keep the real /proc view in the common lock routine.
        lock=self.lock_script('acquire_stack_lock || exit $?')
        helpers='\n'.join(relocated(function(n),self.f.root) for n in
                         ('backup_helper_path_safe','backup_helper_compatible','install_backup_tool','prepare_backup_helper'))
        old=self.f.path('/usr/local/bin/x-ui-backup');old.parent.mkdir(parents=True,exist_ok=True)
        old.write_text('#!/bin/bash\nexit 0\n');old.chmod(0o755);original=old.read_bytes()
        # Candidate is the actual relocated utility, not a mocked capability string.
        candidate=self.f.script
        setup='ui_text() { printf "%s" "$1"; }; msg_err() { echo "$*" >&2; }; msg_warn() { echo "$*" >&2; }; pin_project_source() { GITHUB_RAW=https://source.invalid/exact; };\n'
        def invoke(extra):
            return subprocess.run(['bash','-c',lock+'\n'+helpers+'\n'+setup+extra+'\nprepare_backup_helper'],capture_output=True,text=True)
        failed=invoke('curl() { return 22; };')
        self.assertNotEqual(failed.returncode,0);self.assertEqual(old.read_bytes(),original)
        download='curl() { command cp "'+str(candidate)+'" "${@: -1}"; };'
        failed=invoke(download+'\nmv() { return 1; };')
        self.assertNotEqual(failed.returncode,0);self.assertEqual(old.read_bytes(),original)
        result=invoke(download)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(old.read_bytes(),candidate.read_bytes())
        # No needless replacement when the downloaded helper is unchanged.
        result=invoke(download+'\nmv() { echo UNEXPECTED_REPLACE >&2; return 1; };')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotIn('UNEXPECTED_REPLACE',result.stderr)
        # Offline emergency Restore/Backup can use the already compatible helper.
        result=invoke('curl() { return 22; };')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('installed compatible version',result.stderr)
        result=invoke('pin_project_source() { return 69; }; curl() { echo UNEXPECTED_DOWNLOAD >&2; return 22; };')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertNotIn('UNEXPECTED_DOWNLOAD',result.stderr)
        # A source-verification mismatch is not treated as an offline condition.
        result=invoke('pin_project_source() { return 1; }; curl() { echo UNEXPECTED_DOWNLOAD >&2; return 22; };')
        self.assertNotEqual(result.returncode,0)
        self.assertNotIn('UNEXPECTED_DOWNLOAD',result.stderr)
        bad=self.f.root/'invalid-helper';bad.write_text('#!/bin/bash\nif malformed\n')
        result=invoke('curl() { command cp "'+str(bad)+'" "${@: -1}"; };')
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(old.read_bytes(),candidate.read_bytes())
        # A failed replacement is not hidden by the installed helper.
        old.write_bytes(candidate.read_bytes()+b'\n# stale revision\n')
        stale=old.read_bytes()
        result=invoke(download+'\nmv() { return 1; };')
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(old.read_bytes(),stale)

    def test_legacy_running_peer_and_unsafe_lock_target(self):
        script=self.f.root/'x-ui-backup';ready=self.f.root/'ready'
        script.write_text(': > "$2"; read -r done\n')
        peer=subprocess.Popen(['bash',str(script),'backup',str(ready)],stdin=subprocess.PIPE)
        try:
            deadline=time.monotonic()+3
            while not ready.exists() and time.monotonic()<deadline:time.sleep(.01)
            result=self.f.run_tool('lock-check');self.assertEqual(result.returncode,75,result.stderr)
        finally:peer.communicate(b'\n',timeout=3)
        path=self.f.root/'run/3x-ui-auto-nginx/operation.lock';path.unlink()
        foreign=self.f.root/'foreign';foreign.write_text('untouched')
        path.symlink_to(foreign)
        result=self.f.run_tool('lock-check');self.assertNotEqual(result.returncode,0)
        self.assertEqual(foreign.read_text(),'untouched');self.assertTrue(path.is_symlink())
