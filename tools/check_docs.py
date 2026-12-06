#!/usr/bin/env python3
"""Validate the generated bilingual documentation."""
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
import xml.etree.ElementTree as ET

from build_docs import BASE, ROOT


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.tags = []
        self.feed(path.read_text(encoding='utf-8'))

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def find(self, tag, **attrs):
        return [v for t, v in self.tags if t == tag and all(v.get(k) == val for k, val in attrs.items())]


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    site = ROOT / 'site'
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    locations = [x.text for x in ET.parse(site / 'sitemap.xml').iter(ns + 'loc')]
    check(len(locations) == len(set(locations)), 'sitemap.xml contains duplicate URLs')
    expected = set()
    for language, source in [('ru', ROOT / 'docs-site'), ('en', ROOT / 'docs-site-en')]:
        for md in source.rglob('*.md'):
            rel = md.relative_to(source)
            url = ('' if rel.parent == Path('.') else rel.parent.as_posix() + '/') if rel.name == 'index.md' else rel.with_suffix('').as_posix() + '/'
            prefix = 'en/' if language == 'en' else ''
            canonical = BASE + prefix + url
            path = site / prefix / url / 'index.html'
            check(path.is_file(), f'missing page: {path}')
            page = Page(path)
            check(bool(page.find('html', lang=language)), f'{path}: wrong language')
            check(bool(page.find('link', rel='canonical', href=canonical)), f'{path}: wrong canonical')
            check(bool(page.find('a', href=BASE + prefix + 'terms/')), f'{path}: missing language-specific terms link')
            check(bool(page.find('meta', property='og:image')), f'{path}: missing Open Graph image')
            card = page.find('meta', property='og:image')[0]['content'].removeprefix(BASE)
            check((site / card).is_file(), f'{path}: missing Social Card {card}')
            check(bool(page.find('meta', name='description')), f'{path}: missing description')
            counterpart = (ROOT / ('docs-site-en' if language == 'ru' else 'docs-site') / rel).is_file()
            for other, dest in [('ru', BASE + url), ('en', BASE + 'en/' + url)]:
                links = page.find('link', rel='alternate', hreflang=other)
                switches = page.find('a', hreflang=other)
                if counterpart:
                    check(bool(links) and links[0].get('href') == dest, f'{path}: wrong {other} hreflang')
                    check(bool(switches) and urljoin(canonical, switches[0]['href']) == dest, f'{path}: wrong {other} switch')
                    check(switches[0].get('target') == '_self', f'{path}: {other} switch must reload the language interface')
                else:
                    check(not links and not switches, f'{path}: link to missing {other} translation')
            expected.add(canonical)
    check(set(locations) == expected, 'sitemap.xml does not match the generated canonical URLs')
    check((site / 'sitemap.txt').read_bytes() == ('\n'.join(locations) + '\n').encode('utf-8'),
          'sitemap.txt does not match sitemap.xml URLs')
    check((site / 'google8b3bf29f3d844127.html').is_file(), 'missing Google verification file')
    for language, prefix in [('ru', ''), ('en', 'en/')]:
        check((site / prefix / 'stylesheets/extra.css').is_file(), f'{language}: missing stylesheet')
        check((site / prefix / 'assets/readme/architecture.png').is_file(), f'{language}: missing shared image')
        search = json.loads((site / prefix / 'search.json').read_text(encoding='utf-8'))
        check(bool(search), f'{language}: empty search index')
    print(f'Validated {len(expected)} canonical pages and sitemap URLs')


if __name__ == '__main__':
    main()
