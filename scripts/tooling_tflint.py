"""tflint on the same Terraform inputs as tooling_arm_v2.py (tflint is named in amendment A6 and had not been run before).
Default configuration, bundled Terraform rule set, no network use. The complete output is saved; scoring is done by tooling_score_v2.py.
Re-running skips files that are already done."""
import json, os, glob, shutil, subprocess, sys, tempfile, time
sys.stdout.reconfigure(encoding="utf-8")
D = os.path.dirname(os.path.abspath(__file__)).replace("\\", "/"); O = D + "/tooling_v2/raw_tflint"; os.makedirs(O, exist_ok=True)
TFL = D + "/tools/tflint/tflint.exe"; Z = "zz-nonexistent-owner-b3-control"
def run(files):
    wd = tempfile.mkdtemp(prefix="b3tfl_").replace("\\", "/"); t0 = time.time()
    try:
        for fn, c in files: open(f"{wd}/{fn}", "w", encoding="utf-8", newline="\n").write(c)
        p = subprocess.run([TFL, "--no-color"], cwd=wd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        return p.returncode, (p.stdout or "") + (p.stderr or ""), round(time.time() - t0, 1)
    finally: shutil.rmtree(wd, ignore_errors=True)
RP = 'terraform {\n  required_version = ">= 1.0"\n  required_providers {\n    %s = {\n      source  = "%s"\n      version = "~> 1.0"\n    }\n  }\n}\n'
CONTROLS = {"tflint_module_owner_missing": f'module "web" {{\n  source  = "{Z}/vpc/aws"\n  version = "1.0.0"\n}}\n', "tflint_provider_missing": RP % ("x", "hashicorp/nonexistentb3control") + 'provider "x" {}\n',
            "tflint_clean": RP % ("random", "hashicorp/random") + 'resource "random_id" "a" {\n  byte_length = 4\n}\n', "tflint_tool_works": 'variable "unused" {}\nmodule "web" {\n  source = "terraform-aws-modules/vpc/aws"\n}\n'}
ctl = {n: dict(zip(("rc", "output", "seconds"), run([("main.tf", c)])), input=c) for n, c in CONTROLS.items()}
json.dump(ctl, open(D + "/tooling_v2/controls_tflint.json", "w", encoding="utf-8"), indent=1)
for n, v in ctl.items(): print("control", n, "rc", v["rc"], "|", " / ".join(l for l in v["output"].split("\n") if l.startswith(("Warning", "Error", "Notice")))[:300])
done = 0
for f in sorted(glob.glob(D + "/tooling_v2/raw/terraform_*.json")):
    p = O + "/" + os.path.basename(f)
    if os.path.exists(p): continue
    x = json.load(open(f, encoding="utf-8")); rc, o, s = run(x["files"]); json.dump(dict(x, rc=rc, output=o, seconds=s), open(p, "w", encoding="utf-8"), indent=1); done += 1
print("ran", done, "| saved", len(glob.glob(O + "/*.json")), "of", len(glob.glob(D + "/tooling_v2/raw/terraform_*.json")), "Terraform inputs available")
