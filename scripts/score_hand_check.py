"""Scores the filled hand-check sheet against the classification. Prints agreement for flagged and existing references and lists every difference."""
import json, os, sys
from openpyxl import load_workbook
sys.stdout.reconfigure(encoding="utf-8")
E = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"; key = json.load(open(E + "hand_check_key_DO_NOT_OPEN.json", encoding="utf-8"))
yn = lambda v: {"yes": True, "y": True, "no": False, "n": False}.get(str(v or "").strip().lower())
EXP = {"OWNER_MISSING": (False, False, None), "NAME_MISSING": (False, True, None), "TAG_MISSING": (True, None, False), "REF_MISSING": (True, None, False), "OK": (True, None, True)}
done = agree = 0; by = {}; diff = []; empty = []; unver = []
wb = load_workbook(sys.argv[1] if len(sys.argv) > 1 else E + "Hand_check_sheet.xlsx")
ws = wb["Hand check"] if "Hand check" in wb.sheetnames else wb.worksheets[0]   # the author's copy has the sheets in another order
for r in ws.iter_rows(min_row=2, values_only=True):
    if r[0] is None: continue
    k = key[str(r[0])]; got = (yn(r[6]), yn(r[7]), yn(r[8])); exp = EXP[k["cls"]]
    if got[0] is None: (unver if "unverif" in str(r[6] or "").lower() else empty).append(r[0]); continue
    # compare only what was asked and answered; the page answer always counts
    same = got[0] == exp[0] and all(e is None or g is None or g == e for g, e in zip(got[1:], exp[1:])); done += 1; agree += same; g = "existing" if k["cls"] == "OK" else "flagged"; a, b = by.get(g, (0, 0)); by[g] = (a + same, b + 1)
    if not same: diff.append((r[0], r[1], r[2], "sheet: page/owner/tag =", got, "classification:", k["cls"], r[9] or ""))
print(f"answered {done} of {len(key)}; marked unverified by the author: {len(unver)} {unver}; empty rows: {empty}"); 
if done: print("agreement:", f"{agree}/{done}", "| by group:", {g: f"{a}/{b}" for g, (a, b) in by.items()}); [print("  differs:", *d) for d in diff]
