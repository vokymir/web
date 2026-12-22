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
        sand = tmp / 'content/projects/sandpile-model/index.en.md'
        sand_cs = tmp / 'content/projects/sandpile-model/index.cs.md'
        azim = tmp / 'content/projects/azimuth/index.en.md'
        azim_cs = tmp / 'content/projects/azimuth/index.cs.md'
        web = tmp / 'content/projects/personal-website/index.en.md'
        web_cs = tmp / 'content/projects/personal-website/index.cs.md'
        edit(sand, 'kind = "math/programming"', 'kind = { en = "math/programming", cs = "hoho", es = "mates" }')
        edit(sand_cs, 'kind = "matematika/programování"\n', '')
        edit(azim, 'kind = "game"', 'kind = { en = "game" }')
        edit(azim_cs, 'kind = "hra"\n', '')
        edit(web, 'languages = ["HTML", "CSS"]', 'languages = ["HTML", { en = "markup", cs = "značkování" }]')
        edit(web_cs, 'languages = ["HTML", "CSS"]\n', '')
        cfg = tmp / 'hugo.toml'
        cfg_text = cfg.read_text(encoding='utf-8')
        title_line = '  title = { en = "Site", cs = "Web" }\n'
        if '  description = {' in cfg_text:
            cfg.write_text(cfg_text.replace('  description = {', title_line + '  description = {', 1), encoding='utf-8')
        elif '[params.description]' in cfg_text:
            cfg.write_text(cfg_text.replace('[params.description]', title_line + '[params.description]', 1), encoding='utf-8')
        else:
            raise AssertionError('expected description table in hugo.toml')
        (tmp / 'content/blog/hello-world/index.en.md').write_text(
            '+++\ndate = 2026-01-02\n[params]\ntitle = { en = "Hello", cs = "Ahoj", es = "Hola" }\n+++\nBody\n', encoding='utf-8')

        code, out = hugo(tmp)
        check('site builds with tables in front matter and hugo.toml', code == 0, out[-400:])
        if code == 0:
            en, cs = page(tmp, 'en/projects/sandpile-model'), page(tmp, 'cs/projects/pisek')
            check('table value in current language (en)', '<span class="pill">math/programming</span>' in en)
            check('table value in current language (cs), extra "es" key ignored', '<span class="pill">hoho</span>' in cs)
            az = page(tmp, 'cs/projects/azimut')
            check('missing language falls back and is marked', 'class="l10n-fallback"' in az
                  and 'data-l10n-source="projects/azimuth/index.' in az and 'data-l10n-key="kind"' in az,
                  re.findall(r'data-l10n-source="[^"]*"[^>]*', az)[:5])
            check('list element may be a table', 'značkování' in page(tmp, 'cs/projects'))
            check('title as [params] table (en)', '<h1>Hello</h1>' in page(tmp, 'en/blog/hello-world'))
            check("a page's own front matter wins over a table in the other file",
                  '<h1>Ahoj, světe</h1>' in page(tmp, 'cs/blog/ahoj-svete'))
            check('site title as table', '<title>Web</title>' in page(tmp, 'cs'))
            check('no fallback markup inside attributes', not re.search(r'="[^"<>]*<span', en + cs + az))

        # failure modes: each must fail with a readable message
        edit(sand, 'kind = { en = "math/programming", cs = "hoho", es = "mates" }', 'kind = {en: "a", cs: "b"}')
        code, out = validate(tmp)
        check('validator hints "=" instead of ":"', code != 0 and 'uses "=", not ":"' in out, out)
        code, out = hugo(tmp)
        check('hugo reports invalid TOML in front matter', code != 0 and 'toml' in out.lower(), out[-300:])
        edit(sand, 'kind = {en: "a", cs: "b"}', 'kind = { cs = "b" }')
        code, out = validate(tmp)
        check('validator requires the default language', code != 0 and 'default language' in out, out)
        edit(sand, 'kind = { cs = "b" }', 'kind = "math"')
        edit(azim, 'title = "Azimuth"', 'title = { en = "A", cs = "B" }')
        code, out = validate(tmp)
        check('validator rejects a table in a top-level title', code != 0 and 'discards a table' in out, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('\n%d failed' % len(failures) if failures else '\nall passed')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
