#!/usr/bin/env python3
"""Validate source files: TOML syntax, language tables and page front matter.

All site information lives in `.md` front matter. TOML is only used for Hugo
configuration, translations and the WASM lock file. Any front-matter value may
be plain or a language table: { en = "...", cs = "...", es = "..." }. Rules:
  - keys are language codes; the default language is required
  - languages the site does not use (es) are allowed and ignored
  - a blank entry means "not translated yet" and falls back to the default
  - every entry is validated like the plain value would be
"""
import datetime as dt
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore

ROOT = Path(__file__).resolve().parent.parent
errors = []
notes = set()
unknown = set()

CODE = re.compile(r'^[a-z]{2,3}(-[a-z0-9]{2,8})*$')
HEX_COLOR = re.compile(r'^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$')
SLUG = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')

# Keys Hugo reads itself. A language table in one of these is lost by Hugo
# (title, summary, description) or cannot work (the others): use [params].
HUGO_RESERVED = {'title', 'linktitle', 'summary', 'description', 'slug', 'url', 'date', 'lastmod',
                 'publishdate', 'expirydate', 'draft', 'weight', 'aliases', 'translationkey',
                 'type', 'layout', 'build', 'cascade', 'outputs', 'keywords', 'headless'}

# Structured metadata of a project, stored under [params] in its own .md files.
PROJECT_SCHEMA = {
    'start_date': (lambda p, f, v: None if isinstance(v, (dt.date, dt.datetime))
                   else err(f"{p}: {f} must be a TOML date (YYYY-MM-DD)"), True),
    'end_date': (lambda p, f, v: None if isinstance(v, (dt.date, dt.datetime))
                 else err(f"{p}: {f} must be a TOML date (YYYY-MM-DD)"), False),
    'kind': (lambda p, f, v: None if isinstance(v, str) and v.strip()
             else err(f"{p}: {f} must be a non-empty string"), False),
    'color': (lambda p, f, v: check_color(p, f, v), False),
    'apps': (lambda p, f, v: check_slug_list(p, f, v), False),
    'details': (lambda p, f, v: check_details(p, f, v), False),
}
LEGACY_PROJECT_PARAMS = {'occupation_refs', 'organization_ref', 'place', 'pride', 'difficulty',
                         'record', 'ai', 'links', 'languages'}


def err(msg):
    if msg not in errors:
        errors.append(msg)


def rel(path):
    try:
        return Path(path).relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def toml_hint(message, text):
    """Point at the common mistakes when writing a language table."""
    m = re.search(r'line (\d+)', message)
    line = text.splitlines()[int(m.group(1)) - 1] if m and int(m.group(1)) <= len(text.splitlines()) else ''
    if re.search(r'\{\s*[A-Za-z_-]+\s*:', line):
        return ' Hint: a language table uses "=", not ":" -> { en = "...", cs = "..." }'
    if line.rstrip().endswith('{') or re.search(r'\{[^}]*$', line):
        return ' Hint: an inline table must be on one line; for long text use a [table] header instead.'
    if re.search(r',\s*\}', line):
        return ' Hint: no trailing comma inside { ... } in TOML.'
    return ''


def parse_toml(text, label):
    try:
        return tomllib.loads(text)
    except Exception as e:  # tomllib.TOMLDecodeError
        err(f"{label}: invalid TOML: {e}.{toml_hint(str(e), text)}")
        return None


def load_toml(path: Path):
    return parse_toml(path.read_text(encoding='utf-8'), rel(path))


def config():
    cfg = load_toml(ROOT / 'hugo.toml') or {}
    return cfg, list(cfg.get('languages', {})), cfg.get('defaultContentLanguage', 'en')


CFG, LANGS, DEFAULT = config()


def is_lang_table(value):
    """A non-empty dict whose keys all look like language codes and that has the default language."""
    return isinstance(value, dict) and bool(value) and DEFAULT in {str(k).lower() for k in value} \
        and all(CODE.match(str(k).lower()) for k in value)


def looks_like_broken_table(value):
    """A dict that is evidently meant as a language table but is not valid."""
    if not isinstance(value, dict) or not value:
        return None
    keys = {str(k).lower() for k in value}
    used = keys & set(LANGS)
    if not used:
        return None
    others = [k for k in keys if not CODE.match(k)]
    if others:
        return f"mixes language codes {sorted(used)} with other keys {sorted(others)}"
    if DEFAULT not in keys:
        return f"has no entry for the default language {DEFAULT!r}"
    return None


def localized(path, field, value, check):
    """Plain value, or a language table whose every entry passes `check`."""
    if isinstance(value, dict):
        problem = looks_like_broken_table(value)
        if problem:
            err(f"{path}: {field} {problem}")
            return
        if not is_lang_table(value):
            err(f"{path}: {field} must be a plain value or a language table with {DEFAULT!r}")
            return
        for lang, v in value.items():
            lang = str(lang).lower()
            if lang not in LANGS:
                notes.add(lang)
            if isinstance(v, str) and not v.strip() and lang != DEFAULT:
                continue  # blank stub: not translated yet
            check(path, f"{field}.{lang}", v)
    else:
        check(path, field, value)


def check_text(path, field, value):
    if not isinstance(value, str) or not value.strip():
        err(f"{path}: {field} must be a non-empty string")


def check_http(path, field, value):
    if not isinstance(value, str) or not re.match(r'^https?://', value):
        err(f"{path}: {field} must be an http(s) URL")
    elif '&amp;' in value:
        err(f"{path}: {field} contains '&amp;'; write a plain '&'")


def check_color(path, field, value):
    if not isinstance(value, str) or not HEX_COLOR.match(value):
        err(f"{path}: {field} must be a hex color such as #526b8a, got {value!r}")


def check_date(path, field, value):
    if not isinstance(value, (dt.date, dt.datetime)):
        err(f"{path}: {field} must be a TOML date (YYYY-MM-DD)")


def check_str_list(path, field, value):
    if not isinstance(value, list) or not all(isinstance(x, (str, dict)) for x in value):
        err(f"{path}: {field} must be a list of strings (an element may be a language table)")
        return
    for i, x in enumerate(value):
        localized(path, f"{field}[{i}]", x, check_text)


def check_slug_list(path, field, value):
    if not isinstance(value, list) or not all(isinstance(x, str) and x.strip() for x in value):
        err(f"{path}: {field} must be a list of slugs")
        return
    if len(set(value)) != len(value):
        err(f"{path}: {field} has duplicates")
    for a in value:
        if not SLUG.match(a):
            err(f"{path}: invalid slug {a!r} in {field}")


def check_links(path, field, value):
    if not isinstance(value, list):
        err(f"{path}: {field} must be a list")
        return
    for i, link in enumerate(value):
        if not isinstance(link, dict):
            err(f"{path}: {field}[{i}] must be a table")
            continue
        for key in set(link) - {'name', 'url', 'label', 'page', 'rss'}:
            err(f"{path}: {field}[{i}] has unknown key {key!r}")
        if 'name' not in link and 'label' not in link:
            err(f"{path}: {field}[{i}] needs name or label")
            continue
        if 'url' not in link and 'page' not in link and not link.get('rss'):
            err(f"{path}: {field}[{i}] needs url, page or rss")
            continue
        localized(path, f"{field}[{i}].name", link.get('name', link.get('label')), check_text)
        if 'url' in link:
            localized(path, f"{field}[{i}].url", link['url'], check_http)
        if 'page' in link and not (isinstance(link['page'], str) and link['page'].startswith('/')):
            err(f"{path}: {field}[{i}].page must start with '/'")


def check_details(path, field, value):
    """[[params.details]]: the only public project facts.

    Each entry needs field and value; optional `key = "languages"` marks the row
    that is also shown in the projects list (field is just its display label).
    """
    if not isinstance(value, list):
        err(f"{path}: {field} must be a list of [[{field}]] tables")
        return
    keys = []
    for i, item in enumerate(value):
        where = f"{field}[{i}]"
        if not isinstance(item, dict):
            err(f"{path}: {where} must be a table with 'field' and 'value'")
            continue
        for key in set(item) - {'field', 'value', 'key'}:
            err(f"{path}: {where} has unknown key {key!r}; only 'field', 'value' and 'key' are allowed")
        for key in ('field', 'value'):
            if key not in item:
                err(f"{path}: {where} needs '{key}'")
            else:
                localized(path, f"{where}.{key}", item[key], check_text)
        if 'key' in item:
            if item['key'] != 'languages':
                err(f"{path}: {where}.key must be \"languages\", got {item['key']!r}")
            else:
                keys.append(where)
    if len(keys) > 1:
        err(f"{path}: more than one {field} entry has key = \"languages\": {', '.join(keys)}")


def ordered(path, data, first, last):
    a, b = data.get(first), data.get(last)
    if isinstance(a, (dt.date, dt.datetime)) and isinstance(b, (dt.date, dt.datetime)) and b < a:
        err(f"{path}: {last} is before {first}")


def front_matter(md: Path):
    text = md.read_text(encoding='utf-8')
    m = re.match(r'\+\+\+\n(.*?)\+\+\+(?:\n|\Z)', text, re.S)
    if not m:
        err(f"{rel(md)}: missing TOML front matter (+++)")
        return None
    data = parse_toml(m.group(1), rel(md))
    return None if data is None else (data, m.group(1))


def check_tables_everywhere(path, data):
    """Every table in a TOML file or front matter must be well formed, whatever the field."""
    def walk(value, where):
        if isinstance(value, dict):
            problem = looks_like_broken_table(value)
            if problem:
                err(f"{path}: {where} {problem}")
            elif is_lang_table(value):
                for lang, v in value.items():
                    if str(lang).lower() not in LANGS:
                        notes.add(str(lang).lower())
                    if isinstance(v, (dict, list)):
                        walk(v, f"{where}.{lang}")
                return
            for k, v in value.items():
                walk(v, f"{where}.{k}" if where else str(k))
        elif isinstance(value, list):
            for i, v in enumerate(value):
                walk(v, f"{where}[{i}]")
    walk(data, '')


def params_of(path, data, label, required):
    """The [params] table of a page; the only place for custom front-matter fields."""
    params = data.get('params', {})
    if not isinstance(params, dict):
        err(f"{label}: [params] must be a table")
        return {}
    if required and not params and not data.get('draft'):
        err(f"{label}: missing [params]; structured metadata belongs here")
    return params


def check_project(path, data, required):
    label = rel(path)
    params = params_of(path, data, label, required)
    if data.get('draft'):
        return  # archetypes and work in progress may hold placeholders
    for field, (check, needed) in PROJECT_SCHEMA.items():
        if field in params:
            localized(label, f"params.{field}", params[field], check)
        elif needed and required and not data.get('draft'):
            err(f"{label}: missing params.{field}")
    for field in params:
        if field in LEGACY_PROJECT_PARAMS:
            err(f"{label}: params.{field} was removed; keep project facts in this file only")
        elif field not in PROJECT_SCHEMA:
            unknown.add(f"{label}: params.{field}")
    ordered(label, params, 'start_date', 'end_date')


def check_home(path, data, required):
    label = rel(path)
    params = params_of(path, data, label, required)
    if not params:
        return
    if 'nav' not in params or not isinstance(params['nav'], dict):
        if required:
            err(f"{label}: missing [params.nav] with [[params.nav.items]]")
    else:
        items = params['nav'].get('items')
        if not isinstance(items, list) or not items:
            err(f"{label}: params.nav.items must be a non-empty list")
        else:
            check_links(label, 'params.nav.items', [{**i, 'name': i.get('label')} for i in items
                                                     if isinstance(i, dict)])
    if 'footer' not in params or not isinstance(params['footer'], dict):
        if required:
            err(f"{label}: missing [params.footer]")
    else:
        footer = params['footer']
        if not isinstance(footer.get('links'), list):
            err(f"{label}: params.footer.links must be a list")
        else:
            check_links(label, 'params.footer.links', footer['links'])
        note = footer.get('note')
        if not isinstance(note, dict) or 'label' not in note or 'url' not in note:
            err(f"{label}: [params.footer.note] needs label and url")
    if 'profile' not in params or not isinstance(params['profile'], dict):
        if required:
            err(f"{label}: missing [params.profile]")
    else:
        links = params['profile'].get('links')
        if not isinstance(links, list):
            err(f"{label}: params.profile.links must be a list")
        else:
            check_links(label, 'params.profile.links', links)


def check_front_matter():
    for md in sorted((ROOT / 'content').rglob('*.md')):
        parsed = front_matter(md)
        if parsed is None:
            continue
        data, raw = parsed
        label = rel(md)
        if 'build' in data and 'build-exception' not in raw:
            err(f"{label}: build options belong in the theme config; "
                "keep one here only with a '# build-exception: <reason>' comment")
        for key, value in data.items():
            if key.lower() in HUGO_RESERVED and isinstance(value, dict):
                err(f"{label}: Hugo discards a table in top-level {key!r}. "
                    f"Put it under [params] ({key} = {{ en = \"...\", cs = \"...\" }})")
        check_tables_everywhere(label, data)
        is_default = md.name.endswith(f'.{DEFAULT}.md')
        if md.parent.parent == ROOT / 'content' / 'projects':
            has_default = any(md.parent.glob(f'index.{DEFAULT}.md'))
            required = is_default or not has_default
            check_project(md, data, required)
        if md.parent == ROOT / 'content' and md.name.startswith('_index.'):
            check_home(md, data, is_default)

    projects = ROOT / 'content' / 'projects'
    if projects.exists():
        for child in sorted(p for p in projects.iterdir() if p.is_dir()):
            if not any(child.glob('index.*.md')):
                err(f"{rel(child)}: missing an index.<lang>.md page")


def check_lock(path, data):
    apps = data.get('apps') or []
    if not isinstance(apps, list):
        err(f"{path}: apps must be an array")
        return
    seen = set()
    for i, app in enumerate(apps):
        if not isinstance(app, dict):
            err(f"{path}: apps[{i}] must be a table")
            continue
        for field in ('slug', 'repo', 'tag', 'asset', 'sha256'):
            if not isinstance(app.get(field), str) or not app[field].strip():
                err(f"{path}: apps[{i}] missing {field}")
        slug = app.get('slug', '')
        if isinstance(slug, str):
            if not SLUG.match(slug):
                err(f"{path}: apps[{i}] invalid slug {slug!r}")
            if slug in seen:
                err(f"{path}: apps[{i}] duplicate app slug {slug!r}")
            seen.add(slug)
        if isinstance(app.get('sha256'), str) and not re.match(r'^[a-fA-F0-9]{64}$', app['sha256']):
            err(f"{path}: apps[{i}] sha256 must be 64 hex chars")


def main():
    for path in sorted(ROOT.rglob('*.toml')):
        parts = set(path.relative_to(ROOT).parts)
        if parts & {'public', 'node_modules', '.git', 'resources', 'wasm', 'archetypes',
                    '.cache', '.npm', '.local', '.config', '.npm-global'}:
            continue
        label = rel(path)
        if parts & {'data'} or path.name in {'record.toml', 'profile.toml'}:
            err(f"{label}: data files are gone; put the information in a page's .md front matter")
        data = load_toml(path)
        if data is None:
            continue
        check_tables_everywhere(label, data)
        if path.name == 'wasm-lock.toml':
            check_lock(label, data)

    check_front_matter()

    if unknown:
        print("Note: fields no layout reads (typo?): " + ", ".join(sorted(unknown)))
    if notes:
        print(f"Note: language tables mention {sorted(notes)}, which hugo.toml does not configure. "
              "They are ignored until the language is added.")
    if errors:
        print(f"Source validation failed ({len(errors)} errors):", file=sys.stderr)
        for e in errors:
            print(f" - {e}", file=sys.stderr)
        return 1
    print("Source validation OK")
    return 0


if __name__ == '__main__':
    sys.exit(main())
