"""Large, indexed language resources. These are external resources, not native couplings.
All Tatoeba rows retain their original individual attribution. No test row is indexed.
"""
import argparse, hashlib, json, re, sqlite3, unicodedata, zipfile
from collections import Counter
from pathlib import Path
LANGS=('en','it','es')
DEFAULT=Path(__file__).resolve().parent/'resources'/'languages.sqlite'

def norm(s):
    s=unicodedata.normalize('NFC',s).casefold().replace('’',"'")
    return ' '.join(re.findall(r"[^\W_]+(?:'[^\W_]+)*",s,re.UNICODE))
def words(s): return norm(s).split()
def connect(path=DEFAULT):
    if not Path(path).exists():raise ValueError('Corpus index not built; run python multilingual_corpus.py build')
    return sqlite3.connect(f'{Path(path).resolve().as_uri()}?mode=ro',uri=True)
def entries(archive,lang):
    with zipfile.ZipFile(archive) as z:
        name=next(n for n in z.namelist() if n.endswith('.txt') and not Path(n).name.startswith('_'))
        with z.open(name) as f:
            for i,line in enumerate(f,1):
                row=line.decode('utf-8-sig').rstrip('\r\n').split('\t',2)
                if len(row)==3 and norm(row[0]) and norm(row[1]):yield (lang,i,*row)
def split(en):
    return int.from_bytes(hashlib.sha256(norm(en).encode()).digest()[:4],'big')%50==0

def build(path,archives):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.building')
    if tmp.exists():tmp.unlink()
    db=sqlite3.connect(tmp);db.executescript('''PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
    CREATE TABLE pairs(id INTEGER PRIMARY KEY,lang TEXT,source_line INTEGER,en TEXT,other TEXT,attribution TEXT,en_norm TEXT,other_norm TEXT);
    CREATE TABLE test(lang TEXT,source_line INTEGER,en TEXT,other TEXT,attribution TEXT,en_norm TEXT,other_norm TEXT);
    CREATE TABLE vocab(lang TEXT,word TEXT,n INTEGER,PRIMARY KEY(lang,word));
    CREATE VIRTUAL TABLE search USING fts5(en_norm,other_norm,content='pairs',content_rowid='id', tokenize='unicode61 remove_diacritics 0');
    CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);''')
    counts={l:Counter() for l in LANGS}; stats={}
    for lang,archive in archives:
        train=test=0;batch=[];hold=[]
        for l,i,en,other,credit in entries(archive,lang):
            a,b=norm(en),norm(other);row=(l,i,en,other,credit,a,b)
            if split(en):hold.append(row);test+=1
            else:
                batch.append(row);train+=1;counts['en'].update(a.split());counts[lang].update(b.split())
            if len(batch)>=5000:
                db.executemany('INSERT INTO pairs(lang,source_line,en,other,attribution,en_norm,other_norm) VALUES (?,?,?,?,?,?,?)',batch);batch=[]
            if len(hold)>=5000:db.executemany('INSERT INTO test VALUES (?,?,?,?,?,?,?)',hold);hold=[]
        db.executemany('INSERT INTO pairs(lang,source_line,en,other,attribution,en_norm,other_norm) VALUES (?,?,?,?,?,?,?)',batch)
        db.executemany('INSERT INTO test VALUES (?,?,?,?,?,?,?)',hold)
        stats[lang]={'training_pairs':train,'test_pairs':test,'archive':Path(archive).name}
    db.executemany('INSERT INTO vocab VALUES (?,?,?)',((l,w,n) for l,c in counts.items() for w,n in c.items()))
    db.executescript('CREATE INDEX en_lookup ON pairs(lang,en_norm); CREATE INDEX other_lookup ON pairs(lang,other_norm); INSERT INTO search(search) VALUES (\'rebuild\');')
    stats['vocabulary']={l:len(c) for l,c in counts.items()};db.execute('INSERT INTO meta VALUES (?,?)',('stats',json.dumps(stats)));db.commit();db.close();tmp.replace(path);return stats

def query(db,source,target,text,limit=5,near=True):
    if source==target or source not in LANGS or target not in LANGS:raise ValueError('Choose distinct en, it, es languages')
    q=norm(text); limit=max(1,min(20,int(limit)))
    if not q:return []
    if 'en' not in (source,target):
        # Pivot only exact attestations; do not silently chain approximate matches.
        out=[]
        for a in query(db,source,'en',text,limit,False):
            for b in query(db,'en',target,a['translation'],limit,False):
                out.append(dict(source=a['source'],translation=b['translation'],match='pivot-exact',via=a['translation'],attribution=[a['attribution'],b['attribution']]))
                if len(out)>=limit:return out
        return out
    lang=target if source=='en' else source; a,b=('en','other') if source=='en' else ('other','en');field=a+'_norm'
    exact=db.execute(f'SELECT {a},{b},attribution FROM pairs WHERE lang=? AND {field}=? LIMIT ?', (lang,q,limit)).fetchall()
    if exact:return [dict(source=x,translation=y,attribution=c,match='exact') for x,y,c in exact]
    if not near:return []
    toks=set(q.split()); terms=sorted(toks,key=lambda w: (db.execute('SELECT n FROM vocab WHERE lang=? AND word=?',(source,w)).fetchone() or (0,))[0])[:8]
    expr=' OR '.join(f'{field}:"{w.replace(chr(34),chr(34)*2)}"' for w in terms)
    if not expr:return []
    from difflib import SequenceMatcher
    candidates=db.execute(f'SELECT p.{a},p.{b},p.attribution FROM search JOIN pairs p ON p.id=search.rowid WHERE search MATCH ? AND p.lang=? ORDER BY bm25(search) LIMIT 100',(expr,lang)).fetchall()
    ranked=sorted(((SequenceMatcher(None,q,norm(x),autojunk=False).ratio(),x,y,c) for x,y,c in candidates),reverse=True)
    return [dict(source=x,translation=y,attribution=c,match='similar example, not translation',similarity=round(s,3)) for s,x,y,c in ranked[:limit]]

def vocabulary(db,lang,word,limit=10):
    if lang not in LANGS:raise ValueError('Unknown language')
    w=norm(word);r=db.execute('SELECT n FROM vocab WHERE lang=? AND word=?',(lang,w)).fetchone();return {'language':lang,'word':w,'training_count':r[0] if r else 0,'examples':query(db,lang,'it' if lang=='en' else 'en',word,limit)}

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['build','status']);p.add_argument('--db',default=str(DEFAULT));p.add_argument('--italian',default=str(DEFAULT.parent/'ita-eng.zip'));p.add_argument('--spanish');a=p.parse_args()
    if a.action=='build':print(json.dumps(build(a.db,[('it',a.italian)]+([('es',a.spanish)] if a.spanish else [])),indent=2))
    else:
        with connect(a.db) as db:print(db.execute("SELECT v FROM meta WHERE k='stats'").fetchone()[0])
if __name__=='__main__':main()
