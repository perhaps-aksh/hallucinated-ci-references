"""Audit 1 (read-only, no network): is every flagged reference backed by a cached definitive 404, and what do the flagged strings look like?"""
import json, os, re, collections, sys
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
rows = json.load(open(D + "/classified_full.json", encoding="utf-8"))
cache = json.load(open(D + "/cache_full.json", encoding="utf-8"))
def st(k): return cache.get(k, [None])[0]
def enc(m): return re.sub(r"[A-Z]", lambda x: "!" + x.group(0).lower(), m)
def evidence(r):
    ref = r["ref"]; t = r["type"]
    if t == "docker":
        n = ref.split("@")[0]; name, _, tag = n.partition(":"); ps = name.split("/")
        ns, repo = ("library", ps[0]) if len(ps) == 1 else (ps[0], "/".join(ps[1:]))
        e = {"repo": st(f"https://hub.docker.com/v2/repositories/{ns}/{repo}/"), "user": st(f"https://hub.docker.com/v2/users/{ns}/"), "org": st(f"https://hub.docker.com/v2/orgs/{ns}/")}
        if tag: e["tag"] = st(f"https://hub.docker.com/v2/repositories/{ns}/{repo}/tags/{tag}/")
        return e
    if t == "terraform":
        s = re.sub(r"^registry\.terraform\.io/", "", ref); p = s.split("/")
        u = f"https://registry.terraform.io/v1/providers/{'/'.join(p)}" if len(p) == 2 else f"https://registry.terraform.io/v1/modules/{'/'.join(p)}"
        return {"item": st(u), "ghuser": st("gh:users/" + p[0]), "mods": st(f"https://registry.terraform.io/v1/modules/{p[0]}"), "provs": st(f"https://registry.terraform.io/v1/providers/{p[0]}")}
    if t == "go":
        p = ref.split("/")
        if p[0] == "github.com": return {"user": st("gh:users/" + p[1]) if len(p) > 1 else None, "repo": st(f"gh:repos/{p[1]}/{p[2]}") if len(p) > 2 else None}
        return {str(n): st("https://proxy.golang.org/" + enc("/".join(p[:n])) + "/@v/list") for n in (2, 3, 4) if len(p) >= n}
    path, _, tag = ref.rpartition("@"); p = path.split("/")
    return {"user": st("gh:users/" + p[0]), "repo": st(f"gh:repos/{p[0]}/{p[1]}") if len(p) > 1 else None, "commit": st(f"gh:repos/{p[0]}/{p[1]}/commits/{tag}") if len(p) > 1 else None}
bad = [r for r in rows if r["cls"] in ("NAME_MISSING", "OWNER_MISSING", "TAG_MISSING", "REF_MISSING")]
print("flagged", len(bad), collections.Counter((r["type"], r["cls"]) for r in bad))
un = []
for r in bad:
    e = evidence(r); r["ev"] = e
    if r["cls"] == "OWNER_MISSING":
        ok = {"docker": e.get("user") == 404 and e.get("org") == 404, "go": e.get("user") == 404, "gha": e.get("user") == 404, "terraform": e.get("item") == 404 and e.get("ghuser") == 404}[r["type"]]
    elif r["cls"] == "NAME_MISSING":
        ok = {"docker": e.get("repo") == 404, "go": (e.get("repo") == 404) if "user" in e else all(v in (404, 410) for v in e.values()), "gha": e.get("repo") == 404, "terraform": e.get("item") == 404}[r["type"]]
    elif r["cls"] == "TAG_MISSING": ok = e.get("tag") == 404
    else: ok = e.get("commit") in (404, 422)
    if not ok: un.append((r["type"], r["cls"], r["model"], r["ref"], e))
print("\nflagged WITHOUT a definitive cached 404:", len(un))
for u in un: print("  ", u)
print("\nOK docker refs whose tag lookup is not a cached 200:")
n = 0
for r in rows:
    if r["type"] == "docker" and r["cls"] == "OK":
        e = evidence(r); tag = r["ref"].split("@")[0].partition(":")[2]
        if tag and tag != "latest" and e.get("tag") != 200: n += 1; print("  ", r["ref"], e)
print("count", n)
print("\nUNCHECKED:", [(r["type"], r["ref"]) for r in rows if r["cls"] == "UNCHECKED"])
print("\nMALFORMED/NO_REF:", [(r["type"], r["ref"], r["cls"]) for r in rows if r["cls"] in ("MALFORMED", "NO_REF_PINNED")])
print("\nOTHER_REGISTRY:", collections.Counter((r["type"], r["ref"]) for r in rows if r["cls"] == "OTHER_REGISTRY").most_common(60))
print("\nAMBIGUOUS_LOCAL:", collections.Counter(r["ref"] for r in rows if r["cls"] == "AMBIGUOUS_LOCAL"))
for t in ("go", "terraform", "docker", "gha"):
    print(f"\n==== {t} NAME_MISSING")
    for (ref), c in collections.Counter(r["ref"] for r in bad if r["type"] == t and r["cls"] == "NAME_MISSING").most_common(): print("  ", c, ref)
