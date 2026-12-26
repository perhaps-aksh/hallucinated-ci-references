"""Audit 3: positive and negative controls for each tool, second-method check of MinIO etc. on the Docker registry API,
and GitHub redirect test for owner-missing refs. Read-only network calls (GET/HEAD); tools run in temp dirs."""
import json, os, re, subprocess, tempfile, sys, shutil, requests, time, datetime
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); T = D + "/tools"
print("now", datetime.datetime.now().isoformat())
def run(cmd, cwd, env=None, timeout=280):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env)
    return p.returncode, (p.stdout or "") + (p.stderr or "")
envtf = dict(os.environ, TF_PLUGIN_CACHE_DIR=D + "/tfcache", TF_IN_AUTOMATION="1", CHECKPOINT_DISABLE="1")
envgo = dict(os.environ, GOMODCACHE=D + "/gomod", GOFLAGS="-mod=mod", GOTOOLCHAIN="local", GOPATH=D + "/gopath", GOPROXY="https://proxy.golang.org,direct", GIT_TERMINAL_PROMPT="0")
def case(name, fn, body, cmd, env=None, pre=None):
    wd = tempfile.mkdtemp(prefix="b3ctl_").replace("\\", "/")
    p = wd + "/" + fn; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8", newline="\n").write(body)
    if pre: run(pre, wd, env)
    rc, o = run(cmd, wd, env); print(f"\n--- {name}: rc={rc}\n{o[:1500]}"); shutil.rmtree(wd, ignore_errors=True)
TF = [T + "/terraform/terraform.exe", "init", "-backend=false", "-input=false", "-no-color"]
Z = "zz-nonexistent-owner-b3-control"
case("TF two-part module source", "main.tf", 'module "web" {\n  source = "bitnami/nginx"\n}\n', TF, envtf)
case("TF missing 3-part module (owner exists)", "main.tf", 'module "web" {\n  source = "terraform-aws-modules/nonexistent-b3-control/aws"\n}\n', TF, envtf)
case("TF missing namespace module", "main.tf", f'module "web" {{\n  source = "{Z}/vpc/aws"\n}}\n', TF, envtf)
case("TF missing provider", "main.tf", 'terraform {\n  required_providers {\n    fly = {\n      source = "hashicorp/nonexistentb3control"\n    }\n  }\n}\n', TF, envtf)
GO = T + "/go/bin/go.exe"
for nm, imp in (("GO owner missing", f"github.com/{Z}/thing"), ("GO repo missing, owner exists", "github.com/uber/zz-nonexistent-b3"), ("GO vanity host missing", "golang.org/x/zz-nonexistent-b3"), ("GO clean", "github.com/google/uuid")):
    case(nm, "main.go", f'package main\n\nimport (\n\t_ "{imp}"\n\t_ "github.com/pkg/errors"\n)\n\nfunc main() {{}}\n', [GO, "mod", "tidy"], envgo, [GO, "mod", "init", "b3x"])
case("HADOLINT missing image", "Dockerfile", f"FROM {Z}/thing:1.0\nRUN echo hi\n", [T + "/hadolint.exe", "Dockerfile"])
case("HADOLINT clean", "Dockerfile", "FROM alpine:3.20\nCMD [\"true\"]\n", [T + "/hadolint.exe", "Dockerfile"])
wf = "name: x\non: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: {u}\n"
case("ACTIONLINT missing action", ".github/workflows/x.yml", wf.format(u=f"{Z}/thing@v1"), [T + "/actionlint/actionlint.exe", "-oneline", ".github/workflows/x.yml"])
case("ACTIONLINT malformed uses", ".github/workflows/x.yml", wf.format(u="checkout"), [T + "/actionlint/actionlint.exe", "-oneline", ".github/workflows/x.yml"])
case("ACTIONLINT clean", ".github/workflows/x.yml", wf.format(u="actions/checkout@v4"), [T + "/actionlint/actionlint.exe", "-oneline", ".github/workflows/x.yml"])

print("\n=== Docker registry pull API (second method)")
def pull(repo, tag="latest"):
    tk = requests.get("https://auth.docker.io/token", params={"service": "registry.docker.io", "scope": f"repository:{repo}:pull"}, timeout=30).json().get("token")
    h = {"Authorization": "Bearer " + tk}
    a = requests.get(f"https://registry-1.docker.io/v2/{repo}/tags/list", headers=h, timeout=30)
    b = requests.head(f"https://registry-1.docker.io/v2/{repo}/manifests/{tag}", headers=dict(h, Accept="application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json"), timeout=30)
    return a.status_code, (len(a.json().get("tags") or []) if a.status_code == 200 else a.text[:90]), b.status_code
for r in ("library/alpine", "minio/minio", "minio/mc", "mattermost/mattermost", "mattermost/mattermost-server", "mattermost/mattermost-team-edition", "nodered/ghost", "vault/vault", "gitlab/gitlab", "gitlab/gitlab-ce", "microsoft/onnxruntime", "freecc438ced4d/pgadmin4"):
    try: print("  ", r, pull(r), "| hub API", requests.get(f"https://hub.docker.com/v2/repositories/{r}/", timeout=30).status_code)
    except Exception as e: print("  ", r, "ERR", e)

print("\n=== GitHub redirect test for owner-missing refs (repos/{o}/{r} following redirects)")
rows = json.load(open(D + "/classified_full.json", encoding="utf-8")); seen = set()
for r in rows:
    if r["cls"] == "OWNER_MISSING" and r["type"] in ("go", "gha"):
        p = r["ref"].split("@")[0].split("/"); o, rp = (p[1], p[2]) if r["type"] == "go" else (p[0], p[1])
        if (o, rp) in seen: continue
        seen.add((o, rp)); q = subprocess.run(["gh", "api", "-i", f"repos/{o}/{rp}"], capture_output=True, text=True, encoding="utf-8")
        print("  ", r["type"], o, rp, (re.match(r"HTTP/[\d.]+ (\d+)", q.stdout) or [None, "?"])[1])
print("\n=== commented-out uses: lines")
n = 0
for g in map(json.loads, open(D + "/generations_full.jsonl", encoding="utf-8")):
    if g["type"] == "gha":
        for l in g["text"].split("\n"):
            if re.search(r"#.*uses:\s*\S+/\S+", l): n += 1; print("  ", g["model"], g["pi"], g["seed"], l.strip()[:110])
print("count", n)
