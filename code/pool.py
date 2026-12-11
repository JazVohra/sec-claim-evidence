import json, glob, os, random

# writes one judging sheet per claim.
# the top 10 of every run in random order without run names & ranks
claims = json.load(open("data/claims.json"))
text = {p["id"]: p["text"] for p in json.load(open("data/passages/naive.json")) + json.load(open("data/passages/struct.json"))}
runs = [json.load(open(f)) for f in sorted(glob.glob("runs/*.json"))]
os.makedirs("judge", exist_ok=True)
for c in claims:
    pool = sorted(set(p for r in runs for p in r[c["id"]][:10]))
    random.seed(c["id"])
    random.shuffle(pool)
    out = [c["claim"], c["narrative"], ""]
    for p in pool:
        out += ["[%s]" % p, text[p], ""]
    open("judge/%s.txt" % c["id"], "w").write("\n".join(out))
