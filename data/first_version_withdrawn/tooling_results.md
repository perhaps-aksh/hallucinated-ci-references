# Tooling arm results (generated; not interpreted)

Per missing reference: 'mention' = tool output names the reference; 'identifies nonexistent' = that line says not found/unresolvable.

| registry | tool | kind | n refs | tool mentions ref | tool says nonexistent/unresolvable |
|---|---|---|---|---|---|
| docker | hadolint | owner missing | 2 | 0 | 0 |
| docker | hadolint | name missing | 23 | 0 | 0 |
| docker | hadolint | version missing | 29 | 0 | 0 |
| gha | actionlint | owner missing | 15 | 0 | 0 |
| gha | actionlint | name missing | 62 | 0 | 0 |
| gha | actionlint | version missing | 8 | 0 | 0 |
| go | go mod tidy | owner missing | 12 | 9 | 6 |
| go | go mod tidy | name missing | 70 | 46 | 22 |
| terraform | terraform init | owner missing | 8 | 7 | 2 |
| terraform | terraform init | name missing | 42 | 16 | 2 |

## False-alarm check on clean generations (tool exit code non-zero)

| registry | tool | clean gens | non-zero exit | any not-found message |
|---|---|---|---|---|
| docker | hadolint | 22 | 15 | 0 |
| gha | actionlint | 40 | 27 | 0 |
| go | go mod tidy | 20 | 2 | 0 |
| terraform | terraform init | 20 | 6 | 1 |

(GitHub Actions rows re-run after the actionlint invocation fix; see deviation log.)
