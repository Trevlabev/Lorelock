"""Integration coverage using synthetic assets, never real corpus content."""
import base64
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from lorelock import access, corpus


class ExplorerTests(unittest.TestCase):
    def test_local_routes_and_escaping(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root / 'fixture.zip'
            database = root / 'fixture.sqlite'
            pixel = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jX1sAAAAASUVORK5CYII=')
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('notes.csv', 'id,title,text,start_seconds,end_seconds\nX1,Example,Original [REDACTED],1,2\n')
                z.writestr('image.png', pixel)
                z.writestr('unknown.bin', 'unknown')
            corpus.import_zip(database, archive)
            desc = root / 'description.txt'
            desc.write_text('Synthetic <script>not executable</script> description.', encoding='utf-8')
            with corpus.connect(database) as db:
                aid = db.execute('SELECT id FROM assets WHERE mime IS NOT NULL').fetchone()[0]
                key = db.execute('SELECT stable_key FROM record_keys').fetchone()[0]
                access.add(db, aid, 'description', 'en', 'Synthetic reviewer', desc)
                self.assertTrue(access.audit(db)['passed'])
            db.close()
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                port = sock.getsockname()[1]
            base = f'http://127.0.0.1:{port}'
            process = subprocess.Popen([sys.executable, '-m', 'lorelock.corpus', 'serve', '--db', str(database), '--port', str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            try:
                deadline = time.monotonic() + 10
                while True:
                    try:
                        with opener.open(base, timeout=1): break
                    except urllib.error.URLError:
                        if process.poll() is not None or time.monotonic() >= deadline: raise
                        time.sleep(0.05)
                paths = ['/', '/?q=Original', '/record?key='+key, '/media', '/media-item?id='+str(aid), '/asset?id='+str(aid), '/sources', '/gaps?source=1']
                for path in paths:
                    with self.subTest(path=path), opener.open(base+path, timeout=5) as response:
                        data = response.read()
                        self.assertEqual(response.status, 200)
                        self.assertEqual(response.headers['Cross-Origin-Resource-Policy'], 'same-origin')
                        if path.startswith('/media-item'):
                            self.assertIn(b'&lt;script&gt;', data)
                            self.assertNotIn(b'<script>', data)
                        if path.startswith('/asset'):
                            self.assertEqual(data, pixel)
                        if path.startswith('/record'):
                            self.assertIn(b'Source timing: 1.0 to 2.0 seconds', data)
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    opener.open(urllib.request.Request(base, headers={'Host':'example.org'}), timeout=5)
                self.assertEqual(caught.exception.code, 403)
                caught.exception.close()
            finally:
                process.terminate()
                process.wait(timeout=5)
