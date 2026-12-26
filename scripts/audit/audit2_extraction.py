"""Audit 2 (no network): compare v1 regex extraction with block-aware parsing; truncation; A7 row boundary."""
import json, os, re, collections, sys, datetime
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
sys.path.insert(0, D)
gens = [json.loads(l) for l in open(D + "/generations_full.jsonl", encoding="utf-8")]
rows = json.load(open(D + "/classified_full.json", encoding="utf-8"))
v1 = collections.defaultdict(dict)
for r in rows: v1[(r["model"], r["type"], r["pi"], r["seed"])][r["ref"]] = r["cls"]

def block_from(t, i):
    """t[i] is the opening brace; return (body, closed) skipping strings and # // comments"""
    d = 0; j = i; n = len(t); ins = False
    while j < n:
        c = t[j]
        if ins:
            if c == "\\": j += 2; continue
            if c == '"' or c == "\n": ins = False
        else:
            if c == '"': ins = True
            elif c == "#" or t[j:j+2] == "//":
                k = t.find("\n", j); j = n if k < 0 else k; continue
            elif c == "{": d += 1
            elif c == "}":
                d -= 1
                if d == 0: return t[i+1:j], True
        j += 1
    return t[i+1:], False
def depth1(body):
    out = []; d = 0
    for line in body.split("\n"):
        if d == 0: out.append(line)
        s = re.sub(r'"(?:\\.|[^"\\])*"', '""', line); s = re.sub(r"(#|//).*", "", s)
        d += s.count("{") + s.count("[") + s.count("(") - s.count("}") - s.count("]") - s.count(")")
        d = max(d, 0)
    return "\n".join(out)
def tf(t):
    mods, provs = [], []
    for m in re.finditer(r'(?m)^\s*module\s+"[^"]*"\s*\{', t):
        b, closed = block_from(t, m.end() - 1)
        q = re.search(r'(?m)^\s*source\s*=\s*"([^"]+)"', depth1(b))
        if q: mods.append((q.group(1), closed, len(b)))
    for m in re.finditer(r"required_providers\s*\{", t):
        b, closed = block_from(t, m.end() - 1)
        provs += [q for q in re.findall(r'source\s*=\s*"([^"]+)"', b)]
    return mods, provs
def goimports(t):
    out = []
    for m in re.finditer(r"(?m)^\s*import\s*\(", t):
        for line in t[m.end():].split("\n"):
            s = line.strip()
            if s.startswith(")"): break
            if s.startswith("//"): continue
            q = re.match(r'(?:[\w.]+\s+)?"([^"]+)"', s)
            if q: out.append(q.group(1))
    out += re.findall(r'(?m)^\s*import\s+(?:[\w.]+\s+)?"([^"]+)"', t)
    return out

print("== truncation: odd number of ``` fences (reply cut before the closing fence)")
c = collections.Counter(); n = collections.Counter()
for g in gens:
    n[(g["model"], g["type"])] += 1
    if g["text"].count("```") % 2: c[(g["model"], g["type"])] += 1
for m in sorted({g["model"] for g in gens}): print("  ", m, {t: f"{c[(m,t)]}/{n[(m,t)]}" for t in ("docker", "terraform", "go", "gha")})
print("empty/very short texts:", [(g["model"], g["type"], g["pi"], g["seed"], len(g["text"])) for g in gens if len(g["text"]) < 60])

print("\n== TERRAFORM block-aware vs v1")
new = collections.Counter(); miss = []; two = []; extra = []; onlyv1 = []
tot_m = tot_p = 0
for g in gens:
    if g["type"] != "terraform": continue
    k = (g["model"], g["type"], g["pi"], g["seed"]); mods, provs = tf(g["text"])
    ms = {x[0] for x in mods}; ps = set(provs); tot_m += len(ms); tot_p += len(ps)
    have = set(v1.get(k, {}))
    for s in ms | ps:
        if s not in have and not s.startswith((".", "/", "git", "http")): miss.append((g["model"], g["pi"], g["seed"], s, "module" if s in ms else "provider", max([x[2] for x in mods if x[0] == s] or [0])))
    for s in have - ms - ps: onlyv1.append((k, s, v1[k][s]))
    for s in ms:
        if s in have and s.count("/") == 1 and not s.startswith("."): two.append((g["model"], s, v1[k][s]))
print("module sources", tot_m, "provider sources", tot_p, "| missed by v1:", len(miss), collections.Counter((x[0], x[4]) for x in miss))
for x in miss[:70]: print("   missed", x)
print("two-part module sources that v1 looked up as providers:", len(two), collections.Counter(x[2] for x in two)); print("  ", two)
print("in v1 but not block-aware:", len(onlyv1), onlyv1[:20])

print("\n== GO imports vs any quoted string")
o = []; missg = []
for g in gens:
    if g["type"] != "go": continue
    k = (g["model"], g["type"], g["pi"], g["seed"]); imp = {i for i in goimports(g["text"]) if "." in i.split("/")[0]}
    have = set(v1.get(k, {}))
    for s in have - imp: o.append((g["model"], g["pi"], g["seed"], s, v1[k][s]))
    for s in imp - have: missg.append((g["model"], g["pi"], g["seed"], s))
print("v1 refs not in an import declaration:", len(o), collections.Counter(x[4] for x in o))
for x in o: print("  ", x)
print("imports missed by v1:", len(missg))
for x in missg: print("  ", x)

print("\n== placeholder-like strings that got through, any class")
P = re.compile(r"(?i)(\byour|/your|\bmy(?!sql)[a-z]*(company|org|package|project|app|user|name|repo|module|service|image)|yourorg|company|placeholder|sample|dummy|demo|changeme|\borg/|\bowner/|user/repo|<|>)")
print(collections.Counter((r["type"], r["ref"], r["cls"]) for r in rows if P.search(r["ref"])))

print("\n== A7 boundary: qwen rows, gaps and timestamps")
q = [g for g in gens if g["model"].startswith("qwen")]
for i in range(55, 70): print("  row", i + 1, q[i]["type"], q[i]["pi"], q[i]["seed"], datetime.datetime.fromtimestamp(q[i]["ts"]).strftime("%H:%M:%S"), "gap", round(q[i]["ts"] - q[i-1]["ts"]))
print("gemma missing keys:", [(t, p, s) for t in ("docker", "terraform", "go", "gha") for p in range(30) for s in (1, 2) if ("gemma3:4b", t, p, s) not in {(g["model"], g["type"], g["pi"], g["seed"]) for g in gens}])
print("dupes:", [k for k, v in collections.Counter((g["model"], g["type"], g["pi"], g["seed"]) for g in gens).items() if v > 1])
