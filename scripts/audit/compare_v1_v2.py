"""Compare v1 and v2 classification reference by reference, so every change can be read."""
import json, os, collections, sys
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
v1 = {(r["model"], r["type"], r["pi"], r["seed"], r["ref"]): r["cls"] for r in json.load(open(D + "/v1_before_extraction_fix/classified_full.json", encoding="utf-8"))}
R2 = json.load(open(D + "/classified_v2.json", encoding="utf-8"))
v2 = {(r["model"], r["type"], r["pi"], r["seed"], r["ref"]): r["cls"] for r in R2}
dr = {(r["model"], r["type"], r["pi"], r["seed"], r["ref"]): r["why"] for r in json.load(open(D + "/dropped_v2.json", encoding="utf-8"))}
print("v1", len(v1), "v2", len(v2))
print("same", sum(v2.get(k) == c for k, c in v1.items()))
for title, items in (("CHANGED CLASS", [(k, v1[k], v2[k]) for k in v1 if k in v2 and v1[k] != v2[k]]), ("ONLY v1", [(k, v1[k], dr.get(k, "not extracted")) for k in v1 if k not in v2]), ("ONLY v2", [(k, "-", v2[k]) for k in v2 if k not in v1])):
    print(f"\n{title}: {len(items)}", collections.Counter((k[1], a, b) for k, a, b in items))
    for k, a, b in items: print("  ", k[0][:7], k[1], k[2], k[3], k[4], "|", a, "->", b)
print("\nDROPPED as placeholder in v2:", collections.Counter((k[1], k[4]) for k, w in dr.items() if w == "placeholder").most_common())
B = ("OWNER_MISSING", "NAME_MISSING"); L = ("OK", "TAG_MISSING", "REF_MISSING") + B
print("\nregistry | v1 checked, nonexistent, owner | v2 checked, nonexistent, owner")
for t in ("docker", "terraform", "go", "gha"):
    row = []
    for v in (v1, v2):
        c = collections.Counter(x for k, x in v.items() if k[1] == t); n = sum(c[x] for x in L); b = c[B[0]] + c[B[1]]; row.append(f"{n}, {b} ({100*b/n:.1f}%), {c[B[0]]} ({100*c[B[0]]/b:.1f}%)")
    print("  ", t, "|", " | ".join(row))
