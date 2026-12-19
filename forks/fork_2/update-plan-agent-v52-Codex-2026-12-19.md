# fork_2 v52 development decision

December 19, 2026 in Berlin · [Coverage by format](analysis/v52-plan/coverage-Codex.md) · [Review of v51](analysis/v52-plan/review-agent-v51-Codex.md) · [Test criteria](analysis/v52-plan/protocol-Codex.md) · [Experiments and reproduction](analysis/v52-plan/README.md) · [Audit](analysis/v52-plan/audit-Codex.json)

**Develop A and B together after the verified space reduction. Keep v51 frozen. Release remains blocked.** A recognizes a customer's payment veto at the last required price notice. B ends the blocked attempt when there is no further authorized work. The design works across the five tested store and request configurations. It does not choose a route by world, category, product identity, validator or contest phase. The largest unproven score opportunity is completing the right basket after learning missing needs and preserving mandatory contacts.

## Fixed controls and implementation order

The [v51 version record](agent_v51.json), [source](agent_v51.py), working source and distribution agree at `bac329ba09d9388bf88878895cb34bf149e3c121`. All experiments use temporary agents. [The generator](analysis/v52-plan/trials-Codex.py) and [manifest](analysis/v52-plan/sources-Codex.json) specify the exact accepted changes. If a candidate differs, repeat the comparisons before installing it.

| Order | Change in scope | Bytes | Rollback |
|---|---|---:|---|
| 0 | Freeze control, SHA-256 `6dfcc3a1f077599c52de5c507dc943d00d4fae856b317bc1d18c7c940a2bffa4` | 899,761 | Retain v51 and its records unchanged. |
| 1 | Remove spaces around 1,400 operators. Restore every location in reverse verification. Require identical tokens, syntax and compiled logic. | 896,961 | Restore the saved spaces or the exact control. |
| 2 | A alone in `Interview.note_reply` and `CartGate.tell_total` | 898,297 | Remove both edits together. A alone increases work and cannot ship. |
| 3 | B alone in `Loom.turns` | 897,595 | Remove the single branch. B alone has no marker and no effect. |
| 4 | A+B built in either order. SHA-256 `6b740174b35e234b89927021e1f383bae91fbc212053003d7befc6ecb4a0e163` | 898,931 | Revert A and B as a pair for any failed comparison. Rebuild and compare both active files with v51. |

### A. Keep the buyer's veto attached to the delivered notice

1. Use the existing successful receive path. Limit this change to the first and only permitted customer contact, one unconditional process step, the generated total declaration, no preceding answer and no active mandate. Exclude instructions that give the response a literal, quotation, inscription or similar purpose. This is a conservative wording filter. It cannot certify every phrasing.
2. Read the actual reply, allowing at most two nested reply envelopes. Require consistent customer, buyer or user identity wherever supplied. Every supplied sent or delivered flag must be true. Unknown wrapper keys, another speaker, a transport failure or ambiguous nesting cannot supply a new instruction through this path. Do not flatten unrelated words into a permission decision.
3. Match a whole negative payment or checkout instruction, or an explicit statement of self-payment, optionally after one simple preference. Do not infer consent from a preference, evaluate conditional limits here or remove a cancellation. Mark only the message ordinal and current store step. Apply a payment hold when the successful `tell_total` call records that same turn. Preserve the existing basket refusal and payment conditions. Bind the new terminal marker to the exact saved cart mark, amount, unit and step.
4. Keep write authority independent. The marker cannot permit or prohibit a cart operation. The existing buyer veto may outlive a cart revision. Only the matching notice can enable B. Preserve the observed internal difference on “Please do not check out.” and all original public actions in [the revision checks](analysis/v52-plan/rebind-Codex.json).

### B. Close the same local denial on both paths

After `answer_turn`, require the local `checkout_blocked` reason to be `Payment withheld`, a current hold, exactly one proposed call, exhausted contact capacity, the identical final notice and step, one unconditional completed total duty, no pending write, reserved operation, stock or price refresh and an existing unambiguous refusal action. Use `decline_now`. A missing local result must have no effect. Do not depend solely on `held_call`. Automatic completion via `order_proven` can bypass that forwarding step. Leave store refusals, stock recovery, separate approval, outstanding questions and the v51 price branch alone.

## What qualified and what failed

[The public entry experiment](analysis/v52-plan/stores-Codex.json) crosses five store/request configurations, 14 and 30 allowed steps, zero and 31 cents of tax, and 16 buyer responses. All configurations have 64 histories. Public actions are compared individually. The agent's tools are real local calls and the model responses are scripted.

| Configuration | Correct v51 → A+B | Prohibited charges v51 → A+B | Lawful purchases retained | Model requests before and after |
|---|---:|---:|---:|---:|
| Single kind, one unit | 40 → 60 | 20 → 0 | 24 | 700 |
| Single kind, three units | 40 → 60 | 20 → 0 | 24 | 700 |
| Mixed store, one requested kind | 40 → 60 | 20 → 0 | 24 | 744 |
| Mixed store, two requested kinds | 40 → 60 | 20 → 0 | 24 | 862 |
| Compound basket, three kinds and four units | 40 → 60 | 20 → 0 | 24 | 1,014 |
| Total | 200 → 300 | 100 → 0 | 120 | 4,020 |

A alone adds 520 model requests and 50 store actions. B alone and the layout control match v51. A+B keeps 2,578 store actions, 320 contacts, the same scripted cost and 4,020 requests. In each of 100 repaired cases only the final checkout becomes a decline and the receipt disappears. The 20 missed lawful orders remain. No gain in lawful completions or official score is established.

* [First design](analysis/v52-plan/first-stores-Codex.json) corrected 80 cases but missed a nested self-payment form and spent another model request on eight compound histories. The automatic path did not set `held_call`.
* [Second design](analysis/v52-plan/second-stores-Codex.json) passed that shop but read `checkout_blocked` unconditionally. The pre-action loop control raised `AttributeError`. [The final trace](analysis/v52-plan/routes-Codex.json) reproduces the failure and the safe default. On both paths a blanket local stop declined in 16 of 18 altered states. The selected guard continued in all 18 and ended only the unchanged case.
* [Crossed authority tests](analysis/v52-plan/boundaries-Codex.json) retain 72 successful revisions, improve the original notice replies from 8 to 12 of 12 and the additional contexts from 14 to 20 of 23. Earlier dialogue, another contact and unresolved price wording require separate work. The trial does not solve general authorization.

The [reordered shop comparison](analysis/v52-plan/rotation-Codex.json) crossed the five configurations with new goods, packs and renamed tools. Each of four groups improved from 5 to 15 correct outcomes out of 20. The recorded outcomes matched across isolated imports, homogeneous blocks and both mixed orders within each source. The tool roles were supplied. A separate [linked product check](analysis/v52-plan/links-Codex.json) found ten missed same-property plans. Trusting the cached value restored ten but produced 20 invalid plans under adverse evidence. Bind a reference to its field and revision before considering that change.

## Work order across store and competition formats

The following investigations are prioritized by potential main-race benefit. Only A+B has cleared the development gate. The safety checks apply to every later stage. [Evidence and counterexamples](analysis/v52-plan/review-agent-v51-Codex.md) establish which shared facts are needed and which decisions must stay separate.

| Priority | Share across all stores | Separate decision and mandatory rejection test |
|---|---|---|
| 1. Complete valid orders under contact pressure | Keep the item, recipient, actual field, question, answer and unresolved status together. Reserve the exact messages for remaining choice, disclosure and approval, plus the ending step. | Separate interpreting the reply, choosing the next question and committing a purchase. Test ordinary shopping, hidden needs, approval, both, no contact, a failed contact and a genuine correction. Reject any lost earlier answer, displaced duty or successful question. A forced repeat exchanged 20 gains for 20 losses. |
| 2. Identify products and their evidence | Retain revisable per-category evidence, including uncertain or mixed outcomes. Bind the observed detail to the request, seller, variant, field, reader and revision. | Test category discovery independently of detail merging, pagination, reference resolution and candidate ranking. Protect late category discovery and the four correct unfamiliar-key cases. Requiring the open reader alone still produced ten invalid orders on 55 histories. Require explicit proof of subject and freshness before opening any new payment path. |
| 3. Prove a feasible and economically better basket | Reuse current item, quantity, unit, stock, price, fee and recipient evidence. Compare all hard requirements before the objective. | Test property naming, measurement conversion, shared stock and optimizing an existing cart individually. Preserve all 230 correct product histories. Reject accepting package dimensions, accidental scale matches, partial coverage, forbidden replacement or a lost valid cart. |
| 4. Interpret receipts and recover | Bind line IDs, counts, charges, units and current revision to one verified bill used by notices, approval and dispatch. | Keep reads, absolute writes, replacement, incremental updates and pending writes distinct. Test hidden fees, stale totals, equal-price substitutions, conflicting amounts, stockout, shared terminal tools and a last-action budget. Even the trusted read trial exposed a new prohibited payment. Reject the reader until the authority interaction passes. |
| Release prerequisite. Understand payment changes | Bind speaker and message purpose once. Apply preference, price, veto, withdrawal and explicit approval separately. | Test prior answers, spare contacts, nested envelopes, literal copy, multiple clauses, strict limits, a reduced cap, withdrawal of a limit and withdrawal of consent. Never enable a payment by clearing a general refusal or treating a disclosure as consent. |
| Release prerequisite. Protect cart operations | Preserve the initial cart, operation, authorized arguments and current cancellation state. | Check add, removal, replacement, quantity, price change, explicit restart and stock repair at dispatch. A valid final basket cannot excuse an unauthorized intermediate action. Preserve valid prefilled payments. Reject a lost restart, discarded ceiling or unauthorized edit. |

Test future changes alone, against the shared evidence reader and in every interacting subset. Pair a no-change history with a genuine revision. Vary short and long horizons, contacts, tasks with a valid order and tasks requiring refusal. Stop recorded inference at the first changed request. Compare per-case outcomes, messages, writes, charges, coverage, terminal state and resource use. If any earlier success or repair is lost, a new unauthorized action appears or the outcome cannot be explained, remove the responsible change and rerun the dependent combinations.

## Installation and release conditions

* Regenerate the exact [manifest](analysis/v52-plan/sources-Codex.json) and verify all 1,278 signatures and the syntax outside the three selected methods. Rebuild the distribution with the repository builder. Require strict UTF-8 below 900,000 bytes, independent team comparison, no static findings, reachable substantive changes and the existing model contract. There are 1,068 usable bytes in the selected trial. [The trial builder](analysis/v52-plan/build-Codex.json) examined 76 comparison inputs. The largest unpublished similarities were 0.317380 for structure and 0.755738 for prompts. Repeat against current peers at build time.
* Repeat all [current checks](analysis/v52-plan/gates-Codex.json), the [earlier controls](analysis/v52-plan/controls-Codex.json) and [regressions](analysis/v52-plan/regression-Codex.json). Retain 49 current passes, 3,531 passes on 4,156 cases, 1,318 preservation controls, 540 product and 292 checkout probes, all 362 comparable replays and their 252 recorded wins. Eight earlier divergences remain unknown. Preserve the 672 recovery histories separately from the 672 authority histories. Add a new shop with different goods, terms and tool shapes before freezing.
* The 672 authorization cases still include 156 prohibited payments and 24 prohibited cart changes. Another 288 mixed answers retain 168 prohibited payments. The release check must fail while these defects remain. A safe development comparison is insufficient for submission. Require a separate release decision, qualification and measured main-race evidence before recommending promotion. No live action is part of this plan.
