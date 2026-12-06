#!/usr/bin/env python3
"""Build both Zensical sites with shared settings and assets."""
import copy
import json
import posixpath
import shutil
import subprocess
import tempfile
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = tomllib.loads((ROOT / 'zensical.toml').read_text(encoding='utf-8'))['project']['site_url']


def main():
    config = tomllib.loads((ROOT / 'zensical.toml').read_text(encoding='utf-8'))['project']
    en_nav = tomllib.loads((ROOT / 'docs-site-en/nav.toml').read_text())['nav']
    def page_url(path):
        path = path.relative_to(ROOT / 'docs-site-en')
        return ('' if path.parent == Path('.') else path.parent.as_posix() + '/') if path.name == 'index.md' else path.with_suffix('').as_posix() + '/'

    pairs = sorted(page_url(p) for p in (ROOT / 'docs-site-en').rglob('*.md') if (ROOT / 'docs-site' / p.relative_to(ROOT / 'docs-site-en')).is_file())

    def toml(value):
        if isinstance(value, dict):
            return '{ ' + ', '.join(json.dumps(k, ensure_ascii=False) + ' = ' + toml(v) for k, v in value.items()) + ' }'
        if isinstance(value, list):
            return '[ ' + ', '.join(toml(v) for v in value) + ' ]'
        return json.dumps(value, ensure_ascii=False)
    with tempfile.TemporaryDirectory(prefix='bilingual-docs-') as name:
        tmp = Path(name)
        shutil.copytree(ROOT / 'docs-site', tmp / 'ru')
        shutil.copytree(ROOT / 'docs-site-en', tmp / 'en', ignore=shutil.ignore_patterns('nav.toml'))
        for asset in ('assets', 'stylesheets'):
            shutil.copytree(ROOT / 'docs-site' / asset, tmp / 'en' / asset, dirs_exist_ok=True)
        shutil.copytree(ROOT / 'docs-site-overrides', tmp / 'overrides')
        for lang in ('ru', 'en'):
            project = copy.deepcopy(config)
            project['docs_dir'] = lang
            project['site_dir'] = f'out-{lang}'
            project['theme']['custom_dir'] = 'overrides'
            options = project['plugins']['social']['cards_layout_options']
            options['background_image'] = str(ROOT / options['background_image'])
            links = {url: {target: posixpath.relpath(('en/' if target == 'en' else '') + url or '.', ('en/' if lang == 'en' else '') + url or '.') + '/' for target in ('ru', 'en')} for url in pairs}
            project['extra'] = {'root_url': BASE, 'pairs': pairs, 'links': links}
            if lang == 'en':
                project['nav'] = en_nav
                project['theme']['language'] = 'en'
                project['site_url'] = BASE + 'en/'
                project['site_description'] = 'Install 3x-ui and Xray on your VPS, configure connections and manage your server'
                project['copyright'] = project['copyright'].replace('Условия использования материалов', 'Terms of use')
                for palette, label in zip(project['theme']['palette'], ('Switch to dark mode', 'Switch to light mode')):
                    palette['toggle']['name'] = label
            project['copyright'] = project['copyright'].replace('{site_url}', project['site_url'])
            text = 'project = ' + toml(project) + '\n'
            cfg = tmp / f'{lang}.toml'
            cfg.write_text(text, encoding='utf-8')
            subprocess.run(['zensical', 'build', '--strict', '--clean', '-f', str(cfg)], cwd=ROOT, check=True)
        output = ROOT / 'site'
        shutil.rmtree(output, ignore_errors=True)
        shutil.copytree(tmp / 'out-ru', output)
        shutil.copytree(tmp / 'out-en', output / 'en')
        ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
        ru = ET.parse(output / 'sitemap.xml')
        en = ET.parse(output / 'en/sitemap.xml')
        known = {e.findtext(ns + 'loc') for e in ru.getroot()}
        for entry in en.getroot():
            if entry.findtext(ns + 'loc') not in known:
                ru.getroot().append(entry)
        ET.register_namespace('', ns[1:-1])
        ru.write(output / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
        locations = [entry.text for entry in ru.getroot().iter(ns + 'loc')]
        (output / 'sitemap.txt').write_text('\n'.join(locations) + '\n', encoding='utf-8')
    from check_docs import main as check_site
    check_site()


if __name__ == '__main__':
    main()
