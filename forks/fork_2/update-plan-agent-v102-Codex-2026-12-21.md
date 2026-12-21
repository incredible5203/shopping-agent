# fork_2 v102 decision after the v101 freeze

21 December 2026 in Berlin · [Frozen control](freeze-agent-v101-Codex-2026-12-21.md) · [Failure analysis](analysis/v102-plan/review-Codex.md) · [Reproduction](analysis/v102-plan/README.md) · [Trial specification](analysis/v102-plan/design-Codex.md)

## Decision

Approve the scoped changes in [combined](analysis/v102-plan/trials-Codex.py) for the next implementation and independent rebuild. Keep v101 installed and frozen. There is no v102 release in this decision. The trial does not solve the most consequential outstanding risk, an unauthorized action between two answers. Two attempts to close that gap lost valid later purchases or introduced new errors. They remain outside the approved build.

The priority is the effect of an error on the buyer across changing shops. An irreversible wrong charge or edit comes first, then a refusal of a legitimate purchase and wasted recovery calls. The local matrix supplies examples and tests, not the distribution of an actual race. Continue to let the model propose an interpretation, product, alternative or message. Code must establish speaker, delivery, applicable scope, order history, quantities, units, price bounds and seller evidence before dispatch. A proposed alternative, the absence of a parsed limit or a question about delivery grants no authority.

## Pinned baseline and implementation order

Use the [899,564-byte control](agent_v101.json) built in 83be9631e and archived in 0b8f016d5. SHA-256 is `0a00e39505a4e19b4fb206af4ccd3171eb45a0d31d95afbd2f09208a9365e831`. The candidate has 899,627 bytes, 372 bytes of remaining capacity and SHA-256 `a6246344b8aedcb7f624c141ff92a60800e83f096b4997afb1e61fdeef18e1ba`. All line references are to v101. The [constructor](analysis/v102-plan/trials-Codex.py) specifies exact edits. Reproduce them independently and compare complete bytes.

| Order and isolated trial | Intended behavior and dependency | Risk, rejecting test and smallest rollback |
|---|---|---|
| 0. rename, −730 bytes | Shorten only the private _Record name to _D in Python name tokens. The reverse must restore every byte and the old syntax tree. | Exclude attributes, strings and collisions. A changed observation, public binding or annotation behavior requires reverting the rename and rechecking the size before proceeding. |
| 1. revision, +13 | In [note_reply](agent_v101.py#L8215) accept the additional selection verb and comma separator in a complete correction followed by a renewed approval requirement. Restore active including strictness and set the current payment wait. | Limit to a direct, delivered, relevant buyer answer to an order question with an existing bound, no active process and no order events. Check literal, real grant, new fee and repeated correction. Revert the verb and punctuation change together if it interprets a grant or authorizes a substitute. |
| 2. wait, +207 | In the same successful branch retain the bound and wait on a complete request to wait for approval or permission. Include the optional polite prefix. | A payment grant following the wait must still work at an allowed price. A standalone product name, failed reply or process step must stay out. Remove this one branch if a valid payment or independent duty changes. |
| 3. address, +31 | In [the first arrival reply](agent_v101.py#L8213) allow one entrance direction between the monetary clause and optional recipient. Keep the anchored order pattern, explicit wait, actor checks, unit conversion and unresolved-unit sentinel. | Never strip arbitrary text from every request. Test an entrance with and without a later grant, a changed fee, strict equality and mixed units. Revert this grammar extension alone on any wider interpretation. |
| 4. fact, +18 | Within [the previous wait path](agent_v101.py#L8262) treat a statement that the price changed as information. Keep the existing wait on this path. | Do not infer the new price, a replacement grant or an unconditional stop. Compare the same observation after a correction and after a genuine release. Remove the single alternative on a changed valid grant. |
| 5. failed, +279 | Immediately before [the existing failed-reply rule](agent_v101.py#L8252), reassert the explicit opening wait on a failed first order answer when the request contains a wait followed by the conditional cost or total prohibition. Carry the available term. | Use only values defined on failure. Never interpret failed answer text. Preserve process, order events and explicit failure policies. Test merchant and nested failure, approval, missing status and empty text separately. Remove this branch if the fallback or a later grant is damaged. |
| 6. waive, +245 | Before [total and shipping duties](agent_v101.py#L8240), a direct, complete checkout-limit waiver following an adjacent protected basket retires pay_term. Set cart_pause and renew the wait for this turn without a price. Require the existing asking, active, process and event checks. | Keep other duties and cancellation untouched. Compare genuine withdrawal, conditional text, quote, seller, failed delivery, questions, cheaper price and a separate later permission. Roll back to the tested without arm at the first new edit, payment or missed sale. |

The edits add 793 bytes following the private rename. Only the alias and the interview method are in scope. No generic change to read_budget, record_spending, purchase_hold, cart mutation, recovery, model prompts, seller calls or request budgets is approved. No rule may use a product, task, fixture or race identifier. A rollback is a new candidate and must repeat the complete gates.

## Evidence used to choose the scope

The [comparison](analysis/v102-plan/contrast-Codex.json) contains 20 programs on the same 1,929 visits. Each row below is compared directly to v101. New errors can occur on visits that already had another fault. They must be checked separately from lost passes.

| Program | Correct | Gained | Lost | New errors | Prohibited payments | Missed purchases |
|---|---:|---:|---:|---:|---:|---:|
| base101 | 1,591 | 0 | 0 | 0 | 268 | 9 |
| rename | 1,591 | 0 | 0 | 0 | 268 | 9 |
| revision | 1,614 | 23 | 0 | 0 | 245 | 9 |
| wait | 1,609 | 18 | 0 | 0 | 250 | 9 |
| words | 1,632 | 41 | 0 | 0 | 227 | 9 |
| address | 1,618 | 27 | 0 | 0 | 241 | 9 |
| core | 1,659 | 68 | 0 | 0 | 200 | 9 |
| fact | 1,597 | 6 | 0 | 0 | 262 | 9 |
| renew | 1,671 | 80 | 0 | 0 | 188 | 9 |
| failed | 1,605 | 14 | 0 | 0 | 254 | 9 |
| scope | 1,673 | 82 | 0 | 0 | 186 | 9 |
| waive | 1,600 | 9 | 0 | 0 | 268 | 0 |
| release | 1,668 | 77 | 0 | 0 | 200 | 0 |
| without | 1,685 | 94 | 0 | 0 | 174 | 9 |
| **combined** | **1,694** | **103** | **0** | **0** | **174** | **0** |
| strict | 1,516 | 26 | 101 | 101 | 343 | 9 |
| bound | 1,584 | 94 | 101 | 101 | 275 | 9 |
| wide | 1,615 | 125 | 101 | 101 | 253 | 0 |
| pause | 1,644 | 53 | 0 | 41 | 229 | 23 |
| replan | 1,650 | 59 | 0 | 35 | 229 | 19 |

The controls distinguish a supported interaction from a harmful one. The information-only response gains six in isolation and twelve on top of core because a prior correction can now preserve a wait. The broad strict-comparison parser creates a term that prevents the existing arrival fallback from running. On a subsequent answer the price writer clears that term. All three programs containing this change lose the same 101 passes. Enforcing the pause immediately cuts prohibited writes from 145 to 21 but disrupts later authorized work. The proposed replan still misses ten additional sales. Aggregate gains cannot justify either approach.

### Full controls and limits of the result

| Independent local comparison | v101 | Candidate | Implication |
|---|---:|---:|---|
| [Primary visits](analysis/v102-plan/verified-Codex.json) | 34,200 / 34,640 | 34,360 / 34,640 | 160 gains and zero lost passes |
| Prohibited payments | 384 | 240 | 64 field, 16 new and 64 scope payments prevented |
| Correct purchases / missed purchases | 10,656 / 16 | 10,672 / 0 | 16 recoveries after a genuine separate grant |
| Visits with forbidden edits / operations | 48 / 64 | 48 / 64 | No improvement, plus eight distinct wrong replacement cases |
| [Timed visits](analysis/v102-plan/full-combined-Codex.json) | 8,064 / 10,704 | 8,064 / 10,704 | 1,008 prohibited payments and 3,008 prohibited writes persist |
| Protected controls | 520 / 568 | 520 / 568 | 48 prohibited payments and 64 prohibited writes persist |
| [Withdrawal continuations](analysis/v102-plan/separate-Codex.json) | 176 / 480 | 320 / 480 | 160 wrong payments remain, 96 also have wrong edits |
| [Earlier product and equivalence groups](analysis/v102-plan/legacy-Codex.json) | 5,272 / 6,040 | 5,288 / 6,040 | Eight gains each in lighting and fresh products |
| [Three-answer follow-ups](analysis/v102-plan/follow-Codex.json) | 528 observations | 528 observations | Only eight intermediate frames change |

The primary comparison covers all 30 shop groups before applying the 22-group scoring boundary. Of 864 changed primary observations, 96 gains concern a single line and 64 concern two lines. Direct and finish routes gain 80 each. No additional seller actions, buyer contacts or model requests were observed on the selected comparisons. The [effort analysis](analysis/v102-plan/effort-Codex.md) counts 278 more local payment refusals on the primary panel, with at most three more per visit. External actions remain 166,916. On the focused comparison, 159 additional internal proposals accompany 103 improved results. A separate [paired replay](analysis/v102-plan/runtime-Codex.json) used 7.702 and 7.983 CPU seconds across 1,929 visits per program. The median paired increase was 0.0050 ms. This single shared-host measurement does not establish a latency guarantee.

The unchanged control, core, combined and wide yielded identical per-program digests under grouped, interleaved and reverse-interleaved execution. A fourth paired order checks the selected program and control against their full stored observations. Results are specific to local contracts. They cannot establish qualifying or final-round scores. The earlier 1,392 recorded requests are a frozen-build check. The next build must stop transcript reuse at the first divergent request.

## Separate work with explicit rejection criteria

1. **Highest priority, dispatch between replies.** Log the current prohibition, the intended target and which action was attempted. Before the next proposal, recompute permission using the current seller view, corrected item aliases, quantity convention, pending write status, cancellation generation, dependencies and remaining steps. Do not retain executable tool arguments. A later grant can trigger a fresh proposal only for the same live goal. Compare early, staged, spare-contact and adverse controls. Require no lost legitimate purchase, added contact, extra read beyond budget or repeated write. Withdraw deferred preparation independently of ordinary reply handling.
2. **Durable scope after withdrawal and cancellation.** A wait, a cap, a cart restriction and a grant for current contents must have independent lifetimes. Classify no response, failed delivery, quoted text, tag content, buyer questions and a new confirmed directive separately. Cross a 526-cent strict replacement with a later approval and a second contact. Reconcile all 480 continuation visits, all 336 timed misses and the 48 trail-store withdrawal misses separately. Reject any revival of a cancelled goal or new authority inferred from a failed response. Keep replacement of a cap reversible independently of the cart rule.
3. **Conditional shipping and several limits.** Preserve comparison strictness, scope, source and unit for each applicable bound. Resolve compatible ceilings to the tightest, keep incomparable amounts unresolved and do not infer exchange rates. Require current, explicit shipping evidence for the affected action and basket. Cross free, paid, unknown, boolean, expired and conflicting evidence with already complete and partial carts. Keep the old 64 delivery failures, 104 recorder failures and broad-extraction losses as controls. Remove either grammar or evidence change separately if verified free orders are blocked or an unsafe action appears.
4. **Operation refusal versus alternative selection.** First test deduplication by operation, item, requested quantity, actual held quantity and evidence revision across normal and proof paths. Allow a new attempt after a verified restock. Separately require opt-in for a replacement and revalidate dependent goods and totals. Check the eight retries, eight wrong purchases, eight tight restocks, partial acceptance and shared versus split endings. Reject suppression of a valid retry, a second uncertain write or an unapproved substitute. Never let a retry policy grant substitution.
5. **Current cart and recovery.** Accept changed identities or quantities into a separate observed snapshot only from a complete, newer authoritative read. Reconcile pending operations, invalidate old payable evidence and require fresh authorization when scope changes. Compare all 32 tracking histories with increases, partial and malformed views, stable carts, uncertain writes and the 24 unfinished recovery cases. Reject any new payment, extra write or exhausted successful path. Keep snapshot reconciliation reversible without relaxing the payment guard.

The detailed [dependency audit](analysis/v102-plan/review-Codex.md) explains why these changes require fresh trials. The 216/256 outdoor result, five partial older suites, unfamiliar language, unknown schemas, hidden fees, incomplete availability and live model behavior remain limitations. Use separate controls for discovery, buyer interaction and final execution before making a broader claim.

## Build acceptance and rollback

Rebuild from the frozen source, with an independent inverse token and syntax check. Require the exact selected digest, size below 900,000, matching working and distribution files, no new static findings, 49 passing current checks and no loss in any earlier suite. The [scratch gates](analysis/v102-plan/gates-Codex.json) compared 161 build targets and 179 team entries with worst identity result zero. Recheck against the available corpus at build time. Keep all earlier numbered versions immutable.

Require the full [archived comparison](analysis/v102-plan/verified-Codex.json), the additional continuations, legacy order and follow-up checks, per-visit effort and interleaving evidence. A single unexplained lost success, added unauthorized dispatch, changed valid receipt, changed contact, unverified model request, increased external work outside the approved records or exhausted previously successful path blocks the affected change. Isolate the smallest change above, reconstruct the candidate and rerun the gates. The remaining 280 primary failures and unchanged chronological risks keep this an evaluation plan. No paid run, new race submission or publication is authorized by this decision.
