"""Exercise the local matrix with isolated Git and Docker fixtures."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FreshLocal(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root/'repo'
        self.repo.mkdir()
        self.bin = self.root/'bin'
        self.bin.mkdir()
        self.home = self.root/'home'
        self.home.mkdir()
        for name in ('tests/fresh', 'tests/systemd'):
            (self.repo/name).mkdir(parents=True)
        shutil.copy(ROOT/'tests/fresh/run-local.sh', self.repo/'tests/fresh/run-local.sh')
        self.write('tests/fresh/Dockerfile', 'ARG DISTRO\nFROM ${DISTRO}\n')
        self.write('tests/systemd/tools.Dockerfile', 'FROM ubuntu:24.04\n')
        self.write('tests/ci_retry.sh', '# fixture\n')
        self.write('tests/kvm.py', 'print("fixture KVM")\n')
        self.write('tests/fresh/run.sh', '''#!/bin/bash
set -eu
lock=${XUI_LOCAL_ROOTFS%.tar}.lock
for fd in /proc/$$/fd/*; do
    [[ $(readlink "$fd" || true) != "$lock" ]] || exit 91
done
printf '%s start %s\\n' "$XUI_FRESH_GROUP" "$(date +%s%N)" >> "$EVENTS"
sleep 1
printf '%s end %s\\n' "$XUI_FRESH_GROUP" "$(date +%s%N)" >> "$EVENTS"
printf '{"result":"PASS","scenario_group":"%s"}\\n' "$XUI_FRESH_GROUP"
[[ ${FAIL_GROUP:-} != "$XUI_FRESH_GROUP" ]]
''')
        self.executable('nproc', '#!/bin/sh\necho 16\n')
        self.executable('cat', '''#!/bin/sh
case "$1" in /sys/fs/cgroup/cpu.max|/sys/fs/cgroup/memory.max) echo max;; *) exec /bin/cat "$@";; esac
''')
        self.executable('awk', '''#!/bin/sh
case "$*" in *MemAvailable*) echo 31457280;; *) exec /usr/bin/awk "$@";; esac
''')
        self.executable('docker', '''#!/usr/bin/python3
import hashlib, os, pathlib, sys
args=sys.argv[1:]
def log(s):
    with open(os.environ['DOCKER_EVENTS'],'a') as f: f.write(s+'\\n')
if args[:2]==['image','inspect']:
    print({'ubuntu:24.04':'base-tools','ubuntu:26.04':os.environ.get('UBUNTU_IMAGE','base-ubuntu'),'debian:13':'base-debian'}.get(args[2],args[2])); sys.exit()
if args[:2] in (['image','tag'], ['image','rm']): sys.exit()
if args[0]=='top':
    if args[-1]!='pid,args': sys.exit(1)
    print('PID COMMAND\\n123 qemu-system-x86_64'); sys.exit()
if args[0]=='build':
    iid=pathlib.Path(args[args.index('--iidfile')+1])
    distro=next((x for x in args if x.startswith('DISTRO=')),'tools')
    log('build '+distro)
    tools_suffix=hashlib.sha256((pathlib.Path(args[-1])/'tests/ci_retry.sh').read_bytes()).hexdigest()
    iid.write_text('image-'+('base-debian' if distro.endswith('-debian') else 'base-ubuntu' if distro != 'tools' else 'tools-'+tools_suffix))
    sys.exit()
if args[0]=='create':
    print(args[1]); sys.exit()
if args[0]=='export':
    log('export '+args[1])
    if os.environ.get('FAIL_DEBIAN') and args[1]=='image-base-debian': sys.exit(1)
    pathlib.Path(args[args.index('-o')+1]).write_bytes(b'rootfs'); sys.exit()
if args[0]=='run':
    if 'python3' in args: print('{"kvm_api_version":12}'); sys.exit()
    if any('kernel=$(find' in x for x in args): print('fixture-kernel'); sys.exit()
    if any('mkinitramfs -o' in x for x in args):
        mount=next(x for x in args if x.startswith('type=bind,src=') and x.endswith(',dst=/output'))
        pathlib.Path(mount.split(',')[1][4:],'initrd').write_bytes(b'initrd'); log('initrd'); sys.exit()
    sys.exit()
if args[0]=='rm': sys.exit()
raise SystemExit('unexpected docker invocation')
''')
        subprocess.run(['git', 'init', '-q', str(self.repo)], check=True)
        self.git('config', 'user.name', 'Fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.commit()
        self.env = {**os.environ, 'HOME': str(self.home), 'PATH': str(self.bin)+':'+os.environ['PATH'],
                    'EVENTS': str(self.root/'events'), 'DOCKER_EVENTS': str(self.root/'docker-events')}

    def write(self, name, text):
        (self.repo/name).write_text(text)

    def executable(self, name, text):
        path = self.bin/name
        path.write_text(text)
        path.chmod(0o755)

    def git(self, *args):
        subprocess.run(['git', *args], cwd=self.repo, check=True, stdout=subprocess.DEVNULL)

    def commit(self):
        self.git('add', '.')
        self.git('-c', 'commit.gpgsign=false', 'commit', '-qm', 'fixture')

    def run_matrix(self, group, **env):
        return subprocess.run(['bash', 'tests/fresh/run-local.sh', group], cwd=self.repo,
                              env={**self.env, **env}, text=True, capture_output=True, timeout=30)

    def test_matrix_concurrency_cache_keys_failure_and_cleanup(self):
        sentinel = self.root/'sentinel'
        sentinel.write_text('untouched')
        first = self.run_matrix('--all', FAIL_GROUP='negative')
        self.assertNotEqual(first.returncode, 0, first.stdout+first.stderr)
        for group in ('positive', 'agh', 'debian'):
            self.assertIn(group+': PASS', first.stdout)
        self.assertIn('negative: FAIL', first.stdout)
        self.assertIn('Observed simultaneous VMs (1s samples): 4', first.stdout)
        events = [line.split() for line in (self.root/'events').read_text().splitlines()]
        starts = [int(t) for _, event, t in events if event == 'start']
        ends = [int(t) for _, event, t in events if event == 'end']
        self.assertEqual(len(starts), 4)
        self.assertLess(max(starts), min(ends))
        self.assertEqual(sentinel.read_text(), 'untouched')
        exports = (self.root/'docker-events').read_text().splitlines()
        self.assertEqual(exports.count('export image-base-ubuntu'), 1)
        self.assertEqual(exports.count('export image-base-debian'), 1)
        second = self.run_matrix('positive')
        self.assertEqual(second.returncode, 0, second.stdout+second.stderr)
        self.assertIn('Tools cache: HIT', second.stdout)
        self.assertIn('Initramfs cache: HIT', second.stdout)
        self.assertIn('positive rootfs cache: HIT', second.stdout)
        self.assertNotIn('debian:', second.stdout)
        changed_base = self.run_matrix('positive', UBUNTU_IMAGE='new-base')
        self.assertEqual(changed_base.returncode, 0, changed_base.stdout+changed_base.stderr)
        self.assertIn('positive rootfs cache: MISS', changed_base.stdout)
        self.write('tests/fresh/Dockerfile', 'ARG DISTRO\nFROM ${DISTRO}\n# changed input\n')
        self.commit()
        third = self.run_matrix('positive')
        self.assertEqual(third.returncode, 0, third.stdout+third.stderr)
        self.assertIn('positive rootfs cache: MISS', third.stdout)
        self.assertIn('Tools cache: HIT', third.stdout)
        self.write('tests/ci_retry.sh', '# changed retry input\n')
        self.commit()
        fourth = self.run_matrix('positive')
        self.assertEqual(fourth.returncode, 0, fourth.stdout+fourth.stderr)
        self.assertIn('Tools cache: MISS', fourth.stdout)
        self.assertIn('Initramfs cache: MISS', fourth.stdout)
        self.assertIn('positive rootfs cache: MISS', fourth.stdout)

    def test_failed_export_does_not_publish_or_stop_other_groups(self):
        result = self.run_matrix('--all', FAIL_DEBIAN='1')
        self.assertNotEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertIn('debian: FAIL', result.stdout)
        for group in ('positive', 'agh', 'negative'):
            self.assertIn(group+': PASS', result.stdout)
        self.assertEqual(len(list((self.home/'.cache/3x-ui-auto-nginx/fresh').glob('rootfs-*.tar'))), 1)
        retry = self.run_matrix('debian')
        self.assertEqual(retry.returncode, 0, retry.stdout+retry.stderr)
        self.assertIn('debian rootfs cache: MISS', retry.stdout)
