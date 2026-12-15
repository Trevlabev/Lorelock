"""Versioned migrations, stable keys and explicit source media associations."""
from . import access
import hashlib
import json
from pathlib import Path

VERSION = 3


def stable_key(*parts):
    encoded = json.dumps(parts, ensure_ascii=True, separators=(',', ':')).encode('ascii')
    return 'llr1:' + hashlib.sha256(encoded).hexdigest()


def refresh(db, source_id):
    """Populate derived indexes for one source inside the caller's transaction."""
    source = db.execute('SELECT digest,profile,work,build,language FROM sources WHERE id=?', (source_id,)).fetchone()
    if source is None:
        raise ValueError('unknown source')
    media = dict(db.execute('SELECT member,id FROM assets WHERE source_id=? AND mime IS NOT NULL', (source_id,)))
    records = db.execute('SELECT r.id,a.member,r.locator,r.metadata FROM records r JOIN assets a ON a.id=r.asset_id WHERE a.source_id=? ORDER BY r.id', (source_id,))
    for rid, member, locator, metadata in records:
        key = stable_key(*source, member, locator)
        db.execute('INSERT INTO record_keys(record_id,stable_key) VALUES(?,?) ON CONFLICT(record_id) DO UPDATE SET stable_key=excluded.stable_key', (rid,key))
        root = member.split('/',1)[0]
        expected = []
        if source[1] == 'aw2' and member.endswith('/data/document_catalog.csv'):
            row = json.loads(metadata)
            if row.get('asset_path'):
                expected.append((root+'/documents/images/'+row['asset_path'], 'asset_path'))
        elif source[1] == 'rcu' and member.endswith(('/FBC_LOGICAL_DOCUMENTS.csv','/FBC_IMAGE_MANIFEST.csv')):
            row = json.loads(metadata)
            if member.endswith('/FBC_LOGICAL_DOCUMENTS.csv'):
                expected.extend((root+'/'+p.strip(), 'SourcePaths') for p in row.get('SourcePaths','').split(' | ') if p.strip())
            elif row.get('RelativePath'):
                expected.append((root+'/'+row['RelativePath'],'RelativePath'))
        for path, field in expected:
            aid = media.get(path)
            if aid is not None:
                db.execute('INSERT OR IGNORE INTO asset_links VALUES(?,?,?)', (rid,aid,field))
            else:
                db.execute('INSERT OR IGNORE INTO association_gaps VALUES(?,?,?)', (rid,path,field))


def migrate(db):
    """Atomic additive migrations from versions 1 and 2."""
    if db.in_transaction:
        raise ValueError('migration requires an idle connection')
    with db:
        db.execute('BEGIN IMMEDIATE')
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version == VERSION:
            return
        if version not in (1,2):
            raise ValueError('unsupported database version')
        if version == 1:
            db.execute('CREATE TABLE record_keys(record_id INTEGER PRIMARY KEY REFERENCES records(id), stable_key TEXT NOT NULL UNIQUE)')
            db.execute('CREATE TABLE asset_links(record_id INTEGER REFERENCES records(id), asset_id INTEGER REFERENCES assets(id), field TEXT NOT NULL, PRIMARY KEY(record_id,asset_id,field))')
            db.execute('CREATE TABLE association_gaps(record_id INTEGER REFERENCES records(id), expected_member TEXT NOT NULL, field TEXT NOT NULL, PRIMARY KEY(record_id,expected_member,field))')
            for (sid,) in db.execute('SELECT id FROM sources ORDER BY id'):
                refresh(db,sid)
        access.install(db)
        db.execute('PRAGMA user_version=3')


def relocate(db, source_id, archive):
    """Relocate a source only when its complete archive hash is unchanged."""
    path = Path(archive).resolve(strict=True)
    if not path.is_file():
        raise ValueError('replacement must be a regular file')
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    with db:
        cursor = db.execute('UPDATE sources SET path=? WHERE id=? AND digest=?', (str(path),source_id,h.hexdigest()))
        if cursor.rowcount != 1:
            raise ValueError('unknown source or archive hash mismatch')


def links(db, record_id):
    return db.execute('SELECT a.id,a.member,a.mime,l.field FROM asset_links l JOIN assets a ON a.id=l.asset_id WHERE l.record_id=? ORDER BY a.member', (record_id,)).fetchall()
