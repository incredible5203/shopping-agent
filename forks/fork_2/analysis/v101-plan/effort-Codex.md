# Attempts on changed visits

All deltas use frozen v100 as the control. Higher counts visits with more attempts. Maximum is the largest increase on one visit. Cart and payment count locally rejected proposals. Sent counts actual calls. The primary panel and the comparison panel have separate denominators. Every positive increase accompanies a changed result. The [check](effort-Codex.py) requires identical contacts. A refusal can contain a nested cart read. Each such interval must contain exactly one read and its count cannot rise on a visit. The combined comparison contains three such reads on each side.

| Comparison | Changed | Higher | Maximum | Attempts Δ | Cart Δ | Payment Δ | Sent Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
| revision | 241 | 145 | 3 | 290 | 0 | 290 | 0 |
| protect | 90 | 23 | 3 | 27 | 63 | 16 | -52 |
| failed | 60 | 14 | 3 | 15 | 42 | 8 | -35 |
| protected | 150 | 37 | 3 | 42 | 105 | 24 | -87 |
| combined | 391 | 182 | 3 | 332 | 105 | 314 | -87 |
| primary | 368 | 224 | 3 | 448 | 0 | 448 | 0 |
