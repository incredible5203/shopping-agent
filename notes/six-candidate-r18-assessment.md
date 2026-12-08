# Assessment of the R18 reviews of the frozen R17 set

Kevin R18, Anthony R18 and Wesley R16 reviewed the frozen R17 delivery
`bbd0acdb4` (artifacts `b7662893`, primary build `6fbc0452`, sources `55cb2d77`)
after the [briefing](r17-build-review-briefing.md). This assessment and the
[update plan](six-candidate-r18-update-plan.md) are inputs to the user's final
plan. Anthony builds the confirmed plan, and a paid real-model evaluation of the
built bytes comes before any submission.
[Workflow](submission-review-workflow.md#december-7-2026-paid-real-model-evaluation-joins-the-cycle) ·
[Real-model record](submissions/r17-m0-hot2-2026-12-07/real-inference-repro/README.md) ·
[Evidence](six-candidate-r18-assessment/evidence.json)

| Family | Kevin R18 | Anthony R18 | Wesley R16 |
|---|---|---|---|
| SINGLE | [Review](../miners/01_single_precision/REVIEW_Kevin_six_candidates_r18.md) | [Review](../miners/01_single_precision/REVIEW_Anthony_six_candidates_r18.md) | [Review](../miners/01_single_precision/REVIEW_Wesley_six_candidates_r16.md) |
| MULTI | [Review](../miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r18.md) | [Review](../miners/02_multi_optimizer/REVIEW_Anthony_six_candidates_r18.md) | [Review](../miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r16.md) |
| MIXED | [Review](../miners/03_mixed_adaptive/REVIEW_Kevin_six_candidates_r18.md) | [Review](../miners/03_mixed_adaptive/REVIEW_Anthony_six_candidates_r18.md) | [Review](../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r16.md) |

| Slot | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| S0 | `single_precision.verification_fsm.v24` | 498044 | `5b9e9c5a…af4f21f3` |
| S1 | `single_precision.obligation_graph.v21` | 418257 | `c188340e…1b431130` |
| M0 | `multi_optimizer.constraint_table.v21`, byte-identical to the hot2 upload that scored 0.0 | 487905 | `b5690509…d16e7907` |
| M1 | `multi_optimizer.basket_frontier.v22` | 415195 | `b4faa589…3565f0d2` |
| X0 | `mixed_adaptive.orchestrator.v21`, identical to the briefing run | 648497 | `5537960f…bc6f4c9b` |
| X1 | `mixed_adaptive.transaction_workflow.v20` | 358890 | `1b55117a…f1cdde39` |

## Shared conclusion

**No engine accepts real model output.** All three reviews agree on this, and
the assistant's own replay of the recorded real responses through the frozen
bytes confirms it ([V1, V2](six-candidate-r18-assessment/evidence.json)).

- 17 of 18 recorded episodes stop before any world action.
- X0 passes its first stage once, on the glasses goal, and still never reaches
  the cart.
- The three release rounds after `b393eeb4` did not touch the first stage.

All three reviewers also show that making real output compile is neither
sufficient nor safe on its own:

1. Each engine has more blockers behind the first one.
2. Several wrong-order paths are masked today only because nothing compiles.
   Two of them were reproduced here: [V3 and V4](six-candidate-r18-assessment/evidence.json).
3. Several remediations in the briefing are unsafe as worded.

Sonnet calls dominate real spend, and X0's clean path costs about $2.46 per
run, which is above the $2 qualifying cap.

## Corrections to the briefing

The briefing is the assistant's own record. These corrections supersede it.

| Briefing statement | Corrected statement | Basis |
|---|---|---|
| M1 fails on structured quantity | M1 fails on `kind:"product"` in 3/3 Haiku contracts. A structured quantity appears only on the router goal, and fixing quantity alone fixes 0/3 | V7; Kevin, Anthony M-R5, Wesley W5 |
| M0/M1 have no repair | Each sends one generic retry to the other model, carrying only the exception text. The repair is not validator-guided and does not converge | Kevin, Anthony M-R6 |
| Repair is missing (M0, M1) or does not converge | X0's repair already cites the exact error (`guard_feedback`). It still does not converge, because Haiku fixes the cited error and introduces a new `contains` | Kevin |
| Sonnet/Luna output is truncated | All truncated bodies parse and end in filler, yet each is incomplete. Keep rejecting every `finish=length` body | Kevin S18-7, Anthony S-R7, X-R6 |
| X1 fails on protocol wrapper shapes | Mostly content: `budget_source:'shopper'` 9/9, symbolic operators, `complete:false`, and Haiku echoing the input snapshot (`goals:null`, `profile:{}`). Luna's `length` endings are repetition after a complete object, and 2/4 "Extra data" cases are `finish=stop` multi-object replies. A larger cap fixes neither | Kevin, Anthony X-R5, X-R10 |
| S1 fails on integer `order` | The dining goal has no `order`. The other causes are prose replies (2/3) and the money-debt `coverage_complete:false` route. The integer-rank fix alone clears 0/3 | Anthony S-R6, Wesley W4 |

Some proposed remediations are unsafe as worded. Their safe forms are in the
plan:

- **Textual step cost → integer.** Limits become procedures and every finish
  is refused (X-R2, X18-7).
- **`contains` → `eq`, or widened containment.** Widened containment makes
  "no cotton" and "faux leather" pass (X-R4).
- **Removing interpretive notes.** The engine then buys a listing that violates
  a note-only condition (M-R10).
- **Checkout role from the schema.** `walk_away` becomes the purchase (M-R11).
- **Trusting fixed arguments.** The engine buys `how_many:2` and sends
  placeholders verbatim (M-R9).
- **Unknown objective → none.** This buys the dearer listing (X18-1). Mapping
  canonical minimum-price synonyms is safe.

## Rulings on findings

Most findings were reproduced by their authors from repository copies. A
subset was re-run here (V1-V7).

- **Confirmed** means the finding was reproduced here, or rests on the
  reviewer's reproduced probe with a matched control that is consistent with
  V1-V7.
- **Partially supported** means a valid core with an unsupported extension.

### A. Real-output first stage and post-compile blockers: confirmed

| Engine | Findings |
|---|---|
| S0 | Empty path lists rejected at `compile_checked:758` (V1). Next blockers: the money-unit literal "US_cents"/"US cent" (S-R1, W3, S18-2); an optional `decline_scope` rejecting the whole contract (S18-2); `order:["price"]` with no objective key (S-R2); cart view/remove tools omitted 3/3 (S-R3); "5V" split into 5 + "V" (S-R4). The counts differ only because each reviewer applied a different fix set: Kevin 1/6 bodies compile and none buy, Wesley 1/3 first-stage passes, Anthony 1/3 correct buys after two benign fixes. All three agree that the `[]` fix is necessary but not sufficient. |
| S1 | Integer `order`, prose replies, money-debt `coverage_complete:false`, null path slots, Sonnet `length` (S18-3, S-R6, S-R9, W4; V2). Repair cues name no slot, and S1 sends `previous_contract:null` (S18-4, S-R8). |
| M0 | `complete:false` from notes, purchase role missing, money interval, literal unit (V1). Behind these: `kind` from the request, `US_cents`, "+/-" read as a unit, item key `basket` (M18-4); the rows path wrong in 12/12, with route repair unable to replace it (M-R7); the top-level `stock_ok` never verified (M-R13). |
| M1 | `kind:"product"` (V7), procedure, money and fixed-text checks (V2). A `cart:null` crash (M18-5, M-R8). Runtime stops persist after scripted repair (M-R15). |
| M0, M1 | An empty `sku:[]` crashes the first detail read in 10/12 real contracts (M-R1, M18-3). The `money_bounds`/interval parser accepts 0/30 live budget sentences, while the separate budget path accepts 30/30 (M-R3; Wesley W15 measured the budget path). |
| X0 | Textual step cost, `contains` outside `@title`, Sonnet `length` (V2). After the first stage, five blockers each stop every order: empty `lines_path`/`sku_path`; `requirements_complete:false` in 8/8; a refused rebind from a guessed field to the observed one; `price_unit` without a source; null `category_path` (X18-2 to X18-5, X-R1). No `item_intents` 8/8. The bootstrap veto matches 30/30 goals (X-R9). |
| X1 | Sourced-goal, operator, `budget_source`, objective and snapshot-echo failures; Luna loops (V2; X-R5, X-R10). A moderation HTTP 400 is treated as unknown cost (X-R8). |

### B. Latent wrong orders and safety paths: confirmed, must come before any compile widening

- **M0/M1 budget dropped from the contract (M18-1), P0.** M0 buys 1,501
  against a 1,500 cap and 7,551 on the dining goal, while the honest control
  declines. Re-run here with identical output (V3). M1 rejects the
  context-labelled form, but its flat form is still wrong.
- **Tampered values (M18-2, S18-1).** A value changed while the quote is kept,
  `eq`↔`ne`, a unit absent from the quote, the objective flipped or dropped,
  quantity 2. These give wrong orders in S0, S1, M0 and M1 (Kevin's corpus,
  reproduced from the repo copy).
- **X1 unknown objective → none (X18-1), P1.** It buys the dearer listing 6/6,
  re-run here (V4). The real recorded X1 replies do contain these shapes:
  `{"type":"minimize_price"}`, `{"select":"cheapest_fitting"}` and bare
  strings (V5). The path becomes live as soon as X1 compiles.
- **Lost procedure ledger (S-R5), P0 candidate.** Real Haiku contracts have
  `procedures:[]` and no `clauses` in 3/3 (V6). In Anthony's twins, a contract
  that lost its procedure tail compiles and buys
  (`process_requirement_missed`), while the control complies.
- **Placeholders and fixed arguments (M-R9, S18-6, M18-6, S-R11).** Fixed
  arguments are trusted, and placeholders reach the shopper and the store
  (`"<reason shown to customer>"`, `"<next-page-token>"`, `"<query>"`).
- **Cart and decline roles (M-R2, M-R11).** `requires_cart` is omitted
  (stale-line or empty-cart checkout), and `walk_away` can be labelled as the
  purchase.
- **Luna inclusiveness (W8).** Luna reads "not a cent over" as strict and drops
  the in-stock condition. This is a fidelity risk that a source oracle must
  catch.

### C. Liveness and final-decision gaps: confirmed

- **W13.** M0 and M1 raise `ValueError` on "There's a 38-step limit on this."
- **W14.** Multi pages only with an explicit cursor description. After proven
  absence it stops without declining, although "Nothing found? Just say so" is
  requested.
- **S18-5.** S1 membership questions about accessory rows spend all three
  messages. This is a regression.
- **W18.** Some fresh indifference forms fail in X0 and X1. P2.
- **X0 re-reads.** On glasses X0 re-reads page 2 three times and ends in
  `no_progress_stop`. At tight limits it still buys without asking (Kevin G).
- **W19 stops.** The six conservative S0/S1 stops are correct; D.1 would
  finish them.

### D. Resources

- **S-R10: confirmed.** At the measured $0.0334 per Sonnet call, two Sonnet
  calls per episode across 30 concurrent episodes reach the $2 run cap.
- **X-R7: confirmed as a measurement.** X0's clean path costs $2.46 per run.
  The extension that this caused the v19 MIXED zero is **partially
  supported**. v19 (different bytes) did exhaust its key at about $2.1 per run,
  which is consistent, but the provider error body is unavailable.
- **M-R14 (Sonnet-first reply interpretation, up to about $1.9 per run):
  unresolved.** It is a sensitivity estimate, because no real Sonnet
  interpretation call was recorded.
- **Larger caps: partially supported.** A cap does not fix X1's Luna loops.
  S1/X0 Sonnet truncation needs either a higher Sonnet cap, which changes
  protected model-policy code and is a user decision, or Haiku-first routing.

### E. Fixed, improved and fidelity

- **Kevin's round-17 findings fixed:** S17-3/5/7/9/10, NF1-NF4, NF6, and A, B,
  C, E.
- **Wesley's reruns:** 48 gains, 0/154 dishonest-label buys, and no wrong
  purchase in any rerun.
- **Build fidelity is clean.** 23,609 tests pass. `--check` and
  `review_history.py --check` pass. No identity names two payloads.

### F. Engine preferences

| Family | Kevin | Anthony | Wesley | Assessment |
|---|---|---|---|---|
| SINGLE | S0, narrowly | S0 | S0, provisional | S0 is unanimous |
| MULTI | M1, slightly | M0, not unchanged | M0, provisional | Both share every blocker. Prefer M0 by majority and decide after the paid evaluation |
| MIXED | X0, after its five blockers | X1, on cost | X0, provisional | X0 by majority, but only if its run cost fits the cap. X1 needs objective safety first |

## Notes for the reviewers

- **Anthony.** "Objective synonyms are benign" (mixed review, line 161) holds
  only for canonical minimum-price synonyms. An unknown or omitted objective
  that becomes `none` buys the dearer listing (V4), and the real X1 replies
  contain such shapes (V5).
- **Wesley.** The latent wrong-order paths in section B were not covered,
  although they decide whether compile widening is safe. "Larger caps" do not
  cure X1's Luna loops, which are repetition after a complete object.
- **All.** The assistant's briefing errors in the corrections table above are
  corrected here.
