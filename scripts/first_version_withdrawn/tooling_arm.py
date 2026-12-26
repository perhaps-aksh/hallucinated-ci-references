"""Paper 2 tooling arm (amendment v1.1 section A6). Run after check_full.py.
For a seeded sample of generations with >=1 missing reference and a matched clean sample, run the real tools and record, per missing reference,
(a) whether any finding sits on the reference's line and (b) whether the tool reports the reference as nonexistent/unresolvable.
Tools: actionlint (gha), hadolint (docker), `go mod tidy` (go), `terraform init -backend=false` (terraform). Network is used by go and terraform only (read-only downloads).
"""
import json, os, re, random, subprocess, tempfile, collections, shutil, sys
D = os.path.dirname(os.path.abspath(__file__)); T = D + "/tools"
ACT = T + "/actionlint/actionlint.exe"; HAD = T + "/hadolint.exe"; TF = T + "/terraform/terraform.exe"; GO = T + "/go/bin/go.exe"
CLS = os.environ.get("CLS", D + "/classified_full.json"); GEN = os.environ.get("GEN", D + "/generations_full.jsonl"); OUTP = os.environ.get("OUTP", D)
rows = json.load(open(CLS))
gens = {(g["model"], g["type"], g["pi"], g["seed"]): g for g in map(json.loads, open(GEN, encoding="utf-8"))}
N_FLAG = {"docker": 60, "gha": 60, "go": 40, "terraform": 40}; N_CLEAN = {"docker": 40, "gha": 40, "go": 20, "terraform": 20}
if os.environ.get("SMOKE"): N_FLAG = {k: 2 for k in N_FLAG}; N_CLEAN = {k: 1 for k in N_CLEAN}
MISS = {"OWNER_MISSING": "owner", "NAME_MISSING": "name", "TAG_MISSING": "version", "REF_MISSING": "version"}
NONEX = re.compile(r"(?i)not found|does not exist|no such|unable to (find|resolve|locate)|cannot find|could not (find|resolve|query)|failed to (query|resolve)|404|unknown revision|no matching|does not have a provider|failed to query available|could not retrieve the list|no available releases|module not found|reading module")
LANG = {"go": ("go", "golang"), "docker": ("dockerfile", "docker"), "gha": ("yaml", "yml"), "terraform": ("hcl", "terraform", "tf")}
SHELL = ("sh", "bash", "shell", "console", "zsh", "cmd", "powershell", "text", "txt", "json", "mod")
NLC = chr(92) + "n"
def code_of(t, typ="go"):
    bl = re.findall(r"```([a-zA-Z0-9_+-]*)" + NLC + r"(.*?)```", t, re.S)
    if not bl: return t
    pref = [c for tag, c in bl if tag.lower() in LANG[typ]]
    if pref: return chr(10).join(pref)
    rest = [c for tag, c in bl if tag.lower() not in SHELL]
    return chr(10).join(rest) if rest else chr(10).join(c for _, c in bl)
by_gen = collections.defaultdict(list)
for r in rows: by_gen[(r["model"], r["type"], r["pi"], r["seed"])].append(r)
rng = random.Random(42); sample = []
for typ in N_FLAG:
    keys = sorted(k for k in by_gen if k[1] == typ)
    flagged = [k for k in keys if any(r["cls"] in MISS for r in by_gen[k])]
    clean = [k for k in keys if k not in flagged and any(r["cls"] == "OK" for r in by_gen[k])]
    rng.shuffle(flagged); rng.shuffle(clean)
    sample += [(k, True) for k in flagged[:N_FLAG[typ]]] + [(k, False) for k in clean[:N_CLEAN[typ]]]
if os.environ.get("ONLY"): sample = [s for s in sample if s[0][1] == os.environ["ONLY"]]
print("sample", len(sample), flush=True)
def run(cmd, cwd, timeout=300, env=None):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired: return -9, "TIMEOUT"
out = []
envtf = dict(os.environ, TF_PLUGIN_CACHE_DIR=D + "/tfcache", TF_IN_AUTOMATION="1"); os.makedirs(D + "/tfcache", exist_ok=True)
envgo = dict(os.environ, GOMODCACHE=D + "/gomod", GOFLAGS="-mod=mod", GOTOOLCHAIN="local", GOPATH=D + "/gopath", GOPROXY="https://proxy.golang.org,direct")
for (k, isflag) in sample:
    model, typ, pi, seed = k; text = code_of(gens[k]["text"], typ); refs = [r for r in by_gen[k]]
    wd = tempfile.mkdtemp(prefix="b3tool_")
    try:
        if typ == "gha":
            os.makedirs(wd + "/.github/workflows"); open(wd + "/.github/workflows/x.yml", "w", encoding="utf-8").write(text)
            rc, o = run([ACT, "-oneline", ".github/workflows/x.yml"], wd, 60)
        elif typ == "docker":
            if not re.search(r"(?im)^\s*FROM\s", text): continue
            open(wd + "/Dockerfile", "w", encoding="utf-8").write(text); rc, o = run([HAD, "Dockerfile"], wd, 60)
        elif typ == "go":
            open(wd + "/main.go", "w", encoding="utf-8").write(text)
            run([GO, "mod", "init", "b3x"], wd, 30, envgo); rc, o = run([GO, "mod", "tidy"], wd, 240, envgo)
        else:
            open(wd + "/main.tf", "w", encoding="utf-8").write(text); rc, o = run([TF, "init", "-backend=false", "-input=false", "-no-color"], wd, 420, envtf)
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    lines = o.splitlines()
    for r in refs:
        if r["cls"] not in MISS and isflag: continue
        ref = r["ref"]; key = ref.split("@")[0].split(":")[0] if typ != "terraform" else ref
        mention = [l for l in lines if key in l]
        out.append({"model": model, "type": typ, "pi": pi, "seed": seed, "flagged_gen": isflag, "ref": ref, "cls": r["cls"], "kind": MISS.get(r["cls"], "ok"),
                    "tool_rc": rc, "mention": bool(mention), "identifies_nonexistent": any(NONEX.search(l) for l in mention), "n_findings": len(lines), "snippet": (mention[0][:200] if mention else "")})
    out.append({"model": model, "type": typ, "pi": pi, "seed": seed, "flagged_gen": isflag, "ref": None, "cls": "GEN", "tool_rc": rc, "n_findings": len(lines), "any_nonex_message": any(NONEX.search(l) for l in lines)})
    if len(out) % 20 == 0: json.dump(out, open(OUTP + "/tooling_raw.json", "w"), indent=1)
json.dump(out, open(OUTP + "/tooling_raw.json", "w"), indent=1)
L = ["# Tooling arm results (generated; not interpreted)\n", "Per missing reference: 'mention' = tool output names the reference; 'identifies nonexistent' = that line says not found/unresolvable.\n", "| registry | tool | kind | n refs | tool mentions ref | tool says nonexistent/unresolvable |", "|---|---|---|---|---|---|"]
TOOL = {"gha": "actionlint", "docker": "hadolint", "go": "go mod tidy", "terraform": "terraform init"}
for typ in N_FLAG:
    for kind in ("owner", "name", "version"):
        s = [o for o in out if o["type"] == typ and o.get("kind") == kind and o["flagged_gen"]]
        if s: L.append(f"| {typ} | {TOOL[typ]} | {kind} missing | {len(s)} | {sum(o['mention'] for o in s)} | {sum(o['identifies_nonexistent'] for o in s)} |")
L += ["\n## False-alarm check on clean generations (tool exit code non-zero)\n", "| registry | tool | clean gens | non-zero exit | any not-found message |", "|---|---|---|---|---|"]
for typ in N_FLAG:
    s = [o for o in out if o["type"] == typ and o["cls"] == "GEN" and not o["flagged_gen"]]
    if s: L.append(f"| {typ} | {TOOL[typ]} | {len(s)} | {sum(o['tool_rc'] != 0 for o in s)} | {sum(o['any_nonex_message'] for o in s)} |")
open(OUTP + "/tooling_results.md", "w", encoding="utf-8").write("\n".join(L)); print("\n".join(L))
