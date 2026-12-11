import json, glob, os, math, random

# judgment lines: passage id, grade 0-3, s c p - (supports, contradicts, partly, not relevant)
claims = json.load(open("data/claims.json"))
qrels = {}
for c in claims:
    qrels[c["id"]] = {l.split()[0]: int(l.split()[1]) for l in open("judgments/%s.txt" % c["id"]) if l.strip()}


def dcg(g):
    # rel_1 + sum of rel_i / log2(i)
    return sum(x if i == 0 else x / math.log2(i + 1) for i, x in enumerate(g))


results = {}
lines = ["setup | nDCG@10 | Recall@20"]
for f in sorted(glob.glob("runs/*.json")):
    name = os.path.basename(f)[:-5]
    run = json.load(open(f))
    nd, rc = [], []
    for c in claims:
        # comparing naive and structured passages from judged in separate pools
        q = {p: g for p, g in qrels[c["id"]].items() if ("-n" in p) == name.startswith("naive")}
        ideal = dcg(sorted(q.values(), reverse=True)[:10])
        nd.append(dcg([q.get(p, 0) for p in run[c["id"]][:10]]) / ideal if ideal else 0)
        rel = [p for p in q if q[p] >= 2]
        rc.append(len([p for p in run[c["id"]][:20] if p in rel]) / len(rel) if rel else 0)
    results[name] = nd
    lines.append("%s | %.3f | %.3f" % (name, sum(nd) / 50, sum(rc) / 50))

# paired permutation test from the slides, flip the sign of each claim's difference with prob 0.5
lines += ["", "permutation test, naive vs struct nDCG@10, 10000 samples"]
random.seed(1)
for m in ["bm25", "dense", "hybrid"]:
    d = [a - b for a, b in zip(results["struct_" + m], results["naive_" + m])]
    hits = sum(abs(sum(x if random.random() < 0.5 else -x for x in d)) >= abs(sum(d)) for _ in range(10000))
    lines.append("%s: p = %.3f" % (m, hits / 10000))
open("results.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
