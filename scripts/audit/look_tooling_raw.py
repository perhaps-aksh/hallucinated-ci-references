"""Print the shapes of raw tool output so the scoring rules can be written from what the tools really say."""
import json, os, re, sys, collections, glob
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
fs = sorted(glob.glob(D + "/tooling_v2/raw/*.json")); X = [json.load(open(f, encoding="utf-8")) for f in fs]
print("raw files", len(X), collections.Counter((x["type"], x["flagged"], x["rc"]) for x in X)); print("DONE flag", os.path.exists(D + "/tooling_v2/DONE"))
print("\nTERRAFORM error titles:", collections.Counter((x["flagged"], t.strip()) for x in X if x["type"] == "terraform" for t in re.findall(r"(?m)^Error: (.*)$", x["output"])).most_common(60))
print("\nACTIONLINT kinds:", collections.Counter((x["flagged"], k) for x in X if x["type"] == "gha" for k in set(re.findall(r"\[([a-z-]+)\]\s*$", x["output"], re.M))).most_common(40))
print("\nHADOLINT rules:", collections.Counter((x["flagged"], k) for x in X if x["type"] == "docker" for k in set(re.findall(r"\b((?:DL|SC)\d{4})\b", x["output"]))).most_common(40))
print("hadolint parse errors:", [(x["model"][:6], x["pi"], x["seed"], x["flagged"], x["output"][:120]) for x in X if x["type"] == "docker" and re.search(r"unexpected|expecting", x["output"])])
msgs = collections.Counter()
for x in X:
    if x["type"] == "go":
        for m in re.finditer(r"(?m)^\t(\S+): (.*)$", x["output"]): msgs[re.sub(r"\S*[/\\]\S*", "PATH", m.group(2))[:110]] += 1
print("\nGO tab messages:"); [print("  ", c, m) for m, c in msgs.most_common(45)]
print("\nGO non-finding 'go:' lines:", collections.Counter(re.sub(r"\S*[/\\.]\S*", "P", l)[:90] for x in X if x["type"] == "go" for l in x["output"].split("\n") if l.startswith("go: ") and not re.match(r"go: (finding|found|downloading)", l)).most_common(25))
print("\nGO timeouts:", [(x["model"], x["pi"], x["seed"], x["seconds"]) for x in X if x["type"] == "go" and x["rc"] == -9])
print("\nGO flagged with rc 0 or no error entry:")
for x in X:
    if x["type"] == "go" and x["flagged"] and not re.search(r"(?m)^\t\S+: ", x["output"]): print("  ", x["model"], x["pi"], x["seed"], x["rc"], [r["ref"] for r in x["refs"] if r["cls"] != "OK"], repr(x["output"][-300:]), "|", repr(x["files"][0][1][:120]))
print("\nTERRAFORM clean with errors:")
for x in X:
    if x["type"] == "terraform" and not x["flagged"] and x["rc"]: print("  ", x["model"], x["pi"], x["seed"], re.findall(r"(?m)^Error: (.*)$", x["output"]), x["output"][-260:].replace("\n", " / "))
