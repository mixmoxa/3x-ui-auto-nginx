#!/usr/bin/env python3
# 3X-UI AUTO NGINX - https://github.com/xPROMSx/3x-ui-auto-nginx
# Copyright (C) 2026 xPROMSx contributors
# SPDX-License-Identifier: GPL-3.0-only
# Additional attribution terms (GPL-3.0 section 7) apply to material added by xPROMSx contributors: see docs/NOTICE.md

"""One-time cover generation/publication. No network, service or database changes."""
import argparse
from datetime import date
import importlib.util
import json
import os
from pathlib import Path
import random
import secrets
import shutil
import stat
import sys
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
ROLES = ('panel', 'reality', 'vision')

def module(name):
    spec = importlib.util.spec_from_file_location('cover_'+name, ROOT/'tools'/f'{name}.py')
    value = importlib.util.module_from_spec(spec); spec.loader.exec_module(value)
    return value


def parents(path):
    for parent in (path, *path.parents):
        if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
            raise ValueError('Unsafe cover directory: '+str(parent))


def read_state(path):
    parents(path.parent)
    if not os.path.lexists(path): return {}
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1:
        raise ValueError('Unsafe cover selection file')
    data = json.loads(path.read_text())
    if not isinstance(data, dict) or set(data)-set(ROLES): raise ValueError('Unknown cover selections')
    generator = module('generate')
    for role, item in data.items():
        allowed = ('A1','A2','A3') if role == 'panel' else ('B1','B2','B3')
        if not isinstance(item, dict) or set(item) not in ({'template','variants'}, {'template','variants','render_seed','render_date'}) or item['template'] not in allowed:
            raise ValueError('Invalid cover selection')
        generator.selection(item['template'], ':'.join(map(str,item['variants'])))
    if data.get('reality',{}).get('template') == data.get('vision',{}).get('template') and 'vision' in data and 'reality' in data:
        raise ValueError('REALITY and Vision cover templates must differ')
    return data


def sync_dir(path):
    fd = os.open(path, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_state(path, data):
    parents(path.parent); path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.cover-sites-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as out:
            os.fchmod(out.fileno(), 0o600); os.fchown(out.fileno(), 0, 0)
            json.dump(data, out); out.write('\n'); out.flush(); os.fsync(out.fileno())
        os.replace(name, path)
        sync_dir(path.parent)
    finally:
        if os.path.exists(name): os.unlink(name)


def choose_selection(role, selections, generator):
    candidates = ['A1','A2','A3'] if role == 'panel' else ['B1','B2','B3']
    other = 'reality' if role == 'vision' else 'vision'
    candidates = [c for c in candidates if c != selections.get(other,{}).get('template')]
    code = secrets.choice(candidates); indexes = generator.selection(code, None)
    return dict(template=code, variants=indexes, render_seed=secrets.token_hex(16), render_date=date.today().isoformat())


def render_site(stage, role, selection, generator, checker):
    site = stage/('cover-'+role)
    generator.generate(selection['template'], site, selection['variants'],
                       rng=random.Random(selection['render_seed']), now=date.fromisoformat(selection['render_date']))
    problems, _, _ = checker.check_site(site)
    if problems: raise ValueError('Invalid generated cover: '+str(problems))
    # Only generated public content leaves this private stage.
    for path in (site, *site.rglob('*')):
        if path.is_symlink() or not (path.is_dir() or path.is_file()): raise ValueError('Unsafe generated cover')
    for name in ('index.html','static/site.css','static/hero.svg','favicon.ico'):
        if not (site/name).is_file(): raise ValueError('Missing cover resource: '+name)


def prepare(stage, state, roles, *, from_saved=False):
    """Prepare missing installation roles, or replay saved selections into a fresh stage."""
    data = read_state(state)
    generator, checker = module('generate'), module('check')
    template_files = ('index.html', 'static/site.css', 'favicon.svg', *sorted(checker.ERROR_PAGES))
    for code in ('A1','A2','A3','B1','B2','B3'):
        origin = ROOT/'templates'/code
        for name in template_files:
            if not (origin/name).is_file(): raise ValueError('Missing cover source: '+code+'/'+name)
    parents(stage.parent); stage.mkdir(mode=0o700)
    selections = dict(data)
    for role in roles:
        if from_saved and 'render_seed' not in data.get(role, {}):
            raise ValueError('No reproducible cover selection for '+role)
        if role in data and not from_saved: continue
        if role not in data:
            selections[role] = choose_selection(role, selections, generator)
        render_site(stage, role, selections[role], generator, checker)
    write_state(stage/'selection.json', selections)


def tree(path):
    if path.is_symlink() or not path.is_dir(): raise ValueError('Unsafe cover root')
    result = {}
    for item in path.rglob('*'):
        if item.is_symlink() or not (item.is_dir() or item.is_file()): raise ValueError('Unsafe cover content')
        if item.is_file(): result[str(item.relative_to(path))] = item.read_bytes()
    return result


def check_paths(web, state, checked=None):
    data = read_state(state)
    parents(web)
    for role in ROLES:
        path = web/('cover-'+role)
        if not os.path.lexists(path):
            continue  # A publication or a removal stopped at a directory boundary.
        if role not in data:
            raise ValueError('Foreign cover path; preserved: '+str(path))
        content = tree(path)
        if checked is not None:
            checked[path] = (role, content)
        if 'render_seed' not in data[role]:
            # Historical selection. Preserve the actual site before cleanup.
            continue
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory)
            render_site(original, role, data[role], module('generate'), module('check'))
            if content != tree(original/path.name):
                raise ValueError('Cover changed independently; preserved: '+str(path))
    return data


def remove_site(path):
    # Keep the selection until the complete tree leaves its public name.
    with tempfile.TemporaryDirectory(dir=path.parent.parent, prefix='.xui-cover-') as tmp:
        path.rename(Path(tmp)/path.name)
        sync_dir(path.parent)


def preserve_legacy(web, state, data, record=None, *, from_saved=False):
    sites = [web/('cover-'+role) for role, item in data.items()
             if 'render_seed' not in item and (web/('cover-'+role)).exists()]
    if not sites:
        return
    if record and (from_saved or record.exists()):
        if record.is_symlink() or not record.is_file():
            raise ValueError('Invalid saved site location / Неверный путь сохранённых сайтов: '+str(record))
        saved = Path(record.read_text())
        if saved.parent != web.parent or not saved.name.startswith('.xui-cover-saved-') or saved.is_symlink():
            raise ValueError('Unexpected site backup directory / Неожиданный каталог копии сайтов: '+str(record))
    else:
        saved = Path(tempfile.mkdtemp(prefix='.xui-cover-saved-', dir=web.parent))
        try:
            shutil.copy2(state, saved/state.name)
            for site in sites:
                shutil.copytree(site, saved/site.name, symlinks=True)
            subprocess.run(['sync', '-f', saved], check=True)
        except (OSError, subprocess.CalledProcessError):
            shutil.rmtree(saved, ignore_errors=True)
            raise ValueError('Cannot save historical sites / Не удалось сохранить старые сайты: '+str(saved)) from None
        print('Старые сайты сохранены / Historical sites saved: '+str(saved), flush=True)
        if record:
            record.write_text(str(saved))
    verify_legacy(saved, state, data, sites)
    return saved


def verify_legacy(saved, state, data, sites):
    if read_state(saved/state.name) != data:
        raise ValueError('Cover selection changed / Изменился выбор сайтов: '+str(state))
    for site in sites:
        if tree(site) != tree(saved/site.name):
            raise ValueError('Cover changed since preservation / Сайт изменён после сохранения: '+str(site))


def public_permissions(ready):
    for path in (ready, *ready.rglob('*')):
        os.chown(path, 0, 0)
        path.chmod(0o755 if path.is_dir() else 0o644)


def publish_ready(ready, destination):
    if os.path.lexists(destination):
        raise ValueError('Foreign cover path; preserved: '+str(destination))
    ready.rename(destination)
    sync_dir(destination.parent)


def restore_site(path, original, role, content, selection, saved, discarding):
    # Before disposal even an independently edited original is authoritative.
    # Afterwards only a complete tree may go back under the public name.
    if discarding and (not original.exists() or tree(original) != content):
        with tempfile.TemporaryDirectory(dir=path.parent.parent, prefix='.xui-cover-') as tmp:
            ready = Path(tmp)/path.name
            if 'render_seed' in selection:
                render_site(Path(tmp), role, selection, module('generate'), module('check'))
                public_permissions(ready)
            else:
                shutil.copytree(saved/path.name, ready, symlinks=True)
            if tree(ready) != content:
                raise ValueError('Incomplete recovery copy: '+str(path))
            publish_ready(ready, path)
    else:
        publish_ready(original, path)


def clean(web, state, record=None):
    checked = {}
    data = check_paths(web, state, checked)
    saved = preserve_legacy(web, state, data, record, from_saved=True)
    if not checked:
        state.unlink(missing_ok=True)
        return
    # Keep all roles recoverable until the last rename. An edit to a later
    # site or a failed rename must not leave earlier roles missing.
    retired = Path(tempfile.mkdtemp(dir=web.parent, prefix='.xui-cover-'))
    moved = []
    discarding = False
    try:
        for path in checked:
            path.rename(retired/path.name)
            moved.append(path)
        sync_dir(web)
        legacy = []
        for path, (role, content) in checked.items():
            if 'render_seed' not in data[role]:
                legacy.append(retired/path.name)
            if os.path.lexists(path) or tree(retired/path.name) != content:
                raise ValueError('Cover changed during cleanup / Сайт изменён при очистке: '+str(path))
        if read_state(state) != data:
            raise ValueError('Cover selection changed / Изменился выбор сайтов: '+str(state))
        if saved:
            verify_legacy(saved, state, data, legacy)
        discarding = True
        shutil.rmtree(retired)
        if read_state(state) != data:
            raise ValueError('Cover selection changed / Изменился выбор сайтов: '+str(state))
        state.unlink()
    except (OSError, ValueError, KeyError, TypeError):
        for path in moved:
            role, content = checked[path]
            try:
                restore_site(path, retired/path.name, role, content, data[role], saved, discarding)
            except (OSError, ValueError, KeyError, TypeError) as error:
                print(f'Не удалось вернуть / Cannot restore {path}: {error}', file=sys.stderr)
        if retired.exists():
            if any(retired.iterdir()):
                print('Остатки очистки / Retained files: '+str(retired), file=sys.stderr)
            else:
                retired.rmdir()
        if saved:
            print('Копия сайтов / Site backup: '+str(saved), file=sys.stderr)
        raise


def publish(stage, web, state, roles):
    before = read_state(state)
    selected = read_state(stage/'selection.json')
    parents(web)
    missing = []
    for role in roles:
        destination = web/('cover-'+role)
        if role in before and before[role] != selected.get(role):
            raise ValueError('Cover selection changed independently')
        if os.path.lexists(destination):
            if role not in before:
                raise ValueError('Foreign cover path; preserved: '+str(destination))
            tree(destination)
        else:
            tree(stage/destination.name)
            missing.append(destination)
    web.mkdir(mode=0o755, exist_ok=True)
    web.chmod(0o755)
    # The existing private selection is also the durable proof of ownership.
    # Never make a half-copied directory visible, even on SIGKILL.
    after = dict(before)
    after.update({role:selected[role] for role in roles})
    if after != before:
        write_state(state, after)
    for destination in missing:
        with tempfile.TemporaryDirectory(dir=web.parent, prefix='.xui-cover-') as tmp:
            ready = Path(tmp)/destination.name
            shutil.copytree(stage/destination.name, ready)
            public_permissions(ready)
            publish_ready(ready, destination)


def rollback_vision(stage, web, state):
    data = read_state(state); selected = read_state(stage/'selection.json')
    if 'vision' not in data: return
    path = web/'cover-vision'
    if data['vision'] != selected.get('vision') or (os.path.lexists(path) and tree(path) != tree(stage/'cover-vision')):
        raise ValueError('Vision cover changed independently; retained')
    if path.exists(): remove_site(path)
    del data['vision']
    write_state(state, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare','publish','rollback-vision','check','clean'))
    parser.add_argument('stage', type=Path)
    parser.add_argument('--web', type=Path, default=Path('/var/www/html'))
    parser.add_argument('--state', type=Path, default=Path('/etc/x-ui/cover-sites.json'))
    parser.add_argument('--from-saved', action='store_true')
    parser.add_argument('--roles', nargs='+', choices=ROLES, default=['panel','reality'])
    args = parser.parse_args()
    if os.geteuid() != 0: raise ValueError('Cover publication requires root')
    record = args.stage.with_name('cover-preserved')
    if args.action == 'check':
        preserve_legacy(args.web, args.state, check_paths(args.web, args.state), record, from_saved=args.from_saved)
    elif args.action == 'clean': clean(args.web, args.state, record)
    elif args.action == 'prepare': prepare(args.stage, args.state, args.roles, from_saved=args.from_saved)
    elif args.action == 'publish': publish(args.stage, args.web, args.state, args.roles)
    else: rollback_vision(args.stage, args.web, args.state)

if __name__ == '__main__':
    try: main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print('Cover sites: '+str(error), file=sys.stderr); sys.exit(1)
