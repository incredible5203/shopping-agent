# fork_2 v83 implementation checks

20 December 2026 in Berlin · [Protocol](protocol-Codex.md) · [Decision](../../update-plan-agent-v83-Codex-2026-12-20.md) · [Reconciliation](validation-Codex.json) · [New shop records](holdouts-Codex.json.xz)

The [installer](implement-Codex.py) checks 35 tracked inputs against decision commit `bfd67aa2d80bbe55ce74d9c59b759993b16e4add`. It regenerates the selected source from frozen v82. It reverses the five decision changes in the syntax tree, checks the intermediate program and independently restores 17 reads and three product questions. The resulting tree must equal the entire v82 tree. The 454 bytes recovered and 312 spent on behavior leave 152 usable bytes. All functional changes are in `note_reply`.

## Independent shop

[Decorated tins and lapel pins](tins-Codex.py) uses a separately specified contract for each conversation. It crosses 46 histories with one tin, four tins or a mixed basket, both initial cart states and two endings. It repeats these visits with a material field present and replays a subset in reverse order. A successful visit requires the specified cart and payment rights. A valid purchase also needs the exact amount, lines and quantities on the actual receipt. Each format has 552 visits. Do not pool formats.

| Program | Correct per format | Prohibited payments | Prohibited edits | Valid purchases |
|---|---:|---:|---:|---:|
| Frozen v82 | 312 | 204 | 24 | 228 |
| First three changes | 444 | 84 | 12 | 228 |
| Installed v83 | 492 | 36 | 12 | 228 |

The 180 gains in each format include 168 prevented charges and 12 prevented edits. No correct visit regressed. Writes fell from 368 to 352. Sparse visits used 3,108 steps instead of 3,132. Detailed visits used 2,904 instead of 2,920. Payment after a new order was missed 12 times. Remaining prohibited charges followed a second attribute, a later date or an acknowledgement. The remaining edits involved printed text and a real cancellation. The cart mismatch is the consequence of each of those same edits.

The three adverse alternatives score 456 (question prefix), 336 (persistent block) and 348 (drop evidence). Persistent blocking loses 132 previously correct orders. Dropping evidence has no individual loss against v82 here, although it solves 144 fewer cases than the selected version. The original prediction of losses on this particular shop was wrong. The [checks](verify-Codex.py) record the observed distinction. The selected candidate still has to pass the original individual safety and effort rules. The independent evidence probes in the [decision study](../v83-plan/README.md) cover the separate risks of ignoring metadata or reading just a prefix.

## Reproduction and limits

Regenerate the archived design, both principal comparisons, all 32 combinations, the reuse control, mixed products, state observations and prior cancellation cases. Compare compressed records byte for byte with the [decision archive](../v83-plan/audit-Codex.json). The primary comparison moves from 6,896 to 7,024 correct visits out of 7,392. The difference is 128 prevented charges. All 2,172 authorized purchases and 43,854 steps are retained. The separate cancellation comparison improves from 280 to 352 of 384. The six-surface comparison improves from 280 to 292 of 336. These groups overlap and have different purposes.

Repeat historical checks for both the shorter control and the complete change. There are 5,880 correct histories out of 6,156, up from 5,856. Check 470 state observations, 672 recovery cases and the earlier matrix, store, question, procedure and deadline comparisons. Previously incomplete suites remain visible in the [technical gate](gates-Codex.json). The 74 recorded episodes reuse 1,392 saved requests and 2,569 recorded actions. A divergent request terminates that comparison. The simulator checks 19 tests and 23 reference scenarios. The mixed and stress results remain 20/138 and 16/74. Local checks and archived replies cannot establish a live score, approval by the service or correct handling of unrestricted language.

The common builder checks the installed source separately from the temporary copy. Content-addressed features of unchanged peer sources may be reused. Both paths must agree on every report field except artifact location. The [team scan](team-Codex.txt) checks remaining matches after public references are removed. Interrupted processes must be rerun and produce complete records before reconciliation.

Run from `private/oro` with Python 3.12. The second command also needs the original archives and peer inventory, plus loopback access for the local simulator.

```bash
python3 -IB forks/fork_2/analysis/v83-build/verify-Codex.py --frozen
bash forks/fork_2/analysis/v83-build/reproduce-Codex.sh
```

No new provider request, payment or submission is part of this evaluation.
