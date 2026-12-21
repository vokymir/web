#!/usr/bin/env python3
import os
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


def norm(route: str) -> str:
    r = route.strip()
    if not r.startswith('/'):
        r = '/' + r
    # collapse slashes
    r = re.sub(r'/+', '/', r)
    # ensure trailing slash for directory-like routes except root
    if r != '/' and not os.path.splitext(r)[1]:
        if not r.endswith('/'):
            r = r + '/'
    return r.lower()


def add_route(routes: dict, route: str, source: str):
    n = norm(route)
    routes.setdefault(n, []).append(source)
    # also consider without trailing slash / with trailing slash collision
    if n.endswith('/') and n != '/':
        alt = n[:-1]
        routes.setdefault(alt + '/*trail*', [])
    return n


def collect_hugo_routes():
    # Use hugo list all to get permalinks/paths in both languages.
    import subprocess
    cmd = ['hugo', 'list', 'all']
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        # try without panic flags; list all should work
        err(f"hugo list all failed: {r.stderr.strip() or r.stdout.strip()}")
        return {}, []
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    if not lines:
        return {}, []
    header = lines[0].split(',')
    rows = []
    for line in lines[1:]:
        # CSV may contain commas in title; parse minimally by header length
        parts = line.split(',')
        if len(parts) < len(header):
            continue
        row = dict(zip(header, parts[:len(header)]))
        # if title had commas, permalink/kind etc are still last fields in hugo list all
        # rebuild using known positions from end
        if len(parts) > len(header):
            # path,slug,title,...,permalink,kind,section
            row['path'] = parts[0]
            row['slug'] = parts[1]
            row['permalink'] = parts[-3]
            row['kind'] = parts[-2]
            row['section'] = parts[-1]
        rows.append(row)

    routes = {}
    for row in rows:
        permalink = row.get('permalink', '').strip()
        if not permalink:
            continue
        # extract path from permalink
        m = re.match(r'^https?://[^/]+(?::\d+)?(?P<path>/.*)$', permalink)
        if not m:
            err(f"could not parse permalink {permalink!r}")
            continue
        path = m.group('path')
        add_route(routes, path, f"hugo:{row.get('path','?')}")

        # aliases from front matter are not in list all; scan files
    # scan aliases
    for md in ROOT.joinpath('content').rglob('*.md'):
        text = md.read_text(encoding='utf-8')
        if not text.startswith('+++\n'):
            continue
        end = text.find('\n+++\n', 4)
        if end == -1:
            continue
        fm = text[4:end]
        try:
            data = tomllib.loads(fm)
        except Exception as e:
            err(f"{md}: invalid front matter TOML: {e}")
            continue
        aliases = data.get('aliases', [])
        if isinstance(aliases, list):
            for a in aliases:
                if isinstance(a, str) and a.strip():
                    add_route(routes, a, f"alias:{md.relative_to(ROOT)}")
    return routes, rows


def collect_static_routes():
    routes = {}
    static = ROOT / 'static'
    if not static.exists():
        return routes
    for p in static.rglob('*'):
        if not p.is_file():
            continue
        rel = p.relative_to(static).as_posix()
        add_route(routes, '/' + rel, f"static:{rel}")
        # index.html also serves directory
        if p.name == 'index.html':
            parent = p.parent.relative_to(static).as_posix()
            if parent == '.':
                add_route(routes, '/', f"static:{rel}")
            else:
                add_route(routes, '/' + parent + '/', f"static:{rel}")
    return routes


def collect_wasm_apps():
    apps = []
    wasm = ROOT / 'wasm'
    if not wasm.exists():
        return apps
    for child in sorted(wasm.iterdir()):
        if not child.is_dir():
            continue
        if child.name.startswith('.'):
            continue
        apps.append(child)
    return apps


def main():
    # app slug naming
    for app_dir in collect_wasm_apps():
        slug = app_dir.name
        if not re.match(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', slug):
            err(f"wasm/{slug}: invalid app slug")
        if not (app_dir / 'index.html').exists():
            err(f"wasm/{slug}: missing index.html")

    hugo_routes, _rows = collect_hugo_routes()
    static_routes = collect_static_routes()

    # merge for collision detection
    all_routes = {}
    for src_map in (hugo_routes, static_routes):
        for route, sources in src_map.items():
            all_routes.setdefault(route, []).extend(sources)

    # app routes
    app_routes = {}
    for app_dir in collect_wasm_apps():
        slug = app_dir.name
        route = norm('/' + slug + '/')
        add_route(app_routes, route, f"wasm:{slug}")
        # app index
        add_route(app_routes, '/' + slug + '/index.html', f"wasm:{slug}/index.html")
        # check collision of the app root route
        existing = all_routes.get(route, [])
        if existing:
            err(f"app route {route} collides with: {', '.join(existing)}")
        # also check without trailing slash
        no_slash = '/' + slug.lower()
        if no_slash in all_routes:
            err(f"app route {no_slash} collides with: {', '.join(all_routes[no_slash])}")

    # app-vs-app collisions
    seen = {}
    for app_dir in collect_wasm_apps():
        n = norm('/' + app_dir.name + '/')
        if n in seen:
            err(f"app slug collision: {app_dir.name} and {seen[n]}")
        seen[n] = app_dir.name

    # static vs hugo collisions (actual duplicates)
    for route, sources in all_routes.items():
        # ignore internal marker keys
        if route.endswith('/*trail*'):
            continue
        has_hugo = any(s.startswith('hugo:') or s.startswith('alias:') for s in sources)
        has_static = any(s.startswith('static:') for s in sources)
        if has_hugo and has_static:
            err(f"route collision {route}: {', '.join(sources)}")
        # duplicate aliases/hugo outputs
        hugo_sources = [s for s in sources if s.startswith('hugo:') or s.startswith('alias:')]
        if len(hugo_sources) > 1:
            # Hugo itself would usually catch, but be explicit
            err(f"route collision {route}: {', '.join(hugo_sources)}")

    # referenced apps exist; apps are declared in each project's front matter
    for md in sorted((ROOT / 'content' / 'projects').glob('*/index.*.md')):
        text = md.read_text(encoding='utf-8')
        m = re.match(r'\+\+\+\n(.*?)\+\+\+(?:\n|\Z)', text, re.S)
        if not m:
            continue
        try:
            data = tomllib.loads(m.group(1))
        except Exception as e:
            err(f"{md.relative_to(ROOT)}: invalid front matter TOML: {e}")
            continue
        for app in (data.get('params', {}).get('apps') or []):
            if not isinstance(app, str):
                continue
            app_dir = ROOT / 'wasm' / app
            if not app_dir.exists() or not (app_dir / 'index.html').exists():
                err(f"{md.relative_to(ROOT)}: references nonexistent app {app!r} "
                    f"(expected wasm/{app}/index.html)")

    if errors:
        print(f"Route validation failed ({len(errors)} errors):", file=sys.stderr)
        for e in errors:
            print(f" - {e}", file=sys.stderr)
        return 1
    print("Route validation OK")
    return 0


if __name__ == '__main__':
    sys.exit(main())
