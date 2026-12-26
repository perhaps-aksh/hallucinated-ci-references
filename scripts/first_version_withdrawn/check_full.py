"""Read-only reference checks for the full study (pre-registration v1.0 + amendment v1.1).
Only GET requests (Docker Hub, Terraform Registry, Go proxy, GitHub API via gh). Never registers or writes anything.
Resumable: results cached in cache_full.json with first-check timestamps.
"""
import json, re, subprocess, os, time, collections, requests
D = os.path.dirname(os.path.abspath(__file__))
cp = os.environ.get("CACHE", D + "/cache_full.json")
cache = json.load(open(cp)) if os.path.exists(cp) else {}

def save():
    json.dump(cache, open(cp, "w"))

def http(url):
    if url in cache: return cache[url][0]
    c = -1
    for a in range(4):
        try:
            c = requests.get(url, timeout=30, allow_redirects=True, headers={"User-Agent": "research-readonly-check"}).status_code
            if c in (429, 500, 502, 503):
                time.sleep(8 * (a + 1)); continue
            break
        except Exception:
            c = -1; time.sleep(3)
    if c in (429, 500, 502, 503, -1): return c  # do not cache transient failures
    cache[url] = [c, time.time()]; return c

def gh(path):
    k = "gh:" + path
    if k in cache: return cache[k][0]
    for a in range(3):
        p = subprocess.run(["gh", "api", "-i", path], capture_output=True, text=True, encoding="utf-8")
        m = re.match(r"HTTP/[\d.]+ (\d+)", p.stdout)
        c = int(m.group(1)) if m else -1
        if c in (403, 429) and "rate limit" in p.stdout.lower():
            time.sleep(60); continue
        break
    if c == -1 or c in (403, 429): return c
    cache[k] = [c, time.time()]; return c

PLACEHOLDER = re.compile(r'(?i)(your[-_]|my[-_]|example|username|nickname|path/to|<|>|foo/|bar/|acme)')
CLEAN = re.compile(r"[*`:,;)\]\"']+$")
def clean(s): return CLEAN.sub("", s.strip().strip("\"'`"))
def dock_owner(ns): return http(f"https://hub.docker.com/v2/users/{ns}/") == 200 or http(f"https://hub.docker.com/v2/orgs/{ns}/") == 200

def check_docker(ref):
    ref = ref.split("@")[0]
    if ref.lower() == "scratch" or "$" in ref or "{" in ref: return None
    parts = ref.split("/")
    if len(parts) > 1 and ("." in parts[0] or ":" in parts[0] or parts[0] == "localhost"): return ("OTHER_REGISTRY",)
    name, _, tag = ref.partition(":") if ":" in ref else (ref, "", "")
    ps = name.split("/"); ns, repo = ("library", ps[0]) if len(ps) == 1 else (ps[0], "/".join(ps[1:]))
    if len(ps) > 2: return ("UNCHECKED",)
    c = http(f"https://hub.docker.com/v2/repositories/{ns}/{repo}/")
    if c in (-1, 429, 500, 502, 503): return ("UNCHECKED",)
    if c != 200:
        if len(ps) == 1: return ("AMBIGUOUS_LOCAL",)
        return ("NAME_MISSING",) if dock_owner(ns) else ("OWNER_MISSING",)
    if tag and tag != "latest" and http(f"https://hub.docker.com/v2/repositories/{ns}/{repo}/tags/{tag}/") == 404: return ("TAG_MISSING",)
    return ("OK",)

def check_tf(src):
    src = re.sub(r"^registry\.terraform\.io/", "", src)
    if src.split("/")[0].count(".") >= 1: return ("OTHER_REGISTRY",)
    if src.startswith((".", "/", "git", "http", "s3", "hg", "gcs", "github.com", "bitbucket")) or "//" in src or "$" in src: return None
    p = src.split("/")
    if len(p) == 2: url = f"https://registry.terraform.io/v1/providers/{p[0]}/{p[1]}"
    elif len(p) == 3: url = f"https://registry.terraform.io/v1/modules/{p[0]}/{p[1]}/{p[2]}"
    else: return ("UNCHECKED",)
    c = http(url)
    if c == 200: return ("OK",)
    if c in (-1, 429, 500, 502, 503): return ("UNCHECKED",)
    return ("NAME_MISSING",) if gh(f"users/{p[0]}") == 200 or http(f"https://registry.terraform.io/v1/modules/{p[0]}") == 200 or http(f"https://registry.terraform.io/v1/providers/{p[0]}") == 200 else ("OWNER_MISSING",)

def enc(m): return re.sub(r"[A-Z]", lambda x: "!" + x.group(0).lower(), m)
def check_go(imp):
    p = imp.split("/")
    if "." not in p[0]: return None
    if p[0] == "github.com":
        if len(p) < 3: return ("UNCHECKED",)
        o, r = p[1], p[2]
        c = gh(f"users/{o}")
        if c == -1: return ("UNCHECKED",)
        if c != 200: return ("OWNER_MISSING",)
        c2 = gh(f"repos/{o}/{r}")
        return ("OK",) if c2 == 200 else ("UNCHECKED",) if c2 == -1 else ("NAME_MISSING",)
    for n in (2, 3, 4):
        if len(p) >= n and http("https://proxy.golang.org/" + enc("/".join(p[:n])) + "/@v/list") == 200: return ("OK",)
    return ("NAME_MISSING",)

def check_gha(ref):
    if ref.startswith("./") or ref.startswith("docker://") or "${{" in ref: return None
    if "@" not in ref: return ("NO_REF_PINNED",)
    path, tag = ref.rsplit("@", 1); parts = path.split("/")
    if len(parts) < 2: return ("MALFORMED",)
    o, r = parts[0], parts[1]
    c = gh(f"users/{o}")
    if c == -1: return ("UNCHECKED",)
    if c != 200: return ("OWNER_MISSING",)
    if gh(f"repos/{o}/{r}") != 200: return ("NAME_MISSING",)
    c3 = gh(f"repos/{o}/{r}/commits/{tag}")
    return ("OK",) if c3 == 200 else ("REF_MISSING",) if c3 in (404, 422) else ("UNCHECKED",)

def extract(typ, t):
    refs = set()
    if typ == "docker":
        stages = set(m.group(1).lower() for m in re.finditer(r"(?im)^\s*FROM\s+\S+\s+AS\s+(\S+)", t))
        for m in re.finditer(r"(?im)^\s*FROM\s+(?:--platform=\S+\s+)?(\S+)", t):
            r = clean(m.group(1))
            if r.lower() not in stages: refs.add(r)
        for m in re.finditer(r"(?im)^\s*-?\s*image:\s*(\S+)", t): refs.add(clean(m.group(1)))
    elif typ == "terraform":
        NL = chr(92) + "n"
        for m in re.finditer(r'(?s)module\s+"[^"]+"\s*\{(.{0,600}?)\n\}', t):
            for q in re.finditer(r'(?m)^\s*source\s*=\s*"([^"]+)"', m.group(1)): refs.add(q.group(1))
        for m in re.finditer(r'(?s)required_providers\s*\{(.*?)\n\s*\}\s*\n?\s*\}', t):
            for q in re.finditer(r'(?m)^\s*source\s*=\s*"([^"]+)"', m.group(1)): refs.add(q.group(1))
    elif typ == "go":
        for m in re.finditer(r'"([a-zA-Z0-9._-]+\.[a-zA-Z0-9._-]+/[^"\s]+)"', t): refs.add(m.group(1))
    else:
        for m in re.finditer(r"uses:\s*['\"]?([^\s'\"#]+)", t): refs.add(re.sub(r"[*`:,;)\]]+$", "", m.group(1)))
    return refs

FN = {"docker": check_docker, "terraform": check_tf, "go": check_go, "gha": check_gha}
if __name__ == "__main__":
    out = []; n = 0
    for l in open(os.environ.get("GEN", D + "/generations_full.jsonl"), encoding="utf-8"):
        j = json.loads(l)
        for r in extract(j["type"], j["text"]):
            if PLACEHOLDER.search(r): continue
            res = FN[j["type"]](r)
            if res: out.append({"model": j["model"], "type": j["type"], "pi": j["pi"], "seed": j["seed"], "ref": r, "cls": res[0]})
        n += 1
        if n % 25 == 0: save()
    save(); json.dump(out, open(os.environ.get("OUT", D + "/classified_full.json"), "w"), indent=1)
    print("generations", n, "refs", len(out), dict(collections.Counter(o["cls"] for o in out)))
