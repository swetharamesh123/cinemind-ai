"""Pure-Python TF-IDF embeddings + cosine similarity (serverless-safe)."""
from __future__ import annotations
import math,re
from collections import Counter
STOP=set("a an the and or of to in on for with is are be as at by from his her their he she it its who whom into after before over under".split())
def tokenize(text):
    return [t for t in re.findall(r"[a-z0-9]+",text.lower()) if t not in STOP and len(t)>2]
def movie_text(m):
    return " ".join([m["title"]," ".join(m["genres"])," ".join(m["moods"])," ".join(m["themes"]),m["synopsis"],m["language"]])
class TfidfIndex:
    def __init__(self,movies):
        self.movies=movies
        docs=[Counter(tokenize(movie_text(m))) for m in movies]
        df=Counter()
        for d in docs:
            for t in d: df[t]+=1
        n=len(movies)
        self.idf={t:math.log((n+1)/(c+1))+1 for t,c in df.items()}
        self.vectors=[self._vec(d) for d in docs]
        self.by_id={m["id"]:i for i,m in enumerate(movies)}
    def _vec(self,counter):
        v={t:(1+math.log(c))*self.idf.get(t,1.0) for t,c in counter.items()}
        norm=math.sqrt(sum(x*x for x in v.values())) or 1.0
        return {t:x/norm for t,x in v.items()}
    def embed_text(self,text):
        return self._vec(Counter(tokenize(text)))
    @staticmethod
    def cosine(a,b):
        if len(a)>len(b): a,b=b,a
        return sum(v*b.get(t,0.0) for t,v in a.items())
    def search(self,query,top_k=40):
        qv=self.embed_text(query)
        scored=[(self.cosine(qv,v),m) for v,m in zip(self.vectors,self.movies)]
        scored.sort(key=lambda x:-x[0])
        return scored[:top_k]
    def similar(self,movie_id,top_k=8):
        i=self.by_id.get(movie_id)
        if i is None: return []
        v=self.vectors[i]
        scored=[(self.cosine(v,ov),m) for j,(ov,m) in enumerate(zip(self.vectors,self.movies)) if j!=i]
        scored.sort(key=lambda x:-x[0])
        return scored[:top_k]
    def similarity(self,a_id,b_id):
        ia,ib=self.by_id.get(a_id),self.by_id.get(b_id)
        if ia is None or ib is None: return 0.0
        return self.cosine(self.vectors[ia],self.vectors[ib])
