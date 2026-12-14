import hashlib
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from lorelock.corpus import import_zip, search

class CorpusTests(unittest.TestCase):
    def test_import_search_reimport(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); archive=root/'sample.zip'; db=root/'local.sqlite'
            with zipfile.ZipFile(archive,'w') as z:
                z.writestr('notes.csv','id,title,text\nX1,Sample,The fictional anchor [REDACTED]\n')
                z.writestr('a.txt','fictional anchor')
                z.writestr('b.txt','fictional anchor')
                z.writestr('unknown.bin',b'example')
            result=import_zip(db,archive,work='Synthetic',build='1',language='en')
            self.assertEqual((result['assets'],result['records'],result['gaps']),(4,3,1))
            self.assertTrue(import_zip(db,archive,work='Synthetic',build='1',language='en')['duplicate_import'])
            with sqlite3.connect(db) as c:
                self.assertEqual(len(search(c,'anchor')),3)
                self.assertEqual(len(search(c,'anchor','research')),1)
                self.assertEqual(c.execute('SELECT count(DISTINCT digest) FROM assets').fetchone()[0],3)
                self.assertIn('[REDACTED]',c.execute("SELECT body FROM records WHERE native_id='X1'").fetchone()[0])
                self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
                self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_bad_member_rolls_back(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); archive=root/'sample.zip'; db=root/'local.sqlite'
            with zipfile.ZipFile(archive,'w') as z:
                z.writestr('rows.ndjson','{"text":"first"}\nnot json\n')
                z.writestr('valid.txt','second')
            result=import_zip(db,archive)
            self.assertEqual((result['records'],result['gaps']),(1,1))
            with sqlite3.connect(db) as c:
                self.assertEqual(len(search(c,'first')),0)
                self.assertEqual(len(search(c,'second')),1)
    def test_duplicate_member_names_rejected(self):
        import warnings
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); archive=root/'sample.zip'; db=root/'local.sqlite'
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                with zipfile.ZipFile(archive,'w') as z:
                    z.writestr('a.txt','one'); z.writestr('a.txt','two')
            with self.assertRaises(ValueError): import_zip(db,archive)
