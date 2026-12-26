# Second-method check (automated, post hoc; not the author's hand check)

| registry | class in check_full_v2 | distinct refs | agree | disagree | no answer |
|---|---|---|---|---|---|
| docker | OWNER_MISSING | 5 | 5 | 0 | 0 |
| docker | NAME_MISSING | 24 | 24 | 0 | 0 |
| docker | TAG_MISSING | 22 | 22 | 0 | 0 |
| docker | OK (control sample) | 40 | 39 | 1 | 0 |
| terraform | OWNER_MISSING | 2 | 2 | 0 | 0 |
| terraform | NAME_MISSING | 31 | 31 | 0 | 0 |
| terraform | OK (control sample) | 40 | 40 | 0 | 0 |
| go | OWNER_MISSING | 11 | 11 | 0 | 0 |
| go | NAME_MISSING | 76 | 73 | 3 | 0 |
| go | OK (control sample) | 40 | 40 | 0 | 0 |
| gha | OWNER_MISSING | 21 | 21 | 0 | 0 |
| gha | NAME_MISSING | 85 | 85 | 0 | 0 |
| gha | REF_MISSING | 13 | 13 | 0 | 0 |
| gha | OK (control sample) | 40 | 40 | 0 | 0 |

Disagreements and non-answers:
- go|import|k8s.io/controller-runtime/pkg/client/apiutil (NAME_MISSING): {'go_get': 200, 'meta': True}
- go|import|k8s.io/controller-runtime/pkg/log (NAME_MISSING): {'go_get': 200, 'meta': True}
- go|import|k8s.io/controller-runtime/pkg/log/zap (NAME_MISSING): {'go_get': 200, 'meta': True}
- docker|from|/app (OK): {'tags_list': 401, 'manifest': 401}