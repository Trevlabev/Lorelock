import sqlite3
import tempfile
import unittest
from pathlib import Path
from lorelock import access


class AccessTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('''PRAGMA foreign_keys=ON;
            CREATE TABLE assets(id INTEGER PRIMARY KEY,mime TEXT);
            INSERT INTO assets VALUES(1,'image/png');
            CREATE TABLE records(id INTEGER PRIMARY KEY,title TEXT,body TEXT,native_id TEXT,metadata TEXT);
            INSERT INTO records VALUES(1,'Sample','Original [REDACTED]','X1','{}');
            CREATE VIRTUAL TABLE search USING fts5(title,body,native_id,metadata);
            INSERT INTO search(rowid,title,body,native_id,metadata) SELECT id,title,body,native_id,metadata FROM records;
            CREATE TABLE record_keys(record_id INTEGER PRIMARY KEY REFERENCES records(id));
            INSERT INTO record_keys VALUES(1);''')
        access.install(self.db)

    def tearDown(self):
        self.db.close()

    def test_explicit_timing(self):
        self.assertEqual(access.timing({'start_seconds':'1.25','end_seconds':'2.5'}),(1.25,2.5))
        for row in ({},{'start_seconds':1,'end_seconds':0},{'start_seconds':'nan','end_seconds':3},{'start_seconds':True,'end_seconds':2}):
            self.assertIsNone(access.timing(row))

    def test_alternative_identity_and_preservation(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'description.txt'; path.write_text('An original description.',encoding='utf-8')
            first=access.add(self.db,1,'description','en','Synthetic reviewer',path)
            self.assertEqual(first,access.add(self.db,1,'description','en','Synthetic reviewer',path))
            path.write_text('A revised description.',encoding='utf-8')
            self.assertNotEqual(first,access.add(self.db,1,'description','en','Synthetic reviewer',path))
            self.assertEqual(len(access.alternatives(self.db,1)),2)
            self.assertEqual(self.db.execute('SELECT body FROM records').fetchone()[0],'Original [REDACTED]')
            with self.assertRaises(ValueError): access.add(self.db,2,'description','en','Reviewer',path)
            with self.assertRaises(ValueError): access.add(self.db,1,'description','en','',path)
            path.write_bytes(b'x'*(access.MAX_ALTERNATIVE_BYTES+1))
            with self.assertRaises(ValueError): access.add(self.db,1,'description','en','Reviewer',path)

    def test_audit_detects_same_count_index_drift(self):
        self.assertTrue(access.audit(self.db)['passed'])
        self.db.execute("UPDATE search SET body='wrong' WHERE rowid=1")
        report=access.audit(self.db)
        self.assertFalse(report['passed'])
        self.assertEqual(report['fts_missing_or_changed'],1)

    def test_archive_budget(self):
        from types import SimpleNamespace
        entry = lambda size: SimpleNamespace(file_size=size)
        access.archive_budget([entry(216*1024**2)])
        with self.assertRaises(ValueError): access.archive_budget([entry(513*1024**2)])
        with self.assertRaises(ValueError): access.archive_budget([entry(512*1024**2)]*17)
        with self.assertRaises(ValueError): access.archive_budget([entry(0)]*100001)
