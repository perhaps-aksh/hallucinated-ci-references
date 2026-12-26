"""Recomputes from the raw classification the numbers of Section 5.4 of Paper 1 that are not printed in a result file."""
import collections, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
rows = json.load(open(os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/classified_v2.json", encoding="utf-8"))
for label, cls in (("nonexistent", ("NAME_MISSING", "OWNER_MISSING")), ("existing", ("OK", "TAG_MISSING", "REF_MISSING"))):
    m = collections.defaultdict(set)
    for r in rows:
        if r["cls"] in cls: m[(r["type"], r["root"].lower())].add(r["model"])
    two = [k for k, v in m.items() if len(v) > 1]; print(label, "distinct names", len(m), "| written by at least two models", len(two), two if len(two) < 6 else "")
