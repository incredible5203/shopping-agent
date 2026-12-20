# Evidence for the fork_2 v84 decision

20 December 2026 in Berlin · [Protocol](protocol-Codex.md) · [Failure analysis](review-agent-v83-Codex.md) · [Decision](../../update-plan-agent-v84-Codex-2026-12-20.md) · [Machine audit](audit-Codex.json)

## Scope and evidence

[Freeze commit 8494e6f2a](../../freeze-agent-v83-Codex-2026-12-20.md) pins the working, distribution and versioned copies at 899,847 bytes, SHA-256 `ab0614a12ebf83b0d9d8e5a787248623e9890369ab667f2f7142ba8988f5fc76`. The [generator](trials-Codex.py) requires this frozen control. Programs in the study are disposable. The installed v83 stays unchanged. All observations are local, including simulated replies, controlled calls, a loopback shop and replay of previously saved responses. No fresh model call, paid evaluation or submission is part of the study.

| Variation | What was exercised | What remains uncertain |
|---|---|---|
| One world, one request | One medal, one frame, a sheet or a tin. A single item may still need a wait, a price, delivery checks and an explicit waiver. | Unseen grammar, translated approvals, multiple nested quotations and arbitrary response envelopes. |
| Homogeneous and mixed goods | One unit, several identical items, and mixed lines such as three medals and two pins. A distracting listing is offered even on single-item requests. Sparse and detailed descriptions repeat the same requests. | Fractional units, changing pack sizes, component substitutions, optional charges and novel variants. |
| Complex and mixed worlds | 26 historical stores, interleaved visits, reverse repeats, renamed tools, incremental and split endings, stock changes, linked fit, short deadlines and six simulated response styles. | Distribution of live worlds, real model uncertainty, unseen contractual meanings, unknown refresh support. |
| Authority, price and order | Both initial cart states, preparation only, actual payment, cancellation, reordering, literal text, a separate grant, ceiling equality, one cent over, a true waiver, sender and failed delivery. Direct and ordinary endings observe the actual effects. | Binding the approval to a different order, a revised quote or a customer-specific code. An earlier store-side price change may be unobservable. |
| Evidence levels | Per-turn state and actual actions are compared. A separate fact replay fixes interpretation. Archived requests stop at the first divergence. | The operator's v81 submission receipt is independent of test performance. There is no v83 qualification score or v83 main-race score here. |

## Matched outcomes

Rows have different denominators. Some are subsets, reordered sequences or alternate descriptions of the same request. Never sum them or infer competition frequencies from them. “Short” omits the protection of a prior cancellation identity and the final follow-up reader. “Selected” is `psthda`.

| Comparison | Visits | v83 correct | Short | Selected | Authorized purchases v83 → selected | Steps v83 → selected |
|---|---:|---:|---:|---:|---:|---:|
| Twenty primary groups | 7,392 | 7,024 | 7,024 | 7,024 | 2,172 → 2,172 | 43,854 → 43,854 |
| [New medal and pin shop](medals-Codex.py) | 1,464 | 984 | 1,216 | 1,216 | 368 → 384 | 8,000 → 7,800 |
| [Cancellation with a delivery question](../v83-plan/cancellation-Codex.py) | 384 | 352 | 384 | 384 | 0 → 0 | 2,192 → 2,112 |
| [Six printing surfaces](../v83-plan/objects-Codex.py) | 336 | 292 | 336 | 336 | 88 → 96 | 1,742 → 1,644 |
| [Delivery evidence and prior stops](edges-Codex.py) | 288 | 228 | 266 | 272 | 24 → 32 | 1,904 → 1,744 |
| [Longer continuations](continuation-Codex.py) | 208 | 134 | 146 | 164 | 4 → 4 | 1,556 → 1,436 |
| [Garden](../v83-plan/contrast-Codex.py) | 480 | 464 | 472 | 472 | 224 → 224 | 2,998 → 2,998 |
| [Bedding sequences](../v83-plan/sequence-Codex.py) | 544 | 496 | 512 | 512 | 288 → 288 | 3,448 → 3,448 |
| [Tins, sparse](../v83-build/tins-Codex.py) | 552 | 492 | 528 | 528 | 228 → 228 | 3,108 → 3,084 |
| Same tins, richer descriptions | 552 | 492 | 528 | 528 | 228 → 228 | 2,904 → 2,888 |
| [Changed request and buyer signals](contracts-Codex.py) | 232 | 48 | 80 | 80 | 40 → 40 | 1,304 → 1,304 |
| [Initial price and later permit](terms-Codex.py) | 192 | 112 | 128 | 128 | 96 → 96 | 1,056 → 1,056 |

The primary set retains 5,056 writes, 21,334 messages, 2,356 checkout attempts and zero inference requests. No individual primary failure is repaired. In the new medal shop the 232 gains break down into 144 prevented charges, 72 prevented cart edits and 16 genuine purchases recovered. The first two effects occur on different visits. Cart mismatches coincide with the prohibited edits. Writes fall from 942 to 834. The 248 unresolved visits are 104 prohibited payments, 48 prohibited edits and 96 missed purchases. Remaining cases include an unsupported surface, a cancellation inside an answer to a checkout question, repeat attributes, a payer change and a genuine restart. The two shorter printing comparisons do not represent all shop behavior.

[Verification](verify-Codex.py) compares every case identifier. It checks losses, newly introduced errors, contacts, steps, model use, cost, quantity, authorization and actual receipts. Each recovered charge must follow a separately specified purchase contract, match the exact basket and debit, follow a prior missed order and have no extra step. Unchanged successful visits may drop two surplus detail lookups on a direct path. The earlier order of all other calls must survive. Other corrected effects must reduce to a withheld debit or withheld cart writes and their associated reads. Both principal candidates pass these rules.

## Why the combination matters

The short comparison uses 40 fixed mixed orders from the new shop. [Measurement](panels-Codex.py) applies 77 programs, including all 64 on/off settings of six changes, the frozen control, seven component combinations, the shorter candidate and four adverse alternatives. The local-only control equals v83 on the full 40 records. The verifier expands the shared expression at the syntax-tree level. Local reuse saves 112 bytes on v83 and 148 against the unfactored full change. The selected program has 899,893 bytes and 106 usable bytes.

| Isolated observation | Correct / 40 | Interpretation |
|---|---:|---|
| Frozen or reuse only | 16 | Same baseline for every variant. |
| Full quoted plaque form, `p` | 20 | Recovers an independent grant and preserves a wait. |
| Three consumers of one inscription, `s` | 21 | Compare `b`, `k` and `f` separately and jointly. Their combined output equals the shared reader. |
| Product cancellation syntax, `t` | 19 | One gain overlaps the general paired instruction. |
| Later print after cancellation, `h` | 16 | Its benefit appears on delivered envelopes, outside this subset. |
| Named next weekday, `d` | 18 | Full-string questions only. |
| Acknowledgement, `a` | 18 | Applies only on the current protected turn. |
| Both `d` and `a` | 22 | Two histories need both changes. |
| Selected | 33 | All observed gains match the union of the isolated gains and the two interaction cases. |

The full medal results cannot distinguish the two candidates. This prompted the [follow-up](edges-Codex.py) and [continuation](continuation-Codex.py) studies. These are targeted diagnostics. With neither cancellation guard, only the identity guard, only the later reader, and both guards the results are respectively 266, 266, 272, 272 out of 288 and 146, 162, 146, 164 out of 208. The identity guard and final reader have a joint effect on the longer exchange. A separate positive recovery extension (`permit`) scores 288 and 176 on those two sets. It lacks the full authorization, history and mixed-store checks required for promotion. It remains separate.

The deliberately broad question prefix loses one previously correct visit. Suppressing cancellation whenever a quotation occurs loses four and allows wrong receipts. Treating every recorded cancellation as a permanent stop loses six. Matching only more surfaces at the positive recovery site has no effect on the 40 cases. Keeping the last recognized scope on an unrecognized clause loses 16 customer-defined grants on the separate 232 visits. The stored [outcomes](outcomes-Codex.json.xz) include the failed alternatives and the [traces](paths-Codex.json.xz) link the two principal comparisons to their uninstrumented actions.

## Two readers at request entry

The [supplementary study](recipient-Codex.py) has 656 matched requests. It varies short and longer recipient explanations, a second contract, two price levels, explicit waiver, payment, waiting and seller replies. It fixes the target before dispatch. [Results](recipient-Codex.json) and [records](recipient-Codex.json.xz) are separate because the experiment followed the discovery of an initial-state failure.

| Program | Correct | Prohibited payments | Valid orders | Steps |
|---|---:|---:|---:|---:|
| v83 | 240 | 416 | 192 | 3,488 |
| Selected dialogue program | 256 | 400 | 192 | 3,488 |
| Also recognize the recipient in the request reader | 400 | 256 | 192 | 3,512 |
| Instead recognize the recipient in the price reader | 288 | 368 | 192 | 3,488 |
| Recognize it in both readers | 456 | 200 | 192 | 3,488 |

The scope-only trial adds two item reads on twelve visits. The price-only trial can preserve a number while leaving the underlying request scope empty. Together they correct 200 further visits on this panel. The remaining 200 include 80 with an additional signal, 64 longer paraphrases and 56 multiword recipients. The readers still recognize different lengths. The proposed next investigation should use the same validated clause for both, then repeat all price, restart and authority comparisons. These experimental entries are excluded from the selected v84 program.

## Earlier capabilities and technical checks

The two leading programs repeat the 19 inherited groups, eleven additional controls, alternating visits and fixed question-budget records. The simulator passes 19 environment tests and 23 reference scenarios. The earlier product observations still show 20/138 mixed successes and 16/74 stress successes. Product facts, role and delivery probes and retry histories are retained in the recorded method paths. The original source records and the indexed product decisions are compared individually.

The [historical check](retained-Codex.py) reconciles 26 earlier stores, 6,156 dialogue histories, 470 state observations, dependency tests, cart recovery and archived behavior. [Replay](recorded-Codex.py) checks 74 previously recorded episodes, 1,392 inference requests and 2,569 actions. There were 51 successful episodes on that record. Reuse stops when a request changes. No provider is queried.

Both candidates pass the 49 current local checks. The [technical results](gates-Codex.json) preserve all 672 recovery traces, including 156 orders. Earlier incomplete suites remain at 38/42, 1/4, 3/4, 15/25 and 5/7. The [builder](comparison-Codex.json) compares 135 peer files. The [team check](team-Codex.txt) uses 354 public references and finds zero residual matches across 153 team entries. The compared programs are regenerated. Reference features may be reused by content hash. These are local results with a fixed reference inventory.

## Reproduction

Run from `private/oro` with Python 3.12. The first two commands recompute the stored observations. The third rebuilds the temporary programs and runs the comparisons. It requires the local archives, the matching reference inventory and loopback. The optional argument `panels` omits the longer historical and technical checks.

```bash
python3 -IB forks/fork_2/analysis/v84-plan/verify-Codex.py --archive
python3 -IB forks/fork_2/analysis/v84-plan/recipient-audit-Codex.py --archive
bash forks/fork_2/analysis/v84-plan/reproduce-Codex.sh
```

The main compressed JSON records hold full v83 observations and changed rows by program. Overlay the changed rows on the v83 keys. The evidence includes individual failures even when a summary count is unchanged. The audit records historical results and the exact source identities for both principal candidates.
