#!/usr/bin/env python3
"""Regression test for language tables: builds a throwaway copy of the site with
fixtures and checks the rendered HTML and the validator. Needs `hugo` in PATH.

    python3 scripts/test_l10n.py
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEEP = ['hugo.toml', 'content', 'themes', 'i18n', 'static', 'wasm', 'assets', 'layouts', 'scripts']
failures = []


def check(name, ok, detail=''):
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else f'  {detail}'))
    if not ok:
        failures.append(name)


def edit(path, old, new):
    text = path.read_text(encoding='utf-8')
    assert old in text, (path, old)
    path.write_text(text.replace(old, new, 1), encoding='utf-8')


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def hugo(site):
    r = subprocess.run(['hugo', '--noBuildLock', '--enableGitInfo=false', '--panicOnWarning', '-d', 'public'],
                       cwd=site, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def page(site, path):
    return (site / 'public' / path / 'index.html').read_text(encoding='utf-8')


def validate(site):
    r = subprocess.run([sys.executable, 'scripts/validate_source.py'], cwd=site, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    tmp = Path(tempfile.mkdtemp(prefix='l10n-test-'))
    try:
        for name in KEEP:
            src = ROOT / name
            if src.exists():
                (shutil.copytree if src.is_dir() else shutil.copy)(src, tmp / name)

        # Controlled fixtures: independent of the site's real content edits.
        azim = tmp / 'content/projects/azimuth/index.en.md'
        azim_cs = tmp / 'content/projects/azimuth/index.cs.md'
        write(azim, '''+++
title = "Azimuth"
date = 2026-12-05
slug = "azimuth"
summary = "Summary"
[params]
start_date = 2024-06-03
kind = { en = "game", cs = "hoho", es = "mates" }

[[params.details]]
field = "Languages"
key = "languages"
value = { en = "English value", cs = "Czech value" }
+++
Body
''')
        write(azim_cs, '''+++
title = "Azimut"
date = 2026-12-05
slug = "azimut"
summary = "Shrnutí"
[params]
start_date = 2024-06-03
+++
Tělo
''')
        write(tmp / 'content/projects/fallback/index.en.md', '''+++
title = "Fallback"
date = 2026-12-05
slug = "fallback"
summary = "Summary"
[params]
start_date = 2024-06-03
kind = { en = "fallback kind" }
+++
Body
''')
        write(tmp / 'content/projects/fallback/index.cs.md', '''+++
title = "Fallback CS"
date = 2026-12-05
slug = "fallback-cs"
summary = "Shrnutí"
[params]
start_date = 2024-06-03
+++
Tělo
''')
        write(tmp / 'content/projects/solo/index.es.md', '''+++
title = "Solo proyecto"
date = 2026-12-20
slug = "solo-proyecto"
summary = "Solo en español"
[params]
start_date = 2026-12-20
+++
Hola.
''')
        write(tmp / 'content/blog/solo/index.es.md', '''+++
title = "Solo español"
date = 2026-12-21
slug = "solo-espanol"
summary = "Solo en español."
+++
Hola.
''')
        write(tmp / 'content/blog/hello-world/index.en.md',
              '+++\ndate = 2026-01-02\n[params]\ntitle = { en = "Hello", cs = "Ahoj", es = "Hola" }\n+++\nBody\n')
        write(tmp / 'content/projects/_index.cs.md',
              '+++\ntitle = "projekty"\nslug = "projekty"\n+++\n')

        cfg = tmp / 'hugo.toml'
        cfg_text = cfg.read_text(encoding='utf-8')
        title_line = '  title = { en = "Site", cs = "Web" }\n'
        if '  description = {' in cfg_text:
            cfg.write_text(cfg_text.replace('  description = {', title_line + '  description = {', 1), encoding='utf-8')
        elif '[params.description]' in cfg_text:
            cfg.write_text(cfg_text.replace('[params.description]', title_line + '[params.description]', 1), encoding='utf-8')
        else:
            raise AssertionError('expected description table in hugo.toml')

        code, out = hugo(tmp)
        check('site builds with tables in front matter and hugo.toml', code == 0, out[-400:])
        if code == 0:
            en = page(tmp, 'en/projects/azimuth')
            cs = page(tmp, 'cs/projekty/azimut')
            check('table value in current language (en)', '<span class="pill">game</span>' in en)
            check('table value in current language (cs), extra "es" key ignored',
                  '<span class="pill">hoho</span>' in cs)
            check('languages detail row appears in the projects list',
                  'English value' in page(tmp, 'en/projects')
                  and 'Czech value' in page(tmp, 'cs/projekty')
                  and 'značkování' not in page(tmp, 'cs/projekty'))
            check('localized section slug applies to descendants and nav/translations',
                  'href="/cs/projekty/"' in cs
                  and 'hreflang="en" href="https://jakubvokoun.eu/en/projects/azimuth/"' in cs
                  and 'hreflang="cs" href="https://jakubvokoun.eu/cs/projekty/azimut/"' in cs)
            check('details render their own language tables', 'Czech value' in cs and 'English value' not in cs)
            fb = page(tmp, 'cs/projekty/fallback-cs')
            check('missing language falls back and is marked', 'class="l10n-fallback"' in fb
                  and 'data-l10n-source="projects/fallback/index.cs.md"' in fb and 'data-l10n-key="kind"' in fb,
                  re.findall(r'data-l10n-source="[^"]*"[^>]*', fb)[:5])
            en_list, cs_list = page(tmp, 'en/projects'), page(tmp, 'cs/projekty')
            check('cross-language listing uses localized permalinks',
                  'Solo proyecto' in en_list and 'Solo proyecto' in cs_list
                  and 'href="/es/proyectos/solo-proyecto/"' in en_list
                  and 'href="/es/proyectos/solo-proyecto/"' in cs_list)
            en_blog, cs_blog = page(tmp, 'en/blog'), page(tmp, 'cs/blog')
            check('a page in another language appears with fallback marking',
                  'Solo español' in en_blog and 'l10n-fallback' in en_blog
                  and 'Solo español' in cs_blog and 'l10n-fallback' in cs_blog
                  and 'Solo español' in page(tmp, 'es/blog'))
            check('title as [params] table (en)', '<h1>Hello</h1>' in page(tmp, 'en/blog/hello-world'))
            check('site title as table', '<title>Web</title>' in page(tmp, 'cs'))
            check('no fallback markup inside attributes', not re.search(r'="[^"<>]*<span', en + cs + fb))

        # failure modes: each must fail with a readable message
        edit(azim, 'kind = { en = "game", cs = "hoho", es = "mates" }', 'kind = {en: "a", cs: "b"}')
        code, out = validate(tmp)
        check('validator hints "=" instead of ":"', code != 0 and 'uses "=", not ":"' in out, out)
        code, out = hugo(tmp)
        check('hugo reports invalid TOML in front matter', code != 0 and 'toml' in out.lower(), out[-300:])
        edit(azim, 'kind = {en: "a", cs: "b"}', 'kind = { cs = "b" }')
        code, out = validate(tmp)
        check('validator requires the default language', code != 0 and 'default language' in out, out)
        edit(azim, 'kind = { cs = "b" }', 'kind = "game"')
        edit(azim, 'title = "Azimuth"', 'title = { en = "A", cs = "B" }')
        code, out = validate(tmp)
        check('validator rejects a table in a top-level title', code != 0 and 'discards a table' in out, out)
        edit(azim, 'title = { en = "A", cs = "B" }', 'title = "Azimuth"')
        edit(azim, 'kind = "game"', 'kind = "game"\nlanguages = ["HTML"]')
        code, out = validate(tmp)
        check('validator rejects legacy [params].languages', code != 0 and 'languages' in out, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('\n%d failed' % len(failures) if failures else '\nall passed')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
