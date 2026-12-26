"""EXPLORATORY: Terraform files can use a provider without declaring its source; Terraform then assumes hashicorp/<prefix>.
The protocol only extracts declared sources, so this counts what that rule leaves out. Read-only GETs (shared cache)."""
import json, os, re, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); sys.path.insert(0, D)
import check_full_v2 as c
n = collections.Counter(); bad = collections.Counter(); files = collections.defaultdict(set); tot = collections.Counter()
for l in open(D + "/generations_full.jsonl", encoding="utf-8"):
    g = json.loads(l)
    if g["type"] != "terraform": continue
    t = g["text"]; declared = set()
    for m in re.finditer(r"required_providers\s*\{", t): declared |= set(re.findall(r"(?m)^\s*([A-Za-z0-9_-]+)\s*=\s*[\{\"]", c.block_from(t, m.end() - 1)))
    used = {x.split("_")[0] for x in re.findall(r'(?m)^\s*(?:resource|data)\s+"([a-z0-9_-]+)"', t)} | set(re.findall(r'(?m)^\s*provider\s+"([a-z0-9_-]+)"', t))
    for p in used - declared - {"terraform"}:
        s = c.http(f"https://registry.terraform.io/v1/providers/hashicorp/{p}"); n[(g["model"], s)] += 1; tot[s] += 1
        if s != 200: bad[p] += 1; files[g["model"]].add((g["pi"], g["seed"]))
c.save(); print("implied provider uses by status", dict(tot)); print("by model", dict(n)); print("missing implied providers", bad.most_common(30)); print("files affected", {m: len(v) for m, v in files.items()}, "of 239 Terraform replies:", sum(len(v) for v in files.values()))
json.dump({"status": {str(k): v for k, v in tot.items()}, "missing": dict(bad), "files": {m: len(v) for m, v in files.items()}}, open(D + "/audit/implied_providers.json", "w"), indent=1)
