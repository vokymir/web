#!/usr/bin/env python3
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore

ROOT = Path(__file__).resolve().parent.parent
errors = []


def err(msg):
    errors.append(msg)


def load_toml(path: Path):
    try:
        with path.open('rb') as f:
            return tomllib.load(f)
    except Exception as e:
        err(f"{path}: invalid TOML: {e}")
        return None


def is_url(value: str) -> bool:
    return bool(re.match(r'^https?://', value))


def check_color(path, value, field):
    if not isinstance(value, str) or not re.match(r'^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$', value):
        err(f"{path}: {field} must be hex color, got {value!r}")


def check_date(path, value, field):
    # tomllib parses dates as datetime.date/datetime.datetime
    import datetime as dt
    if not isinstance(value, (dt.date, dt.datetime)):
        err(f"{path}: {field} must be a TOML date")


def check_record_org(path: Path, data: dict):
    for field in ('kind',):
        if not isinstance(data.get(field), str) or not data[field].strip():
            err(f"{path}: missing/invalid {field}")
    if 'website' in data and not (isinstance(data['website'], str) and is_url(data['website'])):
        err(f"{path}: website must be http(s) URL")
    if 'color' in data:
        check_color(path, data['color'], 'color')
    if 'symbol' in data and (not isinstance(data['symbol'], str) or not data['symbol'].strip()):
        err(f"{path}: symbol must be non-empty string")


def check_record_occupation(path: Path, data: dict):
    for field in ('kind',):
        if not isinstance(data.get(field), str) or not data[field].strip():
            err(f"{path}: missing/invalid {field}")
    if 'organization_ref' in data:
        ref = data['organization_ref']
        if not isinstance(ref, str) or not ref.startswith('/orgs/'):
            err(f"{path}: organization_ref must be /orgs/<slug>")
    if 'start_date' not in data:
        err(f"{path}: missing start_date")
    else:
        check_date(path, data['start_date'], 'start_date')
    if 'end_date' in data:
        check_date(path, data['end_date'], 'end_date')
        if 'start_date' in data:
            try:
                if data['end_date'] < data['start_date']:
                    err(f"{path}: end_date before start_date")
            except Exception:
                pass
    if 'color' in data:
        check_color(path, data['color'], 'color')
    if 'symbol' in data and (not isinstance(data['symbol'], str) or not data['symbol'].strip()):
        err(f"{path}: symbol must be non-empty string")



def check_record_highlight(path: Path, data: dict):
    if not isinstance(data.get('kind'), str) or not data['kind'].strip():
        err(f"{path}: missing/invalid kind")
    if 'active_from' not in data:
        err(f"{path}: missing active_from")
    else:
        check_date(path, data['active_from'], 'active_from')
    if 'active_until' in data:
        check_date(path, data['active_until'], 'active_until')
        try:
            if data['active_until'] < data['active_from']:
                err(f"{path}: active_until before active_from")
        except Exception:
            pass
def check_record_project(path: Path, data: dict):
    if 'start_date' not in data:
        err(f"{path}: missing start_date")
    else:
        check_date(path, data['start_date'], 'start_date')
    if 'end_date' in data:
        check_date(path, data['end_date'], 'end_date')
        try:
            if data['end_date'] < data['start_date']:
                err(f"{path}: end_date before start_date")
        except Exception:
            pass
    for field in ('pride', 'difficulty'):
        v = data.get(field)
        if not isinstance(v, int) or v < 1 or v > 5:
            err(f"{path}: {field} must be integer 1..5")
    if 'ai' in data:
        allowed = {'none', 'assisted', 'heavy'}
        if not isinstance(data['ai'], str) or data['ai'] not in allowed:
            err(f"{path}: ai must be one of {sorted(allowed)}")
    if 'kind' in data and (not isinstance(data['kind'], str) or not data['kind'].strip()):
        err(f"{path}: kind must be non-empty string")
    if 'languages' in data:
        langs = data['languages']
        if not isinstance(langs, list) or not all(isinstance(x, str) and x.strip() for x in langs):
            err(f"{path}: languages must be list of non-empty strings")
    refs = data.get('occupation_refs', [])
    if not isinstance(refs, list):
        err(f"{path}: occupation_refs must be list")
    else:
        seen = set()
        for r in refs:
            if not isinstance(r, str) or not r.startswith('/occupations/'):
                err(f"{path}: invalid occupation ref {r!r}")
            if r in seen:
                err(f"{path}: duplicate occupation ref {r!r}")
            seen.add(r)
    if 'place' in data and (not isinstance(data['place'], str) or not data['place'].strip()):
        err(f"{path}: place must be non-empty string")
    if 'color' in data:
        check_color(path, data['color'], 'color')
    apps = data.get('apps', [])
    if not isinstance(apps, list) or not all(isinstance(x, str) and x.strip() for x in apps):
        err(f"{path}: apps must be list of slugs")
    else:
        seen = set()
        for a in apps:
            if not re.match(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', a):
                err(f"{path}: invalid app slug {a!r}")
            if a in seen:
                err(f"{path}: duplicate app slug {a!r}")
            seen.add(a)
    links = data.get('links', [])
    if not isinstance(links, list):
        err(f"{path}: links must be list")
    else:
        for i, link in enumerate(links):
            if not isinstance(link, dict):
                err(f"{path}: links[{i}] must be table")
                continue
            name = link.get('name')
            url = link.get('url')
            if not isinstance(name, str) or not name.strip():
                err(f"{path}: links[{i}].name must be non-empty string")
            if not isinstance(url, str) or not is_url(url):
                err(f"{path}: links[{i}].url must be http(s) URL")


def main():
    # Parse all TOML files
    for path in ROOT.rglob('*.toml'):
        if 'public' in path.parts or 'node_modules' in path.parts or '.git' in path.parts:
            continue
        if 'archetypes' in path.parts:
            continue
        data = load_toml(path)
        if data is None:
            continue
        rel = path.relative_to(ROOT)
        # Schema checks for known record files
        if rel.match('content/orgs/*/record.toml'):
            check_record_org(path, data)
        elif rel.match('content/occupations/*/record.toml'):
            check_record_occupation(path, data)
        elif rel.match('content/projects/*/record.toml'):
            check_record_project(path, data)
        elif rel.match('content/highlights/*/record.toml'):
            check_record_highlight(path, data)
        elif rel.match('content/highlights/*.toml'):
            items = data.get('items')
            if not isinstance(items, list):
                err(f"{path}: items must be array")
            else:
                for i, item in enumerate(items):
                    if not isinstance(item, dict):
                        err(f"{path}: items[{i}] must be table")
                        continue
                    for field in ('name', 'kind'):
                        if not isinstance(item.get(field), str) or not item[field].strip():
                            err(f"{path}: items[{i}] missing {field}")
                    if 'url' in item and not (isinstance(item['url'], str) and is_url(item['url'])):
                        err(f"{path}: items[{i}].url must be http(s) URL")
                    if 'active_from' not in item:
                        err(f"{path}: items[{i}] missing active_from")
                    else:
                        check_date(path, item['active_from'], f"items[{i}].active_from")
                    if 'active_until' in item:
                        check_date(path, item['active_until'], f"items[{i}].active_until")
                        try:
                            if item['active_until'] < item['active_from']:
                                err(f"{path}: items[{i}] active_until before active_from")
                        except Exception:
                            pass
                    if 'description' in item and not isinstance(item['description'], str):
                        err(f"{path}: items[{i}].description must be string")
        elif rel.name == 'wasm-lock.toml':
            apps = data.get('apps', [])
            if apps is None:
                apps = []
            if not isinstance(apps, list):
                err(f"{path}: apps must be array")
            else:
                seen = set()
                for i, app in enumerate(apps):
                    if not isinstance(app, dict):
                        err(f"{path}: apps[{i}] must be table")
                        continue
                    for field in ('slug', 'repo', 'tag', 'asset', 'sha256'):
                        v = app.get(field)
                        if not isinstance(v, str) or not v.strip():
                            err(f"{path}: apps[{i}] missing {field}")
                    slug = app.get('slug', '')
                    if isinstance(slug, str):
                        if not re.match(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', slug):
                            err(f"{path}: apps[{i}] invalid slug {slug!r}")
                        if slug in seen:
                            err(f"{path}: duplicate app slug {slug!r}")
                        seen.add(slug)
                    sha = app.get('sha256', '')
                    if isinstance(sha, str) and not re.match(r'^[a-fA-F0-9]{64}$', sha):
                        err(f"{path}: apps[{i}] sha256 must be 64 hex chars")

    # Required bundles have record.toml
    for section in ('orgs', 'occupations', 'projects', 'highlights'):
        sec = ROOT / 'content' / section
        if not sec.exists():
            continue
        for child in sorted(sec.iterdir()):
            if not child.is_dir():
                continue
            record = child / 'record.toml'
            if not record.exists():
                err(f"{child}: missing record.toml")
            # must have at least one index.<lang>.md
            if not list(child.glob('index.*.md')):
                err(f"{child}: missing index.<lang>.md")

    # Basic front matter presence check for content markdown
    for md in ROOT.joinpath('content').rglob('*.md'):
        text = md.read_text(encoding='utf-8')
        if not text.startswith('+++\n'):
            err(f"{md}: missing TOML front matter (+++) ")

    if errors:
        print(f"Source validation failed ({len(errors)} errors):", file=sys.stderr)
        for e in errors:
            print(f" - {e}", file=sys.stderr)
        return 1
    print("Source validation OK")
    return 0


if __name__ == '__main__':
    sys.exit(main())
