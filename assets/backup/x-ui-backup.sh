#!/usr/bin/env bash
# 3X-UI AUTO NGINX - https://github.com/xPROMSx/3x-ui-auto-nginx
# Copyright (C) 2026 xPROMSx contributors
# Material added by xPROMSx contributors is licensed GPL-3.0-only; inherited material keeps its authors' rights (see THIRD_PARTY_NOTICES.md).
# Additional attribution terms (GPL-3.0 section 7) apply to material added by xPROMSx contributors: see docs/NOTICE.md

# Managed 3x-ui Auto Nginx backup: same-host rollback or clean-host recovery, same OS/arch.
# Usage: x-ui-backup {backup [--json]|inspect <archive>|restore <archive>|recover-restore|extract <archive> <new-directory>|list|update-hooks}
set -Eeuo pipefail
umask 077

BACKUP_STORE=/var/backups/x-ui
DB=/etc/x-ui/x-ui.db
XRAY_DIR=/usr/local/x-ui/bin
SYSCTL_FILE=/etc/sysctl.d/99-3x-ui-pro.conf
XHTTP_SOCKET=/dev/shm/uds2023.sock
LEGACY_CERTBOT_CRON='@monthly certbot renew --non-interactive --pre-hook "systemctl stop nginx" --post-hook "systemctl start nginx" > /dev/null 2>&1'
PACKAGES=(nginx-full certbot sqlite3 curl wget jq ufw
          netcat-openbsd mtr-tiny python3 python3-configobj python3-cryptography libcap2-bin ca-certificates openssl procps iproute2 tar gzip tzdata)
RUNTIME_PATHS=(/etc/x-ui /usr/local/x-ui /usr/bin/x-ui)
TREE_PATHS=(/opt/AdGuardHome /etc/nginx /etc/letsencrypt /root/cert /usr/local/lib/3x-ui-pro
            /var/www/html /var/www/subpage)
XUI_SANDBOX=/etc/systemd/system/x-ui.service.d/10-xui-sandbox.conf
EXTRA_PATHS=(/etc/systemd/system/x-ui.service /etc/systemd/system/mtr-backend.service
             /var/www/diagnostics/index.html /var/www/diagnostics/speedtest.js
             /var/www/diagnostics/speedtest_worker.js "$SYSCTL_FILE")
REQUIRED_PATHS=("$DB" /usr/local/x-ui/x-ui /usr/bin/x-ui /etc/nginx/nginx.conf
                /etc/letsencrypt /etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx /usr/local/lib/3x-ui-pro/mtr-backend.py
                /var/www/html /var/www/subpage "${EXTRA_PATHS[@]:0:5}")
STAGING= OUTPUT= STAGE=preflight
BACKUP_FINISHED=0 RESUME_XUI=0 APT_UPDATED=0
RESUME_CERTBOT_TIMER=0
RESUME_AGH=0 ADGUARD_HOME=false AGH_ARCH=
RESTORE_RECOVERY=0 RESTORE_AGH_UNTOUCHED=0 BACKUP_TRACKING=0 ROLLBACK_DIR=
RESTORE_SERVICES=(x-ui mtr-backend AdGuardHome nginx certbot.timer)
# Diagnostics is one rollback tree. Its three archive members are not separate rollback steps.
RESTORE_PATHS=("${RUNTIME_PATHS[@]}" "${TREE_PATHS[@]}" "${EXTRA_PATHS[@]:0:2}" "$SYSCTL_FILE"
               /etc/systemd/system/AdGuardHome.service /var/www/acme/.well-known/acme-challenge /var/www/diagnostics)
declare -A OLD_ACTIVE=() OLD_ENABLED=()
declare -A RESTORED_ACTIVE=() RESTORED_ENABLED=()
BACKUP_SERVICE_STATES= RESTORE_DOT_WARNING= BACKUP_ENABLED=''

stage() { STAGE=$*; printf '\n==> %s\n' "$*"; }
ok()    { printf '[OK] %s\n' "$*"; }
warn()  { printf '[WARN] %s\n' "$*" >&2; }
die()   { printf '[FAIL] %s\n' "$*" >&2; exit 1; }
RULE='============================================================'
# Colour only on a terminal, the same rule as msg_* in x-ui-latest.sh: paint FD ANSI-CODE TEXT. 38;5;208 is orange.
paint() {
    if [[ -t $1 && ${TERM:-dumb} != dumb && ! ${NO_COLOR+x} ]]; then printf '\e[%sm%s\e[0m' "$2" "$3"; else printf '%s' "$3"; fi
}
# Text between rules wraps by words to the rule width, counted in characters (UTF-8 under any LC_ALL).
# A word longer than the line (a path, a URL) stays whole. Without python3 the text is printed unwrapped.
wrap_rule() {
    printf '%s' "$1" | python3 -I -c 'import sys, textwrap
out = []
for line in sys.stdin.buffer.read().decode("utf-8", "replace").rstrip("\n").split("\n"):
    body = line.lstrip(" "); indent = line[:len(line) - len(body)]
    out.append(textwrap.fill(body, 60, initial_indent=indent, subsequent_indent=indent, break_long_words=False, break_on_hyphens=False))
sys.stdout.buffer.write(("\n".join(out) + "\n").encode())' 2>/dev/null || printf '%s\n' "$1"
}
# paint_wrapped FD ANSI-CODE TEXT: wrapped text, every line coloured separately.
paint_wrapped() {
    local line
    while IFS= read -r line; do
        [[ -z "$line" ]] || paint "$1" "$2" "$line"; printf '\n'
    done < <(wrap_rule "$3")
}
# Red [FAIL] between rules; the caller prints the body and the closing rule.
fail_frame() { printf '\n%s\n  ' "$RULE"; paint 2 '1;31' '[FAIL]'; printf '\n%s\n' "$RULE"; }
# Refusal block: red [FAIL] between rules, then the orange text, Russian and English separated by an empty line.
refusal_block() {
    { fail_frame; paint_wrapped 2 '38;5;208' "$1"; printf '\n'; paint_wrapped 2 '38;5;208' "$2"; printf '%s\n' "$RULE"; } >&2
}
die_block() { refusal_block "$@"; exit 1; }
require_root() { [[ $EUID -eq 0 ]] || die 'Run x-ui-backup as root.'; }

cleanup() {
    local result=$?
    trap - EXIT ERR
    if [[ ${1:-} == restore && -z $ROLLBACK_DIR ]] && (( result )); then
        if [[ ${XUI_RESTORE_LANG:-en} == ru ]]; then
            warn 'Данные проекта не изменены. Папка восстановления не создавалась.'
        else
            warn 'Restore stopped before replacing project data. No recovery directory was created.'
        fi
    fi
    if (( RESTORE_RECOVERY )); then
        # Retain the original restore failure even when recovery succeeds.
        result=1
        set +e
        finish_pending_restore "$BACKUP_STORE/.restore-pending" failure ||
            warn_restore_blocked "$BACKUP_STORE/.restore-pending"
        RESUME_CERTBOT_TIMER=0
    fi
    if (( result )) && [[ -n $ROLLBACK_DIR && -d $ROLLBACK_DIR ]]; then
        local label
        if [[ -f $ROLLBACK_DIR/ready ]]; then
            label='Private recovery directory'
            [[ ${XUI_RESTORE_LANG:-en} != ru ]] || label='Папка восстановления'
        else
            label='Incomplete recovery directory'
            [[ ${XUI_RESTORE_LANG:-en} != ru ]] || label='Папка восстановления неполная'
        fi
        warn "$label: $ROLLBACK_DIR"
    fi
    if (( BACKUP_TRACKING )); then finish_backup_pauses || result=1; fi
    if [[ -n "$OUTPUT" ]] && (( ! BACKUP_FINISHED )); then
        rm -f -- "$OUTPUT" || { warn 'Cannot remove incomplete archive'; result=1; }
    fi
    if [[ -n "$STAGING" ]]; then
        rm -rf -- "$STAGING" || { warn 'Cannot remove private staging directory'; result=1; }
    fi
    exit "$result"
}

cleanup_adguard() {
    # Only the upstream-generated project unit is owned here; never run an old binary.
    if systemctl cat AdGuardHome >/dev/null 2>&1 || systemctl is-active --quiet AdGuardHome 2>/dev/null; then
        local fragment
        fragment=$(systemctl show -p FragmentPath --value AdGuardHome) || return 1
        [[ "$fragment" == /etc/systemd/system/AdGuardHome.service ]] || return 1
        systemctl stop AdGuardHome && systemctl disable AdGuardHome || return 1
        systemctl is-active --quiet AdGuardHome && return 1
        rm -f /etc/systemd/system/AdGuardHome.service || return 1
        systemctl daemon-reload || return 1
    fi
    rm -rf /opt/AdGuardHome || return 1
    rm -f /etc/nginx/snippets/adguard.conf /etc/nginx/snippets/x-ui-auto-optional/adguard.conf || return 1
    rm -f /usr/local/lib/3x-ui-pro/managed-adguard.sh
}

load_adguard_backup_state() {
    ADGUARD_HOME=false
    if [[ -e /opt/AdGuardHome || -e /etc/systemd/system/AdGuardHome.service ||
          -e /etc/nginx/snippets/adguard.conf || -e /etc/nginx/snippets/x-ui-auto-optional/adguard.conf ||
          -e /usr/local/lib/3x-ui-pro/managed-adguard.sh ]] ||
       systemctl is-active --quiet AdGuardHome 2>/dev/null || systemctl is-enabled --quiet AdGuardHome 2>/dev/null; then
        [[ -f /usr/local/lib/3x-ui-pro/managed-adguard.sh && ! -L /usr/local/lib/3x-ui-pro/managed-adguard.sh &&
           -f /etc/nginx/snippets/x-ui-auto-optional/adguard.conf && ! -e /etc/nginx/snippets/adguard.conf ]] || die 'Partial AdGuard Home state.'
        # Keep the embedded definitions authoritative through recovery.
        local AGH_DIR=/opt/AdGuardHome
        agh_config && agh_unit || die 'AdGuard Home configuration/service contract is invalid.'
        matches_agh_snippet /etc/nginx/snippets/x-ui-auto-optional/adguard.conf ||
            die 'AdGuard Home nginx state is inconsistent.'
        [[ "$AGH_ARCH" == "$ARCH" ]] || die 'AdGuard Home architecture does not match the host.'
        ADGUARD_HOME=true
    fi
}

check_python_dependencies() {
    python3 -c 'import configobj, cryptography' || die 'Required Python modules are unavailable: configobj, cryptography.'
}

pause_certbot_timer() {
    local timer_state service_state
    timer_state=$(systemctl is-active certbot.timer) || :
    case "$timer_state" in
        active) RESUME_CERTBOT_TIMER=1 ;;
        inactive|failed) ;;
        *) die 'Cannot determine certbot.timer state; retry after checking systemd.' ;;
    esac
    if (( RESUME_CERTBOT_TIMER )); then
        if (( BACKUP_TRACKING )); then write_restore_phase backup || die 'Cannot save certbot.timer state.'; fi
        systemctl stop certbot.timer || die 'Cannot pause certbot.timer.'
        timer_state=$(systemctl is-active certbot.timer) || :
        [[ $timer_state == inactive || $timer_state == failed ]] || die 'Cannot confirm certbot.timer stopped.'
    fi
    service_state=$(systemctl is-active certbot.service) || :
    case "$service_state" in
        inactive|failed) ;;
        *) die 'Certbot renewal is running or its state is unknown. No certificate state was copied or replaced; retry after it finishes.' ;;
    esac
}

finish_backup_pauses() {
    local pending="$BACKUP_STORE/.restore-pending"
    # A failed return must stay pending for explicit recovery, not another
    # attempt from the EXIT handler of this same Backup.
    BACKUP_TRACKING=0
    if [[ -e $pending ]] || (( RESUME_XUI || RESUME_AGH || RESUME_CERTBOT_TIMER )); then
        finish_pending_restore "$pending" || { warn_restore_blocked "$pending" Backup; return 1; }
    fi
}

prepare_store() {
    [[ ! -L "$BACKUP_STORE" ]] || die 'Backup store must not be a symlink.'
    mkdir -p "$BACKUP_STORE"
    chown root:root "$BACKUP_STORE"
    chmod 0700 "$BACKUP_STORE"
    STAGING=$(mktemp -d "$BACKUP_STORE/.${1}-XXXXXX")
}

host_identity() {
    # os-release is trusted local OS state, never taken from the archive.
    . /etc/os-release
    OS_ID=$ID OS_VERSION=$VERSION_ID
    ARCH=$(dpkg --print-architecture)
    case "$OS_ID:$OS_VERSION" in
        ubuntu:24.04|ubuntu:26.04|debian:13) ;;
        *) die 'Supported OS: Ubuntu 24.04/26.04 or Debian 13.' ;;
    esac
}

# apt-get that waits for the apt/dpkg locks (a fresh VPS updates itself for 10-60 minutes).
# Without DPkg::Lock::Timeout every lock (lists, dpkg frontend, dpkg) fails at once with
# "Could not get lock" in LC_ALL=C, so one 10 s retry loop covers all of them and the user sees
# one block instead of apt's raw errors. apt output is shown only on failure, once, in a [FAIL] frame.
# Usage: apt_wait_run PACKAGES COMMAND ARGS... (PACKAGES is the list named in that frame).
apt_wait_run() {
    local packages=$1 command=$2 log status waits=0 locked
    shift 2
    log=$(mktemp) || return 1
    while :; do
        status=0 locked=0
        LC_ALL=C DEBIAN_FRONTEND=noninteractive apt-get "$command" "$@" > "$log" 2>&1 || status=$?
        (( status )) && grep -Eq 'Could not get lock|Unable to acquire.*lock' "$log" && locked=1
        (( locked && waits < 360 )) || break
        (( waits )) || apt_wait_notice
        (( ++waits % 6 )) || wrap_rule "$(printf 'Ожидание конца обновления: %d из 60 мин. Не перезагружайте сервер.\nWaiting for the system update: %d of 60 min. Do not reboot the server.' $((waits / 6)) $((waits / 6)))"
        sleep 10
    done
    if (( status )); then
        { fail_frame
          if (( locked )); then
              paint_wrapped 2 '38;5;208' 'Сервер всё ещё занят обновлением системы. Данные проекта не изменены. Подождите и запустите Restore снова, не перезагружая сервер.'
              printf '\n'
              paint_wrapped 2 '38;5;208' 'The server is still busy with a system update. Project data has not been changed. Wait and run Restore again without rebooting the server.'
              printf '\n'
          fi
          wrap_rule "Пакеты / Packages: $packages"
          printf '%s\n%s\n' "$(< "$log")" "$RULE"; } >&2
    fi
    rm -f "$log"
    if (( waits && ! status )); then
        paint 1 '1;32' $'[OK] Обновление системы завершено. Продолжаю Restore.\n[OK] System update finished. Continuing Restore.'; printf '\n'
    fi
    return "$status"
}

apt_wait_notice() {
    printf '\n%s\n' "$RULE"
    paint_wrapped 1 '1;38;5;167' $'  СЕРВЕР УСТАНАВЛИВАЕТ ОБНОВЛЕНИЯ СИСТЕМЫ\n  SERVER IS INSTALLING SYSTEM UPDATES'
    printf '%s\n\n' "$RULE"
    paint_wrapped 1 '1;33' $'Свежий сервер сам обновляется сразу после первого запуска. Это может занять от 10 до 60 минут.
Restore продолжится автоматически, когда обновление закончится. Данные ещё не восстанавливались.
НЕ ПЕРЕЗАГРУЖАЙТЕ и не выключайте сервер - это может сломать систему.
Можно безопасно отменить по Ctrl+C и запустить Restore позже.

A fresh server updates itself right after the first start. This can take 10-60 minutes.
Restore will continue automatically when the update finishes. No data has been restored yet.
DO NOT reboot or power off the server - this can break the system.
You can safely cancel with Ctrl+C and run Restore later.'
}

install_missing_packages() {
    local package status missing=()
    for package in "$@"; do
        status=$(dpkg-query -W -f='${Status}' "$package" 2>/dev/null) || status=
        [[ "$status" == 'install ok installed' ]] || missing+=("$package")
    done
    if (( ${#missing[@]} )); then
        stage 'Установка нужных программ / Installing required packages'
        if (( ! APT_UPDATED )); then
            apt_wait_run "${missing[*]}" update -qq || die 'Cannot update package lists; managed files have not been replaced.'
            APT_UPDATED=1
        fi
        apt_wait_run "${missing[*]}" install -y --no-install-recommends "${missing[@]}" ||
            die 'Dependency installation failed; managed files have not been replaced.'
        paint 1 '1;32' '[OK] Программы установлены / Packages installed'; printf '\n'
    fi
}

quick_check() {
    local result
    [[ -f "$1" && ! -L "$1" ]] || die 'SQLite database is missing or is a symlink.'
    result=$(sqlite3 "$1" 'PRAGMA quick_check;' 2>/dev/null) || die 'SQLite quick_check failed.'
    [[ "$result" == ok ]] || die 'SQLite quick_check found database corruption.'
    ok 'SQLite database is consistent'
}

# Validate before extraction. Only managed paths and their parent directories are
# accepted; links cannot redirect extraction or target arbitrary OS/security files.
validate_archive() {
    local -a runner=()
    if [[ ${2:-restore} == extract || ${2:-restore} == client-db ]]; then runner=(exec)
    elif [[ ${2:-restore} == inspect ]]; then
        gzip -t -- "$1" 2>/dev/null || die 'Archive gzip integrity check failed.'
    else gzip -t -- "$1" || die 'Archive gzip integrity check failed.'; fi
    "${runner[@]}" python3 - "$1" "${2:-restore}" "${3:-}" "$DB" "$XRAY_DIR" "${REQUIRED_PATHS[@]}" -- \
        "${RUNTIME_PATHS[@]:0:2}" "${TREE_PATHS[@]}" -- \
        /usr/bin/x-ui "${EXTRA_PATHS[@]}" "$XUI_SANDBOX" <<'PY'
import errno, gzip, ipaddress, json, os, posixpath, re, shutil, signal, stat, sys, tarfile
from contextlib import contextmanager
from pathlib import PurePosixPath
archive, mode, output, db, xray_dir, *paths = sys.argv[1:]
split = paths.index('--')
required, paths = paths[:split], paths[split + 1:]
split = paths.index('--')
trees = [p.lstrip('/') for p in paths[:split]]
files = [p.lstrip('/') for p in paths[split + 1:]]
allowed = trees + files
required = ['files/' + p.lstrip('/') for p in required]
db_member = 'files/' + db.lstrip('/')
class ArchiveError(ValueError):
    pass

def fail(message):
    raise ArchiveError(message)
def clean(name):
    if name.startswith('./'):
        name = name[2:]
    name = name.rstrip('/')
    if not name or name.startswith('/') or any(ord(c) < 32 for c in name):
        fail('Unsafe archive member name')
    if any(p in ('', '.', '..') for p in name.split('/')):
        fail('Unsafe archive member path')
    return name
def managed(path):
    return path in files or any(path == p or path.startswith(p + '/') for p in trees)
def permitted(name, directory):
    if name == 'meta.json':
        return not directory
    if name == 'files':
        return directory
    if not name.startswith('files/'):
        return False
    path = name[6:]
    return managed(path) or (directory and any(p.startswith(path + '/') for p in allowed))
# Recovery uses only ordinary file streams. Never resolve archived links or modes.
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
def trusted_output_parent(fd):
    info = os.fstat(fd)
    # Only root/current UID may rename entries. Sticky shared parents (e.g. /tmp)
    # protect our entries too; a non-sticky writable ancestor does not.
    if info.st_uid not in (0, os.geteuid()) or (info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX):
        fail('Untrusted output ancestor: use directories owned by root/current user without shared write access, or sticky parents')
@contextmanager
def directory(base, parts, create=False, owned=None, trusted_parents=False):
    fd = os.dup(base)
    try:
        if trusted_parents:
            trusted_output_parent(fd)
        for part in parts:
            created = False
            if create:
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                    created = True
                except FileExistsError:
                    pass
            child = os.open(part, DIRECTORY_FLAGS, dir_fd=fd)
            if created:
                info = os.fstat(child)
                owned.add((info.st_dev, info.st_ino))
            os.close(fd)
            fd = child
            if trusted_parents:
                trusted_output_parent(fd)
        yield fd
    finally:
        os.close(fd)

def extract_files(tar, members, target, report=True):
    target = os.path.abspath(target)
    parts = PurePosixPath(target).parts[1:]
    if not parts:
        fail('Output must be a new directory')
    base = os.open('/', DIRECTORY_FLAGS)
    files_written = links_skipped = 0
    owned = set()
    try:
        # Pin each ancestor and refuse symlinks, including in the user output path.
        with directory(base, parts[:-1], trusted_parents=True) as parent:
            fd = None
            complete = False
            try:
                os.mkdir(parts[-1], 0o700, dir_fd=parent)  # Atomic refusal if it exists.
                opened = os.open(parts[-1], DIRECTORY_FLAGS, dir_fd=parent)
                try:
                    identity = os.fstat(opened)
                    if identity.st_uid != os.geteuid() or stat.S_IMODE(identity.st_mode) != 0o700:
                        fail('Output directory must be owned by the current user with mode 0700')
                    fd = opened  # Only a trusted private root may be written to or cleaned.
                finally:
                    if fd is None:
                        os.close(opened)
                for name, member in members.items():
                    if member.issym() or member.islnk():
                        links_skipped += 1
                        continue
                    path = PurePosixPath(name).parts
                    if member.isdir():
                        with directory(fd, path, create=True, owned=owned):
                            pass
                        continue
                    with directory(fd, path[:-1], create=True, owned=owned) as destination:
                        file_fd = os.open(path[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                          0o600, dir_fd=destination)
                        info = os.fstat(file_fd)
                        owned.add((info.st_dev, info.st_ino))
                        with os.fdopen(file_fd, 'wb') as out, tar.extractfile(member) as source:
                            shutil.copyfileobj(source, out, 1024 * 1024)
                    files_written += 1
                with directory(base, parts) as current_fd:
                    current = os.fstat(current_fd)
                if (current.st_dev, current.st_ino) != (identity.st_dev, identity.st_ino):
                    fail('Output directory changed during extraction')
                complete = True
            finally:
                if fd is not None:
                    try:
                        if not complete:
                            # Clean through the pinned private root, never a replaced output path.
                            for _, dirs, files, child_fd in os.fwalk('.', topdown=False, follow_symlinks=False, dir_fd=fd):
                                for name in files:
                                    info = os.stat(name, dir_fd=child_fd, follow_symlinks=False)
                                    if (info.st_dev, info.st_ino) in owned:
                                        os.unlink(name, dir_fd=child_fd)
                                for name in dirs:
                                    info = os.stat(name, dir_fd=child_fd, follow_symlinks=False)
                                    if (info.st_dev, info.st_ino) not in owned:
                                        continue
                                    if stat.S_ISLNK(info.st_mode):
                                        os.unlink(name, dir_fd=child_fd)
                                    else:
                                        try:
                                            os.rmdir(name, dir_fd=child_fd)
                                        except OSError as exc:
                                            if exc.errno not in (errno.ENOTEMPTY, errno.EEXIST):
                                                raise
                            current = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
                            if (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino):
                                os.rmdir(parts[-1], dir_fd=parent)
                    finally:
                        os.close(fd)
    finally:
        os.close(base)
    if report:
        print('Extracted data: ' + target)
        print('Files: ' + str(files_written))
        print('Skipped links: ' + str(links_skipped))
        print('WARNING: Data contains secrets and private keys; keep it private.')

if mode in ('extract', 'client-db'):
    def interrupted(signum, frame):
        raise InterruptedError('Recovery extraction interrupted')
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
try:
    with open(archive, 'rb') as raw, gzip.GzipFile(fileobj=raw) as compressed, \
            tarfile.open(fileobj=compressed, mode='r:') as tar:
        agh_tree = '/opt/AdGuardHome'.lstrip('/')
        agh_helper = '/usr/local/lib/3x-ui-pro/managed-adguard.sh'.lstrip('/')
        agh_snippet = '/etc/nginx/snippets/x-ui-auto-optional/adguard.conf'.lstrip('/')
        if mode != 'extract':
            metadata = tar.getmember('meta.json')
            if not metadata.isfile() or metadata.size > 16384:
                fail('Invalid metadata file')
            meta = json.load(tar.extractfile(metadata))
            if isinstance(meta, dict) and type(meta.get('format_version')) is int and meta['format_version'] == 2:
                fail('Legacy backup format 2 is not supported by this release. Restore it with the matching older x-ui-backup version.')
            if not isinstance(meta, dict):
                fail('Metadata must be an object')
            if type(meta.get('adguard_home')) is not bool:
                fail('Missing boolean adguard_home metadata')
            if 'service_states' in meta:
                states = meta['service_states']
                services = {'x-ui', 'nginx', 'mtr-backend', 'certbot.timer'}
                if meta['adguard_home']: services.add('AdGuardHome')
                if not isinstance(states, dict) or set(states) != services:
                    fail('Invalid service-state metadata: expected managed services only')
                for state in states.values():
                    if (not isinstance(state, dict) or set(state) != {'active', 'enabled'} or
                        state['active'] not in ('active', 'inactive', 'failed') or type(state['enabled']) is not bool):
                        fail('Invalid service-state metadata: expected active/inactive/failed and boolean enabled')
            if meta['adguard_home']:
                version = meta.get('adguard_version')
                if (not isinstance(version, str) or not re.fullmatch(r'v[0-9]+\.[0-9]+\.[0-9]+', version) or
                        tuple(map(int, version[1:].split('.'))) < (0, 107, 79) or
                        meta.get('adguard_arch') not in ('amd64', 'arm64') or meta['adguard_arch'] != meta.get('arch')):
                    fail('Invalid AdGuard Home release metadata')
                required += ['files/' + p for p in (agh_tree, agh_tree + '/AdGuardHome', agh_tree + '/AdGuardHome.yaml', agh_tree + '/managed.json', agh_helper, agh_snippet)]
                if version != 'v0.107.79':
                    required += ['files/' + agh_tree + '/AdGuardHome.sig', 'files/' + agh_tree + '/AdGuardHome-public.gpg']
        members = {}
        for member in tar:
            name = clean(member.name)
            if mode != 'extract' and not meta['adguard_home'] and (name == 'files/' + agh_tree or name.startswith('files/' + agh_tree + '/') or name in ('files/' + agh_helper, 'files/' + agh_snippet)):
                fail('AdGuard Home state prohibited when metadata is false')
            if name.startswith('files/' + agh_tree + '/') and not (member.isfile() or member.isdir()):
                fail('AdGuard Home tree cannot contain archive links')
            if name in ('files/' + agh_helper, 'files/' + agh_snippet) and not member.isfile():
                fail('AdGuard Home helper/snippet must be regular files')
            if name == 'files/etc/systemd/system/AdGuardHome.service':
                fail('AdGuard Home service must be recreated, not archived')
            if name in members or not permitted(name, member.isdir()):
                fail('Unexpected or duplicate archive member')
            if name.startswith('files/') and name[6:] in files and not member.isfile():
                fail('Managed files must be regular files')
            if name.startswith('files/') and name[6:] in trees and not member.isdir():
                fail('Managed trees must be directories')
            if not (member.isdir() or member.isfile() or member.issym() or member.islnk()):
                fail('Special files are not allowed in backups')
            members[name] = member
        for name, member in members.items():
            for parent in PurePosixPath(name).parents:
                other = members.get(str(parent))
                if other and not other.isdir():
                    fail('Archive member traverses a non-directory')
            if member.issym():
                if not name.startswith('files/') or name[6:] in allowed:
                    fail('Managed roots must not be symbolic links')
                if any(ord(c) < 32 for c in member.linkname):
                    fail('Unsafe symbolic link')
                target = posixpath.normpath(posixpath.join('/' + posixpath.dirname(name[6:]), member.linkname))
                if not (managed(target.lstrip('/')) or target.startswith('/usr/share/nginx/modules-available/')
                        or target.startswith('/usr/lib/nginx/modules/')):
                    fail('Symbolic link points outside managed state')
            if member.islnk():
                target = members.get(clean(member.linkname))
                if not target or not target.isfile():
                    fail('Invalid hard link')
        if mode in ('extract', 'client-db'):
            # tar stops at its end marker; still validate the entire gzip stream/CRC.
            while compressed.read(1024 * 1024):
                pass
        if mode == 'extract':
            extract_files(tar, members, output)
        else:
            for name in ['meta.json', *required]:
                if name not in members:
                    fail('Archive is missing required managed state')
                if name in required and not (members[name].isdir() if name[6:] in trees else members[name].isfile()):
                    fail('Required managed state has the wrong file type')
            for name in ('meta.json', db_member):
                if not members[name].isfile():
                    fail('Metadata and DB must be regular files')
            xray_prefix = 'files/' + xray_dir.lstrip('/') + '/xray-linux-'
            if not any(name.startswith(xray_prefix) and member.isfile() and member.mode & 0o111
                       for name, member in members.items()):
                fail('Archive is missing the Xray executable')
            if members['meta.json'].size > 16384:
                fail('Unexpected metadata size')
            meta = json.load(tar.extractfile(members['meta.json']))
            if not isinstance(meta, dict):
                fail('Metadata must be an object')
            keys = ('created', 'hostname', 'os_id', 'os_version', 'arch', 'x_ui_version', 'xray_version', 'source_ipv4')
            if type(meta.get('format_version')) is not int or meta['format_version'] != 3:
                fail('Unsupported backup format; expected format_version=3')
            if any(not isinstance(meta.get(k), str) for k in keys):
                fail('Incomplete backup metadata')
            if meta['source_ipv4']:
                ipaddress.IPv4Address(meta['source_ipv4'])
            if mode == 'client-db':
                selected = {db_member: members[db_member]}
                wal = db_member + '-wal'
                if wal in members:
                    if not members[wal].isfile():
                        fail('SQLite WAL must be a regular file')
                    selected[wal] = members[wal]
                # SQLite rebuilds the shared-memory index in private staging.
                extract_files(tar, selected, output, report=False)
            elif mode == 'inspect':
                # JSON encoding escapes all terminal control characters. No private fields.
                print(json.dumps({key: meta[key] for key in (
                    'format_version','os_id','os_version','arch','created','x_ui_version',
                    'xray_version','adguard_home','service_states') if key in meta}, ensure_ascii=True))
except (ValueError, OSError, EOFError, tarfile.TarError, KeyError, UnicodeError) as exc:
    label = 'Recovery extraction failed' if mode == 'extract' else 'Invalid or unsafe backup archive'
    # Parsing errors can include private archive values.
    detail = type(exc).__name__ if mode == 'client-db' and not isinstance(exc, ArchiveError) else str(exc)
    print('[FAIL] ' + label + ': ' + detail, file=sys.stderr)
    sys.exit(1)
PY
}

current_ipv4() {
    local candidate octet valid=1
    candidate=$(ip -4 route get 8.8.8.8 2>/dev/null | awk '{for(i=1;i<NF;i++) if($i=="src") {print $(i+1); exit}}') || candidate=
    if [[ ! "$candidate" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]; then
        candidate=$(curl -4fsS --connect-timeout 5 --max-time 10 https://ipv4.icanhazip.com 2>/dev/null) || candidate=
    fi
    [[ "$candidate" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || return 1
    for octet in ${candidate//./ }; do
        (( 10#$octet <= 255 )) || valid=0
    done
    (( valid )) || return 1
    printf '%s\n' "$candidate"
}

# The existing nginx tree is portable except for neighbors of our DoT fragment.
copy_nginx_without_dot_dir() {
    # Match cp -a for local rollback snapshots, including permission metadata.
    local -a attributes=(--acls --xattrs '--xattrs-include=*' --selinux)
    mkdir -p -- "$2" &&
        tar -C "$1" "${attributes[@]}" --anchored --exclude='./stream-dot.d' -cf - . |
        tar -C "$2" "${attributes[@]}" -xpf -
}

copy_nginx_tree() {
    local source=$1 target=$2 relative=stream-dot.d/adguard-dot.conf
    if [[ ! -e "$source/stream-dot.d" && ! -L "$source/stream-dot.d" ]]; then
        cp -aT -- "$source" "$target"
        return
    fi
    copy_nginx_without_dot_dir "$source" "$target" || return 1
    if [[ -d "$source/stream-dot.d" && ! -L "$source/stream-dot.d" ]]; then
        mkdir -m 0755 -- "$target/stream-dot.d" || return 1
        if [[ -f "$source/$relative" && ! -L "$source/$relative" ]]; then
            cp -a -- "$source/$relative" "$target/$relative" || return 1
        fi
    fi
}

# Only upstream's default SQLite sandbox belongs with the panel unit. Ignore
# comments and ordering, but never import an arbitrary systemd override.
check_xui_sandbox() {
    python3 - "$1" <<'PY'
from pathlib import Path
import stat, sys
file = Path(sys.argv[1])
for path, kind in ((file.parent, stat.S_ISDIR), (file, stat.S_ISREG)):
    info = path.lstat()
    if not kind(info.st_mode) or info.st_uid or info.st_mode & 0o022:
        sys.exit(1)
paths = {'-' + p for p in ('/etc/x-ui', '/var/log/x-ui', '/usr/local/x-ui/bin', '/usr/local/x-ui')}
expected = {'ReadWritePaths': paths, 'ReadWriteDirectories': paths,
            'SystemCallFilter': {'@system-service'}, 'SystemCallErrorNumber': {'EPERM'}}
lines = [line.strip() for line in file.read_text().splitlines()
         if line.strip() and not line.lstrip().startswith(('#', ';'))]
if lines[:1] != ['[Service]']:
    sys.exit(1)
for line in lines[1:]:
    key, _, value = line.partition('=')
    if expected.pop(key.strip(), None) != set(value.split()):
        sys.exit(1)
sys.exit(bool(expected))
PY
}

collect_path() {
    local path=$1
    if [[ -e "$path" || -L "$path" ]]; then
        mkdir -p "$STAGING/files$(dirname "$path")"
        if [[ "$path" == /etc/nginx ]]; then
            copy_nginx_tree "$path" "$STAGING/files$path"
        else
            cp -a -- "$path" "$STAGING/files$path"
        fi
    fi
}

save_backup_services() {
    local service state enabled status records=()
    for service in x-ui nginx mtr-backend certbot.timer AdGuardHome; do
        [[ "$service" != AdGuardHome || "$ADGUARD_HOME" == true ]] || continue
        state=$(systemctl is-active "$service") || :
        case "$state" in active|inactive|failed) ;; *) die "Unknown initial $service state." ;; esac
        # Only ENOENT for a single mandatory absolute path proves a restart
        # would fail. systemd reports optional directories with a leading '!'.
        if [[ $service == AdGuardHome && $state == active ]] &&
            systemctl show -p WorkingDirectory --value AdGuardHome 2>/dev/null | python3 -c '
import os, sys
lines = sys.stdin.buffer.read().splitlines()
if len(lines) == 1 and lines[0].startswith(b"/"):
    try:
        os.stat(lines[0])
    except FileNotFoundError:
        sys.exit(0)
    except (OSError, ValueError):
        pass
sys.exit(1)
'; then
            die 'Рабочий каталог AdGuard Home отсутствует. Нельзя безопасно создать Backup. Службы не остановлены. / AdGuard Home working directory is missing. Cannot safely create a Backup. Services were left running.'
        fi
        if systemctl is-enabled --quiet "$service"; then enabled=true;
        else
            status=$?
            (( status == 1 )) || die "Cannot determine whether $service is enabled."
            enabled=false
        fi
        # Compact policy bits for x-ui, certbot.timer, AdGuardHome, in that order.
        case $service in
            x-ui|certbot.timer|AdGuardHome)
                if [[ $enabled == true ]]; then BACKUP_ENABLED+=1; else BACKUP_ENABLED+=0; fi ;;
        esac
        records+=("$service" "$state" "$enabled")
    done
    [[ $ADGUARD_HOME == true ]] || BACKUP_ENABLED+=0
    BACKUP_SERVICE_STATES=$(python3 - "${records[@]}" <<'PY'
import json, sys
args = sys.argv[1:]
print(json.dumps({args[i]: dict(active=args[i+1], enabled=args[i+2]=='true') for i in range(0,len(args),3)}))
PY
    ) || die 'Cannot save initial service states.'
}

write_metadata() {
    local source_ip xui_version xray_version xray
    source_ip=$(current_ipv4) || { source_ip=; warn 'Cannot detect source IPv4; diagnostics IP migration will be skipped.'; }
    xui_version=$(/usr/local/x-ui/x-ui -v 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -n1) || xui_version=unknown
    xray_version=unknown
    for xray in "$XRAY_DIR"/xray-linux-*; do
        [[ -x "$xray" ]] || continue
        xray_version=$("$xray" version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -n1) || xray_version=unknown
        break
    done
    python3 - "$STAGING/meta.json" "$OS_ID" "$OS_VERSION" "$ARCH" "$xui_version" "$xray_version" "$source_ip" "$ADGUARD_HOME" "$AGH_ARCH" "$BACKUP_SERVICE_STATES" "${AGH_RUNNING_VERSION:-v0.107.79}" <<'PY'
import datetime, json, socket, sys
path, os_id, os_version, arch, x_ui, xray, ipv4, agh, agh_arch, services, agh_version = sys.argv[1:]
with open(path, 'w') as out:
    json.dump(dict(format_version=3, created=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   hostname=socket.gethostname(), os_id=os_id, os_version=os_version, arch=arch,
                   x_ui_version=x_ui, xray_version=xray, source_ipv4=ipv4, adguard_home=(agh == "true"),
                   service_states=json.loads(services),
                   **(dict(adguard_version=agh_version, adguard_arch=agh_arch) if agh == "true" else {})), out, indent=2)
    out.write('\n')
PY
}

twpm_empty_acme_tree() (
    local directory=$1 child
    local -a entries
    shopt -s dotglob nullglob
    for child in .well-known acme-challenge ''; do
        [[ -d "$directory" && ! -L "$directory" && -r "$directory" && -x "$directory" ]] || return 1
        entries=("$directory"/*)
        (( ${#entries[@]} )) || return 0
        [[ -n "$child" && ${#entries[@]} == 1 && "${entries[0]}" == "$directory/$child" ]] || return 1
        directory+="/$child"
    done
)

# Read-only. Returns 0 when TWPM/Telemt traces exist, 1 when none, 2 when nginx cannot be inspected.
telemt_present() {
    local path status acme_root=/var/lib/telemt-web-manager-acme
    for path in /etc/telemt /var/lib/telemt /var/lib/telemt-web-manager /var/www/telemt-web-manager /usr/local/bin/telemt \
        /etc/systemd/system/telemt.service /etc/systemd/system/telemt.service.d \
        /usr/lib/systemd/system/telemt.service /lib/systemd/system/telemt.service \
        /etc/nginx/conf.d/telemt-web-manager.conf /etc/nginx/conf.d/telemt-web-manager-acme.conf \
        /etc/nginx/sites-enabled/zz-telemt-web-manager.conf /etc/nginx/sites-enabled/zz-telemt-web-manager-acme.conf \
        /etc/nginx/stream-sni.d/telemt-web-manager.conf /etc/nginx/stream-upstreams.d/telemt-web-manager.conf \
        /etc/letsencrypt/renewal-hooks/deploy/telemt-web-manager; do
        [[ ! -e "$path" && ! -L "$path" ]] || return 0
    done
    if [[ -e "$acme_root" || -L "$acme_root" ]]; then
        twpm_empty_acme_tree "$acme_root" || return 0
    fi
    # A retained certificate still needs the TWPM challenge location in nginx.
    for path in /etc/letsencrypt/renewal/*.conf; do
        if [[ -f "$path" ]] &&
           grep -Eq -- "=[[:space:]]*[\"']?$acme_root/?([[:space:]\"',#]|$)" "$path"; then return 0; fi
    done
    if systemctl cat telemt.service >/dev/null 2>&1 || systemctl is-active --quiet telemt.service; then
        return 0
    fi
    if [[ -d /etc/nginx ]]; then
        if grep -rqsEi 'twm_frontend|twpm_web_backend|telemt-web-manager|127[.]0[.]0[.]1:7444' /etc/nginx; then
            return 0
        else
            status=$?
            (( status == 1 )) || return 2
        fi
    fi
    return 1
}

preflight_target_telemt() {
    # Read-only, before even package bootstrap: replacing nginx cannot preserve
    # a separate Telemt lifecycle. Partial/ambiguous installations also refuse.
    local status=0
    telemt_present || status=$?
    case $status in
        0) die_block $'На сервере найден Telegram Web Proxy Manager (TWPM). Восстановление заменяет настройки nginx, и его работа нарушилась бы. Удалите его вручную: в главном меню 3X-UI откройте Telegram Web Proxy Manager, выберите «Удалить Telegram-прокси» и на вопрос про сертификат ответьте y (удалить). Затем повторите восстановление. После восстановления переустановите TWPM. После новой установки TWPM ссылка подключения изменится. На данный момент на сервере ничего не изменено.' $'Telegram Web Proxy Manager (TWPM) was found on this server. Restore replaces the nginx configuration and would break it. Remove it manually: in the 3X-UI main menu open Telegram Web Proxy Manager, choose "Uninstall Telegram proxy" and answer y when asked whether to delete the certificate. Then run Restore again. After Restore, install TWPM again. The connection link will change after TWPM is installed again. Nothing has been changed on the server so far.' ;;
        1) ;;
        *) die 'Cannot inspect target nginx for Telemt; restore refused.' ;;
    esac
}

exclude_staged_telemt() {
    # TWPM is foreign software: exclude its files by name and its Certbot
    # lineage by the vhost server_name. Never compare its generated bytes.
    local status=0
    python3 - "$STAGING/files" /etc/nginx /etc/letsencrypt /root/cert <<'PYTELEMT' || status=$?
import os, pathlib, re, shutil, sys
root, nginx, certroot, panelcert = sys.argv[1:]
root = pathlib.Path(root)
def staged(path):
    return root / path.lstrip('/')
def live(path):
    return '/' + str(path.relative_to(root))
def read(path):
    try:
        return path.read_text(errors='replace')
    except OSError as error:
        sys.exit(f'[FAIL] Cannot read {live(path)} in private staging: {error.strerror}')
def remove(path):
    if not path.parent.resolve().is_relative_to(root.resolve()):
        sys.exit(f'[FAIL] Cannot remove {live(path)}: staged parent is a symlink outside private staging. Live state was not changed.')
    try:
        if path.is_dir() and not path.is_symlink(): shutil.rmtree(path)
        elif os.path.lexists(path): path.unlink()
        else: return False
    except OSError as error:
        sys.exit(f'[FAIL] Cannot remove {live(path)} from private staging: {error.strerror}')
    return True
ng, certs = staged(nginx), staged(certroot)
stream = ng/'stream-enabled/stream.conf'
if stream.is_file() and re.search(r'# telemt-web-manager|twm_frontend', read(stream)):
    sys.exit(11)  # the bash side prints the refusal block for Backup or Restore
vhosts = (ng/'conf.d/telemt-web-manager.conf', ng/'sites-enabled/zz-telemt-web-manager.conf')
acme = (ng/'conf.d/telemt-web-manager-acme.conf', ng/'sites-enabled/zz-telemt-web-manager-acme.conf')
files = (*vhosts, *acme, ng/'stream-sni.d/telemt-web-manager.conf',
         ng/'stream-upstreams.d/telemt-web-manager.conf', certs/'renewal-hooks/deploy/telemt-web-manager')
if not any(os.path.lexists(path) for path in files):
    sys.exit(0)
# Uninstall and older archives can leave only ACME and its lineage.
# Every present TWPM vhost must identify the same domain.
def domain(path):
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        return None
    text = re.sub(r'(?m)#.*$', '', read(path))
    names = set(re.findall(r'\bserver_name\s+([^;]+);', text)) - {'_'}
    return names.pop().strip() if len(names) == 1 else None
http = [p for p in (*vhosts, *acme) if os.path.lexists(p)]
names = {domain(p) for p in http}
host = names.pop() if len(names) == 1 else None
if host and not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label) for label in host.split('.')):
    host = None
lineage = ()
if not host:
    sources = ', '.join(map(live, http or vhosts))
    print(f'[WARN] Cannot determine the TWPM domain from {sources}; its Certbot lineage stays in the archive.', file=sys.stderr)
else:
    hooks = [certs/'renewal-hooks/deploy'/name for name in ('3x-ui-auto-nginx', '3x-ui-auto-nginx-vision')]
    word = re.compile(r'(?<![A-Za-z0-9_.-])' + re.escape(host) + r'(?![A-Za-z0-9_.-])')
    def mentions(path):
        try: return word.search(path.read_text(errors='replace'))
        except OSError: return False
    others = (pathlib.Path(base)/name for base, _, names in os.walk(ng) for name in names)
    if (os.path.lexists(staged(panelcert)/host) or any(hook.is_file() and word.search(read(hook)) for hook in hooks) or
            any(p.is_file() and not p.is_symlink() and p not in files and mentions(p) for p in others)):
        print(f'[WARN] TWPM domain {host} is also used outside TWPM; its Certbot lineage stays in the archive.', file=sys.stderr)
    else:
        lineage = (certs/'renewal'/(host + '.conf'), certs/'live'/host, certs/'archive'/host)
removed = [path for path in (*files, *lineage) if remove(path)]
if removed:
    print('[OK] Telemt integration excluded from private staging')
PYTELEMT
    # Exit code 11: the old TWPM layout in the live state (Backup) or in the archive (Restore).
    # The caller's ERR trap prints the failing stage after the block.
    if (( status == 11 )) && [[ ${1:-restore} == restore ]]; then
        refusal_block $'Архив создан, когда на сервере был Telegram Web Proxy Manager (TWPM), подключённый по старой схеме (старая версия). Такой архив не восстанавливается. На исходном сервере удалите TWPM: в главном меню 3X-UI откройте Telegram Web Proxy Manager, выберите «Удалить Telegram-прокси» и на вопрос про сертификат ответьте y. Затем сделайте на нём новый Backup и восстановите этот новый архив. После этого TWPM можно установить заново, ссылка подключения изменится. Восстановление не выполнялось, данные на сервере не изменены.' 'This archive was created while Telegram Web Proxy Manager (TWPM) was connected using an old layout (old version). Such an archive cannot be restored. On the original server remove TWPM: in the 3X-UI main menu open Telegram Web Proxy Manager, choose "Uninstall Telegram proxy" and answer y when asked whether to delete the certificate. Then create a new Backup there and restore that new archive. After that you can install TWPM again; the connection link will change. Nothing was restored and the server data was not changed.'
    elif (( status == 11 )); then
        refusal_block $'Telegram Web Proxy Manager (TWPM) подключён по старой схеме (старая версия), Backup с ней не поддерживается. Удалите его (в главном меню 3X-UI откройте Telegram Web Proxy Manager, «Удалить Telegram-прокси», на вопрос про сертификат ответьте y), затем установите TWPM заново и повторите Backup. Если это сообщение появится снова, оставьте TWPM удалённым: Backup работает только без него. Ссылка подключения после новой установки изменится. На данный момент на сервере ничего не изменено.' $'Telegram Web Proxy Manager (TWPM) is connected using an old layout (old version) that Backup does not support. Remove it (3X-UI main menu, Telegram Web Proxy Manager, "Uninstall Telegram proxy", answer y to the certificate question), then install TWPM again and repeat Backup. If this message appears again, leave TWPM uninstalled: Backup works only without it. The connection link will change after TWPM is installed again. Nothing has been changed on the server so far.'
    fi
    return "$status"
}

cmd_backup() {
    stage 'Backup preflight'
    host_identity
    for path in "${REQUIRED_PATHS[@]}"; do
        [[ -e "$path" ]] || die "Required managed path is missing: $path"
    done
    command -v python3 >/dev/null && command -v sqlite3 >/dev/null || die 'Backup requires python3 and sqlite3.'
    load_adguard_backup_state
    save_backup_services
    prepare_store backup
    BACKUP_TRACKING=1
    pause_certbot_timer
    local estimate available path initial_state existing=()
    for path in "${RUNTIME_PATHS[@]}" "${TREE_PATHS[@]}" "${EXTRA_PATHS[@]}"; do
        [[ ! -e "$path" && ! -L "$path" ]] || existing+=("$path")
    done
    estimate=$(du -skc -- "${existing[@]}" | tail -n1 | awk '{print $1}')
    available=$(df -Pk "$BACKUP_STORE" | awk 'NR==2 {print $4}')
    (( available >= estimate * 2 + 102400 )) || die 'Insufficient space for private staging and archive.'
    initial_state=$(systemctl is-active x-ui) || :
    case "$initial_state" in
        active)
            RESUME_XUI=1
            write_restore_phase backup || die 'Cannot save x-ui state.'
            stop_snapshot_service x-ui "$initial_state" || die 'Cannot stop x-ui for a consistent snapshot.'
            ;;
        inactive|failed) ;;
        *) die 'x-ui is in a transitional or unknown state; retry when it is active or inactive.' ;;
    esac
    ok "Initial x-ui state: $initial_state"
    stage 'Collecting consistent runtime snapshot'
    quick_check "$DB"
    for path in "${RUNTIME_PATHS[@]}"; do collect_path "$path"; done
    if (( RESUME_XUI )); then
        resume_backup_services runtime || {
            # A failed start already went on to the timer. A failed journal
            # write after returning x-ui still needs the normal EXIT cleanup.
            if (( RESUME_XUI )); then
                BACKUP_TRACKING=0
                warn_restore_blocked "$BACKUP_STORE/.restore-pending" Backup
            fi
            return 1
        }
    else
        ok 'x-ui remains inactive'
    fi
    if [[ "$ADGUARD_HOME" == true ]]; then
        initial_state=$(systemctl is-active AdGuardHome) || :
        case "$initial_state" in
            active)
                # A new drop-in may have appeared while copying the panel.
                preflight_target_adguard resume || return 1
                RESUME_AGH=1
                write_restore_phase backup || die 'Cannot save AdGuard Home state.'
                stop_snapshot_service AdGuardHome "$initial_state" || die 'Cannot stop AdGuard Home for snapshot.' ;;
            inactive|failed) ;;
            *) die 'AdGuard Home service state is transitional or unknown.' ;;
        esac
    fi
    stage 'Collecting managed configuration and web content'
    for path in "${TREE_PATHS[@]}" "${EXTRA_PATHS[@]}"; do collect_path "$path"; done
    if [[ -e "$XUI_SANDBOX" || -L "$XUI_SANDBOX" ]]; then
        if check_xui_sandbox "$XUI_SANDBOX"; then
            collect_path "$XUI_SANDBOX"
        else
            warn "Nonstandard x-ui override excluded from Backup: $XUI_SANDBOX"
        fi
    fi
    # All live trees have been copied. Resume before compressing private files.
    finish_backup_pauses || return 1
    exclude_staged_telemt backup
    write_metadata
    stage 'Compressing and verifying archive'
    local name="x-ui-backup-$(date -u +%Y%m%d-%H%M%S)-${STAGING##*-}.tar.gz"
    OUTPUT="$BACKUP_STORE/.$name.partial"
    tar -czf "$OUTPUT" -C "$STAGING" meta.json files
    chown root:root "$OUTPUT"
    chmod 0600 "$OUTPUT"
    validate_archive "$OUTPUT"
    mv -- "$OUTPUT" "$BACKUP_STORE/$name"
    OUTPUT="$BACKUP_STORE/$name"
    BACKUP_FINISHED=1
    ok 'Archive integrity and required members verified'
    printf '\nBackup completed successfully.\n  File: %s\n  Size: %s\n' "$OUTPUT" "$(du -h "$OUTPUT" | cut -f1)"
    warn 'Backup contains secrets and is stored on this VPS. Copy it securely off-host for disaster recovery.'
    if [[ ${BACKUP_JSON:-0} == 1 ]]; then
        stage 'Writing Backup JSON result; verified archive retained on output failure'
        python3 - "$OUTPUT" <<'PYRESULT' >&3
import json, sys
print(json.dumps({'status':'success','archive':sys.argv[1]}))
PYRESULT
    fi
}

check_compatibility() {
    python3 - "$STAGING/meta.json" "$OS_ID" "$OS_VERSION" "$ARCH" <<'PY'
import json, sys
with open(sys.argv[1]) as f:
    meta = json.load(f)
if [meta['os_id'], meta['os_version'], meta['arch']] != sys.argv[2:]:
    print('[FAIL] Restore requires the same OS ID, VERSION_ID and architecture.', file=sys.stderr)
    sys.exit(1)
PY
    ok "Backup format 3; OS $OS_ID $OS_VERSION; architecture $ARCH"
}

replace_nginx_state() {
    local source=$1 target=/etc/nginx relative=stream-dot.d/adguard-dot.conf
    local dot_dir="$target/stream-dot.d"
    if [[ ! -e "$dot_dir" && ! -L "$dot_dir" ]]; then
        rm -rf -- "$target" || return 1
        if [[ -d "$source" ]]; then cp -aT -- "$source" "$target" || return 1; fi
        return 0
    fi
    # Leave the directory and its foreign entries in place on the target.
    if [[ -f "$source/$relative" && ( ! -d "$dot_dir" || -L "$dot_dir" ) ]]; then
        warn 'Cannot restore adguard-dot.conf in the existing /etc/nginx/stream-dot.d path.'
        return 1
    fi
    find "$target" -mindepth 1 -maxdepth 1 ! -name stream-dot.d -exec rm -rf -- {} + || return 1
    if [[ -d "$source" ]]; then copy_nginx_without_dot_dir "$source" "$target" || return 1; fi
    if [[ -d "$dot_dir" && ! -L "$dot_dir" ]]; then
        if [[ -f "$source/$relative" ]]; then
            cp -aT --remove-destination -- "$source/$relative" "$target/$relative" || return 1
        elif [[ -f "$target/$relative" && ! -L "$target/$relative" ]]; then
            rm -f -- "$target/$relative" || return 1
        fi
        if [[ ${2:-} == rollback && ! -d "$source/stream-dot.d" ]]; then
            # A failed clean Restore may have created the directory.
            rmdir --ignore-fail-on-non-empty -- "$dot_dir" || return 1
        fi
    fi
}

restore_sandbox_identity() {
    [[ -f "$1" && ! -L "$1" && ! -L "${1%/*}" ]] && stat -c '%d:%i:%u:%g:%a' -- "$1"
}

matches_restore_sandbox() {
    # A concurrent creator can have identical contents but a different inode.
    local expected
    read -r expected < "$ROLLBACK_DIR/files/xui-sandbox.id" &&
        [[ -n "$expected" && $(restore_sandbox_identity "$1") == "$expected" ]] &&
        cmp -s "$ROLLBACK_DIR/files/xui-sandbox.new" "$1"
}

# Remove the executable before touching the DB in either direction. A
# reboot must never let the other version auto-migrate a just-returned DB.
detach_panel_runtime() {
    # Remove the saved unit first to avoid a restart loop while detached.
    rm -f -- /etc/systemd/system/x-ui.service && sync -f /etc &&
        rm -rf -- /usr/local/x-ui && sync -f /usr/local
}

replace_managed_state() {
    local path source
    detach_panel_runtime || die 'Cannot detach x-ui binaries before replacing the database.'
    for path in "${RUNTIME_PATHS[@]}" "${TREE_PATHS[@]}" /var/www/diagnostics; do
        source="$STAGING/files$path"
        if [[ "$path" == /etc/letsencrypt ]]; then
            reconcile_certbot apply || die 'Cannot apply project Certbot files.'
            continue
        fi
        if [[ "$path" == /etc/nginx ]]; then
            replace_nginx_state "$source" || die 'Cannot restore nginx configuration.'
            continue
        fi
        if [[ $path != /usr/local/x-ui ]]; then rm -rf -- "$path"; fi
        mkdir -p "$(dirname "$path")"
        if [[ -e "$source" ]]; then cp -a -- "$source" "$path"; fi
    done
    for path in "${EXTRA_PATHS[@]:0:2}"; do
        mkdir -p "$(dirname "$path")"
        if [[ $path != /etc/systemd/system/x-ui.service ]]; then rm -f -- "$path"; fi
        cp -a -- "$STAGING/files$path" "$path"
    done
    if [[ -n "$sandbox_temp" ]]; then
        matches_restore_sandbox "$sandbox_temp" || die "Prepared x-ui sandbox changed: $sandbox_temp"
        # link(2) creates the complete drop-in or fails without replacing any object.
        ln -T -- "$sandbox_temp" "$XUI_SANDBOX" || die "Cannot publish x-ui sandbox: $XUI_SANDBOX"
        [[ ! -L "$sandbox_temp" && ! -L "$XUI_SANDBOX" && "$sandbox_temp" -ef "$XUI_SANDBOX" ]] &&
            rm -- "$sandbox_temp" || die "Cannot retire prepared x-ui sandbox: $sandbox_temp"
    fi
}

check_retained_target_lineage() {
    local name=$1
    shift
    # Only installed, private history can extend ownership from current hooks.
    # Archive metadata is never authority over an existing target lineage.
    python3 - "$name" /etc/x-ui/auto-nginx-managed.json /etc/letsencrypt "$@" <<'PYRETAINED' || return 1
import hashlib, json, re, stat, sys
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import serialization
try:
    name, manifest, certroot, *current = sys.argv[1:]
    manifest, certroot = Path(manifest), Path(certroot)
    def owned(path, directory=False, private=False):
        info = path.lstat()
        if (info.st_uid != 0 or info.st_mode & 0o022 or
                not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)) or
                (not directory and (info.st_nlink != 1 or info.st_size > 2_000_000)) or
                (private and (info.st_gid != 0 or stat.S_IMODE(info.st_mode) != 0o600))):
            raise ValueError('Unsafe ownership evidence')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result: raise ValueError('Duplicate manifest key')
            result[key] = value
        return result
    def hostname(value):
        return (isinstance(value, str) and len(value) <= 253 and '.' in value and all(
            re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', part) for part in value.split('.')))
    for path in (manifest.parent.parent, manifest.parent, certroot,
                 certroot/'live', certroot/'archive', certroot/'renewal',
                 certroot/'live'/name, certroot/'archive'/name):
        owned(path, directory=True)
    owned(manifest, private=True)
    data = json.loads(manifest.read_text(), object_pairs_hook=unique)
    reference = data.get('source_ref', '')
    history = data.get('retained_domains')
    if (type(data.get('format')) is not int or data['format'] != 1 or data.get('layout') != 'nginx-stream-v1' or
            not isinstance(reference, str) or not re.fullmatch(r'[a-f0-9]{40}', reference) or
            not (data.get('installed_by') in ('source@'+reference, 'legacy-v2.1.7-layout') or
                 (type(data.get('update_contract')) is int and data['update_contract'] == 1 and
                  isinstance(data.get('installed_by'), str) and re.fullmatch(r'source@[0-9a-f]{40}', data['installed_by']))) or
            not isinstance(data.get('domain_change_source'), str) or
            not re.fullmatch(r'[a-f0-9]{40}', data['domain_change_source']) or
            len(current) not in (2, 3) or len(set(current)) != len(current) or not all(map(hostname, current)) or
            data.get('domains') != dict(panel=current[0], reality=current[1], vision=current[2] if len(current)==3 else None) or
            not isinstance(history, dict) or name not in history or
            not all(hostname(key) and isinstance(value, str) and re.fullmatch(r'[a-f0-9]{64}', value) for key, value in history.items())):
        raise ValueError('Unconfirmed retained domain history')
    renewal = certroot/'renewal'/(name+'.conf')
    owned(renewal)
    if hashlib.sha256(renewal.read_bytes()).hexdigest() != history[name]:
        raise ValueError('Retained renewal configuration changed')
    paths = []
    for stem in ('fullchain', 'privkey'):
        live = certroot/'live'/name/(stem+'.pem')
        if not live.is_symlink() or live.lstat().st_uid != 0:
            raise ValueError('Unexpected retained certificate link')
        target = live.resolve(strict=True)
        if target.parent != certroot/'archive'/name or not re.fullmatch(stem+r'[0-9]+\.pem', target.name):
            raise ValueError('Retained certificate link escaped its archive')
        owned(target)
        paths.append(target)
    cert = x509.load_pem_x509_certificate(paths[0].read_bytes())
    key = serialization.load_pem_private_key(paths[1].read_bytes(), password=None)
    public = lambda value: value.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    if public(cert.public_key()) != public(key.public_key()):
        raise ValueError('Retained certificate/key mismatch')
except (OSError, ValueError, TypeError, KeyError, AttributeError):
    sys.exit('[FAIL] Retained target certificate ownership could not be verified.')
PYRETAINED
    check_webroot_lineage "$name"
}

preflight_target_certbot_ownership() {
    local hook domains name vision
    local -a owned=() incoming
    hook=/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx
    if [[ -e "$hook" || -L "$hook" ]]; then
        [[ -f "$hook" && ! -L "$hook" && "$(stat -c '%u:%g:%a' "$hook")" == '0:0:755' ]] || die 'Unowned target project deploy-hook.'
        domains=$(restored_certificate_domains "$hook") || die 'Unowned target project deploy-hook.'
        mapfile -t owned <<< "$domains"
    fi
    hook=/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision
    if [[ -e "$hook" || -L "$hook" ]]; then
        [[ "$(stat -c '%u:%g:%a' "$hook")" == '0:0:755' ]] || die 'Unowned target Vision hook.'
        vision=$(restored_vision_domain "$hook") || die 'Unowned target Vision hook.'
        owned+=("$vision")
    fi
    domains=$(restored_certificate_domains "$STAGING/files/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx") || return 1
    mapfile -t incoming <<< "$domains"
    vision=$(restored_vision_domain "$STAGING/files/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision") || return 1
    [[ -z "$vision" ]] || incoming+=("$vision")
    for name in "${incoming[@]}"; do
        if [[ -e "/etc/letsencrypt/live/$name" || -L "/etc/letsencrypt/live/$name" ||
              -e "/etc/letsencrypt/archive/$name" || -e "/etc/letsencrypt/renewal/$name.conf" ]]; then
            if [[ " ${owned[*]} " != *" $name "* ]]; then
                check_retained_target_lineage "$name" "${owned[@]}" || die "Target Certbot lineage has no project ownership: $name"
            fi
        fi
    done
}

project_certbot_accounts() {
    # Certbot AccountFileStorage uses <server netloc+path>/<account id> and
    # exactly these three JSON files. Import only accounts referenced by renewal.
    python3 - "$1" /etc/letsencrypt "${@:2}" <<'PYACCOUNTS'
import json, pathlib, re, sys
from urllib.parse import urlsplit
from configobj import ConfigObj
source, target = map(pathlib.Path, sys.argv[1:3])
selected = set()
for name in sys.argv[3:]:
    params = ConfigObj(str(source/'renewal'/(name+'.conf')), file_error=True)['renewalparams']
    account = params.get('account')
    if not account:
        continue  # Historical archives may omit an explicit account reference.
    server = urlsplit(params.get('server', 'https://acme-v02.api.letsencrypt.org/directory'))
    if (not re.fullmatch(r'[a-f0-9]{32}', account) or server.scheme != 'https' or not server.hostname
            or server.username or server.password or server.query or server.fragment
            or not re.fullmatch(r'[A-Za-z0-9.:[\]-]+', server.netloc)
            or not re.fullmatch(r'/[A-Za-z0-9_./-]*', server.path)
            or any(p in ('.','..') for p in server.path.split('/'))):
        raise ValueError('Invalid managed Certbot account reference')
    base = pathlib.Path('accounts') / (server.netloc+server.path) / account
    for filename in ('meta.json','private_key.json','regr.json'):
        relative = base / filename
        for tree in (source,target):
            current = tree
            for part in relative.parts:
                current /= part
                if current.is_symlink():
                    raise ValueError('Symlinked Certbot account path refused')
        saved, existing = source/relative, target/relative
        if not saved.is_file() or not isinstance(json.loads(saved.read_text()), dict):
            raise ValueError('Missing/invalid managed Certbot account JSON')
        if existing.exists() and (not existing.is_file() or existing.read_bytes()!=saved.read_bytes()):
            raise ValueError('Conflicting target Certbot account metadata preserved')
        selected.add(str(relative))
for relative in sorted(selected):
    print(relative)
PYACCOUNTS
}

stage_project_certificates() {
    local source=$1 target=$2 domains vision name file accounts
    local -a names
    [[ ! -L /etc/letsencrypt ]] || die 'Refusing symlinked target Certbot tree.'
    domains=$(restored_certificate_domains "$source/renewal-hooks/deploy/3x-ui-auto-nginx") || die 'Invalid project domains.'
    mapfile -t names <<< "$domains"
    vision=$(restored_vision_domain "$source/renewal-hooks/deploy/3x-ui-auto-nginx-vision") || die 'Invalid Vision declaration.'
    [[ -z "$vision" ]] || names+=("$vision")
    accounts=$(project_certbot_accounts "$source" "${names[@]}") || die 'Invalid/conflicting managed Certbot account metadata.'
    # This directory contains only the declared incoming files, including
    # the trusted renderings of both deploy hooks.
    for name in "${names[@]}"; do
        mkdir -p "$target/live/$name" "$target/archive/$name" "$target/renewal"
        cp -a -- "$source/renewal/$name.conf" "$target/renewal/$name.conf" || die 'Cannot restore project renewal configuration.'
        for file in cert.pem chain.pem fullchain.pem privkey.pem; do
            if [[ -e "$source/live/$name/$file" || -L "$source/live/$name/$file" ]]; then
                cp -a -- "$source/live/$name/$file" "$target/live/$name/$file" || die 'Cannot restore project certificate link.'
            fi
        done
        for file in "$source/archive/$name/"*.pem; do
            [[ -e "$file" ]] || continue
            [[ ! -L "$file" && -f "$file" && "${file##*/}" =~ ^(cert|chain|fullchain|privkey)[0-9]+\.pem$ ]] || continue
            cp -a -- "$file" "$target/archive/$name/" || die 'Cannot restore project certificate version.'
        done
    done
    mkdir -p "$target/renewal-hooks/deploy"
    for name in 3x-ui-auto-nginx 3x-ui-auto-nginx-vision; do
        [[ -f "$source/renewal-hooks/deploy/$name" ]] || continue
        if [[ "$name" == 3x-ui-auto-nginx-vision ]]; then
            install -m 0755 <(render_vision_hook "$vision") "$target/renewal-hooks/deploy/$name" || die 'Cannot restore verified Vision hook.'
        else
            install -m 0755 <(render_certificate_hook "${names[0]}" "${names[1]}") "$target/renewal-hooks/deploy/$name" || die 'Cannot restore verified project hook.'
        fi
    done
    while IFS= read -r file; do
        [[ -n "$file" ]] || continue
        mkdir -p -- "$target/${file%/*}" || die 'Cannot prepare account metadata directory.'
        chmod 0700 -- "$target/${file%/*}"
        cp -a -- "$source/$file" "$target/$file" && chmod 0600 -- "$target/$file" || die 'Cannot restore managed account metadata.'
    done <<< "$accounts"
}

# The same selected paths are used in both directions. An interrupted copy
# can leave any mix of original and incoming files. Never replay the parent
# tree, which also contains unrelated hooks, account keys and certificates.
reconcile_certbot() {
    python3 -I - "$ROLLBACK_DIR/files" /etc/letsencrypt "$1" <<'PYCERT'
import os, re, stat, subprocess, sys, tempfile
from pathlib import Path
files, live = map(Path, sys.argv[1:3])
before, after = files/live.relative_to('/'), files/'certbot.next'
if not after.is_dir():
    sys.exit('Нет списка изменений Certbot. / Missing Certbot rollback plan.')
paths = {p.relative_to(after) for p in after.rglob('*') if p.is_symlink() or p.is_file()}
paths.add(Path('renewal-hooks/deploy/3x-ui-auto-nginx-vision'))
# A replaced lineage may have more numbered versions on the old host.
for conf in (after/'renewal').glob('*.conf'):
    for kind, version in (('live', ''), ('archive', '[0-9]+')):
        folder = before/kind/conf.stem
        if folder.is_symlink():
            sys.exit(f'Certbot: symlink / символическая ссылка {folder}')
        for p in folder.glob('*.pem'):
            if kind == 'archive' and (p.is_symlink() or not p.is_file()):
                continue
            if re.fullmatch(rf'(cert|chain|fullchain|privkey){version}\.pem', p.name):
                paths.add(p.relative_to(before))

def state(p):
    try:
        info = p.lstat()
    except FileNotFoundError:
        return None
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode)):
        sys.exit(f'Certbot: unexpected type / неожиданный тип {p}')
    return (info.st_mode, info.st_uid, info.st_gid, os.readlink(p) if p.is_symlink() else p.read_bytes())

source, target = (before,after) if sys.argv[3]=='apply' else (after,before)

def checked_path(rel):
    for parent in reversed(rel.parents):
        if (live/parent).is_symlink():
            sys.exit(f'Certbot: symlink / символическая ссылка {live/parent}')
    return live/rel

def needs_change(rel, previous, expected):
    path = checked_path(rel)
    current = state(path)
    if current == expected:
        return False
    if current != previous or (rel.parts[0] == 'archive' and current and stat.S_ISLNK(current[0])):
        sys.exit(f'Certbot: independent change retained / сохранено стороннее изменение {path}')
    return True

# Reject known conflicts before any write. A second check covers changes
# during earlier writes, including a change while cp prepares this file.
changes = []
for rel in sorted(paths):
    previous, expected = state(source/rel), state(target/rel)
    if needs_change(rel, previous, expected):
        changes.append((rel, previous, expected))
for rel, previous, expected in changes:
    path = live/rel
    if not needs_change(rel, previous, expected):
        continue
    if expected is None:
        path.unlink()
    else:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent, prefix='.xui-cert-') as tmp:
            prepared = Path(tmp)/'file'
            subprocess.run(['cp','-aT','--',target/rel,prepared],check=True)
            if needs_change(rel, previous, expected):
                prepared.replace(path)
# Also verify members already correct at preflight, or changed during
# publication of a later member, before accepting the whole Certbot step.
for rel in paths:
    path = checked_path(rel)
    if state(path) != state(target/rel):
        sys.exit(f'Certbot: verification failed / ошибка проверки {path}')
if target == before:
    for parent in sorted({d for rel in paths for d in rel.parents}, key=lambda d:-len(d.parts)):
        folder = checked_path(parent)
        if not (before/parent).exists() and not folder.is_symlink() and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
PYCERT
}

repair_panel_certificates() {
    local certificate domain
    certificate=$(sqlite3 "$DB" "SELECT value FROM settings WHERE key='webCertFile';")
    if [[ "$certificate" =~ ^/root/cert/([^/]+)/ ]]; then
        domain=${BASH_REMATCH[1]}
        [[ "$domain" != . && "$domain" != .. ]] || die 'Invalid panel certificate domain.'
        if [[ -d "/etc/letsencrypt/live/$domain" ]]; then
            mkdir -p "/root/cert/$domain"
            chmod 0755 /root/cert "/root/cert/$domain"
            for name in fullchain.pem privkey.pem; do
                if [[ ! -e "/root/cert/$domain/$name" ]]; then
                    ln -sfn "/etc/letsencrypt/live/$domain/$name" "/root/cert/$domain/$name"
                fi
            done
        fi
    fi
}

prepare_mtr_backend() {
    local binary
    if ! id mtr-backend >/dev/null 2>&1; then
        useradd --system --no-create-home --shell /usr/sbin/nologin mtr-backend
    fi
    chmod 0755 /usr/local/lib/3x-ui-pro /usr/local/lib/3x-ui-pro/mtr-backend.py
    for binary in mtr mtr-packet; do
        if command -v "$binary" >/dev/null; then
            if ! setcap cap_net_raw+ep "$(command -v "$binary")" 2>/dev/null; then
                warn "Could not set CAP_NET_RAW file capability on $binary; mtr-backend uses systemd AmbientCapabilities."
            fi
        fi
    done
}

create_diagnostics_testfiles() {
    local directory=${1:-/var/www/diagnostics/testfiles} file size temporary
    mkdir -p "$directory" && chmod 0755 "$directory" && chown www-data:www-data "$directory" || return 1
    for file in 15k 17k 100m 1g; do
        case $file in
            15k) size=15360 ;;
            17k) size=17408 ;;
            100m) size=104857600 ;;
            1g) size=1073741824 ;;
        esac
        temporary=$(mktemp "$directory/.speedtest.XXXXXXXX") || return 1
        if ! truncate -s "$size" "$temporary" || ! chmod 0644 "$temporary" ||
           ! chown www-data:www-data "$temporary" || ! mv -fT -- "$temporary" "$directory/test-$file.bin"; then
            rm -f -- "$temporary"
            return 1
        fi
    done
    rm -f "$directory/test-512m.bin"
}

regenerate_diagnostics() {
    local current source
    create_diagnostics_testfiles || warn 'Файлы speedtest не созданы. / Cannot recreate speedtest files.'
    source=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["source_ipv4"])' "$STAGING/meta.json")
    if current=$(current_ipv4); then
        if [[ -n "$source" && "$source" != "$current" ]]; then
            python3 - /var/www/diagnostics/index.html "$source" "$current" <<'PY'
import re, sys
path, old, new = sys.argv[1:]
with open(path) as f:
    html = f.read()
pattern = r'(<(?:span|code)\b[^>]*\bid=[\'"]server-ip(?:-step)?[\'"][^>]*>)([^<]*)(</(?:span|code)>)'
updated = re.sub(pattern, lambda m: m[1] + (new if m[2] == old else m[2]) + m[3], html)
if updated == html:
    print('[WARN] Diagnostics IP display was not recognized; saved display left unchanged.', file=sys.stderr)
else:
    with open(path, 'w') as f:
        f.write(updated)
PY
            warn 'Source VPS IP differs from current VPS IP. Point DNS to the new VPS separately.'
        elif [[ -z "$source" ]]; then
            warn 'Backup has no source IPv4; saved diagnostics display left unchanged.'
        fi
    else
        warn 'Cannot detect current IPv4; saved diagnostics display left unchanged.'
    fi
    chmod 0755 /var/www/diagnostics
    chown -R www-data:www-data /var/www/diagnostics /var/www/html /var/www/subpage
}

prepare_acme_webroot() {
    install -d -o root -g root -m 0755 /var/www/acme /var/www/acme/.well-known /var/www/acme/.well-known/acme-challenge
}


remove_legacy_certbot_cron() {
    command -v crontab >/dev/null || return 0
    local directory
    directory=$(mktemp -d) || return 1
    if ! LC_ALL=C crontab -l > "$directory/current" 2> "$directory/error"; then
        if grep -qi 'no crontab for' "$directory/error"; then rm -rf "$directory"; return 0; fi
        rm -rf "$directory"; return 1
    fi
    if grep -Fxq -- "$LEGACY_CERTBOT_CRON" "$directory/current"; then
        awk -v legacy="$LEGACY_CERTBOT_CRON" '$0 != legacy' "$directory/current" > "$directory/new" || { rm -rf "$directory"; return 1; }
        if [[ -n "$ROLLBACK_DIR" ]]; then
            cp -- "$directory/current" "$ROLLBACK_DIR/cron.before" &&
                cp -- "$directory/new" "$ROLLBACK_DIR/cron.after" &&
                arm_restore_effect cron || { rm -rf "$directory"; return 1; }
        fi
        crontab - < "$directory/new" && crontab -l > "$directory/verified" &&
            cmp -s "$directory/new" "$directory/verified" || { rm -rf "$directory"; return 1; }
    fi
    rm -rf "$directory"
}

check_webroot_lineage() {
    python3 - "$1" <<'PY'
import sys
from pathlib import Path
from configobj import ConfigObj, ConfigObjError
from cryptography import x509
try:
    domain = sys.argv[1]
    live = Path('/etc/letsencrypt/live') / domain
    conf = Path('/etc/letsencrypt/renewal') / (domain + '.conf')
    cfg = ConfigObj(str(conf), encoding='utf-8', file_error=True)
    params = cfg['renewalparams']
    if params.get('authenticator') != 'webroot':
        raise ValueError('authenticator must be webroot')
    for name in ('fullchain', 'privkey'):
        path = live / (name + '.pem')
        if cfg.get(name) != str(path) or not path.is_file() or not path.stat().st_size:
            raise ValueError('missing or unexpected certificate/key path')
    cert = x509.load_pem_x509_certificate((live / 'fullchain.pem').read_bytes())
    names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
    if set(names) != {domain}:
        raise ValueError('expected a separate exact-domain lineage')
    mapping = params.get('webroot_map', {})
    roots = params.get('webroot_path', [])
    if isinstance(roots, str):
        roots = [roots]
    effective = mapping.get(domain) if domain in mapping else (roots[-1] if roots else None)
    if effective != '/var/www/acme':
        raise ValueError('unexpected persisted webroot')
    if any(params.get(key) for key in ('pre_hook', 'post_hook', 'renew_hook', 'deploy_hook')):
        raise ValueError('unexpected per-lineage hooks; use the project deploy directory hook')
except (OSError, ValueError, KeyError, ConfigObjError, x509.ExtensionNotFound) as exc:
    print('[FAIL] Invalid webroot renewal lineage: ' + str(exc), file=sys.stderr)
    sys.exit(1)
PY
}

restore_dot_firewall() {
    local line action log_command delete_commands='' blocked=0 limited=0
    # Adding a rule with identical selectors can replace the administrator's action.
    local exact='^ufw (deny|reject|limit)( log(-all)?)? 853/tcp( comment .*)?$'
    while IFS= read -r line; do
        [[ "$line" =~ $exact ]] || continue
        action=${BASH_REMATCH[1]} log_command=${BASH_REMATCH[2]}
        delete_commands+="${delete_commands:+; }ufw delete ${action}${log_command} 853/tcp"
        if [[ "$action" == limit ]]; then limited=1; else blocked=1; fi
    done <<< "$rules"
    if [[ -z "$delete_commands" ]]; then
        restore_allow 853/tcp || die 'Cannot restore the DoT firewall rule for 853/tcp.'
        return
    fi
    if [[ ${XUI_RESTORE_LANG:-en} == ru ]]; then
        RESTORE_DOT_WARNING='DoT восстановлен.'
        if (( blocked )); then
            RESTORE_DOT_WARNING+=' Порт 853/tcp закрыт правилом файрвола администратора, поэтому снаружи DoT не заработает.'
        fi
        if (( limited )); then
            RESTORE_DOT_WARNING+=' Правило limit для 853/tcp блокирует адрес, который слишком часто подключается. Телефоны с частным DNS могут переподключаться часто и попадать под это ограничение.'
        fi
        RESTORE_DOT_WARNING+=" Проверьте правила командой ufw status numbered. Чтобы снять ограничение, удалите нужное правило ($delete_commands) и выполните ufw allow 853/tcp."
    else
        RESTORE_DOT_WARNING='DoT was restored.'
        if (( blocked )); then
            RESTORE_DOT_WARNING+=' The administrator’s firewall rule blocks 853/tcp, so DoT will be unavailable from outside.'
        fi
        if (( limited )); then
            RESTORE_DOT_WARNING+=' The limit rule on 853/tcp blocks addresses that connect too often. Phones using Private DNS may reconnect frequently and hit this limit.'
        fi
        RESTORE_DOT_WARNING+=" Check your rules with ufw status numbered. To remove the restriction, delete the applicable rule ($delete_commands) and run ufw allow 853/tcp."
    fi
}

snapshot_restore_firewall() {
    local path status
    status=$(LC_ALL=C ufw status) || return 1
    case "$status" in
        'Status: active'*) printf 'active\n' > "$ROLLBACK_DIR/ufw.state" ;;
        'Status: inactive'*) printf 'inactive\n' > "$ROLLBACK_DIR/ufw.state" ;;
        *) return 1 ;;
    esac || return 1
    mkdir "$ROLLBACK_DIR/ufw" || return 1
    for path in /etc/ufw/user.rules /etc/ufw/user6.rules; do
        if [[ -e "$path" || -L "$path" ]]; then cp -a -- "$path" "$ROLLBACK_DIR/ufw/" || return 1; fi
    done
    mkdir "$ROLLBACK_DIR/ufw.after" && arm_restore_effect ufw
}

recover_restore_firewall() {
    [[ -f "$ROLLBACK_DIR/ufw.changed" ]] || return 0
    local path saved status expected after failed=0
    [[ -d "$ROLLBACK_DIR/ufw" && ! -L "$ROLLBACK_DIR/ufw" ]] || return 1
    # Check both families before replacing either file. No merge of rules.
    expected=$(cat "$ROLLBACK_DIR/ufw.state") || return 1
    status=$(LC_ALL=C ufw status) || return 1
    [[ $status == "Status: $expected"* ]] || { warn 'UFW activation changed independently.'; return 1; }
    for path in /etc/ufw/user.rules /etc/ufw/user6.rules; do
        saved="$ROLLBACK_DIR/ufw/${path##*/}"
        after="$ROLLBACK_DIR/ufw.after/${path##*/}"
        if [[ ! -e $path && ! -e $saved && ! -L $path ]]; then continue; fi
        if ! { cmp -s "$path" "$saved" && [[ $(stat -c %u:%g:%a "$path") == "$(stat -c %u:%g:%a "$saved")" ]]; } &&
           ! { cmp -s "$path" "$after" && [[ $(stat -c %u:%g:%a "$path") == "$(stat -c %u:%g:%a "$after")" ]]; }; then
            warn "Стороннее изменение UFW сохранено. / Independent UFW change retained at $path."
            return 1
        fi
    done
    for path in /etc/ufw/user.rules /etc/ufw/user6.rules; do
        saved="$ROLLBACK_DIR/ufw/${path##*/}"
        if [[ -e "$saved" || -L "$saved" ]]; then
            cp -aT -- "$saved" "$path" && cmp -s "$saved" "$path" &&
                [[ "$(stat -c '%u:%g:%a' "$saved")" == "$(stat -c '%u:%g:%a' "$path")" ]] || failed=1
        else
            rm -f -- "$path" || failed=1
        fi
    done
    (( ! failed )) || return 1
    case "$expected" in active) ufw reload || return 1 ;; inactive) ;; *) return 1 ;; esac
    status=$(LC_ALL=C ufw status) || return 1
    [[ "$status" == "Status: $expected"* ]]
}

restore_allow() {
    local path
    if grep -Eq "^ufw (allow|deny|limit|reject)( log(-all)?)? ($1|${1%/*}|proto ${1#*/} from any to any port ${1%/*})( |$)" <<< "$rules"; then
        if [[ $1 == 8443/udp || $1 == 853/tcp ]]; then
            warn "UFW: проверьте доступ / Check external access to $1."
        fi
        return 0
    fi
    case "$1" in
        8443/udp|853/tcp) ufw allow "$1" comment 3x-ui-auto-nginx || return 1 ;;
        *) ufw allow "$1" || return 1 ;;
    esac
    for path in /etc/ufw/user.rules /etc/ufw/user6.rules; do
        [[ ! -e $path ]] || cp -a -- "$path" "$ROLLBACK_DIR/ufw.after/" || return 1
    done
    sync -f "$ROLLBACK_DIR"
}

restore_firewall() {
    local rules rule
    rules=$(LC_ALL=C ufw show added) || die 'Cannot read existing UFW application rules.'
    snapshot_restore_firewall || die 'Cannot save current UFW rules/state.'
    for rule in 80/tcp 443/tcp 443/udp; do restore_allow "$rule"; done
    local awg status
    awg=$(sqlite3 "$DB" "SELECT count(*) FROM inbounds WHERE protocol='amneziawg' AND tag='inbound-8443-udp' AND port=8443 AND enable=1 AND listen='0.0.0.0';") || die 'Cannot read restored AmneziaWG firewall state.'
    if [[ "$awg" == 1 ]]; then restore_allow 8443/udp || die 'Cannot restore AmneziaWG firewall rule.'; fi
    if [[ -f /etc/nginx/stream-dot.d/adguard-dot.conf && ! -L /etc/nginx/stream-dot.d/adguard-dot.conf &&
          ! -L /etc/nginx/stream-dot.d ]]; then
        restore_dot_firewall
    fi
    status=$(LC_ALL=C ufw status) || die 'Cannot read UFW status.'
    if ! grep -q '^Status: active$' <<< "$status"; then
        warn 'UFW is inactive; application rules added without enabling the firewall.'
    fi
}

restored_certificate_domains() {
    local hook=${1:-/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx} values mode
    [[ -f "$hook" && ! -L "$hook" ]] || return 1
    values=$(python3 - "$hook" <<'PYDOM'
import shlex, sys
values = {}
for line in open(sys.argv[1]):
    for key in ('PANEL_DOMAIN', 'REALITY_DOMAIN'):
        if line.startswith(key + '='):
            parts = shlex.split(line.strip())
            if len(parts) == 1:
                values[key] = parts[0].split('=', 1)[1]
names = [values.get('PANEL_DOMAIN'), values.get('REALITY_DOMAIN')]
if any(not name or '/' in name or any(c.isspace() for c in name) for name in names) or names[0] == names[1]:
    sys.exit('Missing or ambiguous project domains in deploy hook')
print('\n'.join(names))
PYDOM
    ) || return 1
    local -a names
    mapfile -t names <<< "$values"
    for mode in current previous legacy; do
        if cmp -s "$hook" <(render_certificate_hook "${names[0]}" "${names[1]}" "$mode"); then
            printf '%s\n' "$values"
            return 0
        fi
    done
    return 1
}

restored_vision_domain() {
    local hook=${1:-/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision} value
    [[ -e "$hook" || -L "$hook" ]] || return 0
    [[ -f "$hook" && ! -L "$hook" ]] || return 1
    value=$(python3 - "$hook" <<'PYVISION'
import re, shlex, sys
values=[]
for line in open(sys.argv[1]):
    if line.startswith('VISION_DOMAIN='):
        parts=shlex.split(line.strip())
        if len(parts)!=1: sys.exit('Invalid Vision hook domain')
        values.append(parts[0].split('=',1)[1])
if len(values)!=1 or len(values[0])>253 or '.' not in values[0] or not all(
    re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label) for label in values[0].split('.')):
    sys.exit('Missing/ambiguous Vision hook domain')
print(values[0])
PYVISION
    ) || return 1
    cmp -s "$hook" <(render_vision_hook "$value") ||
        cmp -s "$hook" <(render_vision_hook "$value" previous) ||
        cmp -s "$hook" <(render_vision_hook "$value" legacy) || return 1
    printf '%s\n' "$value"
}

render_vision_hook() {
    printf '#!/usr/bin/env bash\nset -Eeuo pipefail\nVISION_DOMAIN=%q\n' "$1"
    cat <<'VISIONHOOK'
[[ "${RENEWED_LINEAGE:-}" == "/etc/letsencrypt/live/$VISION_DOMAIN" ]] || exit 0
VISIONHOOK
    if [[ "${2:-current}" == current ]]; then
        # -checkend short-circuits -checkhost; hostname mismatch alone exits zero.
        cat <<'VISIONHOOK'
openssl x509 -in "$RENEWED_LINEAGE/fullchain.pem" -noout -checkend 0
openssl x509 -in "$RENEWED_LINEAGE/fullchain.pem" -noout -checkhost "$VISION_DOMAIN" |
    grep -Fx "Hostname $VISION_DOMAIN does match certificate"
VISIONHOOK
    else
        printf '%s\n' 'openssl x509 -in "$RENEWED_LINEAGE/fullchain.pem" -noout -checkend 0 -checkhost "$VISION_DOMAIN"'
    fi
    cat <<'VISIONHOOK'
cert_key=$(openssl x509 -in "$RENEWED_LINEAGE/fullchain.pem" -pubkey -noout)
private_key=$(openssl pkey -in "$RENEWED_LINEAGE/privkey.pem" -pubout)
[[ "$cert_key" == "$private_key" ]] || exit 1
VISIONHOOK
    if [[ "${2:-current}" == current ]]; then
        cat <<'VISIONHOOK'
if systemctl is-active --quiet x-ui; then
    systemctl try-restart x-ui
    systemctl is-active --quiet x-ui
fi
VISIONHOOK
        return
    fi
    # Exact historical renderings are recognized, never deployed or executed.
    local readiness="--connect-timeout 2 --max-time 3 --retry 4 --retry-delay 1 --retry-max-time 10 --retry-all-errors"
    [[ "${2:-}" != legacy ]] || readiness="--connect-timeout 5 --max-time 20"
    cat <<'VISIONHOOK'
# Xray 26.9.30 polls files hourly; ensure the deployed certificate is used now.
systemctl restart x-ui
systemctl is-active --quiet x-ui
curl -q -fsS --noproxy '*' --http1.1 --resolve "$VISION_DOMAIN:443:127.0.0.1" \
VISIONHOOK
    printf '    %s "https://$VISION_DOMAIN/" >/dev/null\n' "$readiness"
}

# Same canonical runtime contract in installer/backup; embedded in the trusted deploy hook.
check_xray_runtime() {
    local attempt proc_root=${1:-/proc}
    for attempt in {1..10}; do
        if systemctl is-active --quiet x-ui && python3 - "$proc_root" <<'PY'
import os, pathlib, re, subprocess, sys
try:
    network = subprocess.check_output(['ss', '-H', '-lntup'], text=True)
    unix = subprocess.check_output(['ss', '-H', '-lxnp'], text=True)
    owners = []
    for protocol, state, address, listing in (
        ('tcp', 'LISTEN', '127.0.0.1:8443', network),
        ('udp', 'UNCONN', None, network),
        ('u_str', 'LISTEN', '/dev/shm/uds2023.sock', unix),
    ):
        candidates = set()
        for line in listing.splitlines():
            fields = line.split()
            if len(fields) < 6 or fields[0] != protocol or fields[1] != state:
                continue
            local = fields[4]
            if address is not None and local != address:
                continue
            if address is None and local not in ('*:443', '0.0.0.0:443', '[::]:443', ':::443'):
                continue
            candidates.update(int(pid) for pid in re.findall(r'pid=(\d+)', line))
        owners.append(candidates)
    common = set.intersection(*owners)
    managed = pathlib.Path('/usr/local/x-ui/bin').resolve()
    for pid in common:
        executable = pathlib.Path(os.readlink(sys.argv[1] + '/' + str(pid) + '/exe'))
        if executable.parent == managed and re.fullmatch(r'xray-linux-[A-Za-z0-9_-]+', executable.name) and executable.is_file():
            sys.exit(0)
except (OSError, subprocess.CalledProcessError, ValueError):
    pass
sys.exit(1)
PY
        then return 0; fi
        sleep 0.5
    done
    printf '[FAIL] Xray must own the REALITY TCP, live XHTTP Unix and Hysteria2 UDP listeners.\n' >&2
    return 1
}

render_certificate_hook() {
    local domain=$1 reality_domain=$2
    if [[ "${3:-current}" == current ]]; then
        printf '#!/usr/bin/env bash\nset -Eeuo pipefail\n'
        printf 'PANEL_DOMAIN=%q\nREALITY_DOMAIN=%q\n' "$domain" "$reality_domain"
        cat <<'HOOK'
case "${RENEWED_LINEAGE:-}" in
    "/etc/letsencrypt/live/$PANEL_DOMAIN") panel=1 ;;
    "/etc/letsencrypt/live/$REALITY_DOMAIN") panel=0 ;;
    *) exit 0 ;;
esac
if systemctl is-active --quiet nginx; then
    nginx -t
    systemctl reload nginx
    systemctl is-active --quiet nginx
fi
if (( panel )) && systemctl is-active --quiet x-ui; then
    systemctl try-restart x-ui
    systemctl is-active --quiet x-ui
fi
HOOK
        return
    fi
    # Exact historical renderings are recognized, never deployed or executed.
    {
        printf '#!/usr/bin/env bash\nset -Eeuo pipefail\n'
        printf 'PANEL_DOMAIN=%q\nREALITY_DOMAIN=%q\n' "$domain" "$reality_domain"
        if [[ "${3:-current}" != legacy ]]; then declare -f check_xray_runtime; fi
        cat <<'HOOK'
panel=0
project=0
read -r -a renewed_domains <<< "${RENEWED_DOMAINS:-}"
for renewed in "${renewed_domains[@]}"; do
    if [[ "$renewed" == "$PANEL_DOMAIN" ]]; then panel=1; project=1; fi
    if [[ "$renewed" == "$REALITY_DOMAIN" ]]; then project=1; fi
done
case "${RENEWED_LINEAGE:-}" in
    "/etc/letsencrypt/live/$PANEL_DOMAIN") panel=1; project=1 ;;
    "/etc/letsencrypt/live/$REALITY_DOMAIN") project=1 ;;
esac
(( project )) || exit 0
nginx -t
systemctl reload nginx
systemctl is-active --quiet nginx
if (( panel )); then
    systemctl restart x-ui
    systemctl is-active --quiet x-ui
fi
HOOK
        if [[ "${3:-current}" != legacy ]]; then
            printf 'if (( panel )); then check_xray_runtime; fi\n'
        fi
    }
}

check_panel_listener() {
    local port pid listeners attempt
    port=$(sqlite3 "$DB" "SELECT value FROM settings WHERE key='webPort';") || return 1
    [[ "$port" =~ ^[0-9]{1,5}$ ]] && (( 10#$port > 0 && 10#$port <= 65535 )) || return 1
    # Type=simple becomes active before native SQLite initialization and listen.
    # Give the panel the same 15-second startup window as Update.
    for attempt in {1..30}; do
        pid=$(systemctl show -p MainPID --value x-ui) || return 1
        if [[ "$pid" =~ ^[0-9]+$ && "$pid" -gt 1 && $(readlink -f "/proc/$pid/exe") == /usr/local/x-ui/x-ui ]]; then
            listeners=$(ss -H -ltnp "sport = :$port") || return 1
            if python3 - "$port" "$pid" "$listeners" <<'PYPANEL'
import re, sys
port, pid, listeners = sys.argv[1:]
lines = listeners.splitlines()
valid = len(lines) == 1 and lines[0].split()[3] == '127.0.0.1:' + port
valid = valid and set(re.findall(r'pid=(\d+)', lines[0])) == {pid}
sys.exit(0 if valid else 1)
PYPANEL
            then return 0; fi
        fi
        sleep 0.5
    done
    return 1
}

check_health() {
    local service state failed=0
    stage 'Final checks'
    quick_check "$DB"
    [[ "$(sqlite3 "$DB" "SELECT value FROM settings WHERE key='webListen';")" == 127.0.0.1 ]] ||
        die 'Restored panel backend must bind only to 127.0.0.1.'
    if nginx -t > "$STAGING/nginx-test.log" 2>&1; then
        ok 'nginx configuration'
    else
        warn 'nginx configuration check failed; inspect nginx -t.'
        failed=1
    fi
    for service in x-ui nginx mtr-backend certbot.timer AdGuardHome; do
        [[ "$service" != AdGuardHome || "$ADGUARD_HOME" == true ]] || continue
        state=$(systemctl is-active "$service") || :
        if [[ "${RESTORED_ACTIVE[$service]}" == active ]]; then
            if [[ "$state" == active ]]; then ok "$service is active";
            else printf '[FAIL] %s is not active\n' "$service" >&2; failed=1; fi
        else
            case "$state" in inactive|failed) ok "$service remains stopped ($state)" ;;
                *) printf '[FAIL] Unexpected %s state: %s\n' "$service" "$state" >&2; failed=1 ;; esac
        fi
    done
    if [[ "${RESTORED_ACTIVE[x-ui]}" == active ]] && ! check_panel_listener; then
        printf '[FAIL] Restored localhost panel listener is missing or has an unexpected owner\n' >&2
        failed=1
    fi
    if [[ "$ADGUARD_HOME" == true ]]; then
        ok 'AdGuard Home existing credentials preserved'
    fi
    (( ! failed )) || die 'Restore failed mandatory health checks; archive is unchanged. Fix the cause and rerun restore.'
}

# Trusted static AGH contract, synchronized with assets/adguard/managed.sh by tests.
# Embedded so restore never sources an archive-provided shell helper for preflight.
agh_binary_hash() {
    case "$1" in
        amd64|x86_64) printf '%s\n' 7e247573e63ce771a5925d16ca4ca9344e6e888673244289dc302f0fdfdfbf4e ;;
        arm64|aarch64) printf '%s\n' 64a9b6fc6269247f1973cddbf285aa6ce866d11bd29546b0f4135ba31d2283c8 ;;
        *) return 1 ;;
    esac
}

agh_trusted_key() {
    local key="$AGH_DIR/AdGuardHome-public.gpg" fingerprint
    [[ -f "$key" && ! -L "$key" ]] || return 1
    fingerprint=$(gpg --batch --no-default-keyring --keyring "$key" --with-colons --fingerprint 2>/dev/null |
        awk -F: '$1 == "pub" { count++ } $1 == "fpr" && !seen++ { value=$10 } END { if (count == 1) print value }') || return 1
    [[ "$fingerprint" == "28645AC9776EC4C00BCE2AFC0FE641E7235E2EC6" ]]
}

agh_verify_binary() {
    local expected actual
    [[ -f "$AGH_DIR/AdGuardHome" && ! -L "$AGH_DIR/AdGuardHome" && -x "$AGH_DIR/AdGuardHome" ]] || return 1
    expected=$(agh_binary_hash "$1") || return 1
    actual=$(sha256sum "$AGH_DIR/AdGuardHome") || return 1
    [[ "${actual%% *}" != "$expected" ]] || return 0
    [[ -f "$AGH_DIR/AdGuardHome.sig" && ! -L "$AGH_DIR/AdGuardHome.sig" ]] || return 1
    agh_trusted_key &&
        gpgv --keyring "$AGH_DIR/AdGuardHome-public.gpg" \
            "$AGH_DIR/AdGuardHome.sig" "$AGH_DIR/AdGuardHome" >/dev/null 2>&1
}

agh_binary() {
    local version major minor patch baseline_major baseline_minor baseline_patch
    agh_verify_binary "${AGH_ARCH:-$(uname -m)}" || return 1
    version=$("$AGH_DIR/AdGuardHome" --version) || return 1
    [[ "$version" =~ ^AdGuard\ Home,\ version\ v([0-9]+)\.([0-9]+)\.([0-9]+)$ ]] || return 1
    major=${BASH_REMATCH[1]} minor=${BASH_REMATCH[2]} patch=${BASH_REMATCH[3]}
    IFS=. read -r baseline_major baseline_minor baseline_patch <<< "${AGH_INITIAL_VERSION:-v0.107.79}"
    baseline_major=${baseline_major#v}
    (( major > baseline_major || (major == baseline_major &&
       (minor > baseline_minor || (minor == baseline_minor && patch >= baseline_patch))) )) || return 1
    AGH_RUNNING_VERSION="v${major}.${minor}.${patch}"
}

agh_config() {
    [[ -d "$AGH_DIR" && ! -L "$AGH_DIR" && -f "$AGH_DIR/AdGuardHome.yaml" && ! -L "$AGH_DIR/AdGuardHome.yaml" &&
       -f "$AGH_DIR/managed.json" && ! -L "$AGH_DIR/managed.json" ]] || return 1
    local values
    values=$(python3 - "$AGH_DIR" "${AGH_DATA_ROOT:-$AGH_DIR}" <<'PY'
import json, pathlib, re, sys
root = pathlib.Path(sys.argv[1])
data_root = pathlib.Path(sys.argv[2])
m = json.loads((root / 'managed.json').read_text())
if not (m['version'] in ('v0.107.79', 'v0.107.80', 'v1.0.1') and m['arch'] in ('amd64', 'arm64')):
    raise ValueError('Invalid AGH version/architecture')
enabled = m.get('updates_enabled', False)
if type(enabled) is not bool:
    raise ValueError('Invalid AGH native-update contract')
if not (re.fullmatch(r'adg-[A-Za-z0-9]{12}', m['path'])):
    raise ValueError('Invalid AGH admin prefix')
doh_path = m.get('doh_path', 'dns-query')
if 'doh_path' in m and (not isinstance(doh_path, str) or not re.fullmatch(r'dns-[A-Za-z0-9]{12}', doh_path)):
    raise ValueError('Invalid AGH public DoH path')
domain = m['domain']
if not (isinstance(domain, str) and len(domain) <= 253 and '.' in domain):
    raise ValueError('Invalid AGH domain')
if not (all(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', label) for label in domain.split('.'))):
    raise ValueError('Invalid AGH domain labels')
if not (type(m['web_port']) is int and type(m['dns_port']) is int):
    raise ValueError('Invalid AGH integer ports')
if not (10000 <= m['web_port'] <= 65535 and 10000 <= m['dns_port'] <= 65535):
    raise ValueError('Invalid AGH high ports')
if not (m['web_port'] != m['dns_port']):
    raise ValueError('Invalid AGH distinct ports')
# Read only managed scalar/list fields in the canonical YAML written by AGH.
# Unrecognized representations fail closed; native --check-config handles YAML.
s = (root / 'AdGuardHome.yaml').read_text()
s = '\n'.join(line for line in s.splitlines() if not line.lstrip().startswith('#')) + '\n'
def section(name):
    matches = re.findall(r'^' + name + r':\s*\n((?:[ \t].*\n|\n)*)', s, re.M)
    if len(matches) != 1:
        raise ValueError('Invalid AGH required YAML section')
    return matches[0]
def indent(text):
    widths = [len(m[1]) for m in re.finditer(r'^( +)\S', text, re.M)]
    return ' ' * min(widths) if widths else ''
def value(text):
    # Bounded plain/quoted scalar forms, with optional YAML comments. Do not
    # interpret comments inside quotes as part of a different managed path.
    match = re.fullmatch(r"(?:'([^']*)'|\"([^\"\\]*)\"|([^#'\"]*?))(?:\s+#.*)?\s*", text.strip())
    if match is None:
        raise ValueError('Unsupported AGH managed scalar representation')
    return next(part for part in match.groups() if part is not None).strip()
def scalar(text, key):
    matches = re.findall(r'^' + indent(text) + key + r':\s*(.*?)\s*$', text, re.M)
    if len(matches) != 1:
        raise ValueError('Invalid AGH unique YAML field')
    return value(matches[0])
def nested(text, key):
    lines = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip() == indent(text) + key + ':']
    if len(starts) != 1:
        raise ValueError('Invalid AGH required nested section')
    result = []
    for line in lines[starts[0]+1:]:
        if line.strip() and len(line)-len(line.lstrip()) <= len(indent(text)):
            break
        result.append(line)
    return ''.join(result)
schemas = re.findall(r'^schema_version:\s*([0-9]+)\s*(?:#.*)?$', s, re.M)
if len(schemas) != 1 or int(schemas[0]) < 34:
    raise ValueError('Invalid AGH schema')
http, dns, tls = section('http'), section('dns'), section('tls')
if not (scalar(http, 'address') == '127.0.0.1:' + str(m['web_port'])):
    raise ValueError('Invalid AGH loopback HTTP address')
if not (scalar(dns, 'port') == str(m['dns_port'])):
    raise ValueError('Invalid AGH DNS port')
hosts = re.findall(r'^' + indent(dns) + r'bind_hosts:\s*\n((?: +- .*\n)+)', dns, re.M)
if not (len(hosts) == 1 and [value(x) for x in re.findall(r'^ +- (.*)$', hosts[0], re.M)] == ['127.0.0.1']):
    raise ValueError('Invalid AGH loopback DNS bind')
if not (scalar(tls, 'enabled') == 'false'):
    raise ValueError('Invalid AGH native TLS disabled')
if scalar(nested(http, 'doh'), 'insecure_enabled') != 'true':
    raise ValueError('Invalid AGH DoH insecure bridge')
for part in ('querylog', 'statistics'):
    p = section(part) if re.search(r'^' + part + ':', s, re.M) else ''
    if p and re.search(r'^' + indent(p) + 'dir_path:', p, re.M):
        directory = scalar(p, 'dir_path')
        if not (not directory or pathlib.Path(directory).resolve().is_relative_to(data_root.resolve())):
            raise ValueError('Invalid AGH managed data directory')
for k in ('web_port', 'dns_port', 'path', 'domain', 'arch', 'version'):
    print(m[k])
print('yes' if enabled else 'no')
print(doh_path)
PY
    ) || return 1
    local -a fields
    mapfile -t fields <<< "$values"
    AGH_WEB_PORT=${fields[0]} AGH_DNS_PORT=${fields[1]} AGH_PATH=${fields[2]} AGH_DOMAIN=${fields[3]} AGH_ARCH=${fields[4]}
    AGH_INITIAL_VERSION=${fields[5]} AGH_UPDATES_ENABLED=${fields[6]} AGH_DOH_PATH=${fields[7]}
    # Reinstall checks ownership without executing an existing binary.
    [[ ${1:-} != ownership ]] || return 0
    agh_binary && "$AGH_DIR/AdGuardHome" -c "$AGH_DIR/AdGuardHome.yaml" -w "$AGH_DIR" --check-config
}

agh_unit() {
    local unit loaded
    # Never reload a possibly foreign unit or expose its arguments.
    unit=$(systemctl cat AdGuardHome) || return 1
    loaded=$(systemctl show -p ExecStart -p NeedDaemonReload AdGuardHome) || return 1
    python3 - "$AGH_DIR" "$AGH_UPDATES_ENABLED" 3<<< "$unit" 4<<< "$loaded" <<'PY'
import shlex, sys
root, updates = sys.argv[1:]
commands = []
with open(3) as unit:
    for line in unit:
        key, sep, value = line.partition('=')
        if sep and key.strip() == 'ExecStart':
            if value.strip():
                commands.append(value)
            else:
                commands.clear()  # A drop-in may reset the list.
if len(commands) != 1:
    raise ValueError('Invalid AGH unique ExecStart')
args = shlex.split(commands[0])
if not args or args[0] != root + '/AdGuardHome':
    raise ValueError('Invalid AGH service executable')
# The supported arguments contain no whitespace. Compare the complete command
# to the manager's view, including the executable, before trusting the unit.
with open(4) as loaded:
    properties = loaded.read().splitlines()
current = [line for line in properties if line.startswith('ExecStart=')]
expected = f'ExecStart={{ path={args[0]} ; argv[]={" ".join(args)} ; ignore_errors=no ;'
if 'NeedDaemonReload=no' not in properties or len(current) != 1 or not current[0].startswith(expected):
    raise ValueError('Unconfirmed loaded AGH ExecStart')
# Accept the short/long and --name=value spellings of the same bounded
# service contract. Reject duplicate or unknown options rather than counting
# words, which makes harmless serialization changes look like foreign units.
aliases = {'-c': 'config', '--config': 'config', '-w': 'work', '--work-dir': 'work',
           '-s': 'service', '--service': 'service', '--no-check-update': 'disabled'}
options = {}
tokens = iter(args[1:])
for token in tokens:
    key, equals, value = token.partition('=')
    name = aliases.get(key)
    if name is None or name in options:
        raise ValueError('Invalid AGH service option')
    if name == 'disabled':
        value = value if equals else 'true'
        if value not in ('true', 'false'):
            raise ValueError('Invalid AGH native-update flag')
    elif not equals:
        value = next(tokens, None)
    options[name] = value
if options.get('config') != root + '/AdGuardHome.yaml':
    raise ValueError('Invalid AGH explicit config file')
if options.get('work') != root:
    raise ValueError('Invalid AGH explicit work directory')
legacy = updates == 'no'
if (options.get('disabled', 'false') == 'true') != legacy:
    raise ValueError('Invalid AGH native-update flag')
if options.get('service') != 'run':
    raise ValueError('Invalid AGH service run action')
# Upstream records the install caller's cwd as systemd WorkingDirectory.
# AGH's effective data directory is the explicit -w/--work-dir checked above;
# do not reject the official unit merely because those two directories differ.
PY
}

agh_snippet() {
    local doh_path=${AGH_DOH_PATH:-dns-query} client_route='' exact_rewrite='' client_rewrite=''
    local reset_ip_headers=''
    if [[ ${1:-} != legacy && ${1:-} != pre-ip-headers ]]; then
        reset_ip_headers=$'    proxy_set_header CF-Connecting-IP "";\n    proxy_set_header True-Client-IP "";\n'
    fi
    # AdGuard Home ValidateClientID: one hostname label, 1..63 bytes.
    local client_id='[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?'
    if [[ ${1:-} == legacy ]]; then
        doh_path=dns-query
    else
        if [[ $doh_path != dns-query ]]; then
            exact_rewrite=$'    rewrite ^ /dns-query break;\n'
            client_rewrite='    rewrite ^ /dns-query/$agh_doh_client_id break;'$'\n'
            client_id="(?<agh_doh_client_id>${client_id})"
        fi
        client_route=$'\n'$(cat <<EOFCLIENT
location ~ "^/${doh_path}/${client_id}\$" {
    limit_except GET POST { deny all; }
${client_rewrite}    proxy_pass http://127.0.0.1:${AGH_WEB_PORT};
    proxy_http_version 1.1;
    proxy_set_header Host \$host;
    proxy_set_header X-Real-IP \$remote_addr;
    proxy_set_header X-Forwarded-For \$remote_addr;
    proxy_set_header X-Forwarded-Proto https;
${reset_ip_headers}    proxy_buffering off;
    proxy_intercept_errors off;
    access_log off;
}
EOFCLIENT
        ) || return 1
    fi
    cat <<EOFNG
# Integrated AdGuard Home (project-owned).
location = /${doh_path} {
    limit_except GET POST { deny all; }
${exact_rewrite}    proxy_pass http://127.0.0.1:${AGH_WEB_PORT};
    proxy_http_version 1.1;
    proxy_set_header Host \$host;
    proxy_set_header X-Real-IP \$remote_addr;
    proxy_set_header X-Forwarded-For \$remote_addr;
    proxy_set_header X-Forwarded-Proto https;
${reset_ip_headers}    proxy_buffering off;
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
${reset_ip_headers}    proxy_intercept_errors off;
    add_header X-Robots-Tag "noindex, nofollow" always;
}${client_route}
EOFNG
}

matches_agh_snippet() {
    [[ -f "$1" && ! -L "$1" ]] &&
        { cmp -s "$1" <(agh_snippet) || cmp -s "$1" <(agh_snippet pre-ip-headers) ||
          { [[ $AGH_DOH_PATH == dns-query ]] && cmp -s "$1" <(agh_snippet legacy); }; }
}

# Restore replaces the whole AGH directory even when the archive omits AGH.
# Establish target ownership separately, before pausing any service. Recovery
# of an interrupted replacement uses its existing journal and snapshot.
preflight_target_adguard() (
    local AGH_DIR=/opt/AdGuardHome AGH_DATA_ROOT=/opt/AdGuardHome
    local unit=/etc/systemd/system/AdGuardHome.service fragment present=n
    local snippet=/etc/nginx/snippets/x-ui-auto-optional/adguard.conf
    local helper=/usr/local/lib/3x-ui-pro/managed-adguard.sh
    if [[ -e $unit || -L $unit ]] || systemctl cat AdGuardHome >/dev/null 2>&1 ||
       systemctl is-active --quiet AdGuardHome 2>/dev/null; then
        present=y
        fragment=$(systemctl show -p FragmentPath --value AdGuardHome) || die 'AGH: cannot read FragmentPath / не удалось прочитать FragmentPath.'
        [[ $fragment == "$unit" && -f $unit && ! -L $unit ]] ||
            die "AGH: чужая служба / unowned service: ${fragment:-$unit}"
    fi
    if [[ ${1:-} == resume && $present != y ]]; then
        die "AGH: невозможно проверить запуск / missing unit for restart: $unit"
    fi
    [[ ! -e /etc/nginx/snippets/adguard.conf && ! -L /etc/nginx/snippets/adguard.conf ]] ||
        die 'AGH: неизвестный маршрут / unowned route: /etc/nginx/snippets/adguard.conf'
    if [[ $present == n && ! -e $AGH_DIR && ! -L $AGH_DIR && ! -e $snippet && ! -L $snippet ]]; then
        return 0
    fi
    agh_config ownership >/dev/null 2>&1 ||
        die "AGH: не подтверждено соответствие / cannot match $AGH_DIR/managed.json and AdGuardHome.yaml."
    [[ -n ${ARCH:-} ]] || host_identity  # Standalone recovery runs before cmd_restore.
    [[ $AGH_ARCH == "$ARCH" ]] || die "AGH: другая архитектура / architecture mismatch: $AGH_DIR/managed.json"
    [[ -f $helper && ! -L $helper ]] || die "AGH: нет файла проекта / missing project file: $helper"
    # A project installation can stop after publishing its metadata but before
    # installing the unit or nginx route. Check each of them when present.
    [[ $present == n ]] || agh_unit >/dev/null 2>&1 ||
        die "AGH: неизвестная команда / unrecognized ExecStart: $unit"
    [[ ! -e $snippet && ! -L $snippet ]] || matches_agh_snippet "$snippet" ||
        die "AGH: неизвестный маршрут / unowned route: $snippet"
)

preflight_staged_adguard() (
    local AGH_DIR="$STAGING/files/opt/AdGuardHome"
    local AGH_DATA_ROOT=/opt/AdGuardHome
    local snippet="$STAGING/files/etc/nginx/snippets/x-ui-auto-optional/adguard.conf"
    # Authenticate using trusted host-architecture hashes before ANY staged execution.
    agh_verify_binary "$ARCH" ||
        die 'Staged AdGuard Home executable SHA256 mismatch; target state was not changed.'
    agh_config && [[ "$AGH_ARCH" == "$ARCH" ]] &&
        [[ "$AGH_RUNNING_VERSION" == "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["adguard_version"])' "$STAGING/meta.json")" ]] ||
        die 'Staged AdGuard Home configuration/binary contract is invalid; target state was not changed.'
    matches_agh_snippet "$snippet" || die 'Staged AdGuard Home nginx snippet is invalid; target state was not changed.'
)

preflight_staged_core() {
    local domains panel reality vision hook="$STAGING/files/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx"
    domains=$(restored_certificate_domains "$hook") || die 'Unexpected staged project deploy hook; archive code was not executed.'
    panel=${domains%%$'\n'*} reality=${domains#*$'\n'}
    render_certificate_hook "$panel" "$reality" > "$STAGING/current-hook"
    vision=$(restored_vision_domain "$STAGING/files/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision") || die 'Invalid staged Vision hook.'
    python3 - "$STAGING/files" "$DB" /etc/nginx /etc/letsencrypt /root/cert /var/www \
        "$panel" "$reality" "$STAGING/nginx-validation" "$vision" <<'PY'
import json, os, pathlib, re, shutil, sqlite3, sys
from configobj import ConfigObj
from cryptography import x509
from cryptography.hazmat.primitives import serialization
root, dbpath, nginx, letsencrypt, certroot, webroot, panel, reality, validation, vision = sys.argv[1:]
root, validation = pathlib.Path(root), pathlib.Path(validation)
def staged(path, tls_reference=False):
    # Resolve every archived symlink component without consulting live certificates.
    if '..' in pathlib.PurePosixPath(str(path)).parts: raise ValueError('Staged path escaped private state')
    p = root / str(path).lstrip('/')
    for _ in range(32):
        if tls_reference and p.is_relative_to(root / letsencrypt.lstrip('/')):
            parts = p.relative_to(root / letsencrypt.lstrip('/')).parts
            if len(parts) != 3 or parts[1] not in (panel, reality, *([vision] if vision else [])):
                raise ValueError('Unowned staged Certbot TLS reference: ' + str(path))
            # Match exactly what stage_project_certificates copies, at every link hop.
            live = parts[0] == 'live' and parts[2] in ('cert.pem','chain.pem','fullchain.pem','privkey.pem')
            archive = (parts[0] == 'archive' and re.fullmatch(r'(cert|chain|fullchain|privkey)[0-9]+\.pem', parts[2])
                       and not p.is_symlink())
            if not (live or archive):
                raise ValueError('Non-restorable staged Certbot TLS reference: ' + str(path))
        relative = p.relative_to(root)
        current = root
        for i, component in enumerate(relative.parts):
            current /= component
            if current.is_symlink():
                target = os.readlink(current)
                destination = root / target.lstrip('/') if target.startswith('/') else current.parent / target
                p = pathlib.Path(os.path.normpath(destination.joinpath(*relative.parts[i+1:])))
                if not p.is_relative_to(root): raise ValueError('Staged link escaped private state')
                break
        else:
            if not p.is_file(): raise ValueError('Missing staged file: ' + str(path))
            return p
    raise ValueError('Staged link cycle')
# A default 404 masquerade in panel JSON is equivalent to no cover.
cover_site = root / (nginx+'/sites-available/hysteria-cover.conf').lstrip('/')
cover_enabled = root / (nginx+'/sites-enabled/hysteria-cover.conf').lstrip('/')
stream_path = root / (nginx+'/stream-enabled/stream.conf').lstrip('/')
stream_text = staged(nginx+'/stream-enabled/stream.conf').read_text() if os.path.lexists(stream_path) else ''
xray_blocks = re.findall(r'\bupstream\s+xray\s*\{([^{}]*)\}', stream_text)
cover_rows = []
with sqlite3.connect(staged(dbpath).as_uri()+'?mode=ro',uri=True) as cover_db:
    node = 'node_id' if any(r[1] == 'node_id' for r in cover_db.execute('PRAGMA table_info(inbounds)')) else 'NULL'
    local_filter = ' AND (node_id IS NULL OR node_id=0)' if node == 'node_id' else ''
    for row in cover_db.execute("SELECT listen,port,stream_settings,"+node+" FROM inbounds WHERE protocol='hysteria'"+local_filter):
        stream_settings = json.loads(row[2])
        if str(row[1]) == '443':
            masq = stream_settings.get('hysteriaSettings',{}).get('masquerade')
            if masq is None: masq = {}
            if not isinstance(masq, dict): raise ValueError('Invalid staged Hysteria2 masquerade object')
            cover_rows.append((row,stream_settings,masq))
new_cover = (os.path.lexists(cover_site) or os.path.lexists(cover_enabled) or
             any('backup' in block for block in xray_blocks) or
             any(masq.get('type','') != '' for _,_,masq in cover_rows))
if new_cover:
    if len(cover_rows) != 1 or len(xray_blocks) != 1: raise ValueError('Ambiguous staged Hysteria cover')
    row, hs, masq = cover_rows[0]; tls = hs.get('tlsSettings',{})
    if row[0] not in ('','0.0.0.0') or hs.get('hysteriaSettings',{}).get('version') != 2 or hs.get('network') != 'hysteria':
        raise ValueError('Unexpected staged Hysteria2 listener or transport')
    if masq.get('type') != 'proxy': raise ValueError('Staged Hysteria2 cover requires proxy mode')
    if masq.get('url') != 'unix:/run/3x-ui-hysteria-cover.sock': raise ValueError('Unexpected staged Hysteria2 cover backend')
    if masq.get('rewriteHost',False) is not False: raise ValueError('Staged Hysteria2 cover must preserve Host')
    if hs.get('security') != 'tls': raise ValueError('Staged Hysteria2 cover requires TLS')
    if tls.get('serverName') != reality or tls.get('rejectUnknownSni') is not True:
        raise ValueError('Unexpected staged Hysteria2 SNI policy')
    if len(tls.get('certificates',[])) != 1: raise ValueError('Ambiguous staged Hysteria2 TLS certificates')
    cert = tls['certificates'][0]
    if cert.get('certificateFile') != letsencrypt+'/live/'+reality+'/fullchain.pem' or cert.get('keyFile') != letsencrypt+'/live/'+reality+'/privkey.pem':
        raise ValueError('Unowned Hysteria REALITY certificate')
    for key in ('certificateFile','keyFile'): staged(cert[key],tls_reference=True)
    if ''.join(xray_blocks[0].split()) != 'server127.0.0.1:8443max_fails=0;server127.0.0.1:9443backup;':
        raise ValueError('Unknown staged REALITY backup upstream')
    expected_cover = '''# Managed by 3x-ui Auto Nginx: Hysteria2 cover
server {
    listen unix:/run/3x-ui-hysteria-cover.sock;
    server_name %s;
    server_tokens off;
    absolute_redirect off;
    autoindex off;
    root /var/www/html/cover-reality;
    index index.html;
    if ($host !~* ^%s$) { return 404; }
    location / { error_page 404 /404.html; try_files $uri $uri/ =404; }
}
''' % (reality,reality.replace('.',r'\.'))
    if staged(nginx+'/sites-available/hysteria-cover.conf').read_text() != expected_cover:
        raise ValueError('Unknown staged Hysteria static backend')
    if not cover_enabled.is_symlink() or os.readlink(cover_enabled) != nginx+'/sites-available/hysteria-cover.conf':
        raise ValueError('Unknown staged Hysteria activation link')
    with sqlite3.connect(staged(dbpath).as_uri()+'?mode=ro',uri=True) as cover_db:
        reals = [json.loads(value) for value, in cover_db.execute("SELECT stream_settings FROM inbounds WHERE protocol='vless' AND listen='127.0.0.1' AND port=8443"+local_filter)]
    if len(reals) != 1 or reals[0].get('realitySettings',{}).get('xver') != 1:
        raise ValueError('REALITY backup requires its known PROXY v1 fallback')

for domain in (panel, reality, *([vision] if vision else [])):
    if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?', domain):
        raise ValueError('Invalid saved domain')
    live = letsencrypt + '/live/' + domain
    cfg = ConfigObj(str(staged(letsencrypt + '/renewal/' + domain + '.conf')), file_error=True, encoding='utf-8')
    params = cfg['renewalparams']
    for key, filename in (('fullchain','fullchain.pem'), ('privkey','privkey.pem')):
        if cfg.get(key) != live + '/' + filename: raise ValueError('Unexpected lineage reference')
    cert = x509.load_pem_x509_certificate(staged(live + '/fullchain.pem').read_bytes())
    key = serialization.load_pem_private_key(staged(live + '/privkey.pem').read_bytes(), password=None)
    public = lambda k: k.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    if public(cert.public_key()) != public(key.public_key()): raise ValueError('Certificate/private key mismatch')
    names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
    if set(names) != {domain}: raise ValueError('Wrong certificate SAN')
    import datetime
    zone = datetime.timezone.utc
    now = datetime.datetime.now(zone)
    start = getattr(cert, 'not_valid_before_utc', None) or cert.not_valid_before.replace(tzinfo=zone)
    end = getattr(cert, 'not_valid_after_utc', None) or cert.not_valid_after.replace(tzinfo=zone)
    if not start <= now < end:
        (root.parent/'tls-not-current').touch()
        issue = 'истёк / expired' if now >= end else 'ещё не действует / not yet valid'
        print(f'[WARN] {domain}: сертификат из архива / archived certificate {issue}. '
              'Восстановление заменит текущий сертификат. / Restore will replace the current certificate.', file=sys.stderr)
    roots = params.get('webroot_path', [])
    if isinstance(roots, str): roots = [roots]
    mapping = params.get('webroot_map', {})
    effective = mapping.get(domain) if domain in mapping else (roots[-1] if roots else None)
    if params.get('authenticator') != 'webroot' or effective != webroot + '/acme':
        raise ValueError('Invalid staged webroot renewal')
    if any(params.get(k) for k in ('pre_hook','post_hook','renew_hook','deploy_hook')):
        raise ValueError('Unexpected per-lineage hook')
# Vision ownership comes from the canonical hook/lineage and managed nginx, not editable inbounds/Hosts.
site=root / (nginx+'/sites-available/vision.conf').lstrip('/')
acme=root / (nginx+'/sites-available/vision-acme.conf').lstrip('/')
if not vision:
    # A user-defined remark or filename in an older archive is not ownership.
    for path in (site,acme):
        if path.exists() or path.is_symlink():
            saved=staged('/'+str(path.relative_to(root)))
            if saved.read_text().startswith('# Managed by 3x-ui Auto Nginx: Vision\n'):
                raise ValueError('Managed Vision artifacts without trusted declaration')
else:
    site=staged(nginx+'/sites-available/vision.conf')
    if staged(nginx+'/sites-enabled/vision.conf')!=site:
        raise ValueError('Inactive or redirected Vision fallback')
    if vision in (panel,reality): raise ValueError('Conflicting Vision domain')
    match=re.search(r'^    listen 127\.0\.0\.1:(\d+) proxy_protocol;$',site.read_text(),re.M)
    if not match: raise ValueError('Invalid plaintext Vision fallback')
    fallback=int(match[1])
    if not 1024<=fallback<=65535: raise ValueError('Invalid Vision fallback port')
    expected_site=f"""# Managed by 3x-ui Auto Nginx: Vision
server {{
    listen 127.0.0.1:{fallback} proxy_protocol;
    server_name {vision};
    server_tokens off;
    root {webroot}/html;
    index index.html;
    real_ip_header proxy_protocol;
    set_real_ip_from 127.0.0.1;
    if ($host != {vision}) {{ return 404; }}
    location / {{ try_files $uri $uri/ =404; }}
}}
"""
    cover_site=expected_site.replace(f'root {webroot}/html;',f'root {webroot}/html/cover-vision;').replace(
        '    location / {','    error_page 404 /404.html;\n    location / {',1)
    redirect_cover_site=cover_site.replace('    error_page 404 /404.html;',
        '    absolute_redirect off;\n    error_page 404 /404.html;',1)
    limited_cover_site=redirect_cover_site.replace(
        'location / { try_files $uri $uri/ =404; }', 'include snippets/xui-cover-static.conf;')
    if site.read_text() not in (expected_site,cover_site,redirect_cover_site,limited_cover_site):
        raise ValueError('Unsafe Vision fallback site')
    streamtext=staged(nginx+'/stream-enabled/stream.conf').read_text()
    upstreams=re.findall(r'^upstream vision \{ server 127\.0\.0\.1:(\d+); \}$',streamtext,re.M)
    if (streamtext.count(f'    {vision} vision;')!=1 or
        len(upstreams)!=1 or not 1024<=int(upstreams[0])<=65535 or int(upstreams[0])==fallback):
        raise ValueError('Vision SNI mapping mismatch')

# Verify the existing runtime certificate references too, never a live-host fallback.
with sqlite3.connect(staged(dbpath)) as db:
    # User TLS settings need not match the seed, but referenced files must survive Restore.
    # Never let a restored active inbound silently borrow a target-only certificate/key.
    for protocol, stream_json in db.execute('SELECT protocol,stream_settings FROM inbounds WHERE enable=1' + local_filter):
        stream = {} if protocol == 'amneziawg' and stream_json == '' else json.loads(stream_json)
        if stream.get('security') == 'tls':
            for pair in stream.get('tlsSettings',{}).get('certificates',[]):
                for name in ('certificateFile','keyFile'):
                    if not pair.get(name): continue
                    staged(pair[name], tls_reference=True)
    rows = db.execute('SELECT key,value FROM settings').fetchall()
    settings = dict(rows)
    for name in ('webListen','webPort','webBasePath','webCertFile','webKeyFile',
                 'subListen','subCertFile','subKeyFile','subPort','subPath','subJsonPath'):
        if sum(k == name for k,v in rows) != 1: raise ValueError('Missing/duplicate setting: ' + name)
    if settings['webListen'] not in ('','127.0.0.1'): raise ValueError('Unexpected panel listen setting')
    if settings['subListen'] != '127.0.0.1':
        raise ValueError('Unexpected subscription listener')
    # upstream x-ui cert sets both listeners to the same panel-domain TLS lineage.
    for setting, filename in (('webCertFile','fullchain.pem'),('webKeyFile','privkey.pem'),
                              ('subCertFile','fullchain.pem'),('subKeyFile','privkey.pem')):
        expected = certroot + '/' + panel + '/' + filename
        if settings[setting] != expected: raise ValueError('Unexpected managed TLS reference: ' + setting)
        # Old v3 may omit compatibility links: recreate only these two known links in staging.
        link = root / expected.lstrip('/')
        if not link.exists() and not link.is_symlink():
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(letsencrypt + '/live/' + panel + '/' + filename)
        if staged(expected).read_bytes() != staged(letsencrypt + '/live/' + panel + '/' + filename).read_bytes():
            raise ValueError('Managed TLS reference does not match panel lineage: ' + setting)
    port, panel_port = settings['subPort'], settings['webPort']
    if not re.fullmatch(r'[0-9]{1,5}',panel_port) or not 1 <= int(panel_port) <= 65535:
        raise ValueError('Invalid panel port')
    panel_base = settings['webBasePath']
    if not re.fullmatch(r'/(?:[A-Za-z0-9_-]+/)+',panel_base):
        raise ValueError('Unexpected managed panel base path')
    if not re.fullmatch(r'[0-9]{1,5}',port) or not 1 <= int(port) <= 65535 or port == panel_port:
        raise ValueError('Invalid subscription port')
    sub, jsonpath = settings['subPath'], settings['subJsonPath']
    if not re.fullmatch(r'/(?:[A-Za-z0-9_-]+/)+',sub) or not re.fullmatch(r'/(?:[A-Za-z0-9_-]+/)+',jsonpath):
        raise ValueError('Unexpected managed subscription paths')
    # Repair only the exact old project-generated JSON URI, in the private staged DB.
    modern_json_uri = 'https://' + panel + jsonpath
    legacy_json_uri = modern_json_uri.rstrip('/') + '?name='
    enabled = [v for k,v in rows if k == 'subJsonEnable']
    if len(enabled) > 1 or (enabled and enabled[0] not in ('','true','false','True','False','TRUE','FALSE','t','f','T','F','1','0')):
        raise ValueError('Invalid/duplicate managed JSON enable setting')
    if sum(k == 'subJsonURI' for k,v in rows) > 1: raise ValueError('Duplicate JSON URI setting')
    # Missing/empty enable uses upstream's false default. Never enable on the user's behalf.
    if enabled == ['true'] and settings.get('subJsonURI') == legacy_json_uri:
        db.execute('UPDATE settings SET value=? WHERE key=?', (modern_json_uri, 'subJsonURI'))
    # Only the three exact installer-managed Host/inbound topologies may be migrated.
    managed_ids = set()
    for profile in ('reality','ws','xhttp'):
        hosts = db.execute('SELECT inbound_id,sort_order,address,port,security FROM hosts WHERE remark=?',
                           (profile,)).fetchall()
        # Only exact historical Host relationships are candidates. Deleted/edited profiles
        # are user state, not evidence that a historical repair is required.
        hosts = [h for h in hosts if h[1:] == (0,panel,443,'same' if profile == 'reality' else 'tls')]
        if not hosts: continue
        for iid in {h[0] for h in hosts}:
            inbound = db.execute('SELECT protocol,listen,port,tag,stream_settings,settings FROM inbounds WHERE id=?',
                                 (iid,)).fetchall()
            if not inbound: continue
            if len(inbound) != 1: raise ValueError('Ambiguous managed VLESS inbound: ' + profile)
            protocol, listen, number, tag, stream_json, settings_json = inbound[0]
            stream, inbound_settings = json.loads(stream_json), json.loads(settings_json)
            valid = protocol == 'vless' and isinstance(stream, dict) and isinstance(inbound_settings, dict)
            if profile == 'reality':
                valid = valid and (listen,str(number),tag,stream.get('network'),stream.get('security')) == (
                    '127.0.0.1','8443','inbound-8443','tcp','reality')
                valid = valid and stream.get('realitySettings',{}).get('target') == '127.0.0.1:9443'
                valid = valid and stream.get('realitySettings',{}).get('serverNames') == [reality]
                valid = valid and stream.get('tcpSettings',{}).get('acceptProxyProtocol') is True
            elif profile == 'ws':
                valid = valid and listen == '127.0.0.1' and str(number).isdigit() and 1024 <= int(number) <= 65535
                valid = valid and tag == 'inbound-' + str(number) and stream.get('network') == 'ws' and stream.get('security') == 'none'
                ws = stream.get('wsSettings',{})
                valid = valid and ws.get('host') == panel and ws.get('acceptProxyProtocol') is False
                valid = valid and isinstance(ws.get('path'),str) and bool(re.fullmatch('/'+str(number)+r'/[A-Za-z0-9]+',ws['path']))
            else:
                socket = '/dev/shm/uds2023.sock,0666'
                valid = valid and (listen,str(number),tag,stream.get('network'),stream.get('security')) == (
                    socket,'0','inbound-'+socket+':0|','xhttp','none')
                xhttp = stream.get('xhttpSettings',{})
                valid = valid and xhttp.get('mode') == 'stream-up' and isinstance(xhttp.get('path'),str)
                valid = valid and bool(re.fullmatch(r'/[A-Za-z0-9]+',xhttp['path']))
            if not valid: continue
            encryption = inbound_settings.get('encryption','')
            if not isinstance(encryption,str): raise ValueError('Invalid managed VLESS encryption: ' + profile)
            if not encryption:
                if (len(hosts)!=1 or iid in managed_ids or
                        db.execute('SELECT count(*) FROM inbounds WHERE tag=?',(tag,)).fetchone()[0] != 1):
                    raise ValueError('Ambiguous managed VLESS identity; staged migration refused: ' + profile)
                inbound_settings['encryption'] = 'none'
                db.execute('UPDATE inbounds SET settings=? WHERE id=?',(json.dumps(inbound_settings),iid))
            managed_ids.add(iid)
    # Only an exact old project Trojan/Host/route relationship is repaired in staging.
    # Custom profiles and already-separated method names are left untouched.
    shared = staged(nginx + '/snippets/includes.conf').read_text()
    for iid, listen, number, tag, stream_json in db.execute(
            "SELECT id,listen,port,tag,stream_settings FROM inbounds WHERE protocol='trojan'").fetchall():
        stream = json.loads(stream_json)
        if not isinstance(stream,dict): continue
        grpc = stream.get('grpcSettings',{})
        if not isinstance(grpc,dict): continue
        service = grpc.get('serviceName','')
        if (listen != '127.0.0.1' or not str(number).isdigit() or not 1024 <= int(number) <= 65535 or
                tag != 'inbound-' + str(number) or stream.get('network') != 'grpc' or
                stream.get('security') != 'none' or grpc.get('authority') != panel or
                grpc.get('multiMode') is not False or not isinstance(service,str) or
                not re.fullmatch('/'+str(number)+r'/[A-Za-z0-9]+',service)):
            continue
        hosts = db.execute('SELECT sort_order,address,port,security FROM hosts '
                           "WHERE inbound_id=? AND remark='trojan'",(iid,)).fetchall()
        if (0,panel,443,'tls') not in hosts: continue
        blocks = re.findall(r'^\s*location\s+=\s+'+re.escape(service)+r'\s*\{.*?^\s*\}',shared,re.M|re.S)
        expected = '''location = %s {
        if ($hack = 1) { return 404; }
        client_max_body_size 0;
        client_body_timeout 1d;
        grpc_read_timeout 1d;
        grpc_socket_keepalive on;
        grpc_set_header Host $host;
        grpc_pass grpc://127.0.0.1:%s;
    }''' % (service, number)
        if not blocks or any(' '.join(b.split()) != ' '.join(expected.split()) for b in blocks):
            continue
        if len(blocks) != 1 or hosts.count((0,panel,443,'tls')) != 1:
            raise ValueError('Ambiguous managed gRPC Host/route; staged migration refused')
        if db.execute('SELECT count(*) FROM inbounds WHERE tag=?',(tag,)).fetchone()[0] != 1:
            raise ValueError('Ambiguous managed gRPC tag; staged migration refused')
        grpc['serviceName'] = service + '|' + service.rsplit('/',1)[1] + '-multi'
        db.execute('UPDATE inbounds SET stream_settings=? WHERE id=?',(json.dumps(stream),iid))
    jsonpath = jsonpath.rstrip('/')
    expected = {sub, '= ' + sub.rstrip('/'), '~ ^' + sub + '(?<clash_sub_id>[^/]+)$',
                '/assets','/assets/',jsonpath,jsonpath + '/'}
    include = staged(nginx + '/snippets/includes.conf')
    text, location, depth, seen = include.read_text(), None, 0, set()
    for line in text.splitlines(keepends=True):
        match = re.match(r'\s*location\s+(.+?)\s*\{',line)
        if match:
            if depth: raise ValueError('Nested/ambiguous managed location')
            location = match[1]
        proxy = re.search(r'proxy_pass (https?)://127\.0\.0\.1:' + re.escape(port) + r';',line)
        if proxy:
            if location not in expected or location in seen: raise ValueError('Unexpected subscription backend context')
            if proxy[1] != 'https': raise ValueError('Subscription TLS DB requires HTTPS nginx backend')
            seen.add(location)
        # Installer-managed locations contain no brace-bearing literals.
        depth += line.count('{') - line.count('}')
        if depth == 0: location = None
        if depth < 0: raise ValueError('Invalid managed location braces')
    if depth: raise ValueError('Incomplete managed subscription routes')
    if seen == expected - {'/assets','/assets/'}:
        # New layout keeps only native root assets in the panel vhost. The
        # subscription-prefixed HTML assets still use the unchanged shared route.
        main = staged(nginx + '/sites-available/' + panel).read_text()
        assets = re.findall(r'^[ \t]*location[ \t]+(/assets/?)[ \t]*\{([^{}\n]*)\}[ \t]*$',main,re.M)
        owner = 'proxy_pass https://127.0.0.1:' + port + ';'
        asset_route = r'\blocation\s+(?:=\s+|\^~\s+)?/assets(?:/|\s)'
        if (len(assets) != 2 or {name for name,body in assets} != {'/assets','/assets/'} or
                any(body.split() != owner.split() for name,body in assets) or
                re.search(asset_route,text) or
                re.search(asset_route,staged(nginx + '/sites-available/' + reality).read_text())):
            raise ValueError('Unknown native subscription asset ownership')
    elif seen != expected:
        raise ValueError('Incomplete managed subscription routes')
    db.execute("UPDATE settings SET value='127.0.0.1' WHERE key='webListen' AND value='' ")
# Remove only the two exact old managed panel proxies from the staged camouflage vhost.
# The main panel vhost and shared include are intentionally outside this migration.
camouflage = staged(nginx + '/sites-available/' + reality)
text = camouflage.read_text()
for path in (panel_base, panel_base.rstrip('/')):
    block = f'''    location {path} {{
        proxy_redirect off;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_pass http://127.0.0.1:{panel_port};
    }}
'''
    if text.count(block) > 1:
        raise ValueError('Duplicate legacy REALITY panel location')
    text = text.replace(block, '', 1)
for location in re.findall(r'\blocation\s+([^{};\n]+?)\s*\{',text):
    # A custom/mismatched panel route is not safe to guess or silently preserve.
    if re.search(re.escape(panel_base.rstrip('/')) + r'(?:[^A-Za-z0-9_-]|$)',location):
        raise ValueError('Unexpected REALITY panel location; staged migration refused')
camouflage.write_text(text)
# Private nginx representation, including absolute archived cert/module symlinks.
validation.mkdir(mode=0o700)
for base in (nginx, letsencrypt, certroot):
    destination = validation / base.lstrip('/')
    destination.parent.mkdir(parents=True,exist_ok=True)
    shutil.copytree(root / base.lstrip('/'),destination,symlinks=True)
bases = (nginx, letsencrypt, certroot, webroot, '/var/log/nginx')
for p in list(validation.rglob('*')):
    if not p.is_symlink(): continue
    target = os.readlink(p)
    if target.startswith('/') and any(target == b or target.startswith(b + '/') for b in bases):
        p.unlink(); p.symlink_to(validation / target.lstrip('/'))
    elif target.startswith('/usr/share/nginx/modules-available/'):
        content = pathlib.Path(target).read_text(); p.unlink(); p.write_text(content)
    elif target.startswith('/usr/lib/nginx/modules/'):
        # Module files remain distro-owned; never load an ELF supplied in the archive.
        pass
blocked_resources = {}
for p in (validation / nginx.lstrip('/')).rglob('*'):
    if p.is_dir() or p.is_symlink(): continue
    text = p.read_text()
    for base in sorted(bases,key=len,reverse=True):
        text = re.sub(re.escape(base) + r'(?=/|[\s;"\']|$)',lambda m: str(validation / base.lstrip('/')),text)
    text = re.sub(r'(?m)^(\s*pid\s+)\S+;',lambda m: m[1] + str(validation/'nginx.pid') + ';',text)
    # Only nginx knows which files exact/wildcard includes actually load. In this
    # private copy, neutralize unsafe directives before nginx can open their paths.
    # An inactive distro snippet is harmless; loading it must fail nginx -t.
    text = re.sub(r'(?m)^\s*#.*$', '', text)
    resources = r'''\b(include|error_log|access_log|ssl_certificate(?:_key)?|ssl_client_certificate|ssl_trusted_certificate|ssl_dhparam)\s+("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^;\s]+)'''
    def private_resource(match):
        directive, resource = match[1], match[2].strip('\"\'')
        if directive == 'error_log' and resource == '/dev/null':
            return match[0][:match.start(2)-match.start()] + 'stderr'
        if resource in ('off', 'stderr'): return match[0]
        if ('$' in resource or '\\' in resource or '..' in pathlib.PurePosixPath(resource).parts or
                (resource.startswith('/') and not resource.startswith(str(validation) + '/'))):
            marker = 'xui_untrusted_resource_' + str(len(blocked_resources))
            archived = p.relative_to(validation / nginx.lstrip('/'))
            blocked_resources[marker] = f'Untrusted nginx resource in {archived}: {directive} {resource} (outside private staged state)'
            return marker
        return match[0]
    text = re.sub(resources, private_resource, text)
    for module in re.findall(r'\bload_module\s+([^;]+);',text):
        module = module.strip()
        if not re.fullmatch(r'(?:/usr/lib/nginx/modules/|modules/)ngx_[A-Za-z0-9_]+\.so',module):
            raise ValueError('Untrusted nginx module path')
        text = text.replace('load_module ' + module + ';', 'load_module /usr/lib/nginx/modules/' + pathlib.Path(module).name + ';')
    p.write_text(text)
(validation / 'blocked-resources.json').write_text(json.dumps(blocked_resources))
(validation / 'var/log/nginx').mkdir(parents=True,exist_ok=True)
print('Staged TLS, renewal, panel and subscription state validated/normalized')
PY
    [[ $? == 0 ]] || die 'Staged core validation failed; current managed state was not changed.'
    nginx -t -p "$STAGING/nginx-validation/" -c "$STAGING/nginx-validation/etc/nginx/nginx.conf" \
        > "$STAGING/nginx-preflight.log" 2>&1 || {
        cat "$STAGING/nginx-preflight.log" >&2
        python3 - "$STAGING/nginx-validation/blocked-resources.json" "$STAGING/nginx-preflight.log" <<'PY'
import json, pathlib, sys
blocked = json.loads(pathlib.Path(sys.argv[1]).read_text())
log = pathlib.Path(sys.argv[2]).read_text()
for marker, message in blocked.items():
    if '"' + marker + '"' in log:
        print(message, file=sys.stderr)
PY
        die 'Staged nginx -t failed; current managed state was not changed.'
    }
    install -o root -g root -m 0755 "$STAGING/current-hook" "$hook" || die 'Cannot normalize staged project hook.'
}

load_restored_services() {
    local records service active enabled
    records=$(python3 - "$STAGING/meta.json" <<'PY'
import json, sys
meta = json.load(open(sys.argv[1]))
services = ['x-ui', 'nginx', 'mtr-backend', 'certbot.timer']
if meta['adguard_home']: services.append('AdGuardHome')
for service in services:
    state = meta['service_states'][service] if 'service_states' in meta else dict(active='active', enabled=True)
    print(service, state['active'], int(state['enabled']))
PY
    ) || die 'Cannot read saved service states.'
    while read -r service active enabled; do
        RESTORED_ACTIVE[$service]=$active RESTORED_ENABLED[$service]=$enabled
    done <<< "$records"
}

restore_service_states() {
    local service status
    for service in x-ui mtr-backend AdGuardHome nginx certbot.timer; do
        [[ "$service" != AdGuardHome || "$ADGUARD_HOME" == true ]] || continue
        if [[ "${RESTORED_ENABLED[$service]}" == 1 ]]; then
            if [[ "$service" == certbot.timer && "${RESTORED_ACTIVE[$service]}" == active ]]; then
                systemctl enable --now "$service" && systemctl is-active --quiet "$service" || die "Cannot enable and start $service."
            else systemctl enable "$service" || die "Cannot enable $service."; fi
            systemctl is-enabled --quiet "$service" || die "$service was not enabled."
        else
            systemctl disable "$service" || die "Cannot disable $service."
            if systemctl is-enabled --quiet "$service"; then die "$service is still enabled.";
            else status=$?; (( status == 1 )) || die "Cannot verify disabled $service."; fi
        fi
        if [[ "${RESTORED_ACTIVE[$service]}" == active ]]; then
            [[ "$service" != certbot.timer || "${RESTORED_ENABLED[$service]}" != 1 ]] || continue
            systemctl start "$service" || die "Cannot start $service."
            systemctl is-active --quiet "$service" || die "$service is not active"
        else
            systemctl stop "$service" || die "Cannot leave $service stopped."
        fi
    done
    RESUME_CERTBOT_TIMER=0
}

prepare_stopped_adguard_service() {
    # Official -s install starts AGH; preserve a stopped archived service.
    local update_flag=''
    [[ "${AGH_UPDATES_ENABLED:-no}" == yes ]] || update_flag=" --no-check-update"
    install -o root -g root -m 0644 /dev/stdin /etc/systemd/system/AdGuardHome.service <<EOF || return 1
[Unit]
Description=AdGuard Home: Network-level blocker
ConditionFileIsExecutable=${AGH_DIR}/AdGuardHome
After=syslog.target network-online.target
[Service]
StartLimitInterval=5
StartLimitBurst=10
ExecStart=${AGH_DIR}/AdGuardHome -c ${AGH_DIR}/AdGuardHome.yaml -w ${AGH_DIR}${update_flag} -s run
WorkingDirectory=${AGH_DIR}
StandardOutput=journal
StandardError=journal
Restart=always
RestartSec=10
EnvironmentFile=-/etc/sysconfig/AdGuardHome
[Install]
WantedBy=multi-user.target
EOF
    systemctl daemon-reload && agh_unit
}

save_restore_services() {
    local service state
    for service in "${RESTORE_SERVICES[@]}"; do
        state=$(systemctl is-active "$service") || :
        case "$state" in active|inactive|failed) OLD_ACTIVE[$service]=$state ;; *) die "Unknown original $service state." ;; esac
        if systemctl is-enabled --quiet "$service"; then OLD_ENABLED[$service]=1; else OLD_ENABLED[$service]=0; fi
    done
    ROLLBACK_DIR=$(mktemp -d "$BACKUP_STORE/.rollback-XXXXXX") || die 'Cannot create private rollback directory.'
    write_restore_phase services || die 'Cannot save Restore journal before stopping services.'
    RESTORE_RECOVERY=1
}

write_restore_phase() {
    local phase=$1 pending="$BACKUP_STORE/.restore-pending" temporary service
    temporary=$(mktemp "$pending.XXXXXX") || return 1
    if ! (
        if [[ $phase == backup ]]; then
            printf 'backup %s %s %s%s\n' "$RESUME_XUI" "$RESUME_AGH" "$RESUME_CERTBOT_TIMER" "${BACKUP_ENABLED:+ $BACKUP_ENABLED}"
            exit $?
        fi
        printf '%s %s%s\n' "$phase" "${ROLLBACK_DIR##*/}" "${2:+ v2.$2}" || exit 1
        for service in "${RESTORE_SERVICES[@]}"; do
            printf '%s %s %s\n' "$service" "${OLD_ACTIVE[$service]}" "${OLD_ENABLED[$service]}" || exit 1
        done
    ) > "$temporary" || ! sync -- "$temporary" || ! mv -fT -- "$temporary" "$pending"; then
        rm -f -- "$temporary"
        return 1
    fi
    sync -f -- "$BACKUP_STORE"
}

read_restore_phase() {
    local pending=$1 name service state enabled extra expected index=0
    local -a lines
    [[ -d "$BACKUP_STORE" && ! -L "$BACKUP_STORE" && $(stat -c '%u:%a' -- "$BACKUP_STORE") == "$EUID:700" &&
       -f "$pending" && ! -L "$pending" && $(stat -c '%u:%a:%h' -- "$pending") == "$EUID:600:1" ]] || return 1
    mapfile -t lines < "$pending" || return 1
    if (( ${#lines[@]} == 1 )) && [[ ${lines[0]} =~ ^backup\ ([01])\ ([01])\ ([01])(\ ([01]{3}))?$ ]]; then
        restore_phase=backup
        BACKUP_ENABLED=${BASH_REMATCH[5]:-}
        RESUME_XUI=${BASH_REMATCH[1]} RESUME_AGH=${BASH_REMATCH[2]} RESUME_CERTBOT_TIMER=${BASH_REMATCH[3]}
        return 0
    fi
    (( ${#lines[@]} == ${#RESTORE_SERVICES[@]} + 1 )) || return 1
    read -r restore_phase name extra <<< "${lines[0]}"
    [[ $name =~ ^\.rollback-[a-zA-Z0-9]{6}$ ]] || return 1
    case "$restore_phase" in
        services|committed) [[ -z $extra ]] || return 1 ;;
        replacing|rolling-back|effects)
            if [[ -z $extra && $restore_phase != effects ]]; then
                warn "Старый журнал $restore_phase. Нельзя безопасно заменить БД. Сохраните БД, WAL, бинарники и снимок $BACKUP_STORE/$name."
                warn "Legacy $restore_phase journal. Cannot safely replace database. Keep live DB, WAL, binaries and snapshot $BACKUP_STORE/$name."
                return 1
            fi
            [[ $extra =~ ^v2\.(0|[1-9][0-9]?)$ ]] || return 1
            returned=${BASH_REMATCH[1]}
            (( returned <= ${#RESTORE_PATHS[@]} )) || return 1
            [[ $restore_phase == rolling-back || $returned == 0 ]] || return 1 ;;
        *) return 1 ;;
    esac
    for expected in "${RESTORE_SERVICES[@]}"; do
        index=$((index + 1))
        read -r service state enabled extra <<< "${lines[$index]}"
        [[ "$service" == "$expected" && $state =~ ^(active|inactive|failed)$ && $enabled =~ ^[01]$ && -z $extra ]] || return 1
        OLD_ACTIVE[$service]=$state
        OLD_ENABLED[$service]=$enabled
    done
    ROLLBACK_DIR="$BACKUP_STORE/$name"
}

restore_effect_digest() {
    case "$1" in
        cron) restore_snapshot_digest cron.before cron.after ;;
        sysctl) restore_snapshot_digest sysctl.before sysctl.after ;;
        ufw) restore_snapshot_digest ufw.state ufw ;;
    esac
}

# Make the existing before-image and its checksum durable before arming the marker.
arm_restore_effect() {
    local effect=$1
    restore_effect_digest "$effect" > "$ROLLBACK_DIR/$effect.tmp" &&
        sync -f -- "$ROLLBACK_DIR" &&
        mv -fT -- "$ROLLBACK_DIR/$effect.tmp" "$ROLLBACK_DIR/$effect.changed" &&
        sync -f -- "$ROLLBACK_DIR"
}

# Only older journals can contain a runtime sysctl effect.
recover_restore_sysctl() {
    local key value actual expected
    local -A applied=()
    while IFS='=' read -r key value; do applied[$key]=$value; done < "$ROLLBACK_DIR/sysctl.after" || return 1
    while IFS='=' read -r key value; do
        expected=${applied[$key]}
        if ! actual=$(sysctl -n "$key"); then
            warn "Не удалось прочитать / Cannot read sysctl $key."
        elif [[ $actual == "$value" ]]; then
            continue
        elif [[ $(awk '{$1=$1;print}' <<< "$actual") != "$(awk '{$1=$1;print}' <<< "$expected")" ]]; then
            warn "Стороннее изменение sysctl сохранено. / Independent sysctl change retained for $key."
        elif ! sysctl -q -w "$key=$value" || ! actual=$(sysctl -n "$key") || [[ "$actual" != "$value" ]]; then
            warn "Не удалось вернуть / Cannot restore sysctl $key."
        fi
    done < "$ROLLBACK_DIR/sysctl.before"
}

recover_restore_cron() {
    [[ -f "$ROLLBACK_DIR/cron.changed" ]] || return 0
    crontab -l > "$ROLLBACK_DIR/cron.current" || return 1
    cmp -s "$ROLLBACK_DIR/cron.before" "$ROLLBACK_DIR/cron.current" && return 0
    cmp -s "$ROLLBACK_DIR/cron.after" "$ROLLBACK_DIR/cron.current" || {
        warn 'Root crontab changed independently; original crontab retained for manual recovery.'; return 1;
    }
    crontab - < "$ROLLBACK_DIR/cron.before" && crontab -l > "$ROLLBACK_DIR/cron.current" &&
        cmp -s "$ROLLBACK_DIR/cron.before" "$ROLLBACK_DIR/cron.current"
}

recover_restore_acme_parents() {
    local path saved uid gid mode
    # Only parent metadata/presence is owned here, never their unrelated contents.
    for path in /var/www/acme/.well-known /var/www/acme; do
        saved=$(cat "$ROLLBACK_DIR/acme-parent-${path##*/}") || return 1
        if [[ "$saved" == absent ]]; then
            if [[ -e "$path" || -L "$path" ]]; then
                [[ -d "$path" && ! -L "$path" ]] && rmdir --ignore-fail-on-non-empty -- "$path" || return 1
                if [[ -d "$path" ]]; then
                    warn "ACME: независимое содержимое сохранено / independent contents retained at $path."
                fi
            fi
        else
            read -r uid gid mode <<< "$saved"
            local current
            current=$(stat -c '%u %g %a' -- "$path") || return 1
            [[ $current != "$saved" ]] || continue
            [[ $current == '0 0 755' ]] || { warn "ACME: independent permissions retained at $path."; return 1; }
            [[ -d "$path" && ! -L "$path" ]] &&
                chown "$uid:$gid" -- "$path" && chmod "$mode" -- "$path" &&
                [[ "$(stat -c '%u %g %a' -- "$path")" == "$saved" ]] || return 1
        fi
    done
}

snapshot_restore_target() {
    local path
    mkdir "$ROLLBACK_DIR/files" || die 'Cannot prepare rollback files directory.'
    for path in /var/www/acme /var/www/acme/.well-known; do
        if [[ -e "$path" || -L "$path" ]]; then
            [[ -d "$path" && ! -L "$path" ]] || die "Cannot snapshot ACME parent directory: $path"
            stat -c '%u %g %a' -- "$path" > "$ROLLBACK_DIR/acme-parent-${path##*/}" || die "Cannot snapshot ACME parent metadata: $path"
        else
            printf 'absent\n' > "$ROLLBACK_DIR/acme-parent-${path##*/}" || die "Cannot snapshot ACME parent absence: $path"
        fi
    done
    for path in "${RESTORE_PATHS[@]}"; do
        [[ "$path" != /var/www/diagnostics ]] || continue
        if [[ -e "$path" || -L "$path" ]]; then
            mkdir -p "$ROLLBACK_DIR/files$(dirname "$path")" || die "Cannot prepare rollback copy: $path"
            if [[ "$path" == /etc/nginx ]]; then
                copy_nginx_tree "$path" "$ROLLBACK_DIR/files$path" || die "Cannot copy rollback state: $path"
            else
                cp -aT --reflink=auto -- "$path" "$ROLLBACK_DIR/files$path" || die "Cannot copy rollback state: $path"
            fi
        fi
    done
    # Diagnostics without testfiles (about 1.1 GiB of zeros): Restore and rollback create them again.
    if [[ -d /var/www/diagnostics ]]; then
        mkdir -p "$ROLLBACK_DIR/files/var/www/diagnostics" || die 'Cannot prepare rollback copy: /var/www/diagnostics'
        # umask 077 made the snapshot directory 0700 root:root; keep the original owner and mode.
        chown --reference=/var/www/diagnostics -- "$ROLLBACK_DIR/files/var/www/diagnostics" &&
            chmod --reference=/var/www/diagnostics -- "$ROLLBACK_DIR/files/var/www/diagnostics" ||
            die 'Cannot copy rollback state: /var/www/diagnostics'
        find /var/www/diagnostics -mindepth 1 -maxdepth 1 ! -name testfiles \
            -exec cp -a --reflink=auto -t "$ROLLBACK_DIR/files/var/www/diagnostics" -- {} + ||
            die 'Cannot copy rollback state: /var/www/diagnostics'
    fi
    # Prepare before arming replacement. A crash here leaves at most a hidden
    # non-.conf file, ignored by systemd. Bind rollback to this inode and its bytes.
    if [[ -n "$sandbox_source" ]]; then
        cp -- "$sandbox_source" "$ROLLBACK_DIR/files/xui-sandbox.new"
        mkdir -p -m 0755 -- "${XUI_SANDBOX%/*}"
        sandbox_temp=$(mktemp "${XUI_SANDBOX%/*}/.xui-sandbox.XXXXXXXX")
        cp -aT -- "$sandbox_source" "$sandbox_temp"
        check_xui_sandbox "$sandbox_temp" || die "Invalid prepared x-ui sandbox: $sandbox_temp"
        sync -- "$sandbox_temp" || die "Cannot synchronize prepared x-ui sandbox: $sandbox_temp"
        restore_sandbox_identity "$sandbox_temp" > "$ROLLBACK_DIR/files/xui-sandbox.id"
    fi
    # Clean-host recovery has no previous objects to copy.
    for path in "$DB" /usr/local/x-ui/x-ui /etc/nginx/nginx.conf; do
        [[ ! -e "$path" || -f "$ROLLBACK_DIR/files$path" ]] || die "Missing rollback file: $path"
    done
    if [[ -f "$DB" ]]; then quick_check "$ROLLBACK_DIR/files$DB"; fi
    stage_project_certificates "$STAGING/files/etc/letsencrypt" "$ROLLBACK_DIR/files/certbot.next"
    restore_db_digest "$STAGING/files$DB" > "$ROLLBACK_DIR/files/incoming.sha256" ||
        die 'Cannot record incoming database before Restore.'
    restore_snapshot_digest > "$ROLLBACK_DIR/snapshot.sha256" &&
        sync -f -- "$ROLLBACK_DIR" &&
        printf 'complete\n' > "$ROLLBACK_DIR/ready" &&
        sync -f -- "$ROLLBACK_DIR" ||
        die 'Cannot make rollback snapshot durable and mark it ready.'
}

# Include WAL frames but not the volatile shared-memory index.
restore_db_digest() {
    local path
    for path in "$1" "$1-wal"; do
        if [[ -f $path ]]; then sha256sum < "$path" || return 1
        elif [[ ! -e $path && ! -L $path ]]; then printf 'absent\n'
        else return 1; fi
    done
}

restore_db_unchanged() {
    local live original incoming
    [[ -e $DB || -e $DB-wal ]] || return 0
    live=$(restore_db_digest "$DB") && original=$(restore_db_digest "$ROLLBACK_DIR/files$DB") &&
        incoming=$(cat "$ROLLBACK_DIR/files/incoming.sha256") || return 1
    [[ $live == "$incoming" || $live == "$original" ]] && return 0
    # A database failing the mandatory check in this invocation cannot run.
    local bytes
    if (( RESTORE_RECOVERY )) && [[ -f $DB && ! -e $DB-wal ]] &&
       bytes=$(stat -c %s "$DB") && (( bytes < 100 )); then
        # Less than an SQLite header. Never infer corruption from a lock or I/O failure.
        if [[ ! -d $ROLLBACK_DIR/damaged ]]; then
            mkdir "$ROLLBACK_DIR/damaged" && cp -a --parents /etc/x-ui /usr/local/x-ui "$ROLLBACK_DIR/damaged/" &&
                sync -f "$ROLLBACK_DIR" || return 1
        fi
        return 0
    fi
    warn "БД или WAL изменились после запуска. Сохранены текущая установка и снимок $ROLLBACK_DIR."
    warn "DB or WAL changed after cutover. Live database and binaries retained alongside $ROLLBACK_DIR."
    return 1
}

restore_snapshot_digest() {
    # Stream the existing snapshot to verify contents and absence, without saving another copy.
    (( $# )) || set -- files acme-parent-acme acme-parent-.well-known
    tar --sort=name --format=gnu --numeric-owner -C "$ROLLBACK_DIR" -cf - "$@" | sha256sum
}

verify_restore_snapshot() {
    [[ -d "$ROLLBACK_DIR" && ! -L "$ROLLBACK_DIR" && $(stat -c '%u:%a' -- "$ROLLBACK_DIR") == "$EUID:700" ]] ||
        { warn "Restore rollback snapshot missing or unsafe: $ROLLBACK_DIR"; return 1; }
    [[ -f "$ROLLBACK_DIR/ready" && $(cat -- "$ROLLBACK_DIR/ready") == complete ]] ||
        { warn "Restore rollback snapshot incomplete: $ROLLBACK_DIR/ready"; return 1; }
    local digest effect marker
    digest=$(restore_snapshot_digest 2>/dev/null) &&
        [[ -f "$ROLLBACK_DIR/snapshot.sha256" && "$digest" == "$(cat -- "$ROLLBACK_DIR/snapshot.sha256")" ]] ||
        { warn "Restore rollback snapshot failed integrity check: $ROLLBACK_DIR"; return 1; }
    for effect in cron sysctl ufw; do
        marker="$ROLLBACK_DIR/$effect.changed"
        [[ -e "$marker" || -L "$marker" ]] || continue
        if [[ $effect == sysctl && ${restore_phase:-} == committed &&
              ! -e "$ROLLBACK_DIR/files/incoming.sha256" && ! -e "$ROLLBACK_DIR/sysctl.after" &&
              ! -L "$ROLLBACK_DIR/sysctl.after" && -f "$ROLLBACK_DIR/sysctl.before" ]]; then
            # v3.3.0 sealed the before-image alone. Only a verified commit can
            # use that proof: it never writes sysctl or restores any file.
            digest=$(restore_snapshot_digest sysctl.before) || return 1
        else
            digest=$(restore_effect_digest "$effect" 2>/dev/null) || digest=''
        fi
        [[ -n "$digest" && -f "$marker" && ! -L "$marker" && "$digest" == "$(cat -- "$marker")" ]] ||
            { warn "Restore rollback $effect data failed integrity check: $marker"; return 1; }
    done
}

verify_restored_path() {
    local path=$1 saved="$ROLLBACK_DIR/files$1" relative=stream-dot.d/adguard-dot.conf
    local -a diff_options=(-qr --no-dereference)
    case "$path" in
        /etc/letsencrypt) return 0 ;; # reconcile_certbot verified each selected file
        /var/www/diagnostics) diff_options+=(--exclude=testfiles) ;;
        /etc/nginx)
            # Compare the owned DoT fragment separately from its foreign neighbors.
            diff_options+=(--exclude=stream-dot.d)
            if [[ -f "$saved/$relative" || ( -f "$path/$relative" && ! -L "$path/$relative" ) ]]; then
                [[ ! -L "$path/$relative" ]] && cmp -s -- "$saved/$relative" "$path/$relative" || return 1
            fi
            if [[ ! -e "$saved" && -d "$path" ]]; then
                local entry
                entry=$(find "$path" -mindepth 1 -maxdepth 1 ! -name stream-dot.d -print -quit) || return 1
                [[ -z "$entry" ]]
                return
            fi ;;
    esac
    if [[ -e "$saved" || -L "$saved" ]]; then
        diff "${diff_options[@]}" -- "$saved" "$path" >/dev/null 2>&1
    else
        [[ ! -e "$path" && ! -L "$path" ]]
    fi
}

stop_snapshot_service() {
    local service=$1 state=${2:-}
    if [[ -z $state ]]; then state=$(systemctl is-active "$service") || :; fi
    case "$state" in
        inactive|failed) return 0 ;;
        active) systemctl stop "$service" || return 1
            state=$(systemctl is-active "$service") || : ;;
    esac
    [[ $state == inactive || $state == failed ]] ||
        { warn "Cannot confirm $service is stopped for Restore rollback (state: ${state:-unknown})."; return 1; }
}

recover_restore_target() {
    local phase=$1 service path parent state enabled failed=0
    if [[ $phase != services || -f $ROLLBACK_DIR/ready ]]; then
        verify_restore_snapshot || return 1
    fi
    if [[ $phase == replacing || $phase == rolling-back ]]; then
        if [[ ! -d $ROLLBACK_DIR/files/certbot.next ]]; then
            warn "Нет плана Certbot. Сохраните текущие файлы и снимок. / Missing Certbot plan. Keep live files and $ROLLBACK_DIR."
            return 1
        fi
        # A cold boot can start the panel even during replacement. Check
        # before stopping a live installation and again after quiescing it.
        if (( ! returned )); then restore_db_unchanged || return 1; fi
        (pause_certbot_timer) || return 1
        for service in "${RESTORE_SERVICES[@]}"; do
            [[ "$service" != certbot.timer ]] || continue
            stop_snapshot_service "$service" || { warn "Cannot stop $service for Restore rollback."; return 1; }
        done
        if (( ! returned )); then restore_db_unchanged || return 1; fi
        write_restore_phase rolling-back "$returned" || { warn 'Cannot save the rollback phase.'; return 1; }
        if (( ! returned )); then
            detach_panel_runtime || { warn 'Cannot detach x-ui binaries before database rollback.'; return 1; }
        fi
        for path in "${RESTORE_PATHS[@]:returned}"; do
            # Keep the journal index stable. Only an older armed effect needs a file rollback.
            if [[ $path == "$SYSCTL_FILE" && ! -f "$ROLLBACK_DIR/sysctl.changed" ]]; then
                returned=$((returned + 1))
                continue
            fi
            if [[ "$path" == /etc/letsencrypt ]]; then
                reconcile_certbot rollback || return 1
            elif [[ "$path" == /etc/nginx ]]; then
                replace_nginx_state "$ROLLBACK_DIR/files$path" rollback ||
                    { warn "Cannot copy original $path"; failed=1; }
            elif ! rm -rf -- "$path"; then
                warn "Cannot remove incomplete Restore files at $path"
                failed=1
            elif [[ -e "$ROLLBACK_DIR/files$path" || -L "$ROLLBACK_DIR/files$path" ]]; then
                mkdir -p "$(dirname "$path")" && cp -aT -- "$ROLLBACK_DIR/files$path" "$path" ||
                    { warn "Cannot copy original $path"; failed=1; }
            fi
            verify_restored_path "$path" || { warn "Cannot verify restored files at $path"; failed=1; }
            (( ! failed )) || return 1
            returned=$((returned + 1))
            parent=$(dirname "$path") || return 1
            while [[ ! -d "$parent" ]]; do parent=$(dirname "$parent") || return 1; done
            sync -f "$parent" || return 1
            write_restore_phase rolling-back "$returned" || return 1
        done
        if [[ -f "$ROLLBACK_DIR/files/xui-sandbox.new" && ( -e "$XUI_SANDBOX" || -L "$XUI_SANDBOX" ) ]]; then
            matches_restore_sandbox "$XUI_SANDBOX" &&
                rm -- "$XUI_SANDBOX" || { warn "Cannot roll back x-ui sandbox: $XUI_SANDBOX"; failed=1; }
        fi
        # The snapshot has no testfiles; failing to create them again must not fail the rollback.
        if [[ -d "$ROLLBACK_DIR/files/var/www/diagnostics" ]]; then
            create_diagnostics_testfiles ||
                warn $'Файлы для speedtest не созданы заново (например, нет места на диске). Остальное состояние откатано.\nspeedtest files were not recreated (for example, the disk is full). The rest of the previous state was rolled back.'
        fi
        if [[ -f "$ROLLBACK_DIR/files$DB" ]]; then (quick_check "$DB") || failed=1; fi
        if [[ "${OLD_ACTIVE[nginx]}" == active ]]; then nginx -t || { warn 'nginx -t failed during Restore rollback.'; failed=1; }; fi
        (( ! failed )) || return 1
        systemctl daemon-reload || { warn 'Cannot reload systemd during Restore rollback.'; return 1; }
        rm -f -- "$XHTTP_SOCKET" || { warn "Cannot remove stale socket $XHTTP_SOCKET"; return 1; }
        sync && write_restore_phase effects 0 || return 1
        phase=effects
    fi
    if [[ $phase == effects ]]; then
        local effect
        for effect in acme_parents firewall cron sysctl; do
            [[ $effect != sysctl || -f "$ROLLBACK_DIR/sysctl.changed" ]] || continue
            [[ ! -f "$ROLLBACK_DIR/$effect.done" ]] || continue
            if "recover_restore_$effect"; then
                sync && touch "$ROLLBACK_DIR/$effect.done" && sync -f "$ROLLBACK_DIR" || return 1
            else
                case $effect in
                    acme_parents) warn 'Cannot verify original ACME parent directories; independent contents retained.' ;;
                    firewall) warn 'Cannot verify original UFW rules/state.' ;;
                    cron) warn 'Cannot verify original root crontab.' ;;
                    sysctl) warn 'Cannot verify original runtime sysctl values.' ;;
                esac
                failed=1
            fi
        done
        # Even if a system effect needs attention the original applications
        # can now run. Neither phase below ever replaces files.
        if (( ! failed )); then write_restore_phase services || return 1; fi
    fi
    local active
    local -a verify=()
    for service in "${RESTORE_SERVICES[@]}"; do
        if [[ $service == AdGuardHome ]] && (( RESTORE_AGH_UNTOUCHED )); then continue; fi
        active=0 enabled=0
        if systemctl is-active --quiet "$service"; then active=1; fi
        if systemctl is-enabled --quiet "$service"; then enabled=1; fi
        # An inactive, unchanged unit needs no action and may never have
        # existed. An active name alone cannot prove recovery of our AGH.
        if [[ $service == AdGuardHome && ( $active == 1 || ${OLD_ACTIVE[$service]} == active ||
              $enabled != "${OLD_ENABLED[$service]}" ) ]] && ! preflight_target_adguard resume; then
            failed=1
            continue
        fi
        verify+=("$service")
        if [[ "${OLD_ACTIVE[$service]}" == active ]]; then
            (( active )) || systemctl start "$service" || failed=1
        elif (( active )); then
            systemctl stop "$service" || failed=1
        fi
        if (( enabled )); then
            [[ "${OLD_ENABLED[$service]}" == 1 ]] || systemctl disable "$service" || failed=1
        elif [[ "${OLD_ENABLED[$service]}" == 1 ]]; then
            systemctl enable "$service" || failed=1
        fi
    done
    # Verify the final set after all starts, stops and changes to enablement.
    for service in "${verify[@]}"; do
        if [[ "${OLD_ACTIVE[$service]}" == active ]]; then
            if ! systemctl is-active --quiet "$service"; then
                warn "Cannot verify $service is active after Restore rollback."
                failed=1
            fi
        else
            state=$(systemctl is-active "$service") || :
            if [[ "$state" != inactive && "$state" != failed ]]; then
                warn "Cannot verify $service is inactive after Restore rollback (state: ${state:-unknown})."
                failed=1
            fi
        fi
        enabled=0
        if systemctl is-enabled --quiet "$service"; then enabled=1; fi
        if [[ "$enabled" != "${OLD_ENABLED[$service]}" ]]; then
            warn "Cannot verify original $service enablement after Restore rollback."
            failed=1
        fi
    done
    (( ! failed ))
}

retire_restore_journal() {
    rm -- "$1" && sync -f -- "$BACKUP_STORE" ||
        { warn "Cannot retire Restore journal: $1"; return 1; }
}

finish_committed_restore() {
    local pending=$1 previous="$BACKUP_STORE/.previous-${ROLLBACK_DIR##*/.rollback-}"
    # The durable commit precedes the rename, so either name can exist on retry.
    if [[ -e "$previous" || -L "$previous" ]]; then
        [[ ! -e "$ROLLBACK_DIR" && ! -L "$ROLLBACK_DIR" ]] ||
            { warn "Cannot retain rollback snapshot: $previous already exists."; return 1; }
        ROLLBACK_DIR=$previous
    elif [[ -f "$ROLLBACK_DIR/files$DB" ]]; then
        mv -T -- "$ROLLBACK_DIR" "$previous" && sync -f -- "$BACKUP_STORE" ||
            { warn "Cannot retain rollback snapshot at $previous"; return 1; }
        ROLLBACK_DIR=$previous
    fi
    retire_restore_journal "$pending" || return 1
    if [[ "$ROLLBACK_DIR" == "$previous" ]]; then
        if [[ ${XUI_RESTORE_LANG:-en} == ru ]]; then
            ok "Снимок заменённой установки сохранён в $ROLLBACK_DIR"
        else
            ok "Snapshot of the replaced installation retained at $ROLLBACK_DIR"
        fi
    else
        rm -rf -- "$ROLLBACK_DIR" || warn "Cannot remove temporary snapshot: $ROLLBACK_DIR"
    fi
    ROLLBACK_DIR=''
}

resume_backup_services() {
    local service failed=0 policy index
    for service in x-ui AdGuardHome certbot.timer; do
        case $service in
            x-ui) index=0; (( RESUME_XUI )) || continue ;;
            certbot.timer) index=1; (( RESUME_CERTBOT_TIMER )) || continue ;;
            AdGuardHome) index=2; (( RESUME_AGH )) || continue ;;
        esac
        policy=active
        if ! systemctl is-active --quiet "$service"; then
            policy=$(systemctl is-enabled "$service" 2>/dev/null) || :
            if [[ -z $policy ]]; then
                policy=$(systemctl show "$service" -p LoadState --value 2>/dev/null) || :
            fi
            case "$policy" in
                enabled|enabled-runtime) ;;
                disabled) [[ ${BACKUP_ENABLED:index:1} == 0 ]] && policy=resume ;;
                masked|masked-runtime|not-found) ;;
                *) warn "Не удалось проверить / Cannot read systemctl is-enabled $service"; failed=1; continue ;;
            esac
        fi
        if [[ $policy == disabled || $policy == masked* || $policy == not-found ]]; then
            warn "$service ($policy): запуск пропущен, проверьте службу. / Start skipped, check service policy."
        elif [[ $service == AdGuardHome ]] && ! preflight_target_adguard resume; then
            failed=1
            continue
        elif [[ $policy != active ]] && { ! systemctl start "$service" || ! systemctl is-active --quiet "$service"; }; then
            warn "Не удалось запустить $service после Backup. / Cannot restore $service after Backup."
            failed=1
            continue
        elif [[ $service == x-ui ]]; then
            ok 'x-ui returned to its original active state'
        fi
        case $service in
            x-ui) RESUME_XUI=0 ;;
            AdGuardHome) RESUME_AGH=0 ;;
            certbot.timer) RESUME_CERTBOT_TIMER=0 ;;
        esac
        write_restore_phase backup || { warn "Cannot record Backup service recovery for $service."; return 1; }
        # Only a successful early return leaves the timer paused for the tree copy.
        if [[ ${1:-} == runtime && $service == x-ui ]]; then return 0; fi
    done
    (( ! failed ))
}

finish_pending_restore() {
    local pending=$1 restore_phase returned=0
    if ! read_restore_phase "$pending"; then
        warn "Invalid or unreadable Restore journal: $pending"
        return 1
    fi
    if [[ $restore_phase == backup ]]; then
        resume_backup_services && retire_restore_journal "$pending" || return 1
        return 0
    fi
    if [[ "$restore_phase" == committed ]]; then
        local previous="$BACKUP_STORE/.previous-${ROLLBACK_DIR##*/.rollback-}"
        (if [[ -e "$previous" || -L "$previous" ]]; then ROLLBACK_DIR=$previous; fi
         verify_restore_snapshot) || return 1
        finish_committed_restore "$pending" || return 1
        return 0
    fi
    recover_restore_target "$restore_phase" || {
        warn "Restore rollback data retained at $ROLLBACK_DIR"
        return 1
    }
    sync || { warn 'Cannot synchronize verified Restore rollback.'; return 1; }
    retire_restore_journal "$pending" || return 1
    if [[ -d "$ROLLBACK_DIR/damaged" ]]; then
        mv -T "$ROLLBACK_DIR" "$BACKUP_STORE/.damaged-${ROLLBACK_DIR##*-}" || return 1
        warn "Повреждённая БД сохранена. / Damaged DB retained in $BACKUP_STORE/.damaged-${ROLLBACK_DIR##*-}"
    else
        rm -rf -- "$ROLLBACK_DIR" || warn "Cannot remove temporary snapshot: $ROLLBACK_DIR"
    fi
    ROLLBACK_DIR=''
    if [[ ${2:-} == failure ]]; then
        warn 'Previous managed state/service states restored and checked; restore failed.'
    fi
}

warn_restore_blocked() {
    if [[ ${2:-Restore} == Backup ]]; then
        warn 'Возврат служб после Backup не завершён. Изменения заблокированы. Сохраните журнал. / Service recovery after Backup is incomplete. Changes are blocked. Keep the journal.'
    else
        warn "Не удалось подтвердить откат Restore. Сохраните журнал и снимок отката. / Automatic rollback could not be verified. Changes are blocked. Keep $1 and the snapshot under $BACKUP_STORE."
    fi
    warn 'Diagnose the reported failure from SSH, correct it, then retry recovery with the current x-ui-backup recover-restore.'
}

recover_pending_restore() {
    local operation=Restore
    if [[ -f $1 && ! -L $1 ]] && grep -q '^backup ' "$1"; then operation=Backup; fi
    if (export LC_ALL=C; finish_pending_restore "$1"); then
        if [[ ${2:-} == recover-restore ]]; then
            ok "Interrupted $operation recovery completed and verified."
            return 0
        fi
        warn "Interrupted $operation recovery completed and verified. Run the requested command again."
    else
        warn_restore_blocked "$1" "$operation"
    fi
    # Stop the original operation even when recovery succeeded.
    return 1
}

tune_kernel() {
    local assignment key skipped='' bbr=n
    local params=(
        "fs.file-max=2097152"
        "net.ipv4.tcp_timestamps=1"
        "net.ipv4.tcp_sack=1"
        "net.ipv4.tcp_window_scaling=1"
        "net.core.rmem_max=16777216"
        "net.core.wmem_max=16777216"
        "net.ipv4.tcp_rmem=4096 87380 16777216"
        "net.ipv4.tcp_wmem=4096 65536 16777216"
    )
    if [[ -L "$SYSCTL_FILE" || -L "${SYSCTL_FILE%/*}" || ( -e "$SYSCTL_FILE" && ! -f "$SYSCTL_FILE" ) ]]; then
        warn "Sysctl: путь оставлен без изменений / unsafe tuning path retained: $SYSCTL_FILE"
        return 1
    fi
    mkdir -p "${SYSCTL_FILE%/*}" && install -o root -g root -m 0644 /dev/null "$SYSCTL_FILE" || {
        warn "Sysctl: не удалось подготовить / cannot prepare $SYSCTL_FILE"
        return 1
    }
    # Module loading is optional; actual kernel support is checked below.
    if command -v modprobe >/dev/null; then modprobe tcp_bbr 2>/dev/null || :; fi
    if sysctl -n net.ipv4.tcp_available_congestion_control 2>/dev/null | grep -qw bbr; then
        bbr=y
        params=("net.core.default_qdisc=fq" "net.ipv4.tcp_congestion_control=bbr" "${params[@]}")
    else skipped='BBR/fq'; fi
    for assignment in "${params[@]}"; do
        key=${assignment%%=*}
        if [[ "$key" == net.ipv4.tcp_congestion_control && "$bbr" != y ]] ||
           ! sysctl -n "$key" >/dev/null 2>&1 || ! sysctl -q -w "$assignment"; then
            [[ "$key" != net.core.default_qdisc ]] || bbr=n
            skipped+=" $key"
            continue
        fi
        printf '%s\n' "$assignment" >> "$SYSCTL_FILE" || {
            warn "Sysctl: не удалось записать / cannot write $key to $SYSCTL_FILE"
            return 1
        }
    done
    if [[ -n "$skipped" ]]; then
        warn "Sysctl: недоступные параметры пропущены / unavailable tuning skipped: $skipped"
        return 1
    fi
    return 0
}

# Shared with fresh installation via the installed, sourceable Backup helper.
tune_conntrack() {
    python3 -I - <<'PYCONNTRACK'
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile

key = 'net/netfilter/nf_conntrack_max'
sysctl_key = key.replace('/', '.')
parameter = Path('/proc/sys') / key
# Apply the floor after the usual distro and host sysctl drop-ins.
config = Path('/etc/sysctl.d/zz-3x-ui-conntrack.conf')
rule = Path('/etc/udev/rules.d/60-3x-ui-conntrack.rules')
systemd_sysctl = '/usr/lib/systemd/systemd-sysctl'
marker = '# Managed by 3X-UI AUTO NGINX\n'
assignment = f'{sysctl_key} = '
rule_text = marker + ('ACTION=="add", SUBSYSTEM=="module", KERNEL=="nf_conntrack", '
                      f'RUN+="{systemd_sysctl} --prefix=/{key}"\n')


def read_optional(path):
    try:
        return path.read_text()
    except FileNotFoundError:
        return ''


def save(path, text):
    with NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as temp:
        temporary = Path(temp.name)
        try:
            temp.write(text)
            temp.flush()
            os.fchown(temp.fileno(), 0, 0)
            os.fchmod(temp.fileno(), 0o644)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def tune():
    current = int(parameter.read_text())
    mem = re.search(r'^MemTotal:[ \t]+([1-9][0-9]*)[ \t]+kB$', Path('/proc/meminfo').read_text(), re.M)
    if not mem:
        raise ValueError('cannot determine MemTotal in /proc/meminfo')
    kib = int(mem[1])
    minimum = 32768 if kib <= 1048576 else 131072 if kib <= 4194304 else 262144

    previous = read_optional(config)
    if config.is_symlink() or (config.exists() and not re.fullmatch(
            rf'{re.escape(marker + assignment)}[0-9]+\n', previous)):
        raise ValueError(f'{config} belongs to the administrator')
    existing_rule = read_optional(rule)
    if rule.is_symlink() or (rule.exists() and existing_rule != rule_text):
        raise ValueError(f'{rule} belongs to the administrator')

    limit = max(current, minimum)
    if current < limit:
        subprocess.run(['sysctl', '-q', '-w', f'{sysctl_key}={limit}'], check=True)
        if int(parameter.read_text()) != limit:
            raise ValueError(f'{key} did not retain {limit}')
    if not existing_rule:
        rule.parent.mkdir(parents=True, exist_ok=True)
        save(rule, rule_text)
    try:
        desired = f'{marker}{assignment}{limit}\n'
        if previous != desired:
            save(config, desired)
    except OSError:
        if not existing_rule:
            rule.unlink()
        raise
    print(f'[OK] Conntrack: nf_conntrack_max={limit} (minimum {minimum}).')


try:
    tune()
except (OSError, ValueError, subprocess.CalledProcessError) as error:
    print(f'[WARN] Conntrack: {error}', file=sys.stderr)
PYCONNTRACK
}

cmd_restore() {
    stage 'Restore preflight'
    preflight_target_telemt
    local archive=${1:-} service path sandbox_source='' sandbox_temp=''
    [[ -n "$archive" && -f "$archive" ]] || die 'Usage: x-ui-backup restore <existing archive.tar.gz>'
    archive=$(readlink -f -- "$archive")
    for path in "${RUNTIME_PATHS[@]}" "${TREE_PATHS[@]}" "${EXTRA_PATHS[@]}" /var/www/diagnostics; do
        [[ "$archive" != "$path" && "$archive" != "$path/"* ]] ||
            die 'Move the archive outside managed paths (for example /var/backups/x-ui) before restore.'
    done
    host_identity
    # Bootstrap archive tools before validation/extraction; managed state is untouched.
    install_missing_packages python3 gzip tar
    validate_archive "$archive"
    prepare_store restore
    tar -xzf "$archive" -C "$STAGING" --same-owner
    check_compatibility
    preflight_target_adguard
    if [[ -e "$STAGING/files$XUI_SANDBOX" || -L "$STAGING/files$XUI_SANDBOX" ]]; then
        check_xui_sandbox "$STAGING/files$XUI_SANDBOX" || die "Invalid archived sandbox: $XUI_SANDBOX"
        [[ ! -L "${XUI_SANDBOX%/*}" ]] || die "Cannot restore through symlink: ${XUI_SANDBOX%/*}"
        if [[ -e "$XUI_SANDBOX" || -L "$XUI_SANDBOX" ]]; then
            check_xui_sandbox "$XUI_SANDBOX" || die "Conflicting target override: $XUI_SANDBOX"
        else
            # Only a file seen and validated here may count as pre-existing.
            sandbox_source="$STAGING/files$XUI_SANDBOX"
        fi
    fi
    install_missing_packages "${PACKAGES[@]}"
    check_python_dependencies
    stage 'Проверка архива / Checking the archive'
    # Historical v3 archives may contain other files in this directory.
    local staged_dot="$STAGING/files/etc/nginx/stream-dot.d"
    if [[ -d "$staged_dot" && ! -L "$staged_dot" ]]; then
        find "$staged_dot" -mindepth 1 -maxdepth 1 ! -name adguard-dot.conf -exec rm -rf -- {} +
        [[ ! -L "$staged_dot/adguard-dot.conf" ]] || rm -f -- "$staged_dot/adguard-dot.conf"
    else
        rm -f -- "$staged_dot"
    fi
    exclude_staged_telemt restore
    quick_check "$STAGING/files$DB"
    ADGUARD_HOME=$(python3 -c 'import json,sys; print(str(json.load(open(sys.argv[1]))["adguard_home"]).lower())' "$STAGING/meta.json")
    load_restored_services
    if [[ "$ADGUARD_HOME" == true ]]; then
        command -v gpg >/dev/null && command -v gpgv >/dev/null || install_missing_packages gnupg gpgv
        preflight_staged_adguard
    fi
    preflight_staged_core
    preflight_target_certbot_ownership
    local certificate_domains vision_account_domain
    certificate_domains=$(restored_certificate_domains "$STAGING/files/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx") || die 'Invalid certificate domains.'
    vision_account_domain=$(restored_vision_domain "$STAGING/files/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision") || die 'Invalid Vision domain.'
    local -a account_domains
    mapfile -t account_domains <<< "$certificate_domains"
    [[ -z "$vision_account_domain" ]] || account_domains+=("$vision_account_domain")
    project_certbot_accounts "$STAGING/files/etc/letsencrypt" "${account_domains[@]}" > /dev/null || die 'Invalid/conflicting managed Certbot account metadata.'
    # Only this live attempt knows that it has not yet touched AGH. A retry
    # after interruption must establish ownership even if the name is active.
    RESTORE_AGH_UNTOUCHED=1
    save_restore_services
    pause_certbot_timer
    # Quiesce only after incoming staged state passes all static/native checks.
    for service in nginx x-ui mtr-backend AdGuardHome; do
        # A unit override may have appeared during preparation. We can still
        # resume the other services through the services phase of the journal.
        if [[ $service == AdGuardHome ]]; then
            preflight_target_adguard
            RESTORE_AGH_UNTOUCHED=0
        fi
        stop_snapshot_service "$service" || die "Cannot stop $service before rollback snapshot."
    done
    snapshot_restore_target
    # The snapshot can take time. A conflict here only requires resuming
    # services, so do not arm file replacement until ownership still matches.
    preflight_target_adguard
    write_restore_phase replacing 0 || die 'Cannot arm rollback before replacing managed state.'
    cleanup_adguard || die 'Cannot clean target AdGuard Home; core state was not replaced.'
    stage 'Stopping services and restoring managed state'
    replace_managed_state
    install -d -o root -g root -m 0755 /etc/nginx/snippets/x-ui-auto-optional || die 'Cannot prepare optional nginx include directory.'
    if [[ "$ADGUARD_HOME" == true ]]; then
        chown -R root:root /opt/AdGuardHome
        chmod 0700 /opt/AdGuardHome
        chmod 0755 /opt/AdGuardHome/AdGuardHome
        chmod 0600 /opt/AdGuardHome/AdGuardHome.yaml /opt/AdGuardHome/managed.json
        # The restored helper is for installation only. Its functions must
        # not replace the embedded ownership checks used during rollback.
        (
            . /usr/local/lib/3x-ui-pro/managed-adguard.sh || exit 1
            agh_config && [[ "$AGH_ARCH" == "$ARCH" ]] || die 'Cannot validate restored AdGuard Home state.'
            if [[ "${RESTORED_ACTIVE[AdGuardHome]}" == active ]]; then
                # Older archived helpers install from the caller's cwd.
                cd "$AGH_DIR" || die 'Cannot enter the restored AdGuard Home directory.'
                agh_install_service || die 'Cannot recreate/start restored AdGuard Home service.'
            else
                prepare_stopped_adguard_service || die 'Cannot recreate stopped AdGuard Home service.'
            fi
        ) || return 1
    fi
    repair_panel_certificates
    prepare_mtr_backend
    regenerate_diagnostics
    rm -rf /var/www/acme/.well-known/acme-challenge
    prepare_acme_webroot
    remove_legacy_certbot_cron || die 'Cannot remove the exact legacy project renewal job.'
    restore_firewall
    stage 'Restoring saved service states'
    systemctl daemon-reload
    nginx -t > "$STAGING/nginx-test.log" 2>&1 || die 'nginx -t failed; nginx was not started. Fix the configuration and rerun restore.'
    rm -f -- "$XHTTP_SOCKET"
    restore_service_states
    check_health
    sync || die 'Cannot synchronize verified Restore.'
    write_restore_phase committed || die 'Cannot save the verified Restore result.'
    RESTORE_RECOVERY=0
    RESUME_CERTBOT_TIMER=0
    finish_committed_restore "$BACKUP_STORE/.restore-pending" || {
        warn_restore_blocked "$BACKUP_STORE/.restore-pending"
        return 1
    }
    # The archive records whether tuning was managed. Probe the target kernel afresh.
    if [[ -f "$STAGING/files$SYSCTL_FILE" ]]; then tune_kernel || :; fi
    tune_conntrack || warn 'Conntrack: shared tuning helper could not run.'
    if [[ -f $STAGING/tls-not-current ]]; then
        local tls
        if [[ ${XUI_RESTORE_LANG:-en} == ru ]]; then
            tls='HTTPS: UNVERIFIED. Данные восстановлены. Проверьте время и DNS, обновите сертификаты через Certbot и проверьте HTTPS.'
        else
            tls='HTTPS: UNVERIFIED. Data restored. Check the clock and DNS, renew the certificates with Certbot and verify HTTPS.'
        fi
        if [[ ${XUI_RESTORE_WARNING_FD:-} == 5 ]]; then printf '%s\n' "$tls" >&5; else warn "$tls"; fi
    else
        printf '\nRestore completed successfully.\n'
    fi
    warn 'Recovery uses the saved domains. On a new VPS, point their DNS to this VPS separately.'
    if [[ -n "$RESTORE_DOT_WARNING" ]]; then
        if [[ ${XUI_RESTORE_WARNING_FD:-} == 5 ]]; then
            printf '%s\n' "$RESTORE_DOT_WARNING" >&5
        else
            warn "$RESTORE_DOT_WARNING"
        fi
    fi
}

# Explicit one-shot maintenance: reuse trusted renderers without running Restore.
cmd_update_hooks() (
    local deploy=/etc/letsencrypt/renewal-hooks/deploy domains vision directory='' name
    local -a hooks=(3x-ui-auto-nginx) changed=() names
    [[ -d "$deploy" && ! -L /etc/letsencrypt && ! -L /etc/letsencrypt/renewal-hooks && ! -L "$deploy" ]] ||
        die 'Unsafe/missing project deploy directory; no hooks changed.'
    domains=$(restored_certificate_domains "$deploy/3x-ui-auto-nginx") || die 'Unrecognized project hook; no hooks changed.'
    mapfile -t names <<< "$domains"
    vision=$(restored_vision_domain "$deploy/3x-ui-auto-nginx-vision") || die 'Unrecognized Vision hook; no hooks changed.'
    [[ -z "$vision" ]] || hooks+=(3x-ui-auto-nginx-vision)
    for name in "${hooks[@]}"; do
        [[ "$(stat -c '%u:%g:%a' "$deploy/$name")" == '0:0:755' ]] || die 'Unowned project hook; no hooks changed.'
    done
    directory=$(mktemp -d /etc/letsencrypt/.3x-ui-hooks-XXXXXX) || die 'Cannot prepare private hook update.'
    chmod 0700 "$directory" || die 'Cannot protect hook update directory.'
    # Each rename is atomic; a later failure restores every attempted replacement.
    trap 'result=$?; trap - EXIT ERR; if (( result )); then
        for name in "${changed[@]}"; do
            if cp -a -- "$directory/$name.old" "$directory/$name.restore" &&
               mv -fT -- "$directory/$name.restore" "$deploy/$name"; then :;
            else warn "Cannot restore project hook: $name"; fi
        done
        warn "Hook update failed; original files retained in $directory";
    fi; exit "$result"' EXIT
    trap 'exit 1' ERR
    trap 'exit 130' INT
    trap 'exit 143' TERM
    render_certificate_hook "${names[0]}" "${names[1]}" > "$directory/3x-ui-auto-nginx.new"
    if [[ -n "$vision" ]]; then render_vision_hook "$vision" > "$directory/3x-ui-auto-nginx-vision.new"; fi
    # Prepare and validate both files before the first replacement.
    for name in "${hooks[@]}"; do
        bash -n "$directory/$name.new"
        chown root:root "$directory/$name.new"
        chmod 0755 "$directory/$name.new"
        cp -a -- "$deploy/$name" "$directory/$name.old"
    done
    for name in "${hooks[@]}"; do
        cmp -s "$deploy/$name" "$directory/$name.new" && continue
        changed+=("$name")
        mv -fT -- "$directory/$name.new" "$deploy/$name"
    done
    if (( ${#changed[@]} )); then
        ok 'Hooks updated successfully; services and certbot.timer were not changed.'
        printf 'Original hooks: %s\n' "$directory"
    else
        rm -rf -- "$directory"
        ok 'Project hooks are already current.'
    fi
)

cmd_list() {
    local archive entry stamp
    shopt -s nullglob
    local archives=("$BACKUP_STORE"/*.tar.gz) sorted=()
    if (( ! ${#archives[@]} )); then printf 'No backups in %s\n' "$BACKUP_STORE"; return; fi
    # Newest file time first, equal times by name descending (names hold the UTC creation time).
    # Entries without a file time of their own (a broken link, a directory) go last.
    for archive in "${archives[@]}"; do
        [[ -f "$archive" ]] && stamp=$(stat -L -c %Y -- "$archive" 2>/dev/null) || stamp=-1
        sorted+=("$stamp"$'\t'"$archive")
    done
    while IFS= read -r -d '' entry; do
        archive=${entry#*$'\t'}
        printf '%q %8s\n' "${archive##*/}" "$(du -h "$archive" | cut -f1)"
    done < <(printf '%s\0' "${sorted[@]}" | LC_ALL=C sort -z -t $'\t' -k1,1nr -k2r)
}

# Protocol 1: fd 9 is an inherited open-file description of this private inode.
# Re-locking that same description is nested ownership, never an env bypass.
acquire_stack_lock() {
    local directory=/run/3x-ui-auto-nginx path=/run/3x-ui-auto-nginx/operation.lock info candidate executable parent=$$
    local -a ancestors=() argv=()
    [[ $EUID == 0 ]] || { printf 'Run this operation as root.\n' >&2; return 1; }
    command -v flock >/dev/null || { printf 'Required tool unavailable: flock (util-linux).\n' >&2; return 1; }
    if [[ ! -e "$directory" && ! -L "$directory" ]]; then
        mkdir -m 0700 -- "$directory" || return 1
    fi
    [[ -d "$directory" && ! -L "$directory" && $(stat -c '%u:%g:%a' "$directory") == 0:0:700 ]] || {
        printf 'Unsafe operation lock directory.\n' >&2; return 1;
    }
    if [[ ! -e "$path" && ! -L "$path" ]]; then
        (umask 077; set -o noclobber; : > "$path") || return 1
    fi
    [[ -f "$path" && ! -L "$path" && $(stat -c '%u:%g:%a:%h' "$path") == 0:0:600:1 ]] || {
        printf 'Unsafe operation lock file.\n' >&2; return 1;
    }
    info=$(stat -Lc '%d:%i' "$path") || return 1
    if [[ $(stat -Lc '%d:%i' /proc/self/fd/9 2>/dev/null) != "$info" ]]; then
        exec 9<> "$path" || return 1
    fi
    [[ $(stat -Lc '%d:%i' /proc/self/fd/9) == "$info" ]] || return 1
    flock -n 9 || { printf 'Another stack operation is running.\n' >&2; return 75; }
    # Historic lock-unaware processes cannot be retroactively locked. Refuse
    # identifiable peers, excluding this process and its own trusted ancestors.
    while [[ "$parent" =~ ^[0-9]+$ && "$parent" != 0 ]]; do
        ancestors+=("$parent")
        parent=$(awk '/^PPid:/ {print $2}' "/proc/$parent/status" 2>/dev/null) || break
    done
    for candidate in /proc/[0-9]*/cmdline; do
        parent=${candidate#/proc/}; parent=${parent%/cmdline}
        [[ " ${ancestors[*]} " != *" $parent "* ]] || continue
        argv=()
        mapfile -d '' -t argv 2>/dev/null < "$candidate" || continue
        # Match script argv, not arbitrary substrings in bash -c or test code.
        executable=${argv[0]:-}
        case "${executable##*/}" in bash|sh|env) ;; *) continue ;; esac
        case "${argv[1]:-}" in
            */x-ui-backup|*/x-ui-backup.sh)
                case "${argv[2]:-}" in backup|restore|update-hooks)
                    printf 'An existing Backup utility is running; let it finish first.\n' >&2; return 75 ;;
                esac ;;
        esac
    done
    local paths=/var/lib/xui-client-paths-pending
    if [[ ${1:-} != restore-clients && ${1:-} != lock-check && ( -e $paths || -L $paths ) ]]; then
        printf '%s\n' 'Повторите перенос клиентов [3] → [4], чтобы восстановить пути подписок.' \
            'Resume client restore [3] → [4] to recover subscription paths.' >&2
        return 1
    fi
    local pending=/var/backups/x-ui/.restore-pending
    if [[ ${1:-} == restore-clients && ( -e $paths || -L $paths ) && ( -e $pending || -L $pending ) ]]; then
        printf '%s\n' 'Конфликт снимка путей подписок и журнала Backup/Restore. Сохраните оба.' \
            'Subscription path snapshot conflicts with the Backup/Restore journal. Keep both.' >&2
        return 1
    fi
    [[ ${1:-} == lock-check || ( ! -e "$pending" && ! -L "$pending" ) ]] || recover_pending_restore "$pending" "${1:-}"
}

main() {
    local BACKUP_JSON=0
    case ${1:-} in
        capabilities)
            if [[ ${2:-} == recover-restore ]]; then printf 'restore-recovery:3\n'
            else printf '%s\n' 'xui-backup:1 inspect backup-json lock-fd9'; fi
            return ;;
        telemt-check)
            # Exit 10 when TWPM is found: lets the installer menu show the same refusal in Russian first.
            local found=0
            telemt_present || found=$?
            (( found )) || return 10
            return 0 ;;
        inspect)
            [[ $# == 2 ]] || die 'Usage: x-ui-backup inspect <archive>'
            command -v python3 >/dev/null && command -v gzip >/dev/null || die 'Inspect requires Python 3 and gzip; no packages were installed.'
            validate_archive "$2" inspect
            return ;;
        extract-client-db)
            [[ $# == 3 && -n "$2" && -n "$3" ]] || die 'Usage: x-ui-backup extract-client-db <archive> <new-directory>'
            validate_archive "$2" client-db "$3"
            return ;;
    esac
    if [[ ${1:-} == extract ]]; then
        [[ $# == 3 && -n "$2" && -n "$3" ]] || die 'Usage: x-ui-backup extract <archive> <new-directory>'
        validate_archive "$2" extract "$3"
        return
    fi
    require_root
    case ${1:-} in backup|restore|update-hooks|lock-check|recover-restore) acquire_stack_lock "$1" || return $? ;; esac
    case ${1:-} in lock-check|recover-restore) return 0 ;; esac
    case ${1:-} in backup|restore|update-hooks)
        [[ ! -e /var/lib/3x-ui-auto-nginx/change-domains/journal.json && ! -L /var/lib/3x-ui-auto-nginx/change-domains/journal.json &&
           ! -L /var/lib/3x-ui-auto-nginx/change-domains && ! -L /var/lib/3x-ui-auto-nginx ]] ||
            die 'Unfinished Change Domains or Update operation: start the manager through SSH for verified recovery before Backup/Restore.' ;;
    esac
    if [[ ${1:-} == backup && ${2:-} == --json && $# == 2 ]]; then
        BACKUP_JSON=1
        exec 3>&1 1>&2
    fi
    export LC_ALL=C
    trap cleanup EXIT
    trap 'printf "\n" >&2; paint 2 "1;31" "[FAIL]" >&2; printf " Operation failed during: %s\n" "$STAGE" >&2; exit 1' ERR
    trap 'exit 130' INT
    trap 'exit 143' TERM
    case ${1:-} in
        backup) cmd_backup ;;
        restore) trap 'cleanup restore' EXIT; cmd_restore "${2:-}" ;;
        list) cmd_list ;;
        update-hooks) cmd_update_hooks ;;
        *) die 'Usage: x-ui-backup {backup [--json]|inspect <archive>|restore <archive>|recover-restore|extract <archive> <new-directory>|list|update-hooks}' ;;
    esac
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then main "$@"; fi
