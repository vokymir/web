#!/usr/bin/env python3
"""Validate source files: TOML syntax, record schemas, language tables, build options.

Any value in any TOML file or front matter may be a plain value or a language
table: { en = "...", cs = "...", es = "..." }. Rules:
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
# (title, summary, description) or cannot work (the others): see README of l10n.
HUGO_RESERVED = {'title', 'linktitle', 'summary', 'description', 'slug', 'url', 'date', 'lastmod',
                 'publishdate', 'expirydate', 'draft', 'weight', 'aliases', 'translationkey',
                 'type', 'layout', 'build', 'cascade', 'outputs', 'keywords', 'headless'}
# Hugo keys that legitimately differ per translation file and are not "repetition".
HUGO_PER_FILE = {'date', 'lastmod', 'publishdate', 'expirydate', 'draft'}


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


def check_symbol(path, field, value):
    if not isinstance(value, str) or not value.strip():
        err(f"{path}: {field} must be a non-empty string")


def check_ref(prefix):
    def check(path, field, value):
        if not isinstance(value, str) or not value.startswith(prefix):
            err(f"{path}: {field} must be {prefix}<slug>")
    return check


def check_ai(path, field, value):
    if value not in ('none', 'assisted', 'heavy'):
        err(f"{path}: {field} must be one of ['assisted', 'heavy', 'none']")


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


def check_ref_list(prefix):
    def check(path, field, value):
        if not isinstance(value, list):
            err(f"{path}: {field} must be a list")
            return
        seen = set()
        for r in value:
            if not isinstance(r, str) or not r.startswith(prefix):
                err(f"{path}: invalid ref {r!r} in {field}")
            if r in seen:
                err(f"{path}: duplicate ref {r!r} in {field}")
            seen.add(r)
    return check


def check_links(path, field, value):
    if not isinstance(value, list):
        err(f"{path}: {field} must be a list")
        return
    for i, link in enumerate(value):
        if not isinstance(link, dict):
            err(f"{path}: {field}[{i}] must be a table")
            continue
        for key in set(link) - {'name', 'url'}:
            err(f"{path}: {field}[{i}] has unknown key {key!r}")
        if 'name' not in link or 'url' not in link:
            err(f"{path}: {field}[{i}] needs name and url")
            continue
        localized(path, f"{field}[{i}].name", link['name'], check_text)
        localized(path, f"{field}[{i}].url", link['url'], check_http)


def check_record(path, data, schema, forbidden=()):
    """schema: field -> (checker, required). Every field may be a language table."""
    for field, (check, required) in schema.items():
        if field in data:
            localized(path, field, data[field], check)
        elif required:
            err(f"{path}: missing {field}")
    for field in data:
        if field in forbidden:
            err(f"{path}: {field} was removed; delete it")
        elif field not in schema:
            unknown.add(f"{path}: {field}")
    ordered(path, data, 'start_date', 'end_date')
    ordered(path, data, 'active_from', 'active_until')


def ordered(path, data, first, last):
    a, b = data.get(first), data.get(last)
    if isinstance(a, (dt.date, dt.datetime)) and isinstance(b, (dt.date, dt.datetime)) and b < a:
        err(f"{path}: {last} is before {first}")


SCHEMAS = {
    'orgs': {'kind': (check_text, True), 'website': (check_http, False), 'color': (check_color, False),
             'symbol': (check_symbol, False)},
    'occupations': {'kind': (check_text, True), 'organization_ref': (check_ref('/orgs/'), False),
                    'start_date': (check_date, True), 'end_date': (check_date, False),
                    'color': (check_color, False), 'symbol': (check_symbol, False)},
    'projects': {'start_date': (check_date, True), 'end_date': (check_date, False),
                 'kind': (check_text, False), 'languages': (check_str_list, False),
                 'occupation_refs': (check_ref_list('/occupations/'), False), 'place': (check_text, False),
                 'color': (check_color, False), 'ai': (check_ai, False), 'apps': (check_slug_list, False),
                 'links': (check_links, False)},
    'highlights': {'title': (check_text, False), 'link': (check_http, False), 'kind': (check_text, True),
                   'active_from': (check_date, True), 'active_until': (check_date, False),
                   'draft': (lambda p, f, v: None if isinstance(v, bool) else err(f"{p}: {f} must be true or false"), False)},
}
FORBIDDEN = {'projects': ('pride', 'difficulty')}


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


def bundle_key(md):
    return md.parent


def check_front_matter():
    bundles = {}
    for md in sorted(ROOT.joinpath('content').rglob('*.md')):
        parsed = front_matter(md)
        if parsed is None:
            continue
        data, raw = parsed
        label = rel(md)
        if 'build' in data and 'build-exception' not in raw:
            err(f"{label}: build options belong in the site cascade (hugo.toml); "
                "keep one here only with a '# build-exception: <reason>' comment")
        for key, value in data.items():
            if key.lower() in HUGO_RESERVED and isinstance(value, dict):
                err(f"{label}: Hugo discards a table in top-level {key!r}. "
                    f"Put it under [params] ({key} = {{ en = \"...\", cs = \"...\" }}) or in record.toml")
        check_tables_everywhere(label, data)
        bundles.setdefault(md.parent, {})[md.name] = data

    for folder, files in bundles.items():
        record = folder / 'record.toml'
        if record.exists():
            rec = parse_toml(record.read_text(encoding='utf-8'), rel(record)) or {}
            for name, data in files.items():
                clash = (set(data) | set(data.get('params', {}))) & set(rec) - HUGO_PER_FILE
                for key in sorted(clash):
                    err(f"{rel(folder / name)}: {key!r} is also in record.toml; keep it in one place only")
        if len(files) < 2:
            continue
        slugs = [d.get('slug') for d in files.values()]
        if all(isinstance(s, str) for s in slugs) and len(set(slugs)) == 1:
            err(f"{rel(folder)}: identical slug in every translation; name the folder after it and drop slug")
        if record.exists():
            keys = set.intersection(*(set(d) for d in files.values())) - HUGO_PER_FILE - {'slug', 'params'}
            for key in sorted(keys):
                values = {repr(d[key]) for d in files.values()}
                if len(values) == 1:
                    err(f"{rel(folder)}: {key!r} is identical in every translation; move it to record.toml")


def check_cascade():
    """Hugo does not merge a theme's cascade, so the site must carry the build options."""
    cascade = CFG.get('cascade', [])
    def has(path_part, **expect):
        for c in cascade:
            target = c.get('target', {})
            if path_part in str(target.get('path', '')) or (path_part == 'home' and target.get('kind') == 'home'):
                build = c.get('build', {})
                if all(build.get(k) == v for k, v in expect.items()):
                    return True
        return False
    for part, expect in (('home', {'publishResources': False}),
                         ('/projects/**', {'publishResources': False}),
                         ('/highlights/**', {'publishResources': False, 'render': 'never', 'list': 'local'})):
        if not has(part, **expect):
            err(f"hugo.toml: missing [[cascade]] for {part} with {expect}. "
                "It must be in the site's hugo.toml; Hugo ignores a theme's cascade")


def main():
    for path in sorted(ROOT.rglob('*.toml')):
        parts = set(path.relative_to(ROOT).parts)
        if parts & {'public', 'node_modules', '.git', 'archetypes', '.cache', '.npm', '.local', '.config', '.npm-global'}:
            continue
        data = load_toml(path)
        if data is None:
            continue
        r = path.relative_to(ROOT)
        label = rel(path)
        check_tables_everywhere(label, data)
        section = r.parts[1] if r.parts[0] == 'content' and len(r.parts) == 4 and r.name == 'record.toml' else None
        if section in SCHEMAS:
            check_record(label, data, SCHEMAS[section], FORBIDDEN.get(section, ()))
        elif r.name == 'wasm-lock.toml':
            check_lock(label, data)

    for section in ('orgs', 'occupations', 'projects', 'highlights'):
        sec = ROOT / 'content' / section
        if not sec.exists():
            continue
        for child in sorted(p for p in sec.iterdir() if p.is_dir()):
            if not (child / 'record.toml').exists():
                err(f"{rel(child)}: missing record.toml")
            if not list(child.glob('index.*.md')):
                err(f"{rel(child)}: missing index.<lang>.md")

    check_front_matter()
    check_cascade()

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
                err(f"{path}: duplicate app slug {slug!r}")
            seen.add(slug)
        if isinstance(app.get('sha256'), str) and not re.match(r'^[a-fA-F0-9]{64}$', app['sha256']):
            err(f"{path}: apps[{i}] sha256 must be 64 hex chars")


if __name__ == '__main__':
    sys.exit(main())
