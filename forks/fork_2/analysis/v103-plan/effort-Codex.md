# Attempts on changed visits

All deltas use frozen v102 as the control. Higher counts visits with more attempts. Maximum is the largest increase on one visit. Cart and payment count locally rejected proposals. Sent counts actual calls. The primary panel and the comparison panel have separate denominators. Every positive increase accompanies a changed result. The [check](effort-Codex.py) requires identical contacts. A refusal can contain a nested cart read. Each such interval must contain exactly one read and its count cannot rise on a visit.

| Comparison | Changed | Higher | Maximum | Attempts Δ | Cart Δ | Payment Δ | Sent Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| blank | 5 | 5 | 2 | 8 | 0 | 8 | 0 |
| speaker | 5 | 5 | 2 | 8 | 0 | 8 | 0 |
| reports | 36 | 36 | 3 | 79 | 0 | 79 | 0 |
| condition | 37 | 21 | 3 | 44 | 0 | 44 | 0 |
| core | 83 | 67 | 3 | 139 | 0 | 139 | 0 |
| literal | 5 | 5 | 3 | 12 | 0 | 12 | 0 |
| pair | 15 | 5 | 3 | 12 | 0 | 12 | 0 |
| currency | 5 | 2 | 3 | 6 | 0 | 6 | 0 |
| priced | 108 | 79 | 3 | 169 | 0 | 169 | 0 |
| lock | 144 | 60 | 2 | 24 | 168 | 48 | -192 |
| wait | 48 | 32 | 3 | 72 | 0 | 72 | 0 |
| amount | 48 | 32 | 3 | 64 | 0 | 64 | 0 |
| later | 240 | 124 | 3 | 160 | 168 | 184 | -192 |
| scoped | 348 | 203 | 3 | 329 | 168 | 353 | -192 |
| primary | 320 | 168 | 3 | 372 | 0 | 372 | 0 |
