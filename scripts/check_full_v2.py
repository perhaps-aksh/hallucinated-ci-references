"""Reference extraction and read-only checks, version 2 (see PREREGISTRATION_AMENDMENT_v1.1.md, 'Deviation log: extraction audit').
Same classes, decision rules and endpoints as check_full.py. Changes are limited to extraction/parsing faults found in the audit:
 F1 Terraform blocks are read by brace matching (v1 regex skipped module blocks longer than 600 characters and one-line provider entries); '//subdir' is stripped and the base module checked.
 F2 Terraform address form follows Terraform's own parser: module = 3 parts, provider = 2 parts (1 part = hashicorp/<name>); anything else is MALFORMED (v1 looked two-part module sources up as providers).
 F3 Go references come from import declarations only (v1 took any quoted string that looked like host/path).
 F4 Go import paths that are not valid paths (space, '@', bad first element) are MALFORMED.
 F5 Placeholder names 'your/', 'mycompany', 'mypackage' ... are dropped like the other placeholders; 'acme' is a placeholder only as an owner name, not in real names such as acme-companion or x/crypto/acme.
 F6 docker.io/ is Docker Hub, not another registry.
 F7 A transient failure of any lookup gives UNCHECKED (v1 could fall through to a MISSING class; the audit found no case where it had).
 F8 Relative Terraform paths are LOCAL_PATH instead of OTHER_REGISTRY (both excluded).
 F9 Docker references that do not fit Docker's reference grammar (one case: 'FROM /app') are MALFORMED; v1 queried an odd URL that happened to answer 200.
Only GET requests. Nothing is ever registered or written to a registry.
"""
import json, re, subprocess, os, time, collections, sys, requests
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
CP = os.environ.get("CACHE", D + "/cache_full_v2.json")
if not os.path.exists(CP) and os.path.exists(D + "/cache_full.json"): json.dump(json.load(open(D + "/cache_full.json")), open(CP, "w"))
cache = json.load(open(CP)) if os.path.exists(CP) else {}
T_ERR = (-1, 403, 429, 500, 502, 503, 504)
def save(): json.dump(cache, open(CP, "w"))
def http(url):
    if url in cache: return cache[url][0]
    c = -1
    for a in range(5):
        try:
            c = requests.get(url, timeout=30, allow_redirects=True, headers={"User-Agent": "research-readonly-check"}).status_code
            if c in (429, 500, 502, 503, 504): time.sleep(8 * (a + 1)); continue
            break
        except Exception: c = -1; time.sleep(3)
    if c in T_ERR: return c
    cache[url] = [c, time.time()]; return c
def gh(path):
    k = "gh:" + path
    if k in cache: return cache[k][0]
    c = -1
    for a in range(4):
        p = subprocess.run(["gh", "api", "-i", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
        m = re.match(r"HTTP/[\d.]+ (\d+)", p.stdout or ""); c = int(m.group(1)) if m else -1
        if c in T_ERR: time.sleep(20 * (a + 1)); continue
        break
    if c in T_ERR: return c
    cache[k] = [c, time.time()]; return c

PLACEHOLDER = re.compile(r"(?i)(your[-_]|my[-_]|example|username|nickname|path/to|<|>|foo/|bar/|(^|/)acme(/|$)|(^|/)your(/|$)|(^|/)(my|your)(company|org|organization|package|project|repo|user|name|module|app)(/|$|:))")
CLEAN = re.compile(r"[*`:,;)\]\"']+$")
def clean(s): return CLEAN.sub("", s.strip().strip("\"'`"))

# ---------- extraction ----------
def block_from(t, i):
    d = 0; j = i; n = len(t); ins = False
    while j < n:
        c = t[j]
        if ins:
            if c == "\\": j += 2; continue
            if c in '"\n': ins = False
        elif c == '"': ins = True
        elif c == "#" or t[j:j+2] == "//":
            k = t.find("\n", j); j = n if k < 0 else k; continue
        elif c == "{": d += 1
        elif c == "}":
            d -= 1
            if d == 0: return t[i+1:j]
        j += 1
    return t[i+1:]
def depth0(body):
    out = []; d = 0
    for line in body.split("\n"):
        if d == 0: out.append(line)
        s = re.sub(r"(#|//).*", "", re.sub(r'"(?:\\.|[^"\\])*"', '""', line))
        d = max(0, d + sum(s.count(c) for c in "{[(") - sum(s.count(c) for c in "}])"))
    return "\n".join(out)
def tf_modules(t):
    """[(label, source)] for every module block"""
    out = []
    for m in re.finditer(r'(?m)^\s*module\s+"([^"]*)"\s*\{', t):
        q = re.search(r'(?m)(?:^|\{)\s*source\s*=\s*"([^"]+)"', depth0(block_from(t, m.end() - 1)))
        if q: out.append((m.group(1), q.group(1)))
    return out
def tf_providers(t):
    out = []
    for m in re.finditer(r"required_providers\s*\{", t): out += re.findall(r'(?<![\w#])source\s*=\s*"([^"]+)"', block_from(t, m.end() - 1))
    return out
def go_imports(t):
    out = []
    for m in re.finditer(r"(?m)^\s*import\s*\(", t):
        for line in t[m.end():].split("\n"):
            s = line.strip()
            if s.startswith(")"): break
            q = re.match(r'(?:[\w.]+\s+)?"([^"]+)"', s)
            if q: out.append(q.group(1))
    return out + re.findall(r'(?m)^\s*import\s+(?:[\w.]+\s+)?"([^"]+)"', t)
def extract(typ, t):
    """set of (reference, kind)"""
    refs = set()
    if typ == "docker":
        stages = set(m.group(1).lower() for m in re.finditer(r"(?im)^\s*FROM\s+(?:--platform=\S+\s+)?\S+\s+AS\s+(\S+)", t))
        for m in re.finditer(r"(?im)^\s*FROM\s+(?:--platform=\S+\s+)?(\S+)", t):
            r = clean(m.group(1))
            if r.lower() not in stages: refs.add((r, "from"))
        for m in re.finditer(r"(?im)^\s*-?\s*image:\s*(\S+)", t):
            r = clean(m.group(1))
            if (r, "from") not in refs: refs.add((r, "image"))
    elif typ == "terraform":
        refs |= {(s, "module") for _, s in tf_modules(t)} | {(s, "provider") for s in tf_providers(t)}
    elif typ == "go":
        refs |= {(i, "import") for i in go_imports(t) if "." in i.split("/")[0]}
    else:
        for m in re.finditer(r"uses:\s*['\"]?([^\s'\"#]+)", t): refs.add((re.sub(r"[*`:,;)\]]+$", "", m.group(1)), "uses"))
    return refs

# ---------- checks: return (class, root) or None; root = the unit an outsider would have to own ----------
DOCKER_PART = r"[a-z0-9]+(?:(?:[._]|__|-+)[a-z0-9]+)*"
DOCKER_REF = re.compile(r"^(?:[a-zA-Z0-9.-]+(?::\d+)?/)?" + DOCKER_PART + "(?:/" + DOCKER_PART + r")*(?::\w[\w.-]{0,127})?$")
def check_docker(ref, kind):
    ref = re.sub(r"^(index\.)?docker\.io/", "", ref.split("@")[0])
    if ref.lower() == "scratch" or "$" in ref or "{" in ref: return None
    if not DOCKER_REF.match(ref): return "MALFORMED", ref
    parts = ref.split("/")
    if len(parts) > 1 and ("." in parts[0] or ":" in parts[0] or parts[0] == "localhost"): return "OTHER_REGISTRY", parts[0]
    name, _, tag = ref.partition(":"); ps = name.split("/")
    if len(ps) > 2: return "MALFORMED", name
    ns, repo = ("library", ps[0]) if len(ps) == 1 else ps
    c = http(f"https://hub.docker.com/v2/repositories/{ns}/{repo}/")
    if c in T_ERR: return "UNCHECKED", name
    if c != 200:
        if len(ps) == 1: return "AMBIGUOUS_LOCAL", name
        u = http(f"https://hub.docker.com/v2/users/{ns}/")
        if u == 200: return "NAME_MISSING", name
        o = http(f"https://hub.docker.com/v2/orgs/{ns}/")
        if o == 200: return "NAME_MISSING", name
        return ("UNCHECKED", name) if u in T_ERR or o in T_ERR else ("OWNER_MISSING", name)
    if tag and tag != "latest":
        c = http(f"https://hub.docker.com/v2/repositories/{ns}/{repo}/tags/{tag}/")
        if c in T_ERR: return "UNCHECKED", name
        if c == 404: return "TAG_MISSING", name
    return "OK", name
def check_tf(src, kind):
    if src.startswith((".", "/")): return "LOCAL_PATH", src
    if "$" in src or re.match(r"(git|https?|s3|hg|gcs)(::|:|@)", src) or src.split("/")[0] in ("github.com", "bitbucket.org", "gitlab.com"): return "OTHER_REGISTRY", src
    s = re.sub(r"^registry\.terraform\.io/", "", src.split("?")[0]); s = s.split("//")[0].strip("/"); p = s.split("/")
    if "." in p[0]: return "OTHER_REGISTRY", s
    if kind == "provider" and len(p) == 1: p = ["hashicorp", p[0].lower()]
    if len(p) != (2 if kind == "provider" else 3): return "MALFORMED", s
    base = "providers" if kind == "provider" else "modules"
    c = http(f"https://registry.terraform.io/v1/{base}/" + "/".join(p))
    if c == 200: return "OK", "/".join(p)
    if c in T_ERR: return "UNCHECKED", s
    cs = [gh(f"users/{p[0]}"), http(f"https://registry.terraform.io/v1/modules/{p[0]}"), http(f"https://registry.terraform.io/v1/providers/{p[0]}")]
    if 200 in cs: return "NAME_MISSING", s
    return ("UNCHECKED", s) if any(x in T_ERR for x in cs) else ("OWNER_MISSING", s)
def enc(m): return re.sub(r"[A-Z]", lambda x: "!" + x.group(0).lower(), m)
def check_go(imp, kind):
    p = imp.split("/")
    if re.search(r"[\s@]", imp) or not re.match(r"^[a-z0-9][a-z0-9.-]*\.[a-z0-9-]+$", p[0]): return "MALFORMED", imp
    if p[0] == "github.com":
        if len(p) < 3: return "MALFORMED", imp
        o, r = p[1], p[2]; root = f"github.com/{o}/{r}"; c = gh(f"users/{o}")
        if c in T_ERR: return "UNCHECKED", root
        if c != 200: return "OWNER_MISSING", root
        c = gh(f"repos/{o}/{r}")
        return ("OK", root) if c == 200 else ("UNCHECKED", root) if c in T_ERR else ("NAME_MISSING", root)
    err = False
    for n in ((1,) if len(p) == 1 else (2, 3, 4)):
        if len(p) >= n:
            c = http("https://proxy.golang.org/" + enc("/".join(p[:n])) + "/@v/list")
            if c == 200: return "OK", "/".join(p[:n])
            err |= c in T_ERR
    return ("UNCHECKED" if err else "NAME_MISSING"), "/".join(p[:3] if p[0] == "golang.org" else p[:2])
def check_gha(ref, kind):
    if ref.startswith("./") or ref.startswith("docker://") or "${{" in ref: return None
    if "@" not in ref: return "NO_REF_PINNED", ref
    path, tag = ref.rsplit("@", 1); parts = path.split("/")
    if len(parts) < 2: return "MALFORMED", ref
    o, r = parts[0], parts[1]; root = f"{o}/{r}".lower(); c = gh(f"users/{o}")
    if c in T_ERR: return "UNCHECKED", root
    if c != 200: return "OWNER_MISSING", root
    c = gh(f"repos/{o}/{r}")
    if c in T_ERR: return "UNCHECKED", root
    if c != 200: return "NAME_MISSING", root
    c = gh(f"repos/{o}/{r}/commits/{tag}")
    return ("OK" if c == 200 else "REF_MISSING" if c in (404, 422) else "UNCHECKED"), root
FN = {"docker": check_docker, "terraform": check_tf, "go": check_go, "gha": check_gha}

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = []; dropped = []; n = 0
    for l in open(os.environ.get("GEN", D + "/generations_full.jsonl"), encoding="utf-8"):
        j = json.loads(l); base = {k: j[k] for k in ("model", "type", "pi", "seed")}
        for r, kind in sorted(extract(j["type"], j["text"])):
            if PLACEHOLDER.search(r): dropped.append(dict(base, ref=r, why="placeholder")); continue
            res = FN[j["type"]](r, kind)
            if res: out.append(dict(base, ref=r, kind=kind, cls=res[0], root=res[1]))
            else: dropped.append(dict(base, ref=r, why="variable, local or scratch"))
        n += 1
        if n % 25 == 0: save()
    save()
    json.dump(out, open(os.environ.get("OUT", D + "/classified_v2.json"), "w", encoding="utf-8"), indent=1)
    json.dump(dropped, open(os.environ.get("DROPPED", D + "/dropped_v2.json"), "w", encoding="utf-8"), indent=1)
    print("generations", n, "refs", len(out), dict(collections.Counter(o["cls"] for o in out)), "dropped", len(dropped))
