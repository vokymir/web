#!/usr/bin/env python3
"""Write missing-translations.md: every place where a language falls back to English.

Run after the Hugo build. Sources:
  1. rendered text marked by the theme's l10n partial (class l10n-fallback)
  2. content files that exist in the default language but not in another one
  3. theme i18n keys present in the default language but not in another one
  4. language tables ({ en = "...", cs = "..." }) in Hugo/translation TOML or front matter
     that lack an entry, or have a blank entry, for a configured language
  5. front matter keys of the default-language file that another language's file lacks

All page information lives in front matter; `data/` and record TOML files are gone.
"""
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / 'public'
OUT = ROOT / 'missing-translations.md'


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'l10n-fallback' in (a.get('class') or '').split():
            self.found.append((a.get('data-l10n-lang', ''), a.get('data-l10n-source', ''), a.get('data-l10n-key', '')))


def config():
    with (ROOT / 'hugo.toml').open('rb') as f:
        cfg = tomllib.load(f)
    return list(cfg.get('languages', {})), cfg.get('defaultContentLanguage', 'en')


def rendered(missing):
    if not PUBLIC.exists():
        sys.exit('public/ not found; run the Hugo build first')
    for html in sorted(PUBLIC.rglob('*.html')):
        c = Collector()
        c.feed(html.read_text(encoding='utf-8', errors='replace'))
        page = '/' + html.relative_to(PUBLIC).as_posix().removesuffix('index.html')
        for lang, source, key in c.found:
            missing[lang]['rendered'][(source, key)].add(page)


def content_files(langs, default, missing):
    base = ROOT / 'content'
    for md in sorted(base.rglob(f'*.{default}.md')):
        stem = md.name.removesuffix(f'.{default}.md')
        for lang in langs:
            if lang != default and not md.with_name(f'{stem}.{lang}.md').exists():
                missing[lang]['files'].append(md.relative_to(ROOT).as_posix().replace(f'.{default}.md', f'.{lang}.md'))


def i18n_keys(langs, default, missing):
    for folder in sorted(ROOT.glob('i18n')) + sorted(ROOT.glob('themes/*/i18n')):
        src = folder / f'{default}.toml'
        if not src.exists():
            continue
        keys = set(tomllib.loads(src.read_text(encoding='utf-8')))
        for lang in langs:
            if lang == default:
                continue
            path = folder / f'{lang}.toml'
            have = set(tomllib.loads(path.read_text(encoding='utf-8'))) if path.exists() else set()
            for key in sorted(keys - have):
                missing[lang]['i18n'].append(f'{key}  ({path.relative_to(ROOT).as_posix()})')


CODE = re.compile(r'^[a-z]{2,3}(-[a-z0-9]{2,8})*$')
SKIP_DIRS = {'public', 'node_modules', '.git', 'archetypes', '.cache', '.npm', '.local', '.config', '.npm-global'}
# Keys Hugo reads itself; they are not translations.
HUGO_KEYS = {'date', 'lastmod', 'publishdate', 'expirydate', 'draft', 'slug', 'aliases', 'weight', 'outputs',
             'translationkey', 'build', 'type', 'layout', 'url'}


def front_matter(md):
    m = re.match(r'\+\+\+\n(.*?)\+\+\+(?:\n|\Z)', md.read_text(encoding='utf-8'), re.S)
    return tomllib.loads(m.group(1)) if m else {}


def is_table(value, default):
    return (isinstance(value, dict) and value and default in {str(k).lower() for k in value}
            and all(CODE.match(str(k).lower()) for k in value))


def tables(value, where, default, found):
    if is_table(value, default):
        found.append((where, {str(k).lower(): v for k, v in value.items()}))
        return
    if isinstance(value, dict):
        for k, v in value.items():
            tables(v, f'{where}.{k}' if where else str(k), default, found)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            tables(v, f'{where}[{i}]', default, found)


def source_tables(langs, default, missing):
    """Language tables that lack a configured language, in any TOML file or front matter."""
    files = [p for p in ROOT.rglob('*.toml') if not set(p.relative_to(ROOT).parts) & SKIP_DIRS]
    files += [p for p in (ROOT / 'content').rglob('*.md')]
    for path in sorted(files):
        data = tomllib.loads(path.read_text(encoding='utf-8')) if path.suffix == '.toml' else front_matter(path)
        found = []
        tables(data, '', default, found)
        for where, table in found:
            for lang in langs:
                if lang != default and not (isinstance(table.get(lang), str) and table[lang].strip()) \
                        and not (not isinstance(table.get(lang), str) and table.get(lang)):
                    missing[lang]['tables'].append(f'{path.relative_to(ROOT).as_posix()}  {where}')


def front_matter_keys(langs, default, missing):
    """Keys that the default-language file sets and another language's file lacks."""
    for md in sorted((ROOT / 'content').rglob(f'*.{default}.md')):
        base = front_matter(md)
        keys = {k for k in base if k not in HUGO_KEYS and k != 'params'} | {f'params.{k}' for k in base.get('params', {})}
        for lang in langs:
            other = md.with_name(md.name.replace(f'.{default}.md', f'.{lang}.md'))
            if lang == default or not other.exists():
                continue
            fm = front_matter(other)
            have = {k for k in fm if k != 'params'} | {f'params.{k}' for k in fm.get('params', {})}
            for key in sorted(keys - have):
                missing[lang]['keys'].append(f'{other.relative_to(ROOT).as_posix()}  {key}')


def main():
    langs, default = config()
    missing = defaultdict(lambda: {'rendered': defaultdict(set), 'files': [], 'i18n': [], 'tables': [], 'keys': []})
    rendered(missing)
    source_tables(langs, default, missing)
    front_matter_keys(langs, default, missing)
    content_files(langs, default, missing)
    i18n_keys(langs, default, missing)

    lines = ['# Missing translations', '',
             f'Generated by `scripts/report_translations.py`. Default language: `{default}`.',
             'Listed items are shown in the default language on the other languages\' pages.', '']
    total = 0
    for lang in langs:
        if lang == default:
            continue
        m = missing[lang]
        count = len(m['rendered']) + len(m['files']) + len(m['i18n']) + len(m['tables']) + len(m['keys'])
        total += count
        lines += [f'## {lang} ({count})', '']
        if not count:
            lines += ['Nothing missing.', '']
            continue
        if m['files']:
            lines += ['### Pages without a translation file', ''] + [f'- `{f}`' for f in m['files']] + ['']
        if m['rendered']:
            lines += ['### Values falling back to English', '', '| Source | Key | Seen on |', '|---|---|---|']
            for (source, key), pages in sorted(m['rendered'].items()):
                seen = ', '.join(sorted(pages)[:3]) + (f' (+{len(pages) - 3})' if len(pages) > 3 else '')
                lines.append(f'| `{source}` | `{key}` | {seen} |')
            lines.append('')
        if m['tables']:
            lines += ['### Language tables without this language', ''] + [f'- `{k}`' for k in sorted(m['tables'])] + ['']
        if m['keys']:
            lines += ['### Front matter keys missing in this language\'s file', ''] + [f'- `{k}`' for k in m['keys']] + ['']
        if m['i18n']:
            lines += ['### UI strings (i18n)', ''] + [f'- `{k}`' for k in m['i18n']] + ['']
    OUT.write_text('\n'.join(lines), encoding='utf-8')
    print(f'Translation report: {total} missing -> {OUT.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
