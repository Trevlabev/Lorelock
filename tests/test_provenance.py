import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from lorelock.provenance import migrate, refresh, relocate, stable_key, links


def fixture(db, offset=0):
    db.executescript('''PRAGMA foreign_keys=ON;
    CREATE TABLE sources(id INTEGER PRIMARY KEY,digest TEXT,profile TEXT,work TEXT,build TEXT,language TEXT,path TEXT);
    CREATE TABLE assets(id INTEGER PRIMARY KEY,source_id INTEGER REFERENCES sources(id),member TEXT,mime TEXT);
    CREATE TABLE records(id INTEGER PRIMARY KEY,asset_id INTEGER REFERENCES assets(id),locator TEXT,metadata TEXT);
    PRAGMA user_version=1;''')
    sid=offset+1
    db.execute('INSERT INTO sources VALUES(?,?,?,?,?,?,?)',(sid,hashlib.sha256(b'original').hexdigest(),'aw2','Synthetic','1','en','old'))
    for aid, member, mime in [(offset+1,'root/data/document_catalog.csv',None),(offset+2,'root/documents/images/first/sample.webp','image/webp'),(offset+3,'root/documents/images/second/sample.webp','image/webp')]:
        db.execute('INSERT INTO assets VALUES(?,?,?,?)',(aid,sid,member,mime))
    for i,path in enumerate(['first/sample.webp','absent/sample.webp'],1):
        db.execute('INSERT INTO records VALUES(?,?,?,?)',(offset+i,offset+1,'row:'+str(i),json.dumps({'asset_path':path})))
    db.commit()


class ProvenanceTests(unittest.TestCase):
    def test_migration_keys_links_and_gaps(self):
        with sqlite3.connect(':memory:') as db:
            fixture(db); migrate(db); migrate(db)
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],3)
            self.assertEqual(db.execute('SELECT count(*) FROM records').fetchone()[0],2)
            self.assertEqual(len(links(db,1)),1)
            self.assertEqual(links(db,1)[0][0],2)
            self.assertEqual(db.execute('SELECT count(*) FROM association_gaps').fetchone()[0],1)
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(),[])
            with db: refresh(db,1)
            self.assertEqual(db.execute('SELECT count(*) FROM asset_links').fetchone()[0],1)
    def test_cross_database_identity(self):
        with sqlite3.connect(':memory:') as a, sqlite3.connect(':memory:') as b:
            fixture(a); fixture(b,100); migrate(a); migrate(b)
            self.assertEqual(a.execute('SELECT stable_key FROM record_keys ORDER BY record_id').fetchall(),b.execute('SELECT stable_key FROM record_keys ORDER BY record_id').fetchall())
            self.assertNotEqual(stable_key('a','bc'),stable_key('ab','c'))
    def test_relocation_hash_guard(self):
        with sqlite3.connect(':memory:') as db, tempfile.TemporaryDirectory() as d:
            fixture(db); migrate(db)
            path=Path(d)/'new.zip'; path.write_bytes(b'wrong')
            with self.assertRaises(ValueError): relocate(db,1,path)
            self.assertEqual(db.execute('SELECT path FROM sources').fetchone()[0],'old')
            path.write_bytes(b'original'); relocate(db,1,path)
            self.assertEqual(db.execute('SELECT path FROM sources').fetchone()[0],str(path.resolve()))
    def test_migration_rollback(self):
        with sqlite3.connect(':memory:') as db:
            fixture(db)
            db.execute("UPDATE records SET metadata='bad json' WHERE id=1"); db.commit()
            with self.assertRaises(ValueError): migrate(db)
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],1)
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master WHERE name='record_keys'").fetchone())

    def test_v2_to_v3_preserves_keys(self):
        with sqlite3.connect(':memory:') as db:
            fixture(db); migrate(db)
            keys=db.execute('SELECT * FROM record_keys ORDER BY record_id').fetchall()
            db.execute('DROP TABLE alternatives')
            db.execute('PRAGMA user_version=2')
            db.commit()
            migrate(db)
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],3)
            self.assertEqual(db.execute('SELECT * FROM record_keys ORDER BY record_id').fetchall(),keys)
            self.assertEqual(db.execute('SELECT count(*) FROM alternatives').fetchone()[0],0)
