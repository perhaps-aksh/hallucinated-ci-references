"""Paper 2 tooling arm, version 2 (see 'Deviation log: tooling arm rebuilt' in PREREGISTRATION_AMENDMENT_v1.1.md).
Same tools, caps and seed as version 1. Differences:
 - every input file and the complete tool output are saved under tooling_v2/raw/, and scoring is done afterwards by tooling_score_v2.py
 - each code block of a reply becomes its own file (version 1 pasted all blocks into one file, which breaks Go and YAML)
 - Dockerfiles only for hadolint; compose files are not given to it and their references are not scored
 - a clean file is one in which every extracted reference is OK
 - git may not prompt for credentials
 - positive and negative controls are run first
usage: python tooling_arm_v2.py [only_type]
"""
import json, os, re, random, subprocess, tempfile, collections, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); T = D + "/tools"; O = D + "/tooling_v2"; os.makedirs(O + "/raw", exist_ok=True)
ACT = T + "/actionlint/actionlint.exe"; HAD = T + "/hadolint.exe"; TF = T + "/terraform/terraform.exe"; GO = T + "/go/bin/go.exe"
rows = json.load(open(D + "/classified_v2.json", encoding="utf-8"))
gens = {(g["model"], g["type"], g["pi"], g["seed"]): g["text"] for g in map(json.loads, open(D + "/generations_full.jsonl", encoding="utf-8"))}
N_FLAG = {"docker": 60, "gha": 60, "go": 40, "terraform": 40}; N_CLEAN = {"docker": 40, "gha": 40, "go": 20, "terraform": 20}
MISS = {"OWNER_MISSING", "NAME_MISSING", "TAG_MISSING", "REF_MISSING"}
LANG = {"go": ("go", "golang"), "docker": ("dockerfile", "docker"), "gha": ("yaml", "yml"), "terraform": ("hcl", "terraform", "tf")}
SHELL = ("sh", "bash", "shell", "console", "zsh", "cmd", "powershell", "text", "txt", "json", "mod", "sql", "graphql", "ini", "nginx", "python")
def files_for(typ, t):
    bl = re.findall(r"```([a-zA-Z0-9_+-]*)[^\n]*\n(.*?)(?:```|\Z)", t, re.S)
    if not bl: bl = [("", t)]
    if typ == "docker": use = [c for tag, c in bl if re.search(r"(?im)^\s*FROM\s+\S", c) and not re.search(r"(?m)^\s*services:", c)]
    else:
        use = [c for tag, c in bl if tag.lower() in LANG[typ]] or [c for tag, c in bl if tag.lower() not in SHELL]
        if typ == "go": use = [c for c in use if re.search(r"(?m)^\s*package\s+\w+", c)] or use
    one = len(use) == 1
    name = {"docker": lambda i: "Dockerfile" if one else f"Dockerfile.{i}", "gha": lambda i: f".github/workflows/w{i}.yml",
            "go": lambda i: "main.go" if one else f"p{i}/file.go", "terraform": lambda i: f"f{i}.tf"}[typ]
    return [(name(i), c) for i, c in enumerate(use, 1)]
ENV = dict(os.environ, TF_PLUGIN_CACHE_DIR=D + "/tfcache", TF_IN_AUTOMATION="1", CHECKPOINT_DISABLE="1", GOMODCACHE=D + "/gomod", GOFLAGS="-mod=mod", GOTOOLCHAIN="local", GOPATH=D + "/gopath",
           GOPROXY="https://proxy.golang.org,direct", GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="credential.helper", GIT_CONFIG_VALUE_0="")
os.makedirs(D + "/tfcache", exist_ok=True)
def sh(cmd, cwd, timeout):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=ENV); rc, o = p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as e: rc, o = -9, "TIMEOUT\n" + ((e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or ""))
    return rc, o, round(time.time() - t0, 1)
def run_tool(typ, files):
    wd = tempfile.mkdtemp(prefix="b3t2_").replace("\\", "/")
    try:
        for fn, c in files:
            os.makedirs(os.path.dirname(f"{wd}/{fn}"), exist_ok=True); open(f"{wd}/{fn}", "w", encoding="utf-8", newline="\n").write(c)
        if typ == "gha": return sh([ACT, "-oneline"] + [fn for fn, _ in files], wd, 60)
        if typ == "docker": return sh([HAD] + [fn for fn, _ in files], wd, 60)
        if typ == "go":
            sh([GO, "mod", "init", "b3x"], wd, 60); return sh([GO, "mod", "tidy"], wd, 600)
        return sh([TF, "init", "-backend=false", "-input=false", "-no-color"], wd, 900)
    finally: shutil.rmtree(wd, ignore_errors=True)

Z = "zz-nonexistent-owner-b3-control"
wf = "name: x\non: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: %s\n"; gosrc = 'package main\n\nimport _ "%s"\n\nfunc main() {}\n'
CONTROLS = {
 "docker_owner_missing": ("docker", "Dockerfile", f"FROM {Z}/thing:1.0\nRUN echo hi\n"), "docker_tag_missing": ("docker", "Dockerfile", "FROM alpine:99.99-b3\nRUN echo hi\n"), "docker_clean": ("docker", "Dockerfile", 'FROM alpine:3.20\nCMD ["true"]\n'),
 "docker_tool_works": ("docker", "Dockerfile", "FROM alpine\nRUN cd /tmp\n"),
 "gha_owner_missing": ("gha", ".github/workflows/x.yml", wf % f"{Z}/thing@v1"), "gha_ref_missing": ("gha", ".github/workflows/x.yml", wf % "actions/checkout@v9999"), "gha_clean": ("gha", ".github/workflows/x.yml", wf % "actions/checkout@v4"),
 "gha_tool_works": ("gha", ".github/workflows/x.yml", wf % "checkout"),
 "go_owner_missing": ("go", "main.go", gosrc % f"github.com/{Z}/thing"), "go_repo_missing": ("go", "main.go", gosrc % "github.com/uber/zz-nonexistent-b3"), "go_clean": ("go", "main.go", gosrc % "github.com/google/uuid"),
 "tf_owner_missing": ("terraform", "main.tf", f'module "web" {{\n  source = "{Z}/vpc/aws"\n}}\n'), "tf_module_missing": ("terraform", "main.tf", 'module "web" {\n  source = "terraform-aws-modules/nonexistent-b3-control/aws"\n}\n'),
 "tf_provider_missing": ("terraform", "main.tf", 'terraform {\n  required_providers {\n    x = {\n      source = "hashicorp/nonexistentb3control"\n    }\n  }\n}\n'),
 "tf_two_modules_missing": ("terraform", "main.tf", f'module "one" {{\n  source = "{Z}/a/aws"\n}}\nmodule "two" {{\n  source = "{Z}/b/aws"\n}}\n'),
 "tf_module_and_provider_missing": ("terraform", "main.tf", f'terraform {{\n  required_providers {{\n    x = {{\n      source = "hashicorp/nonexistentb3control"\n    }}\n  }}\n}}\nmodule "one" {{\n  source = "{Z}/a/aws"\n}}\n'),
 "tf_clean": ("terraform", "main.tf", 'terraform {\n  required_providers {\n    random = {\n      source = "hashicorp/random"\n    }\n  }\n}\n'),
 "go_two_missing": ("go", "main.go", f'package main\n\nimport (\n\t_ "github.com/{Z}/a"\n\t_ "github.com/{Z}/b"\n)\n\nfunc main() {{}}\n'),
}
if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    ctl = {}
    for n, (typ, fn, c) in CONTROLS.items(): rc, o, s = run_tool(typ, [(fn, c)]); ctl[n] = {"type": typ, "input": c, "rc": rc, "output": o, "seconds": s}
    json.dump(ctl, open(O + "/controls.json", "w", encoding="utf-8"), indent=1); print("controls done", {n: v["rc"] for n, v in ctl.items()}, flush=True)
    by = collections.defaultdict(list)
    for r in rows:
        if r["type"] == "docker" and r["kind"] != "from": continue
        by[(r["model"], r["type"], r["pi"], r["seed"])].append(r)
    rng = random.Random(42); sample = []
    for typ in ("docker", "gha", "go", "terraform"):
        keys = sorted(k for k in by if k[1] == typ and files_for(typ, gens[k]))
        flagged = [k for k in keys if any(r["cls"] in MISS for r in by[k])]; clean = [k for k in keys if all(r["cls"] == "OK" for r in by[k])]
        print(typ, "eligible flagged", len(flagged), "clean", len(clean), flush=True)
        rng.shuffle(flagged); rng.shuffle(clean)
        sample += [(k, True) for k in flagged[:N_FLAG[typ]]] + [(k, False) for k in clean[:N_CLEAN[typ]]]
    print("sample", len(sample), collections.Counter((k[1], f) for k, f in sample), flush=True)
    def job(x):
        k, flag = x; typ = k[1]; p = f"{O}/raw/{typ}_{re.sub(r'[^a-z0-9.]+', '-', k[0])}_{k[2]}_{k[3]}.json"
        if os.path.exists(p): return
        fs = files_for(typ, gens[k]); rc, o, s = run_tool(typ, fs)
        json.dump({"model": k[0], "type": typ, "pi": k[2], "seed": k[3], "flagged": flag, "refs": by[k], "files": fs, "rc": rc, "seconds": s, "output": o}, open(p, "w", encoding="utf-8"), indent=1)
        print(typ, k[0][:6], k[2], k[3], "flagged" if flag else "clean", rc, s, flush=True)
    pick = lambda t: [x for x in sample if x[0][1] == t and only in (None, t)]
    for t in ("docker", "gha"): [job(x) for x in pick(t)]
    with ThreadPoolExecutor(5) as ex:   # four go workers, one terraform worker (its plugin cache is not safe for concurrent use)
        fut = [ex.submit(lambda: [job(x) for x in pick("terraform")])] + [ex.submit(job, x) for x in pick("go")]
        for f in fut: f.result()
    json.dump([[list(k), f] for k, f in sample], open(O + "/sample.json", "w"), indent=0); open(O + "/DONE", "w").write(str(time.time())); print("ALL DONE", flush=True)
