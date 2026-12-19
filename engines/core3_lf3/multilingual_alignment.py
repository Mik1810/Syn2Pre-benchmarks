"""Distributional lexical association from real parallel training sentences.
This is a candidate generator, not sense-disambiguated translation or IBM alignment.
"""
import argparse, json, sqlite3
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from multilingual_corpus import DEFAULT

def build_links(path=DEFAULT,min_count=4,top=12):
    db=sqlite3.connect(path);db.execute('DROP TABLE IF EXISTS word_links');db.execute('CREATE TABLE word_links(src TEXT,dst TEXT,word TEXT,candidate TEXT,score REAL,cooccur INTEGER,PRIMARY KEY(src,dst,word,candidate))')
    result={}
    for (lang,) in db.execute('SELECT DISTINCT lang FROM pairs').fetchall():
        rows=db.execute('SELECT en_norm,other_norm FROM pairs WHERE lang=?',(lang,)).fetchall();n=len(rows)
        cf=[Counter(),Counter()]
        for row in rows:
            for i,s in enumerate(row):cf[i].update(set(s.split()))
        vocab=[sorted(k for k,v in c.items() if v>=min_count) for c in cf];ids=[{w:i for i,w in enumerate(v)} for v in vocab]
        mats=[]
        for j in range(2):
            idx=[];ptr=[0]
            for row in rows:
                idx.extend(ids[j][w] for w in set(row[j].split()) if w in ids[j]);ptr.append(len(idx))
            mats.append(csr_matrix((np.ones(len(idx),dtype=np.int32),np.array(idx,np.int32),np.array(ptr,np.int32)),shape=(n,len(vocab[j]))))
        cross=(mats[0].T@mats[1]).tocsr();langs=['en',lang];nr=[]
        for j,c in enumerate([cross,cross.T.tocsr()]):
            freq=np.array([cf[1-j][w] for w in vocab[1-j]],dtype=float);out=[]
            for i,w in enumerate(vocab[j]):
                k0,k1=c.indptr[i:i+2];ix=c.indices[k0:k1];co=c.data[k0:k1];ok=co>=min_count;ix=ix[ok];co=co[ok]
                # Dice with a mild support correction to suppress accidental rare pairs.
                score=(2*co/(cf[j][w]+freq[ix]))*(co/(co+3))
                order=np.argsort(-score,kind='stable')[:top]
                out.extend((langs[j],langs[1-j],w,vocab[1-j][ix[k]],float(score[k]),int(co[k])) for k in order)
            db.executemany('INSERT INTO word_links VALUES (?,?,?,?,?,?)',out);nr.append(len(out))
        result[lang]={'training_rows':n,'eligible_word_forms':[len(v) for v in vocab],'links':nr,'minimum_cooccurrence':min_count}
    db.commit();db.close();return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--db',default=str(DEFAULT));p.add_argument('--min-count',type=int,default=4);p.add_argument('--top',type=int,default=12);a=p.parse_args();print(json.dumps(build_links(a.db,a.min_count,a.top),indent=2))
