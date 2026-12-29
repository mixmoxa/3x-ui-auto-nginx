#!/bin/bash
# 3x-ui Auto Nginx - based on x-ui-pro-refactor by mozaroc (github.com/mozaroc/3x-ui-pro), which derives from x-ui-pro by GFW4Fun (github.com/GFW4Fun/x-ui-pro)
# Copyright (C) 2026 xPROMSx contributors
# Material added by xPROMSx contributors is licensed GPL-3.0-only; inherited material keeps its authors' rights (see THIRD_PARTY_NOTICES.md).
# Additional attribution terms (GPL-3.0 section 7) apply to material added by xPROMSx contributors: see docs/NOTICE.md

MANAGER_VERSION='(dev)'

# ─── Output helpers ──────────────────────────────────────────────────────────
# Per invocation only: CLI and sourced helpers always start in English.
UI_LANG=en
UI_INTERACTIVE=0
UI_COMPLETION_FD=
ui_text() {
    local format=$1
    [[ ${UI_LANG:-en} != ru ]] || format=$2
    shift 2
    # Formats are literal UI text; domains, URLs and credentials are arguments.
    # shellcheck disable=SC2059
    printf "$format" "$@"
}

msg_ok() { if msg_color_enabled; then printf '\e[1;32m%s\e[0m\n' "$1"; else printf '%s\n' "$1"; fi; }
msg_err() { if msg_color_enabled; then printf '\e[1;31m%s\e[0m\n' "$1"; else printf '%s\n' "$1"; fi; }
msg_inf() { if msg_color_enabled; then printf '\e[1;38;5;167m%s\e[0m\n' "$1"; else printf '%s\n' "$1"; fi; }
msg_color_enabled() { [[ -t 1 && ${TERM:-dumb} != dumb && ! ${NO_COLOR+x} ]]; }
msg_warn() { if [[ -t 1 && ${TERM:-dumb} != dumb && ! ${NO_COLOR+x} ]]; then printf '\e[1;33m%s\e[0m\n' "$1"; else printf '%s\n' "$1"; fi; }
# 38;5;208 is orange: explanatory text of refusals and warnings (ui_note, ui_wrap).
ui_note() {
    if [[ -t 1 && ${TERM:-dumb} != dumb && ! ${NO_COLOR+x} ]]; then
        printf '\e[38;5;208m'; ui_text "$@"; printf '\e[0m'
    else ui_text "$@"; fi
}

# ui_wrap ANSI-CODE TEXT [WIDTH]: wrap by words, including before Python is installed.
# The default matches the 60-column frames. Longer words (e.g. URLs) stay whole.
ui_wrap() {
    local LC_ALL=C.UTF-8 width=${3:-60} color='' reset='' paragraph indent line word
    local -a words
    if [[ -n $1 && -t 1 && ${TERM:-dumb} != dumb && ! ${NO_COLOR+x} ]]; then
        printf -v color '\e[%sm' "$1"
        reset=$'\e[0m'
    fi
    while IFS= read -r paragraph; do
        indent=${paragraph%%[! ]*}
        line=$indent
        IFS=$' \t' read -r -a words <<< "$paragraph"
        for word in "${words[@]}"; do
            if [[ $line == "$indent" ]]; then
                line+=$word
            elif (( ${#line} + 1 + ${#word} > width )); then
                printf '%s%s%s\n' "$color" "$line" "$reset"
                line=$indent$word
            else
                line+=" $word"
            fi
        done
        if [[ $line == "$indent" ]]; then printf '\n'
        else printf '%s%s%s\n' "$color" "$line" "$reset"; fi
    done <<< "${2%$'\n'}"
}

# ui_install_question INPUT QUESTION [ANSI-CODE EXPLANATION]...
ui_install_question() {
    local input=$1
    ui_wrap '1' "$2" 76
    shift 2
    while (( $# )); do
        ui_wrap "$1" "$2" 76
        shift 2
    done
    printf '%s ' "$input"
}

ui_rule() {
    if msg_color_enabled; then printf '\e[38;5;167m%s\e[0m\n' '------------------------------------------------------------'
    else printf '%s\n' '------------------------------------------------------------'; fi
}
ui_frame() {
    if msg_color_enabled; then printf '\e[38;5;167m%s\e[0m\n' '============================================================'
    else printf '%s\n' '============================================================'; fi
}
# Refusal: red [FAIL] between frames, then the orange explanation (one language, chosen by the caller).
ui_refuse() {
    printf '\n'; ui_frame; msg_err '  [FAIL]'; ui_frame
    ui_wrap '38;5;208' "$1"; ui_frame
}
ui_title() {
    printf '\n'; ui_frame
    if [[ ${3:-} == centered ]]; then
        local title=$1 line centered
        while [[ -n $title ]]; do
            line=${title:0:60}
            printf -v centered '%*s%s' "$(((60 - ${#line}) / 2))" '' "$line"
            msg_inf "$centered"
            title=${title:60}
        done
    else
        msg_inf "  $1"
    fi
    if [[ ${2:-0} == 1 ]]; then ui_back '      © xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx'; fi
    ui_frame; printf '\n'
}
ui_section() {
    printf '\n'; msg_inf "  $1"; ui_rule
}
ui_header() {
    ui_title "3X-UI AUTO NGINX $MANAGER_VERSION" "${2:-0}" centered
    msg_inf "  $1"; ui_rule
}
ui_prompt() {
    ui_rule; ui_text '  Select an option: ' '  Выберите пункт: '
}
ui_back() {
    if [[ -t 1 && ${TERM:-dumb} != dumb && ! ${NO_COLOR+x} ]]; then
        printf '\e[2m%s\e[0m\n' "$1"
    else printf '%s\n' "$1"; fi
}
ui_complete() {
    # Private acknowledgement to manager_menu, separate from live stdout/stderr.
    # Cancellation still returns 0; no public operation exit codes are repurposed.
    if [[ ${UI_COMPLETION_FD:-} == 3 ]]; then printf 'completed\n' >&3; fi
    return 0
}
ui_size() {
    local bytes=$1 divisor=1 unit=B
    if (( bytes >= 1073741824 )); then divisor=1073741824 unit=GiB
    elif (( bytes >= 1048576 )); then divisor=1048576 unit=MiB
    elif (( bytes >= 1024 )); then divisor=1024 unit=KiB; fi
    if (( divisor == 1 )); then printf '%d B' "$bytes"
    else printf '%d.%d %s' "$((bytes/divisor))" "$((bytes%divisor*10/divisor))" "$unit"; fi
}
ui_archive() {
    local archive=$1 bytes=$2
    ui_text '  File: ' '  Файл: '; printf '%q\n' "${archive##*/}"
    local size
    size=$(ui_size "$bytes")
    if [[ ${3:-} == vpm ]]; then size+=" $(ui_text '(%s bytes)' '(%s байт)' "$bytes")"; fi
    ui_text '  Size: %s\n' '  Размер: %s\n' "$size"
    ui_text '  Directory: ' '  Каталог: '; printf '%q\n' "${archive%/*}"
}

select_language() {
    local answer
    while true; do
        ui_header 'SELECT LANGUAGE / ВЫБЕРИТЕ ЯЗЫК' 1
        printf '\n  1. English\n  2. Русский\n'
        ui_back '  3. Exit / Выход'
        printf '\n'; ui_rule; printf '  Select / Выбор: '
        IFS= read -r answer || return 1
        case "$answer" in
            1) UI_LANG=en; UI_INTERACTIVE=1; return 0 ;;
            2) UI_LANG=ru; UI_INTERACTIVE=1; return 0 ;;
            3) return 1 ;;
            *) printf 'Invalid selection / Неверный выбор.\n' ;;
        esac
    done
}

# The first interactive question must precede even source-ref validation.
# Importing the library and every CLI invocation keep their original startup.
if [[ ${BASH_SOURCE[0]:-} == "$0" && $# == 0 && -t 0 && -t 1 ]]; then
    select_language || exit 0
fi


# ─── Pre-flight checks ───────────────────────────────────────────────────────
check_os() {
    local os_id='' os_version='' key value
    while IFS='=' read -r key value || [[ -n "$key" ]]; do
        case "$value" in \"*\"|\'*\') value=${value:1:-1} ;; esac
        case "$key" in ID) os_id=$value ;; VERSION_ID) os_version=$value ;; esac
    done < /etc/os-release

    case "${os_id}" in
        ubuntu)
            [[ "$os_version" == "24.04" || "$os_version" == "26.04" ]] && return 0
            ;;
        debian)
            [[ "$os_version" == "13" ]] && return 0
            ;;
    esac

    msg_err "$(ui_text 'Unsupported OS: %s %s' 'Неподдерживаемая ОС: %s %s' "$os_id" "$os_version")"
    ui_text '\nThis script supports:\n  Ubuntu 24.04 / 26.04\n  Debian 13\n' '\nПоддерживаемые ОС:\n  Ubuntu 24.04 / 26.04\n  Debian 13\n'
    ui_text '\nPlease reinstall your server with one of the supported OS versions and try again.\n' '\nУстановите на сервер одну из поддерживаемых версий ОС и повторите запуск.\n'
    exit 1
}

check_cpu() {
    local cpuinfo="${1:-/proc/cpuinfo}" arch feature_field cpu_model cpu_flags
    CPU_SUPPORT_LEVEL="info"
    CPU_SUPPORT_TEXT=$(ui_text 'Compatible (acceleration not assessed)' 'Совместим (ускорение не проверялось)')
    arch=$(uname -m 2>/dev/null) || return 0
    case "$arch" in
        x86_64|i386|i486|i586|i686) feature_field="flags" ;;
        aarch64|arm64) feature_field="Features" ;;
        *) return 0 ;;
    esac
    cpu_model=$(grep -m1 -E '^[[:space:]]*model name[[:space:]]*:' "$cpuinfo" 2>/dev/null) || cpu_model=""
    cpu_flags=$(grep -m1 -E "^[[:space:]]*${feature_field}[[:space:]]*:" "$cpuinfo" 2>/dev/null) || return 0
    cpu_flags="${cpu_flags#*:}"
    [[ -n "${cpu_flags//[[:space:]]/}" ]] || return 0

    if [[ " $cpu_flags " =~ [[:space:]]aes[[:space:]] ]]; then
        CPU_SUPPORT_LEVEL="ok"
        CPU_SUPPORT_TEXT=$(ui_text 'Compatible (hardware AES available)' 'Совместим (аппаратный AES доступен)')
    else
        CPU_SUPPORT_LEVEL="warn"
        CPU_SUPPORT_TEXT=$(ui_text 'Compatible — hardware AES unavailable' 'Совместим — аппаратный AES недоступен')
        msg_warn "$(ui_text 'Hardware AES unavailable. Xray can run, but cryptographic performance may be lower.' 'Аппаратный AES недоступен. Xray может работать, но скорость шифрования может быть ниже.')"
        if [[ "${cpu_model,,}" == *qemu* ]]; then
            msg_warn "$(ui_text 'Generic QEMU/KVM CPU detected: host-passthrough / AES exposure is recommended when available.' 'Обнаружен стандартный CPU QEMU/KVM: при возможности включите host-passthrough / доступ к AES.')"
        fi
        msg_warn "$(ui_text 'Continuing installation.' 'Установка продолжается.')"
    fi
}


# ─── Constants ───────────────────────────────────────────────────────────────
XUIDB="/etc/x-ui/x-ui.db"
PROJECT_REF="${XUI_AUTO_REF:-main}"
PROJECT_STABLE_TAG_PATTERN='v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)'
configure_project_source() {
    if [[ "$PROJECT_REF" != main && ! "$PROJECT_REF" =~ ^[a-fA-F0-9]{40}$ &&
          ! "$PROJECT_REF" =~ ^$PROJECT_STABLE_TAG_PATTERN$ ]]; then
        msg_err 'Invalid XUI_AUTO_REF: use main, an exact 40-hex commit SHA, or a stable vMAJOR.MINOR.PATCH tag.'
        return 1
    fi
    GITHUB_RAW="https://raw.githubusercontent.com/xPROMSx/3x-ui-auto-nginx/${PROJECT_REF}"
}
# Validation is local only; source/import performs no operation.
configure_project_source || return 1 2>/dev/null || exit 1
PROJECT_SOURCE_SHA=
LEGACY_CERTBOT_CRON='@monthly certbot renew --non-interactive --pre-hook "systemctl stop nginx" --post-hook "systemctl start nginx" > /dev/null 2>&1'

# ─── Default argument values ─────────────────────────────────────────────────
domain=""
reality_domain=""
INSTALL="y"
CFALLOW="n"
PANEL_VERSION=""
INSTALL_AGH=n
INSTALL_SECURITY=n
DNS_PREPARED=n
DNS_FINALIZED=n
DNS_ROLLBACK_ATTEMPTED=n
DNS_ROLLBACK_RESULT=not_requested
INSTALL_VISION=n
INSTALL_WARP_RU=n
CREATE_CLIENT=n
vision_domain=''

# ─── Stop & clean previous install (called from main, after domain validation) ─
clean_previous_install() {
    rm -f /etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf || return 1
    if [[ -n ${VISION_PREVIOUS_DOMAIN:-} &&
          ( ${INSTALL_VISION:-n} != y || "$VISION_PREVIOUS_DOMAIN" != "${vision_domain:-}" ) ]]; then
        rm -f /etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision || return 1
        if [[ "${VISION_CERTIFICATE_TO_DELETE:-}" == "$VISION_PREVIOUS_DOMAIN" ]] &&
           ! certbot delete --cert-name "$VISION_PREVIOUS_DOMAIN" --non-interactive; then
            msg_warn "$(ui_text 'Could not delete the Vision certificate for %s. To remove it manually, run: sudo certbot delete --cert-name %s --non-interactive' 'Не удалось удалить сертификат Vision для %s. Для ручного удаления выполните: sudo certbot delete --cert-name %s --non-interactive' "$VISION_PREVIOUS_DOMAIN" "$VISION_PREVIOUS_DOMAIN")"
        fi
    fi
    local had_awg=n
    if [[ ${INSTALL_AWG:-n} != y ]] && has_managed_awg_inbound "${XUIDB:-/etc/x-ui/x-ui.db}"; then had_awg=y; fi
    rm -rf /etc/systemd/system/x-ui.service /usr/local/x-ui /etc/x-ui || return 1
    local site
    for site in /etc/nginx/sites-enabled/*; do
        case ${site##*/} in zz-telemt-web-manager.conf|zz-telemt-web-manager-acme.conf) continue ;; esac
        rm -rf -- "$site" || return 1
    done
    rm -rf /etc/nginx/sites-available/* || return 1
    rm -rf /etc/nginx/stream-enabled/* || return 1

    local dot_dir=/etc/nginx/stream-dot.d nginx_conf=/etc/nginx/nginx.conf
    local dot_file="$dot_dir/adguard-dot.conf" had_dot=n restored_config
    local router_include='include /etc/nginx/stream-enabled/*.conf;'
    local dot_include='include /etc/nginx/stream-dot.d/*.conf;'
    local stream_with_dot="stream { $router_include $dot_include }"

    if [[ -f $dot_file || -L $dot_file ]]; then had_dot=y; fi
    rm -f "$dot_file" || true
    rmdir "$dot_dir" 2>/dev/null || true
    # Keep trailing newlines when capturing awk's output for the in-place write.
    if grep -Fxq -- "$stream_with_dot" "$nginx_conf" 2>/dev/null &&
        restored_config=$(awk -v old="$stream_with_dot" -v new="stream { $router_include }" \
            '$0 == old { $0 = new } { print }' "$nginx_conf" && printf '.'); then
        printf '%s' "${restored_config%.}" > "$nginx_conf" || true
    fi
    # UFW ignores comments when deleting by selector. Require the exact
    # project rule and no alternative policy for the other address family.
    local rules matches port
    if [[ $had_awg == y || $had_dot == y ]]; then
        if ! rules=$(LC_ALL=C ufw show added); then
            msg_warn "$(ui_text 'Cannot inspect UFW. Rules retained.' 'Не удалось проверить UFW. Правила сохранены.')"
            return 0
        fi
        for port in 8443/udp 853/tcp; do
            [[ ( $port == 8443/udp && $had_awg == y ) || ( $port == 853/tcp && $had_dot == y ) ]] || continue
            matches=$(grep -E "^ufw (allow|deny|reject|limit)( log(-all)?)? ($port|proto ${port#*/} from any to any port ${port%/*})( |$)" <<< "$rules") || continue
            if [[ $matches == "ufw allow $port comment '3x-ui-auto-nginx'" ]]; then
                ufw delete allow "$port" comment 3x-ui-auto-nginx ||
                    msg_warn "$(ui_text 'Cannot delete the managed UFW rule for %s.' 'Не удалось удалить правило UFW проекта для %s.' "$port")"
            else
                msg_warn "$(ui_text 'UFW rule for %s retained. Ownership is unconfirmed.' 'Правило UFW для %s сохранено. Принадлежность не подтверждена.' "$port")"
            fi
        done
    fi
}

# ─── Port / path generators ──────────────────────────────────────────────────
get_port() {
    echo $(( ((RANDOM<<15)|RANDOM) % 49152 + 10000 ))
}

gen_random_string() {
    local length="$1"
    head -c 4096 /dev/urandom | tr -dc 'a-zA-Z0-9' | head -c "$length"
    echo
}

# 0 = free, 3 = occupied, other = probe failure. After release dependencies.
check_free() {
    python3 - "$1" <<'PYPORT'
import errno, socket, sys
try:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(('127.0.0.1', int(sys.argv[1])))
except OSError as error:
    sys.exit(3 if error.errno == errno.EADDRINUSE else 2)
PYPORT
}

ALLOCATED_TCP_PORTS=()
make_port() {
    # Assign in the caller shell: command substitution would discard reservations.
    local destination candidate used attempt status
    for destination in "$@"; do
        candidate=$(get_port)
        for ((attempt=0; attempt<128; attempt++, candidate=(candidate>=59151?10000:candidate+1))); do
            for used in "${ALLOCATED_TCP_PORTS[@]}"; do
                [[ "$used" != "$candidate" ]] || break
            done
            [[ "${used:-}" != "$candidate" ]] || continue
            status=0
            check_free "$candidate" || status=$?
            if (( status == 0 )); then
                printf -v "$destination" '%s' "$candidate"
                ALLOCATED_TCP_PORTS+=("$candidate")
                break
            fi
            (( status == 3 )) || { msg_err 'Internal TCP port probe failed.'; return 1; }
        done
        (( attempt < 128 )) || { msg_err 'No free distinct internal TCP port found.'; return 1; }
    done
}

# ─── Generate paths (ports follow mandatory release dependencies in main) ───

initialize_installation() {
    sub_path=$(gen_random_string 10)
    json_path=$(gen_random_string 10)
    panel_path=$(gen_random_string 16)
    ws_path=$(gen_random_string 10)
    trojan_path=$(gen_random_string 10)
    xhttp_path=$(gen_random_string 16)
    config_username=$(gen_random_string 10)
    config_password=$(gen_random_string 20)
    diag_path="/net-$(gen_random_string 16)/"
    diag_token=$(gen_random_string 16)
}

parse_installation_args() {
    while [ "$#" -gt 0 ]; do
        case "$1" in -install|-subdomain|-reality_domain|-ONLY_CF_IP_ALLOW|-version)
            (( $# >= 2 )) || { msg_err "Missing argument: $1"; return 2; } ;; esac
        case "$1" in
            -install)          INSTALL="$2";           shift 2 ;;
            -subdomain)        domain="$2";            shift 2 ;;
            -reality_domain)   reality_domain="$2";    shift 2 ;;
            -ONLY_CF_IP_ALLOW) CFALLOW="$2";           shift 2 ;;
            -version)
                PANEL_VERSION="${2:-}"
                [[ -n "$PANEL_VERSION" ]] || { msg_err "-version requires a stable release tag."; exit 1; }
                shift 2 ;;
            -uninstall)        msg_err "The -uninstall option has been removed."; return 2 ;;
            *)                 shift 1 ;;
        esac
    done
}

# Only stable release versions at or above the supported security baseline.
_validate_panel_version() {
    local version="${1#v}"
    if [[ ! "$version" =~ ^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$ ]] ||
       [[ "$(printf '%s\n' 3.8.0 "$version" | sort -V | head -n1)" != "3.8.0" ]]; then
        msg_err "Unsupported 3X-UI version: $1. Use a stable release >= v3.8.0."
        return 1
    fi
}

# ─── Detect package manager ───────────────────────────────────────────────────


# ─────────────────────────────────────────────────────────────────────────────
# EXISTING INSTALLATION
# ─────────────────────────────────────────────────────────────────────────────
detect_existing_installation() {
    EXISTING_INSTALL_CATEGORIES=()
    if [[ -e /etc/x-ui || -e /usr/local/x-ui || -e /usr/bin/x-ui ||
          -e /etc/systemd/system/x-ui.service || -e /lib/systemd/system/x-ui.service ]] ||
       systemctl is-active --quiet x-ui 2>/dev/null || systemctl is-enabled --quiet x-ui 2>/dev/null; then
        EXISTING_INSTALL_CATEGORIES+=("3X-UI installation")
    fi
    if [[ -e /usr/local/lib/3x-ui-pro || -e /usr/local/bin/x-ui-backup ||
          -e /etc/systemd/system/mtr-backend.service ]] ||
       systemctl is-active --quiet mtr-backend 2>/dev/null || systemctl is-enabled --quiet mtr-backend 2>/dev/null; then
        EXISTING_INSTALL_CATEGORIES+=("Project runtime / diagnostics")
    fi
    if [[ -d /etc/nginx ]] || compgen -G '/etc/nginx/sites-enabled/*' >/dev/null ||
       compgen -G '/etc/nginx/sites-available/*' >/dev/null || compgen -G '/etc/nginx/stream-enabled/*' >/dev/null ||
       compgen -G '/etc/nginx/snippets/*' >/dev/null ||
       [[ "$(dpkg-query -W -f='${Status}' nginx-common 2>/dev/null)" == 'install ok installed' ]]; then
        EXISTING_INSTALL_CATEGORIES+=("nginx configuration / package")
    fi
    if [[ -d /root/cert ]] || compgen -G '/etc/letsencrypt/live/*' >/dev/null; then
        EXISTING_INSTALL_CATEGORIES+=("TLS certificates")
    fi
    if command -v crontab >/dev/null && LC_ALL=C crontab -l 2>/dev/null | grep -Fxq -- "$LEGACY_CERTBOT_CRON"; then
        EXISTING_INSTALL_CATEGORIES+=("Legacy project certificate renewal")
    fi
    if [[ -e /opt/AdGuardHome || -e /etc/systemd/system/AdGuardHome.service ||
          -e /etc/nginx/snippets/adguard.conf || -e /etc/nginx/snippets/x-ui-auto-optional/adguard.conf ]] ||
       systemctl is-active --quiet AdGuardHome 2>/dev/null || systemctl is-enabled --quiet AdGuardHome 2>/dev/null; then
        EXISTING_INSTALL_CATEGORIES+=("AdGuard Home")
    fi
    return 0
}

confirm_destructive_reinstall() {
    local answer category vision_hook=/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision
    local -a vision_warning=()
    VISION_CERTIFICATE_TO_DELETE=''
    detect_existing_installation
    (( ${#EXISTING_INSTALL_CATEGORIES[@]} )) || return 0
    msg_warn '============================================================'
    msg_warn "$(ui_text '  Existing installation detected' '  Обнаружена существующая установка')"
    msg_warn '============================================================'
    for category in "${EXISTING_INSTALL_CATEGORIES[@]}"; do msg_warn " [!] $category"; done
    if [[ -e $vision_hook || -L $vision_hook ]] &&
       VISION_CERTIFICATE_TO_DELETE=$(vision_certificate_for_reinstall "$vision_hook"); then
        vision_warning=('1;33' "$(ui_text ' [!] The Vision certificate for %s will be deleted. It can only be restored from a Backup made before reinstalling.' ' [!] Сертификат Vision для %s будет удалён. Вернуть его можно только из Backup, сделанного до переустановки.' "$VISION_CERTIFICATE_TO_DELETE")")
    fi
    printf '\n'
    ui_install_question '>' "$(ui_text 'Type YES to remove the existing deployment and continue:' 'Чтобы удалить существующую установку и продолжить, введите YES:')" \
        "${vision_warning[@]}" \
        '38;5;208' "$(ui_text '  Continuing will run a full OS dist-upgrade (services may restart),\n  remove data in project-managed installation paths and replace nginx configuration.\n  Use a clean dedicated VPS; this is a full rebuild, not an update.\n  The OS upgrade cannot be rolled back. Copy a backup off-host first.' '  Продолжение запустит полный dist-upgrade ОС (службы могут перезапуститься),\n  удалит данные в управляемых проектом каталогах и заменит конфигурацию nginx.\n  Используйте чистый выделенный VPS: это полная переустановка, а не обновление.\n  Обновление ОС нельзя откатить. Сначала скопируйте Backup за пределы VPS.')"
    if ! IFS= read -r answer || [[ "$answer" != YES ]]; then
        msg_err "$(ui_text 'Cancelled. Existing deployment was not changed.' 'Отменено. Существующая установка не изменена.')"
        return 1
    fi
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
        crontab - < "$directory/new" && crontab -l > "$directory/verified" &&
            cmp -s "$directory/new" "$directory/verified" || { rm -rf "$directory"; return 1; }
    fi
    rm -rf "$directory"
}

cleanup_adguard() {
    local fragment unit=n
    if [[ -e /etc/systemd/system/AdGuardHome.service || -L /etc/systemd/system/AdGuardHome.service ]] ||
       systemctl cat AdGuardHome >/dev/null 2>&1 || systemctl is-active --quiet AdGuardHome 2>/dev/null; then
        unit=y
        fragment=$(systemctl show -p FragmentPath --value AdGuardHome) || return 1
        [[ "$fragment" == /etc/systemd/system/AdGuardHome.service && ! -L $fragment ]] || {
            msg_err "$(ui_text 'Unowned AdGuard Home unit at %s.' 'Чужой unit AdGuard Home по пути %s.' "$fragment")"
            return 1
        }
    fi
    if [[ $unit == y || -e /opt/AdGuardHome || -L /opt/AdGuardHome ||
          -e /etc/nginx/snippets/x-ui-auto-optional/adguard.conf || -e /etc/nginx/snippets/adguard.conf ]]; then
        # Use the selected project's parser. Do not source the old local helper.
        (
            . "$PANEL_STAGE/managed-adguard.sh" || exit 1
            [[ -f /usr/local/lib/3x-ui-pro/managed-adguard.sh && ! -L /usr/local/lib/3x-ui-pro/managed-adguard.sh ]] &&
                agh_config ownership >/dev/null 2>&1 || {
                    msg_err "$(ui_text 'Cannot match /opt/AdGuardHome/managed.json to AdGuardHome.yaml. Files retained.' 'Не подтверждено соответствие /opt/AdGuardHome/managed.json и AdGuardHome.yaml. Файлы сохранены.')"
                    exit 1
                }
            [[ $unit != y ]] || agh_unit >/dev/null 2>&1 || {
                msg_err "$(ui_text 'Unrecognized ExecStart in %s. Service retained.' 'Неизвестный ExecStart в %s. Служба сохранена.' "$fragment")"
                exit 1
            }
        ) || return 1
    fi
    [[ ${1:-} != check ]] || return 0
    local was_active=n was_enabled=n failed=n
    if [[ $unit == y ]]; then
        if systemctl is-active --quiet AdGuardHome; then was_active=y; fi
        if systemctl is-enabled --quiet AdGuardHome; then was_enabled=y; fi
        if ! systemctl stop AdGuardHome || systemctl is-active --quiet AdGuardHome ||
           ! systemctl disable AdGuardHome; then
            failed=y
        fi
    fi
    # During reinstall, recheck the sites at the deletion boundary. Both
    # service changes are still reversible and no project file was removed.
    if [[ $failed == n && ${1:-} == clean-sites ]] && ! manage_cover_sites clean; then
        failed=y
    fi
    if [[ $failed == y ]]; then
        if [[ $was_enabled == y ]] && ! systemctl is-enabled --quiet AdGuardHome; then
            systemctl enable AdGuardHome || msg_warn "$(ui_text 'Cannot re-enable AdGuard Home.' 'Не удалось вернуть автозапуск AdGuard Home.')"
        fi
        if [[ $was_active == y ]] && ! systemctl is-active --quiet AdGuardHome; then
            systemctl start AdGuardHome && systemctl is-active --quiet AdGuardHome ||
                msg_warn "$(ui_text 'Cannot confirm AdGuard Home restart.' 'Не удалось подтвердить запуск AdGuard Home.')"
        fi
        return 1
    fi
    if [[ $unit == y ]]; then
        rm -f /etc/systemd/system/AdGuardHome.service || return 1
        systemctl daemon-reload || return 1
    fi
    rm -rf /opt/AdGuardHome || return 1
    rm -f /etc/nginx/snippets/adguard.conf /etc/nginx/snippets/x-ui-auto-optional/adguard.conf || return 1
    rm -f /usr/local/lib/3x-ui-pro/managed-adguard.sh
}

# ─────────────────────────────────────────────────────────────────────────────
# GET SERVER IP
# ─────────────────────────────────────────────────────────────────────────────
IP4_REGEX="^[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}$"

get_server_ip() {
    IP4=$(ip route get 8.8.8.8 2>&1 | grep -Po -- 'src \K\S*')
    [[ $IP4 =~ $IP4_REGEX ]] || IP4=$(curl -4 -fsS --connect-timeout 5 --max-time 10 https://ipv4.icanhazip.com | tr -d '[:space:]')
    [[ $IP4 =~ $IP4_REGEX ]] || IP4=""
}

# ─────────────────────────────────────────────────────────────────────────────
# DOMAIN VALIDATION
# ─────────────────────────────────────────────────────────────────────────────
valid_hostname() {
    local LC_ALL=C label
    local -a labels
    (( ${#1} > 0 && ${#1} <= 253 )) &&
        [[ "$1" =~ ^[a-zA-Z0-9.-]+$ && "$1" == *.* && "$1" != *. ]] || return 1
    IFS=. read -r -a labels <<< "$1"
    for label in "${labels[@]}"; do
        [[ "$label" =~ ^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$ ]] || return 1
    done
}

validate_domains() {
    local LC_ALL=C
    while true; do
        [[ -n "$domain" ]] && break
        ui_install_question '>' "$(ui_text 'Enter the domain for your 3X-UI panel:' 'Введите домен панели 3X-UI:')"
        IFS= read -r domain || { msg_err "$(ui_text 'Panel domain is required.' 'Необходимо указать домен панели.')"; return 1; }
    done
    valid_hostname "$domain" || { msg_err "$(ui_text 'Invalid panel hostname: use ASCII DNS labels (punycode supported), without URL, whitespace or terminal dot.' 'Некорректный домен панели: используйте DNS-имя в ASCII (punycode поддерживается), без URL, пробелов и точки в конце.')"; return 1; }
    domain=${domain,,}

    while true; do
        [[ -n "$reality_domain" ]] && break
        ui_install_question '>' "$(ui_text 'Enter the domain for VLESS REALITY:' 'Введите домен VLESS REALITY:')"
        IFS= read -r reality_domain || { msg_err "$(ui_text 'REALITY domain is required.' 'Необходимо указать домен REALITY.')"; return 1; }
    done
    valid_hostname "$reality_domain" || { msg_err "$(ui_text 'Invalid REALITY hostname: use ASCII DNS labels (punycode supported), without URL, whitespace or terminal dot.' 'Некорректный домен REALITY: используйте DNS-имя в ASCII (punycode поддерживается), без URL, пробелов и точки в конце.')"; return 1; }
    reality_domain=${reality_domain,,}

    if [[ "$domain" == "$reality_domain" ]]; then
        msg_err "$(ui_text 'Panel domain and REALITY domain must be different! Got: %s' 'Домены панели и REALITY должны различаться! Указано: %s' "$domain")"
        exit 1
    fi
}

# ─────────────────────────────────────────────────────────────────────────────
# INSTALL PACKAGES
# ─────────────────────────────────────────────────────────────────────────────
apt_system() {
    local output attempt rc deadline=$((SECONDS + 300))
    local -a statuses
    output=$(mktemp) || return 1
    for attempt in {1..30}; do
        if DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l UCF_FORCE_CONFFOLD=1 \
            apt-get -o DPkg::Lock::Timeout=300 -o Dpkg::Options::=--force-confdef \
            -o Dpkg::Options::=--force-confold -o Acquire::Retries=3 \
            -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 \
            "$@" 2>&1 | tee "$output"; then
            statuses=("${PIPESTATUS[@]}")
        else
            statuses=("${PIPESTATUS[@]}")
        fi
        rc=${statuses[0]}
        (( statuses[1] == 0 )) || { rm -f "$output"; return 1; }
        if (( rc == 0 )); then rm -f "$output"; return 0; fi
        # apt update's lists lock does not use DPkg::Lock::Timeout.
        if ! grep -Eq 'Could not get lock|Unable to acquire.*lock' "$output"; then break; fi
        (( SECONDS < deadline )) || break
        sleep 10
    done
    rm -f "$output"; return "$rc"
}

setup_swap() {
    [[ "${INSTALL_SECURITY:-n}" == y ]] || return 0
    SWAP_RESULT=skipped
    SWAP_REASON='required tools unavailable'
    local tool active fs available fstab_tmp='' identity
    for tool in swapon swapoff findmnt df awk fallocate chmod mkswap stat cp mv mktemp grep rm; do
        command -v "$tool" >/dev/null || return 0
    done
    SWAP_REASON='cannot inspect active swap'
    active=$(swapon --show=NAME --noheadings --raw) || return 0
    if [[ -n "$active" ]]; then SWAP_RESULT=existing; return 0; fi
    SWAP_REASON='/swapfile already exists'
    [[ ! -e /swapfile && ! -L /swapfile ]] || return 0
    SWAP_REASON='unsupported filesystem'
    fs=$(findmnt -n -o FSTYPE --target /) || return 0
    [[ "$fs" == ext4 || "$fs" == xfs ]] || return 0
    SWAP_REASON='less than 4 GiB free'
    available=$(df -Pk / | awk 'END {print $4}') || return 0
    [[ "$available" =~ ^[0-9]+$ ]] && (( available >= 4194304 )) || return 0
    SWAP_REASON='fstab unavailable or already references /swapfile'
    [[ -f /etc/fstab && ! -L /etc/fstab ]] || return 0
    awk '$1 == "/swapfile" {found=1} END {exit found}' /etc/fstab || return 0
    SWAP_REASON='cannot create private swap file'
    (set -o noclobber; umask 077; : > /swapfile) 2>/dev/null || return 0
    identity=$(stat -c '%d:%i' /swapfile) || { rm -f /swapfile; return 0; }
    # Only this invocation's file is owned; never remove pre-existing swap.
    while :; do
        SWAP_REASON='allocation failed'
        fallocate -l 1G /swapfile && chmod 600 /swapfile || break
        SWAP_REASON='mkswap failed'
        mkswap /swapfile || break
        SWAP_REASON='activation failed'
        swapon /swapfile || break
        active=$(swapon --show=NAME --noheadings --raw) || break
        grep -Fxq /swapfile <<< "$active" || break
        SWAP_REASON='fstab update failed'
        # Stage the append privately: a failed write must not leave a partial entry.
        fstab_tmp=$(mktemp /etc/.3x-ui-fstab.XXXXXX) || break
        cp -p /etc/fstab "$fstab_tmp" || break
        printf '\n/swapfile none swap sw 0 0\n' >> "$fstab_tmp" || break
        mv -f "$fstab_tmp" /etc/fstab || break
        SWAP_RESULT=created
        return 0
    done
    [[ -z "$fstab_tmp" ]] || rm -f "$fstab_tmp"
    if active=$(swapon --show=NAME --noheadings --raw); then
        if grep -Fxq /swapfile <<< "$active"; then
            swapoff /swapfile || { SWAP_REASON+='; swap cleanup failed'; return 0; }
        fi
        if [[ ! -L /swapfile && "$(stat -c '%d:%i' /swapfile)" == "$identity" ]]; then
            rm -f /swapfile || SWAP_REASON+='; file cleanup failed'
        fi
    else
        SWAP_REASON+='; activation unknown, file retained'
    fi
    return 0
}

ensure_sshd_runtime_dir() {
    local directory=/run/sshd config=/usr/lib/tmpfiles.d/openssh-server.conf
    [[ ! -L "$directory" && ( ! -e "$directory" || -d "$directory" ) ]] || {
        msg_err 'Unsafe OpenSSH runtime path: /run/sshd must be a real directory, not a symlink or file.'; return 1;
    }
    if [[ -f "$config" ]]; then
        systemd-tmpfiles --create --prefix="$directory" "$config" || {
            msg_err 'Could not prepare OpenSSH runtime directory through systemd-tmpfiles.'; return 1;
        }
    fi
    [[ ! -L "$directory" && ( ! -e "$directory" || -d "$directory" ) ]] || {
        msg_err 'Unsafe OpenSSH runtime path after tmpfiles: /run/sshd.'; return 1;
    }
    if [[ ! -d "$directory" || "$(stat -c '%u:%g:%a' -- "$directory")" != 0:0:755 ]]; then
        install -d -o root -g root -m 0755 -- "$directory" || {
            msg_err 'Could not restore OpenSSH runtime directory ownership/permissions.'; return 1;
        }
    fi
    [[ ! -L "$directory" && -d "$directory" && "$(stat -c '%u:%g:%a' -- "$directory")" == 0:0:755 ]] || {
        msg_err 'OpenSSH runtime directory verification failed: expected root:root mode 0755.'; return 1;
    }
}

check_systemd_manager() {
    local version
    if ! version=$(systemctl --system show --property=Version --value) || [[ -z "$version" ]]; then
        msg_err 'systemd manager is unavailable after package operations; cannot safely continue configuration.'; return 1
    fi
}

preflight_base_os() {
    local audit binary
    for binary in apt-get apt-config dpkg systemctl timedatectl getent /usr/sbin/sshd; do
        command -v "$binary" >/dev/null || { msg_err "Base OS tool unavailable: $binary"; return 1; }
    done
    command -v mount >/dev/null && unshare --mount --propagation private -- true || {
        msg_err "$(ui_text 'Private nginx validation requires a mount namespace. Existing files retained.' 'Для изолированной проверки nginx требуется пространство монтирования. Данные сохранены.')"
        return 1
    }
    audit=$(dpkg --audit) || return 1
    [[ -z "$audit" ]] || { msg_err 'Incomplete dpkg state; repair it before installation.'; return 1; }
    ensure_sshd_runtime_dir || return 1
    /usr/sbin/sshd -t || { msg_err 'OpenSSH configuration validation failed before OS preparation.'; return 1; }
    if systemctl is-active --quiet ssh.socket; then
        BASE_SSH_UNIT=ssh.socket
    elif systemctl is-active --quiet ssh.service; then
        BASE_SSH_UNIT=ssh.service
    else
        msg_err 'No active SSH service/socket; refusing OS preparation.'; return 1;
    fi
    getent ahosts debian.org >/dev/null || getent ahosts cloudflare.com >/dev/null || { msg_err 'Initial libc DNS resolution failed.'; return 1; }
}

verify_base_os() {
    local binary
    check_systemd_manager || return 1
    ensure_sshd_runtime_dir || return 1
    /usr/sbin/sshd -t || { msg_err 'OpenSSH configuration validation failed after OS preparation.'; return 1; }
    systemctl is-active --quiet "$BASE_SSH_UNIT" || {
        msg_err "Original SSH activation unit is not active after OS preparation: $BASE_SSH_UNIT."; return 1;
    }
    for binary in curl wget jq python3 openssl ip ss ufw htpasswd; do
        command -v "$binary" >/dev/null || return 1
    done
    getent ahosts debian.org >/dev/null || getent ahosts cloudflare.com >/dev/null
}

prepare_base_os() {
    msg_warn "$(ui_text 'Preparing OS: full dist-upgrade; package changes cannot be rolled back.' 'Подготовка ОС: полный dist-upgrade; изменения пакетов нельзя откатить.')"
    apt_system -o APT::Update::Error-Mode=any update || { msg_err "$(ui_text 'APT list refresh failed (exit %s). Package changes are not rolled back.' 'Не удалось обновить списки APT (exit %s). Изменения пакетов не откатываются.' "$?")"; return 1; }
    # Show the full upgrade plan before applying it with normal APT safeguards.
    apt_system -s -y dist-upgrade || { msg_err "$(ui_text 'Full upgrade simulation failed (exit %s). No deployment cleanup was performed.' 'Проверка полного обновления завершилась ошибкой (exit %s). Данные установки не удалялись.' "$?")"; return 1; }
    apt_system -y dist-upgrade || { msg_err "$(ui_text 'Full OS upgrade failed (exit %s). Package changes are not rolled back.' 'Полное обновление ОС завершилось ошибкой (exit %s). Изменения пакетов не откатываются.' "$?")"; return 1; }
    apt_system -y --no-install-recommends install curl wget jq python3 openssl \
        ca-certificates procps iproute2 ufw tar gzip apache2-utils || { msg_err "$(ui_text 'System dependency installation failed (exit %s). Package changes are not rolled back.' 'Установка системных зависимостей завершилась ошибкой (exit %s). Изменения пакетов не откатываются.' "$?")"; return 1; }
    verify_base_os || return 1
    BASE_OS_RESULT=configured
}

prepare_system_dns() {
    [[ "${INSTALL_SECURITY:-n}" == y ]] || return 0
    local output status
    DNS_PREPARED=y
    if ! output=$(python3 "$PANEL_STAGE/managed-security.py" --prepare-dns "$PANEL_STAGE/dns-checkpoint"); then
        status=$(printf '%s' "$output" | python3 -c 'import json,sys; print(json.load(sys.stdin)["status"])') || status=failed_unverified
        printf '%s' "$output" | python3 -c 'import json,sys; [print("[!] DNS preparation: "+w,file=sys.stderr) for w in json.load(sys.stdin)["warnings"]]'
        if [[ "$status" == failed_rolled_back || "$status" == failed_unchanged ]]; then
            DNS_PREPARED=n
            DOT_RESULT=$status
            if [[ "$status" == failed_rolled_back ]]; then
                msg_warn "$(ui_text 'DoT unavailable; original DNS restored. Continuing core, Fail2ban and APT installation. Inspect the DNS failure above.' 'DoT недоступен; исходные настройки DNS восстановлены. Установка основного стека, Fail2ban и APT продолжается. Проверьте ошибку DNS выше.')"
            else
                msg_warn "$(ui_text 'DoT preparation failed; DNS is unchanged. Continuing core, Fail2ban and APT installation.' 'Подготовка DoT завершилась ошибкой. Настройки DNS сохранены, установка основного стека, Fail2ban и APT продолжается.')"
            fi
            verify_base_os
            return $?
        fi
        DOT_RESULT=failed_unverified
        return 1
    fi
    DOT_RESULT=configured
    printf '%s' "$output" | python3 -c 'import json,sys; [print("[!] "+w) for w in json.load(sys.stdin)["warnings"]]'
    verify_base_os
}

rollback_system_dns() {
    local output
    DNS_ROLLBACK_ATTEMPTED=y
    DNS_ROLLBACK_RESULT=failed_unverified
    output=$(python3 "$PANEL_STAGE/managed-security.py" --rollback-dns "$PANEL_STAGE/dns-checkpoint")
    DNS_ROLLBACK_RESULT=$(printf '%s' "$output" | python3 -c 'import json,sys; print(json.load(sys.stdin)["status"])') || return 1
    printf '%s' "$output" | python3 -c 'import json,sys; [print("[!] "+w,file=sys.stderr) for w in json.load(sys.stdin)["warnings"]]'
    if [[ "$DNS_ROLLBACK_RESULT" == failed_rolled_back ]]; then DNS_PREPARED=n; return 0; fi
    return 1
}

finish_initial_reboot() {
    [[ -e /var/run/reboot-required ]] || return 0
    if (( $1 != 0 )); then
        msg_warn "$(ui_text 'Reboot required, but installation failed. Inspect the failure before rebooting manually: sudo reboot' 'Нужна перезагрузка, но установка завершилась ошибкой. Разберитесь с ошибкой перед ручной перезагрузкой: sudo reboot')"
    else
        msg_warn "$(ui_text 'Initial upgrade requires a manual reboot: sudo reboot. Post-reboot acceptance is pending.' 'После первоначального обновления нужна ручная перезагрузка: sudo reboot. Проверка после перезагрузки ещё не выполнена.')"
    fi
}

install_packages() {
    if [[ ${INSTALL} == *"y"* ]]; then
        apt_system -y install bash sudo nginx-full certbot sqlite3 netcat-openbsd mtr-tiny python3-configobj python3-cryptography libcap2-bin tzdata || return 1
        if ! ipv6_available; then
            rm -f /etc/nginx/sites-enabled/default || return 1
        fi
        systemctl daemon-reload && systemctl enable --now nginx || return 1
    fi

    local binary
    for binary in openssl sysctl ip ss tar gzip curl wget jq bash sudo nginx certbot sqlite3 ufw nc mtr python3 setcap; do
        command -v "$binary" >/dev/null || { msg_err "Required binary is missing: $binary"; return 1; }
    done
    python3 -c 'import configobj, cryptography' || { msg_err 'Required Python modules are unavailable: configobj, cryptography.'; return 1; }
}

# ─────────────────────────────────────────────────────────────────────────────
# SSL CERTIFICATES
# ─────────────────────────────────────────────────────────────────────────────
prepare_acme_webroot() {
    install -d -o root -g root -m 0755 /var/www/acme /var/www/acme/.well-known /var/www/acme/.well-known/acme-challenge
}

ipv6_available() {
    python3 - <<'PYIPV6'
import socket, sys
try:
    with socket.socket(socket.AF_INET6, socket.SOCK_STREAM): pass
except OSError:
    sys.exit(1)
PYIPV6
}

render_acme_nginx() {
    local stage=$1
    local -n inputs=$2
    local domain=${inputs[domain]} reality_domain=${inputs[reality_domain]} ipv6_listen=''
    [[ ${inputs[ipv6]} != y ]] || ipv6_listen='listen [::]:80;'
    mkdir -p "$stage/sites-available" "$stage/snippets" || return 1
    cat > "$stage/snippets/xui-cover-limit.conf" <<'EOF'
limit_req zone=xui_cover_ip burst=80 nodelay;
limit_req zone=xui_cover_site burst=200 nodelay;
limit_req_status 429;
limit_req_log_level info;
error_page 429 /__xui_cover_rate_error;
EOF
    [[ $? == 0 ]] || return 1
    cat > "$stage/snippets/xui-cover-error.conf" <<'EOF'
location = /__xui_cover_rate_error {
    internal;
    add_header Cache-Control no-store always;
    try_files /429.html =429;
}
EOF
    [[ $? == 0 ]] || return 1
    cat > "$stage/snippets/xui-cover-static.conf" <<'EOF'
location / {
    include snippets/xui-cover-limit.conf;
    error_page 404 /404.html;
    try_files $uri $uri/ =404;
}
include snippets/xui-cover-error.conf;
EOF
    [[ $? == 0 ]] || return 1
    cat > "$stage/snippets/xui-cover-redirect.conf" <<'EOF'
location / {
    include snippets/xui-cover-limit.conf;
    # try_files runs after preaccess. A return here would skip limit_req.
    try_files "" @xui_cover_redirect;
}
location @xui_cover_redirect { return 301 https://$host$request_uri; }
include snippets/xui-cover-error.conf;
EOF
    [[ $? == 0 ]] || return 1
    cat > "$stage/sites-available/80.conf" <<EOF
# 253-byte DNS key plus 64-bit hash entry/sentinel; nginx aligns to cache lines.
server_names_hash_bucket_size 272;
# \$host is normalized by nginx and validated by the managed vhosts.
limit_req_zone \$host:\$binary_remote_addr zone=xui_cover_ip:10m rate=20r/s;
limit_req_zone \$host zone=xui_cover_site:1m rate=200r/s;
server {
    listen 80;
    ${ipv6_listen}
    server_name ${domain} ${reality_domain};
    server_tokens off;
    if (\$host !~* ^(${domain//./\\.}|${reality_domain//./\\.})\$) { return 404; }
    # The first server_name is the main domain. This also works after Change Domains.
    set \$xui_cover_root /var/www/html/cover-reality;
    if (\$server_name = \$host) { set \$xui_cover_root /var/www/html/cover-panel; }
    root \$xui_cover_root;
    location ^~ /.well-known/acme-challenge/ {
        root /var/www/acme;
        default_type text/plain;
        try_files \$uri =404;
    }
    include snippets/xui-cover-redirect.conf;
}
EOF
    [[ $? == 0 ]] || return 1
}

setup_acme_http() { (
    local stage ipv6=n
    if ipv6_available; then ipv6=y; fi
    local -A params=([domain]="$domain" [reality_domain]="$reality_domain" [ipv6]="$ipv6")
    prepare_acme_webroot || return 1
    stage=$(mktemp -d) || return 1
    trap 'rm -rf -- "$stage"' EXIT
    render_acme_nginx "$stage" params && activate_install_nginx "$stage" acme || return 1
)
}

# 0: reusable lineage, 1: new certificate, 2: unsafe existing lineage.
core_certificate_lineage() {
    local name=$1 live="/etc/letsencrypt/live/$1" renewal="/etc/letsencrypt/renewal/$1.conf"
    if [[ -e "$live" || -e "$renewal" ]]; then
        [[ -d "$live" && -f "$renewal" ]] || {
            msg_err "$(ui_text 'Incomplete certificate lineage: %s. Resolve it before rebuilding.' 'Неполные данные сертификата (lineage): %s. Исправьте их перед переустановкой.' "$name")"; return 2;
        }
        check_certificate_identity "$name" || return 2
    elif compgen -G "$live-*" >/dev/null || compgen -G "${renewal%.conf}-*.conf" >/dev/null; then
        msg_err "$(ui_text 'Ambiguous certificate lineage for %s. Resolve it before rebuilding.' 'Неоднозначный сертификат (lineage) для %s. Исправьте это перед переустановкой.' "$name")"; return 2
    else
        return 1
    fi
}

prepare_install_acme_account() {
    local name new=n status config_home=${XDG_CONFIG_HOME:-~/.config}
    local -a reusable=()
    for name in "$domain" "$reality_domain"; do
        if core_certificate_lineage "$name"; then
            reusable+=("$name")
        else
            status=$?
            (( status == 1 )) || return 1
            new=y
        fi
    done
    if [[ ${INSTALL_VISION:-n} == y ]]; then
        if [[ ${VISION_OWNED_LINEAGE:-} == "$vision_domain" ]]; then reusable+=("$vision_domain")
        else new=y; fi
    fi
    [[ "$new" == y ]] || return 0

    if ! command -v certbot >/dev/null; then
        # An untouched host can let the later package setup supply Certbot.
        [[ -e /etc/letsencrypt/accounts || -e /etc/letsencrypt/cli.ini ||
           -e "$config_home/letsencrypt/cli.ini" ]] || return 0
        if [[ ${INSTALL:-y} != *y* ]] ||
           ! apt_system -o APT::Update::Error-Mode=any update ||
           ! apt_system -y --no-install-recommends install certbot; then
            msg_err "$(ui_text 'Certbot is required to check the existing ACME configuration.' 'Для проверки существующей конфигурации ACME нужен Certbot.')"
            return 1
        fi
    fi

    if ! INSTALL_ACME_ACCOUNT=$(python3 -B - "${reusable[@]}" 2>/dev/null <<'PYACME'
import json
from pathlib import Path
import re
import sys

from certbot._internal import cli
from certbot._internal.plugins.disco import PluginsRegistry
from configobj import ConfigObj, ConfigObjError

reusable = sys.argv[1:]
# Use Certbot's own defaults and ini parsing, including staging/dry-run.
config = cli.prepare_and_parse_args(PluginsRegistry.find_all(), ['certonly', '--non-interactive'])
try:
    candidates = list(Path(config.accounts_dir).iterdir())
except FileNotFoundError:
    candidates = []
# Check record names and layout only. Certbot is responsible for loading the keys.
accounts = sorted(entry.name for entry in candidates if re.fullmatch('[0-9a-f]{32}', entry.name)
                  and all((entry / file).is_file() for file in ('meta.json', 'private_key.json', 'regr.json')))
if config.account is not None:
    if config.account not in accounts:
        sys.exit(1)
    print(config.account)
elif len(accounts) > 1:
    root = Path('/etc/letsencrypt')
    try:
        installed = json.loads(Path('/etc/x-ui/auto-nginx-managed.json').read_text())['domains']
    except (OSError, ValueError, KeyError, TypeError):
        installed = {}
    if isinstance(installed, dict):
        reusable = [installed.get(role) for role in ('panel', 'reality', 'vision')] + reusable
    for name in reusable:
        if not isinstance(name, str) or not re.fullmatch('[a-zA-Z0-9.-]+', name) or name in ('.', '..'):
            continue
        if not (root / 'live' / name / 'fullchain.pem').is_file():
            continue
        try:
            params = ConfigObj(str(root / 'renewal' / (name + '.conf')), file_error=True)['renewalparams']
            if params.get('server') == config.server and params.get('account') in accounts:
                print(params['account'])
                break
        except (OSError, ValueError, KeyError, ConfigObjError):
            continue
    else:
        print(accounts[0])
elif accounts:
    print(accounts[0])
PYACME
    ); then
        msg_err "$(ui_text 'Cannot resolve the ACME account. Check the Certbot server, configured account and account storage before rebuilding.' 'Не удалось определить учётную запись ACME. Проверьте сервер, выбранную запись и хранилище Certbot перед переустановкой.')"
        return 1
    fi
}

issue_install_certificate() {
    local -a args=(certonly --webroot --webroot-path /var/www/acme --cert-name "$1" -d "$1"
                   --non-interactive --agree-tos --register-unsafely-without-email)
    local status=0
    if [[ -n ${INSTALL_ACME_ACCOUNT:-} ]]; then args+=(--account "$INSTALL_ACME_ACCOUNT"); fi
    certbot "${args[@]}" >/dev/null 2>&1 || status=$?
    if (( status )); then
        msg_err "$(ui_text 'ACME issuance failed for %s (exit %s). See /var/log/letsencrypt/letsencrypt.log.' 'Не удалось выпустить сертификат ACME для %s (код %s). См. /var/log/letsencrypt/letsencrypt.log.' "$1" "$status")"
    fi
    return "$status"
}

get_ssl_certs() {
    # Rebuild only our hook after runtime configuration; preserve all lineages.
    rm -f /etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx || return 1
    local d
    for d in "$domain" "$reality_domain"; do
        if core_certificate_lineage "$d"; then
            if ! check_webroot_lineage "$d" 2>/dev/null; then
                certbot reconfigure --cert-name "$d" --webroot --webroot-path /var/www/acme \
                    --pre-hook '' --post-hook '' --non-interactive || return 1
            fi
        else
            [[ $? == 1 ]] && issue_install_certificate "$d" || return 1
        fi
        check_webroot_lineage "$d" || return 1
    done
    mkdir -p "/root/cert/${domain}" || return 1
    chmod 755 /root/cert "/root/cert/${domain}" || return 1
    ln -sf "/etc/letsencrypt/live/${domain}/fullchain.pem" "/root/cert/${domain}/fullchain.pem" || return 1
    ln -sf "/etc/letsencrypt/live/${domain}/privkey.pem" "/root/cert/${domain}/privkey.pem"
}
# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURE NGINX
# ─────────────────────────────────────────────────────────────────────────────
managed_stream_block() {
    local router='include /etc/nginx/stream-enabled/*.conf;' dot='include /etc/nginx/stream-dot.d/*.conf;'
    if [[ $1 == y ]]; then printf 'stream { %s %s }\n' "$router" "$dot"
    else printf 'stream { %s }\n' "$router"; fi
}

render_nginx_main() {
    local source=$1 candidate=$2 tree=$3 stream with_dot
    stream=$(managed_stream_block n)
    with_dot=$(managed_stream_block y)
    cp -p -- "$source" "$candidate" || return 1
    # Follow include expressions from the main file only. Treat inactive
    # backups as ordinary files; the final include graph is tested by nginx.
    python3 - "$candidate" "$tree" "$stream" "$with_dot" <<'PYMAIN'
import glob, pathlib, re, sys
candidate, tree, stream, dot = sys.argv[1:]
main = pathlib.Path(candidate)
seen = set()
def active(path):
    if path in seen:
        return
    seen.add(path)
    text = re.sub(r'(?m)#.*$', '', path.read_text())
    yield text
    for name in re.findall(r'(?:^|(?<=[;{}]))\s*include\s+([^;]+);', text, re.M):
        pattern = pathlib.Path(tree)/name.strip().strip("\"'")
        for file in glob.glob(str(pattern)):
            yield from active(pathlib.Path(file))
text = main.read_text()
effective = '\n'.join(active(main))
if not any(line in effective for line in (stream,dot)):
    text += '\n'+stream+'\n'
if not re.search(r'\bload_module\s+["\x27]?(?:[^; ]*/)?ngx_stream_module\.so["\x27]?\s*;', effective):
    text = 'load_module /usr/lib/nginx/modules/ngx_stream_module.so;\n'+text
if not re.search(r'\bworker_rlimit_nofile\s+', effective):
    text += '\nworker_rlimit_nofile 16384;\n'
main.write_text(re.sub(r'\bworker_connections\s+[^;]+;', 'worker_connections 4096;', text))
PYMAIN
}

render_hysteria_cover() {
    local reality_domain=$1
    cat <<EOF
# Managed by 3x-ui Auto Nginx: Hysteria2 cover
server {
    listen unix:/run/3x-ui-hysteria-cover.sock;
    server_name ${reality_domain};
    server_tokens off;
    absolute_redirect off;
    autoindex off;
    root /var/www/html/cover-reality;
    index index.html;
    if (\$host !~* ^${reality_domain//./\\.}\$) { return 404; }
    location / { error_page 404 /404.html; try_files \$uri \$uri/ =404; }
}
EOF
}

render_core_nginx() {
    local stage=$1 name
    local -n inputs=$2
    for name in domain reality_domain sub_path json_path panel_path panel_port sub_port xhttp_path \
                diag_path diag_token mtr_backend_port ws_port ws_route trojan_port service_name INSTALL_WS_GRPC; do
        local "$name=${inputs[$name]-}"
    done
    local http2_listen='' http2_on='' ipv6_listen=''
    [[ ${inputs[ipv6]} != y ]] || ipv6_listen='listen     [::]:443;'
    if [[ $(printf '%s\n' 1.25.1 "${inputs[nginx_version]}" | sort -V | head -1) == 1.25.1 ]]; then
        http2_on="http2 on;"
    else
        http2_listen=" http2"
    fi
    mkdir -p "$stage/sites-available" "$stage/stream-enabled" "$stage/snippets" || return 1
    # SNI-based stream: reality → 8443, domain → 7443
    cat > "$stage/stream-enabled/stream.conf" <<EOF
# 253-byte DNS key plus 64-bit hash entry/sentinel; nginx aligns to cache lines.
map_hash_bucket_size 272;
map \$ssl_preread_server_name \$sni_name {
    hostnames;
    ${reality_domain}    xray;
    ${domain}            www;
    include /etc/nginx/stream-sni.d/*.conf;
    default              xray;
}

upstream xray {
    server 127.0.0.1:8443 max_fails=0;
    server 127.0.0.1:9443 backup;
}
upstream www  { server 127.0.0.1:7443; }

include /etc/nginx/stream-upstreams.d/*.conf;

server {
    proxy_protocol on;
    set_real_ip_from unix:;
    listen     443;
    ${ipv6_listen}
    proxy_pass \$sni_name;
    ssl_preread on;
}
EOF
    [[ $? -eq 0 ]] || return 1

    # Shared proxy locations for xray inbounds (included by both vhosts)
    cat > "$stage/snippets/includes.conf" <<EOF
    #Subscription — prefix location covers all sub-paths (assets, JS, etc.)
    # Local error_page overrides inherited cover-page redirects; backend 5xx retain their status.
    location /${sub_path}/ {
        access_log off;
        error_log /dev/null crit;
        error_page 404 =404 @subscription_error;
        if (\$hack = 1) { return 404; }
        proxy_redirect off;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_pass https://127.0.0.1:${sub_port};
    }
    location = /${sub_path} {
        access_log off;
        error_log /dev/null crit;
        error_page 404 =404 @subscription_error;
        if (\$hack = 1) { return 404; }
        proxy_redirect off;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_pass https://127.0.0.1:${sub_port};
    }
    # Regex takes priority over prefix: catches subscription IDs (one-level deep)
    # and routes Clash/Mihomo clients to dynamic clash.yaml generator
    location ~ ^/${sub_path}/(?<clash_sub_id>[^/]+)$ {
        access_log off;
        error_log /dev/null crit;
        error_page 404 =404 @subscription_error;
        if (\$hack = 1) { return 404; }
        if (\$serve_clash_yaml = 1) { rewrite ^ /__clash_api?sub_id=\$clash_sub_id last; }
        proxy_redirect off;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_pass https://127.0.0.1:${sub_port};
    }

    #Subscription (json)
    location /${json_path} {
        access_log off;
        error_log /dev/null crit;
        error_page 404 =404 @subscription_error;
        if (\$hack = 1) { return 404; }
        proxy_redirect off;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_pass https://127.0.0.1:${sub_port};
    }
    location /${json_path}/ {
        access_log off;
        error_log /dev/null crit;
        error_page 404 =404 @subscription_error;
        if (\$hack = 1) { return 404; }
        proxy_redirect off;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_pass https://127.0.0.1:${sub_port};
    }

    location @subscription_error {
        access_log off;
        error_log /dev/null crit;
        return 404;
    }

    #XHTTP
    location ^~ /${xhttp_path}/ {
        client_max_body_size  0;
        client_body_timeout   1h;
        grpc_read_timeout     1h;
        grpc_send_timeout     1h;
        grpc_set_header Connection        "";
        grpc_set_header Host              \$host;
        grpc_set_header X-Real-IP         \$remote_addr;
        grpc_set_header X-Forwarded-For   \$remote_addr;
        grpc_pass unix:/dev/shm/uds2023.sock;
    }

$(if [[ ${INSTALL_WS_GRPC:-n} == y ]]; then
    if [[ $service_name == /* ]]; then
        grpc_method=${service_name##*/}
        grpc_route="${service_name%/*}/${grpc_method%%|*}"
    else
        grpc_route="/$service_name/Tun"
    fi
    cat <<WS_GRPC_NGINX
    # Installer-managed WS: exact path, fixed backend port
    location = ${ws_route} {
        if (\$hack = 1) { return 404; }
        client_max_body_size 0;
        client_body_timeout 1d;
        proxy_read_timeout 1d;
        proxy_http_version 1.1;
        proxy_buffering off;
        proxy_request_buffering off;
        proxy_socket_keepalive on;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_pass http://127.0.0.1:${ws_port};
    }

    # Xray custom gRPC serviceName is the full method path (no /Tun suffix)
    location = ${grpc_route} {
        if (\$hack = 1) { return 404; }
        client_max_body_size 0;
        client_body_timeout 1d;
        grpc_read_timeout 1d;
        grpc_socket_keepalive on;
        grpc_set_header Host \$host;
        grpc_pass grpc://127.0.0.1:${trojan_port};
    }
WS_GRPC_NGINX
fi)

    location = /__xui_cover_backend_error {
        # An intercepted proxy error must never enter the public static location.
        internal;
        try_files /404 =404;
    }
    include snippets/xui-cover-static.conf;
EOF
    [[ $? -eq 0 ]] || return 1

    # HTTP-level maps. The clash maps are consumed by the shared includes.conf
    # snippet, which is included by BOTH vhosts, so they live in their own
    # always-loaded file — never inside a single vhost, or the other vhost's
    # include would reference an undefined var ("unknown ... variable").
    cat > "$stage/sites-available/00-maps.conf" <<EOF
# Detect Clash/Mihomo clients by User-Agent
map \$http_user_agent \$is_clash_ua {
    ~*(clash|clashx|clashn|mihomo|stash|surfboard)  1;
    default                                          0;
}
# Serve clash.yaml only when: Clash UA AND no ?provider=1 query param
# (proxy-provider refresh requests add ?provider=1 and must get the real sub)
map "\$is_clash_ua:\$arg_provider:\$http_user_agent:\$http_x_hwid" \$serve_clash_yaml {
    # XKeen UI HTTP providers advertise this version-independent UA pair + HWID.
    "~*^1::ClashMeta/[0-9][0-9A-Za-z.+_-]*;[ ]*mihomo/[0-9][0-9A-Za-z.+_-]*:.+\$" 0;
    ~^1::   1;
    default 0;
}
EOF
    [[ $? -eq 0 ]] || return 1

    # Main domain vhost (TLS termination at 7443, proxy_protocol)
    install -m 0600 /dev/null "$stage/sites-available/${domain}" || return 1
    cat > "$stage/sites-available/${domain}" <<EOF
# Rate limiting zones (http context)
limit_req_zone  \$binary_remote_addr zone=diag_api:10m  rate=6r/m;
limit_req_zone  \$binary_remote_addr zone=diag_page:10m rate=30r/m;
limit_conn_zone \$binary_remote_addr zone=per_ip:10m;

# Diagnostics access: cookie issued by the SSO bridge after panel login
# Exact regex avoids a 40-byte hash entry on CPUs with 32-byte map buckets.
map \$cookie_diag_key \$diag_auth {
    "~*\\A${diag_token}\\z" 1;
    default          0;
}

server {
    server_tokens off;
    server_name ${domain};
    listen 127.0.0.1:7443 ssl${http2_listen} proxy_protocol;
    ${http2_on}
    index index.html index.htm index.php;
    root /var/www/html/cover-panel;
    real_ip_header proxy_protocol;
    set_real_ip_from 127.0.0.1;
    # This vhost listens on 7443 behind the SNI stream (public port 443). Without
    # this, nginx bakes :7443 into redirect Location headers (return/error_page),
    # so browsers get sent to an unreachable port. Keep redirects relative.
    absolute_redirect off;
    # Larger h2 preread window improves single-stream upload throughput
    http2_max_concurrent_streams 256;
    http2_body_preread_size 128k;
    client_body_buffer_size 512k;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!eNULL:!MD5:!DES:!RC4:!ADH:!SSLv3:!EXP:!PSK:!DSS;
    ssl_certificate     /etc/letsencrypt/live/${domain}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/${domain}/privkey.pem;
    if (\$host !~* ^${domain//./\\.}\$) { return 404; }
    if (\$ssl_server_name !~* ^${domain//./\\.}\$) { return 421; }
    if (\$request_uri ~ "(\"|'|\`|~|,|:|;|%|\\$|&&|\?\?|0x00|0X00|\||\\|\{|\}|\[|\]|<|>|\.\.\.|\.\.\/|\/\/\/)") { set \$hack 1; }
    error_page 400 401 402 403 500 501 502 503 504 =404 /__xui_cover_backend_error;
    proxy_intercept_errors on;

    # Local error_page replaces the inherited list. Pass native login (401)
    # and CSRF (403) responses through, still masking backend failures.
    location /${panel_path}/ {
        error_page 400 402 500 501 502 503 504 =404 /__xui_cover_backend_error;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
        proxy_pass https://127.0.0.1:${panel_port};
    }
    location /${panel_path} {
        error_page 400 402 500 501 502 503 504 =404 /__xui_cover_backend_error;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
        proxy_pass https://127.0.0.1:${panel_port};
    }

    # ── Diagnostics SSO bridge ───────────────────────────────────────────────
    # Lives under the panel path so the browser attaches the 3x-ui session
    # cookie (its Path is scoped to the panel base path). Valid panel session
    # → issue the diag cookie and redirect; otherwise → panel login page.
    # NOTE: auth_request runs in the access phase; a plain "return" here would
    # skip it (rewrite phase), hence the try_files → named-location hop.
    location = /${panel_path}/diag {
        auth_request /__diag_auth;
        # Named location (not "=302 /uri") so the deny path emits a real Location
        # header; an internal-redirect error_page returns a 302 with no Location.
        error_page 401 403 = @diag_login;
        try_files /__nonexistent @diag_sso_ok;
    }
    location @diag_login {
        return 302 /${panel_path}/;
    }
    location @diag_sso_ok {
        add_header Set-Cookie "diag_key=${diag_token}; Path=${diag_path}; Secure; HttpOnly; SameSite=Lax; Max-Age=604800";
        return 302 ${diag_path};
    }
    location = /__diag_auth {
        internal;
        proxy_pass https://127.0.0.1:${panel_port}/${panel_path}/panel/;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        # 3x-ui answers AJAX requests with 401 instead of a login redirect
        proxy_set_header X-Requested-With XMLHttpRequest;
        proxy_pass_request_body off;
        proxy_set_header Content-Length "";
        # auth_request emits a raw 500 to the browser if the subrequest returns
        # anything other than 2xx / 401 / 403 (a login 302, or a 502 when the
        # panel's HTTPS cert is missing). Coerce every such status to a 401 deny
        # so the main location redirects to the panel login instead of 500ing.
        # 401/403 must be listed too, else the server-level "error_page 401 =404"
        # hijacks a genuine deny into a 404 (which auth_request then 500s on).
        proxy_intercept_errors on;
        error_page 300 301 302 303 304 305 307 308 400 401 402 403 404 405 500 501 502 503 504 =401 @diag_denied;
    }
    location @diag_denied { return 401; }

    # ── Network diagnostics page ─────────────────────────────────────────────
    # No diag cookie yet → bounce through the SSO bridge, which checks the panel
    # session and mints the cookie, so a bookmarked diag link "just works" once
    # you're logged into the panel. (Only the HTML page redirects; the API/asset
    # sub-locations below stay 404 without the cookie.)
    location ^~ ${diag_path} {
        if (\$diag_auth = 0) { return 302 /${panel_path}/diag; }
        limit_req  zone=diag_page burst=10 nodelay;
        limit_conn per_ip 5;
        alias /var/www/diagnostics/;
        index index.html;
        try_files \$uri \$uri/ /index.html;
        add_header Cache-Control "no-store" always;
        add_header X-Robots-Tag "noindex, nofollow" always;
    }

    # ── Diagnostics MTR API ──────────────────────────────────────────────────
    location ^~ ${diag_path}api/mtr {
        if (\$diag_auth = 0) { return 404; }
        limit_req  zone=diag_api burst=2 nodelay;
        limit_conn per_ip 2;
        proxy_pass         http://127.0.0.1:${mtr_backend_port}/api/mtr;
        proxy_http_version 1.1;
        proxy_set_header   X-Real-IP       \$remote_addr;
        proxy_set_header   X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_read_timeout 120s;
        proxy_send_timeout 120s;
        # Let the backend's JSON error bodies through; the server-level
        # "proxy_intercept_errors on" would otherwise rewrite a 500 into an HTML
        # 404 and break the frontend's response.json() parse.
        proxy_intercept_errors off;
    }

    # ── LibreSpeed upload sink ───────────────────────────────────────────────
    # No limit_req: librespeed fires many short POSTs (parallel streams).
    # proxy_request_buffering off = client sees true network backpressure.
    location ^~ ${diag_path}api/st/up {
        if (\$diag_auth = 0) { return 404; }
        access_log              off;
        limit_conn              per_ip 8;
        proxy_pass              http://127.0.0.1:${mtr_backend_port}/api/st/up;
        proxy_http_version      1.1;
        proxy_set_header        X-Real-IP       \$remote_addr;
        proxy_request_buffering off;
        client_max_body_size    64m;
        proxy_read_timeout      60s;
        proxy_send_timeout      60s;
        add_header              Cache-Control "no-store" always;
    }

    # ── LibreSpeed ping endpoint (answered by nginx, no backend hop) ─────────
    location = ${diag_path}api/st/ping {
        if (\$diag_auth = 0) { return 404; }
        access_log off;
        limit_conn per_ip 8;
        add_header Cache-Control "no-store" always;
        default_type text/plain;
        return 200 "";
    }

    # ── LibreSpeed client IP ─────────────────────────────────────────────────
    location = ${diag_path}api/st/getip {
        if (\$diag_auth = 0) { return 404; }
        proxy_pass          http://127.0.0.1:${mtr_backend_port}/api/st/getip;
        proxy_http_version  1.1;
        proxy_set_header    X-Real-IP \$remote_addr;
        add_header          Cache-Control "no-store" always;
    }

    # ── Download test files ──────────────────────────────────────────────────
    location ^~ ${diag_path}testfiles/ {
        if (\$diag_auth = 0) { return 404; }
        alias      /var/www/diagnostics/testfiles/;
        access_log off;
        add_header Cache-Control "no-store, no-cache, must-revalidate" always;
        add_header Content-Disposition "attachment" always;
    }

    # ── Clash YAML generator — internal, proxied here by rewrite from sub_path ────
    location = /__clash_api {
        internal;
        access_log off;
        error_log /dev/null crit;
        error_page 404 =404 @subscription_error;
        proxy_pass          http://127.0.0.1:${mtr_backend_port}/api/clash\$is_args\$args;
        proxy_http_version  1.1;
        proxy_set_header    X-Real-IP \$remote_addr;
    }

    # Root subscription asset routes belong to the panel domain only.
    location /assets  { proxy_pass https://127.0.0.1:${sub_port}; }
    location /assets/ { proxy_pass https://127.0.0.1:${sub_port}; }

    include /etc/nginx/snippets/x-ui-auto-optional/*.conf;
    include /etc/nginx/snippets/includes.conf;
}
EOF
    [[ $? -eq 0 ]] || return 1

    # REALITY forwards the trusted source via PROXY v1 to this loopback fallback.
    cat > "$stage/sites-available/${reality_domain}" <<EOF
server {
    server_tokens off;
    absolute_redirect off;
    server_name ${reality_domain};
    listen 127.0.0.1:9443 ssl${http2_listen} proxy_protocol;
    real_ip_header proxy_protocol;
    set_real_ip_from 127.0.0.1;
    ${http2_on}
    index index.html index.htm index.php;
    root /var/www/html/cover-reality;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!eNULL:!MD5:!DES:!RC4:!ADH:!SSLv3:!EXP:!PSK:!DSS;
    ssl_certificate     /etc/letsencrypt/live/${reality_domain}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/${reality_domain}/privkey.pem;
    if (\$host !~* ^${reality_domain//./\\.}\$) { return 404; }
    if (\$ssl_server_name !~* ^${reality_domain//./\\.}\$) { return 421; }
    if (\$request_uri ~ "(\"|'|\`|~|,|:|;|%|\\$|&&|\?\?|0x00|0X00|\||\\|\{|\}|\[|\]|<|>|\.\.\.|\.\.\/|\/\/\/)") { set \$hack 1; }
    error_page 400 401 402 403 500 501 502 503 504 =404 /__xui_cover_backend_error;
    proxy_intercept_errors on;

    include /etc/nginx/snippets/includes.conf;
}
EOF
    [[ $? -eq 0 ]] || return 1

    # Static-only local HTTP/3 cover backend; no additional public listener.
    render_hysteria_cover "$reality_domain" > "$stage/sites-available/hysteria-cover.conf" || return 1
}

test_install_nginx() {
    # Bind only in the child. Absolute includes, symlinks and distro modules
    # must resolve exactly as they will for the live service.
    local tree=$1
    shift
    unshare --mount --propagation private -- sh -ec '
        mount --bind "$1" "$2"
        root=$2 dump=$3
        shift 3
        nginx -T -c "$root/nginx.conf" > "$dump" 2>"$dump.error"
        for include do
            grep -Fxq "# configuration file $root/$include:" "$dump" ||
                { printf "nginx: inactive include %s\n" "$include" >&2; exit 1; }
        done
    ' sh "$tree" /etc/nginx "$tree.dump" "$@" || {
        msg_err "$(ui_text 'nginx rejected the prepared configuration or a required include is inactive.' 'nginx отклонил подготовленную конфигурацию или обязательный include не подключён.')"
        return 1
    }
}

activate_install_nginx() {
    local stage=$1 phase=$2 file site live=/etc/nginx before="$1/before" tree="$1/tree" failed=0
    local -a sites changed=(sites-enabled/default) required=()
    cp -a -- "$live" "$before" && cp -a -- "$before" "$tree" || return 1
    mkdir -p "$tree/sites-available" "$tree/sites-enabled" "$tree/snippets" || return 1
    rm -f "$tree/sites-enabled/default" || return 1
    if [[ $phase == acme ]]; then
        sites=(80.conf)
    else
        sites=(00-maps.conf "$domain" "$reality_domain" hysteria-cover.conf)
        changed+=(sites-available/default stream-enabled/stream.conf nginx.conf)
        required=(stream-enabled/stream.conf snippets/includes.conf)
        rm -f "$tree/sites-available/default" || return 1
        install -d -o root -g root -m 0755 "$tree/snippets/x-ui-auto-optional" || return 1
        install -d -o root -g root -m 0755 "$tree/stream-sni.d" "$tree/stream-upstreams.d" "$tree/stream-enabled" || return 1
        cp --remove-destination -- "$stage/stream-enabled/stream.conf" "$tree/stream-enabled/" || return 1
        cp -p --remove-destination -- "$stage/nginx.conf" "$tree/nginx.conf" || return 1
    fi
    for file in "$stage"/snippets/*.conf; do
        cp --remove-destination -- "$file" "$tree/snippets/" || return 1
        changed+=("snippets/${file##*/}")
    done
    for site in "${sites[@]}"; do
        if [[ $site == "$domain" || $site == hysteria-cover.conf ]]; then
            install -m 0600 -- "$stage/sites-available/$site" "$tree/sites-available/$site" || return 1
        else
            cp --remove-destination -- "$stage/sites-available/$site" "$tree/sites-available/$site" || return 1
        fi
        ln -sfT "$live/sites-available/$site" "$tree/sites-enabled/$site" || return 1
        required+=("sites-enabled/$site")
        changed+=("sites-available/$site" "sites-enabled/$site")
    done
    test_install_nginx "$tree" "${required[@]}" || return 1
    mkdir -p "$live/sites-available" "$live/sites-enabled" "$live/snippets" || return 1
    if [[ $phase == core ]]; then
        install -d -o root -g root -m 0755 "$live/snippets/x-ui-auto-optional" "$live/stream-sni.d" \
            "$live/stream-upstreams.d" "$live/stream-enabled" || return 1
    fi
    local -a applied=()
    for file in "${changed[@]}"; do
        applied+=("$file")
        if [[ -e $tree/$file || -L $tree/$file ]]; then
            cp -aT --remove-destination -- "$tree/$file" "$live/$file" || { failed=1; break; }
        else
            rm -f -- "$live/$file" || { failed=1; break; }
        fi
    done
    if (( ! failed )) && { [[ $phase != acme ]] || systemctl enable --now nginx; } &&
       systemctl reload nginx && systemctl is-active --quiet nginx; then return 0; fi
    for file in "${applied[@]}"; do
        if [[ -e $before/$file || -L $before/$file ]]; then
            cp -aT --remove-destination -- "$before/$file" "$live/$file" || msg_err "nginx: cannot restore $live/$file"
        else
            rm -f -- "$live/$file" || msg_err "nginx: cannot remove $live/$file"
        fi
    done
    nginx -t && systemctl reload nginx || msg_err "$(ui_text 'nginx rollback could not be verified.' 'Откат nginx не подтверждён.')"
    return 1
}

configure_nginx() { (
    local stage name
    local -A params=([ipv6]=n)
    for name in domain reality_domain sub_path json_path panel_path panel_port sub_port xhttp_path \
                diag_path diag_token mtr_backend_port ws_port trojan_port INSTALL_WS_GRPC; do
        params[$name]=${!name-}
    done
    params[ws_route]="/${ws_port:-}/$ws_path"
    params[service_name]="/${trojan_port:-}/$trojan_path|$trojan_path-multi"
    if ipv6_available; then params[ipv6]=y; fi
    params[nginx_version]=$(nginx -v 2>&1 | grep -oP '[0-9]+\.[0-9]+\.[0-9]+' || echo 0)
    stage=$(mktemp -d) || return 1
    trap 'rm -rf -- "$stage"' EXIT
    render_core_nginx "$stage" params &&
        render_nginx_main /etc/nginx/nginx.conf "$stage/nginx.conf" /etc/nginx &&
        activate_install_nginx "$stage" core || return 1
)
}

# ─────────────────────────────────────────────────────────────────────────────
# INSTALL PANEL (3x-ui)
# ─────────────────────────────────────────────────────────────────────────────
_arch() {
    case "$(uname -m)" in
        x86_64|x64|amd64)          echo 'amd64'  ;;
        i*86|x86)                  echo '386'    ;;
        armv8*|armv8|arm64|aarch64) echo 'arm64' ;;
        armv7*|armv7|arm)          echo 'armv7'  ;;
        armv6*|armv6)              echo 'armv6'  ;;
        armv5*|armv5)              echo 'armv5'  ;;
        s390x)                     echo 's390x'  ;;
        *) echo "Unsupported CPU architecture!" && exit 1 ;;
    esac
}

_panel_initial_config() { (
    umask 077
    [[ ! -e $XUIDB && ! -L $XUIDB && -n $config_username && -n $config_password && -n $panel_path ]] || return 1
    /usr/local/x-ui/x-ui setting -port "$panel_port" >/dev/null 2>&1 || return 1
    /usr/local/x-ui/x-ui migrate >/dev/null 2>&1 || return 1
    [[ -f $XUIDB && ! -L $XUIDB ]] && chmod 0600 "$XUIDB" || return 1
    # Older releases seed a single user. Newer migrations leave users empty.
    if ! printf '%s\0%s\0%s' "$config_username" "$config_password" "$panel_path" |
        python3 -I -c '
import re, sqlite3, subprocess, sys
user, password, path = sys.stdin.read().split("\0")
db, port = sys.argv[1:]
result = subprocess.run(["htpasswd", "-niB", "-C", "10", "panel"], input=password + "\n",
                        check=True, capture_output=True, text=True)
digest = result.stdout.strip().removeprefix("panel:")
if not re.fullmatch(r"\$2[aby]\$10\$[./0-9A-Za-z]{53}", digest):
    sys.exit(1)
with sqlite3.connect(db) as conn:
    conn.execute("BEGIN IMMEDIATE")
    if conn.execute("SELECT value FROM settings WHERE key=?", ("webPort",)).fetchall() != [(port,)]:
        sys.exit(1)
    count = conn.execute("SELECT count(*) FROM users").fetchone()[0]
    if count == 0:
        conn.execute("INSERT INTO users(username,password) VALUES(?,?)", (user,digest))
    elif count == 1:
        conn.execute("UPDATE users SET username=?, password=?", (user,digest))
    else:
        sys.exit(1)
    settings = {"webListen":"127.0.0.1", "webBasePath":"/"+path+"/"}
    for key, value in settings.items():
        conn.execute("DELETE FROM settings WHERE key=?", (key,))
        conn.execute("INSERT INTO settings(key,value) VALUES(?,?)", (key,value))
    if (conn.execute("SELECT username,password FROM users").fetchall() != [(user,digest)]
            or any(conn.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchall() != [(v,)]
                   for k,v in settings.items())):
        sys.exit(1)
' "$XUIDB" "$panel_port" 2>/dev/null; then
        msg_err "$(ui_text '3X-UI initial settings were not saved correctly.' 'Первоначальные настройки 3X-UI не удалось сохранить корректно.')"
        return 1
    fi
)
}

# Single release baseline for the installer and real integration/Canary tooling.
# Pinned archive integrity is not functional acceptance on every architecture.
verified_panel_release() {
    cat <<'VERIFIED_RELEASE_JSON'
{
  "version": "v3.13.0",
  "xray": "26.12.22",
  "archives": {
    "386": "9091c90766008644cb3d7e8cb1d988a96a2436e1cb90ca5e0b5738f8af8e1537",
    "amd64": "7aa3b6126dc28e72605965e239cdb18fff87d065f555ac634694713b74ce3086",
    "arm64": "0ac5479484ec6256319cf88ffa5e640d941ee243075a4725e465fd17d805d701",
    "armv5": "8251cdacb3180b822b3cab05183069d99b522512ec47ed3b752b76fa330b5296",
    "armv6": "9fafa7d4feb3b886103d724633fbcc95eecc9ceff479aa90904c233939e3823d",
    "armv7": "b4280bdfd85c6e4ce77d30c8479b0e8a606421362a13bcbc30b309558e53009c",
    "s390x": "cec568583fa0048725eae49d99d8e60811442fbedd35154725b08256d57f86e5"
  },
  "integration_architectures": [
    "amd64"
  ]
}
VERIFIED_RELEASE_JSON
}

bootstrap_panel_dependencies() {
    local binary missing=0
    local -a tls=()
    if [[ -d /etc/letsencrypt/live ]] && ! python3 -c 'import cryptography, configobj' 2>/dev/null; then
        tls=(python3-cryptography python3-configobj)
        missing=1
    fi
    for binary in curl python3 tar gzip sha256sum ip ss; do
        command -v "$binary" >/dev/null 2>&1 || missing=1
    done
    [[ -s /etc/ssl/certs/ca-certificates.crt ]] || missing=1
    if (( missing )); then
        apt_system -o APT::Update::Error-Mode=any update || { msg_err "$(ui_text 'APT list refresh failed (exit %s). Package changes are not rolled back.' 'Не удалось обновить списки APT (exit %s). Изменения пакетов не откатываются.' "$?")"; return 1; }
        apt_system -y --no-install-recommends install \
            curl ca-certificates python3 tar gzip iproute2 "${tls[@]}" || return 1
    fi
    for binary in curl python3 tar gzip sha256sum ip ss; do
        command -v "$binary" >/dev/null 2>&1 || { msg_err "Release preflight requires $binary."; return 1; }
    done
    [[ -s /etc/ssl/certs/ca-certificates.crt ]]
}

release_panel_preflight() {
    if [[ "${DNS_PREPARED:-n}" == y && "${DNS_FINALIZED:-n}" != y && "${DNS_ROLLBACK_ATTEMPTED:-n}" != y ]]; then
        rollback_system_dns || msg_err 'Original DNS rollback could not be verified.'
    fi
    if [[ "${DNS_ROLLBACK_RESULT:-}" == failed_unverified ]]; then
        msg_warn "Private stage retained for DNS rollback inspection: $PANEL_STAGE"
        return 1
    fi
    [[ -z "${PANEL_STAGE:-}" ]] || rm -rf -- "$PANEL_STAGE"
}

_validate_panel_archive() {
    python3 - "$1" "$2" <<'PY'
import sys, tarfile
from pathlib import PurePosixPath
with tarfile.open(sys.argv[1], 'r:gz') as archive:
    members = archive.getmembers()
    seen = set()
    for member in members:
        path = PurePosixPath(member.name)
        if (path.is_absolute() or '..' in path.parts or not path.parts or
                path.parts[0] != 'x-ui' or member.name in seen or
                not (member.isfile() or member.isdir())):
            raise ValueError('Unsafe 3X-UI archive member: '+member.name)
        seen.add(member.name)
    for name in ('x-ui/x-ui', 'x-ui/x-ui.sh', 'x-ui/x-ui.service.debian',
                 'x-ui/bin/xray-linux-'+sys.argv[2]):
        entry = archive.getmember(name)
        if not entry.isfile() or entry.size == 0:
            raise ValueError('Missing regular release component: '+name)
PY
}

# Verify official sidecar and the independently pinned baseline/API digest.
_download_panel_archive() {
    local url="$1" archive="$2" checksum="${2}.sha256" pinned="${3:-}" expected actual
    if ! curl -fLsS --retry 3 --connect-timeout 15 --max-time 300 "$url" -o "$archive" ||
       ! curl -fLsS --retry 3 --connect-timeout 15 --max-time 60 "${url}.sha256" -o "$checksum"; then
        rm -f "$archive" "$checksum"
        msg_err "$(ui_text 'Failed to download the 3X-UI release or checksum.' 'Не удалось загрузить релиз 3X-UI или контрольную сумму.')"
        return 1
    fi
    expected=$(python3 - "$checksum" "${url##*/}" <<'PY'
import re, sys
from pathlib import Path
match = re.fullmatch(r'([0-9a-f]{64})\s+\*?'+re.escape(sys.argv[2])+r'\s*',
                     Path(sys.argv[1]).read_text())
if not match:
    raise ValueError('Invalid official release checksum format')
print(match[1])
PY
    ) || { rm -f "$archive" "$checksum"; return 1; }
    actual=$(sha256sum "$archive") || {
        rm -f "$archive" "$checksum"
        return 1
    }
    actual="${actual%% *}"
    rm -f "$checksum"
    if [[ "$expected" != "$actual" || ( -n "$pinned" && "$pinned" != "$actual" ) ]]; then
        rm -f "$archive"
        msg_err "$(ui_text '3X-UI release checksum verification failed.' 'Проверка контрольной суммы релиза 3X-UI не пройдена.')"
        return 1
    fi
}

preflight_panel_release() {
    bootstrap_panel_dependencies || return 1
    pin_project_source || return 1
    PANEL_STAGE=$(mktemp -d /tmp/x-ui-release.XXXXXX) || return 1
    trap release_panel_preflight EXIT
    chmod 700 "$PANEL_STAGE" || return 1
    verified_panel_release > "$PANEL_STAGE/baseline.json" || return 1
    PANEL_ARCH=$(_arch) || return 1
    local baseline pinned asset
    baseline=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$PANEL_STAGE/baseline.json") || return 1
    PANEL_TAG="${PANEL_VERSION:-$baseline}"
    PANEL_TAG="v${PANEL_TAG#v}"
    _validate_panel_version "$PANEL_TAG" || return 1
    asset="x-ui-linux-${PANEL_ARCH}.tar.gz"
    if [[ "$PANEL_TAG" == "$baseline" ]]; then
        pinned=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["archives"][sys.argv[2]])' \
            "$PANEL_STAGE/baseline.json" "$PANEL_ARCH") || return 1
    else
        msg_warn "Explicit 3X-UI $PANEL_TAG selection: not the verified baseline; compatibility and full installer acceptance are not assured."
        curl -fLsS --retry 3 --connect-timeout 15 --max-time 60 \
            "https://api.github.com/repos/MHSanaei/3x-ui/releases/tags/${PANEL_TAG}" \
            -o "$PANEL_STAGE/release.json" || { msg_err "$(ui_text 'Stable 3X-UI release %s is unavailable.' 'Стабильный релиз 3X-UI %s недоступен.' "$PANEL_TAG")"; return 1; }
        pinned=$(python3 - "$PANEL_STAGE/release.json" "$PANEL_TAG" "$asset" <<'PY'
import json, re, sys
release = json.load(open(sys.argv[1]))
if (release.get('tag_name') != sys.argv[2] or release.get('draft') is not False or
        release.get('prerelease') is not False):
    raise ValueError('Not an official stable release')
assets = release['assets']
for name in (sys.argv[3], sys.argv[3]+'.sha256'):
    matches = [asset for asset in assets if asset.get('name') == name]
    if len(matches) != 1:
        raise ValueError('Missing/ambiguous release asset: '+name)
digest = next(asset for asset in assets if asset['name'] == sys.argv[3]).get('digest')
if not isinstance(digest, str) or not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
    raise ValueError('Release asset lacks an official SHA-256 digest')
print(digest[7:])
PY
        ) || { msg_err "$(ui_text 'Unsupported or unverifiable 3X-UI release %s.' 'Релиз 3X-UI %s не поддерживается или не может быть проверен.' "$PANEL_TAG")"; return 1; }
    fi
    PANEL_ARCHIVE="$PANEL_STAGE/$asset"
    _download_panel_archive \
        "https://github.com/MHSanaei/3x-ui/releases/download/${PANEL_TAG}/$asset" \
        "$PANEL_ARCHIVE" "$pinned" || return 1
    _validate_panel_archive "$PANEL_ARCHIVE" "$PANEL_ARCH" || { msg_err "$(ui_text 'Invalid 3X-UI release archive.' 'Некорректный архив релиза 3X-UI.')"; return 1; }
    chmod 400 "$PANEL_ARCHIVE" || return 1
    msg_ok "$(ui_text '3X-UI %s archive verified before deployment cleanup.' 'Архив 3X-UI %s проверен до удаления существующей установки.' "$PANEL_TAG")"
}

prepare_panel_binaries() { (
    local archive=$1 dest=$2
    tar zxvf "$archive" -C "$dest" || return 1

    cd "$dest/x-ui" || return 1
    chmod +x x-ui x-ui.sh || return 1

    local xray_name="xray-linux-$(_arch)"
    case "$(_arch)" in
        armv5|armv6|armv7)
            mv "bin/$xray_name" bin/xray-linux-arm32 || return 1
            xray_name=xray-linux-arm32 ;;
    esac
    chmod +x "bin/$xray_name" || return 1
    [[ -f "bin/$xray_name" && -x "bin/$xray_name" ]] || return 1
)
}

install_panel_cli() {
    install -m 0755 "$1/x-ui.sh" /usr/bin/x-ui
}

install_panel_unit() {
    local destination=${2:-/etc/systemd/system/x-ui.service}
    cp -f "$1/x-ui.service.debian" "$destination" || return 1
    if grep -qx 'NoNewPrivileges=yes' "$destination" &&
       grep -qx 'ProtectSystem=full' "$destination" &&
       grep -qx 'SystemCallArchitectures=native' "$destination"; then
        # Supported OSes have systemd >=239. Complete the upstream hardened
        # policy in the owned unit, preserving any upstream seccomp directives.
        grep -q '^SystemCallErrorNumber=' "$destination" ||
            sed -i '/^\[Service\]$/a SystemCallErrorNumber=EPERM' "$destination" || return 1
        grep -q '^SystemCallFilter=' "$destination" ||
            sed -i '/^\[Service\]$/a SystemCallFilter=@system-service' "$destination" || return 1
    fi
}

install_panel() {
    local tag_version="${PANEL_TAG:?Release preflight is required}" archive="${PANEL_ARCHIVE:?Release preflight is required}"
    [[ -f "$archive" ]] || { msg_err "$(ui_text 'Verified release archive is unavailable.' 'Проверенный архив релиза недоступен.')"; return 1; }
    cd /usr/local/ || return 1
    ui_text 'Installing 3X-UI %s ...\n' 'Установка 3X-UI %s ...\n' "$tag_version"

    prepare_panel_binaries "$archive" /usr/local || return 1
    rm -f "$archive"
    cd /usr/local/x-ui || return 1
    install_panel_cli /usr/local/x-ui || return 1
    _panel_initial_config || return 1
    install_panel_unit /usr/local/x-ui || return 1
    systemctl daemon-reload || return 1

    msg_ok "$(ui_text '3X-UI %s installed.' '3X-UI %s установлен.' "$tag_version")"
}

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURE X-UI DATABASE
# ─────────────────────────────────────────────────────────────────────────────
country_flag() {
    local response flag
    response=$(curl -fsS --connect-timeout 5 --max-time 10 https://ipwho.is/ 2>/dev/null) || response=''
    flag=$(printf '%s' "$response" | python3 -c '
import json, re, sys
flag = "🌐"
try:
    data = json.load(sys.stdin)
    code = data.get("country_code") if data.get("success") is True else None
    if isinstance(code, str) and re.fullmatch(r"[A-Z]{2}", code):
        flag = "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in code)
except Exception:
    pass
sys.stdout.buffer.write(flag.encode("utf-8"))
' 2>/dev/null) || flag='🌐'
    printf '%s' "${flag:-🌐}"
}

configure_xui_db() {
    if [[ ! -f $XUIDB ]]; then
        msg_err "x-ui.db not found — panel may not be installed." && exit 1
    fi

    local output private_key public_key xray_bin
    # install_panel renames armv5/6/7 binaries to xray-linux-arm32
    xray_bin="/usr/local/x-ui/bin/xray-linux-$(_arch)"
    [[ -f "$xray_bin" ]] || xray_bin="/usr/local/x-ui/bin/xray-linux-arm32"
    [[ -x "$xray_bin" ]] || { msg_err "Xray executable unavailable."; return 1; }
    output=$("$xray_bin" x25519) || return 1
    private_key=$(echo "$output" | grep "^PrivateKey:" | awk '{print $2}')
    public_key=$(echo "$output"  | grep "^Password"   | awk '{print $3}')
    emoji_flag=$(country_flag)

    local sub_uri="https://${domain}/${sub_path}/"
    local json_uri="https://${domain}/${json_path}/"

    # Prepare short IDs for REALITY
    local shor
    shor=($(openssl rand -hex 8) $(openssl rand -hex 8) $(openssl rand -hex 8) $(openssl rand -hex 8) \
           $(openssl rand -hex 8) $(openssl rand -hex 8) $(openssl rand -hex 8) $(openssl rand -hex 8))

    sqlite3 $XUIDB <<EOF
DELETE FROM "settings" WHERE "key" IN ("webCertFile","webKeyFile","webListen","subListen","subJsonEnable","subJsonPath","subJsonURI");

INSERT INTO "settings" ("key","value") VALUES ("subPort",             '${sub_port}');
UPDATE "settings" SET "value" = '/${sub_path}/' WHERE "key" = 'subPath';
INSERT INTO "settings" ("key","value") VALUES ("subURI",              '${sub_uri}');
INSERT INTO "settings" ("key","value") VALUES ("subJsonEnable",       'true');
INSERT INTO "settings" ("key","value") VALUES ("subJsonPath",         '/${json_path}/');
INSERT INTO "settings" ("key","value") VALUES ("subJsonURI",          '${json_uri}');
INSERT INTO "settings" ("key","value") VALUES ("subClashEnable",      'false');
INSERT INTO "settings" ("key","value") VALUES ("subEnableRouting",    'false');
INSERT INTO "settings" ("key","value") VALUES ("subEnable",           'true');
INSERT INTO "settings" ("key","value") VALUES ("webListen",           '127.0.0.1');
INSERT INTO "settings" ("key","value") VALUES ("subListen",           '127.0.0.1');
INSERT INTO "settings" ("key","value") VALUES ("webDomain",           '');
INSERT INTO "settings" ("key","value") VALUES ("webCertFile",         '');
INSERT INTO "settings" ("key","value") VALUES ("webKeyFile",          '');
INSERT INTO "settings" ("key","value") VALUES ("sessionMaxAge",       '60');
INSERT INTO "settings" ("key","value") VALUES ("pageSize",            '50');
INSERT INTO "settings" ("key","value") VALUES ("expireDiff",          '0');
INSERT INTO "settings" ("key","value") VALUES ("trafficDiff",         '0');
INSERT INTO "settings" ("key","value") VALUES ("remarkModel",         '-ieo');
INSERT INTO "settings" ("key","value") VALUES ("tgBotEnable",         'false');
INSERT INTO "settings" ("key","value") VALUES ("tgBotToken",          '');
INSERT INTO "settings" ("key","value") VALUES ("tgBotProxy",          '');
INSERT INTO "settings" ("key","value") VALUES ("tgBotAPIServer",      '');
INSERT INTO "settings" ("key","value") VALUES ("tgBotChatId",         '');
INSERT INTO "settings" ("key","value") VALUES ("tgRunTime",           '@daily');
INSERT INTO "settings" ("key","value") VALUES ("tgBotBackup",         'false');
INSERT INTO "settings" ("key","value") VALUES ("tgBotLoginNotify",    'true');
INSERT INTO "settings" ("key","value") VALUES ("tgCpu",               '80');
INSERT INTO "settings" ("key","value") VALUES ("tgLang",              'en-US');
INSERT INTO "settings" ("key","value") VALUES ("timeLocation",        'Europe/Moscow');
INSERT INTO "settings" ("key","value") VALUES ("secretEnable",        'false');
INSERT INTO "settings" ("key","value") VALUES ("subDomain",           '');
INSERT INTO "settings" ("key","value") VALUES ("subCertFile",         '');
INSERT INTO "settings" ("key","value") VALUES ("subKeyFile",          '');
INSERT INTO "settings" ("key","value") VALUES ("subUpdates",          '12');
INSERT INTO "settings" ("key","value") VALUES ("subEncrypt",          'true');
INSERT INTO "settings" ("key","value") VALUES ("subShowInfo",         'true');
INSERT INTO "settings" ("key","value") VALUES ("subJsonFragment",     '');
INSERT INTO "settings" ("key","value") VALUES ("subJsonNoises",       '');
INSERT INTO "settings" ("key","value") VALUES ("subJsonMux",          '');
INSERT INTO "settings" ("key","value") VALUES ("subJsonRules",        '');
INSERT INTO "settings" ("key","value") VALUES ("datepicker",          'gregorian');

EOF
    [[ $? -eq 0 ]] || return 1

    local service_name="/${trojan_port:-}/$trojan_path|$trojan_path-multi"
    printf '%s\0' "$domain" "$reality_domain" "$emoji_flag" "$private_key" "$public_key" \
        "${INSTALL_WS_GRPC:-n}" "${ws_port:-}" "/${ws_port:-}/$ws_path" "${trojan_port:-}" "$service_name" \
        "/$xhttp_path" "/etc/letsencrypt/live/$reality_domain/fullchain.pem" "/etc/letsencrypt/live/$reality_domain/privkey.pem" \
        "${shor[@]}" | python3 -I "$PANEL_STAGE/inbounds.py" "$XUIDB" > "$PANEL_STAGE/core-roles.json" || return 1

    # v3.9.0 updateCert sets BOTH web and subscription TLS settings before first start.
    /usr/local/x-ui/x-ui cert \
        -webCert    "/root/cert/${domain}/fullchain.pem" \
        -webCertKey "/root/cert/${domain}/privkey.pem" || return 1
}

# ─────────────────────────────────────────────────────────────────────────────
# INSTALL FAKE SITE
# ─────────────────────────────────────────────────────────────────────────────
render_clash_template() {
    sed -i -f <(printf 's|\${DOMAIN}|%s|g\ns|\${SUB_PATH}|%s|g\n' "$2" "$3") "$1"
}

install_clash_sub() {
    local clash_dir="/var/www/subpage"
    mkdir -p "${clash_dir}" || return 1
    if cp -- "$PANEL_STAGE/clash.yaml" "${clash_dir}/clash.yaml.tpl"; then
        # Substitute domain and sub_path; leave ${EMAIL} for mtr-backend to fill per-request
        render_clash_template "${clash_dir}/clash.yaml.tpl" "$domain" "$sub_path" || return 1
        chown www-data:www-data "$clash_dir" "$clash_dir/clash.yaml.tpl" || return 1
        chmod 644 "${clash_dir}/clash.yaml.tpl" || return 1
        msg_ok "$(ui_text 'Clash subscription template installed.' 'Шаблон подписки Clash установлен.')"
    else
        msg_err "$(ui_text 'Cannot install the prepared clash.yaml.' 'Не удалось установить подготовленный clash.yaml.')"
        return 1
    fi
}

manage_cover_sites() {
    local action=$1
    shift
    python3 -I "${PANEL_STAGE:?Cover preflight required}/cover-source/managed.py" "$action" "$PANEL_STAGE/cover-prepared" "$@"
}

# Download one immutable project archive, never mix templates from mutable main.
preflight_cover_sites() {
    [[ -n ${PROJECT_SOURCE_SHA:-} && $PROJECT_SOURCE_SHA == "${PROJECT_REF:-}" ]] || pin_project_source || return 1
    local archive="$PANEL_STAGE/cover-source.tar.gz"
    curl -q -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 15 --max-time 120 \
        "https://codeload.github.com/xPROMSx/3x-ui-auto-nginx/tar.gz/$PROJECT_SOURCE_SHA" -o "$archive" || return 1
    local -a modules=()
    local check_agh=n resource
    for resource in /opt/AdGuardHome /etc/systemd/system/AdGuardHome.service \
        /etc/nginx/snippets/x-ui-auto-optional/adguard.conf /etc/nginx/snippets/adguard.conf; do
        if [[ -e $resource || -L $resource ]]; then check_agh=y; break; fi
    done
    if systemctl cat AdGuardHome >/dev/null 2>&1 || systemctl is-active --quiet AdGuardHome 2>/dev/null; then
        check_agh=y
    fi
    [[ ${INSTALL_SECURITY:-n} != y ]] || modules+=(security)
    [[ ${CREATE_CLIENT:-n} != y ]] || modules+=(client)
    [[ ${INSTALL_WARP_RU:-n} != y ]] || modules+=(warp)
    [[ ${INSTALL_XHTTP_CDN:-n} != y ]] || modules+=(xhttp-cdn)
    if [[ ${INSTALL_VISION:-n} == y || -e /etc/nginx/sites-available/vision.conf || -e /etc/nginx/sites-available/vision-acme.conf ]]; then
        modules+=(vision)
    fi
    if [[ ${INSTALL_AWG:-n} == y || ${INSTALL_VISION:-n} == y || ${CREATE_CLIENT:-n} == y ||
          ${INSTALL_WARP_RU:-n} == y || ${INSTALL_XHTTP_CDN:-n} == y ]]; then
        modules+=(amneziawg)
    fi
    local need_agh=${INSTALL_AGH:-n}
    [[ $check_agh == n ]] || need_agh=y
    python3 - "$archive" "$PANEL_STAGE/cover-source" "$PROJECT_SOURCE_SHA" "$need_agh" "${modules[@]}" <<'PYCOVER' || return 1
import ast, pathlib, sys, tarfile
archive, target, sha, agh, *modules = sys.argv[1:]
target = pathlib.Path(target)
base = '3x-ui-auto-nginx-'+sha+'/assets/'
prefix = base+'cover-sites/'
required = {
    'inbounds/managed.py':'inbounds.py', 'backup/x-ui-backup.sh':'x-ui-backup.sh',
    'clash/clash.yaml':'clash.yaml', 'diagnostics/index.html':'index.html',
    'diagnostics/librespeed/speedtest.js':'speedtest.js',
    'diagnostics/librespeed/speedtest_worker.js':'speedtest_worker.js',
    'diagnostics/mtr-backend.py':'mtr-backend.py'}
if agh == 'y': required['adguard/managed.sh'] = 'managed-adguard.sh'
for name in modules: required[name+'/managed.py'] = 'managed-'+name+'.py'
with tarfile.open(archive, 'r:gz') as bundle:
    for name, dest in required.items():
        member = bundle.getmember(base+name)
        if not member.isfile() or not 0 < member.size <= 1024*1024:
            raise ValueError('Invalid project file: '+name)
        data = bundle.extractfile(member).read()
        text = data.decode()
        if dest.endswith('.py'):
            code = ast.parse(text, filename=name)
            if dest in ('mtr-backend.py', 'inbounds.py') and not any(
                    isinstance(node, ast.FunctionDef) and node.name == 'main' for node in code.body):
                raise ValueError('Missing entry point: '+name)
        if dest == 'clash.yaml' and not all(key in text for key in ('${DOMAIN}','${SUB_PATH}','${SUB_ID}','rules:')):
            raise ValueError('Incomplete Clash template')
        if dest == 'index.html' and not all(key in text for key in ('__SERVER_DOMAIN__','__SERVER_IP__','__DIAG_PATH__','</html>')):
            raise ValueError('Incomplete diagnostics page')
        if dest.endswith('.js') and ('LibreSpeed' not in text or not text.rstrip().endswith(('}', '};'))):
            raise ValueError('Incomplete LibreSpeed asset: '+name)
        (target.parent/dest).write_bytes(data)
    selected = [m for m in bundle.getmembers() if m.name.startswith(prefix) and not m.isdir()]
    if not selected or len(selected) > 400 or sum(m.size for m in selected) > 8*1024*1024:
        raise ValueError('Invalid cover source bundle')
    for member in selected:
        relative = pathlib.PurePosixPath(member.name[len(prefix):])
        if not member.isfile() or relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Unsafe cover source archive')
        path = target.joinpath(*relative.parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        with bundle.extractfile(member) as source, path.open('xb') as out: out.write(source.read())
for name in ('managed.py','tools/generate.py','tools/check.py','data/variants.json'):
    if not (target/name).is_file(): raise ValueError('Missing cover source: '+name)
PYCOVER
    local backup="$PANEL_STAGE/x-ui-backup.sh" hook=/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx
    chmod 0755 "$backup" && backup_helper_compatible "$backup" || return 1
    if [[ $need_agh == y ]]; then
        bash -n "$PANEL_STAGE/managed-adguard.sh" || return 1
        [[ $check_agh == n ]] || cleanup_adguard check || return 1
    fi
    if [[ ${INSTALL_AGH:-n} == y ]]; then
            ( . "$PANEL_STAGE/managed-adguard.sh" && agh_release "$(uname -m)" && declare -F agh_health >/dev/null ) || return 1
    fi
    if [[ -e $hook || -L $hook ]]; then
        ( . "$backup" && restored_certificate_domains "$hook" >/dev/null ) || {
            msg_err "$(ui_text 'Unrecognized deploy hook retained at %s.' 'Сохранён неопознанный deploy hook %s.' "$hook")"
            return 1
        }
    fi
    manage_cover_sites check || return 1
    local -a roles=(panel reality)
    [[ ${INSTALL_VISION:-n} != y ]] || roles+=(vision)
    # Full reinstall creates new selections; it does not adopt the previous sites.
    manage_cover_sites prepare --state "$PANEL_STAGE/cover-absent.json" --roles "${roles[@]}"
}

install_fake_site() {
    manage_cover_sites publish --roles panel reality
}

# ─────────────────────────────────────────────────────────────────────────────
# INSTALL NETWORK DIAGNOSTICS PAGE
# ─────────────────────────────────────────────────────────────────────────────
render_diagnostics_page() {
    sed -i -f <(printf 's|__DIAG_PATH__|%s|g\ns|__SERVER_DOMAIN__|%s|g\ns|__SERVER_IP__|%s|g\n' "$2" "$3" "$4") "$1"
}

render_mtr_unit() {
    local backend_script=$1 mtr_backend_port=$2
    cat <<EOF
[Unit]
Description=3x-ui Auto Nginx MTR diagnostics backend
After=network.target

[Service]
Type=simple
User=mtr-backend
Group=mtr-backend
ExecStart=/usr/bin/python3 ${backend_script} --port ${mtr_backend_port}
Restart=on-failure
RestartSec=5s
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_NETLINK
RestrictNamespaces=yes
LockPersonality=yes
MemoryDenyWriteExecute=yes
RestrictRealtime=yes
RestrictSUIDSGID=yes
RemoveIPC=yes
# mtr-packet opens raw ICMP sockets. NoNewPrivileges=yes strips the file
# capability off the mtr binary, so grant CAP_NET_RAW the systemd-native way
# (ambient caps survive NoNewPrivileges). Empty here = mtr fails with
# "Failure to open IPv4 sockets: Permission denied".
AmbientCapabilities=CAP_NET_RAW
CapabilityBoundingSet=CAP_NET_RAW
StandardOutput=journal
StandardError=journal
SyslogIdentifier=mtr-backend

[Install]
WantedBy=multi-user.target
EOF
}

install_diagnostics() {
    local diag_webroot="/var/www/diagnostics"
    local backend_script="/usr/local/lib/3x-ui-pro/mtr-backend.py"

    # Diagnostics HTML page
    mkdir -p "${diag_webroot}" || return 1
    cp -- "$PANEL_STAGE/index.html" "${diag_webroot}/index.html" || return 1
    render_diagnostics_page "$diag_webroot/index.html" "$diag_path" "$domain" "$IP4" || return 1

    # LibreSpeed engine (speed test frontend, LGPL — github.com/librespeed/speedtest)
    cp -- "$PANEL_STAGE"/{speedtest.js,speedtest_worker.js} "$diag_webroot/" || return 1
    chown www-data:www-data "$diag_webroot" "$diag_webroot"/{index.html,speedtest.js,speedtest_worker.js} || return 1
    chmod 0644 "$diag_webroot"/{index.html,speedtest.js,speedtest_worker.js} || return 1
    (
        . "$PANEL_STAGE/x-ui-backup.sh" || exit 1
        create_diagnostics_testfiles "$diag_webroot/testfiles" ||
            msg_warn "$(ui_text 'Speedtest is partially available. Could not create test files in %s.' 'Speedtest доступен не полностью. Не удалось создать тестовые файлы в %s.' "$diag_webroot/testfiles")"
    ) || return 1

    # MTR backend Python script
    mkdir -p "$(dirname "${backend_script}")" || return 1
    cp -- "$PANEL_STAGE/mtr-backend.py" "${backend_script}" || return 1
    chmod 755 "${backend_script}" || return 1

    # Grant mtr raw socket capability (runs as restricted user, no root needed)
    # mtr-packet is the helper that actually opens the raw socket
    command -v setcap &>/dev/null && setcap cap_net_raw+ep "$(command -v mtr)"        2>/dev/null || true
    command -v setcap &>/dev/null && setcap cap_net_raw+ep "$(command -v mtr-packet)" 2>/dev/null || true

    # Dedicated system user for mtr-backend
    id mtr-backend &>/dev/null || \
        useradd --system --no-create-home --shell /usr/sbin/nologin mtr-backend || return 1

    # Systemd service for mtr-backend
    render_mtr_unit "$backend_script" "$mtr_backend_port" > /etc/systemd/system/mtr-backend.service
    [[ $? -eq 0 ]] || return 1

    systemctl daemon-reload || return 1
    systemctl enable mtr-backend || return 1
    systemctl restart mtr-backend || return 1

    msg_ok "$(ui_text 'Network diagnostics installed at https://%s/%s/diag (panel login required)' 'Сетевая диагностика доступна по адресу https://%s/%s/diag (нужен вход в панель)' "$domain" "$panel_path")"
}

# ─────────────────────────────────────────────────────────────────────────────
# SYSTEM TUNING (BBR + kernel params)
# ─────────────────────────────────────────────────────────────────────────────
tune_system() {
    if ( . "$PANEL_STAGE/x-ui-backup.sh" && tune_kernel ); then
        TUNING_RESULT=applied
    else
        TUNING_RESULT=partially_skipped
    fi
}

backup_helper_path_safe() {
    local directory mode
    for directory in / /usr /usr/local /usr/local/bin; do
        if [[ ! -L "$directory" && ! -e "$directory" ]]; then continue; fi
        if [[ -L "$directory" || ! -d "$directory" || $(stat -c %u "$directory") != 0 ]]; then
            msg_err "Unsafe Backup helper directory: $directory; not changed."
            return 1
        fi
        mode=$(stat -c %a "$directory") || return 1
        if (( (8#$mode & 0022) != 0 )); then
            msg_err "Writable Backup helper directory: $directory; not changed."
            return 1
        fi
    done
    local helper=/usr/local/bin/x-ui-backup
    if [[ -L $helper ]]; then
        msg_err "$(ui_text 'Backup helper path is a symlink: %s. Link retained.' 'Путь Backup-helper является ссылкой: %s. Ссылка сохранена.' "$helper")"
        return 1
    fi
    if [[ -e $helper && ( ! -f $helper || $(stat -c '%u:%g:%a' "$helper") != 0:0:755 ) ]]; then
        msg_err "$(ui_text 'Expected a regular root:root 0755 file at %s. File retained.' 'Ожидается обычный файл root:root 0755 по пути %s. Файл сохранён.' "$helper")"
        return 1
    fi
}

install_backup_tool() {
    local temporary
    backup_helper_path_safe || return 1
    mkdir -p /usr/local/bin || return 1
    temporary=$(mktemp /usr/local/bin/.x-ui-backup.XXXXXX) || return 1
    if [[ ${1:-} != optional ]]; then
        cp -- "$PANEL_STAGE/x-ui-backup.sh" "$temporary" || { rm -f "$temporary"; return 1; }
    elif ! curl -q -fsSL --connect-timeout 10 --max-time 45 "${GITHUB_RAW}/assets/backup/x-ui-backup.sh" -o "$temporary"; then
        rm -f "$temporary"
        return 69
    fi
    if ! bash -n "$temporary"; then
        rm -f "$temporary"
        msg_err "$(ui_text 'Downloaded Backup tool failed validation.' 'Загруженная утилита Backup не прошла проверку.')"
        return 1
    fi
    if [[ -f /usr/local/bin/x-ui-backup ]] && cmp -s "$temporary" /usr/local/bin/x-ui-backup; then
        rm -f "$temporary"
        return 0
    fi
    if ! chown root:root "$temporary" || ! chmod 0755 "$temporary" ||
       ! backup_helper_compatible "$temporary" ||
       ! mv -fT "$temporary" /usr/local/bin/x-ui-backup; then
        rm -f "$temporary"
        msg_err "$(ui_text 'Failed to install the backup tool.' 'Не удалось установить утилиту Backup.')"
        return 1
    fi
}

# ─────────────────────────────────────────────────────────────────────────────
# CERTIFICATE RENEWAL
# ─────────────────────────────────────────────────────────────────────────────

check_no_legacy_certbot_cron() {
    command -v crontab >/dev/null || return 0
    local directory
    directory=$(mktemp -d) || return 1
    if ! LC_ALL=C crontab -l > "$directory/current" 2> "$directory/error"; then
        if grep -qi 'no crontab for' "$directory/error"; then rm -rf "$directory"; return 0; fi
        rm -rf "$directory"; return 1
    fi
    if grep -Fxq -- "$LEGACY_CERTBOT_CRON" "$directory/current"; then rm -rf "$directory"; return 1; fi
    rm -rf "$directory"
}

check_certificate_identity() {
    python3 - "$1" <<'PYIDENTITY'
import sys
from pathlib import Path
from cryptography import x509
try:
    domain = sys.argv[1]
    live = Path('/etc/letsencrypt/live') / domain
    cert = x509.load_pem_x509_certificate((live / 'fullchain.pem').read_bytes())
    names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.DNSName)
    if set(names) != {domain}:
        raise ValueError('expected a separate exact-domain certificate')
    import datetime
    from cryptography.hazmat.primitives import serialization
    key = serialization.load_pem_private_key((live / 'privkey.pem').read_bytes(), password=None)
    def public(obj):
        return obj.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    if public(key) != public(cert):
        raise ValueError('privkey.pem does not match fullchain.pem')
    zone = datetime.timezone.utc
    before = getattr(cert, 'not_valid_before_utc', None) or cert.not_valid_before.replace(tzinfo=zone)
    after = getattr(cert, 'not_valid_after_utc', None) or cert.not_valid_after.replace(tzinfo=zone)
    now = datetime.datetime.now(zone)
    if now < before: raise ValueError('certificate is not valid yet')
    if now >= after: raise ValueError('certificate expired')
except (OSError, TypeError, ValueError, x509.ExtensionNotFound) as exc:
    print('[FAIL] '+domain+': сертификат нельзя использовать. Existing certificate identity mismatch: '+str(exc), file=sys.stderr)
    sys.exit(1)
PYIDENTITY
}

check_webroot_lineage() {
    python3 - "$1" "${2:-}" <<'PY'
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
    if sys.argv[2] == 'delete':
        # Certbot also deletes cert, chain and the archive_dir from the renewal file.
        archive = live.parent.parent / 'archive' / domain
        if (cfg.get('archive_dir', str(archive)) != str(archive) or live.resolve() != live or
                archive.parent.resolve() != archive.parent or
                any(cfg.get(name) != str(live / (name + '.pem')) for name in ('cert', 'chain'))):
            raise ValueError('certificate deletion paths are outside the managed lineage')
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

check_acme_http() {
    local domain=$1 reality_domain=$2 token body code failed=0
    token=$(openssl rand -hex 16) || return 1
    printf '%s' "$token" > "/var/www/acme/.well-known/acme-challenge/$token" || { rm -f "/var/www/acme/.well-known/acme-challenge/$token"; return 1; }
    chmod 0644 "/var/www/acme/.well-known/acme-challenge/$token" || { rm -f "/var/www/acme/.well-known/acme-challenge/$token"; return 1; }
    local d
    for d in "$domain" "$reality_domain"; do
        body=$(curl --noproxy '*' -fsS --connect-timeout 5 --max-time 10 -H "Host: $d" \
            "http://127.0.0.1/.well-known/acme-challenge/$token") || failed=1
        [[ "$body" == "$token" ]] || failed=1
        code=$(curl --noproxy '*' -sS --connect-timeout 5 --max-time 10 -o /dev/null -w '%{http_code} %{redirect_url}' \
            -H "Host: $d" http://127.0.0.1/) || failed=1
        [[ "$code" == "301 https://$d/" ]] || failed=1
    done
    rm -f "/var/www/acme/.well-known/acme-challenge/$token" || return 1
    (( ! failed ))
}

check_certificate_renewal() {
    local domain=$1 reality_domain=$2 hook=/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx
    check_webroot_lineage "$domain" && check_webroot_lineage "$reality_domain" || return 1
    [[ -f "$hook" && ! -L "$hook" && -x "$hook" && "$(stat -c '%u:%g:%a' "$hook")" == '0:0:755' ]] || return 1
    bash -n "$hook" || return 1
    # Verify restored/generated hook domains without executing arbitrary hook code.
    python3 - "$hook" "$domain" "$reality_domain" <<'PY'
import shlex, sys
values = {}
for line in open(sys.argv[1]):
    for key in ('PANEL_DOMAIN', 'REALITY_DOMAIN'):
        if line.startswith(key + '='):
            parts = shlex.split(line.strip())
            if len(parts) == 1:
                values[key] = parts[0].split('=', 1)[1]
if [values.get('PANEL_DOMAIN'), values.get('REALITY_DOMAIN')] != sys.argv[2:]:
    sys.exit('Deploy hook domains do not match this installation')
PY
    [[ $? == 0 ]] || return 1
    systemctl is-enabled --quiet certbot.timer && systemctl is-active --quiet certbot.timer || return 1
    check_no_legacy_certbot_cron && nginx -t && check_acme_http "$domain" "$reality_domain"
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

setup_certificate_renewal() {
    local hook=/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx
    remove_legacy_certbot_cron || return 1
    install -d -o root -g root -m 0755 /etc/letsencrypt/renewal-hooks/deploy || return 1
    render_certificate_hook "$domain" "$reality_domain" > "$hook" || return 1
    chown root:root "$hook" && chmod 0755 "$hook" && bash -n "$hook" || return 1
    systemctl enable --now certbot.timer || return 1
    check_certificate_renewal "$domain" "$reality_domain"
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

# Maintenance accepts explicit Disable of the three known local roles. Keep the
# strict function above byte-for-byte: historical certificate hooks embed it.
check_configured_xray_runtime() {
    local attempt failure proc_root=${1:-/proc}
    for attempt in {1..10}; do
        failure=''
        if systemctl is-active --quiet x-ui && failure=$(python3 - "$proc_root" "$XUIDB" <<'PY'
import json, os, pathlib, re, sqlite3, subprocess, sys
class HysteriaError(ValueError):
    pass

try:
    with sqlite3.connect(pathlib.Path(sys.argv[2]).as_uri()+'?mode=ro', uri=True) as db:
        rows = db.execute('SELECT protocol,listen,port,stream_settings,enable,node_id FROM inbounds').fetchall()
        settings = dict(db.execute('SELECT key,value FROM settings'))
    # Native AmneziaWG has no Xray stream and stores an empty string.
    parsed = [(r, json.loads(r[3] or '{}')) for r in rows]
    def role(predicate):
        found = [(r,s) for r,s in parsed if predicate(r,s)]
        if len(found) != 1 or found[0][0][4] not in (0,1) or found[0][0][5] not in (None,0): raise ValueError('Unknown role')
        return found[0]
    real, rs = role(lambda r,s: r[:3] == ('vless','127.0.0.1',8443) and s.get('security') == 'reality')
    if rs.get('realitySettings',{}).get('target') != '127.0.0.1:9443' or rs['realitySettings'].get('xver') not in (0,1): raise ValueError('Unknown target')
    xhttp, xs = role(lambda r,s: r[:3] == ('vless','/dev/shm/uds2023.sock,0666',0) and s.get('network') == 'xhttp' and
                     s.get('security') == 'none' and s.get('xhttpSettings',{}).get('mode') == 'stream-up')
    hy, hs = role(lambda r,s: r[0] == 'hysteria' and r[1] in ('','0.0.0.0') and r[2] == 443 and
                  s.get('network') == 'hysteria')
    if hs.get('security') != 'tls': raise HysteriaError('Managed Hysteria2 requires TLS.')
    panel = re.fullmatch(r'/root/cert/([^/]+)/fullchain.pem', settings.get('webCertFile',''))
    reality = rs.get('realitySettings',{}).get('serverNames',[])
    if not panel or len(reality) != 1: raise ValueError('Unknown domains')
    if hs.get('hysteriaSettings',{}).get('version') != 2: raise ValueError('Unknown Hysteria version')
    masq = hs.get('hysteriaSettings',{}).get('masquerade')
    if masq is None: masq = {}
    if not isinstance(masq, dict): raise HysteriaError('Invalid Hysteria2 masquerade object.')
    cover = masq.get('type','') != ''
    if not cover:
        stream = pathlib.Path('/etc/nginx/stream-enabled/stream.conf')
        blocks = re.findall(r'\bupstream\s+xray\s*\{([^{}]*)\}', stream.read_text()) if stream.exists() else []
        if (any('backup' in block for block in blocks) or
                any(os.path.lexists(path) for path in ('/etc/nginx/sites-available/hysteria-cover.conf',
                                                       '/etc/nginx/sites-enabled/hysteria-cover.conf'))):
            raise HysteriaError('Configured Hysteria2 cover requires proxy mode.')
        name, base = panel[1], '/root/cert/'+panel[1]
    else:
        if masq.get('type') != 'proxy': raise HysteriaError('Configured Hysteria2 cover requires proxy mode.')
        if masq.get('url') != 'unix:/run/3x-ui-hysteria-cover.sock': raise HysteriaError('Unexpected Hysteria2 cover backend.')
        if masq.get('rewriteHost',False) is not False: raise HysteriaError('Hysteria2 cover must preserve Host.')
        name, base = reality[0], '/etc/letsencrypt/live/'+reality[0]
    tls = hs.get('tlsSettings',{}); certs = tls.get('certificates',[])
    if tls.get('serverName') != name or (cover and tls.get('rejectUnknownSni') is not True):
        raise HysteriaError('Unexpected Hysteria2 SNI policy.')
    if len(certs) != 1 or certs[0].get('certificateFile') != base+'/fullchain.pem' or certs[0].get('keyFile') != base+'/privkey.pem':
        raise HysteriaError('Unexpected Hysteria2 certificate paths.')
    network = subprocess.check_output(['ss','-H','-lntup'],text=True)
    unix = subprocess.check_output(['ss','-H','-lxnp'],text=True)
    expected = []
    for enabled, protocol, state, address, listing in (
        (real[4],'tcp','LISTEN','127.0.0.1:8443',network),
        (hy[4],'udp','UNCONN',None,network),
        (xhttp[4],'u_str','LISTEN','/dev/shm/uds2023.sock',unix),
    ):
        if not enabled: continue
        owners = set()
        for line in listing.splitlines():
            fields = line.split()
            if len(fields) < 6 or fields[:2] != [protocol,state]: continue
            if (address is not None and fields[4] != address) or (address is None and fields[4] not in ('*:443','0.0.0.0:443','[::]:443',':::443')): continue
            owners.update(int(pid) for pid in re.findall(r'pid=(\d+)',line))
        expected.append(owners)
    proc = pathlib.Path(sys.argv[1]); managed = pathlib.Path('/usr/local/x-ui/bin').resolve()
    candidates = set.intersection(*expected) if expected else {int(p.name) for p in proc.iterdir() if p.name.isdigit()}
    for pid in candidates:
        try:
            executable = pathlib.Path(os.readlink(proc/str(pid)/'exe'))
            if executable.parent == managed and re.fullmatch(r'xray-linux-[A-Za-z0-9_-]+',executable.name) and executable.is_file(): sys.exit(0)
        except OSError: pass
except HysteriaError as exc:
    print(exc)
except (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error, subprocess.CalledProcessError):
    pass
sys.exit(1)
PY
        )
        then return 0; fi
        sleep 0.5
    done
    printf '[FAIL] %s\n' "${failure:-Configured local transport roles/listeners or Xray ownership are invalid.}" >&2
    return 1
}

# Fresh only. Hit the public stream locally, with normal SNI, Host and CA
# verification. Type=simple can be active before the first HTTPS response.
check_fresh_https() {
    local role=$1 host=$domain path=/ response="$PANEL_STAGE/https-body" status
    case "$role" in
        login)
            path=$(sqlite3 -readonly "$XUIDB" "SELECT value FROM settings WHERE key='webBasePath';") || return 1
            [[ "$path" == "/$panel_path/" ]] || return 1 ;;
        reality) host=$reality_domain ;;
        vision) host=$vision_domain ;;
    esac
    status=$(printf 'url = "https://%s%s"\n' "$host" "$path" |
        curl -q -fs --noproxy '*' --resolve "$host:443:127.0.0.1" --connect-timeout 2 --max-time 3 \
            --retry 2 --retry-delay 1 --retry-max-time 5 --retry-all-errors \
            -o "$response" -w '%{http_code} %{content_type}' --config -) || return 1
    [[ $status == '200 text/html'* && -s "$response" ]] || return 1
    if [[ $role == login ]]; then
        # The panel embeds its configured base URL in the login application.
        grep -Fq -f <(printf '%s\n' "$path") "$response"
    else
        cmp -s "$response" "$PANEL_STAGE/cover-prepared/cover-$role/index.html"
    fi
}

check_installation() {
    local service
    [[ "$(sqlite3 "$XUIDB" "SELECT value FROM settings WHERE key='webListen';")" == 127.0.0.1 ]] || {
        msg_err "Panel backend must bind only to 127.0.0.1."; return 1
    }
    for service in x-ui nginx mtr-backend; do
        systemctl is-active --quiet "$service" || { msg_err "$service is not active."; return 1; }
    done
    check_certificate_renewal "$domain" "$reality_domain" || return 1
    case "${1:-fresh}" in
        fresh) check_xray_runtime ;;
        maintenance) check_configured_xray_runtime ;;
        *) return 1 ;;
    esac
}

# ─────────────────────────────────────────────────────────────────────────────
# FIREWALL
# ─────────────────────────────────────────────────────────────────────────────
setup_firewall() {
    local rules
    # UFW treats a change of comment or action as an update of the same rule.
    if [[ ${1:-} == adguard-dot ]]; then
        [[ ${INSTALL_AGH_DOT:-n} == y ]] || return 0
        rules=$(LC_ALL=C ufw show added) || return 1
        if grep -Eq '^ufw (allow|deny|limit|reject)( log(-all)?)? (853(/tcp)?|proto tcp from any to any port 853)( |$)' <<< "$rules"; then
            AGH_DOT_POLICY=existing
            msg_warn "$(ui_text 'Existing UFW policy for 853/tcp retained. Check public DoT access.' 'Сохранена политика UFW для 853/tcp. Проверьте доступ к DoT извне.')"
            return 0
        fi
        ufw allow 853/tcp comment 3x-ui-auto-nginx
        return
    fi
    local status port socket_state socket_listen='' ssh_config='' detected
    local -a ssh_ports=()
    status=$(LC_ALL=C ufw status) || return 1
    case "$status" in
        "Status: active"*|"Status: inactive"*) ;;
        *) msg_err "Cannot determine UFW status." >&2; return 1 ;;
    esac
    rules=$(LC_ALL=C ufw show added) || return 1
    for port in 80/tcp 443/tcp 443/udp; do
        if grep -Eq "^ufw (allow|deny|limit|reject)( log(-all)?)? $port( |$)" <<< "$rules"; then continue; fi
        ufw allow "$port" || return 1
    done
    [[ "$status" == "Status: active"* ]] && return 0

    socket_state=$(systemctl is-active ssh.socket 2>/dev/null) || :
    case "$socket_state" in
        active) socket_listen=$(systemctl show ssh.socket -p Listen --value 2>/dev/null) || socket_listen='' ;;
        inactive|failed) ssh_config=$(sshd -T 2>/dev/null) || ssh_config='' ;;
        *) echo 'WARNING: Cannot determine ssh.socket state; UFW was not enabled automatically.' >&2; return 0 ;;
    esac
    detected=$(python3 - "${SSH_CONNECTION:-}" "$socket_state" "$socket_listen" "$ssh_config" <<'PYSSH'
import ipaddress, re, sys
connection, state, listen, effective = sys.argv[1:]
def port(value):
    if not re.fullmatch(r'[0-9]{1,5}', value) or not 1 <= int(value) <= 65535:
        raise ValueError('Invalid SSH port')
    return int(value)
ports = set()
try:
    fields = connection.split()
    if len(fields) == 4:
        ipaddress.ip_address(fields[0]); ipaddress.ip_address(fields[2]); port(fields[1])
        ports.add(port(fields[3]))
except ValueError:
    pass
try:
    if state == 'active':
        endpoints = re.findall(r'(\S+)\s+\(Stream\)', listen)
        if not endpoints or re.sub(r'\S+\s+\(Stream\)', '', listen).strip():
            raise ValueError('Unrecognized ssh.socket Listen')
        for endpoint in endpoints:
            match = re.fullmatch(r'\[([^\]]+)\]:([0-9]+)|([^:\s]+):([0-9]+)|([0-9]+)', endpoint)
            if not match: raise ValueError('Unrecognized SSH endpoint')
            if match[1]:
                if ipaddress.ip_address(match[1]).version != 6: raise ValueError('Invalid IPv6 endpoint')
            elif match[3] and match[3] != '*':
                if ipaddress.ip_address(match[3]).version != 4: raise ValueError('Invalid IPv4 endpoint')
            ports.add(port(match[2] or match[4] or match[5]))
    else:
        for value in re.findall(r'^port (\S+)$', effective, re.M):
            try: ports.add(port(value))
            except ValueError: pass
    if not ports: raise ValueError('No confirmed SSH port')
except ValueError:
    sys.exit(1)
print('\n'.join(map(str, sorted(ports))))
PYSSH
    ) || {
        echo 'WARNING: SSH port could not be detected reliably (including active ssh.socket). Application rules were added, but UFW was not enabled automatically.' >&2
        return 0
    }
    mapfile -t ssh_ports <<< "$detected"
    for port in "${ssh_ports[@]}"; do
        if grep -Eq "^ufw (deny|reject|limit)( log(-all)?)? $port/tcp( |$)" <<< "$rules"; then
            msg_err "$(ui_text 'Existing SSH restriction for %s/tcp. UFW left inactive.' 'Ограничение SSH на %s/tcp. UFW оставлен выключенным.' "$port")"
            return 1
        fi
        grep -Eq "^ufw allow( log(-all)?)? $port/tcp( |$)" <<< "$rules" || ufw allow "$port/tcp" || return 1
    done
    ufw --force enable || return 1
}

# ─────────────────────────────────────────────────────────────────────────────
# SHOW RESULTS
# ─────────────────────────────────────────────────────────────────────────────
select_amneziawg() {
    INSTALL_AWG=n
    local answer
    while true; do
        ui_install_question '[y/N]:' "$(ui_text 'Set up an additional AmneziaWG connection?' 'Настроить дополнительное подключение AmneziaWG?')"
        IFS= read -r answer || return 0
        case "$answer" in
            ''|n|N) return 0 ;;
            y|Y) INSTALL_AWG=y; return 0 ;;
            *) ui_text 'Please enter y or n.\n' 'Введите y или n.\n' ;;
        esac
    done
}

select_xhttp_cdn() {
    INSTALL_XHTTP_CDN=n
    local answer
    while true; do
        ui_install_question '[y/N]:' "$(ui_text 'Add an additional CDN-compatible XHTTP connection?' 'Добавить дополнительное подключение XHTTP, совместимое с CDN?')"
        IFS= read -r answer || return 0
        case "$answer" in
            ''|n|N) return 0 ;;
            y|Y) INSTALL_XHTTP_CDN=y; return 0 ;;
            *) ui_text 'Please enter y or n.\n' 'Введите y или n.\n' ;;
        esac
    done
}

select_warp_ru() {
    INSTALL_WARP_RU=n
    WARP_RESULT=not_requested
    local answer baseline
    # Questions precede the Python bootstrap and creation of PANEL_STAGE.
    baseline=$(verified_panel_release | sed -n 's/^[[:space:]]*"version":[[:space:]]*"\([^"]*\)".*/\1/p')
    if [[ -n ${PANEL_VERSION:-} && "v${PANEL_VERSION#v}" != "$baseline" ]]; then
        ui_wrap '38;5;208' "$(ui_text 'Cloudflare WARP: skipped; this step is available only with the verified 3X-UI version.\n' 'Cloudflare WARP: шаг пропущен, он доступен только с проверенной версией 3X-UI.\n')" 76
        return 0
    fi
    while true; do
        ui_install_question "$(ui_text '[y/N]:' '[Y/n]:')" "$(ui_text 'Route Russian websites through Cloudflare WARP to hide your VPS IP?' 'Скрыть IP вашего VPS от российских сайтов через Cloudflare WARP?')" \
            '38;5;208' "$(ui_text '  Russian websites will see a Cloudflare IP instead of your VPS IP. This is not a Russian IP: some sites may be slower or may not open. It only affects traffic that goes through the VPS; if your app opens Russian sites directly, it will not help. The installer registers a device with Cloudflare and accepts their terms of service. If this fails, installation continues without it and the final report says so.' '  Российские сайты будут видеть IP Cloudflare, а не IP вашего VPS. Это не российский IP: часть сайтов может открываться медленнее или не открываться. Работает только для трафика, который идёт через VPS: если приложение само открывает российские сайты напрямую, это не поможет. Установщик зарегистрирует устройство в Cloudflare и примет их условия использования. Если не получится, установка продолжится без этого, об этом будет написано в итоговом отчёте.')"
        IFS= read -r answer || return 0
        case "$answer" in
            '') [[ ${UI_LANG:-en} != ru ]] || INSTALL_WARP_RU=y; return 0 ;;
            n|N) return 0 ;;
            y|Y) INSTALL_WARP_RU=y; return 0 ;;
            *) ui_text 'Please enter y or n.\n' 'Введите y или n.\n' ;;
        esac
    done
}

install_warp_ru() {
    [[ ${INSTALL_WARP_RU:-n} == y ]] || return 0
    WARP_RESULT=failed
    check_xray_runtime || return 1
    local transaction output status=0 rollback_ok=n
    transaction=$(mktemp -d "${PANEL_STAGE:?Release preflight is required}/warp.XXXXXX") || return 1
    WARP_RESULT=failed_unverified
    output=$(printf '%s\0%s' "$config_username" "$config_password" | python3 "$PANEL_STAGE/managed-warp.py" \
        apply "$AWG_HELPER" "$domain" "$panel_path" "$transaction") || status=$?
    case "$output" in
        failed|conflict) if [[ ! -e "$transaction/save-attempted" ]]; then WARP_RESULT=$output; fi ;;
    esac
    if [[ $status == 0 && "$output" == applied_pending_health ]]; then
        if check_xray_runtime; then WARP_RESULT=configured
        else output=failed_needs_rollback; fi
    fi
    if [[ "$WARP_RESULT" != configured && ( "$output" == failed_needs_rollback || -e "$transaction/save-attempted" ) ]]; then
        WARP_RESULT=failed_unverified
        status=0
        output=$(printf '%s\0%s' "$config_username" "$config_password" | python3 "$PANEL_STAGE/managed-warp.py" \
            rollback "$AWG_HELPER" "$domain" "$panel_path" "$transaction") || status=$?
        [[ $status != 0 || "$output" != restored_pending_health ]] || rollback_ok=y
        if check_installation && [[ "$rollback_ok" == y ]]; then WARP_RESULT=failed_rolled_back; fi
    fi
    if [[ $WARP_RESULT == failed_unverified && -f $transaction/original.json && -f $transaction/save-attempted ]]; then
        local saved
        saved=$(mktemp -d /var/lib/xui-warp.XXXXXXXX) &&
            install -m 0600 "$transaction/original.json" "$transaction/save-attempted" "$saved/" || return 1
        msg_warn "$(ui_text 'Unverified WARP rollback. Original settings retained at %s.' 'Откат WARP не подтверждён. Исходные настройки сохранены в %s.' "$saved")"
    fi
    rm -rf -- "$transaction" || return 1
    [[ "$WARP_RESULT" == configured ]]
}

preflight_xhttp_cdn() {
    XHTTP_CDN_PREVIOUS_SHA=''
    if [[ -e /etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf || -L /etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf ]]; then
        XHTTP_CDN_PREVIOUS_SHA=$(python3 - <<'PYCDNOWNER'
import hashlib, json, pathlib, re, sqlite3, stat
root=pathlib.Path('/etc/x-ui')
dbpath=root/'x-ui.db';marker=root/'auto-nginx-managed.json'
route=pathlib.Path('/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf')
for directory in (root, root.parent, route.parent, route.parent.parent, route.parent.parent.parent):
    info=directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=0 or info.st_mode&0o022:
        raise ValueError('Unknown XHTTP CDN directory ownership')
for path in (dbpath,marker,route):
    info=path.lstat()
    mask=0o022 if path==dbpath else 0o077
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=0 or info.st_nlink!=1 or info.st_mode&mask:
        raise ValueError('Unknown XHTTP CDN ownership')
    if path!=dbpath and stat.S_IMODE(info.st_mode)!=0o600:
        raise ValueError('Unknown XHTTP CDN file mode')
state=json.loads(marker.read_text());cdn=state['xhttp_cdn'];iid=state['inbound_roles']['xhttp_cdn']
if (state.get('format')!=1 or state.get('layout')!='nginx-stream-v1' or
        not re.fullmatch(r'source@[0-9a-f]{40}',state.get('installed_by','')) or
        not re.fullmatch(r'[0-9a-f]{40}',state.get('source_ref','')) or
        type(cdn.get('port')) is not int or not 1024<=cdn['port']<=65535 or
        not re.fullmatch(r'/[A-Za-z0-9]{10,64}/cookie',cdn.get('path',''))):
    raise ValueError('Unknown XHTTP CDN manifest')
data=route.read_bytes();text=data.decode()
if (text!=cdn['snippet'] or not text.startswith('# Managed by 3x-ui Auto Nginx: XHTTP CDN\n') or
        re.findall(r'proxy_pass http://127\.0\.0\.1:([0-9]+);',text)!=[str(cdn['port'])]):
    raise ValueError('Unknown XHTTP CDN route')
with sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True) as db:
    rows=db.execute('SELECT protocol,listen,port,stream_settings,node_id FROM inbounds WHERE id=?',(iid,)).fetchall()
if len(rows)!=1:raise ValueError('Unknown XHTTP CDN inbound')
protocol,listen,port,value,node=rows[0];stream=json.loads(value)
if ((protocol,listen,port)!=('vless','127.0.0.1',cdn['port']) or node not in (None,0) or
        stream.get('network')!='xhttp' or stream.get('security')!='none' or
        stream.get('xhttpSettings',{}).get('mode')!='packet-up' or stream['xhttpSettings'].get('path')!=cdn['path']):
    raise ValueError('Unknown XHTTP CDN topology')
print(hashlib.sha256(data).hexdigest())
PYCDNOWNER
        ) || {
            msg_err "$(ui_text 'Existing XHTTP CDN route ownership could not be verified; stopped before cleanup.' 'Не удалось подтвердить принадлежность существующего маршрута XHTTP CDN; остановка до удаления данных.')"; return 1;
        }
    fi
    [[ ${INSTALL_XHTTP_CDN:-n} == y ]] || return 0
    [[ -n ${PANEL_TAG:-} && $PANEL_TAG == "$(verified_panel_release | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])')" ]] || {
        msg_err "$(ui_text 'XHTTP CDN requires the verified 3X-UI baseline; select N with other versions.' 'Для XHTTP CDN нужна проверенная базовая версия 3X-UI; с другими версиями выберите N.')"; return 1;
    }
    make_port xhttp_cdn_port || return 1
    local prefix
    while true; do
        prefix=$(gen_random_string 16) || return 1
        [[ /$prefix != "/${xhttp_path:-}" ]] && break
    done
    xhttp_cdn_path=/$prefix/cookie
    AWG_HELPER="$PANEL_STAGE/managed-amneziawg.py"
    [[ -s $AWG_HELPER && -s $PANEL_STAGE/managed-xhttp-cdn.py ]]
}

install_xhttp_cdn() {
    [[ ${INSTALL_XHTTP_CDN:-n} == y ]] || return 0
    XHTTP_CDN_RESULT=failed_unverified
    local output status=0
    output=$(printf '%s\0%s' "$config_username" "$config_password" | python3 "$PANEL_STAGE/managed-xhttp-cdn.py" "$AWG_HELPER" \
        "$domain" "$panel_path" "$xhttp_cdn_port" "$xhttp_cdn_path" "$emoji_flag") || status=$?
    case "$output" in
        configured) if (( status == 0 )); then XHTTP_CDN_RESULT=configured; fi ;;
        failed_unchanged|failed_rolled_back) XHTTP_CDN_RESULT=$output ;;
    esac
    [[ $status == 0 && $XHTTP_CDN_RESULT == configured ]]
}

awg_port_available() {
    python3 - <<'PYPORT'
import errno, socket, sys
for family, address in ((socket.AF_INET,'0.0.0.0'), (socket.AF_INET6,'::')):
    try:
        with socket.socket(family, socket.SOCK_DGRAM) as listener:
            if family == socket.AF_INET6: listener.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            listener.bind((address,8443))
    except OSError as error:
        if family == socket.AF_INET6 and error.errno in (errno.EAFNOSUPPORT, errno.EADDRNOTAVAIL): continue
        sys.exit(1 if error.errno == errno.EADDRINUSE else 2)
PYPORT
}

has_managed_awg_inbound() {
    local manifest="${1%/*}/auto-nginx-managed.json"
    [[ -f "$manifest" && ! -L "$manifest" && $(stat -c '%u:%g:%a' "$manifest") == '0:0:600' ]] || return 1
    python3 - "$manifest" "$1" <<'PYAWG'
import json, sqlite3, sys
from pathlib import Path
try:
    manifest, database = map(Path, sys.argv[1:])
    state = json.loads(manifest.read_text())
    if (state['format'] != 1 or state['layout'] != 'nginx-stream-v1' or
            state['features']['amneziawg'] is not True):
        sys.exit(1)
    inbound_id = state['inbound_roles']['amneziawg']
    if type(inbound_id) is not int:
        sys.exit(1)
    with sqlite3.connect(database.as_uri()+'?mode=ro', uri=True, timeout=3) as db:
        inbound = db.execute('SELECT protocol, listen, port, tag FROM inbounds WHERE id=?', (inbound_id,)).fetchone()
    sys.exit(inbound != ('amneziawg', '0.0.0.0', 8443, 'inbound-8443-udp'))
except (OSError, ValueError, TypeError, KeyError, sqlite3.Error):
    sys.exit(1)
PYAWG
}

check_awg_reinstall_owner() {
    systemctl is-active --quiet x-ui || return 1
    python3 - "${XUIDB:-/etc/x-ui/x-ui.db}" <<'PYOWNER'
import os, pathlib, re, sqlite3, subprocess, sys
try:
    unit = pathlib.Path('/etc/systemd/system/x-ui.service')
    if not unit.is_file() or unit.is_symlink(): sys.exit(1)
    with sqlite3.connect(pathlib.Path(sys.argv[1]).as_uri()+'?mode=ro', uri=True) as db:
        rows = db.execute("SELECT protocol,listen,port,tag,enable FROM inbounds WHERE protocol='amneziawg' OR tag='inbound-8443-udp'").fetchall()
    if rows != [('amneziawg','0.0.0.0',8443,'inbound-8443-udp',1)]: sys.exit(1)
    main = int(subprocess.check_output(['systemctl','show','x-ui','-p','MainPID','--value'], text=True).strip())
    if main <= 1 or os.readlink(f'/proc/{main}/exe') != '/usr/local/x-ui/x-ui': sys.exit(1)
    listing = subprocess.check_output(['ss','-H','-lntup'], text=True)
    owners = set()
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) < 6 or fields[:2] != ['udp','UNCONN'] or fields[4].rsplit(':',1)[-1] != '8443': continue
        pids = set(map(int, re.findall(r'pid=(\d+)',line)))
        if fields[4] not in ('*:8443','0.0.0.0:8443','[::]:8443',':::8443') or len(pids) != 1: sys.exit(1)
        owners.update(pids)
    if len(owners) != 1: sys.exit(1)
    pid = owners.pop()
    # Official 3X-UI v3.9.0 embeds AWG in the panel process. A managed
    # Xray child is also accepted; neither case admits a foreign owner.
    if pid == main: sys.exit(0)
    executable = pathlib.Path(os.readlink(f'/proc/{pid}/exe'))
    parent = int(pathlib.Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()[1])
    if (parent != main or executable.parent != pathlib.Path('/usr/local/x-ui/bin')
            or not re.fullmatch(r'xray-linux-[A-Za-z0-9_-]+',executable.name) or not executable.is_file()): sys.exit(1)
except (OSError, ValueError, sqlite3.Error, subprocess.CalledProcessError):
    sys.exit(1)
PYOWNER
}

prepare_awg_reinstall() {
    # A confirmed full rebuild removes only the exact previously owned route.
    # Preserve an unknown or independently modified optional snippet.
    local cdn_route=/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf
    if [[ -e $cdn_route || -L $cdn_route ]]; then
        [[ -f $cdn_route && ! -L $cdn_route && $(stat -c '%u:%a:%h' "$cdn_route") == 0:600:1 &&
           -n ${XHTTP_CDN_PREVIOUS_SHA:-} && $(sha256sum "$cdn_route" | cut -d ' ' -f1) == "$XHTTP_CDN_PREVIOUS_SHA" ]] || {
            msg_err 'XHTTP CDN route ownership changed; rebuild stopped before cleanup.'; return 1;
        }
    fi
    local state
    if [[ ${AWG_REINSTALL:-n} == y ]]; then
        check_awg_reinstall_owner || { msg_err 'AWG ownership changed before cleanup; existing deployment preserved.'; return 1; }
    fi
    state=$(systemctl is-active x-ui) || :
    case $state in
        inactive|failed) ;;
        active)
            if ! systemctl stop x-ui; then
                systemctl is-active --quiet x-ui || systemctl start x-ui || msg_warn 'Previous x-ui restart failed.'
                msg_err "$(ui_text 'Cannot stop x-ui before cleanup.' 'Не удалось остановить x-ui перед очисткой.')"
                return 1
            fi
            state=$(systemctl is-active x-ui) || :
            if [[ $state != inactive && $state != failed ]]; then
                systemctl is-active --quiet x-ui || systemctl start x-ui || msg_warn 'Previous x-ui restart failed.'
                msg_err "$(ui_text 'Cannot confirm x-ui stopped. State %s.' 'Остановка x-ui не подтверждена. Состояние %s.' "${state:-unknown}")"
                return 1
            fi
            previous_xui_stopped=y ;;
        *) msg_err "$(ui_text 'Unknown x-ui state before cleanup.' 'Не удалось определить состояние x-ui до очистки.')"; return 1 ;;
    esac
    if [[ ${AWG_REINSTALL:-n} == y ]] && ! awg_port_available; then
        [[ ${previous_xui_stopped:-n} != y ]] || systemctl start x-ui || msg_warn 'Previous 3X-UI restart failed; inspect services. Configuration retained.'
        msg_err 'UDP/8443 did not become available after stopping owned 3X-UI/Xray; reinstall stopped before cleanup.'
        return 1
    fi
}

preflight_amneziawg() {
    AWG_REINSTALL=n
    [[ "${INSTALL_AWG:-n}" == y ]] || return 0
    [[ "${PANEL_TAG:-}" == v3.9.0 || "${PANEL_TAG:-}" == v3.10.0 || "${PANEL_TAG:-}" == v3.10.2 ||
       ( -n "${PANEL_TAG:-}" && "$PANEL_TAG" == "$(verified_panel_release | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])')" ) ]] || {
        msg_err "$(ui_text 'AmneziaWG 3.1 requires the verified baseline or historical 3X-UI v3.9.0/v3.10.0/v3.10.2.' 'Для AmneziaWG 3.1 нужна проверенная базовая версия или 3X-UI v3.9.0/v3.10.0/v3.10.2.')"; return 1;
    }
    local port_result=0
    awg_port_available || port_result=$?
    if (( port_result != 0 )); then
        (( port_result == 1 )) && check_awg_reinstall_owner || {
            msg_err 'UDP/8443 is unavailable and a unique owned AWG listener could not be confirmed; existing deployment preserved.'
            return 1
        }
        AWG_REINSTALL=y
    fi
    AWG_HELPER="${PANEL_STAGE:?Release preflight is required}/managed-amneziawg.py"
    [[ -s $AWG_HELPER ]]
}

install_amneziawg() {
    [[ "${INSTALL_AWG:-n}" == y ]] || return 0
    AWG_RESULT=failed_unverified
    local output
    if ! output=$(printf '%s\0%s' "$config_username" "$config_password" | python3 "${AWG_HELPER:?AmneziaWG preflight is required}" "$domain" "$panel_path"); then
        case "$output" in
            failed_unchanged) AWG_RESULT=$output ;;
            failed_rolled_back) if awg_port_available; then AWG_RESULT=$output; fi ;;
        esac
        return 1
    fi
    [[ "$output" =~ ^[1-9][0-9]*$ ]] || return 1
    AWG_RESULT=configured
}

select_adguard() {
    INSTALL_AGH=n
    local answer
    while true; do
        ui_install_question '[y/N]:' "$(ui_text 'Install and configure AdGuard Home?' 'Установить и настроить AdGuard Home?')"
        if ! IFS= read -r answer; then return 0; fi
        case "$answer" in
            ''|n|N) return 0 ;;
            y|Y)
                case "$(uname -m)" in
                    x86_64|aarch64|arm64) INSTALL_AGH=y; return 0 ;;
                    *) msg_err "$(ui_text 'AdGuard Home supports only amd64/arm64; existing deployment was not changed.' 'AdGuard Home поддерживает только amd64/arm64; существующая установка не изменена.')"; return 1 ;;
                esac ;;
            *) ui_text 'Please enter y or n.\n' 'Введите y или n.\n' ;;
        esac
    done
}

select_dot() {
    INSTALL_AGH_DOT=n
    local answer
    printf '\n'
    while true; do
        ui_install_question '[y/N]:' "$(ui_text 'Enable DNS-over-TLS (DoT) for your devices?' 'Включить DNS-over-TLS (DoT) для ваших устройств?')" \
            '38;5;208' "$(ui_text '  DNS-over-TLS lets Android Private DNS use your AdGuard Home. It opens port 853 to the whole internet: anyone who knows your server address can send DNS queries to it. The number of simultaneous connections from one IP address is limited. In AdGuard Home all DoT queries are shown as 127.0.0.1, so ClientID and per-device rules do not work for DoT. If unsure, answer N.' \
                '  DNS-over-TLS нужен, чтобы «Частный DNS» на Android работал через ваш AdGuard Home. Он открывает порт 853 для всего интернета: любой, кто знает адрес вашего сервера, сможет отправлять на него DNS-запросы. Число одновременных соединений с одного IP-адреса ограничено. В AdGuard Home все запросы по DoT видны как 127.0.0.1, поэтому ClientID и правила для отдельных устройств для DoT не работают. Если не уверены, ответьте N.')"
        IFS= read -r answer || return 0
        case "$answer" in
            ''|n|N) return 0 ;;
            y|Y) INSTALL_AGH_DOT=y; return 0 ;;
            *) ui_text 'Please enter y or n.\n' 'Введите y или n.\n' ;;
        esac
    done
}

adguard_admin_probe() {
    # Install-only: Backup/Restore health never needs the plaintext password.
    (
        local directory result
        directory=$(mktemp -d) || exit 1
        trap 'rm -rf -- "$directory"' EXIT
        chmod 0700 "$directory" || exit 1
        umask 077
        printf '%s' "$AGH_PASSWORD" | python3 -c 'import json,sys; json.dump({"name":"admin","password":sys.stdin.read()}, sys.stdout)' > "$directory/login.json" || exit 1
        chmod 0600 "$directory/login.json" || exit 1
        result=$(curl --noproxy '*' -fsS --connect-timeout 5 --max-time 15 \
            --resolve "${domain}:443:127.0.0.1" -H 'Content-Type: application/json' \
            --data-binary "@$directory/login.json" -c "$directory/cookies" \
            -o "$directory/login-response" -w '%{http_code}' \
            "https://${domain}/${AGH_PATH}/control/login") || exit 1
        [[ "$result" == 200 ]] || exit 1
        result=$(curl --noproxy '*' -fsS --connect-timeout 5 --max-time 15 \
            --resolve "${domain}:443:127.0.0.1" -b "$directory/cookies" \
            -o "$directory/status.json" -w '%{http_code}' \
            "https://${domain}/${AGH_PATH}/control/status") || exit 1
        [[ "$result" == 200 ]] || exit 1
        python3 - "$directory/status.json" "$AGH_WEB_PORT" "$AGH_DNS_PORT" "$AGH_VERSION" <<'PY'
import json, pathlib, sys
status = json.loads(pathlib.Path(sys.argv[1]).read_text())
if not isinstance(status, dict) or status.get('version') != sys.argv[4] or status.get('running') is not True:
    raise ValueError('Invalid authenticated AGH status')
for key, expected in (('http_port', sys.argv[2]), ('dns_port', sys.argv[3])):
    if type(status.get(key)) is not int or status[key] != int(expected):
        raise ValueError('Authenticated AGH status does not match managed ports')
PY
    )
}

render_adguard_dot() {
    local panel=$1 dns_port=$2 ipv6=$3
    printf '%s\n' 'limit_conn_zone $binary_remote_addr zone=dot_conn:1m;' 'server {' '    listen 853 ssl;'
    if [[ $ipv6 == y ]]; then printf '%s\n' '    listen [::]:853 ssl;'; fi
    printf '%s\n' \
        "    ssl_certificate /etc/letsencrypt/live/$panel/fullchain.pem;" \
        "    ssl_certificate_key /etc/letsencrypt/live/$panel/privkey.pem;" \
        '    ssl_protocols TLSv1.2 TLSv1.3;' \
        '    limit_conn dot_conn 50;' \
        "    proxy_pass 127.0.0.1:$dns_port;" '}'
}

configure_adguard_dot() {
    local tree=${1:-/etc/nginx} ipv6=n
    local nginx_conf=$tree/nginx.conf directory=$tree/stream-dot.d
    local dot_include='include /etc/nginx/stream-dot.d/*.conf;'
    local stream with_dot
    stream=$(managed_stream_block n); with_dot=$(managed_stream_block y)
    local fragment="$directory/adguard-dot.conf"
    if [[ $(grep -Fxc -- "$stream" "$nginx_conf") != 1 ]] || grep -Fq -- "$dot_include" "$nginx_conf"; then
        AGH_STATE_UNVERIFIED=1
        msg_err 'Cannot insert the DoT include in /etc/nginx/nginx.conf: expected one managed stream block without a DoT include.'
        return 1
    fi
    if [[ -L $directory || -e $fragment || -L $fragment ]]; then
        AGH_STATE_UNVERIFIED=1
        msg_err "Cannot install DoT: existing path conflicts with $fragment."
        return 1
    fi
    agh_config || return 1
    if grep -Eq '^[[:space:]]*listen[[:space:]]+\[::\]:443;' /etc/nginx/stream-enabled/stream.conf; then ipv6=y; fi
    if [[ ! -d $directory ]]; then
        install -d -o root -g root -m 0755 "$directory" || return 1
    elif [[ $(stat -c '%u:%g:%a' "$directory") != 0:0:755 ]]; then
        AGH_STATE_UNVERIFIED=1
        msg_err "Cannot install DoT: $directory must be root:root 0755."
        return 1
    fi
    render_adguard_dot "$domain" "$AGH_DNS_PORT" "$ipv6" > "$AGH_TEMP/adguard-dot.conf" || return 1
    install -o root -g root -m 0644 "$AGH_TEMP/adguard-dot.conf" "$fragment" || return 1
    cp -a "$nginx_conf" "$AGH_TEMP/nginx.conf" || return 1
    awk -v old="$stream" -v new="$with_dot" \
        '$0 == old { $0 = new } { print }' "$AGH_TEMP/nginx.conf" > "$nginx_conf"
}

adguard_stage() {
    install -o root -g root -m 0600 "$PANEL_STAGE/managed-adguard.sh" /usr/local/lib/3x-ui-pro/managed-adguard.sh || return 1
    . /usr/local/lib/3x-ui-pro/managed-adguard.sh
    agh_release "$(uname -m)" || return 1
    apt-get -o DPkg::Lock::Timeout=300 install -y --no-install-recommends gnupg gpgv || return 1
    curl -fsSL --connect-timeout 15 --max-time 180 \
        "https://github.com/AdguardTeam/AdGuardHome/releases/download/${AGH_VERSION}/AdGuardHome_linux_${AGH_ARCH}.tar.gz" \
        -o "$AGH_TEMP/archive" || return 1
    [[ "$(sha256sum "$AGH_TEMP/archive" | awk '{print $1}')" == "$AGH_SHA" ]] || return 1
    mkdir "$AGH_TEMP/extracted" || return 1
    python3 - "$AGH_TEMP/archive" "$AGH_TEMP/extracted" <<'PY'
import pathlib, sys, tarfile
with tarfile.open(sys.argv[1], 'r:gz') as tar:
    names = set()
    for item in tar:
        name = item.name.removeprefix('./').rstrip('/')
        if not (name == 'AdGuardHome' or name in {'AdGuardHome/' + n for n in (
            'AdGuardHome', 'CHANGELOG.md', 'AdGuardHome.sig', 'LICENSE.txt', 'README.md')}):
            raise ValueError('Invalid AGH unexpected release archive member')
        if not (name not in names):
            raise ValueError('Invalid AGH duplicate release archive entry')
        names.add(name)
        if not (item.isdir() if name == 'AdGuardHome' else item.isfile()):
            raise ValueError('Invalid AGH release archive member type')
    if not ('AdGuardHome/AdGuardHome' in names):
        raise ValueError('Invalid AGH required release binary')
    tar.extractall(sys.argv[2], filter='data')
PY
    [[ $? == 0 ]] || return 1
    [[ -f "$AGH_TEMP/extracted/AdGuardHome/AdGuardHome" && ! -L "$AGH_TEMP/extracted/AdGuardHome/AdGuardHome" ]] || return 1
    chmod 0755 "$AGH_TEMP/extracted/AdGuardHome/AdGuardHome" || return 1
    [[ "$("$AGH_TEMP/extracted/AdGuardHome/AdGuardHome" --version)" == "AdGuard Home, version $AGH_VERSION" ]] || return 1
    local prepared="$AGH_TEMP/extracted/AdGuardHome"
    chown -R root:root "$prepared" && chmod 0700 "$prepared" || return 1
    AGH_PASSWORD=$(gen_random_string 32) || return 1
    AGH_PATH="adg-$(gen_random_string 12)" || return 1
    AGH_DOH_PATH="dns-$(gen_random_string 12)" || return 1
    [[ "$AGH_PASSWORD" =~ ^[A-Za-z0-9]{32}$ && "$AGH_PATH" =~ ^adg-[A-Za-z0-9]{12}$ &&
       "$AGH_DOH_PATH" =~ ^dns-[A-Za-z0-9]{12}$ ]] || return 1
    local hash ports
    hash=$(printf '%s\n' "$AGH_PASSWORD" | htpasswd -niB -C 12 admin) || return 1
    hash=${hash#admin:}
    [[ "$hash" =~ ^\$2[aby]\$12\$[./A-Za-z0-9]{53}$ ]] || return 1
    # Binding both TCP and UDP sockets avoids the core generator's TCP-only probe.
    ports=$(python3 - <<'PY'
import secrets, socket
sockets = []
try:
    for _ in range(100):
        port = 10000 + secrets.randbelow(55536)
        try:
            tcp, udp = socket.socket(), socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            tcp.bind(('127.0.0.1', port)); udp.bind(('127.0.0.1', port))
        except OSError:
            tcp.close(); udp.close(); continue
        sockets.extend([tcp, udp]); print(port)
        if len(sockets) == 4: break
    if not (len(sockets) == 4):
        raise ValueError('Invalid AGH allocation of two TCP/UDP ports')
finally:
    for s in sockets: s.close()
PY
    ) || return 1
    local -a selected
    mapfile -t selected <<< "$ports"
    AGH_WEB_PORT=${selected[0]} AGH_DNS_PORT=${selected[1]} AGH_DOMAIN=$domain
    cat > "$prepared/AdGuardHome.yaml" <<EOFAGH
http:
  address: 127.0.0.1:${AGH_WEB_PORT}
  doh:
    insecure_enabled: true
    routes:
      - GET /dns-query
      - POST /dns-query
      - GET /dns-query/{ClientID}
      - POST /dns-query/{ClientID}
users:
  - name: admin
    password: '${hash}'
auth_attempts: 5
block_auth_min: 15
dns:
  bind_hosts:
    - 127.0.0.1
  port: ${AGH_DNS_PORT}
  upstream_dns:
    - https://dns.cloudflare.com/dns-query
    - https://dns.google/dns-query
  bootstrap_dns:
    - 1.1.1.1
    - 8.8.8.8
  trusted_proxies:
    - 127.0.0.1/32
filtering:
  protection_enabled: true
  filtering_enabled: true
filters:
  - enabled: true
    url: https://adguardteam.github.io/HostlistsRegistry/assets/filter_1.txt
    name: AdGuard DNS filter
    id: 1
tls:
  enabled: false
schema_version: 34
EOFAGH
    [[ $? == 0 ]] || return 1
    chmod 0600 "$prepared/AdGuardHome.yaml" || return 1
    python3 - "$prepared/managed.json" "$domain" "$AGH_PATH" "$AGH_DOH_PATH" "$AGH_WEB_PORT" "$AGH_DNS_PORT" "$AGH_ARCH" "$AGH_VERSION" <<'PY'
import json, sys
file, domain, path, doh_path, web, dns, arch, version = sys.argv[1:]
with open(file, 'w') as out:
    json.dump(dict(version=version, updates_enabled=True, domain=domain, path=path,
                   doh_path=doh_path, web_port=int(web), dns_port=int(dns), arch=arch), out)
PY
    [[ $? == 0 ]] || return 1
    chmod 0600 "$prepared/managed.json" || return 1
    [[ ! -e /opt/AdGuardHome && ! -L /opt/AdGuardHome ]] && mv -T -- "$prepared" /opt/AdGuardHome || return 1
    agh_install_trust_key || return 1
    agh_install_service || return 1
    local tree="$AGH_TEMP/tree" snippet=snippets/x-ui-auto-optional/adguard.conf
    local -a required=("$snippet")
    cp -a -- /etc/nginx "$tree" || return 1
    agh_snippet > "$AGH_TEMP/candidate" || return 1
    install -o root -g root -m 0600 "$AGH_TEMP/candidate" "$tree/$snippet" || return 1
    if [[ ${INSTALL_AGH_DOT:-n} == y ]]; then
        configure_adguard_dot "$tree" || return 1
        required+=(stream-dot.d/adguard-dot.conf)
    fi
    test_install_nginx "$tree" "${required[@]}" || return 1
    install -o root -g root -m 0600 "$tree/$snippet" "/etc/nginx/$snippet" || return 1
    if [[ ${INSTALL_AGH_DOT:-n} == y ]]; then
        if [[ ! -d /etc/nginx/stream-dot.d ]]; then
            install -d -o root -g root -m 0755 /etc/nginx/stream-dot.d || return 1
            AGH_DOT_DIR_CREATED=1
        fi
        AGH_DOT_FILE_ATTEMPTED=1
        cp -a -- "$tree/stream-dot.d/adguard-dot.conf" /etc/nginx/stream-dot.d/ || return 1
        AGH_DOT_INCLUDE_ATTEMPTED=1
        cp -a -- "$tree/nginx.conf" /etc/nginx/nginx.conf || return 1
    fi
    AGH_NGINX_RELOAD_ATTEMPTED=1
    systemctl reload nginx && agh_health && adguard_admin_probe && check_installation || return 1
    if [[ ${INSTALL_AGH_DOT:-n} == y ]]; then
        setup_firewall adguard-dot || {
            AGH_STATE_UNVERIFIED=1
            msg_err "$(ui_text 'UFW could not allow 853/tcp for DNS-over-TLS.' 'UFW не удалось открыть 853/tcp для DNS-over-TLS.')"
            return 1
        }
    fi
}

install_adguard() {
    local AGH_TEMP had_snippet=0 result=0 AGH_NGINX_RELOAD_ATTEMPTED=0
    local AGH_DOT_DIR_CREATED=0 AGH_DOT_FILE_ATTEMPTED=0 AGH_DOT_INCLUDE_ATTEMPTED=0
    local AGH_STATE_UNVERIFIED=0
    AGH_RESULT=failed_unchanged
    AGH_TEMP=$(mktemp -d /opt/.xui-agh.XXXXXXXX) || return 1
    chmod 0700 "$AGH_TEMP" || { rm -rf "$AGH_TEMP"; return 1; }
    if [[ -e /etc/nginx/snippets/x-ui-auto-optional/adguard.conf ]]; then
        AGH_RESULT=failed_unverified
        cp -a /etc/nginx/snippets/x-ui-auto-optional/adguard.conf "$AGH_TEMP/previous" || { rm -rf "$AGH_TEMP"; return 1; }
        had_snippet=1
    fi
    AGH_RESULT=failed_unverified
    if ! adguard_stage; then
        msg_err "$(ui_text 'AdGuard Home stage failed.' 'Настройка AdGuard Home завершилась ошибкой.')"
        if (( AGH_DOT_INCLUDE_ATTEMPTED )); then
            cp -a "$AGH_TEMP/nginx.conf" /etc/nginx/nginx.conf || result=1
        fi
        if (( AGH_DOT_FILE_ATTEMPTED )); then
            rm -f /etc/nginx/stream-dot.d/adguard-dot.conf || result=1
        fi
        if (( AGH_DOT_DIR_CREATED )); then
            rmdir /etc/nginx/stream-dot.d || result=1
        fi
        cleanup_adguard || result=1
        if (( had_snippet )); then
            cp -a "$AGH_TEMP/previous" /etc/nginx/snippets/x-ui-auto-optional/adguard.conf || result=1
        fi
        nginx -t || result=1
        if (( AGH_NGINX_RELOAD_ATTEMPTED )); then systemctl reload nginx || result=1; fi
        check_installation || result=1
        AGH_PASSWORD=''
        if (( result == 0 && AGH_STATE_UNVERIFIED == 0 )); then
            AGH_RESULT=failed_rolled_back
            msg_warn "$(ui_text 'Core 3X-UI stack remains operational.' 'Основной стек 3X-UI продолжает работать.')"
        else
            msg_err "$(ui_text 'Rollback could not be verified. Inspect nginx and core services.' 'Не удалось подтвердить откат. Проверьте nginx и основные службы.')"
        fi
        rm -rf "$AGH_TEMP"
        return 1
    fi
    AGH_RESULT=installed
    rm -rf "$AGH_TEMP"
}

show_results() {
    local version version_label="" firewall columns=30 core_unverified=0
    version=$(/usr/local/x-ui/x-ui -v 2>/dev/null | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -n1) || version=""
    [[ -n "$version" ]] && version_label=" (3X-UI ${version})"

    if [[ ${UI_INTERACTIVE:-0} == 1 ]]; then
        if (( ${1:-0} )); then
            ui_title "$(ui_text 'INSTALLATION / PARTIAL' 'УСТАНОВКА / PARTIAL')"
        else
            ui_title "$(ui_text 'INSTALLATION COMPLETED' 'УСТАНОВКА ЗАВЕРШЕНА')"
        fi
    else
        printf '\n'
        ui_frame
        msg_inf "$(ui_text '  3X-UI Auto Nginx — Installation Result' '  3X-UI Auto Nginx — Результат установки')"
        ui_frame
    fi
    if (( ${1:-0} )); then
        if [[ ${2:-0} == 1 ]]; then
            msg_warn "$(ui_text 'Installation completed with warnings.' 'Установка завершена с предупреждениями.')"
        else
            msg_warn "$(ui_text 'Some requested actions failed. Review the warnings and component states.' 'Часть запрошенных действий не выполнена. Проверьте предупреждения и состояния компонентов.')"
        fi
    fi
    firewall=$(LC_ALL=C ufw status 2>/dev/null) || firewall=""
    local health_note rollback_unverified=0
    if [[ "${AGH_RESULT:-not_requested}" == failed_unverified || "${VISION_RESULT:-not_requested}" == failed_unverified || "${WARP_RESULT:-not_requested}" == failed_unverified ]]; then
        core_unverified=1
        rollback_unverified=1
        health_note="$(ui_text 'Post-rollback health not verified' 'Работа после отката не подтверждена')"
    elif [[ ${CORE_RESULT:-configured} == failed_unverified ]]; then
        core_unverified=1
        health_note="$(ui_text 'Final health check failed' 'Итоговая проверка не пройдена')"
    fi

    ui_section "$(ui_text 'PANEL ACCESS' 'ДОСТУП К ПАНЕЛИ')"
    server_details_row "$(ui_text 'Panel:' 'Панель:')" "https://${domain}/${panel_path}/" value "$columns"
    server_details_row "$(ui_text 'Username:' 'Логин:')" "$config_username" value "$columns"
    server_details_row "$(ui_text 'Password:' 'Пароль:')" "$config_password" value "$columns"
    server_details_row "$(ui_text 'Diagnostics:' 'Диагностика:')" "https://${domain}/${panel_path}/diag" value "$columns"
    ui_wrap '' "$(ui_text '    Panel login required for diagnostics.' '    Для диагностики нужен вход в панель.')" 76
    if [[ "${CLIENT_RESULT:-not_requested}" != not_requested ]]; then
        ui_section "$(ui_text 'SUBSCRIPTION' 'ПОДПИСКА')"
        case "${CLIENT_RESULT:-not_requested}" in
            configured)
                server_details_row "$(ui_text '[✓] Client' '[✓] Клиент')" "$(ui_text 'Created' 'Создан')" ok "$columns"
                server_details_row "$(ui_text '[✓] Subscription' '[✓] Подписка')" "$(ui_text 'Ready' 'Готова')" ok "$columns"
                ;;
            failed_unverified) server_details_row "$(ui_text '[!] Client / Subscription' '[!] Клиент / Подписка')" "$(ui_text 'Failed verification — inspect panel before retrying' 'Проверка не пройдена — проверьте панель перед повторной попыткой')" err "$columns" ;;
        esac
        if [[ "$CLIENT_RESULT" == configured ]]; then
            local subscription_url protocols
            subscription_url=$(printf '%s' "$CLIENT_OUTPUT" | python3 -c 'import json,sys; print(json.load(sys.stdin)["url"])')
            protocols=$(printf '%s' "$CLIENT_OUTPUT" | python3 -c 'import json,sys; print(" / ".join(json.load(sys.stdin)["protocols"]))')
            server_details_row "$(ui_text 'Subscription:' 'Подписка:')" "$subscription_url" value "$columns"
            server_details_row "$(ui_text 'Subscription flags:' 'Флаги подписки:')" "$protocols" plain "$columns"
            CLIENT_OUTPUT=''
        fi
    fi
    ui_section "$(ui_text 'CONNECTIONS' 'ПОДКЛЮЧЕНИЯ')"
    server_details_row "$(ui_text 'Enabled by default:' 'Включены по умолчанию:')" 'REALITY · XHTTP · Hysteria2' plain "$columns"
    if [[ ${INSTALL_WS_GRPC:-n} == y ]]; then
        server_details_row "$(ui_text 'Optional profiles:' 'Дополнительные профили:')" 'WS · Trojan gRPC' plain "$columns"
    fi
    if (( core_unverified )); then
        server_details_row '[!] XHTTP' "$health_note" err "$columns"
    else
        server_details_row '[✓] XHTTP' "$(ui_text 'Ready' 'Готов')" ok "$columns"
    fi
    case "${XHTTP_CDN_RESULT:-not_requested}" in
        configured) server_details_row '[✓] XHTTP CDN' "$(ui_text 'Created disabled; edit Host, attach a client and enable in 3X-UI.' 'Создан выключенным; настройте Host, привяжите клиента и включите в 3X-UI.')" ok "$columns" ;;
        failed_unchanged) server_details_row '[!] XHTTP CDN' "$(ui_text 'Failed without changes' 'Ошибка без изменений')" warn "$columns" ;;
        failed_rolled_back) server_details_row '[!] XHTTP CDN' "$(ui_text 'Not configured; rollback verified.' 'Не настроен; откат проверен.')" warn "$columns" ;;
        failed_unverified) server_details_row '[!] XHTTP CDN' "$(ui_text 'ROLLBACK_UNVERIFIED; inspect retained configuration.' 'ROLLBACK_UNVERIFIED; проверьте сохранённую конфигурацию.')" err "$columns" ;;
    esac
    case "${AWG_RESULT:-not_requested}" in
        configured) server_details_row '[✓] AmneziaWG' "$(ui_text 'Configured (UDP/8443)' 'Настроен (UDP/8443)')" ok "$columns" ;;
        failed_unchanged) server_details_row '[!] AmneziaWG' "$(ui_text 'Not configured' 'Не настроен')" warn "$columns" ;;
        failed_rolled_back) server_details_row '[!] AmneziaWG' "$(ui_text 'Failed — rolled back' 'Ошибка — выполнен откат')" warn "$columns" ;;
        failed_unverified) server_details_row '[!] AmneziaWG' "$(ui_text 'Failed — rollback not verified' 'Ошибка — откат не подтверждён')" err "$columns" ;;
    esac
    local warp_core_note
    warp_core_note=$(ui_text 'The core stack works.' 'Основной стек работает.')
    if [[ "${CORE_RESULT:-configured}" == failed_unverified ]]; then
        warp_core_note=$(ui_text 'Core health is not verified.' 'Работа основного стека не подтверждена.')
    fi
    case "${WARP_RESULT:-not_requested}" in
        configured)
            if [[ "${CORE_RESULT:-configured}" == failed_unverified ]]; then
                server_details_row '[!] Cloudflare WARP' "$(ui_text 'Configured, but core health is not verified: check Xray in the panel.' 'Настроен, но работа основного стека не подтверждена: проверьте Xray в панели.')" warn "$columns"
            else
                server_details_row '[✓] Cloudflare WARP' "$(ui_text 'Configured: Russian sites and selected domains use WARP (3 rules)' 'Настроен: российские сайты и выбранные домены идут через WARP (3 правила)')" ok "$columns"
            fi
            ;;
        failed) server_details_row '[!] Cloudflare WARP' "$(ui_text 'Not configured; rules not enabled. %s' 'Не настроен, правила не включены. %s' "$warp_core_note")" warn "$columns" ;;
        conflict) server_details_row '[!] Cloudflare WARP' "$(ui_text 'Conflicting Xray configuration preserved' 'Конфликтующая конфигурация Xray сохранена')" warn "$columns" ;;
        failed_rolled_back) server_details_row '[!] Cloudflare WARP' "$(ui_text 'Not configured; rules not enabled. %s Xray configuration restored and verified.' 'Не настроен, правила не включены. %s Конфигурация Xray возвращена и проверена.' "$warp_core_note")" warn "$columns" ;;
        failed_unverified) server_details_row '[!] Cloudflare WARP' "$(ui_text 'Configuration rollback not verified: check Xray in the panel.' 'Откат конфигурации не подтверждён: проверьте Xray в панели.')" err "$columns" ;;
    esac
    case "${VISION_RESULT:-not_requested}" in
        configured) server_details_row '[✓] VLESS TLS Vision' "$(ui_text 'Ready (%s:443)' 'Готов (%s:443)' "$vision_domain")" ok "$columns" ;;
        failed_rolled_back) server_details_row '[!] VLESS TLS Vision' "$(ui_text 'Failed — rolled back' 'Ошибка — выполнен откат')" warn "$columns" ;;
        failed_unverified) server_details_row '[!] VLESS TLS Vision' "$(ui_text 'Failed — rollback not verified' 'Ошибка — откат не подтверждён')" err "$columns" ;;
    esac
    case "${WARP_RESULT:-not_requested}" in
        failed|failed_rolled_back)
            ui_wrap '1;33' "$(ui_text ' WARP is not configured: Russian websites still see your VPS IP. If you need it, add WARP in the 3X-UI panel (Xray, Outbounds, WARP) and send the sites you need to it in Routing.' ' WARP не настроен: российские сайты по-прежнему видят IP вашего VPS. Если он нужен, добавьте WARP в панели 3X-UI (Xray, Outbounds, WARP) и направьте на него нужные сайты в разделе Routing.')" 76 ;;
        failed_unverified)
            ui_wrap '1;31' "$(ui_text ' Check Xray: Outbounds: warp-masque; Routing: WARP - RU, WARP - RU2, WARP - RU3. To restore the template, open the basic Xray template, choose Reset to Default, confirm, then Save and check that Xray is running.' ' Проверьте Xray: Outbounds: warp-masque; Routing: WARP - RU, WARP - RU2, WARP - RU3. Для возврата шаблона откройте базовый шаблон Xray, выберите «Восстановить настройки по умолчанию», подтвердите, затем нажмите «Сохранить» и проверьте работу Xray.')" 76 ;;
    esac
    if [[ "${AWG_RESULT:-not_requested}" == configured ]]; then
        ui_wrap '1;38;5;167' "$(ui_text '    AWG vpn:// export requires an Amnezia-compatible application.' '    Для экспорта AWG vpn:// требуется приложение с поддержкой Amnezia.')" 76
    fi
    ui_section "$(ui_text 'COMPONENTS' 'КОМПОНЕНТЫ')"
    if (( core_unverified )); then
        server_details_row "$(ui_text '[!] Core stack' '[!] Основной стек')" "$(ui_text 'Health not verified' 'Работа не подтверждена')" err "$columns"
        server_details_row '[!] 3X-UI / Xray' "$health_note" err "$columns"
    else
        server_details_row "$(ui_text '[✓] Core stack' '[✓] Основной стек')" "$(ui_text 'Running' 'Работает')" ok "$columns"
        server_details_row '[✓] 3X-UI / Xray' "$(ui_text 'Running%s' 'Работает%s' "$version_label")" ok "$columns"
    fi
    case "${CPU_SUPPORT_LEVEL:-info}" in
        ok)   server_details_row "$(ui_text '[✓] CPU support' '[✓] Поддержка CPU')" "$CPU_SUPPORT_TEXT" ok "$columns" ;;
        warn) server_details_row "$(ui_text '[!] CPU support' '[!] Поддержка CPU')" "$CPU_SUPPORT_TEXT" warn "$columns" ;;
        *)    server_details_row "$(ui_text '[i] CPU support' '[i] Поддержка CPU')" "${CPU_SUPPORT_TEXT:-$(ui_text 'Compatible (acceleration not assessed)' 'Совместим (ускорение не проверялось)')}" inf "$columns" ;;
    esac
    if (( core_unverified )); then
        server_details_row '[!] nginx' "$health_note" err "$columns"
    else
        server_details_row '[✓] nginx' "$(ui_text 'Running' 'Работает')" ok "$columns"
    fi
    if [[ -s "/etc/letsencrypt/live/${domain}/fullchain.pem" && -s "/etc/letsencrypt/live/${domain}/privkey.pem" &&
          -s "/etc/letsencrypt/live/${reality_domain}/fullchain.pem" && -s "/etc/letsencrypt/live/${reality_domain}/privkey.pem" &&
          -s "/root/cert/${domain}/fullchain.pem" && -s "/root/cert/${domain}/privkey.pem" ]]; then
        server_details_row "$(ui_text '[✓] TLS certificates' '[✓] Сертификаты TLS')" "$(ui_text 'Ready' 'Готовы')" ok "$columns"
    else
        server_details_row "$(ui_text '[!] TLS certificates' '[!] Сертификаты TLS')" "$(ui_text 'Check certificate files' 'Проверьте файлы сертификатов')" warn "$columns"
    fi
    if (( core_unverified )); then
        server_details_row "$(ui_text '[!] Diagnostics' '[!] Диагностика')" "$health_note" err "$columns"
    elif [[ -s /var/www/diagnostics/index.html && -s /var/www/diagnostics/speedtest.js &&
          -s /var/www/diagnostics/speedtest_worker.js && -s /usr/local/lib/3x-ui-pro/mtr-backend.py ]]; then
        server_details_row "$(ui_text '[✓] Diagnostics' '[✓] Диагностика')" "$(ui_text 'Page installed' 'Страница установлена')" ok "$columns"
    else
        server_details_row "$(ui_text '[!] Diagnostics' '[!] Диагностика')" "$(ui_text 'Check diagnostics files' 'Проверьте файлы диагностики')" warn "$columns"
    fi
    if [[ -x /usr/local/bin/x-ui-backup ]]; then
        server_details_row '[✓] Backup / Restore' "$(ui_text 'Installed' 'Установлен')" ok "$columns"
    else
        server_details_row '[!] Backup / Restore' "$(ui_text 'Backup utility unavailable' 'Утилита Backup недоступна')" warn "$columns"
    fi
    case "${AGH_RESULT:-not_requested}" in
        failed_unchanged)
            server_details_row '[!] AdGuard Home' "$(ui_text 'Failed without changes' 'Ошибка без изменений')" warn "$columns" ;;
        installed)
            server_details_row '[✓] AdGuard Home' "$(ui_text 'Running (%s)' 'Работает (%s)' "${AGH_RUNNING_VERSION:-${AGH_VERSION:-}}")" ok "$columns"
            if [[ ${AGH_DNS_READY:-no} == yes ]]; then
                server_details_row '[✓] DNS-over-HTTPS' "$(ui_text 'Ready' 'Готов')" ok "$columns"
            else
                server_details_row '[!] DNS-over-HTTPS' "$(ui_text 'External DNS unverified; check upstream/bootstrap in the AGH panel' 'Внешний DNS не подтверждён; проверьте upstream/bootstrap в панели AGH')" warn "$columns"
            fi ;;
        failed_rolled_back)
            server_details_row '[!] AdGuard Home' "$(ui_text 'Failed — rolled back' 'Ошибка — выполнен откат')" warn "$columns"
            server_details_row '[!] DNS-over-HTTPS' "$(ui_text 'Not installed' 'Не установлен')" warn "$columns" ;;
        failed_unverified)
            server_details_row '[!] AdGuard Home' "$(ui_text 'Failed — rollback not verified' 'Ошибка — откат не подтверждён')" err "$columns"
            server_details_row '[!] DNS-over-HTTPS' "$(ui_text 'State not verified' 'Состояние не подтверждено')" err "$columns" ;;
    esac
    if (( core_unverified )); then
        server_details_row "$(ui_text '[!] Certificate renewal' '[!] Продление сертификатов')" "$health_note" err "$columns"
    else
        server_details_row "$(ui_text '[✓] Certificate renewal' '[✓] Продление сертификатов')" "$(ui_text 'Webroot + systemd timer' 'Webroot + таймер systemd')" ok "$columns"
    fi
    if [[ "${AGH_RESULT:-not_requested}" == installed ]]; then
        server_details_row 'AdGuard Home:' "https://${domain}/${AGH_PATH}/" value "$columns"
        server_details_row "$(ui_text 'Login:' 'Логин:')" 'admin' value "$columns"
        server_details_row "$(ui_text 'Password:' 'Пароль:')" "$AGH_PASSWORD" value "$columns"
        server_details_row 'DoH:' "https://${domain}/${AGH_DOH_PATH:-dns-query}" value "$columns"
        if [[ ${INSTALL_AGH_DOT:-n} == y && -f /etc/nginx/stream-dot.d/adguard-dot.conf ]]; then
            if [[ ${AGH_DOT_POLICY:-} == existing ]]; then
                server_details_row '[!] AdGuard Home DoT' "$(ui_text 'Check UFW access on 853/tcp' 'Проверьте доступ через UFW на 853/tcp')" warn "$columns"
            elif [[ ${AGH_DNS_READY:-no} == yes ]]; then
                server_details_row '[✓] AdGuard Home DoT' "$(ui_text 'Ready' 'Готов')" ok "$columns"
            else
                server_details_row '[!] AdGuard Home DoT' "$(ui_text 'External DNS unverified' 'Внешний DNS не подтверждён')" warn "$columns"
            fi
            server_details_row 'DNS-over-TLS:' "$(ui_text '%s, port 853 (Android Private DNS)' '%s, порт 853 (Android «Частный DNS»)' "$domain")" value "$columns"
        fi
        AGH_PASSWORD=''
    elif [[ "${AGH_RESULT:-not_requested}" == failed_rolled_back ]] && (( ! core_unverified )); then
        ui_wrap '1;33' "$(ui_text '    AdGuard Home was not installed. The core 3X-UI stack remains operational.' '    AdGuard Home не установлен. Основной стек 3X-UI продолжает работать.')" 76
    elif (( rollback_unverified )); then
        ui_wrap '1;31' "$(ui_text '    Post-rollback core health could not be verified. Inspect nginx and core services.' '    Работа основного стека после отката не подтверждена. Проверьте nginx и основные службы.')" 76
    fi
    if [[ ${INSTALL_AGH_DOT:-n} == y && "${AGH_RESULT:-not_requested}" != installed ]]; then
        server_details_row '[!] AdGuard Home DoT' "$(ui_text 'Unavailable following the AdGuard Home error' 'Недоступен из-за ошибки AdGuard Home')" warn "$columns"
    fi
    ui_section "$(ui_text 'SECURITY' 'БЕЗОПАСНОСТЬ')"
    local component state
    for component in "Global DoT:${DOT_RESULT:-not_requested}" "Fail2ban:${F2BAN_RESULT:-not_requested}" "APT security:${APT_RESULT:-not_requested}"; do
        state=${component#*:}; component=${component%%:*}
        case "$state" in
            configured) server_details_row "[✓] $component" "$(ui_text 'Configured' 'Настроен')" ok "$columns" ;;
            preserved) server_details_row "[✓] $component" "$(ui_text 'Existing protection preserved' 'Существующая защита сохранена')" ok "$columns" ;;
            failed_unchanged) server_details_row "[!] $component" "$(ui_text 'Failed without changes' 'Ошибка без изменений')" warn "$columns" ;;
            failed_rolled_back) server_details_row "[!] $component" "$(ui_text 'Failed, rolled back / unchanged' 'Ошибка, выполнен откат / без изменений')" warn "$columns" ;;
            failed_unverified) server_details_row "[!] $component" "$(ui_text 'Failed, rollback not verified' 'Ошибка, откат не подтверждён')" err "$columns" ;;
        esac
    done
    case "${TUNING_RESULT:-}" in
        applied) server_details_row "$(ui_text '[✓] Kernel tuning' '[✓] Параметры ядра')" "$(ui_text 'Applied' 'Применены')" ok "$columns" ;;
        partially_skipped) server_details_row "$(ui_text '[!] Kernel tuning' '[!] Параметры ядра')" "$(ui_text 'Partially skipped; core unaffected' 'Частично пропущены; основной стек не затронут')" warn "$columns" ;;
    esac
    case "$firewall" in
        "Status: active"*)   server_details_row '[✓] Firewall / UFW' "$(ui_text 'Active' 'Активен')" ok "$columns" ;;
        "Status: inactive"*) server_details_row '[!] Firewall / UFW' "$(ui_text 'Inactive — review firewall settings' 'Неактивен — проверьте настройки firewall')" warn "$columns" ;;
        *)                   server_details_row '[!] Firewall / UFW' "$(ui_text 'Unknown — review firewall settings' 'Состояние неизвестно — проверьте настройки firewall')" warn "$columns" ;;
    esac

    if [[ "${APT_RESULT:-not_requested}" == configured ]]; then
        server_details_row "$(ui_text '[i] APT schedule' '[i] Расписание APT')" "$(ui_text 'update 02:30 / upgrade 02:50; reboot 04:38, including logged-in users' 'update 02:30 / upgrade 02:50; перезагрузка 04:38, даже при активных пользователях')" inf "$columns"
    fi
    ui_section "$(ui_text 'OTHER INFORMATION' 'ПРОЧАЯ ИНФОРМАЦИЯ')"
    server_details_row "$(ui_text '[i] Base OS' '[i] Базовая ОС')" "$(ui_text '%s (full upgrade is not rollbackable)' '%s (полное обновление нельзя откатить)' "${BASE_OS_RESULT:-not_prepared}")" inf "$columns"
    server_details_row "$(ui_text '[i] Local timezone' '[i] Часовой пояс')" "$(timedatectl show -p Timezone --value)" inf "$columns"
    case "${SWAP_RESULT:-not_requested}" in
        created) server_details_row '[✓] SWAP 1 GiB' "$(ui_text 'Created and enabled' 'Создан и включён')" ok "$columns" ;;
        existing) server_details_row '[i] SWAP' "$(ui_text 'Already configured' 'Уже настроен')" inf "$columns" ;;
        skipped) server_details_row '[!] SWAP' "$(ui_text 'Skipped (%s)' 'Пропущен (%s)' "$SWAP_REASON")" warn "$columns" ;;
    esac
    server_details_row "$(ui_text 'Backup:' 'Резервная копия:')" 'x-ui-backup backup' plain "$columns"
    printf '\n'
    ui_frame
    msg_warn "$(ui_text ' Save these credentials before closing the terminal.' ' Сохраните эти учётные данные перед закрытием терминала.')"
    ui_frame
}

# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
select_security() {
    local answer
    INSTALL_SECURITY=n
    ui_install_question '[Y/n]:' "$(ui_text 'Enhance VPS security?' 'Усилить безопасность VPS?')"
    while IFS= read -r answer; do
        case "$answer" in
            ''|y|Y) INSTALL_SECURITY=y; return 0 ;;
            n|N) return 0 ;;
            *) ui_text 'Please enter y or n.\n' 'Введите y или n.\n' ;;
        esac
    done
    return 0
}

select_additional_connections() {
    INSTALL_WS_GRPC=n INSTALL_VISION=n INSTALL_AWG=n INSTALL_XHTTP_CDN=n
    local answer
    ui_wrap '' "$(ui_text 'By default, VLESS Reality, VLESS XHTTP and Hysteria2 will be installed and configured.\n' 'По умолчанию будут установлены и настроены: VLESS Reality, VLESS XHTTP и Hysteria2.\n')" 76
    ui_wrap '' "$(ui_text 'Additional connections: VLESS WebSocket, Trojan gRPC, VLESS TCP/TLS (XTLS Vision), AmneziaWG, XHTTP for CDN.\n' 'Дополнительные подключения: VLESS WebSocket, Trojan gRPC, VLESS TCP/TLS (XTLS Vision), AmneziaWG, XHTTP для CDN.\n')" 76
    while true; do
        ui_install_question '[y/N]:' "$(ui_text 'Set up additional connections?' 'Настроить дополнительные подключения?')" \
            '38;5;208' "$(ui_text '  Warning: all optional connections listed above may not work everywhere, it depends on your country and provider. Use at your own risk. If unsure, answer N.' '  Внимание: все перечисленные выше дополнительные подключения могут работать не везде, это зависит от страны и провайдера. Используйте на свой риск. Если не уверены, ответьте N.')"
        IFS= read -r answer || return 0
        case "$answer" in
            ''|n|N) return 0 ;;
            y|Y) break ;;
            *) ui_text 'Please enter y or n.\n' 'Введите y или n.\n' ;;
        esac
    done
    select_ws_grpc && select_vision && select_amneziawg && select_xhttp_cdn
}

select_ws_grpc() {
    INSTALL_WS_GRPC=n
    local answer
    while true; do
        ui_install_question '[y/N]:' "$(ui_text 'Set up the outdated VLESS WebSocket and Trojan gRPC connections?' 'Настроить устаревшие подключения VLESS WebSocket и Trojan gRPC?')"
        IFS= read -r answer || return 0
        case "$answer" in
            ''|n|N) return 0 ;;
            y|Y) INSTALL_WS_GRPC=y; return 0 ;;
            *) ui_text 'Please enter y or n.\n' 'Введите y или n.\n' ;;
        esac
    done
}

select_vision() {
    local LC_ALL=C answer
    INSTALL_VISION=n
    while true; do
        ui_install_question '[y/N]:' "$(ui_text 'Set up an additional VLESS TCP/TLS (XTLS Vision) connection?' 'Настроить дополнительное подключение VLESS TCP/TLS (XTLS Vision)?')" \
            '' "$(ui_text '(requires a separate domain)' 'Нужен отдельный домен.')"
        IFS= read -r answer || return 0
        case "$answer" in
            ''|n|N) return 0 ;;
            y|Y) break ;;
            *) ui_text 'Please enter y or n.\n' 'Введите y или n.\n' ;;
        esac
    done
    ui_install_question '>' "$(ui_text 'Enter the domain for VLESS TLS Vision:' 'Введите домен VLESS TLS Vision:')" \
        '' "$(ui_text '(must differ from the panel and REALITY domains)' '(отличный от доменов панели и REALITY)')"
    IFS= read -r vision_domain || return 1
    vision_domain=${vision_domain,,}
    [[ -n "$vision_domain" ]] || {
        msg_err "$(ui_text 'Vision domain was not entered; installation stopped.' 'Домен Vision не введён; установка остановлена.')"
        return 1
    }
    INSTALL_VISION=y
}

select_client() {
    local answer
    CREATE_CLIENT=n
    while true; do
        ui_install_question '[Y/n]:' "$(ui_text 'Create a client in 3X-UI and display a subscription link after installation?' 'Создать клиента в 3X-UI и показать ссылку подписки после установки?')"
        IFS= read -r answer || return 0
        case "$answer" in
            ''|y|Y) CREATE_CLIENT=y; return 0 ;;
            n|N) return 0 ;;
            *) ui_text 'Please enter y or n.\n' 'Введите y или n.\n' ;;
        esac
    done
}

previous_vision_hook_domain() {
    local hook=$1 old_domain
    [[ -f "$hook" && ! -L "$hook" && "$(stat -c '%u:%g:%a' "$hook")" == '0:0:755' ]] || return 1
    old_domain=$(sed -n 's/^VISION_DOMAIN=//p' "$hook")
    [[ "$old_domain" =~ ^[a-z0-9][a-z0-9.-]*[a-z0-9]$ && "$old_domain" == *.* ]] || return 1
    cmp -s "$hook" <(render_vision_hook "$old_domain") ||
        cmp -s "$hook" <(render_vision_hook "$old_domain" previous) ||
        cmp -s "$hook" <(render_vision_hook "$old_domain" legacy) || return 1
    printf '%s\n' "$old_domain"
}

vision_certificate_for_reinstall() {
    local old_domain core_hook=/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx
    old_domain=$(previous_vision_hook_domain "$1") || return 1
    [[ "$old_domain" != "${domain:-}" && "$old_domain" != "${reality_domain:-}" &&
       ( ${INSTALL_VISION:-n} != y || "$old_domain" != "${vision_domain:-}" ) ]] || return 1
    if grep -Fxq -e "PANEL_DOMAIN=$old_domain" -e "REALITY_DOMAIN=$old_domain" "$core_hook" 2>/dev/null ||
       grep -Fq -- "/etc/letsencrypt/live/$old_domain/" /etc/nginx/conf.d/telemt-web-manager.conf \
           /etc/nginx/sites-enabled/zz-telemt-web-manager.conf 2>/dev/null; then
        return 1
    fi
    check_webroot_lineage "$old_domain" delete 2>/dev/null || return 1
    printf '%s\n' "$old_domain"
}

preflight_vision_artifacts() {
    VISION_PREVIOUS_DOMAIN=''
    VISION_OWNED_LINEAGE=''
    local name file hook old_domain='' nginx_domain=''
    for name in vision vision-acme; do
        file="/etc/nginx/sites-available/$name.conf"
        if [[ -e "$file" || -L "$file" ]]; then
            [[ -f "$file" && ! -L "$file" && "$(head -n1 "$file")" == '# Managed by 3x-ui Auto Nginx: Vision' &&
               "$(stat -c '%u:%g:%a' "$file")" == '0:0:644' ]] || { msg_err "Unowned Vision artifact: $file"; return 1; }
        fi
        file="/etc/nginx/sites-enabled/$name.conf"
        if [[ -e "$file" || -L "$file" ]]; then
            [[ -L "$file" && "$(readlink "$file")" == "/etc/nginx/sites-available/$name.conf" ]] || {
                msg_err "Unowned Vision link: $file"; return 1;
            }
        fi
    done
    if [[ -f /etc/nginx/sites-available/vision.conf || -f /etc/nginx/sites-available/vision-acme.conf ]]; then
        nginx_domain=$(python3 "$PANEL_STAGE/managed-vision.py" --preflight-nginx \
            /etc/nginx/sites-available/vision.conf /etc/nginx/sites-available/vision-acme.conf) || {
            msg_err 'Modified/unrecognized Vision nginx configuration; deployment preserved.'; return 1;
        }
    fi
    hook=/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision
    if [[ -e "$hook" || -L "$hook" ]]; then
        if old_domain=$(previous_vision_hook_domain "$hook"); then
            [[ -z "$nginx_domain" || "$old_domain" == "$nginx_domain" ]] || { msg_err 'Vision hook/nginx domains differ.'; return 1; }
            VISION_PREVIOUS_DOMAIN=$old_domain
        elif [[ ${INSTALL_VISION:-n} == y ]]; then
            msg_err 'Unowned Vision deploy-hook; deployment preserved.'
            return 1
        fi
    fi
    if [[ "${INSTALL_VISION:-n}" == y ]] &&
       [[ -e "/etc/letsencrypt/live/$vision_domain" || -L "/etc/letsencrypt/live/$vision_domain" ||
          -e "/etc/letsencrypt/archive/$vision_domain" || -L "/etc/letsencrypt/archive/$vision_domain" ||
          -e "/etc/letsencrypt/renewal/$vision_domain.conf" || -L "/etc/letsencrypt/renewal/$vision_domain.conf" ]]; then
        [[ "$VISION_PREVIOUS_DOMAIN" == "$vision_domain" && "$nginx_domain" == "$vision_domain" &&
           -f /etc/nginx/sites-available/vision.conf && -f /etc/nginx/sites-available/vision-acme.conf ]] || {
            msg_err "$(ui_text 'For Vision domain %s, an existing certificate or configuration on this server cannot be safely used by the installer. Your data is unchanged. Choose a different Vision domain or, if you no longer need the certificate, delete it: sudo certbot delete --cert-name %s --non-interactive' \
                'Для домена Vision %s на сервере уже есть сертификат или конфигурация, которые установщик не может безопасно использовать. Данные не изменены. Выберите другой домен Vision или, если сертификат вам не нужен, удалите его: sudo certbot delete --cert-name %s --non-interactive' "$vision_domain" "$vision_domain")"; return 1;
        }
        check_certificate_identity "$vision_domain" && check_webroot_lineage "$vision_domain" || return 1
        VISION_OWNED_LINEAGE=$vision_domain
    fi
}

preflight_integrated_features() {
    local LC_ALL=C
    if [[ "${INSTALL_VISION:-n}" == y ]]; then
        vision_domain=${vision_domain,,}
        valid_hostname "$vision_domain" && [[ "$vision_domain" != "${domain,,}" && "$vision_domain" != "${reality_domain,,}" ]] || {
            msg_err "$(ui_text 'Invalid/conflicting Vision hostname: use a distinct ASCII domain without URL, whitespace or terminal dot.' 'Некорректный или конфликтующий домен Vision: укажите отдельный домен в ASCII без URL, пробелов и точки в конце.')"; return 1;
        }
    fi
    if [[ "${INSTALL_VISION:-n}" == y || "${CREATE_CLIENT:-n}" == y ]]; then
        [[ "$PANEL_TAG" == v3.9.0 || "$PANEL_TAG" == v3.10.0 || "$PANEL_TAG" == v3.10.2 ||
           ( -n "$PANEL_TAG" && "$PANEL_TAG" == "$(verified_panel_release | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])')" ) ]] || {
            msg_err "$(ui_text 'Vision and initial client require the verified baseline or historical 3X-UI v3.9.0/v3.10.0/v3.10.2; select N with other versions.' 'Для Vision и первоначального клиента нужна проверенная базовая версия или 3X-UI v3.9.0/v3.10.0/v3.10.2; с другими версиями выберите N.')"; return 1;
        }
    fi
    if [[ "${INSTALL_VISION:-n}" == y || "${CREATE_CLIENT:-n}" == y || "${INSTALL_WARP_RU:-n}" == y ]]; then
        # Reuse the existing authenticated local HTTPS/CSRF implementation.
        AWG_HELPER="$PANEL_STAGE/managed-amneziawg.py"
        [[ -s $AWG_HELPER ]] || return 1
    fi
    preflight_vision_artifacts || return 1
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

install_vision() {
    VISION_RESULT=failed_rolled_back
    local new_lineage=0 result=0 vision_output='' hook=/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision vision_port fallback_port vision_stage='rendering ACME configuration' vision_exit=1
    make_port vision_port fallback_port || return 1
    VISION_RESULT=failed_unverified
    [[ -e "/etc/letsencrypt/live/$vision_domain" || -e "/etc/letsencrypt/renewal/$vision_domain.conf" ]] || new_lineage=1
    if (( ! new_lineage )) && [[ "${VISION_OWNED_LINEAGE:-}" != "$vision_domain" ]]; then
        VISION_RESULT=failed_rolled_back
        msg_warn 'Existing Vision lineage was not approved by project ownership preflight; preserved.'
        return 1
    fi
    if manage_cover_sites publish --roles vision &&
       ( tree=$(mktemp -d) || exit 1
         trap 'rm -rf -- "$tree"' EXIT
         cp -a -- /etc/nginx "$tree/nginx" &&
         python3 "$PANEL_STAGE/managed-vision.py" --render-acme "$vision_domain" > "$tree/nginx/sites-available/vision-acme.conf" &&
         chmod 0644 "$tree/nginx/sites-available/vision-acme.conf" &&
         ln -s /etc/nginx/sites-available/vision-acme.conf "$tree/nginx/sites-enabled/vision-acme.conf" &&
         test_install_nginx "$tree/nginx" sites-enabled/vision-acme.conf &&
         cp -a -- "$tree/nginx/sites-available/vision-acme.conf" /etc/nginx/sites-available/ &&
         cp -a -- "$tree/nginx/sites-enabled/vision-acme.conf" /etc/nginx/sites-enabled/ ) &&
       { vision_stage='reloading ACME nginx'; systemctl reload nginx; } &&
       { vision_stage='issuing/checking Vision certificate'; if (( new_lineage )); then
             issue_install_certificate "$vision_domain";
         else check_webroot_lineage "$vision_domain";
         fi; } &&
       { vision_stage='installing Vision renewal hook'; render_vision_hook "$vision_domain" > "$hook" && chown root:root "$hook" && chmod 0755 "$hook" && bash -n "$hook"; } &&
       { vision_stage='configuring Vision inbound/nginx/HTTPS'; vision_output=$(printf '%s\0%s' "$config_username" "$config_password" | python3 "$PANEL_STAGE/managed-vision.py" "$AWG_HELPER" \
           "$domain" "$panel_path" "$vision_domain" "$vision_port" "$fallback_port" "${emoji_flag:-🌐}"); }; then
        VISION_RESULT=configured
        return 0
    else
        vision_exit=$?
    fi
    if [[ -n "$vision_output" ]]; then
        VISION_RESULT=$(printf '%s' "$vision_output" | python3 -c 'import json,sys; print(json.load(sys.stdin)["status"])') || VISION_RESULT=failed_unverified
    elif [[ "$vision_stage" == 'configuring Vision inbound/nginx/HTTPS' ]]; then
        # No result after entering the API helper cannot establish rollback.
        VISION_RESULT=failed_unverified
    else
        # Failure before API changes; only newly owned webroot/hook artifacts exist.
        VISION_RESULT=failed_rolled_back
    fi
    if [[ "$VISION_RESULT" == failed_rolled_back || "$VISION_RESULT" == conflict ]]; then
        manage_cover_sites rollback-vision || result=1
        rm -f "$hook" || result=1
        rm -f /etc/nginx/sites-enabled/vision-acme.conf /etc/nginx/sites-available/vision-acme.conf || result=1
        if (( new_lineage )) && [[ -e "/etc/letsencrypt/live/$vision_domain" || -e "/etc/letsencrypt/renewal/$vision_domain.conf" ]]; then
            certbot delete --cert-name "$vision_domain" --non-interactive || result=1
        fi
    else
        msg_warn "$(ui_text 'Vision rollback is unverified; retained certificate and managed renewal artifacts for inspection.' 'Откат Vision не подтверждён; сертификат и управляемые файлы продления сохранены для проверки.')"
    fi
    nginx -t && systemctl reload nginx && check_installation || result=1
    if (( result != 0 )) || [[ "$VISION_RESULT" == conflict ]]; then VISION_RESULT=failed_unverified; fi
    msg_warn "Vision failed during $vision_stage (exit $vision_exit): rollback=$VISION_RESULT"
    return 1
}

install_security() {
    local output values
    F2BAN_RESULT=failed_unverified APT_RESULT=failed_unverified
    output=$(python3 "$PANEL_STAGE/managed-security.py")
    values=$(printf '%s' "$output" | python3 -c 'import json,sys; r=json.load(sys.stdin); print(r["fail2ban"],r["apt"])') || return 1
    read -r F2BAN_RESULT APT_RESULT <<< "$values"
    case "$F2BAN_RESULT" in configured|preserved|failed_rolled_back) ;; *) F2BAN_RESULT=failed_unverified ;; esac
    case "$APT_RESULT" in configured|failed_rolled_back) ;; *) APT_RESULT=failed_unverified ;; esac
    printf '%s' "$output" | python3 -c 'import json,sys; [print("[!] "+w) for w in json.load(sys.stdin)["warnings"]]'
    [[ ( "$F2BAN_RESULT" == configured || "$F2BAN_RESULT" == preserved ) &&
       "$APT_RESULT" == configured && "${DOT_RESULT:-not_requested}" == configured ]]
}

install_initial_client() {
    CLIENT_RESULT=failed_unverified
    CLIENT_OUTPUT=$(printf '%s\0%s' "$config_username" "$config_password" | python3 "$PANEL_STAGE/managed-client.py" \
        "$AWG_HELPER" "$domain" "$panel_path") || return 1
    CLIENT_RESULT=configured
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

recover_pending_restore() (
    local pending=$1 helper=/usr/local/bin/x-ui-backup stage=''
    trap '[[ -z "$stage" ]] || rm -rf -- "$stage"' EXIT
    if ! { backup_helper_path_safe &&
        [[ -f "$helper" && ! -L "$helper" && $(stat -c '%u:%g:%a' "$helper") == 0:0:755 ]] &&
        bash -n "$helper" && [[ $(bash "$helper" capabilities recover-restore) == restore-recovery:3 ]]; }; then
        if pin_project_source && stage=$(mktemp -d /run/xui-restore-recovery.XXXXXXXX) &&
            curl -q -fsSL --connect-timeout 10 --max-time 30 "$GITHUB_RAW/assets/backup/x-ui-backup.sh" -o "$stage/x-ui-backup.sh" &&
            bash -n "$stage/x-ui-backup.sh" &&
            [[ $(bash "$stage/x-ui-backup.sh" capabilities recover-restore) == restore-recovery:3 ]]; then
            helper="$stage/x-ui-backup.sh"
        else
            msg_err "$(ui_text 'Restore recovery helper unavailable. Changes are blocked. Keep the journal %s and rollback snapshot. Retry from SSH with the current manager.' 'Компонент восстановления Restore недоступен. Изменения заблокированы. Сохраните журнал %s и снимок отката. Повторите попытку из SSH с актуальным менеджером.' "$pending")" >&2
            exit 1
        fi
    fi
    if XUI_RESTORE_LANG="$UI_LANG" bash "$helper" recover-restore; then
        msg_warn "$(ui_text 'Run the requested command again.' 'Запустите нужную команду повторно.')" >&2
    fi
    # The original stack operation must be requested again after recovery.
    exit 1
)

main() {
    local INSTALL_ACME_ACCOUNT=''
    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_title "$(ui_text 'INSTALLATION' 'УСТАНОВКА')"
    ui_text '\n  Domains\n\n' '\n  Домены\n\n'
    validate_domains || exit 1
    ui_text '\n  Security\n\n' '\n  Безопасность\n\n'
    select_security || exit 1
    ui_text '\n  Connections\n\n' '\n  Подключения\n\n'
    select_additional_connections || exit 1
    confirm_destructive_reinstall || exit 1
    ui_text '\n  Cloudflare WARP\n\n' '\n  Cloudflare WARP\n\n'
    select_warp_ru || exit 1
    ui_text '\n  AdGuard Home and DoT\n\n' '\n  AdGuard Home и DoT\n\n'
    select_adguard || exit 1
    INSTALL_AGH_DOT=n
    if [[ "$INSTALL_AGH" == y ]]; then select_dot || exit 1; fi
    ui_text '\n  Client and subscription\n\n' '\n  Клиент и подписка\n\n'
    select_client || exit 1
    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_section "$(ui_text '[1] SYSTEM PREPARATION' '[1] ПОДГОТОВКА СИСТЕМЫ')"
    ui_text '\nPreparing system...\n' '\nПодготовка системы...\n'
    msg_warn "$(ui_text 'Initial full OS upgrade is mandatory; services may restart. A required initial reboot is manual (sudo reboot).' 'Первоначальное полное обновление ОС обязательно; службы могут перезапуститься. При необходимости перезагрузите сервер вручную (sudo reboot).')"
    preflight_base_os || { msg_err "$(ui_text 'Base OS preflight failed; existing deployment was not removed.' 'Предварительная проверка ОС не пройдена; существующая установка не удалена.')"; exit 1; }
    preflight_panel_release || { msg_err "$(ui_text 'Release preflight failed; existing deployment was not removed.' 'Предварительная проверка релиза не пройдена; существующая установка не удалена.')"; exit 1; }
    local -a ports=(sub_port panel_port)
    if [[ ${INSTALL_WS_GRPC:-n} == y ]]; then ports+=(ws_port trojan_port); fi
    make_port "${ports[@]}" mtr_backend_port || exit 1
    preflight_cover_sites || { msg_err "$(ui_text 'Project assets failed validation before cleanup.' 'Проверка ресурсов проекта не пройдена до очистки.')"; exit 1; }
    preflight_amneziawg || { msg_err "$(ui_text 'AmneziaWG preflight failed; existing deployment was not removed.' 'Предварительная проверка AmneziaWG не пройдена; существующая установка не удалена.')"; exit 1; }
    preflight_integrated_features || { msg_err "$(ui_text 'Feature preparation stopped before cleanup; see the component error above.' 'Подготовка компонентов остановлена до удаления данных; проверьте ошибку компонента выше.')"; exit 1; }
    prepare_install_acme_account || exit 1
    preflight_xhttp_cdn || { msg_err "$(ui_text 'XHTTP CDN preflight failed; existing deployment was not removed.' 'Предварительная проверка XHTTP CDN не пройдена; существующая установка не удалена.')"; exit 1; }
    setup_swap || { SWAP_RESULT=skipped; SWAP_REASON='setup failed'; }
    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_section "$(ui_text '[2] BASE OS AND DNS' '[2] БАЗОВАЯ ОС И DNS')"
    prepare_base_os || { msg_err "$(ui_text 'OS preparation failed; deployment was not removed, package changes may remain.' 'Подготовка ОС завершилась ошибкой; установка не удалена, но изменения пакетов могли сохраниться.')"; exit 1; }
    prepare_system_dns || { msg_err "$(ui_text 'DNS preparation failed; existing deployment was not removed.' 'Подготовка DNS завершилась ошибкой; существующая установка не удалена.')"; exit 1; }
    local previous_xui_stopped=n
    manage_cover_sites check --from-saved || exit 1
    prepare_awg_reinstall || exit 1
    cleanup_adguard clean-sites || {
        msg_err "$(ui_text 'Previous deployment cleanup failed. The previous panel was retained.' 'Очистка перед переустановкой остановлена. Предыдущая панель сохранена.')"
        if [[ "$previous_xui_stopped" == y ]]; then
            if systemctl start x-ui && systemctl is-active --quiet x-ui; then
                msg_warn "$(ui_text 'Reinstall aborted; previous x-ui is active and its configuration retained. AdGuard Home may require inspection.' 'Переустановка прервана; прежний x-ui работает, его конфигурация сохранена. Может потребоваться проверка AdGuard Home.')"
            else
                msg_warn "$(ui_text 'Reinstall aborted; previous x-ui could not be confirmed active. Configuration retained; recover manually with sudo systemctl start x-ui. AdGuard Home may require inspection.' 'Переустановка прервана; работа прежнего x-ui не подтверждена. Конфигурация сохранена; восстановите службу вручную: sudo systemctl start x-ui. Может потребоваться проверка AdGuard Home.')"
            fi
        fi
        exit 1
    }
    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_section "$(ui_text '[3] STACK, DEPENDENCIES AND NETWORK' '[3] СТЕК, ЗАВИСИМОСТИ И СЕТЬ')"
    clean_previous_install || { msg_err "$(ui_text 'Previous deployment cleanup failed (exit %s). See the cause above; installation stopped.' 'Удаление прежней установки завершилось ошибкой (exit %s). См. причину выше; установка остановлена.' "$?")"; exit 1; }
    install_packages || { msg_err "$(ui_text 'Dependency setup failed.' 'Не удалось установить зависимости.')"; exit 1; }
    setup_firewall || { msg_err "$(ui_text 'Firewall setup failed.' 'Не удалось настроить firewall.')"; exit 1; }
    get_server_ip || { msg_err "$(ui_text 'VPS IP detection failed (exit %s). See the cause above; installation stopped.' 'Не удалось определить IP VPS (exit %s). См. причину выше; установка остановлена.' "$?")"; exit 1; }
    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_section "$(ui_text '[4] TLS CERTIFICATES' '[4] СЕРТИФИКАТЫ TLS')"
    setup_acme_http || { msg_err "$(ui_text 'ACME HTTP setup failed.' 'Не удалось настроить HTTP для ACME.')"; exit 1; }
    get_ssl_certs || { msg_err "$(ui_text 'Webroot certificate setup failed.' 'Не удалось получить или настроить сертификаты через webroot.')"; exit 1; }

    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_section "$(ui_text '[5] 3X-UI, PROTOCOLS AND NGINX' '[5] 3X-UI, ПРОТОКОЛЫ И NGINX')"
    install_panel || { msg_err "$(ui_text '3X-UI installation failed (exit %s). See the cause above; installation stopped.' 'Установка 3X-UI завершилась ошибкой (exit %s). См. причину выше; установка остановлена.' "$?")"; exit 1; }

    install_fake_site || { msg_err "$(ui_text 'Cover site download/setup failed (exit %s). See the cause above; installation stopped.' 'Загрузка или настройка сайта прикрытия завершилась ошибкой (exit %s). См. причину выше; установка остановлена.' "$?")"; exit 1; }
    configure_nginx || { msg_err "$(ui_text 'nginx configuration failed (exit %s). See the cause above; installation stopped.' 'Настройка nginx завершилась ошибкой (exit %s). См. причину выше; установка остановлена.' "$?")"; exit 1; }
    configure_xui_db || { msg_err "$(ui_text '3X-UI database configuration failed (exit %s). See the cause above; installation stopped.' 'Настройка базы 3X-UI завершилась ошибкой (exit %s). См. причину выше; установка остановлена.' "$?")"; exit 1; }
    install_clash_sub || { msg_err "$(ui_text 'Clash template download/setup failed (exit %s). See the cause above; installation stopped.' 'Загрузка или настройка шаблона Clash завершилась ошибкой (exit %s). См. причину выше; установка остановлена.' "$?")"; exit 1; }
    install_diagnostics || { msg_err "$(ui_text 'Diagnostics download/setup failed (exit %s). See the cause above; installation stopped.' 'Загрузка или настройка диагностики завершилась ошибкой (exit %s). См. причину выше; установка остановлена.' "$?")"; exit 1; }
    tune_system
    install_backup_tool || { msg_err "$(ui_text 'Backup tool setup failed (exit %s). See the cause above; installation stopped.' 'Установка утилиты Backup завершилась ошибкой (exit %s). См. причину выше; установка остановлена.' "$?")"; exit 1; }
    setup_certificate_renewal || { msg_err "$(ui_text 'Certificate renewal setup failed.' 'Не удалось настроить продление сертификатов.')"; exit 1; }

    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_section "$(ui_text '[6] CORE HEALTH CHECK' '[6] ПРОВЕРКА ОСНОВНОГО СТЕКА')"
    if ! systemctl is-enabled --quiet x-ui; then
        systemctl daemon-reload && systemctl enable x-ui.service || { msg_err "$(ui_text '3X-UI service enablement failed (exit %s). Installation stopped.' 'Не удалось включить службу 3X-UI (exit %s). Установка остановлена.' "$?")"; exit 1; }
    fi
    x-ui restart || { msg_err "$(ui_text '3X-UI restart failed (exit %s). Installation stopped.' 'Перезапуск 3X-UI завершился ошибкой (exit %s). Установка остановлена.' "$?")"; exit 1; }
    check_installation || { msg_err "$(ui_text 'Installation failed mandatory health checks.' 'Установка не прошла обязательные проверки работоспособности.')"; exit 1; }
    DNS_FINALIZED=y  # Core is ready; later optional failures must not undo working DNS.

    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_section "$(ui_text '[7] OPTIONAL COMPONENTS' '[7] ДОПОЛНИТЕЛЬНЫЕ КОМПОНЕНТЫ')"
    local install_result=0 metadata_complete=0
    VISION_RESULT=not_requested
    CLIENT_RESULT=not_requested
    if [[ "${INSTALL_VISION:-n}" == y ]]; then
        install_vision || install_result=1
    fi
    AWG_RESULT=not_requested
    if [[ "${INSTALL_AWG:-n}" == y ]]; then
        install_amneziawg || install_result=1
    fi
    AGH_RESULT=not_requested
    XHTTP_CDN_RESULT=not_requested
    if [[ ${INSTALL_XHTTP_CDN:-n} == y ]]; then
        install_xhttp_cdn || install_result=1
    fi
    if [[ "$INSTALL_AGH" == y ]]; then
        install_adguard || install_result=1
    fi
    # Fail2ban and APT are independent of the earlier DoT result.
    if [[ "${INSTALL_SECURITY:-n}" == y ]]; then
        install_security || install_result=1
    fi
    WARP_RESULT=not_requested
    if [[ "${INSTALL_WARP_RU:-n}" == y ]]; then
        install_warp_ru || install_result=1
    fi
    if [[ "${CREATE_CLIENT:-n}" == y ]]; then
        # A retained unverified Vision inbound may lack its public SNI route.
        if [[ "$VISION_RESULT" != failed_unverified ]] && check_installation; then
            install_initial_client || install_result=1
        else
            install_result=1
            CLIENT_RESULT=failed_unverified
        fi
    fi
    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_section "$(ui_text '[8] FINAL CHECK' '[8] ФИНАЛЬНАЯ ПРОВЕРКА')"
    CORE_RESULT=configured
    if [[ "${INSTALL_SECURITY:-n}${INSTALL_VISION:-n}${INSTALL_AWG:-n}${INSTALL_AGH:-n}${CREATE_CLIENT:-n}${INSTALL_XHTTP_CDN:-n}${INSTALL_WARP_RU:-n}" != nnnnnnn ]]; then
        if ! check_installation; then CORE_RESULT=failed_unverified; install_result=1; fi
    fi
    if [[ "$CORE_RESULT" == configured ]]; then
        if ! check_fresh_https login; then
            msg_err "$(ui_text 'Panel login page not verified over HTTPS. Check x-ui and nginx.' 'Страница входа в панель не подтверждена по HTTPS. Проверьте x-ui и nginx.')"
            CORE_RESULT=failed_unverified
            install_result=1
        fi
        local role
        for role in panel reality vision; do
            [[ $role != vision || $VISION_RESULT == configured ]] || continue
            if ! check_fresh_https "$role"; then
                msg_warn "$(ui_text 'Cover site %s not verified over HTTPS.' 'Сайт прикрытия %s не подтверждён по HTTPS.' "$role")"
                install_result=1
            fi
        done
    fi
    if [[ "$CORE_RESULT" == configured ]]; then
        local compatible=1 outcome
        for outcome in "${DOT_RESULT:-not_requested}" "${F2BAN_RESULT:-not_requested}" "${APT_RESULT:-not_requested}" \
            "$VISION_RESULT" "$AWG_RESULT" "$AGH_RESULT" "$XHTTP_CDN_RESULT"; do
            case "$outcome" in
                not_requested|configured|preserved|installed|failed_unchanged|failed_rolled_back) ;;
                *) compatible=0 ;;
            esac
        done
        # WARP's plain failed is confined to the path before a template save.
        case "$WARP_RESULT" in not_requested|configured|failed|failed_rolled_back) ;; *) compatible=0 ;; esac
        if write_managed_state "$compatible"; then
            metadata_complete=$compatible
        else
            msg_err "$(ui_text 'Managed-state could not be recorded; core data retained.' 'Не удалось записать сведения об управляемой установке; данные основного стека сохранены.')"
            install_result=1
        fi
        # The Backup helper is already installed from PROJECT_REF. Keep its shell state private.
        ( . /usr/local/bin/x-ui-backup && tune_conntrack ) ||
            msg_warn 'Conntrack: shared tuning helper could not run.'
    fi
    show_results "$install_result" "$metadata_complete"
    finish_initial_reboot "$install_result" || install_result=1
    if [[ $install_result == 0 && ${UI_INTERACTIVE:-0} == 1 && -t 0 && -t 1 ]]; then
        vpm_after_install
    fi
    return "$install_result"
}


# The flag requests verified Host IDs and maintenance metadata for this health-checked fresh install.
write_managed_state() {
    [[ ${CORE_RESULT:-} == configured && ${PROJECT_SOURCE_SHA:-} =~ ^[0-9a-f]{40}$ ]] || return 1
    python3 - "$XUIDB" "$PROJECT_SOURCE_SHA" "$domain" "$reality_domain" \
        "${1:-0}" "${PANEL_STAGE:-}" "${INSTALL_AGH_DOT:-n}" "${INSTALL_SECURITY:-n}" \
        "${VISION_RESULT:-not_requested}" "${AWG_RESULT:-not_requested}" "${AGH_RESULT:-not_requested}" "${XHTTP_CDN_RESULT:-not_requested}" \
        3< <(printf '%s\0' "${diag_path:-}" "${diag_token:-}" "${mtr_backend_port:-}") <<'PYSTATE'
import json, os, pathlib, sqlite3, tempfile, sys
path,revision,panel,reality,compatible,stage,dot,security,vision_result,awg_result,agh_result,cdn_result=sys.argv[1:]
roles={}; vision=None; cdn=None
with sqlite3.connect('file:'+path+'?mode=ro',uri=True) as db:
    settings=dict(db.execute('SELECT key,value FROM settings'))
    for key,name in (('webCertFile','fullchain.pem'),('webKeyFile','privkey.pem'),('subCertFile','fullchain.pem'),('subKeyFile','privkey.pem')):
        if settings.get(key)!='/root/cert/'+panel+'/'+name: raise ValueError('Panel TLS relationship differs')
    columns={r[1] for r in db.execute('PRAGMA table_info(inbounds)')}
    share=','.join(name if name in columns else "''" for name in ('share_addr_strategy','share_addr'))
    rows=db.execute('SELECT id,protocol,listen,port,stream_settings,'+share+' FROM inbounds').fetchall()
    def single(role,predicate,*,optional=False):
        found=[r for r in rows if predicate(r,json.loads(r[4] or '{}'))]
        if optional and not found: return None
        if len(found)!=1: raise ValueError('Ambiguous installed role: '+role)
        roles[role]=found[0][0]
        return json.loads(found[0][4] or '{}')
    single('reality',lambda r,s:r[1:4]==('vless','127.0.0.1',8443) and s.get('security')=='reality' and
           s.get('realitySettings',{}).get('serverNames')==[reality] and s.get('realitySettings',{}).get('target')=='127.0.0.1:9443')
    for role,proto,network in (('ws','vless','ws'),('grpc','trojan','grpc')):
        single(role,lambda r,s,proto=proto,network=network:r[1]==proto and r[2]=='127.0.0.1' and
               s.get('network')==network and s.get('security')=='none',optional=True)
    single('xhttp',lambda r,s:r[1:4]==('vless','/dev/shm/uds2023.sock,0666',0) and s.get('network')=='xhttp' and s.get('xhttpSettings',{}).get('mode')=='stream-up')
    hy=single('hysteria2',lambda r,s:r[1]=='hysteria' and r[3]==443)
    masq=hy.get('hysteriaSettings',{}).get('masquerade')
    if not isinstance(masq,dict) or masq.get('type')!='proxy': raise ValueError('Installed Hysteria2 cover requires proxy mode')
    if masq.get('url')!='unix:/run/3x-ui-hysteria-cover.sock': raise ValueError('Unexpected installed Hysteria2 cover backend')
    if masq.get('rewriteHost',False) is not False: raise ValueError('Installed Hysteria2 cover must preserve Host')
    if hy.get('tlsSettings',{}).get('serverName')!=reality: raise ValueError('Unexpected installed Hysteria2 SNI')
    if vision_result=='configured':
        stream=single('vision',lambda r,s:r[1]=='vless' and r[2]=='127.0.0.1' and s.get('security')=='tls')
        vision=stream['tlsSettings']['serverName']
    if awg_result=='configured':
        single('amneziawg',lambda r,s:r[1:4]==('amneziawg','0.0.0.0',8443) and r[5:]==('custom',panel))
    if cdn_result=='configured':
        stream=single('xhttp_cdn',lambda r,s:r[1]=='vless' and r[2]=='127.0.0.1' and s.get('network')=='xhttp' and
                      s.get('security')=='none' and s.get('xhttpSettings',{}).get('mode')=='packet-up')
        row=next(r for r in rows if r[0]==roles['xhttp_cdn'])
        db.row_factory=sqlite3.Row
        hosts=db.execute('SELECT * FROM hosts WHERE inbound_id=?',(row[0],)).fetchall()
        if len(hosts)!=1: raise ValueError('Ambiguous XHTTP CDN Host')
        cdn=dict(port=row[3],path=stream['xhttpSettings']['path'],host=dict(hosts[0]),
                 snippet=pathlib.Path('/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf').read_text())
    for role,iid in roles.items():
        if role!='amneziawg' and not db.execute('SELECT 1 FROM hosts WHERE inbound_id=? AND address=? AND port=443',
                (iid,vision if role=='vision' else reality if role=='hysteria2' else panel)).fetchone(): raise ValueError('Missing Host relationship: '+role)
    if compatible == '1':
        identities = json.loads((pathlib.Path(stage)/'core-roles.json').read_text())
        if vision_result == 'configured':
            identities['vision'] = json.loads((pathlib.Path(stage)/'vision-role.json').read_text())
        host_roles = {}
        if set(identities) != set(roles) - {'amneziawg','xhttp_cdn'}:
            raise ValueError('Created Host roles differ from installed roles')
        for role, (iid, hid) in identities.items():
            if roles[role] != iid or not db.execute('SELECT 1 FROM hosts WHERE id=? AND inbound_id=?',(hid,iid)).fetchone():
                raise ValueError('Created Host relationship differs: '+role)
            host_roles[role] = hid
if agh_result=='installed':
    if json.loads(pathlib.Path('/opt/AdGuardHome/managed.json').read_text()).get('domain')!=panel:
        raise ValueError('AGH domain relationship differs')
state=dict(format=1,layout='nginx-stream-v1',installed_by='source@'+revision,source_ref=revision,
           domains=dict(panel=panel,reality=reality,vision=vision),inbound_roles=roles,
           features=dict(adguard=agh_result=='installed',vision=vision_result=='configured',amneziawg=awg_result=='configured'))
if compatible == '1':
    with os.fdopen(3, 'rb') as params:
        diag_path, token, port, _ = params.read().decode().split('\0')
    state.update(update_contract=1, host_roles=host_roles,
                 diagnostics=dict(diag_path=diag_path,diag_token=token,mtr_backend_port=int(port)),
                 install_options=dict(adguard_dot=dot=='y',security=security=='y'))
if cdn is not None:
    state['xhttp_cdn']=cdn
    state['features']['xhttp_cdn']=True
directory=pathlib.Path(path).parent;target=directory/'auto-nginx-managed.json'
if directory.is_symlink() or directory.stat().st_uid!=0 or directory.stat().st_mode&0o022:
    raise ValueError('Unsafe managed-state directory')
if target.is_symlink() or (target.exists() and (not target.is_file() or target.stat().st_uid!=0)):
    raise ValueError('Unsafe managed-state target')
fd,name=tempfile.mkstemp(prefix='.managed-',dir=directory)
try:
    with os.fdopen(fd,'w') as out:
        os.fchmod(out.fileno(),0o600);os.fchown(out.fileno(),0,0)
        json.dump(state,out);out.write('\n');out.flush();os.fsync(out.fileno())
    os.replace(name,target)
finally:
    if os.path.exists(name):os.unlink(name)
PYSTATE
}

# Resolve mutable sources once and compare this script before fetching code.
# A release asset differs from source only in the two stamped metadata values.
pin_project_source() {
    local revision=$PROJECT_REF temporary response
    if [[ ! "$revision" =~ ^[a-fA-F0-9]{40}$ ]]; then
        if ! response=$(curl -q -fsSL --connect-timeout 10 --max-time 30 "https://api.github.com/repos/xPROMSx/3x-ui-auto-nginx/commits/$revision"); then
            return 69
        fi
        revision=$(printf '%s' "$response" | python3 -c 'import json,re,sys; value=json.load(sys.stdin)["sha"]; print(value) if isinstance(value,str) and re.fullmatch("[0-9a-f]{40}",value) else sys.exit("Invalid project source revision")') || return 1
    fi
    temporary=$(mktemp -d) || return 1
    if ! curl -q -fsSL --connect-timeout 10 --max-time 30 \
        "${GITHUB_RAW%/*}/$revision/x-ui-latest.sh" -o "$temporary/source"; then
        rm -rf "$temporary"
        return 69
    fi
    if ! LC_ALL=C sed -E \
        -e 's/^(PROJECT_REF="\$\{XUI_AUTO_REF:-)[0-9a-f]{40}(\}")$/\1main\2/' \
        -e "s/^(MANAGER_VERSION=')$PROJECT_STABLE_TAG_PATTERN'$/\1(dev)'/" \
        "${BASH_SOURCE[0]}" > "$temporary/actual" ||
       ! cmp -s "$temporary/source" "$temporary/actual"; then
        rm -rf -- "$temporary"
        msg_err 'Installer differs from selected source revision; download a matching installer and retry.'
        return 1
    fi
    rm -rf -- "$temporary"
    PROJECT_SOURCE_SHA=${revision,,}
    PROJECT_REF=$PROJECT_SOURCE_SHA
    configure_project_source
}

backup_helper_compatible() {
    local helper=${1:-/usr/local/bin/x-ui-backup} status=0
    backup_helper_path_safe || return 1
    [[ -f "$helper" && ! -L "$helper" && $(stat -c '%u:%g:%a' "$helper") == 0:0:755 ]] || return 1
    bash -n "$helper" && [[ $(bash "$helper" capabilities) == 'xui-backup:1 inspect backup-json lock-fd9' ]] || return 1
    [[ $(bash "$helper" capabilities recover-restore) == restore-recovery:3 ]] || return 1
    # Functional contention probe: a version string alone does not prove locking.
    bash "$helper" lock-check 9>&- >/dev/null 2>&1 || status=$?
    [[ $status == 75 ]] || return 1
    bash "$helper" lock-check
}

prepare_backup_helper() {
    backup_helper_path_safe || return 1
    local installed_ok=0 status=0
    backup_helper_compatible && installed_ok=1
    if [[ -z ${PROJECT_SOURCE_SHA:-} || $PROJECT_SOURCE_SHA != "${PROJECT_REF:-}" ]]; then
        pin_project_source || status=$?
        if (( status )); then
            if (( status == 69 && installed_ok )); then
                msg_warn "$(ui_text 'Cannot check Backup helper updates; using the installed compatible version.' 'Не удалось проверить обновления Backup-helper; используется установленная совместимая версия.')"
                return 0
            fi
            return "$status"
        fi
    fi
    status=0
    install_backup_tool optional || status=$?
    if (( status == 69 && installed_ok )); then
        msg_warn "$(ui_text 'Cannot download Backup helper; using the installed compatible version.' 'Не удалось загрузить Backup-helper; используется установленная совместимая версия.')"
        return 0
    fi
    (( status == 0 )) || return "$status"
    backup_helper_compatible || { msg_err 'Backup helper protocol verification failed.'; return 1; }
}

backup_list() {
    local archive size timestamp number=0 entry
    local -a found=()
    BACKUP_CHOICES=()
    for archive in /var/backups/x-ui/*.tar.gz; do
        [[ -f "$archive" && ! -L "$archive" ]] || continue
        timestamp=$(stat -c %Y -- "$archive") || return 1
        found+=("$timestamp"$'\t'"$archive")
    done
    # Newest file time (the date shown) first, equal times by name descending: names hold the UTC
    # creation time. Restore takes archive [N] from this same array, so the numbers match the list.
    if (( ${#found[@]} )); then
        while IFS= read -r -d '' entry; do BACKUP_CHOICES+=("${entry#*$'\t'}"); done \
            < <(printf '%s\0' "${found[@]}" | LC_ALL=C sort -z -t $'\t' -k1,1nr -k2r)
    fi
    if [[ ${UI_INTERACTIVE:-0} == 1 ]]; then
        ui_title "$(ui_text 'BACKUP LIST' 'СПИСОК РЕЗЕРВНЫХ КОПИЙ')"
        ui_text '  Archives found: %d\n' '  Найдено архивов: %d\n' "${#BACKUP_CHOICES[@]}"
    fi
    for archive in "${BACKUP_CHOICES[@]}"; do
        number=$((number+1))
        size=$(stat -c %s -- "$archive") || return 1
        timestamp=$(date -u -r "$archive" '+%Y-%m-%d %H:%M UTC') || return 1
        if [[ ${UI_INTERACTIVE:-0} == 1 ]]; then
            printf '\n  [%d] %s\n' "$number" "$timestamp"
            ui_text '      Size: %s\n      File: ' '      Размер: %s\n      Файл: ' "$(ui_size "$size")"
            printf '%q\n' "${archive##*/}"
        else
            ui_text '%d. %q  %s  %s bytes\n' '%d. %q  %s  %s байт\n' "$number" "$archive" "$timestamp" "$size"
        fi
    done
    (( number )) || ui_text 'No backups in /var/backups/x-ui.\n' 'В /var/backups/x-ui нет резервных копий.\n'
    if [[ ${UI_INTERACTIVE:-0} == 1 ]]; then
        printf '\n'; ui_rule
        ui_text '  Directory: /var/backups/x-ui\n  File dates: UTC\n' '  Каталог: /var/backups/x-ui\n  Даты файлов: UTC\n'
        ui_text '  Listing does not verify archive integrity.\n' '  Просмотр списка не проверяет целостность архивов.\n'
        ui_rule
    fi
}

backup_metadata() {
    ui_title "$(ui_text 'RESTORE / SELECTED ARCHIVE' 'ВОССТАНОВЛЕНИЕ / ВЫБРАННЫЙ АРХИВ')"
    # Only the existing inspect result is rendered; no archive/code is opened here.
    python3 -c '
import datetime, json, pathlib, sys
data=json.load(sys.stdin)
ru=sys.argv[1]=="ru"
def safe(value):
    return "".join(c if c.isprintable() else c.encode("unicode_escape").decode("ascii") for c in str(value))
def row(en,rus,value): print("  "+(rus if ru else en)+": "+safe(value))
row("File","Файл",pathlib.Path(sys.argv[2]).name)
if "created" in data:
    created=data["created"]
    try:
        stamp=datetime.datetime.fromisoformat(created.replace("Z","+00:00"))
        if stamp.tzinfo is not None: created=stamp.astimezone(datetime.timezone.utc).strftime("%d.%m.%Y %H:%M UTC")
    except (ValueError,TypeError,AttributeError): pass
    row("Created","Создан",created)
for key,en,rus in (("format_version","Format","Формат"),("os_id","OS","ОС"),
                   ("os_version","OS version","Версия ОС"),("arch","Architecture","Архитектура"),
                   ("x_ui_version","3X-UI","3X-UI"),("xray_version","Xray","Xray")):
    if key in data: row(en,rus,("Backup v"+str(data[key])) if key=="format_version" else data[key])
if "adguard_home" in data:
    value=data["adguard_home"]
    if type(value) is not bool:
        row("AdGuard Home","AdGuard Home",value); sys.exit(0)
    row("AdGuard Home","AdGuard Home",("Да" if value else "Нет") if ru else ("Yes" if value else "No"))
' "$UI_LANG" "$1"
}

prepare_restore_security() {
    [[ -n ${PROJECT_SOURCE_SHA:-} && $PROJECT_SOURCE_SHA == "${PROJECT_REF:-}" ]] || pin_project_source || return 1
    RESTORE_SECURITY_DIR=$(mktemp -d /run/xui-restore-security.XXXXXXXX) || return 1
    [[ $(stat -c '%u:%g:%a' "$RESTORE_SECURITY_DIR") == 0:0:700 ]] || return 1
    curl -q -fsSL --connect-timeout 10 --max-time 30 \
        "$GITHUB_RAW/assets/security/managed.py" -o "$RESTORE_SECURITY_DIR/managed.py" || return 1
    chmod 0600 "$RESTORE_SECURITY_DIR/managed.py" || return 1
    /usr/bin/python3 -I -c 'import ast,sys; ast.parse(open(sys.argv[1]).read())' "$RESTORE_SECURITY_DIR/managed.py"
}

# Early, translated refusal. x-ui-backup repeats the same check in its own preflight before any change;
# exit code 10 means TWPM was found, any other code (including an old helper without the command) continues.
twpm_blocks_restore() {
    local status=0
    bash /usr/local/bin/x-ui-backup telemt-check || status=$?
    (( status == 10 )) || return 1
    ui_refuse "$(ui_text 'Telegram Web Proxy Manager (TWPM) was found on this server. Restore replaces the nginx configuration and would break it. Remove it manually: in the 3X-UI main menu open Telegram Web Proxy Manager, choose "Uninstall Telegram proxy" and answer y when asked whether to delete the certificate. Then run Restore again. After Restore, install TWPM again. The connection link will change after TWPM is installed again. Nothing has been changed on the server so far.' 'На сервере найден Telegram Web Proxy Manager (TWPM). Восстановление заменяет настройки nginx, и его работа нарушилась бы. Удалите его вручную: в главном меню 3X-UI откройте Telegram Web Proxy Manager, выберите «Удалить Telegram-прокси» и на вопрос про сертификат ответьте y (удалить). Затем повторите восстановление. После восстановления переустановите TWPM. После новой установки TWPM ссылка подключения изменится. На данный момент на сервере ничего не изменено.')"
}

post_restore_security() (
    local directory=$1 apt=$2 ufw=$3 apt_code=0 ufw_code=0
    cd / || exit 1
    # Isolated Python ignores cwd, PYTHONPATH and user site packages. No archive code.
    export PATH=/usr/sbin:/usr/bin:/sbin:/bin
    if [[ "$apt" == y ]]; then
        /usr/bin/python3 -I "$directory/managed.py" < /dev/null > "$directory/apt.json" || apt_code=$?
    fi
    if [[ "$ufw" == y ]]; then
        /usr/bin/python3 -I "$directory/managed.py" --enable-ufw < /dev/null > "$directory/ufw.json" || ufw_code=$?
    fi
    /usr/bin/python3 -I - "$directory" "$apt" "$ufw" "$apt_code" "$ufw_code" "${UI_INTERACTIVE:-0}" "${4:-0}" <<'PYSECURITY'
import json, pathlib, sys
directory, apt, ufw, apt_code, ufw_code, interactive, tls_warning = sys.argv[1:]
results = dict(APT='NOT_REQUESTED', Fail2ban='NOT_REQUESTED', UFW='NOT_REQUESTED')
def read(name):
    try:
        value = json.loads((pathlib.Path(directory) / name).read_text())
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}
def warnings(data):
    for warning in data.get('warnings', []):
        if isinstance(warning, str): print('Security warning: ' + ascii(warning))
if apt == 'y':
    data = read('apt.json')
    warnings(data)
    for label, key in (('APT', 'apt'), ('Fail2ban', 'fail2ban')):
        value = data.get(key)
        if key == 'fail2ban' and value == 'preserved':
            results[label] = 'PRESERVED'
        else:
            results[label] = {'configured':'CONFIGURED', 'failed_rolled_back':'FAILED',
                              'failed_unverified':'FAILED_UNVERIFIED'}.get(value, 'FAILED_UNVERIFIED')
    if apt_code != '0' and results['APT'] == 'CONFIGURED' and results['Fail2ban'] in ('CONFIGURED', 'PRESERVED'):
        results['APT'] = results['Fail2ban'] = 'FAILED_UNVERIFIED'
if ufw == 'y':
    data = read('ufw.json')
    warnings(data)
    results['UFW'] = {'configured':'CONFIGURED', 'preserved':'PRESERVED', 'failed':'FAILED',
                      'failed_unverified':'FAILED_UNVERIFIED'}.get(data.get('status'), 'FAILED_UNVERIFIED')
    if ufw_code != '0' and results['UFW'] in ('CONFIGURED', 'PRESERVED'):
        results['UFW'] = 'FAILED_UNVERIFIED'
for key, value in results.items():
    if interactive != '1' or value != 'NOT_REQUESTED': print(key + ': ' + value)
failed = any(v in ('FAILED', 'FAILED_UNVERIFIED') for v in results.values())
if failed:
    state = 'STATE_UNVERIFIED' if 'FAILED_UNVERIFIED' in results.values() else (
        'PARTIAL' if any(v in ('CONFIGURED', 'PRESERVED') for v in results.values()) else 'FAILED')
    print('Security: ' + state)
    print('Restored data retained. Check ufw status verbose, SSH access, and Security services before retrying.')
print('Overall: ' + ('PARTIAL' if failed or tls_warning == '1' else 'SUCCESS'))
sys.exit(1 if failed else 0)
PYSECURITY
)

select_backup_archive() {
    local choice
    backup_list || return 1
    ui_text 'Archive number or absolute path (empty to cancel): ' 'Номер архива или абсолютный путь (пустой ввод — отмена): '
    IFS= read -r choice || return 2
    [[ -n "$choice" ]] || return 2
    if [[ "$choice" =~ ^[0-9]+$ && ${#choice} -lt 8 ]]; then
        (( 10#$choice > 0 && 10#$choice <= ${#BACKUP_CHOICES[@]} )) || { msg_err "$(ui_text 'Invalid archive number.' 'Некорректный номер архива.')"; return 1; }
        archive=${BACKUP_CHOICES[10#$choice-1]}
    elif [[ "$choice" == /* ]]; then archive=$choice
    else msg_err "$(ui_text 'Enter an archive number or absolute path.' 'Укажите номер архива или абсолютный путь.')"; return 1; fi
}

# Use the verified archive, including its WAL. An older helper may lack extraction.
vpm_client_count() (
    local work
    work=$(mktemp -d) || exit 1
    trap 'rm -rf -- "$work"' EXIT
    bash /usr/local/bin/x-ui-backup extract-client-db "$1" "$work/db" >/dev/null || exit 1
    python3 -I - "$work/db/files/etc/x-ui/x-ui.db" <<'PYCOUNT'
from pathlib import Path
import sqlite3, sys
with sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + '?mode=ro', uri=True) as db:
    if db.execute('PRAGMA quick_check').fetchall() == [('ok',)]:
        print(db.execute('SELECT count(*) FROM clients').fetchone()[0])
PYCOUNT
)

backup_action() (
    if [[ "$1" == list ]]; then backup_list; exit $?; fi
    acquire_stack_lock || exit $?
    recover_domain_operation || exit $?
    local action=$1 archive answer apt=n ufw=n RESTORE_SECURITY_DIR='' restore_warning='' selection=0
    trap '[[ -z "$RESTORE_SECURITY_DIR" ]] || rm -rf -- "$RESTORE_SECURITY_DIR"' EXIT
    prepare_backup_helper || exit 1
    if [[ "$action" == backup ]]; then
        local result bytes
        [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_title "$(ui_text 'CREATING BACKUP' 'СОЗДАНИЕ РЕЗЕРВНОЙ КОПИИ')"
        result=$(bash /usr/local/bin/x-ui-backup backup --json) || exit $?
        if [[ ${UI_INTERACTIVE:-0} == 1 ]]; then
            archive=$(printf '%s\n' "$result" | python3 -c 'import json,sys; r=json.load(sys.stdin); r.get("status")=="success" or sys.exit(1); print(r["archive"])') || exit 1
            bytes=$(stat -c %s -- "$archive") || exit 1
            ui_title "$(ui_text 'BACKUP CREATED' 'РЕЗЕРВНАЯ КОПИЯ СОЗДАНА')"
            msg_ok "$(ui_text '  [OK] Archive created and verified' '  [OK] Архив создан и проверен')"
            ui_archive "$archive" "$bytes" "${2:-}" || exit 1
            if [[ ${2:-} == vpm ]]; then
                local count
                if count=$(vpm_client_count "$archive" 2>/dev/null) && [[ $count =~ ^[0-9]+$ ]]; then
                    ui_text '  Clients in archive: %s\n' '  Клиентов в архиве: %s\n' "$count"
                fi
            fi
            ui_rule
        else
            printf '%s\n' "$result" | python3 -c 'import json,sys; r=json.load(sys.stdin); r.get("status")=="success" or sys.exit(1); print(sys.argv[1]+ascii(r["archive"]))' "$(ui_text 'Created archive: ' 'Создан архив: ')" || exit 1
        fi
        exit 0
    fi
    twpm_blocks_restore && exit 1
    select_backup_archive || selection=$?
    case $selection in 2) exit 0 ;; 1) exit 1 ;; esac
    if [[ ${UI_INTERACTIVE:-0} == 1 ]]; then
        local metadata
        metadata=$(bash /usr/local/bin/x-ui-backup inspect "$archive") || exit $?
        printf '%s' "$metadata" | backup_metadata "$archive" || exit $?
    else
        bash /usr/local/bin/x-ui-backup inspect "$archive" || exit $?
    fi
    printf '\n'; msg_inf '  Security'; printf '\n'
    ui_wrap '' "$(ui_text 'Optional Security configures automatic security updates and SSH Fail2ban.\nAutomatic reboot is allowed at 04:38 server time, including with active users.' 'Опция Security настраивает автоматические обновления безопасности и Fail2ban для SSH.\nАвтоматическая перезагрузка разрешена в 04:38 по времени сервера, даже при активных пользователях.')" 76
    ui_text 'Configure automatic security updates and SSH Fail2ban? [y/N] ' 'Настроить автоматические обновления безопасности и Fail2ban для SSH? [y/N] '
    IFS= read -r answer || exit 0
    [[ "$answer" != y && "$answer" != Y ]] || apt=y
    printf '\n'; msg_inf '  UFW'; printf '\n'
    ui_wrap '' "$(ui_text 'Enable UFW with SSH protection after Restore? [y/N] ' 'Включить UFW с защитой доступа по SSH после Restore? [y/N] ')" 76
    ui_wrap '' "$(ui_text '  Yes: try to enable UFW with SSH access on Ubuntu 24.04/26.04.\n  No: add app rules and leave UFW on or off as it was.' '  Yes: на Ubuntu 24.04/26.04 попробуем включить UFW с доступом по SSH.\n  No: добавим правила для приложений и сохраним состояние UFW.')" 76
    printf '  > '
    IFS= read -r answer || exit 0
    [[ "$answer" != y && "$answer" != Y ]] || ufw=y
    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_section "$(ui_text 'WARNING' 'ВНИМАНИЕ')"
    printf '\n'; ui_frame
    ui_wrap '38;5;208' "$(ui_text 'Restore replaces project data on this server: the nginx configuration, the 3x-ui panel and its database, the websites (/var/www/html), project certificates and /root/cert, and AdGuard Home. Any other files in these folders will be deleted. Certificates of other sites are not touched. Trust this archive before continuing.' 'Восстановление заменит данные проекта на этом сервере: настройки nginx, панель 3x-ui с базой, сайты (/var/www/html), сертификаты проекта и /root/cert, AdGuard Home. Всё остальное в этих папках будет удалено. Сертификаты других сайтов не затрагиваются. Продолжайте только с доверенным архивом.')"
    ui_frame
    ui_note 'Type YES to restore: ' 'Для восстановления введите YES: '
    IFS= read -r answer || exit 0
    [[ "$answer" == YES ]] || { ui_text 'Cancelled.\n' 'Отменено.\n'; exit 0; }
    if [[ "$apt" == y || "$ufw" == y ]]; then
        if ! prepare_restore_security; then
            ui_text 'Trusted Security helper unavailable. Continue ordinary Restore without Security? [y/N] ' 'Не удалось подготовить доверенный компонент Security. Продолжить обычный Restore без Security? [y/N] '
            IFS= read -r answer || exit 0
            [[ "$answer" == y || "$answer" == Y ]] || { ui_text 'Cancelled.\n' 'Отменено.\n'; exit 0; }
            apt=n ufw=n
        fi
    fi
    local status=0
    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_title "$(ui_text 'RESTORING BACKUP' 'ВОССТАНОВЛЕНИЕ')"
    {
        restore_warning=$(XUI_RESTORE_WARNING_FD=5 XUI_RESTORE_LANG=${UI_LANG:-en} \
            bash /usr/local/bin/x-ui-backup restore "$archive" 5>&1 1>&6) || status=$?
    } 6>&1
    # The foreground child has exited, including its EXIT cleanup.
    [[ ${UI_INTERACTIVE:-0} != 1 ]] || ui_title "$(ui_text 'RESTORE RESULT' 'РЕЗУЛЬТАТ ВОССТАНОВЛЕНИЯ')"
    if (( status )); then
        printf 'Restore: FAILED (exit %d)\nOverall: FAILED\n' "$status"
        msg_err "$(ui_text 'Restore failed. See the details above before retrying.' 'Ошибка Restore. Перед повтором проверьте сообщение выше.')"
        exit "$status"
    fi
    local tls_warning=0
    if [[ $restore_warning == 'HTTPS: UNVERIFIED'* ]]; then
        tls_warning=1
        printf 'Restore: DATA RESTORED\n'
    else
        printf 'Restore: SUCCESS\n'
    fi
    ui_text '' 'Данные восстановлены.\n'
    trap 'printf "Security: STATE_UNVERIFIED\nOverall: PARTIAL\n" >&2; ui_text "Check UFW, SSH access and Security services. Restored data retained.\n" "Проверьте UFW, доступ по SSH и службы Security. Восстановленные данные сохранены.\n" >&2; exit 130' INT
    trap 'printf "Security: STATE_UNVERIFIED\nOverall: PARTIAL\n" >&2; ui_text "Check UFW, SSH access and Security services. Restored data retained.\n" "Проверьте UFW, доступ по SSH и службы Security. Восстановленные данные сохранены.\n" >&2; exit 143' TERM
    post_restore_security "$RESTORE_SECURITY_DIR" "$apt" "$ufw" "$tls_warning" || status=$?
    if (( status )); then
        msg_warn "$(ui_text 'Restore is partial: restored data retained, but Security is incomplete. Check UFW, SSH access and Security services.' 'Restore завершён частично: данные сохранены, но настройка Security не завершена. Проверьте UFW, доступ по SSH и службы Security.')"
    elif (( ! tls_warning )); then
        ui_complete
    fi
    if [[ -n "$restore_warning" ]]; then msg_warn "$restore_warning"; fi
    exit "$status"
)

run_installation() (
    acquire_stack_lock || exit $?
    recover_domain_operation || exit $?
    check_os
    check_cpu
    parse_installation_args "$@" || exit $?
    # Standalone TWPM terminates TLS on the same socket AUTO needs for SNI.
    local site
    for site in /etc/nginx/conf.d/telemt-web-manager.conf /etc/nginx/sites-enabled/zz-telemt-web-manager.conf; do
        if [[ -f $site ]] && grep -q '^# Managed by telemt-web-manager ' "$site" &&
           grep -Eq '^[[:space:]]*listen[[:space:]]+((0\.0\.0\.0|\[::\]):)?443[[:space:]]+ssl([[:space:]]|;)' "$site"; then
            msg_err "$(ui_text 'Standalone TWPM uses public TCP/443 in %s. AUTO NGINX needs this port for SNI. Install AUTO NGINX first, then use option 4 to install TWPM on a separate unused subdomain.' 'Автономный TWPM использует публичный TCP/443 в %s. AUTO NGINX нужен этот порт для SNI. Сначала установите AUTO NGINX, затем через пункт 4 установите TWPM на отдельный свободный поддомен.' "$site")"
            exit 1
        fi
    done
    [[ -z "$PANEL_VERSION" ]] || _validate_panel_version "$PANEL_VERSION" || exit 1
    initialize_installation
    main
)

prepare_domains_tools() {
    [[ -n ${PROJECT_SOURCE_SHA:-} && $PROJECT_SOURCE_SHA == "${PROJECT_REF:-}" ]] || pin_project_source || return 1
    DOMAINS_STAGE=$(mktemp -d /run/xui-domains.XXXXXXXX) || return 1
    chmod 0700 "$DOMAINS_STAGE" || return 1
    curl -q -fsSL --connect-timeout 10 --max-time 30 "$GITHUB_RAW/assets/domains/managed.py" -o "$DOMAINS_STAGE/managed.py" &&
    curl -q -fsSL --connect-timeout 10 --max-time 30 "$GITHUB_RAW/assets/backup/x-ui-backup.sh" -o "$DOMAINS_STAGE/x-ui-backup.sh" &&
    curl -q -fsSL --connect-timeout 10 --max-time 30 "$GITHUB_RAW/assets/adguard/managed.sh" -o "$DOMAINS_STAGE/adguard.sh" || return 1
    /usr/bin/python3 -I -c 'import ast,sys; ast.parse(open(sys.argv[1]).read())' "$DOMAINS_STAGE/managed.py" &&
        bash -n "$DOMAINS_STAGE/x-ui-backup.sh" && bash -n "$DOMAINS_STAGE/adguard.sh" || return 1
    chmod 0755 "$DOMAINS_STAGE/x-ui-backup.sh" || return 1
    backup_helper_compatible "$DOMAINS_STAGE/x-ui-backup.sh" || return 1
    # A temporary current Backup is used for legacy installs; their installed
    # utility is not replaced before the mandatory full archive is complete.
    {
        printf '#!/usr/bin/env bash\nset -Eeuo pipefail\nexport PATH=/usr/sbin:/usr/bin:/sbin:/bin\nXUIDB=/etc/x-ui/x-ui.db\n'
        printf 'LEGACY_CERTBOT_CRON=%q\n' "$LEGACY_CERTBOT_CRON"
        cat "$DOMAINS_STAGE/adguard.sh"
        local name
        for name in verified_panel_release check_certificate_identity check_webroot_lineage check_no_legacy_certbot_cron check_acme_http \
                    check_certificate_renewal render_certificate_hook check_xray_runtime check_configured_xray_runtime check_installation check_awg_reinstall_owner ui_text msg_err render_adguard_dot render_hysteria_cover; do
            declare -f "$name" || return 1
        done
        cat <<'DOMAIN_CHECKS'
case "$1" in
    baseline) verified_panel_release ;;
    lineage) check_certificate_identity "$2" && check_webroot_lineage "$2" ;;
    render-hook) render_certificate_hook "$2" "$3" ;;
    render-hysteria) render_hysteria_cover "$2" ;;
    render-dot) render_adguard_dot "$2" "$3" "$4" ;;
    hook)
        matched=n
        for variant in current legacy hardened; do
            if cmp -s /etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx <(render_certificate_hook "$2" "$3" "$variant"); then matched=y; break; fi
        done
        [[ "$matched" == y ]] ;;
    health) domain=$2 reality_domain=$3; check_installation maintenance ;;
    adguard) agh_health; printf '%s\n' "$AGH_DNS_READY" ;;
    amneziawg) check_awg_reinstall_owner ;;
    *) exit 2 ;;
esac
DOMAIN_CHECKS
    } > "$DOMAINS_STAGE/checks.sh" || return 1
    chmod 0600 "$DOMAINS_STAGE/managed.py" "$DOMAINS_STAGE/checks.sh" "$DOMAINS_STAGE/adguard.sh" || return 1
    bash -n "$DOMAINS_STAGE/checks.sh"
}

domains_tool() {
    UI_LANG="$UI_LANG" /usr/bin/python3 -I "$DOMAINS_STAGE/managed.py" --checks "$DOMAINS_STAGE/checks.sh" \
        --backup "$DOMAINS_STAGE/x-ui-backup.sh" --source "$PROJECT_SOURCE_SHA" "$@"
}

no_pending_domain_operation() {
    [[ ! -e /var/lib/3x-ui-auto-nginx/change-domains/journal.json &&
          ! -L /var/lib/3x-ui-auto-nginx/change-domains/journal.json &&
          ! -L /var/lib/3x-ui-auto-nginx/change-domains && ! -L /var/lib/3x-ui-auto-nginx ]]
}

# Inspect without taking fd9. Historical Update atomically replaces the journal
# on every transition. Bind confirmation to that file, including its contents.
pending_operation() {
    if no_pending_domain_operation; then echo none; return; fi
    local base=/var/lib/3x-ui-auto-nginx
    if [[ -L $base || -L $base/change-domains || -L $base/change-domains/journal.json ||
          ! -f $base/change-domains/journal.json ]]; then
        echo invalid
        return
    fi
    python3 -I - "$base/change-domains/journal.json" <<'PY' || echo invalid
import hashlib, json, os, re, sys

def invalid(field):
    print("invalid:" + field)
    sys.exit()

def valid_sha256(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)

def nonempty(value):
    return isinstance(value, str) and value.strip()

try:
    with open(sys.argv[1], "rb") as f:
        stamp = os.fstat(f.fileno())
        data = f.read()
    journal = json.loads(data)
except (OSError, ValueError, RecursionError):
    sys.exit(1)
if not isinstance(journal, dict):
    sys.exit(1)
phase = journal.get("phase")
if journal.get("operation") == "update":
    action = "recover"
    if phase == "target_retained":
        action = "close-retained"
    elif phase in ("switching", "rollback", "start_intent", "compare_target"):
        # Historical rollback publishes before.db before reading the file records.
        if not isinstance(journal.get("db"), bool):
            invalid("db")
        files = journal.get("files")
        if not isinstance(files, dict) or not files:
            invalid("files")
        for name, entry in files.items():
            if not name or not isinstance(entry, dict):
                invalid("files")
            kind = entry.get("kind")
            if kind not in ("file", "link", "absent"):
                invalid("files.kind")
            if "member" in entry or "digest" in entry:
                # v3.0.x could reuse a binary from the retained Backup.
                if kind != "file" or not nonempty(entry.get("member")):
                    invalid("files.member")
                if not valid_sha256(entry.get("digest")):
                    invalid("files.digest")
            elif kind != "absent" and not nonempty(entry.get("copy")):
                invalid("files.copy")
        if journal["db"]:
            if not valid_sha256(journal.get("before_sha")):
                invalid("before_sha")
            if phase in ("start_intent", "compare_target") and not valid_sha256(journal.get("stamp")):
                invalid("stamp")
    elif phase not in ("prepared", "draining", "old_ready", "verified", "committed"):
        print("unknown")
        sys.exit()
    print(action, stamp.st_dev, stamp.st_ino, stamp.st_ctime_ns, hashlib.sha256(data).hexdigest(), sep=":")
elif "operation" not in journal and journal.get("format") == 1 and phase in ("prepared", "switching", "committed"):
    print("domains")
else:
    sys.exit(1)
PY
}

recovery_advice() {
    local join=' '
    if (( ${1:-78} < 70 )); then join=$'\n'; fi
    ui_text 'Keep the journal and snapshots.%sContact support before making changes.\n' 'Сохраните журнал и снимки.%sПеред изменениями обратитесь за помощью.\n' "$join" >&2
}

recovery_problem() {
    local journal=/var/lib/3x-ui-auto-nginx/change-domains/journal.json
    if [[ -n ${2:-} ]]; then journal=journal.json; fi
    case $1 in
        unknown) msg_err "$(ui_text '%s — unknown Update phase' '%s — неизвестная фаза Update' "$journal")" >&2 ;;
        invalid) msg_err "$(ui_text 'Cannot read %s.' 'Ошибка чтения %s.' "$journal")" >&2 ;;
        invalid:*) msg_err "$(ui_text '%s — invalid %s' '%s — ошибка в %s' "$journal" "${1#*:}")" >&2 ;;
        *) msg_err "$(ui_text 'Finish Update recovery with [R] in the manager first.' 'Сначала завершите восстановление Update через [R] в менеджере.')" >&2; return ;;
    esac
    recovery_advice "${2:-}"
}

recover_saved_update() (
    local expected=$1 action=${1%%:*} color=0 status=0
    local driver=/var/lib/3x-ui-auto-nginx/update/source/assets/update/driver.sh
    acquire_stack_lock || exit $?
    if [[ $(pending_operation) != "$expected" ]]; then
        msg_err "$(ui_text 'Recovery journal changed. Check the current state before confirming again.' 'Журнал восстановления изменился. Проверьте текущее состояние перед новым подтверждением.')" >&2
        exit 1
    fi
    if [[ ! -L /var/lib/3x-ui-auto-nginx/update/source || ! -f $driver || ! -r $driver ]]; then
        msg_err "$(ui_text 'Local Update recovery driver unavailable at %s.' 'Недоступен локальный обработчик Update %s.' "$driver")" >&2
        status=1
    else
        if msg_color_enabled; then color=1; fi
        UI_LANG="$UI_LANG" XUI_UPDATE_COLOR=$color bash "$driver" "$action" || status=$?
        if [[ $action == close-retained && $status == 2 ]]; then
            msg_err "$(ui_text 'The saved driver may not support close-retained (exit 2).' 'Сохранённый обработчик может не поддерживать close-retained (код 2).')" >&2
        elif (( status )); then
            msg_err "$(ui_text 'Local Update recovery failed (exit %d). Check the saved driver and its dependencies.' 'Ошибка восстановления Update (код %d). Проверьте сохранённый обработчик и его зависимости.' "$status")" >&2
        elif ! no_pending_domain_operation; then
            msg_err "$(ui_text 'Update recovery left journal.json in place.' 'После восстановления Update остался журнал journal.json.')" >&2
            status=1
        fi
    fi
    if (( status )); then recovery_advice; fi
    exit "$status"
)

recover_domain_operation() (
    if no_pending_domain_operation; then return 0; fi
    if [[ ${1:-} == menu ]]; then
        case $(pending_operation) in
            domains) ;;
            invalid) return 1 ;;
            *) return 0 ;;
        esac
    fi
    acquire_stack_lock || exit $?
    local pending
    pending=$(pending_operation)
    case $pending in
        none) return 0 ;;
        domains) ;;
        *) [[ ${1:-} != menu ]] || return 0
           recovery_problem "$pending"; exit 1 ;;
    esac
    local DOMAINS_STAGE=''
    trap '[[ -z "$DOMAINS_STAGE" ]] || rm -rf -- "$DOMAINS_STAGE"' EXIT
    prepare_domains_tools || { msg_err "$(ui_text 'ROLLBACK_UNVERIFIED: trusted domain recovery helper unavailable. Recovery data retained in /var/lib/3x-ui-auto-nginx/change-domains; no new operation started.' 'ROLLBACK_UNVERIFIED: доверенный компонент восстановления доменов недоступен. Данные восстановления сохранены в /var/lib/3x-ui-auto-nginx/change-domains; новая операция не запущена.')"; exit 1; }
    local status=0
    domains_tool recover || status=$?
    if (( status )); then ui_text '' 'Не удалось подтвердить восстановление доменов. Сохраните Backup и журнал восстановления; новые изменения заблокированы.\n' >&2; fi
    exit "$status"
)

recover_client_paths() (
    local snapshot=$1 helper="$1/restore.py" directory mode stage=''
    for directory in /var /var/lib; do
        if [[ -L $directory || ! -d $directory || $(stat -c %u "$directory") != 0 ]] ||
           ! mode=$(stat -c %a "$directory") || (( 8#$mode & 0022 )); then
            ui_text '  FAILED — Unsafe recovery directory %s.\n' '  FAILED — небезопасный каталог восстановления %s.\n' "$directory"
            exit 1
        fi
    done
    if [[ ! -d $snapshot || -L $snapshot || $(stat -c '%u:%g:%a' "$snapshot") != 0:0:700 ]]; then
        ui_text '  FAILED — Unsafe snapshot %s. Expected a root:root 0700 directory.\n' \
            '  FAILED — небезопасный снимок %s. Нужен каталог root:root 0700.\n' "$snapshot"
        exit 1
    fi
    if [[ ! -e $helper && ! -L $helper ]]; then
        # Snapshots made by older managers have no local recovery code.
        trap '[[ -z "$stage" ]] || rm -rf -- "$stage"' EXIT
        if ! { pin_project_source && stage=$(mktemp -d /run/xui-restore-clients.XXXXXXXX) &&
               curl -q -fsSL --connect-timeout 10 --max-time 45 "$GITHUB_RAW/assets/client/restore.py" -o "$stage/restore.py"; }; then
            ui_text '  FAILED — this older snapshot needs restore.py from the selected revision. Keep the snapshot and retry [3] → [4] with GitHub access.\n' \
                '  FAILED — для прежнего снимка нужен restore.py выбранной ревизии. Сохраните снимок и повторите [3] → [4] при доступном GitHub.\n'
            exit 1
        fi
        helper=$stage/restore.py
    fi
    if [[ ! -f $helper || -L $helper || ! -s $helper || $(stat -c '%u:%g:%a:%h' "$helper") != 0:0:600:1 ]]; then
        ui_text '  FAILED — Unsafe %s. Expected one nonempty regular root:root 0600 file without links.\n' \
            '  FAILED — небезопасный %s. Нужен непустой обычный файл root:root 0600 без ссылок.\n' "$helper"
        exit 1
    fi
    if ! /usr/bin/python3 -IB "$helper" --recover-paths "$UI_LANG" || [[ -e $snapshot || -L $snapshot ]]; then
        ui_text '  FAILED — restore.py could not confirm recovery. Keep the snapshot and retry [3] → [4] after correcting the error.\n' \
            '  FAILED — restore.py не подтвердил восстановление. Сохраните снимок, устраните ошибку и повторите [3] → [4].\n'
        exit 1
    fi
    ui_text '  Subscription paths restored. No clients imported. Select [3] → [4] again for a new import.\n' \
        '  Пути подписок восстановлены. Импорт клиентов не выполнялся. Для нового переноса снова выберите [3] → [4].\n'
)

restore_clients_action() (
    local archive='' answer status=0 stage='' asset report pending=/var/lib/xui-client-paths-pending
    if [[ ! -e $pending && ! -L $pending ]]; then
        select_backup_archive || status=$?
        case $status in 2) exit 0 ;; 1) exit 1 ;; esac
        local title
        title=$(ui_text 'RESTORE CLIENTS AND SUBSCRIPTIONS' 'ВОССТАНОВЛЕНИЕ КЛИЕНТОВ И ПОДПИСОК')
        ui_header "$title"
        ui_wrap '38;5;208' "$(ui_text \
            '  Clients, their identifiers and previous subscription paths will be restored. A server without clients is recommended.\n  Clients will use this server’s active local connections. Available protocols may change.\n  Shared subscription paths will change. Links previously issued by this server with different paths may stop working.\n  To keep previous URLs, use the previous panel domain. If the IP has changed, update DNS yourself.\n  Refresh subscriptions in the client apps after restore. Until then, apps may keep using the old connections.\n  Existing clients will be preserved. Avoid editing clients in the web panel during recovery.' \
            '  Будут восстановлены клиенты, их идентификаторы и прежние пути подписок. Рекомендуется выполнять операцию на сервере без клиентов.\n  Клиенты получат активные локальные подключения этого сервера. Доступные протоколы могут измениться.\n  Общие пути подписок изменятся. Ссылки, ранее выданные этим сервером с другими путями, могут перестать работать.\n  Чтобы сохранить прежние URL, используйте прежний домен панели. Если IP изменился, настройте DNS самостоятельно.\n  После восстановления обновите подписки в приложениях. До обновления приложения могут использовать старые подключения.\n  Существующие клиенты будут сохранены. Во время восстановления не редактируйте клиентов в веб-панели.')"
        ui_text '  Continue? [Y/n] ' '  Продолжить? [Y/n] '
        IFS= read -r answer || exit 0
        case "$answer" in ''|Y|y) ;; *) exit 0 ;; esac
    fi

    acquire_stack_lock restore-clients || exit $?
    if ! no_pending_domain_operation; then
        ui_text '  FAILED — finish recovery of the pending operation first.\n' '  FAILED — сначала завершите восстановление прерванной операции.\n'
        exit 1
    fi
    umask 077
    if [[ -e $pending || -L $pending ]]; then
        recover_client_paths "$pending"
        exit $?
    fi
    if [[ -z $archive ]]; then
        ui_text '  No pending subscription paths. Select [3] → [4] again for a new import.\n' \
            '  Нет незавершённого переноса. Для нового переноса снова выберите [3] → [4].\n'
        exit 0
    fi
    trap '[[ -z "$stage" ]] || rm -rf -- "$stage"' EXIT
    if ! {
        pin_project_source &&
        stage=$(mktemp -d /run/xui-restore-clients.XXXXXXXX) &&
        mkdir -- "$stage/client" "$stage/amneziawg" &&
        for asset in client/managed.py amneziawg/managed.py client/restore.py backup/x-ui-backup.sh; do
            local destination=$asset
            case "$asset" in client/restore.py|backup/x-ui-backup.sh) destination=${asset##*/} ;; esac
            curl -q -fsSL --connect-timeout 10 --max-time 45 "$GITHUB_RAW/assets/$asset" -o "$stage/$destination" || break
        done &&
        [[ -s "$stage/x-ui-backup.sh" && -s "$stage/restore.py" ]] &&
        bash -n "$stage/x-ui-backup.sh"
    }; then
        ui_text '  FAILED — cannot prepare restore helpers.\n' '  FAILED — не удалось подготовить компоненты восстановления.\n'
        exit 1
    fi
    report=$(/usr/bin/python3 -IB "$stage/restore.py" "$archive" "$UI_LANG") || status=$?
    if (( status == 2 )); then exit 0; fi
    ui_title "$title"
    if [[ -n "$report" ]]; then
        printf '%s\n' "$report"
    else
        ui_text '  FAILED — client restore helper could not run.\n' '  FAILED — не удалось запустить компонент восстановления.\n'
        status=1
    fi
    ui_rule
    exit "$status"
)

change_domains_action() (
    acquire_stack_lock || exit $?
    recover_domain_operation || exit $?
    check_os
    [[ -f /etc/x-ui/x-ui.db ]] || { msg_err "$(ui_text 'No supported local installation found. Change Domains requires a working managed stack.' 'Поддерживаемая локальная установка не найдена. Для смены доменов нужен работающий управляемый стек.')"; exit 1; }
    local DOMAINS_STAGE='' choice answer current_panel current_reality new_panel new_reality
    local -a current=()
    trap '[[ -z "$DOMAINS_STAGE" ]] || rm -rf -- "$DOMAINS_STAGE"' EXIT
    prepare_domains_tools || { msg_err "$(ui_text 'Cannot prepare trusted Change Domains helpers; installation was not changed.' 'Не удалось подготовить доверенные компоненты смены доменов; установка не изменена.')"; exit 1; }
    domains_tool inspect > "$DOMAINS_STAGE/current.json" || exit $?
    mapfile -t current < <(/usr/bin/python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1]))["domains"]; print(d["panel"]); print(d["reality"])' "$DOMAINS_STAGE/current.json")
    (( ${#current[@]} == 2 )) || exit 1
    current_panel=${current[0]} current_reality=${current[1]}
    while true; do
        ui_header "$(ui_text 'CHANGE DOMAINS' 'СМЕНА ДОМЕНОВ')"
        ui_section "$(ui_text 'CURRENT DOMAINS' 'ТЕКУЩИЕ ДОМЕНЫ')"
        ui_text '  Current Panel:   %s\n  Current REALITY: %s\n' '  Текущий домен панели:  %s\n  Текущий домен REALITY: %s\n' "$current_panel" "$current_reality"
        ui_section "$(ui_text 'SELECT OPERATION' 'ВЫБОР ОПЕРАЦИИ')"
        ui_text '\n  1. Change Panel domain\n  2. Change REALITY domain\n  3. Change both domains\n' '\n  1. Изменить домен панели\n  2. Изменить домен REALITY\n  3. Изменить оба домена\n'
        ui_back "$(ui_text '  0. Back' '  0. Назад')"
        printf '\n'; ui_prompt
        IFS= read -r choice || exit 0
        new_panel=$current_panel new_reality=$current_reality
        case "$choice" in
            0) exit 0 ;;
            1|2|3) ;;
            *) ui_text 'Invalid selection.\n' 'Неверный выбор.\n'; continue ;;
        esac
        ui_section "$(ui_text 'NEW DOMAINS' 'НОВЫЕ ДОМЕНЫ')"
        if [[ "$choice" == 1 || "$choice" == 3 ]]; then
            ui_text 'New Panel domain: ' 'Новый домен панели: '; IFS= read -r new_panel || exit 0
            new_panel=${new_panel,,}
        fi
        if [[ "$choice" == 2 || "$choice" == 3 ]]; then
            ui_text 'New REALITY domain: ' 'Новый домен REALITY: '; IFS= read -r new_reality || exit 0
            new_reality=${new_reality,,}
        fi
        valid_hostname "$new_panel" && valid_hostname "$new_reality" || { msg_err "$(ui_text 'Invalid hostname; installation was not changed.' 'Некорректный домен; установка не изменена.')"; exit 1; }
        ui_section "$(ui_text 'REVIEW BEFORE CONFIRMATION' 'ПРОВЕРКА ПЕРЕД ПОДТВЕРЖДЕНИЕМ')"
        ui_domain_changes "$current_panel" "$new_panel" "$current_reality" "$new_reality"
        ui_text 'Point new A/AAAA records to this VPS and allow HTTP-01 on port 80.\nAffected client configurations and old subscription URLs may need updating.\nA full Backup v3 will be created before changes. Type YES to continue: ' 'Направьте новые записи A/AAAA на этот VPS и обеспечьте HTTP-01 через порт 80.\nКлиентские конфигурации и старые URL подписок могут потребовать обновления.\nДо изменений будет создан полный Backup v3. Для продолжения введите YES: '
        IFS= read -r answer || exit 0
        [[ "$answer" == YES ]] || { ui_text 'Cancelled.\n' 'Отменено.\n'; exit 0; }
        local status=0
        ui_section "$(ui_text 'CHANGING DOMAINS' 'СМЕНА ДОМЕНОВ: ВЫПОЛНЕНИЕ')"
        domains_tool change "$new_panel" "$new_reality" "$current_panel" "$current_reality" || status=$?
        if (( status )); then
            ui_title "$(ui_text 'CHANGE DOMAINS / FAILED' 'СМЕНА ДОМЕНОВ / FAILED')"
            msg_err "$(ui_text 'Change Domains failed. Check the original diagnostics and reported rollback state before another operation.' 'Смена доменов завершилась ошибкой. Проверьте исходную диагностику и состояние отката перед новой операцией.')" >&2
        else
            ui_title "$(ui_text 'DOMAINS CHANGED SUCCESSFULLY' 'СМЕНА ДОМЕНОВ УСПЕШНО ЗАВЕРШЕНА')"
            ui_section "$(ui_text 'RESULT' 'РЕЗУЛЬТАТ')"
            ui_domain_changes "$current_panel" "$new_panel" "$current_reality" "$new_reality"
            msg_ok "$(ui_text '  [OK] Full Backup v3 created and verified' '  [OK] Полный Backup v3 создан и проверен')"
            msg_ok "$(ui_text '  [OK] Domains changed' '  [OK] Смена доменов завершена')"
            ui_section "$(ui_text 'IMPORTANT' 'ВАЖНО')"
            msg_warn "$(ui_text 'Update affected client configurations and subscription URLs.' 'Обновите затронутые клиентские конфигурации и URL подписок.')"
            ui_rule
            ui_complete
        fi
        exit "$status"
    done
)

ui_domain_changes() {
    if [[ $1 != "$2" ]]; then ui_text '  Panel:\n' '  Панель:\n'; msg_inf "    $1"; msg_inf "       -> $2"; fi
    if [[ $3 != "$4" ]]; then printf '  REALITY:\n'; msg_inf "    $3"; msg_inf "       -> $4"; fi
}

telegram_manager_action() (
    # Independent companion: no stack lock or automatic stack repair.
    (( EUID == 0 )) || { msg_err "$(ui_text 'Run as root.' 'Запустите от root.')"; exit 1; }
    local status stage='' launcher=/usr/local/bin/telegram-web-proxy-manager
    if [[ -e $launcher || -L $launcher ]]; then
        [[ -f $launcher && ! -L $launcher && $(stat -c '%u:%g:%a' -- "$launcher") == 0:0:755 ]] || {
            msg_err "$(ui_text 'Unsafe Telegram Manager launcher; refusing to execute.' 'Небезопасный launcher Telegram Manager; запуск отклонён.')"; exit 1;
        }
    else
        local ID='' VERSION_ID='' answer
        . /etc/os-release
        if [[ $ID != ubuntu || ( $VERSION_ID != 24.04 && $VERSION_ID != 26.04 ) ]]; then
            msg_err "$(ui_text 'Telegram Manager requires Ubuntu 24.04/26.04; Debian 13 is not supported by this companion.' 'Telegram Manager требует Ubuntu 24.04/26.04; Debian 13 пока не поддерживается этим companion-проектом.')"
            exit 1
        fi
        if [[ ! -f /etc/x-ui/x-ui.db || ! -f /etc/nginx/nginx.conf || ! -f /etc/nginx/stream-enabled/stream.conf ]] ||
           ! systemctl is-active --quiet x-ui || ! systemctl is-active --quiet nginx || ! nginx -t -q; then
            msg_err "$(ui_text 'First run option 1 - Installation of 3X-UI AUTO NGINX; a working stack is required.' 'Сначала выполните пункт 1 — Установка 3X-UI AUTO NGINX; нужен работающий стек.')"
            exit 1
        fi
        ui_text 'Would you like to proceed with installing Telegram Web Proxy Manager? [Y/n]: ' 'Хотите перейти к установке Telegram Web Proxy Manager? [Y/n]: '
        IFS= read -r answer || exit 0
        [[ -z $answer || $answer == y || $answer == Y ]] || exit 0
    fi
    umask 077
    stage=$(mktemp -d) || exit $?
    trap 'rm -rf -- "$stage"' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM HUP
    # The pinned official bootstrap owns pair/update validation.
    status=0
    curl --proto '=https' --tlsv1.2 -fsS --connect-timeout 10 --max-time 60 \
        https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/852786ebb93c2e6ca0702f34e9da424a512beb3c/install.sh \
        -o "$stage/install.sh" || status=$?
    if (( status )); then
        msg_err "$(ui_text 'Cannot download Telegram Manager bootstrap from GitHub.' 'Не удалось загрузить bootstrap Telegram Manager с GitHub.')" >&2
        exit "$status"
    fi
    [[ -s $stage/install.sh ]] || {
        msg_err "$(ui_text 'Telegram Manager bootstrap download is empty.' 'Загружен пустой bootstrap Telegram Manager.')" >&2; exit 1;
    }
    # Only a stable 1.x prologue needs an explicit tag. The bootstrap checks
    # the installed pair, the published release and major-version compatibility.
    local manager=/opt/telemt-web-manager/telemt-web-manager.sh version
    local -a args=()
    if [[ -f $manager && ! -L $manager && ! -L ${manager%/*} ]] &&
       version=$(LC_ALL=C awk -F= '
           /^[[:space:]]*#/ { next }
           /SCRIPT_VERSION[[:space:]]*=/ { count++ }
           NR == 7 && /^readonly SCRIPT_VERSION=1\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$/ { version=$2 }
           END { if (count == 1) print version }
       ' "$manager") && [[ -n $version ]]; then
        # Some early 1.x releases report an older SCRIPT_VERSION. Never
        # select a manager below AUTO's previous compatible 1.x release.
        version=$(printf '%s\n' 1.3.6 "$version" | sort -V | tail -n1)
        args=(--version "v$version")
    fi
    bash "$stage/install.sh" "${args[@]}"
    status=$?
    if (( status == 0 )); then ui_complete
    else msg_err "$(ui_text 'Telegram Manager bootstrap failed (exit %d).' 'Bootstrap Telegram Manager завершился с ошибкой (код %d).' "$status")" >&2; fi
    exit "$status"
)

# Cascade credentials/results exist only inside one action's subshell. The
# helper boundary is stdin, including JSON parsing: never put private data in argv.
cascade_field() {
    printf '%s' "$cascade_result" | python3 -I -c 'import json,sys
try:
    value=json.load(sys.stdin).get(sys.argv[1], "")
    if isinstance(value,list): print(", ".join(map(str,value)))
    elif isinstance(value,bool): print(str(value).lower())
    else: print(value)
except Exception: sys.exit(1)' "$1"
}

prepare_cascade_tools() {
    [[ -n ${PROJECT_SOURCE_SHA:-} && $PROJECT_SOURCE_SHA == "${PROJECT_REF:-}" ]] || pin_project_source || return 1
    CASCADE_STAGE=$(mktemp -d /run/xui-cascade.XXXXXXXX) || return 1
    chmod 0700 "$CASCADE_STAGE" || return 1
    local feature
    for feature in cascade amneziawg; do
        curl -q -fsSL --connect-timeout 10 --max-time 30 "$GITHUB_RAW/assets/$feature/managed.py" \
            -o "$CASCADE_STAGE/$feature.py" || return 1
        chmod 0600 "$CASCADE_STAGE/$feature.py" || return 1
        python3 -I -c 'import ast,sys; ast.parse(open(sys.argv[1]).read())' "$CASCADE_STAGE/$feature.py" || return 1
    done
}

cascade_panel_context() {
    local context
    context=$(python3 -I - "$XUIDB" <<'CASCADE_CONTEXT'
import pathlib, sqlite3, sys
with sqlite3.connect('file:'+sys.argv[1]+'?mode=ro', uri=True) as db:
    settings=dict(db.execute("SELECT key,value FROM settings WHERE key IN ('webCertFile','webBasePath')"))
cert=pathlib.PurePosixPath(settings['webCertFile'])
if cert.parent.parent != pathlib.PurePosixPath('/root/cert') or cert.name != 'fullchain.pem':
    sys.exit(1)
print(cert.parent.name)
print(settings['webBasePath'].strip('/'))
CASCADE_CONTEXT
    ) || return 1
    { IFS= read -r cascade_domain; IFS= read -r cascade_path; } <<< "$context"
}

cascade_tool() {
    python3 -I "$CASCADE_STAGE/cascade.py" "$1" "$CASCADE_STAGE/amneziawg.py" \
        "$cascade_domain" "$cascade_path" "$CASCADE_STAGE"
}

cascade_credentials() {
    (( cascade_attempt += 1 ))
    ui_text 'Panel login (hidden): ' 'Логин панели (скрыт): '
    IFS= read -rs cascade_username || { printf '\n'; return 1; }
    printf '\n'
    ui_text 'Panel password (hidden, login and password are not saved): ' 'Пароль панели (скрыт, логин и пароль нигде не сохраняются): '
    IFS= read -rs cascade_password || { printf '\n'; return 1; }
    printf '\n'
}

cascade_call() {
    local mode=$1 reason
    while true; do
        cascade_code=0
        cascade_result=$({
            printf '%s\0%s' "$cascade_username" "$cascade_password"
            [[ $mode != entry-connect ]] || printf '\0%s' "$cascade_link"
        } | cascade_tool "$mode" 2>/dev/null) || cascade_code=$?
        cascade_state=$(cascade_field state) || {
            cascade_result='{"state":"panel_error","reason":"module_failed"}'
            cascade_state=panel_error
        }
        reason=$(cascade_field reason)
        [[ $reason == session_failed ]] || return 0
        ui_refuse "$(ui_text 'Could not sign in to the panel. This request made no changes. Check your login and password, and that the panel opens in your browser.' 'Не удалось войти в панель. Этот запрос ничего не изменил. Проверьте логин и пароль, а также открывается ли панель в браузере.')"
        (( cascade_attempt < 3 )) || return 1
        cascade_credentials || return 1
    done
}

cascade_awg_notice() {
    ui_wrap '38;5;208' "$(ui_text 'Cascade does not work with AmneziaWG. AmneziaWG connections will not go through the exit server.' 'Каскад не работает с AmneziaWG. Подключения по AmneziaWG через выходной сервер не пойдут.')"
}

cascade_custom_warning() {
    local numbers
    numbers=$(cascade_field custom_rules)
    [[ -n $numbers ]] || return 0
    printf '\n'; ui_frame
    msg_warn "$(ui_text '  [!] YOUR ROUTING RULES' '  [!] ВАШИ ПРАВИЛА МАРШРУТИЗАЦИИ')"
    ui_frame
    if [[ ${1:-} == brief ]]; then
        ui_wrap '1;31' "$(ui_text 'Remember: your earlier rules %s still choose the path for traffic they catch instead of the exit server. If you only need Cascade, delete these rules in Routing; keep the standard panel rules.' 'Помните: ваши ранние правила %s по-прежнему выбирают путь пойманного ими трафика вместо выходного сервера. Если нужен только каскад, удалите эти правила в разделе «Маршрутизация»; стандартные правила панели сохраните.' "$numbers")"
    else
        ui_wrap '1;31' "$(ui_text 'Your routing rules, which choose where traffic goes, stand above the Cascade rules: %s. Traffic they catch follows those rules instead of the exit server, so Cascade may work differently than expected. If you only need Cascade, delete these rules in the panel under Routing. Leave the standard panel rules (api, local addresses and bittorrent) in place. Nothing was changed by this warning.' 'Ваши правила маршрутизации, которые выбирают путь трафика, стоят выше правил каскада: %s. Пойманный ими трафик пойдёт по этим правилам, а не через выходной сервер. Поэтому каскад может работать не так, как ожидается. Если нужен только каскад, удалите эти правила в панели в разделе «Маршрутизация». Стандартные правила панели (api, локальные адреса и bittorrent) трогать не нужно. Само предупреждение ничего не меняет.' "$numbers")"
    fi
    ui_frame
}

cascade_warp_notice() {
    ui_refuse "$(ui_text 'WARP was found. Cascade cannot connect while these elements remain. Nothing was changed. In the panel, delete the listed outbound under Outbounds and the listed rules under Routing, then try connecting again. Even disabled WARP rules must be deleted.' 'Найден WARP. Пока эти элементы остаются, подключить каскад нельзя. Ничего не изменено. В панели удалите указанное исходящее подключение в разделе «Исходящие» и указанные правила в разделе «Маршрутизация», затем повторите подключение. Выключенные правила WARP тоже нужно удалить.')"
    if [[ $(cascade_field warp_outbound) == true ]]; then
        ui_text '  Outbound (connection): warp-masque\n' '  Исходящее подключение: warp-masque\n'
    fi
    local names
    names=$(cascade_field warp_rules)
    [[ -z $names ]] || ui_text '  Routing rules: %s\n' '  Правила маршрутизации: %s\n' "$names"
    return 0
}

cascade_foreign_notice() {
    local numbers
    ui_wrap '38;5;208' "$(ui_text 'The cascade-exit connection is still used by your routing rule or balancer, which chooses between connections. It was kept. In the panel, remove your reference to cascade-exit in Routing or in Xray Configs, Balancers, then try again. The manager does not change your rules or balancers.' 'Подключение cascade-exit ещё используется вашим правилом маршрутизации или балансировщиком, который выбирает между подключениями. Оно оставлено. Уберите свою ссылку на cascade-exit в панели в разделе «Маршрутизация» или «Конфигурации Xray», «Балансировщик», затем повторите действие. Менеджер ваши правила и балансировщики не меняет.')"
    numbers=$(cascade_field foreign_rules)
    [[ -z $numbers ]] || ui_text '  Your routing rule numbers: %s\n' '  Номера ваших правил маршрутизации: %s\n' "$numbers"
    numbers=$(cascade_field foreign_balancers)
    [[ -z $numbers ]] || ui_text '  Balancer positions in the list: %s\n' '  Номера балансировщиков в списке: %s\n' "$numbers"
    return 0
}

cascade_xray_notice() {
    case "$(cascade_field xray)" in
        running) ui_text 'Xray, the service carrying connections, is running.\n' 'Xray, служба передачи подключений, работает.\n' ;;
        stop) ui_text 'Xray is stopped. Start it in the panel and check the status again.\n' 'Xray остановлен. Запустите его в панели и снова проверьте состояние.\n' ;;
        error) ui_text 'Xray has an error. Check Xray Configs in the panel, correct the settings and start Xray.\n' 'В Xray ошибка. Проверьте «Конфигурации Xray» в панели, исправьте настройки и запустите Xray.\n' ;;
        *) ui_text 'Could not check Xray. Open the panel, check that Xray is running and retry.\n' 'Не удалось проверить Xray. Откройте панель, проверьте, что Xray работает, и повторите действие.\n' ;;
    esac
}

cascade_link_reason() {
    case "$1" in
        wrong_scheme) ui_text 'The link must start with vless://.' 'Ссылка должна начинаться с vless://.' ;;
        invalid_uuid|uuid_mismatch) ui_text 'The client identifier in the link is missing or does not match.' 'Идентификатор клиента в ссылке отсутствует или не совпадает.' ;;
        missing_host) ui_text 'The server address is missing from the link.' 'В ссылке отсутствует адрес сервера.' ;;
        invalid_port|wrong_port|internal_port_8443) ui_text 'The server port in the link is missing or unsuitable.' 'Порт сервера в ссылке отсутствует или не подходит.' ;;
        invalid_encryption) ui_text 'The encryption setting in the link is unsuitable.' 'В ссылке не подходит параметр шифрования.' ;;
        invalid_security) ui_text 'The link does not contain the required REALITY protection setting.' 'В ссылке нет нужного параметра защиты REALITY.' ;;
        invalid_type) ui_text 'The link uses an unsuitable connection type.' 'В ссылке не подходит тип подключения.' ;;
        invalid_flow) ui_text 'The link does not contain the required Vision connection setting.' 'В ссылке нет нужного параметра подключения Vision.' ;;
        invalid_sni) ui_text 'The domain used for the protected connection is missing or invalid.' 'Домен для защищённого подключения отсутствует или неверен.' ;;
        invalid_pbk) ui_text 'The public connection key is missing or invalid.' 'Открытый ключ подключения отсутствует или неверен.' ;;
        invalid_sid) ui_text 'The short connection identifier is missing or invalid.' 'Короткий идентификатор подключения отсутствует или неверен.' ;;
        invalid_fp) ui_text 'The browser profile for the protected connection is missing or invalid.' 'Профиль браузера для защищённого подключения отсутствует или неверен.' ;;
        link_count) ui_text 'The panel did not provide one clearly identifiable link.' 'Панель не выдала одну однозначно подходящую ссылку.' ;;
        *) ui_text 'The link could not be read completely.' 'Не удалось прочитать ссылку целиком.' ;;
    esac
}

cascade_failure_text() {
    local mode=$1 reason=$2 number=$3
    if [[ $reason == session_failed ]]; then
        ui_text 'Could not sign in to the panel. This request made no changes. Check your login and password and retry.\n' 'Не удалось войти в панель. Этот запрос ничего не изменил. Проверьте логин и пароль и повторите действие.\n'
        return 0
    fi
    if [[ $mode == entry-disable ]]; then
        case "$reason" in
            readback_failed) ui_text 'Removal was sent, but the saved settings could not be read back. Some Cascade settings may remain; no rollback was done. Check cascade-exit and the CASCADE rules in the panel before retrying.\n' 'Удаление отправлено, но сохранённые настройки не удалось прочитать. Часть настроек каскада могла остаться; откат не выполнялся. Перед повтором проверьте cascade-exit и правила CASCADE в панели.\n' ;;
            save_failed_actual_unknown) ui_text 'The panel reported a save error and its current settings could not be read. Some Cascade settings may remain; no rollback was done. Check panel access and inspect cascade-exit and the CASCADE rules before retrying.\n' 'Панель сообщила об ошибке сохранения, её текущие настройки не удалось прочитать. Часть настроек каскада могла остаться; откат не выполнялся. Проверьте доступ к панели, cascade-exit и правила CASCADE перед повтором.\n' ;;
            save_failed_actual_absent) ui_text 'The panel reported a save error, but Cascade elements were removed. No rollback was done. Check Xray in the panel before continuing.\n' 'Панель сообщила об ошибке сохранения, но элементы каскада удалены. Откат не выполнялся. Перед продолжением проверьте Xray в панели.\n' ;;
            save_failed_actual_active) ui_text 'The save failed and Cascade remains configured. No rollback was done. Check panel access and retry Disable.\n' 'Сохранение не удалось, каскад остался настроен. Откат не выполнялся. Проверьте доступ к панели и повторите «Отключить».\n' ;;
            save_failed_actual_missing_outbound|save_failed_actual_missing_rules|save_failed_actual_wrong_order)
                ui_text 'The save failed and the remaining Cascade settings are incomplete. No rollback was done. Inspect cascade-exit and the CASCADE rules in the panel, then retry Disable.\n' 'Сохранение не удалось, оставшиеся настройки каскада неполны. Откат не выполнялся. Проверьте cascade-exit и правила CASCADE в панели, затем повторите «Отключить».\n' ;;
            remove_unverified) ui_text 'The panel still contains Cascade elements after removal. No rollback was done. Inspect cascade-exit and the CASCADE rules in the panel and retry Disable.\n' 'После удаления в панели остались элементы каскада. Откат не выполнялся. Проверьте cascade-exit и правила CASCADE в панели и повторите «Отключить».\n' ;;
            *) ui_text 'Could not confirm removal. Some Cascade settings may remain; no rollback was done. Open the panel and inspect cascade-exit and the CASCADE rules before retrying.\n' 'Не удалось подтвердить удаление. Часть настроек каскада могла остаться; откат не выполнялся. Перед повтором откройте панель и проверьте cascade-exit и правила CASCADE.\n' ;;
        esac
        return 0
    fi
    if [[ $mode == exit-remove ]]; then
        case "$reason" in
            identity_changed) ui_text 'The cascade client changed during removal and was left in place. Open Clients in the panel and check which client should be removed.\n' 'Клиент cascade изменился во время удаления и оставлен на месте. Откройте «Клиенты» в панели и проверьте, какой клиент нужно удалить.\n' ;;
            manifest_invalid) ui_text 'The saved exit-server identity could not be confirmed. Nothing was deleted. Check the local managed installation before retrying.\n' 'Не удалось подтвердить сохранённые сведения о выходном сервере. Ничего не удалено. Перед повтором проверьте управляемую установку на этом сервере.\n' ;;
            *) ui_text 'Could not confirm deletion of the cascade client. It may remain. Check Clients in the panel before retrying; do not delete a different client.\n' 'Не удалось подтвердить удаление клиента cascade. Он мог остаться. Перед повтором проверьте «Клиенты» в панели; другого клиента не удаляйте.\n' ;;
        esac
        return 0
    fi
    case "$reason" in
        save_failed) ui_text 'The panel could not confirm saving the connection. Cascade changes were rolled back and Xray is running. Check panel access and reconnect.\n' 'Панель не подтвердила сохранение подключения. Изменения каскада отменены, Xray работает. Проверьте доступ к панели и повторите подключение.\n' ;;
        readback_failed)
            if [[ $mode == entry-connect ]]; then
                ui_text 'Could not read the saved settings back. Cascade changes were rolled back and Xray is running. Check panel access and reconnect.\n' 'Не удалось прочитать сохранённые настройки. Изменения каскада отменены, Xray работает. Проверьте доступ к панели и повторите подключение.\n'
            else ui_text 'Could not read back the new client. The client created by this action was removed or is absent. Check Clients in the panel and create the key again.\n' 'Не удалось прочитать созданного клиента. Созданный этим действием клиент удалён либо отсутствует. Проверьте «Клиенты» в панели и повторите создание ключа.\n'; fi ;;
        readback_mismatch) ui_text 'The saved settings did not match the requested connection. Cascade changes were rolled back and Xray is running. Check the panel settings before reconnecting.\n' 'Сохранённые настройки не совпали с нужным подключением. Изменения каскада отменены, Xray работает. Перед повторным подключением проверьте настройки панели.\n' ;;
        route_test_failed) ui_text 'The routing check did not pass within 15 seconds. Cascade changes were rolled back and Xray is running. Check your routing rules and retry connecting.\n' 'Проверка маршрутов не прошла за 15 секунд. Изменения каскада отменены, Xray работает. Проверьте свои правила маршрутизации и повторите подключение.\n' ;;
        xray_unhealthy) ui_text 'Xray did not become healthy within 15 seconds after saving. Cascade changes were rolled back and Xray is running again. Check Xray Configs in the panel before reconnecting.\n' 'После сохранения Xray не заработал без ошибок за 15 секунд. Изменения каскада отменены, Xray снова работает. Перед повтором проверьте «Конфигурации Xray» в панели.\n' ;;
        xray_not_running) ui_text 'Xray is not running. Nothing was changed. Start Xray in the panel and reconnect.\n' 'Xray не запущен. Ничего не изменено. Запустите Xray в панели и повторите подключение.\n' ;;
        missing_direct) ui_text 'The direct connection for direct internet access is missing. Nothing was changed. Restore the direct outbound in the panel under Outbounds and reconnect.\n' 'Отсутствует подключение direct для прямого выхода в интернет. Ничего не изменено. Восстановите исходящее direct в разделе «Исходящие» панели и повторите подключение.\n' ;;
        invalid_rule) ui_text 'Routing rule %s could not be read. Nothing was changed. Fix or remove this rule in the panel under Routing and reconnect.\n' 'Не удалось прочитать правило маршрутизации %s. Ничего не изменено. Исправьте или удалите это правило в разделе «Маршрутизация» панели и повторите подключение.\n' "$number" ;;
        invalid_network) ui_text 'Routing rule %s has an unreadable connection-type setting. Nothing was changed. Fix this rule in the panel under Routing and reconnect.\n' 'В правиле маршрутизации %s не удалось прочитать тип соединения. Ничего не изменено. Исправьте это правило в разделе «Маршрутизация» панели и повторите подключение.\n' "$number" ;;
        panel_request_failed)
            if [[ $mode == entry-connect ]]; then
                ui_text 'Could not read the panel settings or Xray status. Nothing was changed. Check that the panel is available and retry.\n' 'Не удалось прочитать настройки панели или состояние Xray. Ничего не изменено. Проверьте доступность панели и повторите действие.\n'
            else ui_text 'A panel request failed. The new client was removed if its identity could be confirmed; a different client was left untouched. Check Clients in the panel before creating another key.\n' 'Запрос к панели не удался. Новый клиент удалён, если удалось подтвердить его принадлежность этому действию; другой клиент не затронут. Перед созданием нового ключа проверьте «Клиенты» в панели.\n'; fi ;;
        client_absent) ui_text 'The panel did not create the cascade client. No new client remains. Check panel access and create the key again.\n' 'Панель не создала клиента cascade. Нового клиента нет. Проверьте доступ к панели и повторите создание ключа.\n' ;;
        identity_changed) ui_text 'The cascade client now belongs to a different creation attempt. It was not deleted. Check Clients in the panel before creating a key again.\n' 'Клиент cascade теперь относится к другому созданию. Он не удалён. Перед повторным созданием ключа проверьте «Клиенты» в панели.\n' ;;
        disabled) ui_text 'The new cascade client was disabled and has been removed. Check client settings in the panel and create the key again.\n' 'Созданный клиент cascade оказался выключен и удалён. Проверьте настройки клиентов в панели и повторите создание ключа.\n' ;;
        wrong_binding) ui_text 'The new cascade client was attached to the wrong connection and has been removed. Check the REALITY inbound in the panel and create the key again.\n' 'Созданный клиент cascade был привязан не к тому подключению и удалён. Проверьте входящее подключение REALITY в панели и повторите создание ключа.\n' ;;
        wrong_flow) ui_text 'The new cascade client had an unsuitable Vision setting and has been removed. Check the REALITY inbound in the panel and create the key again.\n' 'У созданного клиента cascade оказался неверный параметр Vision, клиент удалён. Проверьте входящее подключение REALITY в панели и повторите создание ключа.\n' ;;
        manifest_invalid) ui_text 'The saved server identity could not be confirmed. Nothing was changed. Check the local managed installation before retrying.\n' 'Не удалось подтвердить сохранённые сведения о сервере. Ничего не изменено. Перед повтором проверьте управляемую установку на этом сервере.\n' ;;
        *) ui_text 'Could not complete the action or confirm its result. Settings may remain. Check Cascade status and the panel before retrying.\n' 'Не удалось завершить действие или подтвердить результат. Настройки могли остаться. Перед повтором проверьте состояние каскада и панель.\n' ;;
    esac
}

cascade_show_result() {
    local mode=$1 state reason number
    state=$(cascade_field state); reason=$(cascade_field reason)
    number=$(cascade_field rule_index)
    [[ $number =~ ^[0-9]+$ ]] && number=$((number + 1))
    case "$state" in
        created)
            ui_frame; msg_ok "$(ui_text '  CASCADE KEY' '  КЛЮЧ КАСКАДА')"; ui_frame
            cascade_field link; ui_frame
            ui_wrap '38;5;208' "$(ui_text 'The cascade client was created on this exit server. Copy this key-link and keep it private: it gives access to this client. On the entry server choose Connect exit server and paste it. If you later use Change Domains on this server, the key changes; reconnect Cascade on the entry server.' 'Клиент cascade создан на этом выходном сервере. Скопируйте ключ-ссылку и никому не показывайте: она даёт доступ к этому клиенту. На входном сервере выберите «Подключить выходной сервер» и вставьте её. Если позже на этом сервере выполнить «Смена доменов» (Change Domains), ключ изменится; на входном сервере подключите каскад заново.')" ;;
        connected)
            msg_ok "$(ui_text 'Cascade connected.' 'Каскад подключён.')"
            ui_wrap '38;5;167' "$(ui_text 'Added cascade-exit, an outgoing connection to the exit server, and three routing rules at the end of the list. Russian sites and Russian IP addresses go directly. Other traffic not caught by earlier rules goes through the exit server. Applying the settings or restarting Xray may have interrupted all users for a few seconds. You can now use Cascade; check Status if needed.' 'Добавлены cascade-exit, исходящее подключение к выходному серверу, и три правила маршрутизации в конце списка. Российские сайты и российские IP-адреса идут напрямую. Остальной трафик, не пойманный ранними правилами, идёт через выходной сервер. Применение настроек или перезапуск Xray могли на несколько секунд прервать соединения всех пользователей. Теперь каскадом можно пользоваться; при необходимости проверьте «Состояние».')"
            cascade_awg_notice; cascade_custom_warning brief ;;
        ready) msg_ok "$(ui_text 'Exit role: ready. The cascade client is enabled. This check changed nothing. Use its key on the entry server.' 'Выходная роль готова. Клиент cascade включён. Проверка ничего не изменила. Используйте его ключ на входном сервере.')" ;;
        active) msg_ok "$(ui_text 'Entry role: configured. This check changed nothing. Check the Xray state below before using Cascade.' 'Входная роль настроена. Проверка ничего не изменила. Перед использованием каскада проверьте состояние Xray ниже.')" ;;
        absent) ui_text 'Cascade is not configured for this role. Nothing was changed. Choose Create key for an exit server or Connect exit server for an entry server when needed.\n' 'Каскад для этой роли не настроен. Ничего не изменено. При необходимости выберите «Создать ключ» для выходного сервера или «Подключить выходной сервер» для входного.\n' ;;
        inconsistent)
            msg_err "$(ui_text 'Cascade settings are incomplete. This check changed nothing.' 'Настройки каскада неполны. Проверка ничего не изменила.')"
            case "$reason" in
                disabled) ui_text 'The cascade client is disabled. Enable it in Clients or use Disable here before creating a new key.\n' 'Клиент cascade выключен. Включите его в разделе «Клиенты» либо выберите здесь «Отключить» перед созданием нового ключа.\n' ;;
                wrong_binding) ui_text 'The cascade client is attached to a different inbound connection. Check its attachment in Clients before using the exit.\n' 'Клиент cascade привязан к другому входящему подключению. Перед использованием выхода проверьте его привязку в разделе «Клиенты».\n' ;;
                wrong_flow) ui_text 'The cascade client has an unsuitable Vision setting. Check this client in Clients before using the exit.\n' 'У клиента cascade неверный параметр Vision. Перед использованием выхода проверьте этого клиента в разделе «Клиенты».\n' ;;
                missing_outbound) ui_text 'The cascade-exit outgoing connection is missing. Choose Disable, then Connect exit server again.\n' 'Отсутствует исходящее подключение cascade-exit. Выберите «Отключить», затем снова «Подключить выходной сервер».\n' ;;
                missing_rules) ui_text 'Some CASCADE routing rules are missing. Choose Disable, then Connect exit server again.\n' 'Отсутствует часть правил маршрутизации CASCADE. Выберите «Отключить», затем снова «Подключить выходной сервер».\n' ;;
                wrong_order) ui_text 'The CASCADE rules do not have their expected relative order. Choose Disable, then Connect exit server again.\n' 'У правил CASCADE нарушен их внутренний порядок. Выберите «Отключить», затем снова «Подключить выходной сервер».\n' ;;
            esac ;;
        removed)
            if [[ $mode == entry-disable ]]; then
                ui_text 'Entry role disabled: cascade-exit and the CASCADE rules were removed. Your rules and standard panel rules were preserved. ' 'Входная роль отключена: cascade-exit и правила CASCADE удалены. Ваши правила и стандартные правила панели сохранены. '
                if [[ $(cascade_field xray_running) == false ]]; then
                    ui_text 'Xray is stopped or has an error. Check its settings, start it in the panel and check Status.\n' 'Xray остановлен или работает с ошибкой. Проверьте его настройки, запустите в панели и проверьте «Состояние».\n'
                else ui_text 'Xray is running. Check Status if needed.\n' 'Xray работает. При необходимости проверьте «Состояние».\n'; fi
            else ui_text 'Exit role disabled: the cascade client was deleted. Entry servers using this key can no longer send traffic through this exit. Connect them to another exit if needed.\n' 'Выходная роль отключена: клиент cascade удалён. Входные серверы с этим ключом больше не могут передавать трафик через этот выход. При необходимости подключите их к другому выходу.\n'; fi ;;
        name_taken) ui_text 'A client named cascade already exists. Nothing was changed. Check it under Clients in the panel; rename your own conflicting client before creating a key.\n' 'Клиент с именем cascade уже существует. Ничего не изменено. Проверьте его в разделе «Клиенты» панели; перед созданием ключа переименуйте своего клиента с совпавшим именем.\n' ;;
        no_reality) ui_text 'The managed REALITY inbound connection was not found. Nothing was changed. Check the installation and its REALITY connection in the panel before retrying.\n' 'Управляемое входящее подключение REALITY не найдено. Ничего не изменено. Перед повтором проверьте установку и её подключение REALITY в панели.\n' ;;
        ambiguous_reality) ui_text 'More than one suitable REALITY inbound connection was found. Nothing was changed. Check the installation and select the intended connection in the panel before retrying.\n' 'Найдено несколько подходящих входящих подключений REALITY. Ничего не изменено. Перед повтором проверьте установку и нужное подключение в панели.\n' ;;
        already_connected) ui_text 'An entry role is already configured or partly configured. Nothing was changed. Choose Disable before connecting an exit again.\n' 'Входная роль уже настроена или настроена частично. Ничего не изменено. Перед новым подключением выхода выберите «Отключить».\n' ;;
        warp_active) cascade_warp_notice ;;
        intercepted) ui_text 'Routing rule %s catches traffic before Cascade. Nothing was changed. Disable or delete this rule in the panel under Routing, then reconnect.\n' 'Правило маршрутизации %s перехватывает трафик до каскада. Ничего не изменено. Выключите или удалите это правило в разделе «Маршрутизация» панели, затем повторите подключение.\n' "$number" ;;
        link_invalid)
            cascade_link_reason "$reason"; printf '\n'
            if [[ $mode == exit-create ]]; then
                ui_text 'The new cascade client was removed. Check the REALITY connection in the panel and create the key again.\n' 'Новый клиент cascade удалён. Проверьте подключение REALITY в панели и повторите создание ключа.\n'
            else ui_text 'Nothing was changed. Use the complete vless:// key-link from Create key on the exit server; make sure it was not cut off.\n' 'Ничего не изменено. Используйте полную ключ-ссылку vless:// из пункта «Создать ключ» на выходном сервере; проверьте, что она не обрезана.\n'; fi ;;
        test_failed) ui_text 'The exit connection test failed. Nothing was changed. Check the link, that the exit server is running and reachable on port 443, and that the key was copied after its last Change Domains.\n' 'Проверка подключения к выходу не прошла. Ничего не изменено. Проверьте ссылку, что выходной сервер работает и доступен по порту 443, а ключ скопирован после последней смены доменов (Change Domains).\n' ;;
        failed) cascade_failure_text "$mode" "$reason" "$number" ;;
        failed_rollback)
            ui_refuse "$(ui_text 'Could not confirm rollback. Some Cascade settings may remain. Open Xray Configs in the panel, inspect the CASCADE routing rules and cascade-exit under Outbounds, and remove the remaining Cascade elements if needed before retrying.' 'Не удалось подтвердить откат. Настройки каскада могли остаться. Откройте «Конфигурации Xray» в панели, проверьте правила маршрутизации CASCADE и cascade-exit в разделе «Исходящие». При необходимости удалите оставшиеся элементы каскада перед повтором.')"
            [[ $reason != foreign_reference ]] || cascade_foreign_notice
            if [[ $(cascade_field xray_running) == false ]]; then
                ui_text 'Xray is stopped or has an error. Check its settings, start it in the panel and check Status.\n' 'Xray остановлен или работает с ошибкой. Проверьте его настройки, запустите в панели и проверьте «Состояние».\n'
            fi ;;
        failed_cleanup) ui_refuse "$(ui_text 'Could not confirm cleanup of the cascade client. It may remain. Open Clients in the panel, inspect this client and remove it if appropriate before retrying.' 'Не удалось подтвердить удаление клиента cascade после ошибки. Он мог остаться. Откройте «Клиенты» в панели, проверьте этого клиента и при необходимости удалите перед повтором.')" ;;
        not_ours) ui_text 'The cascade client does not match the exit role created by this manager. Nothing was deleted. Check this client in the panel and decide whether to keep it.\n' 'Клиент cascade не соответствует выходной роли, созданной этим менеджером. Ничего не удалено. Проверьте этого клиента в панели и решите, нужно ли его сохранять.\n' ;;
        foreign_reference) cascade_foreign_notice ;;
        panel_error)
            if [[ $reason == session_failed ]]; then cascade_failure_text "$mode" "$reason" "$number"
            else ui_refuse "$(ui_text 'Could not read the panel settings. This request made no changes. Check panel access and the local installation, then retry.' 'Не удалось прочитать настройки панели. Этот запрос ничего не изменил. Проверьте доступ к панели и локальную установку, затем повторите действие.')"; fi ;;
        *) ui_refuse "$(ui_text 'Could not read or confirm the panel result. This check made no changes; an earlier operation may still need inspection. Open the panel and check Cascade status before retrying.' 'Не удалось прочитать или подтвердить ответ панели. Эта проверка ничего не изменила; результат предыдущего действия может требовать проверки. Откройте панель и проверьте состояние каскада перед повтором.')" ;;
    esac
    if [[ $mode == entry-status && ( $state == active || $state == inconsistent ) ]]; then
        cascade_xray_notice
        [[ $(cascade_field warp) != true ]] || cascade_warp_notice
        cascade_custom_warning
        [[ $state != active && $state != inconsistent ]] || cascade_awg_notice
        ui_text 'This status check changed no settings.\n' 'Проверка состояния ничего не изменила в настройках.\n'
    fi
    return 0
}

cascade_read_roles() {
    cascade_call exit-status || return 1
    cascade_exit_result=$cascade_result
    cascade_call entry-status || return 1
    cascade_entry_result=$cascade_result
}

cascade_confirm() {
    local answer
    ui_text 'Continue? [y/N]: ' 'Продолжить? [y/N]: '
    IFS= read -r answer || return 1
    [[ $answer == y || $answer == Y ]]
}

cascade_action() (
    # Disable tracing before reading any credential or link, including inherited
    # exported variables. Subshell scope also clears everything on cancellation.
    set +x
    unset cascade_username cascade_password cascade_link cascade_result cascade_exit_result cascade_entry_result
    local action=$1 CASCADE_STAGE='' cascade_username='' cascade_password='' cascade_link=''
    local cascade_result='' cascade_exit_result='' cascade_entry_result='' cascade_attempt=0 cascade_code=0 cascade_state=''
    local cascade_domain='' cascade_path='' state answer cascade_action_result=0 cascade_removed_exit=0
    trap 'unset cascade_username cascade_password cascade_link cascade_result cascade_exit_result cascade_entry_result; [[ -z "$CASCADE_STAGE" ]] || rm -rf -- "$CASCADE_STAGE"' EXIT
    trap 'ui_refuse "$(ui_text "Action interrupted. Changes may remain. Open the panel and check Cascade status before retrying." "Действие прервано. Изменения могли остаться. Перед повтором откройте панель и проверьте состояние каскада.")"; exit 130' INT
    trap 'exit 143' TERM
    acquire_stack_lock || exit $?
    recover_domain_operation || exit $?
    prepare_cascade_tools && cascade_panel_context || {
        ui_refuse "$(ui_text 'Could not prepare the Cascade helper or read the local panel address. Nothing was changed. Check that this is a working managed installation and retry.' 'Не удалось подготовить модуль каскада или прочитать адрес локальной панели. Ничего не изменено. Проверьте, что это работающая управляемая установка, и повторите действие.')"
        exit 1
    }
    ui_title "$(ui_text 'CASCADE' 'КАСКАД')"
    case "$action" in
        1) ui_wrap '38;5;167' "$(ui_text 'Create a key-link on this exit server. It will add one cascade client; existing clients will be preserved. Copy the resulting key to your entry server.' 'Создание ключа-ссылки на этом выходном сервере. Будет добавлен один клиент cascade; существующие клиенты сохранятся. Полученный ключ скопируйте на входной сервер.')" ;;
        2) ui_wrap '38;5;167' "$(ui_text 'Connect this entry server to an exit server using its key-link. The manager checks the settings before asking for the link. Applying changes may briefly interrupt all users.' 'Подключение этого входного сервера к выходному по ключу-ссылке. Менеджер проверит настройки до запроса ссылки. Применение изменений может ненадолго прервать соединения всех пользователей.')"; cascade_awg_notice ;;
        3) ui_wrap '38;5;167' "$(ui_text 'Check the exit and entry roles on this server. This action only reads settings and changes nothing. Use the summary to choose your next action.' 'Проверка выходной и входной ролей этого сервера. Действие только читает настройки и ничего не меняет. По сводке выберите следующее действие.')" ;;
        4) ui_wrap '38;5;167' "$(ui_text 'Check which Cascade roles exist, then confirm removal separately for each role. Nothing is deleted without confirmation. Review the consequences before continuing.' 'Проверка ролей каскада и отдельное подтверждение удаления каждой роли. Без подтверждения ничего не удаляется. Перед продолжением прочитайте последствия.')" ;;
    esac
    ui_frame
    cascade_credentials || exit 0
    case "$action" in
        1) cascade_call exit-create || exit 1; cascade_show_result exit-create; exit "$cascade_code" ;;
        2)
            cascade_call entry-status || exit 1
            state=$cascade_state
            case "$state" in
                active|inconsistent) cascade_result='{"state":"already_connected"}'; cascade_show_result entry-connect; exit 1 ;;
                absent) ;;
                *) cascade_show_result entry-status; exit 1 ;;
            esac
            if [[ $(cascade_field xray) != running ]]; then
                cascade_xray_notice
                ui_text 'Nothing was changed. Retry connecting after Xray starts.\n' 'Ничего не изменено. Повторите подключение после запуска Xray.\n'
                exit 1
            fi
            if [[ $(cascade_field warp) == true ]]; then cascade_warp_notice; exit 1; fi
            if [[ -n $(cascade_field custom_rules) ]]; then
                cascade_custom_warning
                ui_text 'Continue connecting? [y/N]: ' 'Продолжить подключение? [y/N]: '
                IFS= read -r answer || exit 0
                [[ $answer == y || $answer == Y ]] || { ui_text 'Cancelled. Nothing was changed.\n' 'Отменено. Ничего не изменено.\n'; exit 0; }
            fi
            ui_text 'Paste the exit key-link (visible, not saved): ' 'Вставьте ключ-ссылку выхода (ввод видимый, нигде не сохраняется): '
            IFS= read -r cascade_link || exit 0
            cascade_call entry-connect || exit 1
            cascade_show_result entry-connect
            exit "$cascade_code" ;;
        3)
            cascade_read_roles || exit 1
            ui_section "$(ui_text 'EXIT ROLE' 'ВЫХОДНАЯ РОЛЬ')"
            cascade_result=$cascade_exit_result; cascade_show_result exit-status
            [[ $(cascade_field state) != panel_error ]] || cascade_action_result=1
            ui_section "$(ui_text 'ENTRY ROLE' 'ВХОДНАЯ РОЛЬ')"
            cascade_result=$cascade_entry_result; cascade_show_result entry-status
            [[ $(cascade_field state) != panel_error ]] || cascade_action_result=1 ;;
        4)
            cascade_read_roles || exit 1
            cascade_result=$cascade_exit_result; state=$(cascade_field state)
            if [[ $state == ready || $state == inconsistent ]]; then
                ui_title "$(ui_text 'DISABLE EXIT ROLE' 'ОТКЛЮЧЕНИЕ ВЫХОДНОЙ РОЛИ')"
                ui_wrap '38;5;208' "$(ui_text 'The cascade client will be deleted. Entry servers using this exit will no longer send traffic through it. Nothing has been deleted yet. Confirm only if you want to disconnect these servers.' 'Клиент cascade будет удалён. Входные серверы, использующие этот выход, больше не смогут передавать через него трафик. Пока ничего не удалено. Подтверждайте, только если хотите отключить эти серверы.')"
                if cascade_confirm; then
                    cascade_call exit-remove || exit 1; cascade_show_result exit-remove
                    if (( cascade_code == 0 )); then cascade_removed_exit=1; else cascade_action_result=1; fi
                fi
            else cascade_show_result exit-status; [[ $state != panel_error ]] || cascade_action_result=1; fi
            cascade_result=$cascade_entry_result; state=$(cascade_field state)
            if [[ $state == active || $state == inconsistent ]]; then
                ui_title "$(ui_text 'DISABLE ENTRY ROLE' 'ОТКЛЮЧЕНИЕ ВХОДНОЙ РОЛИ')"
                ui_wrap '38;5;208' "$(ui_text 'The cascade-exit outgoing connection and three CASCADE routing rules will be removed. Your rules and standard panel rules will be preserved. Applying changes may briefly interrupt all users. Nothing has been removed yet. Confirm to stop using the exit server.' 'Будут удалены исходящее подключение cascade-exit и три правила маршрутизации CASCADE. Ваши правила и стандартные правила панели сохранятся. Применение изменений может ненадолго прервать соединения всех пользователей. Пока ничего не удалено. Подтвердите, чтобы перестать использовать выходной сервер.')"
                if cascade_confirm; then
                    cascade_call entry-disable || exit 1; cascade_show_result entry-disable
                    (( cascade_code == 0 )) || cascade_action_result=1
                fi
            else
                if [[ $state != absent ]] || (( ! cascade_removed_exit )); then cascade_show_result entry-status; fi
                [[ $state != panel_error ]] || cascade_action_result=1
            fi ;;
    esac
    exit "$cascade_action_result"
)

cascade_menu() {
    local choice status
    while true; do
        ui_header "$(ui_text 'CASCADE' 'КАСКАД')"
        ui_text '\n  1. Create key (exit server)\n  2. Connect exit server (entry server)\n  3. Status\n  4. Disable\n' '\n  1. Создать ключ (выходной сервер)\n  2. Подключить выходной сервер (входной сервер)\n  3. Состояние\n  4. Отключить\n'
        ui_back "$(ui_text '  0. Back' '  0. Назад')"
        printf '\n'; ui_prompt
        IFS= read -r choice || return 0
        case "$choice" in
            0) return 0 ;;
            1|2|3|4) cascade_action "$choice"; status=$?; (( status != 130 && status != 143 )) || return "$status" ;;
            *) ui_text 'Invalid selection.\n' 'Неверный выбор.\n' ;;
        esac
    done
}

server_details_data() {
    python3 -I - "$1" "${2:-/}" <<'SERVER_DETAILS'
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from urllib.parse import urlsplit

db_path, root = map(Path, sys.argv[1:])
nginx = root / 'etc/nginx'


def read(path):
    try:
        return path.read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return ''


def hostname(name):
    return isinstance(name, str) and len(name) <= 253 and '.' in name and all(
        re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label) for label in name.split('.'))


def login(value):
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def location(config, path):
    return re.search(r'^\s*location\s+' + re.escape(path) + r'\s*\{', config, re.M)


def subscription(settings, domain, suffix, includes):
    path = settings.get('sub' + suffix + 'Path', '')
    try:
        url = urlsplit(settings.get('sub' + suffix + 'URI', ''))
        if (url.scheme == 'https' and url.hostname == domain and url.username is None and
                isinstance(path, str) and re.fullmatch(r'/[A-Za-z0-9_-]+/', path) and
                url.path == path and location(includes, path)):
            port = ':' + str(url.port) if url.port else ''
            return 'https://' + domain + port + path
    except ValueError:
        pass
    return ''


def adguard(panel, vhost, declared):
    folder = root / 'opt/AdGuardHome'
    if not declared and not folder.exists():
        return 'absent', '', '', ''
    try:
        meta = json.loads(read(folder / 'managed.json'))
        path, port = meta['path'], meta['web_port']
        if (meta['domain'] != panel or not isinstance(path, str) or
                not re.fullmatch(r'adg-[A-Za-z0-9]{12}', path) or type(port) is not int or
                not 10000 <= port <= 65535 or 'include /etc/nginx/snippets/x-ui-auto-optional/*.conf;' not in vhost):
            return '', '', '', ''
    except (ValueError, KeyError, TypeError):
        return '', '', '', ''

    snippet = nginx / 'snippets/x-ui-auto-optional/adguard.conf'
    config = read(snippet)
    if not location(config, '^~ /' + path + '/'):
        return '', '', '', ''
    users = re.search(r'^users:[ \t]*\n((?:[ \t-][^\n]*\n?)*)', read(folder / 'AdGuardHome.yaml'), re.M)
    names = []
    if users:
        for raw in re.findall(r'^[ \t]*-[ \t]+name:[ \t]*([^\r\n]+)', users[1], re.M):
            if raw.startswith('"'):
                try:
                    name, _ = json.JSONDecoder().raw_decode(raw)
                except ValueError:
                    continue
            elif raw.startswith("'"):
                quoted = re.match(r"'((?:[^']|'')*)'", raw)
                name = quoted[1].replace("''", "'") if quoted else ''
            else:
                name = re.split(r'[ \t]+#', raw, maxsplit=1)[0].rstrip()
            if login(name):
                names.append(name)

    doh_path = meta.get('doh_path', 'dns-query')
    doh = ''
    if (('doh_path' not in meta or (isinstance(doh_path, str) and re.fullmatch(r'dns-[A-Za-z0-9]{12}', doh_path)))
            and location(config, '= /' + doh_path)):
        helper = root / 'usr/local/lib/3x-ui-pro/managed-adguard.sh'
        try:
            # Only the project-owned installed renderer, without config/service probes.
            chain = [helper, *(p for p in helper.parents if p.is_relative_to(root))]
            if helper.is_file() and all(p.lstat().st_uid == 0 and not p.is_symlink() and
                                        not p.lstat().st_mode & 0o022 for p in chain):
                for variant in ('', 'pre-ip-headers', 'legacy') if 'doh_path' not in meta else ('', 'pre-ip-headers'):
                    rendered = subprocess.check_output([
                        'bash', '-c', 'source "$1" && AGH_PATH=$2 AGH_WEB_PORT=$3 AGH_DOH_PATH=$4 agh_snippet "$5"',
                        'server-details', str(helper), path, str(port), doh_path, variant,
                    ], stderr=subprocess.DEVNULL, env={'PATH': '/usr/bin:/bin'}, timeout=3)
                    if rendered == snippet.read_bytes():
                        doh = 'https://' + panel + '/' + doh_path
                        break
        except (OSError, subprocess.SubprocessError):
            pass
    return 'present', 'https://' + panel + '/' + path + '/', ', '.join(names), doh


try:
    state = json.loads(read(db_path.parent / 'auto-nginx-managed.json'))
    domains, roles = state['domains'], state['inbound_roles']
    panel, reality = domains['panel'], domains['reality']
    owner = state['installed_by']
    if (state['format'] != 1 or state['layout'] != 'nginx-stream-v1' or
            not (owner == 'legacy-v2.1.7-layout' or re.fullmatch(r'source@[0-9a-f]{40}', owner)) or
            not hostname(panel) or not hostname(reality) or panel == reality):
        sys.exit(2)

    with closing(sqlite3.connect(db_path.absolute().as_uri() + '?mode=ro', uri=True, timeout=3)) as db:
        db.execute('BEGIN')
        settings = dict(db.execute("SELECT key,value FROM settings WHERE key IN ("
            "'webCertFile','webBasePath','subURI','subPath','subEnable','subJsonURI','subJsonPath','subJsonEnable')"))
        if settings.get('webCertFile') != '/root/cert/' + panel + '/fullchain.pem':
            sys.exit(2)
        names = [row[0] for row in db.execute('SELECT username FROM users ORDER BY id') if login(row[0])]

        def role_name(role, field):
            row = db.execute("SELECT json_extract(stream_settings, ?) FROM inbounds "
                             "WHERE id=? AND protocol='vless' AND json_valid(stream_settings)",
                             (field, roles.get(role))).fetchone()
            return row[0] if row else None

        if role_name('reality', '$.realitySettings.serverNames[0]') != reality:
            sys.exit(2)
        vision = domains.get('vision')
        vision = ('absent' if not vision and not roles.get('vision') else
                  vision if hostname(vision) and role_name('vision', '$.tlsSettings.serverName') == vision else '')
        try:
            count = db.execute("SELECT COUNT(DISTINCT c.sub_id) FROM clients c "
                "JOIN client_inbounds ci ON ci.client_id=c.id JOIN inbounds i ON i.id=ci.inbound_id "
                "WHERE c.enable=1 AND i.enable=1 AND c.sub_id<>'' "
                "AND i.protocol IN ('vless','trojan','hysteria','amneziawg')").fetchone()[0]
        except sqlite3.OperationalError as error:
            if not str(error).startswith(('no such table:', 'no such column:')):
                raise
            count = ''
except sqlite3.DatabaseError as error:
    code = getattr(error, 'sqlite_errorcode', 0) & 0xff
    sys.exit(3 if code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED, sqlite3.SQLITE_READONLY,
                           sqlite3.SQLITE_IOERR, sqlite3.SQLITE_CANTOPEN) else 2)
except (ValueError, OSError, KeyError, TypeError, AttributeError):
    sys.exit(2)

site = nginx / 'sites-available' / panel
try:
    target = (nginx / 'sites-enabled' / panel).readlink()
    vhost = read(site) if target in (Path('/etc/nginx/sites-available') / panel,
                                    Path('../sites-available') / panel, site) else ''
except OSError:
    vhost = ''
includes = read(nginx / 'snippets/includes.conf') if 'include /etc/nginx/snippets/includes.conf;' in vhost else ''
web_path = settings.get('webBasePath')
panel_url, diagnostics = '', ''
if isinstance(web_path, str) and re.fullmatch(r'/[A-Za-z0-9_-]+/', web_path) and location(vhost, web_path):
    panel_url = 'https://' + panel + web_path
    if location(vhost, '= ' + web_path + 'diag'):
        diagnostics = panel_url + 'diag'

dot = panel if (nginx / 'stream-dot.d/adguard-dot.conf').is_file() else ''
for value in (panel_url, ', '.join(names), diagnostics,
              subscription(settings, panel, '', includes), settings.get('subEnable'),
              subscription(settings, panel, 'Json', includes), settings.get('subJsonEnable'), count,
              *adguard(panel, vhost, (state.get('features') or {}).get('adguard')), reality, vision, dot):
    print(value if value is not None and str(value).isprintable() else '')
SERVER_DETAILS
}

server_details_row() {
    local LC_ALL=C.UTF-8 label=$1 value=$2 style=${3:-value} width=${4:-0}
    local prefix padding=0 info_color='' info_reset=''
    if [[ $style == inf ]] && msg_color_enabled; then
        info_color=$'\e[1;38;5;107m' info_reset=$'\e[0m'
    fi
    if (( width > ${#label} )); then padding=$((width - ${#label})); fi
    printf -v prefix '    %s%*s' "$label" "$padding" ''
    if (( ! width )); then
        printf '%s' "$prefix"
        prefix=''
    fi
    if [[ -z $value && $width == 0 ]]; then
        msg_warn "$(ui_text 'not found' 'не найдено')"
    else
        case "$style" in
            ok|inf|warn|err)
                if (( width && ${#prefix} + ${#value} > 76 )); then
                    local line continuation
                    printf -v continuation '%*s' "${#prefix}" ''
                    while IFS= read -r line; do
                        if [[ $style == inf ]]; then
                            printf '%s%s%s\n' "$info_color" "$prefix$line" "$info_reset"
                        else "msg_$style" "$prefix$line"; fi
                        prefix=$continuation
                    done < <(ui_wrap '' "$value" "$((76 - ${#prefix}))")
                else
                    if [[ $style == inf ]]; then
                        printf '%s%s%s\n' "$info_color" "$prefix$value" "$info_reset"
                    else "msg_$style" "$prefix$value"; fi
                fi
                ;;
            plain) printf '%s%s\n' "$prefix" "$value" ;;
            *) printf '%s' "$prefix"; ui_note '%s' '%s' "$value"; printf '\n' ;;
        esac
    fi
}

server_details_enabled() {
    case "$1" in
        true) ui_text 'enabled' 'включена' ;;
        false) ui_text 'disabled' 'выключена' ;;
    esac
}

server_details_action() {
    local data
    local -a fields
    ui_section "$(ui_text 'My server details' 'Данные моего сервера')"
    if (( EUID != 0 )); then
        msg_err "$(ui_text 'Root required' 'Нужен root')"
        return 0
    fi
    if [[ ! -e $XUIDB && ! -L $XUIDB ]]; then
        ui_wrap '1;33' "$(ui_text '3X-UI AUTO NGINX server not found. Select option 1 (Installation).' 'Сервер 3X-UI AUTO NGINX не найден. Выберите пункт 1 (Установка).')"
        return 0
    fi
    if data=$(server_details_data "$XUIDB" 2>/dev/null); then
        mapfile -t fields <<< "$data"
    else
        if [[ $? == 3 ]]; then
            ui_wrap '1;33' "$(ui_text 'Could not read a consistent view of the 3X-UI database. Server details were not shown.' 'Не удалось согласованно прочитать базу 3X-UI. Данные сервера не показаны.')"
        else
            ui_wrap '1;33' "$(ui_text 'This server was not recognized as an installation of this project. Addresses were hidden to avoid showing incorrect data. If your server already works, do not reinstall: Installation will erase it.' 'Сервер не распознан как установленный этим проектом. Адреса не показаны, чтобы не показать неверные. Если сервер уже работает, ничего не переустанавливайте: пункт Установка его сотрёт.')"
        fi
        return 0
    fi

    msg_inf "$(ui_text '  3x-ui panel' '  Панель 3x-ui')"
    server_details_row "$(ui_text 'Address:      ' 'Адрес:        ')" "${fields[0]-}"
    server_details_row "$(ui_text 'Login:        ' 'Логин:        ')" "${fields[1]-}"
    server_details_row "$(ui_text 'Diagnostics:  ' 'Диагностика:  ')" "${fields[2]-}"
    printf '\n'
    msg_inf "$(ui_text '  Subscriptions' '  Подписки')"
    server_details_row "$(ui_text 'Address:      ' 'Адрес:        ')" "${fields[3]-}"
    server_details_row "$(ui_text 'RAW status:   ' 'Статус RAW:   ')" "$(server_details_enabled "${fields[4]-}")" plain
    server_details_row "$(ui_text 'JSON address: ' 'Адрес JSON:   ')" "${fields[5]-}"
    server_details_row "$(ui_text 'JSON status:  ' 'Статус JSON:  ')" "$(server_details_enabled "${fields[6]-}")" plain
    server_details_row "$(ui_text 'Active:       ' 'Активных:     ')" "${fields[7]-}"
    printf '\n'
    msg_inf '  AdGuard Home'
    if [[ ${fields[8]-} == absent ]]; then
        msg_warn "$(ui_text '    not installed' '    не установлен')"
    else
        server_details_row "$(ui_text 'Panel:        ' 'Панель:       ')" "${fields[9]-}"
        server_details_row "$(ui_text 'Login:        ' 'Логин:        ')" "${fields[10]-}"
        server_details_row 'DoH:          ' "${fields[11]-}"
    fi
    if [[ -n ${fields[14]-} ]]; then
        server_details_row 'DoT:          ' "$(ui_text '%s, port 853' '%s, порт 853' "${fields[14]}")" plain
    else
        server_details_row 'DoT:          ' "$(ui_text 'not enabled' 'не включён')" plain
    fi
    printf '\n'
    msg_inf "$(ui_text '  Domains' '  Домены')"
    server_details_row 'REALITY:      ' "${fields[12]-}"
    if [[ ${fields[13]-} == absent ]]; then
        server_details_row 'Vision:       ' "$(ui_text 'not configured' 'не настроен')" warn
    else
        server_details_row 'Vision:       ' "${fields[13]-}"
    fi
    printf '\n'
    ui_wrap '2' "$(ui_text '  Passwords are stored in protected form and cannot be shown.' '  Пароли хранятся только в защищённом виде, показать их нельзя.')"
}

# Keep URLs intact even on terminals narrower than the link.
ui_columns() {
    local rows width=
    if [[ -t 0 ]]; then read -r rows width < <(stty size 2>/dev/null) || :; fi
    if [[ ! $width =~ ^[1-9][0-9]{1,3}$ ]]; then width=${COLUMNS:-80}; fi
    [[ $width =~ ^[1-9][0-9]{1,3}$ ]] || width=80
    (( width <= 78 )) || width=78
    printf '%s' "$width"
}

vpm_line() {
    ui_wrap "$1" "$(ui_text "$2" "$3")" "$width"
}

vpm_logo() {
    local gold='' bold='' reset='' top='' middle='' bottom=''
    if msg_color_enabled; then
        gold=$'\e[1;38;5;172m' bold=$'\e[1m' reset=$'\e[0m'
    fi
    if (( width >= 62 )) && [[ ${1:-} != compact ]]; then
        top='                  ⣀⣀⣠⣤⣤⣤⡶⣢⢄⡀'
        middle='⣤⣀⣀         ⢀⣠⣴⣶⣿⡽⡻⠛⠑⠵⡪⡪⡑⢕⢌⡢⣀  ⢀⠌'
        bottom='⠉⠉⠛⠛⠛⠓⠒⠶⠶⠶⠿⠿⠿⠿⠷⠓⠉    ⠈⠪⡪⡢⡑⢌⠢⡑⣔⡡⠊'
    fi
    printf '\n%s██    %s██%s  VPS %sPREMIUM    %s%s\n' "$bold" "$gold" "$reset" "$gold" "$top" "$reset"
    printf ' %s██  %s██%s   MANAGER%s        %s%s\n' "$bold" "$gold" "$reset" "$gold" "$middle" "$reset"
    printf '  %s██%s██%s    by xPROMSx%s     %s%s\n' "$bold" "$gold" "$reset" "$gold" "$bottom" "$reset"
    if [[ $top ]]; then printf '%s%*s⠈⠚⠮⠶⣵⣮⣾⣽⢿%s\n' "$gold" 49 '' "$reset"; fi
}

vpm_link() {
    local base=https://xpromsx.github.io/3x-ui-auto-nginx url
    [[ $UI_LANG != en ]] || base+=/en
    case $1 in
        demo)    vpm_line '1' 'Interactive browser demo · No installation' 'Интерактивное демо в браузере без установки'
                 url=$base/premium/#demo ;;
        compare) vpm_line '1' 'Compare VPM and AUTO NGINX' 'Сравнить VPM с AUTO NGINX'
                 url=$base/premium/#compare ;;
        guide)   vpm_line '1' 'Step-by-step transfer guide' 'Пошаговая инструкция по переносу'
                 url=$base/premium/guide/transfer/#auto ;;
        tribute) vpm_line '1' 'Subscribe through Tribute' 'Оформить подписку через Tribute'
                 url=https://web.tribute.tg/s/1fBI ;;
        bot)     vpm_line '1' 'Install and activate with VPM Assistant' 'Установка и активация через VPM Assistant'
                 url=https://t.me/VPManagerApp ;;
    esac
    printf '%s\n' "$url"
}

vpm_pitch() {
    local indent=${1:-} join=' '
    if (( width < 60 )); then join=$'\n'"$indent"; fi
    ui_wrap '' "$indent$(ui_text '3X-UI, Telegram Proxy and%sAdGuard Home in one menu.' '3X-UI, Telegram Proxy и%sAdGuard Home в одном меню.' "$join")" "$width"
    ui_wrap '' "$indent$(ui_text 'One place for updates%sand backups.' 'Единый центр обновлений%sи резервного копирования.' "$join")" "$width"
    if [[ $indent ]]; then
        ui_wrap '38;5;172' "$indent$(ui_text 'Try the demo in your browser.%sNo installation needed →' 'Попробуйте демо в браузере%sбез установки →' "$join")" "$width"
    fi
}

vpm_after_install() {
    local width
    width=$(ui_columns)
    vpm_logo compact
    vpm_pitch
    vpm_link compare
    vpm_link demo
}

manager_home() {
    local width
    width=$(ui_columns)
    if (( width < 60 )); then
        printf '\n'
        msg_inf "3X-UI AUTO NGINX $MANAGER_VERSION"
        ui_wrap '2' '© xPROMSx · github.com/xPROMSx/3x-ui-auto-nginx' "$width"
        msg_inf "$(ui_text 'MAIN MENU' 'ГЛАВНОЕ МЕНЮ')"
    else
        ui_header "$(ui_text 'MAIN MENU' 'ГЛАВНОЕ МЕНЮ')" 1
    fi
    ui_text '  [1] Installation\n  [2] Change Domains\n  [3] Backups\n' '  [1] Установка\n  [2] Смена доменов\n  [3] Резервные копии\n'
    printf '  [4] Telegram Web Proxy Manager\n'
    ui_text '  [5] Cascade\n  [6] My server details\n\n' '  [5] Каскад\n  [6] Данные моего сервера\n\n'
    ui_wrap '1;38;5;172' '  [7] VPS PREMIUM MANAGER' "$width"
    vpm_pitch '      '
    case ${1:-none} in
        recover:*|close-retained:*) ui_text '\n  [R] Recover interrupted Update\n' '\n  [R] Восстановление после Update\n' ;;
        unknown|invalid|invalid:*) recovery_problem "$1" "$width" ;;
        *) printf '\n' ;;
    esac
    ui_back "$(ui_text '  [0] Exit' '  [0] Выход')"
    if (( width >= 60 )); then ui_rule; fi
    ui_text '  Select an option: ' '  Выберите пункт: '
}

vpm_safety() {
    vpm_line '1;38;5;172' 'Reinstalling Ubuntu erases all data on that VPS. First save the archive and other data you need off the source VPS.' 'Переустановка Ubuntu удалит данные сервера. Сначала сохраните архив и нужные данные вне исходного VPS.'
    vpm_line '' 'If you have a second VPS, keep the old installation until you verify the transfer.' 'Если есть второй VPS, сохраните старую установку до проверки переноса.'
}

vpm_screen() {
    local accent='1;38;5;172'
    [[ $1 == archive ]] || vpm_logo
    case "$1" in
        info)
            vpm_line "$accent" 'App management and independent updates' 'Управление приложениями и независимые обновления'
            vpm_line '' 'Manage 3X-UI, Telegram Proxy and AdGuard Home in one menu.' 'Управляйте 3X-UI, Telegram Proxy и AdGuard Home в одном меню.'
            vpm_line '' 'Update 3X-UI, Xray and Nginx settings separately.' 'Обновляйте 3X-UI, Xray и настройки Nginx по отдельности.'
            vpm_line "$accent" 'One backup for all VPM apps' 'Общая резервная копия приложений VPM'
            vpm_line '' 'Save clients, settings, sites and certificates together.' 'Сохраните клиентов, настройки, сайты и сертификаты в одном архиве.'
            vpm_line "$accent" 'Cascades with two VPSs and one 3X-UI panel' 'Каскады с двумя VPS и одной панелью 3X-UI'
            vpm_line '' 'Connect your own servers. The exit VPS only needs Xray.' 'Соедините свои серверы. На выходном VPS достаточно Xray.'
            vpm_line "$accent" 'Transfer clients and keep subscription links' 'Перенос клиентов с сохранением ссылок на подписки'
            vpm_line '' 'Point your existing panel domain to the new VPS.' 'Направьте прежний домен панели на новый VPS.'
            printf '\n'
            vpm_link demo
            printf '\n'
            vpm_line '1' '[1] Prepare to transfer clients from AUTO NGINX' '[1] Подготовить перенос клиентов из AUTO NGINX'
            vpm_line '1' '[2] Subscription benefits and VPM setup' '[2] Что входит в подписку и как установить VPM'
            vpm_line '' '[0] Back to the main menu' '[0] Вернуться в главное меню'
            return ;;
        links)
            vpm_line "$accent" 'SUBSCRIPTION AND SETUP' 'ПОДПИСКА И УСТАНОВКА'
            vpm_line '' 'Choose 3X-UI with a panel or standalone Xray. Telegram Proxy, AdGuard Home and support in a private group are included.' 'Выберите 3X-UI с панелью или Xray без неё. В подписку входят Telegram Proxy, AdGuard Home и помощь в закрытой группе.'
            vpm_line '' 'One backup covers all VPM apps, clients, settings, sites and certificates.' 'Общая копия приложений VPM сохраняет клиентов, настройки, сайты и сертификаты.'
            vpm_line '' 'Join the private group after payment. Get the installation command from the official bot.' 'После оплаты вступите в закрытую группу. Получите команду установки у официального бота.'
            printf '\n'
            vpm_link compare
            vpm_link tribute
            vpm_link bot
            vpm_link guide
            printf '\n'
            vpm_line '1' '[1] Prepare to switch' '[1] Подготовить переход' ;;
        prepare)
            vpm_line "$accent" 'SWITCH FROM AUTO NGINX' 'ПЕРЕХОД С AUTO NGINX'
            vpm_line '' 'Use Backup v3 from AUTO NGINX 3.1.0 or later.' 'Нужен Backup v3 из AUTO NGINX версии 3.1.0 или новее.'
            vpm_line '' 'The target VPS needs a clean Ubuntu 24.04 or 26.04 amd64 installation, public IPv4, root SSH access and DNS access.' 'Для целевого VPS нужны чистая Ubuntu 24.04 или 26.04 amd64, публичный IPv4, доступ по SSH от root и доступ к DNS.'
            vpm_line '' 'Keep the panel domain to preserve subscription links.' 'Чтобы сохранить ссылки на подписки, используйте прежний домен панели.'
            printf '\n'
            vpm_line '' 'Record each client’s connection assignments. All clients will get the same set of connections on the new panel. Some may gain additional connections until you restore individual restrictions.' 'Запишите индивидуальные привязки клиентов к подключениям. На новой панели все получат общий набор подключений. Пока вы не вернёте ограничения, некоторым клиентам могут стать доступны дополнительные подключения.'
            vpm_line '' 'Expiry dates, traffic limits and disabled status remain in effect. Set up cascades again.' 'Сроки, лимиты трафика и статус клиентов сохранятся. Настройте каскады заново.'
            printf '\n'
            vpm_line "$accent" 'Backups may briefly interrupt 3X-UI and AdGuard Home. Never share the archive. It contains passwords and private keys.' 'Копирование может ненадолго прервать работу 3X-UI и AdGuard Home. Никому не передавайте архив с паролями и закрытыми ключами.'
            printf '\n'
            vpm_line '1' '[1] Create a backup' '[1] Создать резервную копию'
            vpm_line '1' '[2] I already have a recent backup' '[2] Свежая копия уже есть' ;;
        archive)
            vpm_line '' 'VPM checks transfer eligibility on the target VPS.' 'Возможность переноса проверит VPM на целевом VPS.'
            vpm_line "$accent" 'Download the archive and verify its size in bytes.' 'Скачайте архив на компьютер и сверьте размер в байтах.'
            vpm_safety
            vpm_line '1' '[1] How to transfer clients' '[1] Как перенести клиентов' ;;
        guide)
            vpm_line "$accent" 'TRANSFER CLIENTS' 'ПЕРЕНОС КЛИЕНТОВ'
            vpm_safety
            vpm_line '' '1. Check the downloaded archive name and size in bytes.' '1. Сверьте имя скачанного архива и размер в байтах.'
            vpm_line '' '2. Install and activate VPM on clean Ubuntu. Leave the apps uninstalled.' '2. На чистой Ubuntu установите и активируйте VPM. Приложения пока не ставьте.'
            vpm_line '' '3. Upload the archive to /var/backups/vpm/ with its original name.' '3. Загрузите архив в /var/backups/vpm/ под исходным именем.'
            vpm_line '' '   Set root:root on both. Use 0700 for the directory and 0600 for the file.' '   Для файла и каталога укажите root:root. Права каталога 0700, архива 0600.'
            vpm_line '' '4. On the target VPS, check transfer eligibility in VPM [6] → [4]. Archive integrity alone is insufficient. Compare the client count with the old panel. Resolve any errors or differences before continuing.' '4. В VPM на целевом VPS откройте [6] → [4]. Проверьте возможность переноса. Проверки целостности недостаточно. Сверьте число клиентов со старой панелью. При ошибке или расхождении сначала выясните причину.'
            vpm_line '' '5. Set up DNS. During 3X-UI setup, select [2] Transfer clients from a backup.' '5. Настройте DNS. При установке 3X-UI выберите [2] Перенести клиентов из резервной копии.'
            vpm_line '' '6. Check clients and connections, restore individual restrictions and refresh subscriptions in the apps.' '6. Проверьте клиентов и подключения, верните индивидуальные ограничения и обновите подписки в приложениях.'
            vpm_link guide
            printf '\n'
            vpm_line '1' '[1] Subscription and setup' '[1] Подписка и установка' ;;
    esac
    vpm_line '' '[0] Back to VPM' '[0] В раздел VPM'
}

vpm_menu() {
    local page=info choice width
    while true; do
        width=$(ui_columns)
        vpm_screen "$page"
        ui_text '\nSelect an option: ' '\nВыберите пункт: '
        IFS= read -r choice || { vpm_eof=1; return 0; }
        case "$page:$choice" in
            info:0) return 0 ;;
            prepare:0|links:0|guide:0|archive:0) page=info ;;
            info:1|links:1) page=prepare ;;
            info:2|guide:1) page=links ;;
            prepare:1) backup_action backup vpm || return $?; page=archive ;;
            prepare:2|archive:1) page=guide ;;
            *) ui_text 'Invalid selection.\n' 'Неверный выбор.\n' ;;
        esac
    done
}

manager_menu() {
    local choice pending answer recovery_status=0 status=0 reported=0 completion vpm_eof=0
    UI_INTERACTIVE=1
    recover_domain_operation menu || recovery_status=$?
    while true; do
        reported=0
        pending=$(pending_operation)
        manager_home "$pending"
        IFS= read -r choice || return "$recovery_status"
        if (( recovery_status )) && [[ $choice == [1245] ]]; then
            recover_domain_operation menu || return $?
            recovery_status=0
        fi
        case "$choice" in
            0) return "$recovery_status" ;;
            r|R)
                case $pending in
                    close-retained:*)
                        ui_wrap '' "$(ui_text 'The failed Update kept the target installation. Closing it briefly stops 3X-UI, saves the current database and binaries and unlocks Backup and Restore.' 'После неудачного Update сохранена целевая установка. При закрытии 3X-UI ненадолго остановится. Менеджер сохранит текущую БД и бинарники, разблокирует Backup и Restore.')" "$(ui_columns)" ;;
                    recover:*)
                        ui_wrap '' "$(ui_text 'Recovery may stop services and roll back the database and files.' 'При восстановлении возможны остановка служб и откат базы данных и файлов.')" "$(ui_columns)" ;;
                    *) ui_text 'Invalid selection.\n' 'Неверный выбор.\n'; continue ;;
                esac
                ui_note 'Type YES to proceed: ' 'Для продолжения введите YES: '
                IFS= read -r answer || return "$recovery_status"
                [[ $answer == YES ]] || continue
                recovery_status=0
                recover_saved_update "$pending" || recovery_status=$?
                continue ;;
            1) run_installation; status=$?; (( status )) || return 0 ;;
            2)
                # Capture only fd 3. Ordinary output retains its original TTY.
                {
                    completion=$(UI_COMPLETION_FD=3 change_domains_action 3>&1 1>&4)
                    status=$?
                } 4>&1
                reported=1
                if (( status == 0 )) && [[ $completion == completed ]]; then return 0; fi ;;
            3)
                while true; do
                    ui_header "$(ui_text 'BACKUPS' 'РЕЗЕРВНЫЕ КОПИИ')"
                    ui_text '\n  1. Create backup\n  2. List backups\n  3. Restore backup\n  4. Restore clients and subscriptions\n' '\n  1. Создать резервную копию\n  2. Список резервных копий\n  3. Восстановить резервную копию\n  4. Восстановить клиентов и подписки\n'
                    ui_back "$(ui_text '  0. Back' '  0. Назад')"
                    printf '\n'; ui_prompt
                    IFS= read -r choice || return "$recovery_status"
                    reported=0
                    case "$choice" in
                        0) break ;;
                        1) backup_action backup; status=$? ;;
                        2) backup_action list; status=$? ;;
                        3)
                            {
                                completion=$(UI_COMPLETION_FD=3 backup_action restore 3>&1 1>&4)
                                status=$?
                            } 4>&1
                            reported=1
                            if (( status == 0 )) && [[ $completion == completed ]]; then return 0; fi ;;
                        4) restore_clients_action; status=$?; reported=1 ;;
                        *) ui_text 'Invalid selection.\n' 'Неверный выбор.\n'; continue ;;
                    esac
                    (( status == 0 )) || break
                done ;;
            4)
                recover_domain_operation || return $?
                {
                    completion=$(UI_COMPLETION_FD=3 telegram_manager_action 3>&1 1>&4)
                    status=$?
                } 4>&1
                if (( status == 0 )) && [[ $completion == completed ]]; then return 0; fi ;;
            5) cascade_menu; status=$?; reported=1 ;;
            6) server_details_action; continue ;;
            7) vpm_menu; status=$?; (( vpm_eof == 0 )) || return "$recovery_status" ;;
            *) ui_text 'Invalid selection.\n' 'Неверный выбор.\n'; continue ;;
        esac
        if (( status )); then
            if (( EUID != 0 )); then ui_text '' 'Для этой операции нужны права root. Запустите менеджер через sudo или от root.\n' >&2; fi
            if (( ! reported )); then
                msg_err "$(ui_text 'FAILED (exit %d). Check the reported recovery state before another operation.' 'FAILED (exit %d). Перед новой операцией проверьте указанное состояние восстановления.' "$status")" >&2
            fi
            return "$status"
        fi
    done
}

enable_agh_updates() (
    # Deliberately separate from run_installation(), including all error paths.
    acquire_stack_lock || exit $?
    local pending
    for pending in /var/lib/3x-ui-auto-nginx /var/lib/3x-ui-auto-nginx/change-domains; do
        [[ ! -L "$pending" ]] || exit 1
    done
    for pending in /var/lib/3x-ui-auto-nginx/change-domains/journal.json; do
        [[ ! -e "$pending" && ! -L "$pending" ]] || {
            msg_err 'Finish pending recovery before enabling AGH updates.'; exit 1;
        }
    done
    [[ ${PROJECT_REF:-} =~ ^[a-fA-F0-9]{40}$ || ${PROJECT_REF:-} =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || {
        msg_err 'AGH update enablement requires a fixed release asset or exact source SHA.'; exit 1;
    }
    pin_project_source || exit 1
    local AGH_TEMP changed=0 success=0 was_active state fragment drops index path
    local -a targets=(/usr/local/lib/3x-ui-pro/managed-adguard.sh /usr/local/bin/x-ui-backup
                      /opt/AdGuardHome/managed.json /etc/systemd/system/AdGuardHome.service
                      /opt/AdGuardHome/AdGuardHome-public.gpg)
    AGH_TEMP=$(mktemp -d /run/xui-agh-updates.XXXXXXXX) || exit 1
    trap 'rm -rf -- "$AGH_TEMP"' EXIT
    chmod 0700 "$AGH_TEMP" || exit 1
    # No archived/installed shell code is sourced to establish managed identity.
    python3 - "${targets[@]:0:4}" /opt/AdGuardHome/AdGuardHome /opt/AdGuardHome/AdGuardHome.yaml \
        /etc/nginx/snippets/x-ui-auto-optional/adguard.conf <<'PY' || { rm -rf "$AGH_TEMP"; exit 1; }
import pathlib, stat, sys
for name in sys.argv[1:]:
    path = pathlib.Path(name)
    for item in (*reversed(path.parents), path):
        info = item.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError('Unsafe managed AGH ownership')
    if not path.is_file():
        raise ValueError('Incomplete managed AGH installation')
PY
    state=$(systemctl is-active AdGuardHome) || true
    case "$state" in active) was_active=1 ;; inactive) was_active=0 ;; *) rm -rf "$AGH_TEMP"; exit 1 ;; esac
    fragment=$(systemctl show -p FragmentPath --value AdGuardHome) || exit 1
    drops=$(systemctl show -p DropInPaths --value AdGuardHome) || exit 1
    [[ "$fragment" == /etc/systemd/system/AdGuardHome.service && -z "$drops" ]] || exit 1
    # Both helpers come from the same fixed PROJECT_REF as the other project assets.
    curl -q -fsSL --connect-timeout 10 --max-time 45 "$GITHUB_RAW/assets/adguard/managed.sh" -o "$AGH_TEMP/helper" &&
    curl -q -fsSL --connect-timeout 10 --max-time 45 "$GITHUB_RAW/assets/backup/x-ui-backup.sh" -o "$AGH_TEMP/backup" || exit 1
    bash -n "$AGH_TEMP/helper" && bash -n "$AGH_TEMP/backup" || exit 1
    # Only the new helper is executed, before replacing anything.
    . "$AGH_TEMP/helper"
    agh_config && agh_unit || exit 1
    command -v gpg >/dev/null && command -v gpgv >/dev/null || {
        # Only the signature-verification dependency; no dist-upgrade or stack
        # component update is part of this separate maintenance operation.
        apt-get -o DPkg::Lock::Timeout=300 install -y --no-install-recommends gnupg gpgv || exit 1
    }
    local snippet
    snippet=$(cat "$AGH_SNIPPET") || exit 1
    [[ "$snippet" == "$(agh_snippet)" || "$snippet" == "$(agh_snippet pre-ip-headers)" || ( $AGH_DOH_PATH == dns-query && "$snippet" == "$(agh_snippet legacy)" ) ]] || exit 1
    [[ "$AGH_ARCH" == "$(dpkg --print-architecture)" ]] || exit 1
    if (( was_active )); then agh_health || exit 1; fi
    if [[ -e "${targets[4]}" || -L "${targets[4]}" ]]; then
        [[ $(stat -c '%u:%g:%a' "${targets[4]}") == 0:0:600 ]] && agh_trusted_key || exit 1
        cp -a "${targets[4]}" "$AGH_TEMP/key" || exit 1
    else
        mkdir "$AGH_TEMP/trust" || exit 1
        ( AGH_DIR="$AGH_TEMP/trust"; agh_install_trust_key ) || exit 1
        cp -a "$AGH_TEMP/trust/AdGuardHome-public.gpg" "$AGH_TEMP/key" || exit 1
    fi
    # All candidates and original bytes exist before the first replacement.
    python3 - "$AGH_TEMP" <<'PY' || exit 1
import json, pathlib, shlex, sys
stage = pathlib.Path(sys.argv[1])
metadata = json.loads(pathlib.Path('/opt/AdGuardHome/managed.json').read_text())
metadata['updates_enabled'] = True
(stage/'metadata').write_text(json.dumps(metadata)+'\n')
unit = pathlib.Path('/etc/systemd/system/AdGuardHome.service').read_text()
lines = unit.splitlines(keepends=True)
for index, line in enumerate(lines):
    if line.startswith('ExecStart='):
        args = shlex.split(line.split('=', 1)[1])
        args = [arg for arg in args if arg != '--no-check-update' and not arg.startswith('--no-check-update=')]
        lines[index] = 'ExecStart='+shlex.join(args)+'\n'
(stage/'unit').write_text(''.join(lines))
PY
    local -a candidates=(helper backup metadata unit key) modes=(0600 0755 0600 0644 0600)
    local needs_change=0
    for index in "${!targets[@]}"; do
        cmp -s "$AGH_TEMP/${candidates[index]}" "${targets[index]}" || needs_change=1
    done
    if (( ! needs_change )); then
        msg_ok 'AGH native updates are already enabled.'
        exit 0
    fi
    for index in "${!targets[@]}"; do
        path=${targets[index]}
        if [[ -e "$path" ]]; then cp -a "$path" "$AGH_TEMP/original-$index" || exit 1; fi
    done
    finish_agh_enablement() {
        local status=$? rollback=0
        trap - EXIT HUP INT TERM
        if (( changed && ! success )); then
            for index in "${!targets[@]}"; do
                if [[ -e "$AGH_TEMP/original-$index" ]]; then
                    cp -a "$AGH_TEMP/original-$index" "${targets[index]}" || rollback=1
                else rm -f -- "${targets[index]}" || rollback=1; fi
            done
            systemctl daemon-reload || rollback=1
            if (( was_active )); then
                systemctl restart AdGuardHome && systemctl is-active --quiet AdGuardHome || rollback=1
                for attempt in {1..20}; do agh_listeners 2>/dev/null && break; sleep 0.25; done
                agh_health || rollback=1
            else
                systemctl stop AdGuardHome || rollback=1
                [[ $(systemctl is-active AdGuardHome) == inactive ]] || rollback=1
                agh_config && agh_unit || rollback=1
            fi
            status=1
        fi
        if (( rollback )); then
            msg_err "AGH rollback could not be verified; private originals retained: $AGH_TEMP"
        else rm -rf -- "$AGH_TEMP"; fi
        exit "$status"
    }
    trap finish_agh_enablement EXIT
    trap 'exit 1' HUP INT TERM
    changed=1
    for index in "${!targets[@]}"; do
        install -o root -g root -m "${modes[index]}" "$AGH_TEMP/${candidates[index]}" "${targets[index]}" || exit 1
    done
    systemctl daemon-reload && agh_config && agh_unit || exit 1
    if (( was_active )); then systemctl restart AdGuardHome || exit 1
    else systemctl start AdGuardHome || exit 1; fi
    local attempt
    for attempt in {1..20}; do agh_listeners 2>/dev/null && break; sleep 0.25; done
    agh_health || exit 1
    if (( ! was_active )); then
        systemctl stop AdGuardHome || exit 1
        [[ $(systemctl is-active AdGuardHome) == inactive ]] || exit 1
    fi
    success=1
    msg_ok 'AGH native updates enabled. The installed AGH version and user settings were preserved.'
)

entrypoint() {
    local argument
    for argument in "$@"; do
        if [[ "$argument" == --enable-agh-updates ]]; then
            (( $# == 1 )) || { msg_err 'Use --enable-agh-updates alone.'; return 2; }
            enable_agh_updates; return $?
        fi
    done
    if (( $# )); then run_installation "$@"; return $?; fi
    if [[ ! -t 0 || ! -t 1 ]]; then
        printf 'Use an interactive TTY (SSH: ssh -t), or explicit installation flags: bash x-ui-latest.sh -install y\n' >&2
        return 2
    fi
    # Executing this file selected above; a sourced entrypoint selects here.
    if [[ ${BASH_SOURCE[0]} != "$0" ]]; then select_language || return 0; fi
    manager_menu
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then entrypoint "$@"; fi
