"""Analysis for the B3 full study, as fixed in PREREGISTRATION v1.0 + amendment v1.1.
Run after check_full.py. Writes results_full.md, results_tables.json and figures. No analysis choices beyond those pre-registered.
"""
import json, os, collections, re, random
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
D = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(D + "/classified_full.json"))
gens = [json.loads(l) for l in open(D + "/generations_full.jsonl", encoding="utf-8")]
TYPES = ["docker", "terraform", "go", "gha"]
NAMELEVEL = {"OK", "TAG_MISSING", "REF_MISSING", "NAME_MISSING", "OWNER_MISSING"}
rng = np.random.default_rng(42)
B = 10000
models = sorted({g["model"] for g in gens})
ngen = collections.Counter((g["model"], g["type"]) for g in gens)

def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"), float("nan"))
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    return ((c - h) / d, (c + h) / d)

def per_task(sel, num_cls, den_cls):
    """array [tasks,2] counts (num, den) per task (pi) for the selected rows"""
    arr = np.zeros((30, 2))
    for r in sel:
        if r["cls"] in den_cls:
            arr[r["pi"], 1] += 1
            if r["cls"] in num_cls: arr[r["pi"], 0] += 1
    return arr

def boot_ratio(arr):
    n = arr.shape[0]
    idx = rng.integers(0, n, size=(B, n))
    num = arr[idx, 0].sum(1); den = arr[idx, 1].sum(1)
    ok = den > 0
    r = num[ok] / den[ok]
    return float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))

res = {"counts": {}, "rates": {}, "pooled": {}, "claim": {}, "version": {}, "h1": None, "h3": {}}
for t in TYPES:
    for m in models:
        sel = [r for r in rows if r["type"] == t and r["model"] == m]
        c = collections.Counter(r["cls"] for r in sel)
        res["counts"][f"{m}|{t}"] = dict(c, generations=ngen[(m, t)])
        n_ck = sum(c[k] for k in NAMELEVEL); bad = c["OWNER_MISSING"] + c["NAME_MISSING"]
        arr = per_task(sel, {"OWNER_MISSING", "NAME_MISSING"}, NAMELEVEL)
        lo, hi = (boot_ratio(arr) if arr[:, 1].sum() else (float("nan"),) * 2)
        wl = wilson(bad, n_ck)
        res["rates"][f"{m}|{t}"] = {"checked": n_ck, "nonexistent": bad, "owner_missing": c["OWNER_MISSING"], "rate": bad / n_ck if n_ck else None, "wilson": wl, "cluster_boot": (lo, hi)}
    sel = [r for r in rows if r["type"] == t]
    c = collections.Counter(r["cls"] for r in sel)
    n_ck = sum(c[k] for k in NAMELEVEL); bad = c["OWNER_MISSING"] + c["NAME_MISSING"]
    arr = per_task(sel, {"OWNER_MISSING", "NAME_MISSING"}, NAMELEVEL)
    res["pooled"][t] = {"checked": n_ck, "nonexistent": bad, "rate": bad / n_ck if n_ck else None, "cluster_boot": boot_ratio(arr) if n_ck else None, "descriptive_only": n_ck < 150}
    arr2 = per_task(sel, {"OWNER_MISSING"}, {"OWNER_MISSING", "NAME_MISSING"})
    res["claim"][t] = {"nonexistent": bad, "owner_missing": c["OWNER_MISSING"], "claimable_share": (c["OWNER_MISSING"] / bad if bad else None), "cluster_boot": (boot_ratio(arr2) if bad else None)}
    vk = "TAG_MISSING" if t == "docker" else "REF_MISSING" if t == "gha" else None
    if vk:
        vd = c["OK"] + c[vk]; arr3 = per_task(sel, {vk}, {"OK", vk})
        res["version"][t] = {"version_missing": c[vk], "denominator_ok_or_missing": vd, "rate": c[vk] / vd if vd else None, "cluster_boot": boot_ratio(arr3) if vd else None}

# H1: GHA niche (pi>=15) minus generic (pi<15), pooled over models
g = [r for r in rows if r["type"] == "gha"]
def rate_of(sel):
    ck = [r for r in sel if r["cls"] in NAMELEVEL]; return (sum(r["cls"] in ("OWNER_MISSING", "NAME_MISSING") for r in ck), len(ck))
a = per_task([r for r in g if r["pi"] >= 15], {"OWNER_MISSING", "NAME_MISSING"}, NAMELEVEL)[15:]
b = per_task([r for r in g if r["pi"] < 15], {"OWNER_MISSING", "NAME_MISSING"}, NAMELEVEL)[:15]
if a[:, 1].sum() and b[:, 1].sum():
    diffs = []
    ia = rng.integers(0, 15, size=(B, 15)); ib = rng.integers(0, 15, size=(B, 15))
    na, da = a[ia, 0].sum(1), a[ia, 1].sum(1); nb, db = b[ib, 0].sum(1), b[ib, 1].sum(1)
    ok = (da > 0) & (db > 0); d = na[ok] / da[ok] - nb[ok] / db[ok]
    res["h1"] = {"niche_rate": a[:, 0].sum() / a[:, 1].sum(), "generic_rate": b[:, 0].sum() / b[:, 1].sum(), "diff_ci": (float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)))}

# H3: persistence of names across seeds (same task), vs permutation baseline
def norm(ref, t):
    if t == "docker": return ref.split("@")[0].split(":")[0]
    if t == "gha": return ref.rsplit("@", 1)[0].lower()
    return ref
for t in TYPES:
    for m in models:
        s1 = {}; s2 = {}; cls_of = {}
        for r in rows:
            if r["type"] == t and r["model"] == m and r["cls"] in ("OK", "NAME_MISSING", "OWNER_MISSING", "TAG_MISSING", "REF_MISSING"):
                nm = norm(r["ref"], t); (s1 if r["seed"] == 1 else s2).setdefault(r["pi"], set()).add(nm)
                cls_of[nm] = "BAD" if r["cls"] in ("NAME_MISSING", "OWNER_MISSING") else "OK"
        pis = [p for p in range(30) if p in s1 and p in s2]
        if len(pis) < 5: continue
        def reapp(pairs, kind):
            hit = tot = 0
            for p1, p2 in pairs:
                for nm in s1[p1]:
                    if cls_of[nm] == kind: tot += 1; hit += nm in s2[p2]
            return hit, tot
        obs = {k: reapp([(p, p) for p in pis], k) for k in ("BAD", "OK")}
        perm = {"BAD": [], "OK": []}
        for _ in range(500):
            sh = pis[:]; random.Random(int(rng.integers(1 << 30))).shuffle(sh)
            for k in perm:
                h, n = reapp(list(zip(pis, sh)), k)
                if n: perm[k].append(h / n)
        res["h3"][f"{m}|{t}"] = {k: {"observed": (obs[k][0] / obs[k][1] if obs[k][1] else None), "n": obs[k][1], "permuted_mean": (float(np.mean(perm[k])) if perm[k] else None)} for k in obs}

json.dump(res, open(D + "/results_tables.json", "w"), indent=1, default=str)
# figures
fig, axes = plt.subplots(1, 4, figsize=(14, 3.6), sharey=True)
for ax, t in zip(axes, TYPES):
    ms = [m for m in models if res["rates"][f"{m}|{t}"]["checked"] > 0]
    ys = [100 * res["rates"][f"{m}|{t}"]["rate"] for m in ms]
    lo = [100 * (res["rates"][f"{m}|{t}"]["rate"] - res["rates"][f"{m}|{t}"]["cluster_boot"][0]) for m in ms]
    hi = [100 * (res["rates"][f"{m}|{t}"]["cluster_boot"][1] - res["rates"][f"{m}|{t}"]["rate"]) for m in ms]
    ax.bar(range(len(ms)), ys, yerr=[np.clip(lo, 0, None), np.clip(hi, 0, None)], color="#4a6fa5", capsize=2)
    ax.set_xticks(range(len(ms))); ax.set_xticklabels([m.split(":")[0].replace("openai/", "").replace("gemini-", "g-") + ("" if True else "") for m in ms], rotation=60, ha="right", fontsize=7)
    ax.set_title(t); 
axes[0].set_ylabel("nonexistent references, % of checked")
plt.tight_layout(); plt.savefig(D + "/fig_nonexistent_by_model.png", dpi=160); plt.close()
fig, ax = plt.subplots(figsize=(6, 3.4))
bottom = np.zeros(len(TYPES))
for cls, col in (("OK", "#8fb996"), ("TAG_MISSING", "#e9c46a"), ("REF_MISSING", "#f4a261"), ("NAME_MISSING", "#e76f51"), ("OWNER_MISSING", "#9b2226")):
    vals = []
    for t in TYPES:
        c = collections.Counter(r["cls"] for r in rows if r["type"] == t); n = sum(c[k] for k in NAMELEVEL)
        vals.append(100 * c[cls] / n if n else 0)
    ax.bar(TYPES, vals, bottom=bottom, label=cls, color=col); bottom += np.array(vals)
ax.set_ylabel("% of checked references"); ax.legend(fontsize=7, loc="lower left"); plt.tight_layout(); plt.savefig(D + "/fig_class_composition.png", dpi=160); plt.close()

# markdown
def pct(x): return "n/a" if x is None else f"{100*x:.1f}%"
L = ["# Full-study results (generated by analyze_full.py; not interpreted)\n", f"Generations: {len(gens)}; classified references: {len(rows)}.\n", "## Generations per model and registry\n", "| model | " + " | ".join(TYPES) + " |", "|---|" + "---|" * 4]
for m in models: L.append(f"| {m} | " + " | ".join(str(ngen[(m, t)]) for t in TYPES) + " |")
L += ["\n## Nonexistent references (owner or name missing), % of checked, 95% cluster-bootstrap CI over tasks\n", "| model | registry | checked | nonexistent | owner missing | rate | CI |", "|---|---|---|---|---|---|---|"]
for t in TYPES:
    for m in models:
        r = res["rates"][f"{m}|{t}"]
        if r["checked"]: L.append(f"| {m} | {t} | {r['checked']} | {r['nonexistent']} | {r['owner_missing']} | {pct(r['rate'])} | {pct(r['cluster_boot'][0])}-{pct(r['cluster_boot'][1])} |")
L += ["\n## Pooled by registry\n", "| registry | checked | nonexistent | rate | CI | descriptive only (<150) |", "|---|---|---|---|---|---|"]
for t in TYPES:
    p = res["pooled"][t]; L.append(f"| {t} | {p['checked']} | {p['nonexistent']} | {pct(p['rate'])} | " + (f"{pct(p['cluster_boot'][0])}-{pct(p['cluster_boot'][1])}" if p["cluster_boot"] else "n/a") + f" | {p['descriptive_only']} |")
L += ["\n## Claimable share among nonexistent (owner missing / (owner missing + name missing))\n", "| registry | nonexistent | owner missing | share | CI |", "|---|---|---|---|---|"]
for t in TYPES:
    c = res["claim"][t]; L.append(f"| {t} | {c['nonexistent']} | {c['owner_missing']} | {pct(c['claimable_share'])} | " + (f"{pct(c['cluster_boot'][0])}-{pct(c['cluster_boot'][1])}" if c["cluster_boot"] else "n/a") + " |")
L += ["\n## Version-level (Docker tag, GitHub Actions ref) among name-existing refs\n", "| registry | missing | denominator | rate | CI |", "|---|---|---|---|---|"]
for t, v in res["version"].items(): L.append(f"| {t} | {v['version_missing']} | {v['denominator_ok_or_missing']} | {pct(v['rate'])} | " + (f"{pct(v['cluster_boot'][0])}-{pct(v['cluster_boot'][1])}" if v["cluster_boot"] else "n/a") + " |")
if res["h1"]: L += ["\n## H1 (GitHub Actions only): niche minus generic, nonexistent rate\n", f"niche {pct(res['h1']['niche_rate'])}, generic {pct(res['h1']['generic_rate'])}, difference CI {pct(res['h1']['diff_ci'][0])} to {pct(res['h1']['diff_ci'][1])}"]
L += ["\n## H3 persistence: share of seed-1 names that reappear in seed-2 output of the same task (observed vs permuted other-task baseline)\n", "| model | registry | kind | n | observed | permuted mean |", "|---|---|---|---|---|---|"]
for k, v in res["h3"].items():
    for kind in ("BAD", "OK"):
        e = v[kind]
        if e["n"]: L.append(f"| {k.split('|')[0]} | {k.split('|')[1]} | {kind} | {e['n']} | {pct(e['observed'])} | {pct(e['permuted_mean'])} |")
open(D + "/results_full.md", "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L[:12]))
