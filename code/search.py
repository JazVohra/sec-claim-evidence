import json, re, math, os, collections
import numpy as np
from sentence_transformers import SentenceTransformer

claims = json.load(open("data/claims.json"))
naive = json.load(open("data/passages/naive.json"))
struct = json.load(open("data/passages/struct.json"))
STOP = set("a an the of and or in on to for from by with at as is are was were be been it its this that these those than "
           "our we us their they has have had which what who will would can could more most about into over not no".split())
model = SentenceTransformer("BAAI/bge-small-en-v1.5")
# bge requires this prefix on queries
qv = model.encode(["Represent this sentence for searching relevant passages: " + c["claim"] for c in claims], normalize_embeddings=True)


def toks(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP]


def minmax(x):
    return (x - x.min()) / (x.max() - x.min()) if x.max() > x.min() else x * 0


os.makedirs("runs", exist_ok=True)
for name, passages, field in [("naive", naive, "text"), ("struct", struct, "text"),
                              ("noheaders", struct, "noheaders"), ("nometa", struct, "nometa")]:
    texts = [p[field] for p in passages]
    tf = [collections.Counter(toks(t)) for t in texts]
    dl = [sum(c.values()) for c in tf]
    avdl = sum(dl) / len(dl)
    df = collections.Counter(w for c in tf for w in c)
    N = len(texts)
    if not os.path.exists("data/emb_%s.npy" % name):
        np.save("data/emb_%s.npy" % name, model.encode(texts, normalize_embeddings=True))
    emb = np.load("data/emb_%s.npy" % name)

    runs = {"bm25": {}, "dense": {}, "hybrid": {}}
    for ci, c in enumerate(claims):
        # only the claim's own company is searched
        idx = [i for i, p in enumerate(passages) if p["company"] == c["company"]]
        bm = []
        for i in idx:
            # BM25 from the class example, k1 = 1.2, b = 0.75, no relevance info
            K = 1.2 * (0.25 + 0.75 * dl[i] / avdl)
            bm.append(sum(math.log((N - df[t] + 0.5) / (df[t] + 0.5)) * 2.2 * tf[i][t] / (K + tf[i][t])
                          for t in set(toks(c["claim"])) if tf[i][t]))
        bm = np.array(bm)
        dense = emb[idx] @ qv[ci]
        for m, s in [("bm25", bm), ("dense", dense), ("hybrid", 0.5 * minmax(bm) + 0.5 * minmax(dense))]:
            runs[m][c["id"]] = [passages[idx[j]]["id"] for j in np.argsort(-s)[:20]]
    for m in runs:
        json.dump(runs[m], open("runs/%s_%s.json" % (name, m), "w"))
    print("done", name)
