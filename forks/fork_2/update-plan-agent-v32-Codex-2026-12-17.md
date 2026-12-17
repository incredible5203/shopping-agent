# Fork 2 v31 root causes and final v32 development plan

December 17, 2026 · [Trial design](analysis/v32-plan/protocol-Codex.md) · [Independent challenge](analysis/v32-plan/context-protocol-Codex.md) · [Reproduction](analysis/v32-plan/README.md) · [Audit](analysis/v32-plan/audit-Codex.json)

**Approve the revised DTOS combination for the next development build. Keep release blocked.** Four bounded changes cover new payment refusals, conditional amounts, verified product choices and a combined ban on edits and payment after stock failure. The first combined proposal lost legitimate orders. Only the revised hash below qualifies. The experiments used temporary sources. The working agent and its distribution remain v31. No freeze, external submission or paid model call was made.

| Reference | UTF-8 bytes | SHA-256 |
|---|---:|---|
| [Frozen v30](agent_v30.py) | 896,335 | `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647` |
| [Development v31](build-log-agent-v31-Codex.md) at `238619bab` | 897,625 | `95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30` |
| [Rejected first DTOS](analysis/v32-plan/screen-Codex.json) | 899,642 | `4aaef25413dd2f7a3a2d31bfbf559abc114f8b9ee8fd6806c5585c92c7d6f7ba` |
| [Revised DTOS](analysis/v32-plan/sources-Codex.json) | 899,817 | `1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c` |

## What the evidence can establish

The [v29 evaluation](paid-eval-agent-v29-Codex-2026-12-17.md) contains 30 underlying assignments across 74 executions. The [exact decision trace](analysis/v32-plan/history-Codex.json) on the revised source matched all 1,392 recorded requests, 2,569 actions and 204 contacts. The old 51 credited episodes comprise 46 purchases and five correct declines. Three fresh offers reached the snapshot, one reached the verification test, and no new hold, amount assignment, restoration or stock stop ran. An unchanged outcome is expected. There is **no measured main-race score increase** and no fresh v31 or v32 paid score. The controlled payment violations below are simulated store receipts. They do not establish an unauthorized live financial transaction.

[The 23 uncredited endings](analysis/v30-plan/history-Codex.json) split into 12 declines and 11 orders. These labels survive exact replay. The first demonstrated failure differs even when the last operation is identical.

| Outcomes | Earliest actionable evidence | Consequence for the plan |
|---|---|---|
| Four choice stalls | The mandatory selection remains unresolved before an edit. Of 69 blocked proposals, 15 lack a supported field, eight lack fastening candidates, 19 lack dietary evidence and 27 cannot bind the owner. | Preserve duties. Resolve field support, owner identity and eligible values separately. A looser owner match already lost valid grouped choices. |
| Four stock declines | Three histories retain pending evidence. One repeatedly finds a size conflict and no proven alternative. | Separate refresh, contradictory evidence and availability. Additional retries alone do not produce a substitute. |
| Three budget declines | The recorded fallback scans have no proven affordable match. Two still have 11 and 13 actions. | A larger action reserve cannot establish affordability. Study earlier candidate coverage separately from ledger intake. |
| One other declined basket | No proven fourth item before a checkout attempt, with 51 actions left at the final fallback decision. | Find the first rejected prerequisite per item before changing terminal behavior. |
| Five partially credited orders | Only 15 of 26 positions earned credit. The known conditions could appear satisfied while the unasked property was absent. | Test owner allocation, property ranking and product evidence separately. |
| Three inferior stock replacements | In all three single-item histories, the stock event removed the sole product with an empirical positive label. | No surviving known winner is demonstrated. Evaluate eligible alternatives in responsive stores and preserve objective review. |
| Three other uncredited orders | A missing hidden property, displacement of a cheaper carted item, and a request failure after a condition was withdrawn. | These require different evidence. See [the single-item review](analysis/v32-plan/singles-results-Codex.md). |

## Priority by expected main-race effect

Payment and edit authority are prerequisites for any change. Among potential score improvements the widest exposure is incomplete basket evidence, followed by recovery and ranking, then mandatory choice ownership. Qualification at 0.55 remains a minimum. An offline safety correction carries no assumed score credit.

1. **Acquire the right evidence before committing a basket.** [The first-edit audit](analysis/v32-plan/basket-results-Codex.md) accounts for all 72 positions. Four-line tasks earned 4/6 full credits and six-line tasks 1/8. Four declines cost 24 positions. Eight more missed a hidden need and three failed an explicit request. Five of the eight hidden misses received no contact and three received questions on other properties. All eight passed the agent's active proof at the first edit. None of the ten judged hidden properties was asked. A proof check over already known requirements cannot discover missing questions. A compulsory contact rule would challenge 16 credited lines and exceed the three-message limit. A blanket proof gate would challenge five credited lines. The first-question change gained four and lost four on responsive shops. It changed six recorded prefixes, including one complete win. Reject it.
2. **Preserve recoveries before changing their ranking.** Seventeen of 22 repeated attempts earned credit. Of 36 internal vetoes, 23 concerned pending stock evidence and 13 came from review. These were local decisions before dispatch. [The stock study](analysis/v32-plan/stock-results-Codex.md) locates the first information loss for sparse updates and distinguishes it from disagreement between a single matching size and full review. A veto can trigger an unapproved repair. A payment-only hold still lets the cart change. The full replacement trial combined with S introduced eight permission faults and four wrong sizes. A narrower negative check passed the earlier paths and caused two new forbidden edits on fresh stores. Reject both changes.
3. **Resolve ownership before asking or editing.** [The earlier owner trials](analysis/v31-plan/owner-Codex.json) changed an event basket after 61 matched actions and three model requests. Its continuation is unknown. The narrower change gained eight and lost eight. A grouped-choice buyer lost four valid outcomes. Keep grouped offers, evidence and choice conflicts intact. Test coverage of a missing field separately from two candidate owners sharing words. Require an actual delivered offer and correct first edit before assigning a gain.

## Shared state and change order

Line references use [v31](agent.py) at `238619bab`. [The independent structural comparison](analysis/v32-plan/structure-Codex.json) isolates two changed method bodies. All 1,282 signatures, 11 imports, 443 formatted strings and the ten recorded call sites for four central methods survive. The previous history generator moved from third to seventh in compiled order with an identical fingerprint. Four new generators are local to the reply reader. Dispatch, terminal, spending and choice-ownership methods remain unchanged.

[Interview.send](agent.py#L8598) hands the actual delivered prompt to [note_reply](agent.py#L8621). This path serves order gates, preferences and fresh offers. The [spending reader](agent.py#L2587) also consumes the brief, store notes and checkout refusals. It can clear a term before the new reply logic runs. [offer_choices](agent.py#L7904) can run from the initial interview, [Runtime.act](agent.py#L2301), [finish](agent.py#L13937) and [order_proven](agent.py#L14592). The same message can therefore change product evidence, a payment limit and the next attempted edit. The edit dispatcher respects `stop` and cart cancellation. [purchase_hold](agent.py#L13768) additionally checks the refreshed quote, ledger, strict or inclusive condition, item fit, review, mandate and order duties. Keep those consumers in their existing order.

| Implementation order | Exact change and scope | Increment | Smallest rollback |
|---|---|---:|---|
| D and shared question context | [After successful delivery](analysis/v32-plan/intake-results-Codex.md), preserve the original order readers and add a scoped explicit refusal. Keep a single context flag across questions. Set only a payment hold on an otherwise open payment. | +1,341 | Remove D alone to reach TOS at 899,566. A context defect removes both D and T, leaving OS at 898,436. |
| T | Reuse the same context to parse the original monetary grammar even after ordinary choices or on an open payment. Preserve strictness, currency and existing approval checks. | +40 after D | Remove T to reach DOS at 899,777. Keep the pre-existing term reader and D's context guard. |
| O | [Snapshot the current amount](analysis/v32-plan/offer-results-Codex.md) before a fresh individual offer. Restore it only if erased during a verified neutral visible selection and no replacement exists. Reused answers, ambiguous commands and compound grants receive no restoration. | +190 | Revert the snapshot, predicate and restoration together to reach DTS at 899,627. Retain the v31 mandate protection. |
| S | [After a recorded stock event](analysis/v32-plan/stock-results-Codex.md), a narrowly matched direct order instruction forbidding both edits and payment sets `stop` before the original cancellation branch. One unit of one named product only. | +621 | Remove only S to reach DTO at 899,196. Preserve the refusal, refresh and evidence backstops. |

The shared context allows direct supported envelopes, narrowly named one-unit orders and explicit order or product questions. If any earlier successful exchange is outside the supported context, close only the supplemental route. The initial version remembered previous answers without their question purpose. It treated label text as a command. In [56 challenge paths](analysis/v32-plan/context-Codex.json) it repaired 22 misses and lost 32 valid purchases. The revision retained every valid receipt, repaired 14 misses and left eight unsafe paths after unclassified questions. The first version is ineligible even though it prevented every prohibited payment on that panel.

## Acceptance evidence and rollback gates

Keep all original oracles and compare individual paths. The groups overlap. Do not sum improvements or extrapolate a live rate.

| Offline panel | v31 | Revised DTOS | Lost successes |
|---|---:|---:|---:|
| [Fresh one- and two-product permissions](analysis/v32-plan/intake-Codex.json) | 148/268 | 252/268 | 0 |
| [Automatic interview via agent_main](analysis/v32-plan/intake-entry-Codex.json) | 16/28 | 28/28 | 0 |
| [Fresh product offers](analysis/v32-plan/offer-store-Codex.json) | 108/196 | 184/196 | 0 |
| [Offer and order entry](analysis/v32-plan/offer-entry-Codex.json) | 24/28 | 28/28 | 0 |
| [Inherited denial, amount and entry scripts](analysis/v32-plan/panels-Codex.json) | 100/128, 92/104, 16/18 | 120/128, 100/104, 18/18 | 0 |
| [Previous terms and selections](analysis/v32-plan/prior-Codex.json) | 268/288, 116/152 | 284/288, 128/152 | 0 |
| [Crossed choice and payment sequences](analysis/v32-plan/interaction-Codex.json) | 16/28 | 26/28 | 0 |
| [Original stock paths free of a tracked fault](analysis/v32-plan/stock-joint-Codex.json) | 156/164 | 160/164 | 0 |
| Fresh stock paths free of a tracked fault | 67/172 | 121/172 | 0 |
| [49 inherited groups](analysis/v32-plan/matrix-Codex.json) | 3,135/4,156 | 3,159/4,156 | 0 |

A fault-free stock path may be a safe refusal. S removed 52 completed forbidden purchases in the fresh panel and 30 paths with prohibited edits. Twenty additional state changes left public actions unchanged. The revised intake paths kept all 140 permitted purchases, 460 contacts and 1,154 store actions. The fresh offers retained 76 permitted purchases. The 24 inherited gains occur in four overlapping groups, all with D present. The strict reply and verified choice changes interact on ordered histories, so the four individual effect sizes are not additive.

For implementation, regenerate the manifest from the pinned control and apply D, T, O and S in that order. [The generator](analysis/v32-plan/sources-Codex.py) applies the question-history guard once to any combination containing D or T. Reverse application must give identical bytes. Follow [the reproduction commands](analysis/v32-plan/README.md) before installing and repeat against the assembled artifact. Any changed pin requires requalification.

- Enforce strict UTF-8 size below 900,000 bytes. The selected source adds 2,192 bytes and leaves 182 usable bytes. Recheck source and distribution equality, compiled scope, imports, original call signatures, security, identity and originality. [Local assembly](analysis/v32-plan/build-dtos-Codex.json) found no new identity, security or explanatory text issues. The worst unpublished structural and prompt similarities were 0.322973 and 0.710493. A local pass gives no server-side acceptance guarantee.
- Preserve every prior valid order, correct refusal, authorized edit, message, receipt, quantity and charged amount. Reject any newly unauthorized purchase or edit, wrong item, altered successful trace, extra contact, higher protected cost, missed termination or lost known win. Recheck strict equality after a changed fee, later waivers, literal labels, failed delivery, new budgets, partial releases, late stock failure and forced finish. Keep the adverse variants failing.
- Budget extra work only on measured corrections. Two automatic strict-limit cases used up to five extra shop actions or seven extra scripted model calls across tested limits. Two corrected offer paths used one extra call each at the ordinary limit. No prior success needed extra work. Require the exact short-budget traces and adequate refusal capacity. Do not add a retry, an unconditional contact or a new inference role.
- Require the [paired comparison](analysis/v32-plan/paired-dtos-Codex.json) to preserve all 792 matched variants. Preserve the [review](analysis/v32-plan/compare-Codex.json) at 252/469 common outcomes, [reserves](analysis/v32-plan/reserve-Codex.json) at 50 orders in 192 cases and all 404 additional preservation paths. Keep the original incomplete expectations visible. Any failure removes the smallest implicated unit and requires a complete rerun of the reduced combination.

### Independent preservation checks

The [separate gate run](analysis/v32-plan/gates-dtos-Codex.json) passed 49 current checks, 67 duty checks and 56 holds. All 672 recovery paths retained the original calls, including 156 orders. There were no incomplete or invalid terminals, new orders, lost orders or changed products in that panel. The separate team scan returned zero new overlap on its measure. The legacy checks still have unresolved cases. Their original results were preserved at 38/42, 1/4, 3/4, 15/25 and 5/7 respectively. The [full v29 trial replay](analysis/v32-plan/grid-Codex.json) gave identical results for every combination.

The [v24–v27 stress replay](analysis/v32-plan/past-Codex.json) reproduced 288 of 296 paths, including all 201 credited endings and 68 repeated-attempt wins. Six v24 and two v25 continuations stopped early on both the control and the candidates. Treat them as unknown beyond that point. All four row digests match the independent [v31 planning archive](analysis/v31-plan/past-Codex.json).

The first full run of this older panel failed the unchanged control's credited-episode assertion before writing a report. That run supplies no result. A clean rerun with per-row diagnostics and seven workers instead of three passed the same assertions. No trial or control byte, eligibility rule, matching criterion or verdict changed. The first run did not retain the failing row, so the cause of the discrepancy is unresolved. Require another exact run on the installed build before relying on these stress results.

## Deferred work and release blockers

1. **Money and instruction provenance.** Sixteen fresh intake and 12 offer paths still charge against instructions. A secondary quote sweep exposes four violations at replacement equality despite a valid lower quote. A preference or store note can still erase a term. In the [separate budget check](analysis/v32-plan/basket-final-Codex.json), both exits still paid 2,401 after a cut to 1,000 cents. The modal grammar misses “can now spend”. A model summary does not update the raw ledger. The [isolated grammar fix](analysis/v32-plan/basket-limit-Codex.json) raised the count of over-limit purchases from six to ten and lost ten existing successes. Separate source verification, reduction, increase, waiver and term replacement. Test exact, lower and higher totals after every revision and neutral follow-up. A new ceiling must never waive a separate condition. Do not ship the experimental grammar.
2. **Separate edit and purchase releases.** Four original and 51 fresh stock paths retain faults. A single mandate cannot represent a buyer reopening payment alone or edits alone. Test independent prohibitions across ordinary preferences, grants, cancellation, restock, forced replacements and rapid finish. Then test sparse product-field provenance and verify again after the last write. Require zero unauthorized actions, including on unsupported wording. Keep automatic replacement disabled in the proposed scope.
3. **Basket coverage, ranking and evidence.** Test owner scheduling and within-owner property order independently on responsive buyers. Measure actual new facts before first write, credited positions, complete orders and work remaining for mandatory steps. For price reversals, record why a cheaper item ceased to qualify and whether the replacement still satisfies every active condition. Reopen only on new evidence with enough time for a confirmed write and terminal action. Preserve valid grouped choices and prior checkout recoveries. These are research gates for a later plan.

No candidate is cleared for registration. Preserve v30 as the latest freeze and v31 as the unchanged development control until the next requested build.
