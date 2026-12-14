# SPDX-License-Identifier: MIT
# Copyright (c) 2026 The RadioFoundry Authors
"""Tests for the offline programmer's asset selection and local server."""
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("offline_package", ROOT / "tools/offline-programmer/package.py")
package = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(package)


def put(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class Assets(unittest.TestCase):
    def test_imports_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            put(site, "static/js/editor/app.js", 'import "../codeplug/model.js?v=1"; import("./extra.js");')
            put(site, "static/js/editor/extra.js", "export const x = 1;")
            put(site, "static/js/codeplug/model.js", "export const m = 1;")
            put(site, "static/js/site.js", 'import { x } from "./langhint.js";')
            put(site, "static/js/langhint.js", "export const x = 1;")
            put(site, "static/js/unrelated.js", "")
            got = {p.as_posix() for p in package.modules(site)}
            self.assertEqual(got, {"static/js/editor/app.js", "static/js/editor/extra.js", "static/js/codeplug/model.js",
                                   "static/js/site.js", "static/js/langhint.js"})
            text = '<a href="../docs/index.html">Docs</a><a href="../es/codeplug/index.html">Español</a><a href="../static/a.css">CSS</a>'
            result = package.page_links(text, Path("codeplug/index.html"), {"codeplug/index.html", "es/codeplug/index.html"})
            self.assertIn('href="https://radiofoundry.org/docs/index.html"', result)
            self.assertIn('href="../es/codeplug/index.html"', result)
            self.assertIn('href="../static/a.css"', result)

    def test_missing_import_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            put(site, "static/js/editor/app.js", 'import "./missing.js";')
            put(site, "static/js/site.js", "")
            with self.assertRaises(FileNotFoundError):
                package.modules(site)

    def test_prepared_package_is_editor_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            site, output = Path(tmp) / "input", Path(tmp) / "output" / "site"
            metadata = {"default_language": "en", "languages": [{"code": "en"}, {"code": "es"}],
                        "reports": {"sentry_dsn": "https://example.invalid"}}
            put(site, "data/site.json", json.dumps(metadata))
            put(site, "data/radios.json", '{"radios": []}')
            put(site, "data/releases.json", '{"releases": [1]}')
            for rel in ("codeplug/index.html", "es/codeplug/index.html", "static/js/editor/app.js", "static/js/site.js",
                        "static/css/tokens.css", "static/css/site.css", "static/img/icon.svg", "static/img/icon-32.png",
                        "static/img/apple-touch-icon.png", "static/vendor/tom-select/tom-select.default.css",
                        "static/vendor/tom-select/tom-select.complete.min.js", "static/vendor/tom-select/README.md"):
                put(site, rel, "test")
            put(site, "flash/index.html", "not included")
            package.prepare(site, output)
            self.assertTrue((output / "es/codeplug/index.html").is_file())
            self.assertFalse((output / "flash/index.html").exists())
            self.assertEqual(json.loads((output / "data/site.json").read_text(encoding="utf-8"))["reports"], {"sentry_dsn": ""})
            self.assertEqual(json.loads((output / "data/releases.json").read_text(encoding="utf-8")), {"releases": []})
            self.assertTrue((output.parent / "LICENSE").is_file())
            self.assertTrue((output.parent / "LICENSES/Apache-2.0.txt").is_file())


@unittest.skipUnless(os.name == "nt", "Windows .NET Framework server")
class Server(unittest.TestCase):
    def test_http_and_port_conflict(self):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", 8000))
            except OSError:
                self.skipTest("port 8000 is in use")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            put(root, "site/codeplug/index.html", "editor")
            put(root, "site/static/js/editor.js", "module")
            put(root, "private.txt", "not served")
            csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
            exe = root / "server.exe"
            subprocess.run([str(csc), "/nologo", "/out:" + str(exe), str(ROOT / "tools/offline-programmer/server.cs")], check=True)
            proc = subprocess.Popen([str(exe)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            try:
                ready = proc.stdout.readline()
                if b"Open Google Chrome or Microsoft Edge and go to http://localhost:8000/" not in ready:
                    self.fail("unexpected startup message: " + ready.decode(errors="replace"))
                self.assertIn(b"Keep this window open", proc.stdout.readline())
                with urllib.request.urlopen("http://localhost:8000/", timeout=5) as r:
                    self.assertEqual(r.read(), b"editor")
                with urllib.request.urlopen("http://127.0.0.1:8000/static/js/editor.js", timeout=5) as r:
                    self.assertTrue(r.headers["Content-Type"].startswith("text/javascript"))
                    self.assertEqual(r.read(), b"module")
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen("http://localhost:8000/missing", timeout=5)
                self.assertEqual(error.exception.code, 404)
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen("http://localhost:8000/%2e%2e/private.txt", timeout=5)
                self.assertIn(error.exception.code, (400, 403, 404))
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(urllib.request.Request("http://localhost:8000/", method="POST"), timeout=5)
                self.assertEqual(error.exception.code, 405)
                with urllib.request.urlopen(urllib.request.Request("http://localhost:8000/codeplug/index.html", method="HEAD"), timeout=5) as r:
                    self.assertEqual(r.read(), b"")
                    self.assertEqual(r.headers["Content-Length"], "6")
                other = subprocess.run([str(exe), "--no-browser"], capture_output=True, timeout=10)
                self.assertNotEqual(other.returncode, 0)
                self.assertIn(b"port 8000", other.stderr)
            finally:
                proc.terminate()
                proc.communicate(timeout=10)


if __name__ == "__main__":
    unittest.main()
