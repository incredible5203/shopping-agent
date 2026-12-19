# fork_4 v40 physical verification

December 19, 2026 · [decision](../../update-plan-agent-v40-2026-12-19.md) · [replay](replay.md) · [manifest](out/verified.json) · [public gate](out/gate.json)

[Source revision](../../agent.py) `fdf12d296afb136ea12382332b204cb18fd984c2` materializes `KGFOVXJ` from the [pinned trial](../v40-plan/out/capacity.json). Both physical files have SHA-256 `3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284` and 899,912 bytes. The strict limit permits 87 additional bytes. The token-preserving whitespace change precedes behavior changes. The implementation and distribution are separately loaded. No new runner is shipped with the agent.

## What changed

- [Receipt intake](../../agent.py#L2446) checks evidence on approval before ordinary interpretation. [The optional request](../../agent.py#L12643) fails closed on a discontinuous step. It cannot grant consent from stale, replayed or displaced replies.
- [Selection](../../agent.py#L12659) requires complete category evidence, agreement between raw and processed records, consistent named field values and current prices. The voltage equivalence covers a positive whole number and V with optional space. No other unit conversion was added. A temporary owner can fill an absent association only for the exact proven aisle. The mapping is removed on every exit.
- [Checkout](../../agent.py#L12816) checks the selected evidence before changes, after the last edit, after the authoritative cart view, on approval and before purchase. The [terminal branch](../../agent.py#L2167) still requires an empty cart and no outstanding end duty. Existing baskets, normal selection and the judgment cache keep their earlier routes. A pending payment holds the exit.

## Measurements per file

| Comparison | Observation |
| --- | --- |
| [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) | 191 jobs on each path. The 146 inherited families contain 18,328 overlapping observations. Another 34 historical comparisons and 11 controls cover interfaces, timing, resources, identity, code origin and safety. |
| [Additional panels](out/verified.json), [570 cases](out/fresh-source.json) and [stability](out/stability-source.json) | All 15 extra panels use the v40 bytes despite old fixture labels. Each path repeats the same 153-case challenge three times. |
| [Ordinary observation](out/integrated-source.json) | 320 correct orders and 88 justified refusals on 540 supplied prefixes, up from 402 correct outcomes to 408. Six added orders across historical groups 52–57 distribute as 0, 2, 0, 1, 0 and 3. Five contacts and 25 additional actions in total. The other 534 histories are unchanged, including 283 earlier orders, 88 justified refusals and 31 earlier recoveries. 126 false declines and six incomplete paths remain. |
| [Direct row hydration](out/history-source.json) | All 540 unchanged from v39. Both treatments retain 37 recoveries in the same 38 grouped probes. These are overlapping controls. Only one set of outcomes counts. |
| [Field conflicts](out/adverse-source.json) and [units](out/units-source.json) | 42 supported and zero disputed orders in 138 controls. In 216 unit controls, 36 accepted, 180 held back. |
| [Pressure](out/pressure-source.json), [late changes](out/late-source.json) and [grouped replies](out/receipt-source.json) | 145, 126 and 102 tests respectively. Four uncertain payments in the first panel stop after one attempt. Thirteen refusals leave a cart. In the grouped panel the six clean approvals complete. Twelve malformed sequences stay open, including three formerly ending in a false refusal and nine earlier step collisions. |
| [Previously unseen cases](out/independent-source.json) | 111 cases on each file. 36 supported orders, 51 declines, six pending payments, six outstanding end duties and 12 displaced replies. The last 24 are incomplete. |
| [Supplied sequences](out/supplied-source.json) and [archived requests](out/receipts-source.json) | 74 supplied paths on two transports demonstrate dispatch only. The separate historical request check consumes 1,146 of 1,254 requests. 65 episodes reach the end. Nine stop at the first changed input. |

The first full public gate passed against 457 peers. Final archival requires a second independent public gate after the build commit. The tests use public fixtures, supplied actions, local shops and historical responses. Live model decisions, main-race score and qualification remain unmeasured.

**Release hold.** Do not retry a purchase, contact or edit to discover the store clock. A later change may use a bounded, contractually verified read. The three lost terminal refusals, incomplete cleanup, uncertain payment outcomes and untested live performance remain open. Disable optional intervention first if its proof fails. A full rollback restores the frozen [v39](../../agent_v39.py). No paid evaluation, sealed practice, registration or submission.
