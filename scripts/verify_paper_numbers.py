"""Recomputes, from the raw data and independently of the analysis scripts, the numbers that the two papers state but that are not in a generated result file."""
import json, glob, re, sys, collections, os
sys.stdout.reconfigure(encoding="utf-8")
E = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"
L = lambda p: json.load(open(E + p, encoding="utf-8"))
g = [json.loads(l) for l in open(E + "generations_full.jsonl", encoding="utf-8")]
print("replies", len(g), collections.Counter(x["model"] for x in g), "| keys", sorted(g[0]))
c = L("classified_v2.json"); rows = c if isinstance(c, list) else c.get("rows") or c.get("refs") or list(c.values())
print("classified rows", len(rows), "| keys", sorted(rows[0])); print(collections.Counter(r["cls"] for r in rows))
MISS = {"OWNER_MISSING", "NAME_MISSING"}; OKC = {"OK", "TAG_MISSING", "REF_MISSING"}
def name(r):
    x = r["ref"]
    if r["type"] == "docker": x = re.sub(r"@sha256:.*$", "", x); x = re.sub(r":[^/:]*$", "", x); x = re.sub(r"^docker\.io/", "", x); x = re.sub(r"^library/", "", x)
    if r["type"] == "gha": x = x.split("@")[0]; x = "/".join(x.split("/")[:2])
    return x.lower()
for lab, S in (("nonexistent", MISS), ("existing", OKC)):
    d = collections.defaultdict(set)
    for r in rows:
        if r["cls"] in S: d[(r["type"], name(r))].add(r["model"])
    m = [k for k, v in d.items() if len(v) >= 2]; print(f"{lab}: distinct names (own normalisation) {len(d)}, written by >= 2 models {len(m)}", m if len(m) < 8 else "")
raw = [L("tooling_v2/raw/" + os.path.basename(f)) for f in glob.glob(E + "tooling_v2/raw/*.json")]; tfl = [json.load(open(f, encoding="utf-8")) for f in glob.glob(E + "tooling_v2/raw_tflint/*.json")]
print("\ntooling raw files", len(raw), "tflint", len(tfl), "| keys", sorted(raw[0]))
print("sample", sorted(collections.Counter((x["type"], "flagged" if x["flagged"] else "clean") for x in raw).items()))
print("non-zero exit", sorted(collections.Counter((x["type"], "flagged" if x["flagged"] else "clean") for x in raw if x["rc"] != 0).items())); print("tflint non-zero exit", sorted(collections.Counter("flagged" if x["flagged"] else "clean" for x in tfl if x["rc"] != 0).items()))
print("actionlint 'too old' warnings", sum(len(re.findall(r"is too old to run on GitHub Actions", x["output"])) for x in raw if x["type"] == "gha"))
s = L("tooling_v2/scored.json"); go = [r for r in s["references"] if r["type"] == "go"]; rep = [r for r in go if r["reported"]]; print("go references", len(go), "reported", len(rep), collections.Counter(str(r.get("wording")) for r in rep), "| keys", sorted(go[0]))
# files with at least one flagged reference, per type (availability before the caps)
f = collections.defaultdict(set)
for r in rows:
    if r["cls"] in MISS | {"TAG_MISSING", "REF_MISSING"}: f[r["type"]].add((r["model"], r["pi"], r["seed"]))
print("replies with a missing reference (before splitting into files and dropping compose files):", {k: len(v) for k, v in f.items()})
for p in ("generate_full.py", "tooling_arm_v2.py"):
    t = open(E + p, encoding="utf-8").read(); print("\n", p, re.findall(r"[^\n]*(?:num_predict|maxOutputTokens|temperature|top_p|topP|CAP|cap)[^\n]*", t)[:10])
for p in ("tooling_v2.log", "v1_before_extraction_fix/tooling_results.md", "tooling_results.md"):
    if os.path.exists(E + p): print("\n###", p, "\n", open(E + p, encoding="utf-8", errors="replace").read()[:1500])
