# B3 full study: PRE-REGISTRATION AMENDMENT v1.1 (written 2026-12-23, after generation started, before any reference was checked)

Status at time of writing: generation (generate_full.py) has been running for part of one day; no generated file has been parsed or looked up against any registry (check_full.py not yet run). This is stated so that a reader can judge the weight of these changes.

## A1. Gemini model id (deviation)
v1.0 said "one Gemini model, exact id recorded at run time". gemini-2.5-flash-lite returned 404 ("no longer available to new users"). The run uses `gemini-3.5-flash-lite` (thinking-capable; maxOutputTokens 2500, temperature 0.8, topP 0.95, seed per run). The first 10 failed requests of the dead id wrote no rows (logged in run_gemini.log).

## A2. H1 restricted to GitHub Actions
v1.0 claimed 15 generic + 15 third-party-tool prompts per registry. Only the GitHub Actions set has that split (inherited from the pilot: indices 0-14 generic, 15-29 niche). For Docker, Terraform and Go the task lists name third-party products in nearly every task, so no objective generic/tool split exists and none is invented after seeing data. H1 is therefore tested only for GitHub Actions. For Docker, Terraform and Go, differences between tasks are reported as exploratory (per-task rates, no generic/tool contrast).

## A3. Order of generation
Rows are generated seed-major and task-interleaved across the four registries (see generate_full.py), so any model that stops early (free-tier caps) covers all four registries evenly. Models run in this order: gemini (concurrently), qwen2.5-coder:3b, llama3.2:3b, gemma3:4b, phi4-mini, gpt-oss-20b (Groq, 100 requests/day cap, so it will be PARTIAL and is labelled so), qwen2.5-coder:7b.

## A4. Unit of analysis
Reference = unique (registry, normalised reference string) within one generation. Rates are reported per reference; confidence intervals come from a cluster bootstrap over tasks (generations of one task are one cluster), not from treating references as independent.

## A5. Class definitions (fixed)
For all registries: OK; OWNER_MISSING (namespace or account not found: claimable by an outsider under the registry rule in v1.0); NAME_MISSING (owner exists, repository/module/image not found: not claimable); version-level: TAG_MISSING (Docker tag), REF_MISSING (GitHub Actions ref). Excluded from denominators: OTHER_REGISTRY, UNCHECKED, AMBIGUOUS_LOCAL (single-name Docker image not found, likely a local build), NO_REF_PINNED, MALFORMED, placeholders. "Nonexistent" = OWNER_MISSING + NAME_MISSING. Stale versions are not counted as nonexistent.

## A6. Paper 2 tooling arm
Linters and scanners (actionlint, hadolint, tflint/terraform validate, go vet/`go mod`), plus a plain registry-lookup validator, are run on a random sample of up to 200 generations that contain at least one nonexistent or version-missing reference (60 GitHub Actions, 60 Docker, 40 Go, 40 Terraform), plus up to 120 generations with none (40/40/20/20); the smaller clean sample is chosen for cost (go mod tidy and terraform init download modules and providers) and is stated as a limit (sample drawn with a fixed seed 42 after checking). Metric: detection rate for each class by each tool, and the false-alarm rate on the clean sample. Tools are run offline wherever possible; installing them is a separate step and is logged.

## A7. Context window for local models (deviation, logged 2026-12-23, before any reference was checked)
The first 61 qwen2.5-coder:3b rows were generated with Ollama's default context (32,768 tokens), which pushed part of the model to CPU and made generation about 3x slower than the pilot. From row 62 of that model onward, and for all other local models, `num_ctx` is 4096. Prompts are under 100 tokens and outputs are capped at 900 tokens, so the context cap should not change the content of outputs, but numerical differences in a different memory layout can alter sampled text; the qwen3b rows are therefore tagged by position in generations_full.jsonl and the analysis can be repeated on rows after the change (sensitivity check to be reported).
The runner was restarted (run_all.sh) and resumes from the saved rows; Gemini runs separately in parallel (API only).
Correction, 2026-12-25: the change came after row 62, not 61. The last eight replies before it are 3 to 31 seconds apart, and the next one came after 73 seconds, which fits the restart. The analysis and Paper 1 use 62. With 61 instead, only the Terraform row of the sensitivity check changes: its pooled rate without the early replies is 17.9% instead of 17.1% (all replies: 18.9%).

## A8. Model set reduced (decided by Aksh, 2026-12-23, before any reference was checked)
Generation stops after gemma3:4b completes. phi4-mini, qwen2.5-coder:7b and gpt-oss-20b (Groq) are NOT run. Final model set: qwen2.5-coder:3b, llama3.2:3b, gemma3:4b (local, 240 each) and gemini-3.5-flash-lite (238 of 240). This replaces the 7-model design; all paper text must say four models, all small or inexpensive. Decision rules and classes are unchanged.

## Deviation log: code fix (2026-12-24, after check_full, before any result was read)
analyze_full.py crashed in the H3 permutation (numpy int passed to random.Random). Fixed by int(); no change to rules, classes or seeds.

## Deviation log: actionlint invocation bug (2026-12-24, found while sanity-checking tooling output, before interpretation)
actionlint was run without a file argument, and without a .git directory it exits 3 with "no project was found", so all 40+85 GitHub Actions runs produced no linting. The first tooling table for actionlint (0 detections, 40/40 non-zero exits) is therefore INVALID and discarded. Fix: pass .github/workflows/x.yml explicitly; GitHub Actions rows re-run on the same sample (same seed). Other tools unchanged.

## Deviation log: extraction audit (2026-12-25, AFTER the first results had been read)
An audit of the first check (check_full.py) against the raw replies found parsing faults. They were fixed in check_full_v2.py and every reference was classified again. The classes, the claimability rule and the lookup endpoints are unchanged. Because the first results had already been read, a reader should weigh these changes accordingly; the first version is kept in v1_before_extraction_fix/ and both sets of numbers are printed side by side at the end of results_v2.md.
- F1 Terraform blocks are read by matching braces. Version 1 skipped module blocks longer than 600 characters and one-line provider entries. A '//subdirectory' suffix is stripped and the base module is checked.
- F2 Terraform addresses follow Terraform's own form: a module source has three parts, a provider source has two (one part means hashicorp/<name>). Anything else is MALFORMED. Version 1 looked two-part module sources up as providers and counted them as missing; this is the main reason the Terraform rate fell.
- F3 Go references come from import declarations only. Version 1 took any quoted string that looked like host/path.
- F4 Go import paths that are not valid paths are MALFORMED.
- F5 More placeholder names are dropped ('your/', 'mycompany', 'mypackage' and similar). 'acme' is a placeholder only as an owner name.
- F6 'docker.io/' is Docker Hub, not another registry.
- F7 A transient failure of any lookup gives UNCHECKED. The audit found no case in which version 1 had turned one into a missing class.
- F8 Relative Terraform paths are LOCAL_PATH instead of OTHER_REGISTRY (both are excluded).
- F9 A Docker reference that does not fit Docker's reference grammar is MALFORMED (one case, 'FROM /app', which had been counted as existing).
- One-segment Go paths are looked up on the proxy like the others (one reference, go.sqlx, not found).
Effect, nonexistent / checked: Docker 35/398 to 36/400; Terraform 50/201 to 39/206; Go 98/573 to 93/565; GitHub Actions 113/626 unchanged. Effect, owner missing: Docker 5 to 5; Terraform 8 to 3; Go 12 to 12; GitHub Actions 22 to 22. 1,897 references in total, none unchecked.

## Deviation log: tooling arm rebuilt (2026-12-25, AFTER the first tooling results had been read)
The first tooling table (tooling_results.md, tooling_arm.py) is INVALID for `go mod tidy` and `terraform init` and is withdrawn. Faults:
- It counted a report only when the reference and a not-found message stood on the same line. Go prints the reason on the lines below the import path, and Terraform names the module by its label, not by its source. Real reports were therefore counted as silence.
- All code blocks of a reply were pasted into one file, which breaks Go and YAML replies that contain several files.
- docker-compose files were given to hadolint, which reads Dockerfiles only.
- The complete tool output was not saved, so the scoring could not be checked afterwards.
The new run (tooling_arm_v2.py) keeps the tools, caps and seed, writes each code block to its own file, gives hadolint Dockerfiles only, runs positive and negative controls first (tooling_v2/controls.json), saves every input and the complete output (tooling_v2/raw/), and is scored afterwards by tooling_score_v2.py. A missing reference counts as reported only when the tool prints an error about that reference; progress lines such as 'go: finding module for package X' never count.
Sample drawn: 283 files (Docker 31 with a missing reference and 40 without; GitHub Actions 60 and 40; Go 40 and 20; Terraform 32 and 20). Docker and Terraform fall below the planned 60 and 40 because no more eligible files exist.
Effect, missing references reported: go mod tidy 28 of 82 (withdrawn) to 83 of 84; terraform init 4 of 50 (withdrawn) to 34 of 39; hadolint and actionlint 0 in both versions. The conclusion for Go and Terraform is REVERSED compared with the first table.

## Tools named in v1.0 or A6 (status, 2026-12-25)
- tflint 0.66.0: run on 2026-12-25 on the same 52 Terraform files (download approved by Aksh; SHA-256 matched the digest published by GitHub). Default configuration, bundled Terraform rule set.
- `terraform validate`, `go build`, `go vet`: not run. `terraform init` and `go mod tidy` are the steps that resolve references; validate and build need them to succeed first.
- Dependabot-style pinning checks: not run. They need a hosted repository.
- "Plain registry-lookup validator": not reported as a tool. The ground truth of this study is itself a registry lookup, so its detection rate would be 100% by construction.

## Checks added after the results were read (post hoc, labelled so in the papers)
- second_method.py: every distinct flagged reference (290) and 160 existing controls looked up by a different route. This is automated and does NOT replace the author's hand check of a 10% sample, which is still outstanding.
- archive_check.py: Internet Archive captures of the missing names.
- audit/implied_providers.py: Terraform providers that a file uses without declaring a source.
- Owner names tested against the registries' own naming syntax; one count per repository and reply.
- analyze_extra.py, last section: how often the account name equals the repository, image or module name. Added on 2026-12-25 after reading a related study (arXiv 2607.07433) that describes this pattern. Counts only; no lookup was made.
- verify_shared_names.py: recomputes the number of names written by at least two models (Paper 1, Section 5.4).
