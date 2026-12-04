#!/usr/bin/env python3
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
    with path.open('rb') as f:
        return tomllib.load(f)


def content_dirs(section):
    base = ROOT / 'content' / section
    if not base.exists():
        return []
    return sorted([p for p in base.iterdir() if p.is_dir()])


def main():
    orgs = {p.name: p for p in content_dirs('orgs')}
    occupations = {p.name: p for p in content_dirs('occupations')}
    projects = {p.name: p for p in content_dirs('projects')}

    # org records exist
    for name, p in orgs.items():
        rp = p / 'record.toml'
        if not rp.exists():
            err(f"{p}: missing record.toml")

    # occupation refs
    for name, p in occupations.items():
        rp = p / 'record.toml'
        if not rp.exists():
            err(f"{p}: missing record.toml")
            continue
        data = load_toml(rp)
        ref = data.get('organization_ref')
        if ref is not None:
            if not isinstance(ref, str) or not ref.startswith('/orgs/'):
                err(f"{rp}: organization_ref must be /orgs/<slug>")
            else:
                slug = ref.removeprefix('/orgs/')
                if slug not in orgs:
                    err(f"{rp}: references missing org {ref}")
                else:
                    # target must be org section (by structure)
                    pass

    # project refs
    for name, p in projects.items():
        rp = p / 'record.toml'
        if not rp.exists():
            err(f"{p}: missing record.toml")
            continue
        data = load_toml(rp)
        refs = data.get('occupation_refs', [])
        if refs is None:
            refs = []
        if not isinstance(refs, list):
            err(f"{rp}: occupation_refs must be list")
            continue
        seen = set()
        for ref in refs:
            if not isinstance(ref, str) or not ref.startswith('/occupations/'):
                err(f"{rp}: invalid occupation ref {ref!r}")
                continue
            if ref in seen:
                err(f"{rp}: duplicate occupation ref {ref!r}")
            seen.add(ref)
            slug = ref.removeprefix('/occupations/')
            if slug not in occupations:
                err(f"{rp}: references missing occupation {ref}")
        # apps refs checked by source+route validation

    # derived reverse relations are possible by scan (no inverse arrays stored)
    # ensure no inverse arrays present
    for section in ('orgs', 'occupations', 'projects'):
        for p in content_dirs(section):
            rp = p / 'record.toml'
            if not rp.exists():
                continue
            data = load_toml(rp)
            for bad in ('occupations', 'projects', 'organization', 'occupation'):
                if bad in data:
                    err(f"{rp}: forbidden inverse/manual field {bad!r}")

    if errors:
        print(f"Relationship validation failed ({len(errors)} errors):", file=sys.stderr)
        for e in errors:
            print(f" - {e}", file=sys.stderr)
        return 1
    print("Relationship validation OK")
    return 0


if __name__ == '__main__':
    sys.exit(main())
