"""Second-method check (post hoc, automated; NOT the author's hand check).
Every distinct flagged reference, plus a seeded control sample of 40 distinct OK references per registry, is looked up again through a different route:
 docker     registry-1.docker.io pull API (tags/list, manifest HEAD) instead of the hub.docker.com web API
 gha, go    public github.com pages (HTML status) instead of api.github.com; refs with git ls-remote
 go vanity  the '?go-get=1' protocol on the import path itself instead of proxy.golang.org
 terraform  the '/versions' endpoints the terraform CLI uses instead of the detail endpoints; github.com page for the namespace
Read-only GET/HEAD requests. Output: second_method.json, second_method.md
"""
import json, os, re, sys, time, random, subprocess, collections, requests
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/")
rows = json.load(open(D + "/classified_v2.json", encoding="utf-8"))
OUT = D + "/second_method.json"; done = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
S = requests.Session(); S.headers["User-Agent"] = "research-readonly-check"
def get(url, method="get", tries=6, **kw):
    for a in range(tries):
        try:
            r = getattr(S, method)(url, timeout=40, **kw)
            if r.status_code in (429, 500, 502, 503, 504): time.sleep(20 * (a + 1)); continue
            return r
        except Exception: time.sleep(5 * (a + 1))
    return None
page = {}
def web(path):
    if path not in page:
        r = get("https://github.com/" + path); time.sleep(1.1); page[path] = r.status_code if r is not None else -1
    return page[path]
def docker(r):
    name = re.sub(r"^docker\.io/", "", r["ref"].split("@")[0]); repo, _, tag = name.partition(":")
    if "/" not in repo: repo = "library/" + repo
    tk = get("https://auth.docker.io/token", params={"service": "registry.docker.io", "scope": f"repository:{repo}:pull"})
    if tk is None: return None, {}
    h = {"Authorization": "Bearer " + tk.json().get("token", ""), "Accept": "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json, application/vnd.docker.distribution.manifest.v2+json, application/vnd.docker.distribution.manifest.v1+json"}
    a = get(f"https://registry-1.docker.io/v2/{repo}/tags/list?n=1", headers=h); m = get(f"https://registry-1.docker.io/v2/{repo}/manifests/{tag or 'latest'}", "head", headers=h)
    e = {"tags_list": a.status_code if a is not None else -1, "manifest": m.status_code if m is not None else -1}
    if -1 in e.values(): return None, e
    exists = e["tags_list"] == 200
    if r["cls"] in ("NAME_MISSING", "OWNER_MISSING"): return not exists, e
    if r["cls"] == "TAG_MISSING": return exists and e["manifest"] == 404, e
    return exists and (e["manifest"] == 200 or not tag or tag == "latest"), e
def lsremote(o, rp, ref):
    p = subprocess.run(["git", "ls-remote", f"https://github.com/{o}/{rp}", f"refs/tags/{ref}", f"refs/heads/{ref}"], capture_output=True, text=True, env=dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never"), timeout=60)
    return p.returncode, bool(p.stdout.strip())
def github(o, rp, r):
    e = {"repo_page": web(f"{o}/{rp}")}
    if r["cls"] in ("OWNER_MISSING", "NAME_MISSING"): e["owner_page"] = web(o)
    if -1 in e.values(): return None, e
    if r["cls"] == "OWNER_MISSING": return e["repo_page"] == 404 and e["owner_page"] == 404, e
    if r["cls"] == "NAME_MISSING": return e["repo_page"] == 404 and e["owner_page"] == 200, e
    if r["type"] == "gha":
        ref = r["ref"].rsplit("@", 1)[1]; rc, found = lsremote(o, rp, ref); e["ls_remote_found"] = found
        if not found and re.fullmatch(r"[0-9a-f]{7,40}", ref): e["commit_page"] = web(f"{o}/{rp}/commit/{ref}"); found = e["commit_page"] == 200
        return e["repo_page"] == 200 and (found == (r["cls"] == "OK")), e
    return e["repo_page"] == 200, e
def go(r):
    p = r["ref"].split("/")
    if p[0] == "github.com": return github(p[1], p[2], r)
    x = get(f"https://{r['ref']}?go-get=1", tries=2); body = x.text if x is not None else ""
    e = {"go_get": x.status_code if x is not None else "no response", "meta": bool(re.search(r'name=["\']?go-import', body))}
    return (e["meta"] if r["cls"] == "OK" else not e["meta"]), e
def tf(r):
    base = "providers" if r["kind"] == "provider" else "modules"
    x = get(f"https://registry.terraform.io/v1/{base}/{r['root']}/versions"); ns = r["root"].split("/")[0]
    e = {"versions": x.status_code if x is not None else -1}
    if e["versions"] == -1: return None, e
    if r["cls"] == "OK": return e["versions"] == 200, e
    e["owner_page"] = web(ns)
    return e["versions"] == 404 and (e["owner_page"] == 404 if r["cls"] == "OWNER_MISSING" else True), e
FN = {"docker": docker, "terraform": tf, "go": go, "gha": lambda r: github(*r["ref"].split("@")[0].split("/")[:2], r)}
flag = {}; ok = collections.defaultdict(dict)
for r in rows:
    k = f"{r['type']}|{r['kind']}|{r['ref']}"
    if r["cls"] in ("OWNER_MISSING", "NAME_MISSING", "TAG_MISSING", "REF_MISSING"): flag[k] = r
    elif r["cls"] == "OK": ok[r["type"]][k] = r
rng = random.Random(7); todo = dict(flag)
for t in ("docker", "terraform", "go", "gha"):
    ks = sorted(ok[t]); rng.shuffle(ks); todo.update({k: ok[t][k] for k in ks[:40]})
print("distinct flagged", len(flag), "+ controls", len(todo) - len(flag), flush=True)
for i, (k, r) in enumerate(todo.items()):
    if k in done and done[k]["agree"] is not None and done[k]["cls"] == r["cls"]: continue
    try: a, e = FN[r["type"]](r)
    except Exception as x: a, e = None, {"error": str(x)[:150]}
    done[k] = {"cls": r["cls"], "agree": a, "evidence": e, "ts": time.time()}
    if i % 20 == 0: json.dump(done, open(OUT, "w", encoding="utf-8"), indent=1); print(i, "of", len(todo), flush=True)
done = {k: v for k, v in done.items() if k in todo}
json.dump(done, open(OUT, "w", encoding="utf-8"), indent=1)
L = ["# Second-method check (automated, post hoc; not the author's hand check)\n", "| registry | class in check_full_v2 | distinct refs | agree | disagree | no answer |", "|---|---|---|---|---|---|"]
for t in ("docker", "terraform", "go", "gha"):
    for c in ("OWNER_MISSING", "NAME_MISSING", "TAG_MISSING", "REF_MISSING", "OK"):
        s = [v for k, v in done.items() if k.startswith(t + "|") and v["cls"] == c]
        if s: L.append(f"| {t} | {c}{' (control sample)' if c == 'OK' else ''} | {len(s)} | {sum(v['agree'] is True for v in s)} | {sum(v['agree'] is False for v in s)} | {sum(v['agree'] is None for v in s)} |")
L += ["\nDisagreements and non-answers:"] + [f"- {k} ({v['cls']}): {v['evidence']}" for k, v in done.items() if v["agree"] is not True]
open(D + "/second_method.md", "w", encoding="utf-8").write("\n".join(L)); print("\n".join(L))
