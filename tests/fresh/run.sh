#!/bin/bash
# All installer operations happen inside the disposable VM, never on this host.
set -Eeuo pipefail
umask 077
repository=$(git rev-parse --show-toplevel)
ref=$(git rev-parse HEAD)
if [[ -n ${XUI_LOCAL_SOURCE:-} ]]; then
    [[ $ref == "$XUI_LOCAL_SHA" ]] || { echo 'Local Fresh HEAD changed' >&2; exit 1; }
fi
restore_mode=${XUI_RESTORE_ACCEPTANCE:-0}
fresh_group=all
distro=ubuntu:26.04
if [[ "$restore_mode" != 1 ]]; then
    fresh_group=${XUI_FRESH_GROUP:-all}
    case "$fresh_group" in
        all|positive|agh|negative) ;;
        debian) distro=debian:13 ;;
        *) printf 'Invalid fresh scenario group\n' >&2; exit 2 ;;
    esac
else
    distro=${XUI_TEST_DISTRO:-ubuntu:26.04}
    case "$distro" in ubuntu:24.04|ubuntu:26.04) ;; *) exit 2 ;; esac
fi
[[ "$ref" =~ ^[0-9a-f]{40}$ ]]
git diff --quiet HEAD -- x-ui-latest.sh assets
[[ -c /dev/kvm ]] || { printf 'KVM device unavailable; no TCG fallback\n' >&2; exit 1; }
work=$(mktemp -d "${XUI_LOCAL_WORK_ROOT:-${TMPDIR:-/tmp}}/xui-fresh.XXXXXX")
container="${XUI_LOCAL_CONTAINER:-xui-fresh-$$}"
root_container=""
cleanup() {
    docker rm -f "$container" >/dev/null 2>&1 || true
    if [[ -n "$root_container" ]]; then docker rm -f "$root_container" >/dev/null 2>&1 || true; fi
    # Only this invocation's private mktemp directory, never any user directory.
    if [[ -d "$work" ]]; then
        if [[ -n ${XUI_LOCAL_SOURCE:-} ]]; then
            docker run --rm --network none --mount "type=bind,src=$work,dst=/cleanup" "$XUI_LOCAL_TOOLS" sh -c 'rm -rf /cleanup/* /cleanup/.[!.]* /cleanup/..?*' || true
            rmdir "$work" || true
        elif [[ $EUID == 0 ]]; then rm -rf -- "$work"; else sudo rm -rf -- "$work"; fi
    fi
}
trap cleanup EXIT
date +%s > "$work/started"
secret=()
if [[ -f /etc/ssl/certs/ca-certificates.crt ]]; then
    secret=(--secret id=proxy_ca,src=/etc/ssl/certs/ca-certificates.crt)
fi
local_mounts=()
if [[ -n ${XUI_LOCAL_SOURCE:-} ]]; then
    local_mounts=(--mount "type=bind,src=$XUI_LOCAL_ROOTFS,dst=/pilot/rootfs.tar,readonly"
                  --mount "type=bind,src=$XUI_LOCAL_INITRD,dst=/pilot/initrd.img,readonly")
    tools_image=$XUI_LOCAL_TOOLS
    repository=$XUI_LOCAL_SOURCE
else
    timeout 8m docker build "${secret[@]}" --build-arg "DISTRO=$distro" -t xui-fresh-root -f "$repository/tests/fresh/Dockerfile" "$repository"
    timeout 8m docker build "${secret[@]}" -t xui-fresh-tools -f "$repository/tests/systemd/tools.Dockerfile" "$repository"
    root_container=$(docker create xui-fresh-root)
    docker export "$root_container" -o "$work/rootfs.tar"
    tools_image=xui-fresh-tools
fi
date +%s > "$work/images.ready"
if [[ "$restore_mode" != 1 && "$fresh_group" != debian ]]; then
    git show bf5ce345949c530b97bcf324b7d334332cd33dc9:assets/security/managed.py > "$work/old-security.py"
fi
# Preserve the cloud proxy if present; only hostname/IP mappings, no credentials in argv.
mapfile -t proxy_hosts < <(python3 - <<'PY'
import os, socket
from urllib.parse import urlsplit
hosts={urlsplit(v).hostname for k,v in os.environ.items()
       if k.lower() in ('http_proxy','https_proxy','all_proxy')}
for host in sorted(h for h in hosts if h):
    print(host+':'+socket.gethostbyname(host))
PY
)
if [[ $restore_mode != 1 && ($fresh_group == agh || $fresh_group == all) ]]; then
    base_ref=${XUI_UPDATE_BASE_REF:-2d38559179a724c605fadff542b32d862da2cb74}
    [[ $base_ref =~ ^[a-f0-9]{40}$ ]]
    git show "$base_ref:x-ui-latest.sh" > "$work/base-installer"
    echo "$base_ref" > "$work/update-base-ref"
    # Only the disposable guest needs the last release capable of starting Update.
    legacy_ref=$(<"$repository/tests/fresh/legacy-update-ref")
    git archive "$legacy_ref" assets x-ui-latest.sh > "$work/legacy-update.tar"
fi
network=()
for mapping in "${proxy_hosts[@]}"; do network+=(--add-host "$mapping"); done
docker run --name "$container" --rm --device=/dev/kvm "${network[@]}" \
    -e HTTP_PROXY -e HTTPS_PROXY -e ALL_PROXY -e http_proxy -e https_proxy -e all_proxy \
    -e "XUI_AUTO_REF=$ref" \
    -e "XUI_RESTORE_ACCEPTANCE=$restore_mode" \
    -e "XUI_FRESH_GROUP=$fresh_group" \
    -e CURL_CA_BUNDLE=/run/proxy-ca.pem \
    --mount "type=bind,src=$work,dst=/pilot" \
    "${local_mounts[@]}" \
    --mount "type=bind,src=$repository,dst=/repo,readonly" \
    --mount type=bind,src=/etc/ssl/certs/ca-certificates.crt,dst=/run/proxy-ca.pem,readonly \
    "$tools_image" bash -ec \
    'bash /repo/tests/fresh/prepare.sh; date +%s > /pilot/disk.ready; python3 /repo/tests/fresh/acceptance.py'
