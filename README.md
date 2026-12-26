# Release package: nonexistent references in LLM-written Docker, Terraform, Go and GitHub Actions files

Status: published on 26 December 2026 by Chitraksh Kumar. Code is under the MIT licence (`LICENSE`); data, text and figures are under CC BY 4.0 (`LICENSE-DATA.txt`). `NOTICE.md` says which licence covers which files and summarises the terms of the four models whose replies are included.

The data belong to two manuscripts: "Hallucinated or claimable?" (Paper 1) and "Do the usual checks report references that do not exist?" (Paper 2). Both are unpublished drafts.

## Contents

| Path | What it is |
|---|---|
| `protocol/` | the protocol of 23 December 2026 and the amendment with every deviation |
| `prompts.json` | 30 tasks for each of the four registries |
| `data/replies.jsonl` | the 956 model replies (model, registry, task `pi`, seed, text, time) |
| `data/references_v2.json`, `.csv` | the 1,897 extracted references with their class |
| `data/lookups_v2.json` | every registry request with its HTTP status and time |
| `data/dropped_v2.json` | references dropped as obvious placeholders |
| `data/second_method.json`, `data/archive_check.json` | the second lookup and the Internet Archive check |
| `data/first_version_withdrawn/` | the first classification and the first tool results; **both contain known errors**, see the amendment |
| `tooling/` | tool runs of Paper 2: sample, controls, complete outputs (`raw/`, `raw_tflint/`) and scores |
| `results/` | generated tables and figures; `results_extra.md` is exploratory |
| `scripts/` | all scripts; `scripts/audit/` holds the checks that led to the corrections |

## Classes

`OK` the name resolves. `OWNER_MISSING` no such account or namespace. `NAME_MISSING` the owner exists, the repository, module or image does not. `TAG_MISSING`, `REF_MISSING` the name exists, the tag or Git ref does not. "Nonexistent" means `OWNER_MISSING` plus `NAME_MISSING`. Not in the denominators: `OTHER_REGISTRY`, `MALFORMED`, `AMBIGUOUS_LOCAL`, `NO_REF_PINNED`.

## What is masked

- Owner names that were missing at the time of the lookup, and that the registry's syntax would allow, are replaced by `free` and ten hexadecimal digits of a keyed hash. The same owner always gets the same mask. The key is not in this package.
- The masking is a precaution, not a guarantee. The models and prompts are public, and the rest of a reference can hint at the owner.
- Names in parts of the replies that were not extracted (comments, shell commands, other registries) were not looked up and are not masked.
- Local paths are replaced by `<HOME>`, `<PROJECT>` and `<TMP>`. To run a script, put your own paths there.

**Do not register any name you find here.** All lookups in this study were read-only.

## Running it again

Python 3 with `requests`, `numpy` and `matplotlib`. The scripts expect one flat folder: `python scripts/unpack.py <empty folder>` rebuilds it from this package. The order is `generate_full.py`, `check_full_v2.py`, `analyze_v2.py`, `second_method.py`, `archive_check.py`, `analyze_extra.py`; for Paper 2 `tooling_arm_v2.py`, `tooling_tflint.py`, `tooling_score_v2.py`. Generation needs Ollama and a Google AI Studio key, the lookups need the `gh` command line tool with a login. `analyze_v2.py`, `analyze_extra.py` and `tooling_score_v2.py` were run on an unpacked copy of this package and gave the same tables as the originals. New lookups of masked names would fail. The registries change, so new lookups will not give identical results.

An AI assistant wrote the scripts and ran them for the author.

## How to cite

Chitraksh Kumar (2026). Release package for "Hallucinated or claimable? Nonexistent references in LLM-written Docker, Terraform, Go and GitHub Actions files". https://github.com/perhaps-aksh/hallucinated-ci-references

## Licence

Code: MIT (`LICENSE`). Data, text and figures: CC BY 4.0 (`LICENSE-DATA.txt`). Details and the terms of the four models: `NOTICE.md`.
