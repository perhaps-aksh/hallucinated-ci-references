"""Scores the saved raw outputs of tooling_arm_v2.py. No tool is run here, so the rules below can be read, changed and re-applied.

A missing reference counts as REPORTED when the tool prints an error about that very reference:
  go mod tidy     an error entry (tab, import path, colon, message) whose import path is the reference
  terraform init  a 'Module not found' block naming the module label whose source is the reference, or a 'Failed to query available provider packages' block naming the provider
  hadolint, actionlint, tflint   a finding line that contains the reference (image or action name, module or provider source) together with a not-found message
Progress lines such as 'go: finding module for package X' never count.
"""
import json, os, re, sys, glob, collections
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); sys.path.insert(0, D)
from check_full_v2 import tf_modules, depth0, block_from
X = [dict(json.load(open(f, encoding="utf-8")), tool=os.path.basename(f).split("_")[0]) for f in sorted(glob.glob(D + "/tooling_v2/raw/*.json"))]
X += [dict(json.load(open(f, encoding="utf-8")), tool="tflint") for f in sorted(glob.glob(D + "/tooling_v2/raw_tflint/*.json"))]
final = {(r["model"], r["type"], r["pi"], r["seed"], r["ref"], r["kind"]): r["cls"] for r in json.load(open(D + "/classified_v2.json", encoding="utf-8"))}
MISS = {"OWNER_MISSING": "owner", "NAME_MISSING": "name", "TAG_MISSING": "tag or ref", "REF_MISSING": "tag or ref"}
TOOL = {"docker": "hadolint", "gha": "actionlint", "go": "go mod tidy", "terraform": "terraform init", "tflint": "tflint"}; ORDER = ("docker", "gha", "tflint", "go", "terraform")
REG = {"docker": "Docker", "gha": "GitHub Actions", "go": "Go", "terraform": "Terraform", "tflint": "Terraform"}
NONEX = re.compile(r"(?i)not found|does not exist|no such|cannot find|could not (find|resolve)|unable to (find|resolve)|unknown (image|action|tag|ref)")
def wilson(k, n, z=1.959964):
    if not n: return "n/a"
    p = k/n; d = 1+z*z/n; c = p+z*z/(2*n); h = z*((p*(1-p)/n+z*z/(4*n*n))**.5); return f"{100*max(0,(c-h)/d):.0f}-{100*min(1,(c+h)/d):.0f}%"
def go_errors(o):
    out = []; cur = None
    for l in o.split("\n"):
        m = re.match(r"^\t([^\s:]+): (.*)$", l)
        if m and "." in m.group(1).split("/")[0] and m.group(1) not in ("error", "fatal", "remote"): cur = [m.group(1), m.group(2)]; out.append(cur)
        elif l.startswith("go: "): cur = None
        elif cur is not None: cur[1] += "\n" + l
    return out
def tf_errors(o): return [(p.split("\n", 1)[0].strip(), " ".join(p.split("\n", 1)[1].split()) if "\n" in p else "") for p in re.split(r"(?m)^Error: ", o)[1:]]
def wording(t, m):
    if not m: return ""
    if t != "go": return "says not found"
    if re.search(r"cannot find module providing package", m): return "says it cannot find a module" + (" (git asks for a username)" if "could not read Username" in m else "")
    if "could not read Username" in m: return "only a failed git request for a username, plus the hint to check the import path"
    return "other: " + " ".join(m.split())[:120]
MODERR = ("Module not found", "Error accessing remote module registry"); PROVERR = ("Failed to query available provider packages",)
recs, files = [], []
for x in X:
    k = (x["model"], x["type"], x["pi"], x["seed"]); t = x["tool"]; o = x["output"]; txt = "\n".join(c for _, c in x["files"])
    miss = [dict(r, cls=final.get(k + (r["ref"], r["kind"]), r["cls"])) for r in x["refs"]]; miss = [r for r in miss if r["cls"] in MISS]
    rep = {}; extra = []; why = ""
    if t == "go":
        E = go_errors(o); paths = collections.defaultdict(str)
        for p, m in E: paths[p] += m
        for r in miss: rep[r["ref"]] = paths.get(r["ref"])
        mr = {r["ref"] for r in miss}; extra = [(p, "package not in an existing module" if "does not contain package" in m else "other") for p, m in paths.items() if p not in mr]
    elif t == "terraform":
        E = tf_errors(o); lab = tf_modules(txt); titles = [a for a, _ in E]
        for r in miss:
            m = None
            for ti, b in E:
                if r["kind"] == "module" and ti in MODERR and (any(f'Module "{l}"' in b for l, s in lab if s == r["ref"]) or r["ref"] in b): m = ti
                if r["kind"] == "provider" and ti in PROVERR and re.search(r"(?i)(^|[\s/])" + re.escape(r["ref"].replace("registry.terraform.io/", "")) + r"([\s:.,]|$)", b): m = ti
            rep[r["ref"]] = m
        extra = [(ti, b[:160]) for ti, b in E if ti in MODERR + PROVERR and not any(rep.values())]
        why = "; ".join(sorted(set(titles)))
    else:
        for r in miss:
            nm = r["ref"] if t == "tflint" else re.split(r"[@:]", re.sub(r"^docker\.io/", "", r["ref"]))[0]; ls = [l for l in o.split("\n") if nm.lower() in l.lower()]
            rep[r["ref"]] = next((l for l in ls if NONEX.search(l)), None); r["named"] = bool(ls); r["line"] = ls[0][:200] if ls else ""
        why = "could not parse the file" if (t == "docker" and re.search(r"unexpected .* expecting|unexpected end of input", o)) or (t == "gha" and "could not parse as YAML" in o) or (t == "tflint" and x["rc"] == 1) else ""
    for r in miss:
        m = rep.get(r["ref"]); recs.append({"model": k[0], "type": t, "pi": k[2], "seed": k[3], "ref": r["ref"], "kind": r["kind"], "level": MISS[r["cls"]], "reported": bool(m), "named": r.get("named", bool(m)), "line": r.get("line", ""),
            "wording": wording(t, m), "other_errors": why})
    files.append({"model": k[0], "type": t, "pi": k[2], "seed": k[3], "flagged": bool(miss), "sampled_as_flagged": x["flagged"], "rc": x["rc"], "n_missing": len(miss), "n_reported": sum(bool(v) for v in rep.values()), "extra": extra, "why": why, "seconds": x["seconds"], "out_head": o[:400]})
json.dump({"references": recs, "files": files}, open(D + "/tooling_v2/scored.json", "w", encoding="utf-8"), indent=1)
L = ["# Tooling arm v2 (scored from saved raw outputs by tooling_score_v2.py)\n", f"Files: {sum(f['type'] != 'tflint' for f in files)}; tool runs: {len(files)} (tflint was run on the same Terraform files as terraform init)\n", "## Missing references the tool could see, and whether it reported them\n", "| registry, tool | what is missing | references | reported | share | Wilson 95% CI |", "|---|---|---|---|---|---|"]
for t in ORDER:
    for lv in ("owner", "name", "tag or ref", None):
        s = [r for r in recs if r["type"] == t and lv in (None, r["level"])]
        if s: a = sum(r["reported"] for r in s); L.append(f"| {REG[t]}, {TOOL[t]} | {lv or 'all'} | {len(s)} | {a} | {100*a/len(s):.0f}% | {wilson(a, len(s))} |")
L += ["\n## File level\n", "| registry, tool | files with a missing reference | at least one reported | all reported | exit code 0 | file could not be parsed |", "|---|---|---|---|---|---|"]
for t in ORDER:
    s = [f for f in files if f["type"] == t and f["flagged"]]; a = sum(f["n_reported"] > 0 for f in s); b = sum(f["n_reported"] == f["n_missing"] for f in s)
    L.append(f"| {REG[t]}, {TOOL[t]} | {len(s)} | {a} ({wilson(a, len(s))}) | {b} | {sum(f['rc'] == 0 for f in s)} | {sum('could not parse' in f['why'] for f in s)} |")
L += ["\n## Files in which every reference exists\n", "| registry, tool | files | exit code not 0 | reference reported as missing | details |", "|---|---|---|---|---|"]
for t in ORDER:
    s = [f for f in files if f["type"] == t and not f["flagged"]]; e = [f for f in s if f["extra"]]
    L.append(f"| {REG[t]}, {TOOL[t]} | {len(s)} | {sum(f['rc'] != 0 for f in s)} | {len(e)} | {'; '.join(str(q) for f in e for q in f['extra'])[:600]} |")
g = [r for r in recs if r["type"] == "go" and r["reported"]]; L.append(f"\nWording of the Go reports: {dict(collections.Counter(r['wording'] for r in g))}")
ex = [e for f in files if f["type"] == "go" for e in f["extra"]]; L.append(f"\nGo: further imports reported although the repository exists: {dict(collections.Counter(k for _, k in ex))} in {sum(bool(f['extra']) for f in files if f['type'] == 'go')} files")
L.append("\nNot reported (Go, Terraform):"); L += [f"- {r['type']} {r['model']} task {r['pi']} seed {r['seed']}: {r['ref']} ({r['kind']}, {r['level']}) | other errors: {r['other_errors']}" for r in recs if not r["reported"] and r["type"] in ("go", "terraform")]
nm = [r for r in recs if r["type"] in ("docker", "gha") and r["named"]]; L.append(f"\nhadolint/actionlint lines that contain the name of a missing reference for another reason: {len(nm)}"); L += [f"- {r['ref']}: {r['line']}" for r in nm]
open(D + "/tooling_v2/results.md", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
