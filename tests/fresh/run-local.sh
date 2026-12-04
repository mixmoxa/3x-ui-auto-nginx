#!/bin/bash
# Local Fresh matrix; installers run exclusively inside disposable KVM guests.
set -Eeuo pipefail
umask 077
repository=$(git rev-parse --show-toplevel)
cd "$repository"
case ${1:-} in
    --all) groups=(positive agh debian negative) ;;
    positive|agh|negative|debian) groups=("$1") ;;
    *) echo 'Usage: bash tests/fresh/run-local.sh --all|positive|agh|negative|debian' >&2; exit 2 ;;
esac
[[ $# == 1 ]] || { echo 'Expected exactly one group or --all' >&2; exit 2; }
[[ -z $(git status --porcelain --untracked-files=normal) ]] || { echo 'Local Fresh requires a clean worktree' >&2; exit 1; }
sha=$(git rev-parse HEAD)
python3 tests/kvm.py
started=$SECONDS
cache=${HOME}/.cache/3x-ui-auto-nginx/fresh
mkdir -p "$cache"
cache=$(cd "$cache" && pwd)
run=$(mktemp -d "$cache/run.XXXXXX")
run_id="${BASHPID}-$(date +%s%N)"
pids=()
monitor_pid=
tools_image=
cleanup() {
    local pid group
    if [[ -n $monitor_pid ]]; then kill "$monitor_pid" 2>/dev/null || true; wait "$monitor_pid" 2>/dev/null || true; fi
    for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
    for group in "${groups[@]}"; do docker rm -f "xui-local-$run_id-$group" >/dev/null 2>&1 || true; done
    for pid in "${pids[@]}"; do wait "$pid" 2>/dev/null || true; done
    if [[ -n $tools_image ]]; then
        docker run --rm --network none --mount "type=bind,src=$run,dst=/cleanup" "$tools_image" sh -c 'rm -rf /cleanup/* /cleanup/.[!.]* /cleanup/..?*' >/dev/null 2>&1 || true
    fi
    rm -rf -- "$run" || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
mkdir "$run/source" "$run/work"
git archive "$sha" | tar -xf - -C "$run/source"
source_dir=$run/source
printf 'Exact SHA: %s\n' "$sha"

# Pull only missing base images. Explicit docker pull refreshes them and changes keys.
base_id() {
    docker image inspect "$1" --format '{{.Id}}' 2>/dev/null || { docker pull "$1" >&2; docker image inspect "$1" --format '{{.Id}}'; }
}
key_for() { sha256sum "$@" | awk '{print $1}' | sha256sum | cut -d' ' -f1; }
secret=()
[[ ! -f /etc/ssl/certs/ca-certificates.crt ]] || secret=(--secret id=proxy_ca,src=/etc/ssl/certs/ca-certificates.crt)
tools_base=$(base_id ubuntu:24.04)
tools_key=$( { key_for "$source_dir/tests/systemd/tools.Dockerfile" "$source_dir/tests/ci_retry.sh"; echo "$tools_base"; } | sha256sum | cut -d' ' -f1)
cache_started=$SECONDS
(
    flock -x 9
    idfile="$cache/tools-$tools_key.id"
    if [[ -s $idfile ]] && docker image inspect "$(cat "$idfile")" >/dev/null 2>&1; then
        echo 'Tools cache: HIT'
    else
        echo 'Tools cache: MISS'
        tmp=$(mktemp -d "$cache/tools.XXXXXX")
        base_tag="xui-local-base:$run_id-tools"
        trap 'docker image rm "$base_tag" >/dev/null 2>&1 || true; rm -rf "$tmp"' EXIT
        docker image tag "$tools_base" "$base_tag"
        sed "1c FROM $base_tag" "$source_dir/tests/systemd/tools.Dockerfile" > "$tmp/Dockerfile"
        timeout 8m docker build "${secret[@]}" --pull=false --iidfile "$tmp/id" -f "$tmp/Dockerfile" "$source_dir" >&2
        test -s "$tmp/id"
        mv -f "$tmp/id" "$idfile"
    fi
) 9>"$cache/tools-$tools_key.lock"
tools_image=$(cat "$cache/tools-$tools_key.id")
# This is the actual tools image and device used by all acceptance containers.
docker run --rm --device=/dev/kvm --mount "type=bind,src=$source_dir,dst=/repo,readonly" "$tools_image" python3 /repo/tests/kvm.py
version=$(docker run --rm --network none "$tools_image" bash -ec 'kernel=$(find /boot -maxdepth 1 -name "vmlinuz-*" -type f | sort -V | tail -1); test -n "$kernel"; echo "${kernel##*/vmlinuz-}"')
init_key=$(printf '%s\n%s\n' "$tools_image" "$version" | sha256sum | cut -d' ' -f1)
initrd="$cache/initrd-$init_key.img"
(
    flock -x 9
    if [[ -s $initrd ]]; then
        echo 'Initramfs cache: HIT'
    else
        echo 'Initramfs cache: MISS'
        tmp=$(mktemp -d "$cache/initrd.XXXXXX")
        trap 'rm -rf "$tmp"' EXIT
        docker run --rm --network none --mount "type=bind,src=$tmp,dst=/output" "$tools_image" bash -ec 'mkinitramfs -o /output/initrd "$1" >/dev/null; chmod 0444 /output/initrd' bash "$version"
        test -s "$tmp/initrd"
        mv "$tmp/initrd" "$initrd"
    fi
) 9>"$cache/initrd-$init_key.lock"
printf 'Shared cache preparation: %ss\n' "$((SECONDS-cache_started))"

cpu=$(nproc)
if [[ -r /sys/fs/cgroup/cpu.max ]]; then
    read -r quota period </sys/fs/cgroup/cpu.max
    if [[ $quota != max ]]; then (( quota / period < cpu )) && cpu=$((quota / period)); fi
fi
memory=$(awk '/MemAvailable:/ {print $2}' /proc/meminfo)
if [[ -r /sys/fs/cgroup/memory.max && -r /sys/fs/cgroup/memory.current ]]; then
    limit=$(cat /sys/fs/cgroup/memory.max)
    if [[ $limit != max ]]; then
        remaining=$(( (limit - $(cat /sys/fs/cgroup/memory.current)) / 1024 ))
        (( remaining < memory )) && memory=$remaining
    fi
fi
jobs=$((cpu / 4))
mem_jobs=$(( (memory - 4*1024*1024) / (6*1024*1024) ))
(( mem_jobs < jobs )) && jobs=$mem_jobs
(( jobs > ${#groups[@]} )) && jobs=${#groups[@]}
(( jobs > 0 )) || { echo 'Insufficient CPU or available RAM for one Fresh VM' >&2; exit 1; }
printf 'Host: %s available CPUs, %s MiB available RAM; VM concurrency=%s; guest=4 CPUs/4096 MiB\n' "$cpu" "$((memory/1024))" "$jobs"
for metric in /proc/pressure/{cpu,memory,io} /sys/fs/cgroup/memory.events; do
    if [[ -r $metric ]]; then printf '%s: ' "$metric"; tr '\n' ';' < "$metric"; printf '\n'; fi
done

run_group() {
    local group=$1 distro=ubuntu:26.04 base key rootfs tmp cid image base_tag preparation=$SECONDS
    [[ $group != debian ]] || distro=debian:13
    base=$(base_id "$distro")
    key=$( { key_for "$source_dir/tests/fresh/Dockerfile" "$source_dir/tests/ci_retry.sh"; printf '%s\n%s\n' "$base" "$distro"; } | sha256sum | cut -d' ' -f1)
    rootfs="$cache/rootfs-$key.tar"
    (
        flock -x 9
        if [[ -s $rootfs ]]; then
            echo "$group rootfs cache: HIT"
        else
            echo "$group rootfs cache: MISS"
            tmp=$(mktemp -d "$cache/rootfs.XXXXXX")
            cid=
            base_tag="xui-local-base:$run_id-$group"
            trap '[[ -z $cid ]] || docker rm -f "$cid" >/dev/null 2>&1 || true; docker image rm "$base_tag" >/dev/null 2>&1 || true; rm -rf "$tmp"' EXIT
            docker image tag "$base" "$base_tag"
            timeout 8m docker build "${secret[@]}" --pull=false --build-arg "DISTRO=$base_tag" --iidfile "$tmp/id" -f "$source_dir/tests/fresh/Dockerfile" "$source_dir" >&2
            image=$(cat "$tmp/id")
            cid=$(docker create "$image")
            docker export "$cid" -o "$tmp/rootfs.tar"
            test -s "$tmp/rootfs.tar"
            chmod 0444 "$tmp/rootfs.tar"
            mv "$tmp/rootfs.tar" "$rootfs"
        fi
    ) 9>"$cache/rootfs-$key.lock"
    printf '%s cache preparation: %ss\n' "$group" "$((SECONDS-preparation))"
    XUI_LOCAL_SOURCE="$source_dir" XUI_LOCAL_SHA="$sha" XUI_LOCAL_TOOLS="$tools_image" \
    XUI_LOCAL_ROOTFS="$rootfs" XUI_LOCAL_INITRD="$initrd" XUI_LOCAL_WORK_ROOT="$run/work" \
    XUI_LOCAL_CONTAINER="xui-local-$run_id-$group" XUI_FRESH_GROUP="$group" XUI_RESTORE_ACCEPTANCE=0 \
        bash "$source_dir/tests/fresh/run.sh"
}
status=0
(
    peak=0
    while :; do
        active=0
        for group in "${groups[@]}"; do
            if docker top "xui-local-$run_id-$group" -eo pid,args 2>/dev/null | /bin/grep -q '[q]emu-system-x86_64'; then
                active=$((active+1))
            fi
        done
        if (( active > peak )); then peak=$active; printf '%s\n' "$peak" > "$run/peak-vms"; fi
        sleep 1
    done
) &
monitor_pid=$!
for ((batch=0; batch<${#groups[@]}; batch+=jobs)); do
    pids=()
    end=$((batch+jobs)); (( end > ${#groups[@]} )) && end=${#groups[@]}
    for ((i=batch; i<end; i++)); do
        (trap 'printf "Group duration: %ss\\n" "$SECONDS"' EXIT; SECONDS=0; run_group "${groups[i]}") >"$run/${groups[i]}.log" 2>&1 &
        pids+=("$!")
    done
    for ((i=batch; i<end; i++)); do
        if wait "${pids[i-batch]}"; then result=PASS; else result=FAIL; status=1; fi
        printf '%s: %s\n' "${groups[i]}" "$result"
    done
    pids=()
done
kill "$monitor_pid" 2>/dev/null || true
wait "$monitor_pid" 2>/dev/null || true
monitor_pid=
printf 'Observed simultaneous VMs (1s samples): %s\n' "$(cat "$run/peak-vms" 2>/dev/null || echo 0)"
for group in "${groups[@]}"; do
    printf '\n--- %s ---\n' "$group"
    python3 - "$run/$group.log" <<'PY'
import json, sys
for line in open(sys.argv[1], errors='replace'):
    if 'cache:' in line or 'cache preparation:' in line or line.startswith(('Group duration:', 'Group failure:')):
        print(line, end='')
    try:
        data = json.loads(line)
    except ValueError:
        continue
    if isinstance(data, dict) and 'result' in data:
        print(json.dumps(data, sort_keys=True))
PY
done
for metric in /proc/pressure/{cpu,memory,io} /sys/fs/cgroup/memory.events; do
    if [[ -r $metric ]]; then printf '%s (end): ' "$metric"; tr '\n' ';' < "$metric"; printf '\n'; fi
done
printf '\nTotal wall time: %ss; exact SHA: %s\n' "$((SECONDS-started))" "$sha"
exit "$status"
