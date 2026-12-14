#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 The RadioFoundry Authors
"""Prepare the offline editor from a completed site build and compile its Windows installer."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[2]
IMPORT = re.compile(r'''(?:\bfrom\s*|\bimport\s*(?:\(\s*)?)["'](\.[^"']+)["']''')
HREF = re.compile(r'href="([^"]+)"')


def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def modules(site):
    """Follow relative static and literal dynamic imports from the editor and shared page."""
    pending = [Path("static/js/editor/app.js"), Path("static/js/site.js")]
    found = set()
    root = (site / "static" / "js").resolve()
    while pending:
        rel = pending.pop()
        path = (site / rel).resolve()
        if not path.is_relative_to(root):
            raise ValueError("JavaScript import outside static/js: " + str(rel))
        if path in found:
            continue
        text = path.read_text(encoding="utf-8")
        found.add(path)
        for name in IMPORT.findall(text):
            pending.append((path.parent / name.split("?", 1)[0]).resolve().relative_to(site.resolve()))
    return sorted(p.relative_to(site.resolve()) for p in found)


def page_links(text, page, pages):
    """Keep editor and asset links local; other site pages need the online site."""
    def replace(match):
        href = match.group(1)
        parsed = urlsplit(href)
        if parsed.scheme or parsed.netloc or href.startswith("#"):
            return match.group(0)
        target = urljoin("/" + page.as_posix(), href)
        path = urlsplit(target).path.lstrip("/")
        if path in pages or path.startswith("static/"):
            return match.group(0)
        return 'href="https://radiofoundry.org' + target + '"'
    return HREF.sub(replace, text)


def prepare(site, payload):
    site = site.resolve()
    metadata = json.loads((site / "data/site.json").read_text(encoding="utf-8"))
    default = metadata["default_language"]
    pages = [Path("codeplug/index.html") if lang["code"] == default else
             Path(lang["code"]) / "codeplug/index.html" for lang in metadata["languages"]]
    page_names = {p.as_posix() for p in pages}
    for page in pages:
        text = (site / page).read_text(encoding="utf-8")
        dest = payload / page
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(page_links(text, page, page_names), encoding="utf-8")
    for rel in modules(site):
        copy(site / rel, payload / rel)
    for rel in ("static/css/tokens.css", "static/css/site.css", "static/img/icon.svg", "static/img/icon-32.png",
                "static/img/apple-touch-icon.png", "static/vendor/tom-select/tom-select.default.css",
                "static/vendor/tom-select/tom-select.complete.min.js", "static/vendor/tom-select/README.md",
                "data/radios.json"):
        copy(site / rel, payload / rel)
    metadata["reports"] = {"sentry_dsn": ""}
    (payload / "data/site.json").write_text(json.dumps(metadata, ensure_ascii=False), encoding="utf-8")
    (payload / "data/releases.json").write_text('{"releases": []}\n', encoding="utf-8")
    for name in ("LICENSE", "AUTHORS", "LICENSES/Apache-2.0.txt"):
        copy(ROOT / name, payload.parent / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=ROOT / "build/site", help="completed site build")
    parser.add_argument("--out", type=Path, default=ROOT / "build/offline-installer", help="installer output directory")
    parser.add_argument("--iscc", default="ISCC.exe", help="path to Inno Setup 6 ISCC.exe")
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("the Windows installer must be built on Windows")
    csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rfoundry-offline-") as temp:
        payload = Path(temp) / "payload"
        payload.mkdir()
        prepare(args.site, payload / "site")
        subprocess.run([str(csc), "/nologo", "/target:exe", "/out:" + str(payload / "RadioFoundry-Programmer.exe"),
                        str(Path(__file__).with_name("server.cs"))], check=True)
        subprocess.run([args.iscc, "/DPayload=" + str(payload), "/DOutput=" + str(args.out.resolve()),
                        str(Path(__file__).with_name("installer.iss"))], check=True)
    print("Installer written to", args.out.resolve())
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        print("offline programmer:", e, file=sys.stderr)
        sys.exit(1)
