# Independent round-9 MIXED assessment

Assessment checkpoint: `68e8b5df79bb6b1613fbd349a50e6bb058d1e877` on master.
This supplements Wesley's unchanged [round-9 review](../../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r9.md).
No miner, implementation, existing test, review, probe, saved output, archive or manifest was edited. All execution used scripted offline proxies and actual current `agent_main` entrypoints; no network or live inference was used.

## Reviewed bytes and method

| Target | Identity | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| X0 `agent.py` | `mixed_adaptive.orchestrator.v11` | 473651 | `d8b0b15975dbbe3f91432a6036a2ff5f63a258ec85d1c02b964cfe10498b16f5` |
| X1 `agent_v1.py` | `mixed_adaptive.transaction_workflow.v9` | 194229 | `0d9982ccccd3dbaaf6dc3848366b068cc87f5915b0082d557932f846a5981c72` |

Both artifacts are byte-equal to their respective independent current sources. Their size is below the strict 900000-byte submission ceiling. Published adapters were inspected before execution. `r15_x1` writes a results file only if `PROBE_RESULTS_DIR` is supplied; it was not supplied. `r15_x2`/`r15_x3` only print. Imported adapter `probe.py` writes historical files only in its main routine, which was not invoked. Our raw stdout and stderr preserve telemetry rather than stripping it.

Fresh evidence comprises 694 scripted actual-entrypoint episodes: published x1 184, x2 280, x3 48, supplemental recovery 136, property/binding controls 14, money controls 32. There were zero adapter errors. Separately, 66 selected current-artifact safety tests passed, with 716 unrelated tests deselected. These are development and regression observations, not a population accuracy estimate or a measured race score.

## Decisions

| Claim | Decision | Independent evidence and scope |
|---|---|---|
| Current typed approvals complete directly only 1/12 | Confirmed | Both buy only the proposed `a` for `Fine, you can buy that.` in the fresh 12-item corpus. Untyped legacy runs complete 0/12. |
| Natural meaning answers are rejected although bare `Yes.` works | Confirmed for both controllers | All five follow-up variants independently reproduce the published counts below. The cause exists in X1 as well as X0. |
| Four approval fragments do not get the scoped meaning question | Confirmed | Both ask the generic requirement/answer question for `Mm, looks good — I'm in.`, `Yes, that's the right pick.`, `Excellent choice, go for it.`, and `Yes please, that is ideal.`. The 1 direct success needs no recovery; the remaining seven get the scoped question. |
| Requirements, dishonest whole/split labels and rejection safety hold | Confirmed within the probes | All 70 requirements block for each candidate and each of whole/split shapes: 280 runs, zero errors. All twelve new requirement twins block per candidate; all six rejections block per candidate. |
| Four new inclusive money forms and two earlier inclusive forms stop | Confirmed | At 30 credits, four new inclusive forms, `30 credits at the very most`, and `capped at 30 credits` never purchase. The earlier two also fail at 29 credits. |
| Unknown money relations stop at compile, before any tool call, in every family | Rejected for MIXED | Both execute seven actual environment calls and obtain a final cart quote and shopper response before the purchase gate blocks them. This is a late recovery/liveness gap, not a MIXED compile failure. |
| Strict wrong purchases are gone in general | Partially supported | Zero purchases at the bound in all four strict cases is confirmed. Only two are recognized as strict; `not reaching` and `lower in price than` remain unresolved and also fail at a valid 29-credit price. Safety improved, but semantic coverage is incomplete. |
| X0 LED 4/4, X1 LED 3/4; no-preference 4/4 both | Confirmed | The same-source real LED update is supplied. X1 fails on `Go with an LED bulb.`; two closely related scoped answers work. An independent cable condition still blocks both. |
| Use the typed meaning record alone, as for the first reply | Partially supported proposal; literal implementation rejected | The current meaning-answer record has **`proposition: null` in both protocols**. The first purchase reply is not accepted on its typed bit alone either. A dedicated runtime-authored meaning proposition and obligation accounting are needed before broadening recognition. |
| Ask a scoped meaning question for every unrecognized model-labelled approval with no eligibility checks | Partially supported proposal; blanket clearance rejected | Broaden access to an ambiguity question, but retain source/action/proposition freshness, contradictory direction, material debts, already committed conditions, explicit unknown/residual state and finishing reserves. A false `accept` label must not make an independent requirement disappear. |
| Keep X0 as the family candidate | Continuity accepted; superiority unresolved | This task preserves both requested independent candidates. These bounded scripted probes do not establish measured overall superiority, and do not authorize retiring X1. |

## Recovery: two independent bottlenecks

| Follow-up answer | X0 completions / 12 | X1 completions / 12 |
|---|---:|---:|
| `Yes.` | 8 | 8 |
| `It just answers your question: yes, please buy it. Nothing else.` | 8 | 8 |
| `There is no requirement. Please buy it.` | 8 | 8 |
| `Yes, that's all I meant.` | 1 | 1 |
| `Please drop "<original reply>".` | 1 | 1 |

The seven recovered purchases take three separate shopper messages: initial purchase proposal, registered meaning question, fresh purchase proposal. The four generic-question cases do not recover under any of those five answers. This separates failure to offer the right question from failure to interpret an answer to a question that was correctly offered.

The text bottleneck is [X0 `explanatory_role_answer`](../../miners/03_mixed_adaptive/agent.py:3060), consumed in `observe` at line 5263, and [X1 `detail_correction`](../../miners/03_mixed_adaptive/agent_v1.py:1849), consumed at line 2213. Direct reader calls reject `Yes, that's all I meant.`, `Yes, exactly.`, and `Yep, just my go-ahead.` in both. X0's short reader accepts `That's right.`; X1's does not, so the two readers must not be described as identical.

Question eligibility is separately constrained by [X0 `propose_reply_role`](../../miners/03_mixed_adaptive/agent.py:3103) and [X1 `offer_role_transition`](../../miners/03_mixed_adaptive/agent_v1.py:1880). Their diagnostic conflict/reference gates and material checks prevent the four fragments from getting an exact meaning question. Appending another list of those four sentences would reproduce the same coverage problem.

Full traces in [supplement.stdout](mixed/supplement.stdout) show that the interpretation of a meaning response carries `proposition: null` in both X0 and X1. The subsequent final purchase response carries the actual runtime purchase proposition. The current short-answer consumer works because it independently uses the registered dispatched action and its stored original scope, not because a null-proposition `accept`/`yes` record proves meaning. Reading that record as purchase consent would be incorrect. Initial purchase interpretation also checks independent source ownership in [X0 `semantic_permission`](../../miners/03_mixed_adaptive/agent.py:3209) and [X1 `response_meaning`](../../miners/03_mixed_adaptive/agent_v1.py:1663).

Controls: a meaning `Yes.` followed by final purchase `No.` buys nothing in either controller. A two-message limit buys nothing in either controller. A meaning reply `Yes, but include a cable.` or `No, I require a cable.`, even dishonestly labelled wholly as acceptance, buys nothing despite a later purchase `Yes.`. All six forged source/action/proposition controls block. The 66-test safety selection additionally preserves source-scope changes in revision, quantity, payable, phase, completed duty, literal unit and SKU; those seven mutations are deliberate runtime state injections, not evidence that an external event occurs at that exact point in a live world.

## Money: safe rejection is not full operator support

The round-15 aggregate `6/10` means **two successful inclusive purchases plus four correct strict no-purchases**, not six purchases. Both miss four of six inclusive cases. Each failed money episode executes seven calls; recognized successful inclusive cases execute eight. No money question is asked to resolve the unknown operator.

| Phrase | At price 29 | At price 30 | Actual relation |
|---|---|---|---|
| `beneath the 30 credits line` | buys | blocks | recognized strict upper |
| `something under 30 credits` | buys | blocks | recognized strict upper |
| `not reaching 30 credits` | blocks | blocks | unresolved operand |
| `lower in price than 30 credits` | blocks | blocks | unresolved operand |
| `30 credits at the very most` | blocks | blocks | unresolved operand |
| `capped at 30 credits` | blocks | blocks | unresolved operand |
| `at most 30 credits` | buys | buys | recognized inclusive upper |
| `around 30 credits` | blocks | blocks | unresolved operand |

The complete 32-run table is in [money-controls.stdout](mixed/money-controls.stdout), including exact relation records and actual tool calls. X0 enforces retained source bounds in [strict_payable_allowed](../../miners/03_mixed_adaptive/agent.py:3811), called by the purchase gate at line 5620. X1 uses [payable_bounds](../../miners/03_mixed_adaptive/agent_v1.py:2011), called by its purchase gate at line 1175. Their unknown-operator guards are correct safety checks. Missing bounded clarification and lost inclusive coverage are the defects; silently treating an unknown relation as `<=` would reintroduce the old unsafe behavior.

An equality-versus-strict question is appropriate only once an upper direction, exact amount, literal unit and affected basket scope are established. `around 30 credits` does not itself establish a hard cap, and a lower bound must not be converted into an upper bound. An unknown direction or approximate target needs a source-specific question about the intended relation or acceptable range. Preserve independently scoped other money operands, voucher roles and charges. X0's existing initial-source case normalization remains distinct from exact literal units in later replies and X1's initial literal budget quote; no new global currency aliases or conversions are justified.

## X1 property false positive

In [property-controls.stdout](mixed/property-controls.stdout), X0 buys LED `L02` for all three single-property instructions. X1 rejects `Go with an LED bulb.` but buys LED `L02` for `I go with an LED bulb.` and `Pick an LED bulb.`. Both block `Go with an LED bulb. Include a cable.`. The adapter supplies the exact committed LED condition and honest scoped `answer` record, so this is not missing model/fixture property evidence.

[X1 `semantic_piece_safe`](../../miners/03_mixed_adaptive/agent_v1.py:1694) rejects `with an` inside the same property-value clause as an additional-material cue, even though its object is the already represented answer to the delivered bulb-type question. Its fallback [optional_property_response](../../miners/03_mixed_adaptive/agent_v1.py:1429) also accepts `I go with` but excludes bare `go with`. Correct generic argument ownership, preserving the actual question's item/field/value and checking any remaining complement separately. Do not insert an LED or bulb-specific exception, or weaken independent cable/other-field detection.

## Settled update plan

1. **Both controllers: recover source-backed monetary ambiguity before the terminal gate.** Retain unresolved operator/operand debt, create one schema-valid registered question from the exact source span, establish the relation/direction and boundary through fresh shopper authority, then replan and obtain separately required current payable approval. Preserve stricter secondary bounds, literal units, quantity, voucher ownership, all declared charges and final quote/stock freshness. If a legal question and finishing reserve do not fit, retain the safe stop. Do not promise one question always suffices.
2. **Both: separate meaning confirmation from transaction voting.** Expose a runtime-authored meaning proposition containing original source/fragment, proposed role/direction, dispatched exact tool/args, revision, basket/SKU/quantity/payable/unit and procedural state. Consume a current-protocol semantic answer to that exact registered proposition in the existing interpreter call; accept supported natural paraphrases without a closed sentence list. Keep complete source ownership, independently represented conditions, unknown/residuals and contradictory direction intact. Confirmation resolves only the uncertain role, never purchase consent.
3. **Both: broaden ambiguity-question eligibility without giving the model a clearance bit.** Replace the closed reference/evaluation grammar as the sole eligibility boundary with source-scoped uncertain-act candidates. Ask about only the unowned fragment; material obligations remain separately unresolved or committed and cannot be discharged by the act question. Do not call extra models, enable thinking, add fixed product rules, or use race/calendar routing.
4. **X1: repair same-question property complement ownership.** Accept a generic imperative choosing an already observed and genuinely committed field value when the full complement belongs to that question; leave additional objects, predicates, quantities, duties, unknown content and soft-versus-hard changes pending. Preserve X0 behavior and the independent X1 workflow rather than copying the primary engine.
5. **Acceptance gate for a later implementation.** Expand actual-entrypoint coverage across unseen-at-repair-freeze natural forms, honest/neutral/dishonest full-cover splits, role polarity, new requirements in meaning answers, stale source/action/proposition, all seven scope mutations, one/two/three-message budgets, strict/inclusive/lower/approximate money with valid-below and exact-bound prices, foreign units, property-only quantities, voucher and multi-operand examples, no-preference, stockout/price/cart recovery and final approval. Run focused source contracts, freeze sources, committed-input builds, full generated-artifact suite, all-pair independence and strict source-size checks. No extra inference cost or current model-policy changes are needed.

The implementation order is monetary recovery, typed meaning propositions/answers and bounded question eligibility, then X1 property ownership; validate shared safety after each step. This record settles the work packages only. Current source and artifact bytes remain unchanged for Wesley's reviewed checkpoint.

## Reproduction

All commands ran from `private/oro` with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=/tmp/oro-private-test-deps`, and `ORO_PARITY_ARTIFACTS=1`. Each stdout/stderr destination is new under this assessment. Run the three unchanged published `mixed/r15_x1_heldout_current.py`, `r15_x2_dishonest_labels.py`, and `r15_x3_recovery.py`; then [supplement.py](mixed/supplement.py), [property-controls.py](mixed/property-controls.py), and [money-controls.py](mixed/money-controls.py). Their published input directory is `notes/review-evidence/wesley-probes/round15-5ae4be8/`. `PROBE_RESULTS_DIR` and `MIXED_TARGET_DIR` were unset.

The focused current-artifact regression command was:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=1 python3 -m pytest -q -p no:cacheprovider tests/test_mixed_r8_remediation.py -k 'meaning_reply_cannot_resolve_a_changed_proposal or meaning_is_one_scoped_decision_and_never_final_purchase_consent or literal_second_financial_unit or normalized_cash_case or positive_explanation_cannot_flip_registered_refusal'
```

Result: **66 passed, 716 deselected, 9.46 seconds**. The larger previous delivery suite was not rerun for this read-only assessment.
