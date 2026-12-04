#!/usr/bin/env python3
import hashlib
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / 'wasm-lock.toml'
WASM_DIR = ROOT / 'wasm'


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path):
    # Prefer curl/wget (available in CI); avoids Python cert issues.
    if shutil.which('curl'):
        subprocess.run(['curl', '-fsSL', '-o', str(dest), url], check=True)
        return
    if shutil.which('wget'):
        subprocess.run(['wget', '-q', '-O', str(dest), url], check=True)
        return
    import urllib.request
    with urllib.request.urlopen(url) as r, dest.open('wb') as f:
        shutil.copyfileobj(r, f)


def extract(asset: Path, dest: Path):
    name = asset.name.lower()
    dest.mkdir(parents=True, exist_ok=True)
    if name.endswith('.zip'):
        with zipfile.ZipFile(asset) as z:
            z.extractall(dest)
        return
    if name.endswith('.tar.gz') or name.endswith('.tgz') or name.endswith('.tar'):
        mode = 'r:gz' if name.endswith('.gz') or name.endswith('.tgz') else 'r:'
        with tarfile.open(asset, mode) as t:
            t.extractall(dest, filter='data')
        return
    # Single-file asset (e.g. wasm/js/html bundle not compressed): copy as-is.
    shutil.copy2(asset, dest / asset.name)


def normalize_extracted(dest: Path):
    # If archive contained a single top-level directory, move its contents up.
    entries = [p for p in dest.iterdir() if p.name != '.DS_Store']
    if len(entries) == 1 and entries[0].is_dir():
        inner = entries[0]
        for p in inner.iterdir():
            shutil.move(str(p), str(dest / p.name))
        inner.rmdir()


def main():
    if not LOCK.exists():
        print('No wasm-lock.toml; skipping WASM fetch')
        return 0
    data = tomllib.loads(LOCK.read_text(encoding='utf-8'))
    apps = data.get('apps') or []
    if not isinstance(apps, list):
        print('wasm-lock.toml: apps must be array', file=sys.stderr)
        return 1
    if not apps:
        print('No WASM apps locked; skipping fetch')
        return 0

    WASM_DIR.mkdir(parents=True, exist_ok=True)
    tmp = ROOT / '.tmp-wasm'
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()

    try:
        for app in apps:
            slug = app['slug']
            repo = app['repo']
            tag = app['tag']
            asset_name = app['asset']
            expected = app['sha256'].lower()
            url = f"https://github.com/{repo}/releases/download/{tag}/{asset_name}"
            dest_dir = WASM_DIR / slug
            asset_path = tmp / asset_name
            print(f"Fetching {slug} from {url}")
            download(url, asset_path)
            actual = sha256_file(asset_path)
            if actual.lower() != expected:
                print(f"{slug}: checksum mismatch: expected {expected}, got {actual}", file=sys.stderr)
                return 1
            if dest_dir.exists():
                shutil.rmtree(dest_dir)
            extract(asset_path, dest_dir)
            normalize_extracted(dest_dir)
            if not (dest_dir / 'index.html').exists():
                print(f"{slug}: extracted app missing index.html", file=sys.stderr)
                return 1
            print(f"Fetched {slug} OK")
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
    return 0


if __name__ == '__main__':
    sys.exit(main())
