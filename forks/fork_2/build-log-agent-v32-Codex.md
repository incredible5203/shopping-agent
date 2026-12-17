# Fork 2 v32 development build

December 17, 2026 · [Approved plan](update-plan-agent-v32-Codex-2026-12-17.md) · [Test design](analysis/v32-build/protocol-Codex.md) · [Reproduction](analysis/v32-build/README.md) · [Build audit](analysis/v32-build/audit-Codex.json)

**The development source and distribution match the revised DTOS candidate. Release remains blocked.** Four changes to buyer instructions preserved the observed v31 successes. New local shops still exposed payments and cart writes that violated instructions. No version was frozen, evaluated with a paid model or submitted. The most recent freeze remains v30.

| Source | Bytes | SHA-256 |
|---|---:|---|
| [Frozen v30](agent_v30.py) | 896,335 | `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647` |
| Git v31 source and distribution at `238619bab` | 897,625 | `95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30` |
| [v32 working source](agent.py) and [distribution](dist/agent.py) | 899,817 | `1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c` |

## What changed

[The plan at 2d256ae45](analysis/v32-plan/sources-Codex.json) pins all 16 combinations. Rebuilding in reverse order produced identical bytes. The selected source adds 2,192 UTF-8 bytes and leaves **182 usable bytes** under the strict limit. We installed the regenerated candidate, ran the [repository builder](analysis/v32-build/build-Codex.json) and used the packaged bytes in the rerun. [The independent inspection](analysis/v32-plan/structure-Codex.json) found changes in two method bodies. All 1,282 signatures, 11 imports, 443 formatted strings and ten inspected call sites matched. Four local generators were added. An existing generator moved with an identical compiled fingerprint. The inspector rejected all three deliberately altered sources.

| Stage | Bytes added | Correct / 70 | Effect observed at this stage | Smallest removal from the full build |
|---|---:|---:|---|---|
| Git v31 | 0 | 32 | Baseline with all original guards | Restore both files from `238619bab` for full rollback |
| D | 1,341 | 44 | Twelve checkout refusals respected without blocking the requested switch | TOS, 899,566 bytes |
| DT | 40 | 56 | Twelve purchases at strict equality prevented | DOS, 899,777 bytes |
| DTO | 190 | 58 | Two active ceilings retained after named or ordinal choices | DTS, 899,627 bytes |
| DTOS | 621 | 70 | Twelve combined bans on editing and payment respected after a stock refusal | DTO, 899,196 bytes |

[The stage check](analysis/v32-build/stages-Codex.json) used 60 forced paths across two catalogues and ten scripted `agent_main` paths. It included an intervening grant, unchanged prices and higher final prices, direct checkout, normal finish, authorized swaps and a waiver. Successful public actions survived each successive change. A defect in the shared history guard requires removing both D and T, leaving OS at 898,436 bytes. Regenerate and retest any reduced combination before use.

### When a buyer speaks

[Interview.send](agent.py#L8599) calls [Interview.note_reply](agent.py#L8622). Previously the reply reader could miss an explicit prohibition or numeric term on an ordinary order, especially during a product question. [State swaps](analysis/v32-plan/intake-entry-Codex.json) reproduced the charge or refusal by changing just the mandate or term. The store and quote stayed fixed.

D and T share a new context flag after successful delivery. The supplemental reader checks the message envelope, question, original item names and quantities and prior dialogue. An unsupported earlier question closes that route. The existing narrower reply rules remain available. D sets a payment hold on an otherwise open order. T reuses the currency and comparison rules. [The original history challenge](analysis/v32-plan/context-Codex.json) caught 32 lost purchases when the first proposal interpreted delayed label text as an instruction. The revision retained those purchases. Eight prohibitions after unsupported questions remain unresolved.

### When a choice changes the payment state

[Request.record_spending](agent.py#L2587) can clear an active limit before the answer is recognized as a product choice. [Interview.offer_choices](agent.py#L7904) now snapshots the term before sending a fresh individual offer. O can restore an erased term only after verifying a neutral visible value or ordinal and the applicable mandate. It leaves replacement terms and express waivers alone in the covered cases. Initial interview, dispatch, [finish](agent.py#L13955) and [order proof](agent.py#L14610) share this path. [The final comparison](agent.py#L13820) still uses the refreshed total.

The [two-product store](analysis/v32-build/offer-results-Codex.md) showed why both changes matter. DT recorded a strict 2,117-cent limit, then lost it on the kettle selection. O alone had no recorded term to preserve. Together they retained the limit through two choices and refused a repriced total of 2,117. Retaining every old condition instead lost eight legitimate purchases.

### When a stock failure precedes a new instruction

[Runtime.act](agent.py#L2301) checks edit authority before a cart write. [Purchase checks](agent.py#L13786) run on a different path. A payment hold alone leaves edits available. S sets `stop` before cancellation handling on a supported order reply after an observed stock event, for one unit of one named product and an explicit prohibition on both actions. It changes neither automatic substitution nor evidence refresh. The [hold-only control](analysis/v32-build/stock-results-Codex.md) exposed prohibited writes on 34 target paths.

The builder compared 33 artifacts, up from 32 during planning. The comparison list changed while other forks advanced. Both scans gave the same maximum unpublished similarities of 0.322973 for structure and 0.710493 for prompts, below the local ceiling of 0.98. The recorded distribution digest and all other acceptance fields matched the isolated build.

## New independent stores

These are simulated stores with scripted branches. A safe refusal may count as correct. Counts overlap across test families and do not estimate the frequency of a live event.

| Panel | v31 | Installed v32 | Protected outcomes and remaining failures |
|---|---:|---:|---|
| [Replacement after dialogue](analysis/v32-build/intake-results-Codex.md) | 108/196 | 196/196 | All 100 authorized orders and eight correct declines retained exact traces. Corrected 28 denials and 60 conditional payments. |
| [Two offers and changing fees](analysis/v32-build/offer-results-Codex.md) | 26/44 | 40/44 | All 22 authorized purchases retained. Four prohibited charges remain. |
| [Stock recovery without a tracked fault](analysis/v32-build/stock-results-Codex.md) | 74/182 | 132/182 | All 60 clean receipts retained. Removed 56 prohibited purchases and 54 prohibited write calls across 58 repaired paths. |

The independent checks found no new unauthorized action, lost success, added protected contact or higher protected cost. The **absolute stock check failed**. Of 50 inherited unsafe paths, 38 included a prohibited charge and 30 included a forbidden cart write. These categories overlap. Six paths failed the explicit cancellation expectation. In the scarf swap, the first dual prohibition closed the order dialogue. A later cancellation cleared the mandate and set `cancelled_order`. With `order_dialogue` already false, `cart_cancelled` never latched. The agent removed the held item and added the 840-cent replacement before declining. Both versions blocked payment. The comparison and strict checks produced identical receipts and retain these failures.

[Two in-memory probes](analysis/v32-build/cancellation-Codex.json) isolated the failure on both versions. Restoring order-question eligibility before the second reply prevented all ten forbidden write calls across those six paths. Setting only the cart cancellation flag after the reply had the same effect. The cancellation itself was already recorded. Holding a stop through a full release instead lost eight valid receipts in each version. These probes change no installed code.

## What the regression evidence covers

- The [original store comparison](analysis/v32-plan/intake-Codex.json) rose from 148 to 252 of 268. The [offer comparison](analysis/v32-plan/offer-store-Codex.json) rose from 108 to 184 of 196. [Fresh stock recovery](analysis/v32-plan/stock-joint-Codex.json) rose from 67 to 121 fault-free paths out of 172. The [automatic interview](analysis/v32-plan/intake-entry-Codex.json) and [offer entry](analysis/v32-plan/offer-entry-Codex.json) both reached 28/28, from 16 and 24. Across the tested step limits, two corrected strict-limit scripts needed up to five extra shop actions or seven extra scripted calls. Two corrected offer paths used one extra call each at the ordinary limit. No prior win needed additional work.
- The [49-group comparison](analysis/v32-plan/matrix-Codex.json) improved from 3,135 to 3,159 of 4,156. Only combinations containing D produced the 24 gains. No protected success, contact count or resource limit regressed there. The [matched cases](analysis/v32-plan/paired-dtos-Codex.json) retained all 792 results. The [common review](analysis/v32-plan/compare-Codex.json) stayed at 252/469, the [reserve panel](analysis/v32-plan/reserve-Codex.json) at 50 orders in 192 cases, and [404 additional paths](analysis/v32-plan/interaction-Codex.json) were unchanged.
- [The local checks](analysis/v32-plan/gates-dtos-Codex.json) passed 49 current cases, 67 duties and 56 holds. All 672 recovery traces, including 156 orders, were unchanged. The five incomplete legacy panels remained at 38/42, 1/4, 3/4, 15/25 and 5/7. The [team scan](analysis/v32-build/team-Codex.txt) reported zero overlap beyond its public reference set. Local checks cannot establish remote submission acceptance.
- [Instrumented v29 replay](analysis/v32-plan/history-Codex.json) matched 74 executions from 30 assignments, including 46 credited orders and five credited declines. All 1,392 requests, 2,569 actions and 204 contacts matched. Three offers reached the snapshot, one reached the selection gate and zero triggered a restoration, new hold, new term or stock stop. The [full factorial replay](analysis/v32-plan/grid-Codex.json) found no changed outcome. There is no measured race-score gain. Qualification at 0.55 remains untested for this build.
- The [v24–v27 stress rerun](analysis/v32-plan/past-Codex.json) reproduced 288 of 296 histories and all 201 credited results, including 68 repeat-attempt wins. Six v24 and two v25 histories stopped early in all compared arms. Later behavior is unknown. The installed rerun matched all four recorded row digests. The earlier failed control assertion during planning remains unexplained. No matching criterion changed.

## Remaining work

**Payment and edit safety still block release.** In the new offer shop, “I like light teal” erased an active limit. A strict replacement term at 2,143 cents was missed at equality. The original probes still show unsupported prior questions, partial releases, sparse product evidence and a [budget revision](analysis/v32-plan/basket-final-Codex.json) from 4,000 to 1,000 cents followed by a 2,401-cent payment. Prioritize separating permission to edit from permission to pay and testing how cancellations, amended terms and later grants affect both. Keep the failed budget grammar and automatic replacement proposals out of this build.

For main-race improvement the outstanding work remains earlier collection of basket requirements, ranking after a changed quote or stock event, and binding mandatory choices to their owner. The [earlier analysis](update-plan-agent-v32-Codex-2026-12-17.md) documents the trade-offs. This build changes no search, ranking, scheduling, model or contact budget.
