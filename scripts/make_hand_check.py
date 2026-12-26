"""Prepares the author's hand check that the protocol asks for: a random 10% of the distinct flagged references (29 of 290) plus 11 existing ones,
mixed, without the expected answer. Writes Hand_check_sheet.xlsx and hand_check_key_DO_NOT_OPEN.json. The 11 existing references are an addition to
the protocol: with flagged ones only, the right answer would always be 'missing'."""
import json, os, random, sys
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
sys.stdout.reconfigure(encoding="utf-8")
E = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/") + "/"; OUT = E + "Hand_check_sheet.xlsx"
if os.path.exists(OUT) and "--force" not in sys.argv: sys.exit("Hand_check_sheet.xlsx exists already; it may contain the author's answers. Use --force to overwrite.")
sm = json.load(open(E + "second_method.json", encoding="utf-8")); rng = random.Random(20261225)
fl = sorted(k for k, v in sm.items() if v["cls"] != "OK"); ok = sorted(k for k, v in sm.items() if v["cls"] == "OK" and not k.split("|", 2)[2].startswith("/"))
pick = rng.sample(fl, round(len(fl) * .10)) + rng.sample(ok, 11); rng.shuffle(pick)
ROOT = {(r["type"], r["kind"], r["ref"]): r["root"] for r in json.load(open(E + "classified_v2.json", encoding="utf-8"))}
NAME = {"docker": "Docker Hub", "terraform": "Terraform Registry", "go": "Go modules", "gha": "GitHub Actions"}
def links(k):
    t, kind, ref = k.split("|", 2)
    if t == "docker":
        r = ref[10:] if ref.startswith("docker.io/") else ref; r = r.split("@")[0]; base, _, tag = r.partition(":"); base = base[8:] if base.startswith("library/") else base
        page = f"https://hub.docker.com/r/{base}" if "/" in base else f"https://hub.docker.com/_/{base}"
        return page, f"https://hub.docker.com/u/{base.split('/')[0]}" if "/" in base else "(official image, no owner page)", (f"{page}/tags?name={tag}" if tag else "")
    if t == "terraform": p = ref.split("//")[0].split("/"); p = p[1:] if "." in p[0] else p; return (f"https://registry.terraform.io/modules/{'/'.join(p[:3])}" if kind == "module" else f"https://registry.terraform.io/providers/{'/'.join(p[:2])}"), f"https://github.com/{p[0]}", ""
    if t == "go": root = ROOT.get((t, kind, ref), ref); p = root.split("/"); g = p[0] == "github.com"; return (f"https://github.com/{'/'.join(p[1:3])}" if g else f"https://pkg.go.dev/{root}"), (f"https://github.com/{p[1]}" if g else "(not on GitHub: leave the owner column empty)"), ""
    a, _, v = ref.partition("@"); p = a.split("/"); return f"https://github.com/{'/'.join(p[:2])}", f"https://github.com/{p[0]}", (f"https://github.com/{'/'.join(p[:2])}/tree/{v}" if v else "")
wb = Workbook(); ws = wb.active; ws.title = "Hand check"
ws.append(["No.", "Registry", "Reference as written by the model", "Page to open", "Owner page to open", "Tag or version page", "Does the page exist? (yes/no)", "Does the owner exist? (yes/no)", "Does the tag or version exist? (yes/no, empty if there is no link)", "Comment"])
key = {}
for n, k in enumerate(pick, 1):
    t, kind, ref = k.split("|", 2); a, b, c = links(k); ws.append([n, NAME[t], ref, a, b, c, None, None, None, None]); key[n] = {"key": k, "cls": sm[k]["cls"]}
    for col, u in ((4, a), (5, b), (6, c)):
        if u.startswith("http"): x = ws.cell(n + 1, col); x.hyperlink = u; x.font = Font(color="0563C1", underline="single")
for c in ws[1]: c.font = Font(bold=True); c.alignment = Alignment(wrap_text=True, vertical="top"); c.fill = PatternFill("solid", fgColor="E7E2D6")
for col, w in zip("ABCDEFGHIJ", (6, 18, 44, 48, 38, 48, 16, 16, 24, 30)): ws.column_dimensions[col].width = w
ws.freeze_panes = "D2"; dv = DataValidation(type="list", formula1='"yes,no"', allow_blank=True); ws.add_data_validation(dv); dv.add(f"G2:I{len(pick) + 1}")
i = wb.create_sheet("How to fill in")
for l in ["Open the links and answer only what you see on the page. Do not look at the analysis files while you do this.", "Page exists: 'no' if the website says 404 or not found.", "Owner exists: 'no' if the owner page says 404 or not found.", "If the page exists only after a redirect to another name, answer 'yes' and write the new name in the comment.",
          "For Go the question is whether the module (the repository) exists, not the package inside it. The link already points to the module.", "pkg.go.dev may offer to fetch a module it does not know; if it then says it could not be found, the answer is 'no'.", "Some references exist and some do not. The mix is not written here on purpose.", "Only open the pages. Never register a missing name.", "When you are done, run: uv run --with openpyxl python score_hand_check.py"]: i.append([l])
i.column_dimensions["A"].width = 120; wb.save(OUT); json.dump(key, open(E + "hand_check_key_DO_NOT_OPEN.json", "w", encoding="utf-8"), indent=1)
print("rows", len(pick), "| flagged pool", len(fl), "| existing pool", len(ok), "| per registry", {NAME[t]: sum(k.startswith(t + "|") for k in pick) for t in NAME})
