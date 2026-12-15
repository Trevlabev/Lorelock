"""Local corpus import and read-only browser explorer (standard library)."""
import argparse
from contextlib import closing
from . import provenance, access
import csv
import hashlib
import html
import io
import json
import re
import sqlite3
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, urlencode, urlsplit

VERSION = provenance.VERSION
MEDIA = {'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp','.mp3':'audio/mpeg','.wav':'audio/wav','.ogg':'audio/ogg','.mp4':'video/mp4','.webm':'video/webm'}
SCHEMA = '''CREATE TABLE IF NOT EXISTS sources(id INTEGER PRIMARY KEY, digest TEXT NOT NULL, profile TEXT NOT NULL, name TEXT NOT NULL, path TEXT NOT NULL, work TEXT NOT NULL, build TEXT NOT NULL, language TEXT NOT NULL, UNIQUE(digest,profile,work,build,language));
CREATE TABLE IF NOT EXISTS assets(id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES sources(id), member TEXT NOT NULL, bytes INTEGER NOT NULL, digest TEXT NOT NULL, mime TEXT, UNIQUE(source_id,member));
CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY, asset_id INTEGER NOT NULL REFERENCES assets(id), locator TEXT NOT NULL, native_id TEXT, kind TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL, metadata TEXT NOT NULL, UNIQUE(asset_id,locator));
CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(title,body,native_id,metadata);
CREATE INDEX IF NOT EXISTS asset_digest ON assets(digest);
CREATE INDEX IF NOT EXISTS record_kind ON records(kind);
CREATE TABLE IF NOT EXISTS gaps(source_id INTEGER NOT NULL REFERENCES sources(id), member TEXT NOT NULL, reason TEXT NOT NULL);
'''

def connect(path):
    db = sqlite3.connect(path)
    db.execute('PRAGMA foreign_keys=ON')
    return db

def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024*1024), b''):
        h.update(chunk)
    return h.hexdigest()

def profile(names):
    if any(n.endswith('/data/master_corpus.ndjson') for n in names): return 'aw2'
    if '01_MASTER/master_strings.csv' in names: return 'qb'
    if any(n.endswith('/00_CONTROL_CENTER/MASTER_CATALOG.csv') for n in names): return 'rcu'
    if 'resonant_scene_index.csv' in names or 'CONTROL_RESONANT_Scene_Index.csv' in names: return 'resonant'
    if any(n.endswith('.json3') for n in names): return 'transcripts'
    return 'generic'

def classify(p, n):
    if '/90_ARCHIVE_SUPERSEDED/' in n: return None
    if p == 'aw2':
        if n.endswith('/data/master_corpus.ndjson'): return 'source_record'
        if n.endswith('/data/document_catalog.csv'): return 'document'
        if n.endswith('/data/computer_email_records.csv'): return 'email'
        return None
    if p == 'qb':
        if n in ('01_MASTER/master_strings.csv','01_MASTER/logical_documents.csv','02_NARRATIVE_OBJECTS/narrative_objects.csv','03_DIALOGUE/dialogue_segments.csv','04_CHARACTER_DIARIES/character_diaries.csv','04_CHARACTER_DIARIES/diary_transcript_blocks.csv','05_RADIO_AND_RECAPS/radio_transcripts.csv','06_TIMELINE/timeline_overview.csv','07_JUNCTIONS/junction_choices.csv','08_QUANTUM_RIPPLES/quantum_ripples.csv'):
            return {'01_MASTER':'document' if 'logical' in n else 'string','02_NARRATIVE_OBJECTS':'document','03_DIALOGUE':'dialogue','04_CHARACTER_DIARIES':'diary','05_RADIO_AND_RECAPS':'radio','06_TIMELINE':'event','07_JUNCTIONS':'branch','08_QUANTUM_RIPPLES':'ripple'}[n.split('/')[0]]
        return None
    if p == 'rcu' and n.endswith('.csv'):
        return 'catalog' if n.endswith(('MASTER_CATALOG.csv','FBC_LOGICAL_DOCUMENTS.csv','FBC_PDF_PAGE_INDEX.csv','FBC_IMAGE_MANIFEST.csv','TRANSCRIPT_MANIFEST.csv')) else ('research' if '/05_EVIDENCE_SYSTEM/CONTROL_RESONANT/' in n else None)
    if p == 'transcripts': return 'transcript' if n.endswith(('.clean.txt','.timestamped.txt')) else None
    if n.endswith(('.txt','.md')): return 'transcript' if 'transcript' in n.lower() else 'text'
    if p in ('resonant','generic') and n.endswith('.csv'): return 'research'
    if p == 'generic' and n.endswith(('.jsonl','.ndjson')): return 'source_record'
    return None

def rows(stream, name):
    with io.TextIOWrapper(stream, encoding='utf-8-sig', errors='strict', newline='') as text:
        if name.endswith('.csv'):
            for i, row in enumerate(csv.DictReader(text), 1):
                if None in row or any(v is None for v in row.values()): raise ValueError('malformed CSV row')
                yield 'row:'+str(i), row
        elif name.endswith(('.jsonl','.ndjson')):
            for i,line in enumerate(text,1):
                if line.strip():
                    row=json.loads(line)
                    if not isinstance(row,dict): raise ValueError('expected JSON object')
                    yield 'line:'+str(i),row
        else:
            body=text.read(16*1024*1024+1)
            if len(body)>16*1024*1024: raise ValueError('text member exceeds 16 Mi characters')
            yield 'file', {'text':body}

def pick(row, keys):
    return next((str(row[k]) for k in keys if row.get(k) not in (None,'')), '')

def import_zip(dbpath, archive, work='', build='', language=''):
    archive=Path(archive).resolve(strict=True)
    with archive.open('rb') as f: checksum=digest(f)
    db=connect(dbpath)
    try:
        version=db.execute('PRAGMA user_version').fetchone()[0]
        if version not in (0,1,2,VERSION): raise ValueError('unsupported database version')
        if version == 0:
            if db.execute("SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' LIMIT 1").fetchone():
                raise ValueError('refusing nonempty unversioned database')
            db.executescript(SCHEMA)
            db.execute('PRAGMA user_version=1')
        provenance.migrate(db)
        with zipfile.ZipFile(archive) as z, db:
            access.archive_budget(z.infolist())
            infos=[i for i in z.infolist() if not i.is_dir()]
            names=[i.filename for i in infos]
            if len(names)!=len(set(names)): raise ValueError('duplicate ZIP member names')
            p=profile(names)
            work=work or {'aw2':'Alan Wake 2','qb':'Quantum Break','rcu':'Remedy corpus','resonant':'Control Resonant','transcripts':'Community transcripts'}.get(p,'Unknown')
            existing=db.execute('SELECT id FROM sources WHERE digest=? AND profile=? AND work=? AND build=? AND language=?',(checksum,p,work,build,language)).fetchone()
            if existing: return {'source_id':existing[0],'duplicate_import':True}
            sid=db.execute('INSERT INTO sources(digest,profile,name,path,work,build,language) VALUES(?,?,?,?,?,?,?)',(checksum,p,archive.name,str(archive),work,build,language)).lastrowid
            count=0
            for info in infos:
                name=info.filename
                with z.open(info) as f: sha=digest(f)
                mime=MEDIA.get(PurePosixPath(name).suffix.lower())
                aid=db.execute('INSERT INTO assets(source_id,member,bytes,digest,mime) VALUES(?,?,?,?,?)',(sid,name,info.file_size,sha,mime)).lastrowid
                kind=classify(p,name)
                if not kind:
                    if not mime: db.execute('INSERT INTO gaps VALUES(?,?,?)',(sid,name,'inventory only; no selected parser'))
                    continue
                db.execute('SAVEPOINT member')
                added=0
                try:
                    with z.open(info) as f:
                        for locator,row in rows(f,name):
                            native=pick(row,('record_id','doc_id','object_id','RecordID','LogicalRecordID','VideoID','email_id','ID','engine_id','id','key','SourceID'))
                            title=pick(row,('title','Title','Scene / Event','Quest / Activity','filename','speaker_display','source_key','id')) or PurePosixPath(name).name
                            body=pick(row,('text','text_plain','body_plain','body','transcription_plain','Scene Summary','Claim','description','Description','source','value'))
                            meta=json.dumps(row,ensure_ascii=True,sort_keys=True)
                            rid=db.execute('INSERT INTO records(asset_id,locator,native_id,kind,title,body,metadata) VALUES(?,?,?,?,?,?,?)',(aid,locator,native,kind,title,body,meta)).lastrowid
                            db.execute('INSERT INTO search(rowid,title,body,native_id,metadata) VALUES(?,?,?,?,?)',(rid,title,body,native,meta))
                            added+=1
                    db.execute('RELEASE member'); count+=added
                except (UnicodeError,ValueError,csv.Error) as exc:
                    db.execute('ROLLBACK TO member'); db.execute('RELEASE member')
                    db.execute('INSERT INTO gaps VALUES(?,?,?)',(sid,name,type(exc).__name__))
            with archive.open('rb') as f:
                if digest(f)!=checksum: raise ValueError('archive changed during import')
            provenance.refresh(db,sid)
            return {'source_id':sid,'profile':p,'assets':len(infos),'records':count,'gaps':db.execute('SELECT count(*) FROM gaps WHERE source_id=?',(sid,)).fetchone()[0]}
    finally: db.close()

def search(db,q='',kind='',page=0):
    terms=re.findall(r'\w+',q)[:12]
    match=' AND '.join('"'+t+'"' for t in terms)
    sql='SELECT r.id,r.kind,r.title,substr(r.body,1,300),s.work FROM records r JOIN assets a ON a.id=r.asset_id JOIN sources s ON s.id=a.source_id'
    args=[]; conditions=[]
    if match:
        sql+=' JOIN search ON search.rowid=r.id'; conditions.append('search MATCH ?'); args.append(match)
    elif q.strip(): return []
    if kind: conditions.append('r.kind=?'); args.append(kind)
    if conditions: sql+=' WHERE '+' AND '.join(conditions)
    return db.execute(sql+' ORDER BY r.id LIMIT 51 OFFSET ?',(*args,page*50)).fetchall()

def serve(dbpath,port):
    dbpath=Path(dbpath).resolve(strict=True)
    with closing(sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True)) as check:
        if check.execute('PRAGMA user_version').fetchone()[0] != VERSION:
            raise ValueError('run the migrate command before serving')
    def esc(v): return html.escape(str(v),quote=True)
    def layout(body):
        return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lorelock local explorer</title><style>body{font:1rem/1.6 system-ui;max-width:70rem;margin:auto;padding:1rem;overflow-wrap:anywhere;background:#101820;color:#f2f6f7}a{color:#b3efbb}a:focus-visible,input:focus-visible,button:focus-visible,select:focus-visible{outline:3px solid #ffc879;outline-offset:3px}pre{white-space:pre-wrap;overflow-wrap:anywhere}img,video,audio{max-width:100%}article{border-bottom:1px solid #657882;padding:1rem 0}input,button,select{font:inherit;max-width:100%}</style><a href="#main">Skip to content</a><header><h1>Lorelock / Local explorer</h1><nav><a href="/">Search</a> · <a href="/media">Media</a> · <a href="/sources">Sources &amp; gaps</a></nav></header><main id="main">'+body+'</main></html>').encode()
    class Handler(BaseHTTPRequestHandler):
        def send(self,data,mime='text/html; charset=utf-8',status=200):
            self.send_response(status); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(data))); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Cache-Control','no-store'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('Cross-Origin-Resource-Policy','same-origin'); self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; media-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"); self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            if self.headers.get('Host') not in (f'127.0.0.1:{port}',f'localhost:{port}'):
                self.send(b'Invalid host','text/plain',403); return
            u=urlsplit(self.path); q=parse_qs(u.query); get=lambda k:q.get(k,[''])[0]
            try:
                with closing(sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True)) as db:
                    page=min(100000,max(0,int(get('page') or 0)))
                    if u.path=='/record':
                        if get('key'):
                            keyrow=db.execute('SELECT record_id FROM record_keys WHERE stable_key=?',(get('key'),)).fetchone()
                            if not keyrow: self.send(b'Not found','text/plain',404); return
                            record_id=keyrow[0]
                        else: record_id=int(get('id'))
                        row=db.execute('SELECT r.title,r.kind,r.native_id,r.locator,r.body,r.metadata,a.member,a.digest,s.name,s.work,s.build,s.language,s.digest FROM records r JOIN assets a ON a.id=r.asset_id JOIN sources s ON s.id=a.source_id WHERE r.id=?',(record_id,)).fetchone()
                        if not row: self.send(b'Not found','text/plain',404); return
                        body='<h2>'+esc(row[0])+'</h2><p>'+esc(row[1])+' / '+esc(row[2])+'</p><pre>'+esc(row[4])+'</pre><h3>Source and original metadata</h3><pre>'+esc(json.dumps(dict(zip(('locator','metadata','member','member_sha256','archive','work','build','language','archive_sha256'),row[3:4]+row[5:])),indent=2))+'</pre>'
                        span=access.timing(row[5])
                        if span is not None: body+='<p>Source timing: '+esc(span[0])+' to '+esc(span[1])+' seconds (explicit source fields)</p>'
                        key=db.execute('SELECT stable_key FROM record_keys WHERE record_id=?',(record_id,)).fetchone()[0]
                        body+='<h3>Stable record reference</h3><p><a href="/record?key='+esc(key)+'">'+esc(key)+'</a></p><h3>Associated source media</h3>'
                        associated=provenance.links(db,record_id)
                        if not associated: body+='<p>No explicit media link indexed.</p>'
                        for aid,member,mime,field in associated:
                            body+='<article><p><a href="/media-item?id='+str(aid)+'">'+esc(member)+'</a> · '+esc(field)+'</p>'
                            if mime.startswith('image/'):
                                alt=next((a[3] for a in access.alternatives(db,aid) if a[0]=='description'),'Source image; descriptive alternative unavailable.')
                                body+='<img loading="lazy" src="/asset?id='+str(aid)+'" alt="'+esc(alt)+'">'
                            body+='</article>'
                        for expected,field in db.execute('SELECT expected_member,field FROM association_gaps WHERE record_id=?',(record_id,)):
                            body+='<p>Unresolved reference ('+esc(field)+'): '+esc(expected)+'</p>'
                    elif u.path=='/media-item':
                        aid=int(get('id'))
                        item=db.execute('SELECT member,mime,bytes,digest FROM assets WHERE id=? AND mime IS NOT NULL',(aid,)).fetchone()
                        if not item: self.send(b'Not found','text/plain',404); return
                        member,mime,size,checksum=item
                        body='<h2>'+esc(member)+'</h2><p>Asset ID '+str(aid)+' · '+esc(mime)+' · '+str(size)+' bytes</p>'
                        alts=access.alternatives(db,aid)
                        url='/asset?id='+str(aid)
                        if size>64*1024*1024: body+='<p>Original exceeds the browser delivery limit.</p>'
                        elif mime.startswith('image/'):
                            alt=next((a[3] for a in alts if a[0]=='description'),'Source image; descriptive alternative unavailable.')
                            body+='<img src="'+url+'" alt="'+esc(alt)+'">'
                        elif mime.startswith(('audio/','video/')):
                            tag=mime.split('/')[0]
                            body+='<'+tag+' controls preload="none" src="'+url+'"></'+tag+'>'
                        body+='<p><a href="'+url+'">Open original media</a></p><h3>Attributed alternatives</h3>'
                        if not alts: body+='<p>No supplied description or transcript. Accessibility gap remains.</p>'
                        for kind,lang,attribution,content,sha in alts:
                            body+='<article><h4>'+esc(kind)+' · '+esc(lang)+'</h4><p>Attribution: '+esc(attribution)+'</p><pre>'+esc(content)+'</pre><p>Input SHA-256: '+esc(sha)+'</p></article>'
                        if mime.startswith('video/'): body+='<p>Timed captions are not yet supported.</p>'
                        body+='<h3>Original member SHA-256</h3><pre>'+esc(checksum)+'</pre>'
                    elif u.path=='/asset':
                        row=db.execute('SELECT a.member,a.mime,a.digest,s.path,a.bytes FROM assets a JOIN sources s ON s.id=a.source_id WHERE a.id=?',(int(get('id')),)).fetchone()
                        if not row or not row[1] or row[4]>64*1024*1024: self.send(b'Media unavailable','text/plain',404); return
                        with zipfile.ZipFile(row[3]) as z, z.open(row[0]) as f: data=f.read(64*1024*1024+1)
                        if len(data)!=row[4] or hashlib.sha256(data).hexdigest()!=row[2]: self.send(b'Source changed','text/plain',409); return
                        self.send(data,row[1]); return
                    elif u.path=='/media':
                        items=db.execute('SELECT id,member,mime FROM assets WHERE mime IS NOT NULL ORDER BY id LIMIT 51 OFFSET ?',(page*50,)).fetchall()
                        body='<h2>Media inventory</h2><p>Original assets; descriptions and captions may be unavailable.</p>'
                        for aid,name,mime in items[:50]: body+='<article><a href="/media-item?id='+str(aid)+'">'+esc(name)+'</a><p>'+esc(mime)+'</p></article>'
                        if page: body+='<a href="/media?page='+str(page-1)+'">Previous page</a> '
                        if len(items)>50: body+='<a href="/media?page='+str(page+1)+'">Next page</a>'
                    elif u.path=='/gaps':
                        sid=int(get('source')); body='<h2>Coverage gaps</h2><p><a href="/sources">Back to sources</a></p>'
                        items=db.execute('SELECT member,reason FROM gaps WHERE source_id=? ORDER BY member,reason LIMIT 51 OFFSET ?',(sid,page*50)).fetchall()
                        for member,reason in items[:50]: body+='<article><h3>'+esc(member)+'</h3><p>'+esc(reason)+'</p></article>'
                        if page: body+='<a href="/gaps?source='+str(sid)+'&amp;page='+str(page-1)+'">Previous page</a> '
                        if len(items)>50: body+='<a href="/gaps?source='+str(sid)+'&amp;page='+str(page+1)+'">Next page</a>'
                        body+='<h2>Unresolved explicit media references</h2>'
                        assoc=db.execute('SELECT g.record_id,g.expected_member,g.field FROM association_gaps g JOIN records r ON r.id=g.record_id JOIN assets a ON a.id=r.asset_id WHERE a.source_id=? ORDER BY g.record_id,g.expected_member LIMIT 51 OFFSET ?',(sid,page*50)).fetchall()
                        for rid,member,field in assoc[:50]: body+='<p><a href="/record?id='+str(rid)+'">'+esc(member)+'</a> · '+esc(field)+'</p>'
                        if len(assoc)>50: body+='<a href="/gaps?source='+str(sid)+'&amp;page='+str(page+1)+'">More unresolved references</a>'
                    elif u.path=='/sources':
                        body='<h2>Sources and coverage gaps</h2>'
                        for sid,name,work,d in db.execute('SELECT id,name,work,digest FROM sources ORDER BY id'):
                            counts=db.execute('SELECT count(*),count(DISTINCT digest) FROM assets WHERE source_id=?',(sid,)).fetchone(); gaps=db.execute('SELECT count(*) FROM gaps WHERE source_id=?',(sid,)).fetchone()[0]
                            body+='<article><h3>'+esc(name)+'</h3><p>'+esc(work)+' · '+str(counts[0])+' assets · '+str(counts[1])+' distinct hashes · '+str(gaps)+' unparsed members · <a href="/gaps?source='+str(sid)+'">Inspect gaps</a> · Source ID '+str(sid)+'</p><pre>'+esc(d)+'</pre></article>'
                    elif u.path=='/':
                        query=get('q'); kind=get('kind'); results=search(db,query,kind,page)
                        kinds=[r[0] for r in db.execute('SELECT DISTINCT kind FROM records ORDER BY kind')]
                        body='<h2>Search corpus</h2><form method="get"><label for="q">Search terms</label> <input id="q" name="q" value="'+esc(query)+'"> <label for="kind">Type</label> <select id="kind" name="kind"><option value="">All</option>'+''.join('<option'+(' selected' if k==kind else '')+'>'+esc(k)+'</option>' for k in kinds)+'</select> <button>Search</button></form><p>'+str(min(len(results),50))+' results on this page.</p>'
                        for rid,k,title,snippet,work in results[:50]: body+='<article><h3><a href="/record?id='+str(rid)+'">'+esc(title)+'</a></h3><p>'+esc(work)+' / '+esc(k)+'</p><p>'+esc(snippet)+'</p></article>'
                        if page: body+='<a href="/?'+esc(urlencode({'q':query,'kind':kind,'page':page-1}))+'">Previous page</a> '
                        if len(results)>50: body+='<a href="/?'+esc(urlencode({'q':query,'kind':kind,'page':page+1}))+'">Next page</a>'
                    else: self.send(b'Not found','text/plain',404); return
                self.send(layout(body))
            except (ValueError,OSError,sqlite3.Error,zipfile.BadZipFile,KeyError): self.send(b'Request unavailable','text/plain',400)
    with HTTPServer(('127.0.0.1',port),Handler) as server:
        print(f'Private local explorer: http://127.0.0.1:{port}/',flush=True); server.serve_forever()

def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command',required=True)
    imp=sub.add_parser('import'); imp.add_argument('archive'); imp.add_argument('--db',required=True); imp.add_argument('--work',default=''); imp.add_argument('--build',default=''); imp.add_argument('--language',default='')
    web=sub.add_parser('serve'); web.add_argument('--db',required=True); web.add_argument('--port',type=int,default=8765)
    migration=sub.add_parser('migrate'); migration.add_argument('--db',required=True)
    move=sub.add_parser('relocate'); move.add_argument('--db',required=True); move.add_argument('--source-id',type=int,required=True); move.add_argument('archive')
    audit=sub.add_parser('audit'); audit.add_argument('--db',required=True)
    alt=sub.add_parser('alternative'); alt.add_argument('--db',required=True); alt.add_argument('--asset-id',type=int,required=True); alt.add_argument('--kind',choices=access.KINDS,required=True); alt.add_argument('--language',required=True); alt.add_argument('--attribution',required=True); alt.add_argument('file')
    args=parser.parse_args()
    if args.command=='audit':
        with closing(sqlite3.connect(Path(args.db).resolve(strict=True).as_uri()+'?mode=ro',uri=True)) as db:
            if db.execute('PRAGMA user_version').fetchone()[0]!=VERSION: raise ValueError('run migrate before audit')
            result=access.audit(db)
        print(json.dumps(result,indent=2))
        raise SystemExit(0 if result['passed'] else 1)
    if args.command=='alternative':
        with closing(connect(Path(args.db).resolve(strict=True))) as db:
            provenance.migrate(db)
            print(json.dumps({'alternative_id':access.add(db,args.asset_id,args.kind,args.language,args.attribution,args.file)}))
        return
    if args.command in ('migrate','relocate'):
        with closing(connect(Path(args.db).resolve(strict=True))) as db:
            if args.command=='migrate': provenance.migrate(db)
            else: provenance.relocate(db,args.source_id,args.archive)
        print('Completed '+args.command)
        return
    if args.command=='import': print(json.dumps(import_zip(args.db,args.archive,args.work,args.build,args.language),indent=2))
    else: serve(args.db,args.port)

if __name__=='__main__': main()
