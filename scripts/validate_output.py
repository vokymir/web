#!/usr/bin/env python3
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urlparse

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / 'public'
errors = []


def err(msg):
    errors.append(msg)


class DocParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.html_lang = None
        self.canonicals = []
        self.hreflangs = []
        self.links = []
        self.imgs = []
        self.ids = set()
        self.h1_count = 0
        self.meta_robots = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'html' and not self.html_lang:
            self.html_lang = a.get('lang')
        if tag == 'link':
            rel = (a.get('rel') or '').lower()
            if 'canonical' in rel.split():
                self.canonicals.append(a.get('href'))
            if 'alternate' in rel.split() and a.get('hreflang'):
                self.hreflangs.append((a.get('hreflang'), a.get('href')))
        if tag == 'a':
            href = a.get('href')
            if href is not None:
                self.links.append(href)
        if tag == 'img':
            self.imgs.append(a.get('src'))
        if a.get('id'):
            self.ids.add(a['id'])
        if tag == 'h1':
            self.h1_count += 1
        if tag == 'meta' and (a.get('name') or '').lower() == 'robots':
            self.meta_robots.append(a.get('content', ''))


def is_external(href: str) -> bool:
    p = urlparse(href)
    return bool(p.scheme) and p.scheme not in ('',)


def exists_target(path_part: str) -> bool:
    # path_part starts with /
    path_part = path_part.split('?', 1)[0]
    if not path_part.startswith('/'):
        return True
    target = PUBLIC / path_part.lstrip('/')
    if target.exists():
        if target.is_dir():
            return (target / 'index.html').exists() or True
        return True
    # directory URL
    if (PUBLIC / path_part.lstrip('/') / 'index.html').exists():
        return True
    # maybe file without trailing slash maps to /x/index.html
    if not os.path.splitext(path_part)[1] and (PUBLIC / path_part.strip('/') / 'index.html').exists():
        return True
    return False


def main():
    if not PUBLIC.exists():
        print('public/ not found; run hugo build first', file=sys.stderr)
        return 1

    html_files = sorted(PUBLIC.rglob('*.html'))
    if not html_files:
        err('no HTML files in public/')

    for path in html_files:
        rel = path.relative_to(PUBLIC).as_posix()
        text = path.read_text(encoding='utf-8', errors='replace')
        p = DocParser()
        try:
            p.feed(text)
        except Exception as e:
            err(f"{rel}: HTML parse error: {e}")
            continue

        # skip standalone wasm app html? they live under /<slug>/ but we only have wasm-mounted ones in public
        # wasm apps are mounted into static; they may not follow site layout. Skip by heuristic: no site header marker.
        is_site_page = 'class="site-header"' in text or 'id="content"' in text or rel == '404.html' or rel.endswith('/404.html')
        if not is_site_page:
            # still check local asset refs inside app? minimal: skip
            continue

        if not p.html_lang:
            err(f"{rel}: missing html lang")
        if len(p.canonicals) != 1:
            # 404 pages may not need canonical? our template includes it
            err(f"{rel}: expected 1 canonical link, found {len(p.canonicals)}")
        for hl, href in p.hreflangs:
            if not href:
                err(f"{rel}: hreflang {hl} missing href")

        # 404 should exist
        # h1 count check (allow 0? no, spec says exactly one clear primary h1)
        if p.h1_count != 1:
            err(f"{rel}: expected exactly 1 h1, found {p.h1_count}")

        for href in p.links:
            if href is None:
                continue
            href = href.strip()
            if not href or href.startswith('#') or href.startswith('mailto:') or href.startswith('tel:'):
                continue
            if is_external(href):
                continue
            href, frag = urldefrag(href)
            if not href:
                continue
            if href.startswith('/'):
                if not exists_target(href):
                    err(f"{rel}: broken internal link {href}")

        for src in p.imgs:
            if not src:
                err(f"{rel}: img missing src")
                continue
            src = src.strip()
            if is_external(src) or src.startswith('data:'):
                continue
            src, _frag = urldefrag(src)
            if src.startswith('/') and not exists_target(src):
                err(f"{rel}: broken image src {src}")

    # The cascade keeps metadata unpublished and highlight bundles unrendered. Hugo
    # ignores a theme's cascade, so this fails loudly if it ever stops applying.
    for leaked in sorted(PUBLIC.rglob('*.toml')):
        err(f"{leaked.relative_to(PUBLIC).as_posix()}: metadata file was published (cascade not applied?)")
    for hl in (PUBLIC / 'highlights', PUBLIC / 'cs' / 'highlights'):
        for child in sorted(hl.iterdir()) if hl.is_dir() else []:
            if child.is_dir():
                err(f"{child.relative_to(PUBLIC).as_posix()}/: highlight rendered as a page (cascade not applied?)")

    # Markup that must never reach the output: escaped tags, double-escaped entities,
    # and fallback markup inside an attribute value.
    for path in html_files:
        rel = path.relative_to(PUBLIC).as_posix()
        text = path.read_text(encoding='utf-8', errors='replace')
        if 'class="site-header"' not in text and rel != '404.html':
            continue
        if re.search(r'&lt;/?(?:th|td|tr|span|div|a|time|ul|li)\b', text):
            err(f"{rel}: escaped HTML tag in output")
        if '&amp;amp;' in text:
            err(f"{rel}: double-escaped '&' in output")
        if re.search(r'="[^"<>]*<[a-z]', text):
            err(f"{rel}: HTML inside an attribute value")

    # required outputs
    for required in ['index.html', 'cs/index.html', '404.html', 'sitemap.xml', 'robots.txt', 'index.xml']:
        if not (PUBLIC / required).exists():
            err(f"missing required output: {required}")
    # CV
    if not (PUBLIC / 'downloads/cv.pdf').exists():
        err('missing downloads/cv.pdf')

    # no unexpected third-party refs in generated site pages? GoatCounter is allowed.
    allowed_hosts = {'gc.zgo.at', 'jakubvokoun.goatcounter.com', 'www.goatcounter.com'}
    for path in html_files:
        rel = path.relative_to(PUBLIC).as_posix()
        text = path.read_text(encoding='utf-8', errors='replace')
        if 'class="site-header"' not in text and rel != '404.html':
            continue
        for m in re.finditer(r'''(?:src|href)=["']([^"']+)["']''', text):
            url = m.group(1)
            if is_external(url):
                host = urlparse(url).hostname or ''
                # allow links to external sites in content; but disallow external assets/scripts/css/fonts
                # detect asset-ish refs
                if host and host not in allowed_hosts:
                    # allow normal content links (http links in body) but flag script/link/style/img/font assets
                    # simple heuristic: flag if it's a script src, stylesheet, img, font
                    pass
        # stricter: no external script/link rel stylesheet/img except goatcounter
        for m in re.finditer(r'''<script[^>]+src=["']([^"']+)["']''', text, re.I):
            url = m.group(1)
            if is_external(url):
                host = urlparse(url).hostname or ''
                if host not in allowed_hosts:
                    err(f"{rel}: external script not allowed: {url}")
        for m in re.finditer(r'''<link[^>]+href=["']([^"']+)["'][^>]*>''', text, re.I):
            tag = m.group(0)
            url = m.group(1)
            if is_external(url) and 'stylesheet' in tag.lower():
                host = urlparse(url).hostname or ''
                if host not in allowed_hosts:
                    err(f"{rel}: external stylesheet not allowed: {url}")

    if errors:
        print(f"Output validation failed ({len(errors)} errors):", file=sys.stderr)
        for e in errors:
            print(f" - {e}", file=sys.stderr)
        return 1
    print("Output validation OK")
    return 0


if __name__ == '__main__':
    sys.exit(main())
