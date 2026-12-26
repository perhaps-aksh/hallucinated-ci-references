"""Exploratory (post hoc): did a now-missing name exist before? Looks each distinct NAME_MISSING/OWNER_MISSING root up in the Internet Archive CDX index.
A capture with HTTP 200 of the item's own page is taken as evidence that it once existed; no capture is NOT evidence that it never existed.
github.com pages return 404 for missing repositories, so a 200 capture is strong evidence. hub.docker.com and registry.terraform.io are
script-driven sites that can answer 200 for anything, so for those the API or the GitHub source repository is used where possible and the page capture is reported as weak evidence.
Read-only GET requests. Output: archive_check.json
"""
import json, os, sys, time, requests, collections
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
rows = json.load(open(D + "/classified_v2.json", encoding="utf-8"))
OUT = D + "/archive_check.json"; done = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
def cdx(url):
    for a in range(6):
        try:
            r = requests.get("https://web.archive.org/cdx/search/cdx", params={"url": url, "output": "json", "filter": "statuscode:200", "fl": "timestamp,statuscode,original", "limit": 3}, timeout=90, headers={"User-Agent": "research-readonly-check"})
            if r.status_code == 200: return (json.loads(r.text) if r.text.strip() else [])[1:]
            if r.status_code in (403, 404): return []
        except Exception: pass
        time.sleep(15 * (a + 1))
    return None
def urls(t, kind, root):
    if t == "docker": return [("strong", f"hub.docker.com/v2/repositories/{root}/"), ("weak", f"hub.docker.com/r/{root}"), ("weak", f"hub.docker.com/r/{root}/")]
    if t == "gha": return [("strong", f"github.com/{root}")]
    if t == "go": return [("strong", root if root.startswith("github.com") else f"pkg.go.dev/{root}")]
    p = root.split("/")
    if kind == "provider": return [("strong", f"github.com/{p[0]}/terraform-provider-{p[1]}"), ("weak", f"registry.terraform.io/providers/{root}"), ("weak", f"registry.terraform.io/providers/{root}/latest")]
    return [("strong", f"github.com/{p[0]}/terraform-{p[2]}-{p[1]}"), ("weak", f"registry.terraform.io/modules/{root}"), ("weak", f"registry.terraform.io/modules/{root}/{p[2]}/latest")]
roots = {}
for r in rows:
    if r["cls"] in ("NAME_MISSING", "OWNER_MISSING"): roots.setdefault((r["type"], r["kind"] if r["type"] == "terraform" else "", r["root"]), r["cls"])
print("distinct roots", len(roots), flush=True)
for i, ((t, kind, root), cls) in enumerate(roots.items()):
    k = f"{t}|{kind}|{root}"
    if k in done and None not in [x[2] for x in done[k]["hits"]]: continue
    hits = []
    for strength, u in urls(t, kind, root):
        h = cdx(u); hits.append([strength, u, h]); time.sleep(1.5)
        if h: break
    done[k] = {"cls": cls, "hits": hits}
    if i % 10 == 0: json.dump(done, open(OUT, "w", encoding="utf-8"), indent=1); print(i, "of", len(roots), flush=True)
json.dump(done, open(OUT, "w", encoding="utf-8"), indent=1)
def verdict(v):
    for s, u, h in v["hits"]:
        if h: return s
    return "error" if any(h is None for _, _, h in v["hits"]) else "none"
print(collections.Counter((k.split("|")[0], v["cls"], verdict(v)) for k, v in done.items()))
for k, v in done.items():
    if verdict(v) != "none": print("  ", k, v["cls"], verdict(v), [(u, h[0][0]) for s, u, h in v["hits"] if h])
