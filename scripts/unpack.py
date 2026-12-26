"""Rebuilds the flat folder that the scripts expect from this release package.
Usage: python scripts/unpack.py <empty target folder>"""
import os, shutil, sys, glob
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = sys.argv[1]; os.makedirs(T, exist_ok=True)
assert not os.listdir(T), "the target folder is not empty"
def cp(a, b): os.makedirs(os.path.dirname(os.path.join(T, b)) or T, exist_ok=True); shutil.copy2(os.path.join(R, a), os.path.join(T, b))
cp("prompts.json", "prompts.json"); cp("data/replies.jsonl", "generations_full.jsonl"); cp("data/references_v2.json", "classified_v2.json"); cp("data/lookups_v2.json", "cache_full_v2.json")
for f in ("dropped_v2.json", "second_method.json", "archive_check.json"): cp("data/" + f, f)
for f in ("implied_providers.json", "go_proxy_check.json"): cp("data/" + f, "audit/" + f)
for a, b in (("data/first_version_withdrawn", "v1_before_extraction_fix"), ("tooling", "tooling_v2"), ("tooling/raw", "tooling_v2/raw"), ("tooling/raw_tflint", "tooling_v2/raw_tflint"), ("scripts", "."), ("protocol", ".")):
    for f in glob.glob(os.path.join(R, a, "*")):
        if os.path.isfile(f): cp(os.path.relpath(f, R), os.path.join(b, os.path.basename(f)))
print("unpacked to", T)
