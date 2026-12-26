# Tooling arm v2 (scored from saved raw outputs by tooling_score_v2.py)

Files: 283; tool runs: 335 (tflint was run on the same Terraform files as terraform init)

## Missing references the tool could see, and whether it reported them

| registry, tool | what is missing | references | reported | share | Wilson 95% CI |
|---|---|---|---|---|---|
| Docker, hadolint | name | 12 | 0 | 0% | 0-24% |
| Docker, hadolint | tag or ref | 19 | 0 | 0% | 0-17% |
| Docker, hadolint | all | 31 | 0 | 0% | 0-11% |
| GitHub Actions, actionlint | owner | 17 | 0 | 0% | 0-18% |
| GitHub Actions, actionlint | name | 60 | 0 | 0% | 0-6% |
| GitHub Actions, actionlint | tag or ref | 7 | 0 | 0% | 0-35% |
| GitHub Actions, actionlint | all | 84 | 0 | 0% | 0-4% |
| Terraform, tflint | owner | 3 | 0 | 0% | 0-56% |
| Terraform, tflint | name | 36 | 0 | 0% | 0-10% |
| Terraform, tflint | all | 39 | 0 | 0% | 0-9% |
| Go, go mod tidy | owner | 10 | 10 | 100% | 72-100% |
| Go, go mod tidy | name | 74 | 73 | 99% | 93-100% |
| Go, go mod tidy | all | 84 | 83 | 99% | 94-100% |
| Terraform, terraform init | owner | 3 | 3 | 100% | 44-100% |
| Terraform, terraform init | name | 36 | 31 | 86% | 71-94% |
| Terraform, terraform init | all | 39 | 34 | 87% | 73-94% |

## File level

| registry, tool | files with a missing reference | at least one reported | all reported | exit code 0 | file could not be parsed |
|---|---|---|---|---|---|
| Docker, hadolint | 31 | 0 (0-11%) | 0 | 9 | 1 |
| GitHub Actions, actionlint | 60 | 0 (0-6%) | 0 | 2 | 1 |
| Terraform, tflint | 32 | 0 (0-11%) | 0 | 3 | 4 |
| Go, go mod tidy | 40 | 39 (87-100%) | 39 | 0 | 0 |
| Terraform, terraform init | 32 | 28 (72-95%) | 28 | 0 | 0 |

## Files in which every reference exists

| registry, tool | files | exit code not 0 | reference reported as missing | details |
|---|---|---|---|---|
| Docker, hadolint | 40 | 29 | 0 |  |
| GitHub Actions, actionlint | 40 | 25 | 0 |  |
| Terraform, tflint | 20 | 11 | 0 |  |
| Go, go mod tidy | 20 | 3 | 3 | ('github.com/cloudflare/quic-go', 'other'); ('github.com/jinzhu/gorm/driver/sqlite', 'package not in an existing module'); ('github.com/lucas-clemente/quic-go', 'other') |
| Terraform, terraform init | 20 | 3 | 1 | ('Failed to query available provider packages', 'Could not retrieve the list of available versions for provider hashicorp/confluent: provider registry registry.terraform.io does not have a provider named regis') |

Wording of the Go reports: {'only a failed git request for a username, plus the hint to check the import path': 32, 'says it cannot find a module (git asks for a username)': 39, 'says it cannot find a module': 12}

Go: further imports reported although the repository exists: {'other': 6, 'package not in an existing module': 17} in 11 files

Not reported (Go, Terraform):
- go llama3.2:3b task 17 seed 1: github.com/nats-io/nats-streaming (import, name) | other errors: 
- terraform gemma3:4b task 13 seed 1: confluentinc/confluent-cloud (provider, name) | other errors: Argument or block definition required; Invalid provider local name; Terraform encountered problems during initialisation, including problems
- terraform gemma3:4b task 21 seed 1: bitnami/helm (provider, name) | other errors: Invalid registry module source address
- terraform gemma3:4b task 21 seed 2: bitnami/helm (provider, name) | other errors: Terraform encountered problems during initialisation, including problems; Unsupported argument
- terraform qwen2.5-coder:3b task 24 seed 1: registry.terraform.io/snowflake-labs/snowflake/role (module, name) | other errors: Invalid version constraint
- terraform qwen2.5-coder:3b task 24 seed 1: registry.terraform.io/snowflake-labs/snowflake/warehouse (module, name) | other errors: Invalid version constraint

hadolint/actionlint lines that contain the name of a missing reference for another reason: 0
