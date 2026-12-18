# Fork 2 v33 development build

December 18, 2026 in Berlin · [Approved plan](update-plan-agent-v33-Codex-2026-12-17.md) · [Protocol](analysis/v33-build/protocol-Codex.md) · [Reproduction](analysis/v33-build/README.md) · [Audit](analysis/v33-build/audit-Codex.json)

**The installed pair matches the approved REOP candidate. Keep submission blocked.** This build protects a verified product selection and two narrow continuations of a stock stop. Local tests show fewer prohibited writes and payments. They also show that those violations can still occur. No inference provider, registration or submission was used.

| Source | UTF-8 bytes | SHA-256 |
|---|---:|---|
| [Frozen v32](agent_v32.py) and the previous pair at `4a23cae8d` | 899,817 | `1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c` |
| [Working source](agent.py) and [distribution](dist/agent.py) | 899,995 | `1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205` |

## What changed

The [generated sources](analysis/v33-plan/revised-Codex.json) apply the changes to the immutable control. All four stages run in the [entry traces](analysis/v33-build/entry-results-Codex.md). Only `Interview.note_reply` and `Interview.offer_choices` differ in the [2,095 compiled blocks](analysis/v33-plan/structure-Codex.json). All 1,282 signatures, 11 import statements and 443 formatted strings survived. The change adds 178 bytes. Four usable bytes remain below 900,000.

| Stage | Size | Installed behavior and limits |
|---|---:|---|
| R | 899,703 | [Normalize the original order once](agent.py#L8638) on successful delivery. Four expressions share the same local value. The input is a string assigned by the constructor. This saves source bytes. No CPU improvement is assumed. |
| RE | 899,818 | [On exact cancellation](agent.py#L8684), retain the existing cart-cancellation path when the dialogue is open. If a delivered order reply follows a stock stop on a supported single-unit order, restore that stop even after dialogue eligibility closed. Avoid attaching a permanent cart block that would veto a legitimate later switch. |
| REO | 899,899 | [Protect a fresh verified selection](agent.py#L8010) when a personal preference names an offered two- or three-word value. Keep owner binding, prior choice handling, command exclusions, ordinal answers and the existing ceiling and mandate restoration checks. An explicit waiver remains separate. |
| REOP | 899,995 | [Keep the stock stop](agent.py#L8660) for an exact one-word “I prefer …” on the supported direct order question and response shapes. An explicit `delivered=True` envelope and longer preferences remain outside this branch. |

The [builder](analysis/v33-build/build-Codex.json) examined 34 comparisons. Its report matched the isolated candidate except for the artifact path. Maximum unpublished similarities were 0.322928 for structure and 0.710493 for prompts. The separate [team scan](analysis/v33-build/team-Codex.txt) found zero additional matching functions or prompt paragraphs after accounting for public material. Local results do not guarantee backend acceptance.

## Independent outcomes

These are simulated transactions. Each test checks the actual cart, executable calls, final receipt and buyer permissions. The same scenarios can appear in more than one group.

| Store | v32 | Installed v33 | Preserved behavior and trade-offs |
|---|---:|---:|---|
| [Planter through the public entry](analysis/v33-build/choice-results-Codex.md) | 46/62 | 58/62 | Retained 30 authorized purchases. Each of the 12 corrected refusals used one additional scripted call, $0.0003 at this fixture's rate. No protected work or contact increased. |
| [Two owners with changing fees](analysis/v33-build/choice-Codex.json) | 20/40 | 36/40 | Retained all 20 valid receipts. Correctly distinguished strict and inclusive equality at 2,101 cents after two selections. Four prohibited payments remain. |
| [Lantern and vase, stock and price](analysis/v33-build/stock-results-Codex.md) | 300/548 | 384/548 | Retained all 300 successful traces, including 132 correct receipts. Prohibited edit paths fell from 124 to 68 and prohibited charge paths from 124 to 72. Contacts stayed at 1,208. Store actions fell from 4,300 to 4,216. |
| [Existing basket stores](analysis/v33-build/basket-Codex.json) | 44/44, 16/24, 28/38 | Same | Every observation matched, including eight optional-interview misses and ten responsive basket misses. No ranking or evidence change entered this version. |

E alone repaired 16 of the independent stock cases, P alone 52 and another 16 needed both. A payment-only negative control introduced 40 faults and retaining every stop introduced 108. A permanent ceiling lost six legitimate purchases in each choice panel. The separate [12 ambiguous collisions](analysis/v33-build/choice-results-Codex.md) have no graded verdict. Four changed from purchase to refusal when the exact option was “to purchase” or “full payment”. Adding explicit approval produced a purchase on all four with both sources. The other eight clarified paths stayed unselected on both.

[The end-to-end entry traces](analysis/v33-build/entry-Codex.json) show the stock protections firing only with the scripted conditional process on a plain brief. Both the cancellation and preference cases now refuse without a final remove and add. An explicit grant still allows the switch. With the duty written into the original request, unauthorized writes persisted. With optional questioning before a stock event, both versions ignored a joint prohibition and eventually paid 1,398. The store-only gate experiment does not cover that earlier opportunity to contact the buyer.

## Preservation and release decision

- The repeated [planning stores](analysis/v33-plan/cart-results-Codex.md) retained the measured improvements from 132 to 148 clean outcomes out of 182 and 18 to 34 out of 46 explicit restarts. The [crossed store](analysis/v33-plan/cross-results-Codex.md) retained 40/54. A pure stock observation can still erase an independent payment limit. The [budget trajectories](analysis/v33-plan/budget-results-Codex.md) were unchanged on all 108 tests.
- The [preservation records](analysis/v33-plan/preserve-Codex.json) matched across 1,104 earlier paths. The [common review](analysis/v33-plan/compare-final-Codex.json) retained 252/469, the [endpoints](analysis/v33-plan/endpoints-final-Codex.json) 239/372 and the [reserve panel](analysis/v33-plan/reserve-final-Codex.json) 50 orders in 192 cases. All [792 paired variants](analysis/v33-plan/paired-final-Codex.json) matched.
- All admissible combinations retained 3,159/4,156 in [49 earlier groups](analysis/v33-plan/matrix-final-Codex.json). The [local checks](analysis/v33-plan/gates-final-Codex.json) covered 49 current cases, 67 duties and 56 holds. All 672 recovery traces retained 156 orders. The earlier incomplete panels remained at 38/42, 1/4, 3/4, 15/25 and 5/7.
- [The v29 archive](analysis/v33-plan/grid-final-Codex.json) retained 51 prior wins in 74 executions of 30 assignments, including 46 orders and five correct declines. The replay matched 1,392 requests, 2,569 actions and 204 contacts. [The older archives](analysis/v33-plan/past-final-Codex.json) retained all 201 prior wins and 288 complete paths out of 296. Six v24 histories and two v25 histories stopped at their previous divergence. Their continuations are unknown.

**The build passes the development comparison and fails the absolute release check.** The 164 remaining failed stock and price paths include partial permissions, short replies in unsupported envelopes and missed payment after reauthorization. The two fresh choice panels retain eight prohibited charges in total. These are known failures in the tested scenarios. No fresh qualification or main-race score was measured. A new paid evaluation would require separate authorization.
