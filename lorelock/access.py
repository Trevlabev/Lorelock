"""Attributed accessible derivatives, timing selectors and database verification."""
import hashlib
import json
import math
from pathlib import Path

MAX_ALTERNATIVE_BYTES = 2 * 1024 * 1024
KINDS = ('description', 'transcript')


def install(db):
    db.execute('''CREATE TABLE alternatives(
        id INTEGER PRIMARY KEY, asset_id INTEGER NOT NULL REFERENCES assets(id),
        kind TEXT NOT NULL CHECK(kind IN ('description','transcript')),
        language TEXT NOT NULL, attribution TEXT NOT NULL, body TEXT NOT NULL,
        sha256 TEXT NOT NULL, UNIQUE(asset_id,kind,language,attribution,sha256))''')
    db.execute('CREATE INDEX alternative_asset ON alternatives(asset_id,kind,language,id)')


def timing(metadata):
    """Use only explicit seconds, not guessed durations or unspecified units."""
    row = json.loads(metadata) if isinstance(metadata, str) else metadata
    try:
        values = [row['start_seconds'], row['end_seconds']]
        if any(isinstance(v, bool) for v in values):
            return None
        start, end = map(float, values)
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    if not (math.isfinite(start) and math.isfinite(end) and 0 <= start <= end):
        return None
    return start, end


def add(db, asset_id, kind, language, attribution, path):
    if kind not in KINDS or not language.strip() or not attribution.strip():
        raise ValueError('kind, language and attribution are required')
    if not db.execute('SELECT 1 FROM assets WHERE id=? AND mime IS NOT NULL', (asset_id,)).fetchone():
        raise ValueError('unknown or unsupported media asset')
    with Path(path).open('rb') as f:
        raw = f.read(MAX_ALTERNATIVE_BYTES + 1)
    if len(raw) > MAX_ALTERNATIVE_BYTES:
        raise ValueError('alternative exceeds 2 MiB')
    body = raw.decode('utf-8-sig')
    if not body.strip():
        raise ValueError('empty alternative')
    checksum = hashlib.sha256(raw).hexdigest()
    with db:
        db.execute('INSERT OR IGNORE INTO alternatives(asset_id,kind,language,attribution,body,sha256) VALUES(?,?,?,?,?,?)', (asset_id,kind,language,attribution,body,checksum))
        return db.execute('SELECT id FROM alternatives WHERE asset_id=? AND kind=? AND language=? AND attribution=? AND sha256=?', (asset_id,kind,language,attribution,checksum)).fetchone()[0]


def alternatives(db, asset_id):
    return db.execute('SELECT kind,language,attribution,body,sha256 FROM alternatives WHERE asset_id=? ORDER BY id DESC', (asset_id,)).fetchall()


def audit(db):
    """Check actual FTS contents and key coverage, not just row counts."""
    results = {
        'integrity': [r[0] for r in db.execute('PRAGMA integrity_check')],
        'foreign_key_violations': len(db.execute('PRAGMA foreign_key_check').fetchall()),
        'records': db.execute('SELECT count(*) FROM records').fetchone()[0],
        'fts_rows': db.execute('SELECT count(*) FROM search').fetchone()[0],
        'record_keys': db.execute('SELECT count(*) FROM record_keys').fetchone()[0],
        'fts_missing_or_changed': db.execute('SELECT count(*) FROM records r LEFT JOIN search f ON f.rowid=r.id WHERE f.rowid IS NULL OR r.title IS NOT f.title OR r.body IS NOT f.body OR r.native_id IS NOT f.native_id OR r.metadata IS NOT f.metadata').fetchone()[0],
        'fts_orphans': db.execute('SELECT count(*) FROM search f LEFT JOIN records r ON r.id=f.rowid WHERE r.id IS NULL').fetchone()[0],
        'keys_missing': db.execute('SELECT count(*) FROM records r LEFT JOIN record_keys k ON k.record_id=r.id WHERE k.record_id IS NULL').fetchone()[0],
        'alternatives': db.execute('SELECT count(*) FROM alternatives').fetchone()[0],
    }
    results['passed'] = results['integrity'] == ['ok'] and not any(results[k] for k in ('foreign_key_violations','fts_missing_or_changed','fts_orphans','keys_missing')) and results['records'] == results['fts_rows'] == results['record_keys']
    return results


def archive_budget(infos):
    """Reject oversized declared ZIP workloads before member decompression."""
    if len(infos) > 100_000:
        raise ValueError('archive exceeds 100000 members')
    if any(i.file_size < 0 or i.file_size > 512 * 1024**2 for i in infos):
        raise ValueError('archive member exceeds 512 MiB')
    if sum(i.file_size for i in infos) > 8 * 1024**3:
        raise ValueError('archive expands beyond 8 GiB')
