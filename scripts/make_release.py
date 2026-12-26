"""Builds release/ : a copy of data, scripts and protocol that is safe to publish. It publishes nothing.
1. Every owner name that was found missing and that the registry's syntax would allow is replaced by 'free' + a keyed hash (HMAC-SHA256, 10 hex digits). The key stays outside release/.
2. Local paths are replaced by <HOME>, <TMP> and so on.
3. The result is searched for left-over free names, secret values and personal strings; the script stops if a secret is found."""
import json, hmac, hashlib, os, re, shutil, sys, glob, secrets, collections, csv
sys.stdout.reconfigure(encoding="utf-8")
E = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"; O = E + "release/"
KEYF = E + "mask_key_KEEP_PRIVATE.txt"
if not os.path.exists(KEYF): open(KEYF, "w").write(secrets.token_hex(32))
KEY = open(KEYF).read().strip().encode()
GH = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$"); DK = re.compile(r"^[a-z0-9]{4,30}$")
def owner(r): p = r["root"].split("/"); return p[1] if r["type"] == "go" and p[0] == "github.com" else p[0]
free = {}
for f in ("classified_v2.json", "v1_before_extraction_fix/classified_full.json"):
    for r in json.load(open(E + f, encoding="utf-8")):
        if r["cls"] == "OWNER_MISSING":
            r.setdefault("root", re.sub(r"^docker\.io/", "", r["ref"])); o = owner(r).split("@")[0].split(":")[0]
            if (DK if r["type"] == "docker" else GH).match(o): free[o.lower()] = "free" + hmac.new(KEY, o.lower().encode(), hashlib.sha256).hexdigest()[:10]
esc = lambda o: re.sub(r"([A-Z])", lambda m: "!" + m.group(1).lower(), o)
names = sorted(free, key=len, reverse=True); alt = "|".join(re.escape(n).replace(r"\-", "-") for n in names)
# a free owner counts where it is used as a path element: before or after a slash (also %2F and doubled backslashes), or as a whole quoted string
PAT = re.compile(rf"(?i)(?<![A-Za-z0-9_-])({alt})(?=/|%2F|\\/)|(?<=/)({alt})(?![A-Za-z0-9_-])|(?<=[\"'`])({alt})(?=[\"'`])")
USER = re.escape(os.path.basename(os.path.expanduser("~")))
PATHS = [(re.compile(r"(?i)(?:[A-Z]:|/[a-z])?(?:/|\\{1,4})Users(?:/|\\{1,4})" + USER + r"(?:/|\\{1,4})AppData(?:/|\\{1,4})Local(?:/|\\{1,4})hermes(?:/|\\{1,4})cache(?:/|\\{1,4})scratch"), "<TMP>"), (re.compile(r"(?i)(?:[A-Z]:|/[a-z])?(?:/|\\{1,4})Users(?:/|\\{1,4})" + USER + r"(?:/|\\{1,4})Documents(?:/|\\{1,4})Research Papers"), "<PROJECT>"),
         (re.compile(r"(?i)(?:[A-Z]:|/[a-z])?(?:/|\\{1,4})Users(?:/|\\{1,4})" + USER + r""), "<HOME>")]
hits = collections.Counter()
def mask(t):
    def f(m): o = next(g for g in m.groups() if g); hits[o.lower()] += 1; return free[o.lower()]
    t = re.sub(r"![a-z]", lambda m: m.group(0), t); t = PAT.sub(f, t)
    for p, x in PATHS: t = p.sub(lambda m, x=x: x, t)
    return t
if os.path.isdir(O): shutil.rmtree(O)
PLAN = {"protocol/": ["PREREGISTRATION_v1.0.md", "PREREGISTRATION_AMENDMENT_v1.1.md"], "": ["prompts.json"],
        "data/": ["classified_v2.json", "dropped_v2.json", "cache_full_v2.json", "second_method.json", "archive_check.json", "audit/implied_providers.json", "audit/go_proxy_check.json"],
        "data/first_version_withdrawn/": ["v1_before_extraction_fix/" + os.path.basename(f) for f in glob.glob(E + "v1_before_extraction_fix/*") if f.endswith((".json", ".md"))],
        "tooling/": ["tooling_v2/controls.json", "tooling_v2/controls_tflint.json", "tooling_v2/sample.json", "tooling_v2/scored.json", "tooling_v2/results.md"],
        "tooling/raw/": ["tooling_v2/raw/" + os.path.basename(f) for f in glob.glob(E + "tooling_v2/raw/*.json")], "tooling/raw_tflint/": ["tooling_v2/raw_tflint/" + os.path.basename(f) for f in glob.glob(E + "tooling_v2/raw_tflint/*.json")],
        "results/": ["results_v2.md", "results_v2.json", "results_extra.md", "results_extra.json", "second_method.md"],
        "scripts/": ["generate_full.py", "check_full_v2.py", "analyze_v2.py", "analyze_extra.py", "second_method.py", "archive_check.py", "tooling_arm_v2.py", "tooling_tflint.py", "tooling_score_v2.py", "verify_paper_numbers.py", "verify_shared_names.py", "make_release.py", "unpack.py", "make_hand_check.py", "score_hand_check.py"],
        "scripts/audit/": ["audit/" + os.path.basename(f) for f in glob.glob(E + "audit/*.py")], "scripts/first_version_withdrawn/": ["check_full.py", "analyze_full.py", "tooling_arm.py"]}
RENAME = {"classified_v2.json": "references_v2.json", "cache_full_v2.json": "lookups_v2.json"}; n = 0; missing = []
for d, fs in PLAN.items():
    os.makedirs(O + d, exist_ok=True)
    for f in fs:
        if not os.path.exists(E + f): missing.append(f); continue
        open(O + d + RENAME.get(os.path.basename(f), os.path.basename(f)), "w", encoding="utf-8", newline="\n").write(mask(open(E + f, encoding="utf-8", errors="replace").read())); n += 1
with open(O + "data/replies.jsonl", "w", encoding="utf-8", newline="\n") as h:
    for l in open(E + "generations_full.jsonl", encoding="utf-8"): x = json.loads(l); x["text"] = mask(x["text"]); h.write(json.dumps(x, ensure_ascii=False) + "\n")
rows = json.load(open(O + "data/references_v2.json", encoding="utf-8"))
with open(O + "data/references_v2.csv", "w", encoding="utf-8-sig", newline="") as h: w = csv.DictWriter(h, ["type", "model", "pi", "seed", "kind", "ref", "root", "cls"]); w.writeheader(); [w.writerow({k: r.get(k) for k in w.fieldnames}) for r in rows]
os.makedirs(O + "results", exist_ok=True); [shutil.copy2(E + f, O + "results/" + f) for f in ("fig1_nonexistent_by_model.png", "fig2_problem_references.png")]
README = open(E + "release_README.md", encoding="utf-8").read() if os.path.exists(E + "release_README.md") else None
if README: open(O + "README.md", "w", encoding="utf-8", newline="\n").write(README)
for f in glob.glob(E + "release_extra/*"): shutil.copy2(f, O + os.path.basename(f))   # LICENSE (MIT, code), LICENSE-DATA.txt (CC BY 4.0), NOTICE.md (licences and model terms), added 26 December 2026
# ---- checks on the finished folder
files = [f.replace("\\", "/") for f in glob.glob(O + "**/*", recursive=True) if os.path.isfile(f) and not f.endswith(".png")]
sec = {os.path.basename(f): open(f, encoding="utf-8", errors="replace").read().strip() for f in glob.glob(os.path.expanduser("~/.secrets/*.txt"))}; leak = collections.defaultdict(list); pers = collections.Counter(); bad = []
tok = re.compile(rf"(?i)(?<![A-Za-z0-9_-])({alt})(?![A-Za-z0-9_-])")
for f in files:
    t = open(f, encoding="utf-8", errors="replace").read()
    for m in tok.finditer(t): leak[m.group(1).lower()].append((f[len(O):], t[max(0, m.start() - 45):m.end() + 45].replace("\n", " ")))
    for k, v in sec.items():
        if len(v) >= 12 and v in t: bad.append((k, f))
    if KEY.decode() in t: bad.append(("mask key", f))
    for p in (os.path.basename(os.path.expanduser("~")), "@gmail", "gho_", "ghp_", "github_pat", "AIza", "gsk_"):
        if p.lower() in t.lower(): pers[(p, f[len(O):])] += t.lower().count(p.lower())
print("files copied", n, "| not found:", missing, "| free owner names masked:", len(free), "| replacements:", sum(hits.values()), "| README:", bool(README))
print("free owners never replaced:", [o for o in free if not hits[o]])
print("\nleft-over tokens equal to a free owner name (word used outside a path):"); 
for o, v in sorted(leak.items(), key=lambda x: -len(x[1])): print(f"  {o}: {len(v)}", v[:3])
print("\npersonal strings:", dict(pers)); print("SECRETS FOUND:", [(a, b) for a, b in bad]); assert not bad, "secret in release folder"
