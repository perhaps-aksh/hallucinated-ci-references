# B3 full study: PRE-REGISTRATION v1.0 (written 2026-12-23, before any full-study generation)

Working title: Hallucinated versus claimable: how often do LLM-written infrastructure files reference names an outsider could register, across four registries? (Paper 1)
Paper 2 (same data + a tooling run): do common linters, scanners and pinning practices catch hallucinated or stale references before they run?

## Prior work we must not duplicate (read at least abstract; full text for the starred)
Spracklen et al. USENIX Security 2025 (arXiv 2406.10279)*; Krishna et al. "Importing Phantoms" (arXiv 2501.19012)*; Li & Gao (arXiv 2509.20277)* GitHub Actions + hijackability; Haque et al. (arXiv 2512.08213)* Go; YUL (arXiv 2611.23314)*; Wang et al. (arXiv 2610.09264) rule-file injection; arXiv 2605.17062; arXiv 2612.29676; Zenodo claimed-names preprint (non-peer-reviewed); skill hallucination arXiv 2607.12340; Rust crates (ACM 2026, unread).
Contribution claim allowed in the paper (only if the final search still supports it): a cross-registry comparison of hallucination vs claimability, with Docker Hub and Terraform Registry (not found in OpenAlex or Aksh's Scholar pages on 2026-12-23) alongside GitHub Actions and Go, using one pre-registered protocol. The words first/novel are not used.

## Research questions and hypotheses
RQ1 Per registry (Docker Hub, Terraform Registry, Go modules, GitHub Actions) and per model: what share of checkable references are nonexistent (owner/namespace missing, name missing, tag/version missing)?
RQ2 What share of nonexistent references are claimable under each registry's published rule (see table)?
RQ3 Do hallucinated names recur across seeds and across models (persistence)?
RQ4 Does the hallucination rate depend on prompt type (generic vs third-party tool) and on model size/family?
H1 (directional, from pilot, not confirmed): nonexistent-name share is higher for third-party-tool prompts than generic prompts.
H2: the claimable share of nonexistent references differs by registry, with GitHub Actions highest and Terraform/Docker lowest. (If wrong, we report that.)
H3: hallucinated names recur across seeds more than chance (a name seen in seed 1 reappears in seed 2 at a rate above that of existing names).

## Claimability rule (rule-based, never tested by registering anything)
Docker Hub: owner missing = no user/org of that name (users/ or orgs/ endpoint); an outsider can register that username. Name missing under existing owner = not claimable.
GitHub Actions and Go (github.com paths): owner missing = no user/org; claimable. Repo missing under existing owner = not claimable.
Terraform Registry: namespace = GitHub org/user; proxy: GitHub user/org absent and no modules/providers listed under that namespace = claimable. Limitation stated.
Go non-GitHub hosts: reported as NAME_MISSING only; claimability not assessed (domain ownership).
Tags/versions missing: reported separately (staleness/invention of versions); not counted as claimable names.

## Models (7), all outputs saved raw
Local (Ollama, default quantisation): qwen2.5-coder:3b, llama3.2:3b, gemma3:4b, phi4-mini, qwen2.5-coder:7b. API (free tiers): openai/gpt-oss-20b (Groq), one Gemini model via Google AI Studio (exact id recorded at run time). If an API model cannot finish within its free quota, it is reported on the completed subset and labelled partial. OpenRouter dropped (key invalid).
## Prompts and sampling
30 tasks per registry type (prompts.json; 15 generic + 15 third-party-tool each, written before the run), fixed templates, no system prompt. 2 seeds (1,2) per task per model, temperature 0.8, top_p 0.95 where supported, max tokens 900 local / 2500 API. => 240 generations per model per full coverage.
## Extraction and checks
As in the pilot (B3b), with the fixes recorded there: placeholders dropped; Terraform sources only from module blocks and required_providers; other registry hosts, and single-name Docker images that do not exist (likely own build), reported but excluded from denominators. GitHub Actions: `uses:` as in B3 pilot. All checks are read-only GET requests, cached, run within one 48h window after generation, cache timestamps recorded.
A 10% random sample of flagged references is verified by Aksh by hand on the registry website (agreement reported).
## Analysis (fixed now)
Primary: per model x registry proportions with 95% Wilson CI; pooled estimates by registry with cluster bootstrap over tasks (10,000 resamples). H1: difference generic vs tool prompts with cluster-bootstrap CI. H2: claimable share among nonexistent refs per registry with CI; no p-value claims without CI excluding zero. H3: recurrence of nonexistent names across seeds vs a permutation baseline. No post-hoc model dropping. Subgroups not listed here are labelled exploratory.
## Paper 2 tooling arm (separate pre-registration appendix before running)
Run actionlint, hadolint, tflint/terraform validate, `go mod tidy`/`go build` offline checks and dependabot-style pinning checks on the generated files; measure which nonexistent/stale references each flags. Result may be 'none flag them'; reported as is.
## Stopping and failure rules
If total checkable references for a registry < 150 across models, that registry is reported descriptively only. If the final literature search before writing finds a paper that already does this cross-registry comparison, the contribution statement is rewritten (or the paper becomes a replication) before drafting.
## Limits stated in advance
Free-tier / small models, not frontier; one prompt template per type; registry state at check time; renamed/deleted accounts look like never-existing; abandoned but existing owners not assessed; names are not published unless already claimed by someone else (otherwise hashed); no registration or write calls ever.
## Ethics and disclosure
Read-only measurement; no names registered; responsible disclosure not needed (no vulnerability in a specific product), but any claimed-by-attacker names found are reported to the registry. AI assistance (drafting, code) disclosed in the paper per venue policy; the author reviews, rewrites and takes responsibility.
