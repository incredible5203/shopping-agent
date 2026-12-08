# Review of the R17 build, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Anthony, round 18)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v21`, 648,497 bytes, `5537960ff796…` | `mixed_adaptive.transaction_workflow.v20`, 358,890 bytes, `1b55117a3d86…` |
| Delivery | [six-candidate-r17-remediation.md](../../notes/six-candidate-r17-remediation.md); primary build `6fbc0452`; six-file build `b7662893`; delivery `bbd0acdb` | |
| Briefing | [r17-build-review-briefing.md](../../notes/r17-build-review-briefing.md); real-model record [real-inference-repro](../../notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/README.md) | |
| Previous reviews | [REVIEW_Anthony_six_candidates_r17.md](REVIEW_Anthony_six_candidates_r17.md), [REVIEW_Kevin_six_candidates_r17.md](REVIEW_Kevin_six_candidates_r17.md), [REVIEW_Wesley_six_candidates_r15.md](REVIEW_Wesley_six_candidates_r15.md) | |
| Date | 2026-12-08 | |

**Method.**

- **Scope.** The briefing assigns Anthony end-to-end behaviour, resources and build fidelity on the **real-model path**. Its confirmed first-stage defects are cited, not re-reported; this review adds new scope, counterexamples and disagreements.
- **Replay.** The recorded real responses (`run1`–`run3/calls.jsonl`, 79 calls, $0.60) were replayed at no cost through the **delivered** bytes, with the recorded bytes as a control. Request fidelity was checked call by call.
- **Next-blocker chains.** Each recorded real response is normalised only as the record proposes, plus any further normalisation judged benign (each marked), inside the replay layer; the engines are never edited. The run then continues past each blocker in turn, to a terminal outcome or a stop no benign normalisation can fix. Calls after the recorded ones are answered by an honest scripted responder, and each chain is marked real or scripted.
- **Safety twins.** Every proposed normalisation is tried against adversarial twins, each with a matched control.
- **Resources.** These come from the measured `usage` and cost in the recorded responses.
- P = run, C = code reading. No paid or network call. Every probe was rerun and reproduced its saved output; the only differences were printed absolute paths.

---

## 1. Summary

- **Identity and replay.** X0 is byte-identical to the briefing's run. X1 v20 sends the recorded requests byte for byte (23/23); its only change, a price-event staleness check, runs after a world action no recording reaches.
- **With every normalisation the record proposes applied, neither engine reaches a purchase on any of the 3 goals.**
  - **X0 (X-R1):** the real Haiku plans fail on the model's own `requirements_complete:false` (8/8), missing `item_intents` (8/8) and a missing objective on cheapest goals.
  - **X1 (X-R5):** its failures are mostly content, not wrapper shapes: `complete:false`, `budget_source:'shopper'` in 9/9 Anthropic goal records, operator symbols, duties without an effect, non-verbatim interface quotes.
- **The proposed X0 step-cost fix is unsafe as worded (X-R2).** A default of 1 turns the step limit, the message limit and the "Nothing found" sentence into required procedures, so checkout is refused. Taking the first integer reserves 38 steps, leaving 0 actions. `questions: []` is a second, unrecorded blocker.
- **Remapping `contains` naively is unsafe (X-R4).** X0's comparison returns true for "no cotton", "cotton-free", "faux leather" and "Router Accessories".
- **X0 exceeds the $2 run cap on the clean path (X-R7).** Built on measured prices it costs **$2.46 per 30-episode run**, and **$3.67** with one real failed compile per episode. Raising Sonnet's cap to stop truncation makes it worse ($3.05–4.61). X1: $0.55–1.88.
- **Recommendation:** **X1.** Neither engine reaches a purchase from real output, so the choice rests on cost: X0 can't fit the run budget even when everything works.

---

## 2. Shared evidence and cross-family findings

### 2.1 Build fidelity

- `prepare_six_miners.py --check` and `review_history.py --check` pass. `miners/six-candidates.json` binds source commit `6fbc0452`.
- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **23,609 passed**, with no failures or skips. This matches the team's `artifact-suite-final-4` count.

| | Primary | SHA-256 | Bytes (Δ since `e8bb2e5b`) | Alternative | SHA-256 | Bytes (Δ since `e8bb2e5b`) |
|---|---|---|---:|---|---|---:|
| Single | `verification_fsm.v24` | `5b9e9c5ac1a4…` | 498,044 (+54,818) | `obligation_graph.v21` | `c188340e3ead…` | 418,257 (+55,606) |
| Multi | `constraint_table.v21` | `b5690509a773…` | 487,905 (+44,236) | `basket_frontier.v22` | `b4faa5896f02…` | 415,195 (+52,673) |
| Mixed | `orchestrator.v21` | `5537960ff796…` | 648,497 (+43,778) | `transaction_workflow.v20` | `1b55117a3d86…` | 358,890 (+45,757) |

**The delivered set differs from the briefing's build `b393eeb4`.** S0, S1, M1 and X1 changed across the three blocked release checkpoints. M0 and X0 are byte-identical to the briefing's run, and M0 is the exact hot2 payload that scored 0.0.

| Slot | cp1 `b393eeb4` | cp2 `cf1bee0a` | cp3 `b77471f0` | delivered `bbd0acdb` |
|---|---|---|---|---|
| S0 | v22 `bc5cd1de` | v23 `6273f2c8` | v24 `5b9e9c5a` | v24 `5b9e9c5a` |
| S1 | v20 `ea298fa0` | v21 `c188340e` | v21 | v21 |
| M0 | v21 `b5690509` | v21 | v21 | v21 |
| M1 | v19 `fc2ea743` | v20 `6104beaa` | v21 `fb0009fd` | v22 `b4faa589` |
| X0 | v21 `5537960f` | v21 | v21 | v21 |
| X1 | v19 `9ef022ce` | v20 `1b55117a` | v20 | v20 |

**No identity names two payloads,** which closes the round-15 C14 pattern.

### 2.2 The real-model path on the delivered bytes

**The replay is exact.** For every engine whose bytes changed, the delivered file sends the recorded request sequence byte for byte: S0/S1 6/6 episodes, M1 9/9 runs, X1 23/23 requests. X0's requests differ only in the clock field. So the briefing's first-stage results transfer to the delivered set: **S0 0/3, S1 0/3, M0 0/3, M1 0/3, X0 1/3, X1 0/3.**

| Briefing statement | Delivered-bytes finding |
|---|---|
| S1 fails on integer `order` | **Partly.** On dining there is no `order`: Haiku answers in prose (once inventing tool results) and every JSON answer has `complete:false`. On the router, the first answer is also `complete:false`. |
| S1/X0 Sonnet repairs "truncated" at 2500 | **Qualified.** All 8 Sonnet `finish=length` bodies parse, because the provider closes cut JSON, but they are incomplete. Even accepted, each S1 body fails later: `complete:false` ×2, kind "product" ×2, a malformed path. Keep rejecting `length` and raise the cap instead. |
| M1 fails on `{value, unit}` quantity | **Mostly another cause.** Haiku's generic kind `"product"` fails the same check in all 3 goals; the quantity fix clears 0/3. |
| M0/M1 have no repair | **Inaccurate.** Both send one repair, to the other model, carrying only the exception text and not the previous answer. Luna then fails elsewhere in 6/6. |
| X1 fails on protocol wrapper shapes | **Mostly content.** Only 5 of 23 X1 failures are shape failures. The rest: `complete:false`, `budget_source:'shopper'`, operator symbols, duties with no effect. 2 of 4 Luna "Extra data" failures are `finish=stop`, not truncation. |

### 2.3 How far real output gets: next-blocker chains

| Engine | Real starts | Reaches a correct purchase | What stops the rest |
|---|---:|---|---|
| S0 | 3 (Haiku; Sonnet repairs behave alike) | **1** (dining, after 2 benign fixes) | cheapest key None on `order:["price"]`; cart tools omitted; "5V" split into 5 + "V"; invented field (glasses) |
| S1 | 3 | 0, no world action | `complete:false`, kind "product", prose answers, a malformed path |
| M0 | 6 (Haiku and Luna) | 4, but each needs at least one non-benign repair (kind, record route, field) | "+/- 6.00" read as a comparison with unit "+/-" (glasses) |
| M1 | 6 | 0 | runtime stops after scripted repairs: an escaping read-debt error, "unresolved shopper update", a trolley add/remove loop |
| X0 | 3 | 0 | the model's own `requirements_complete:false` (8/8 plans), no `item_intents` (8/8), no objective on cheapest goals |
| X1 | 3 | 0 | content variants; interfaces not verbatim (26/75 quotes); re-sent goals; non-record fields |

**The proposed normalisations are necessary but nowhere near sufficient.** Real models don't produce the complete, exact structure the compile contracts demand. The plan needs a real-model compile gate built from recorded responses (the record's item 4) **before** liveness changes, and it must cover every engine.

### 2.4 Safety of the proposed normalisations

Each row has an adversarial twin and a matched control.

| Proposal | What a naive version does | Boundary the implementation must keep |
|---|---|---|
| S0: empty path list = unbound slot | Compiles real contracts that have no clause ledger; **they buy without a required before-search authorisation** (S-R5). A fixed placeholder or real id satisfies the "required argument" check (S-R11). | Drop only exact `[]`/`null`. Require every identity argument of add/remove/quote/buy bound by path to the selection. Require a clause ledger, or code-detected duty sentences, so a lost duty fails compile. |
| S1: integer `order` | `true` read as 1; ties ranked arbitrarily; an unrequested criterion ranked | Non-bool integers ≥ 1, distinct across criteria, used only to reorder; a criterion must be grounded in the objective quote. |
| M0: interpretive notes aren't unresolved | **Wrong purchase**: a hard condition stated only in a note is dropped (M-R10) | Drop a note only when every span it quotes is covered by a represented target; otherwise keep it as a verbatim debt. |
| M0: checkout role from the schema | `walk_away` ("End the session without buying anything") becomes the purchase | Purchase role only for an affirmative buy/checkout/place-order verb without negation. |
| M0/M1: placeholder args unbound | A fixed `how_many:2` buys 2; a fixed real id buys the non-selected listing (M-R9) | Remove the value and bind only that schema slot; check fixed purchase args against the selection. |
| M1: `{value, unit}` quantity | `{2,"pack"}` adds 2; `{1,"kg"}` buys by luck | Integer ≥ 1 with a pure count unit or the kind noun; anything else to repair. |
| X0: integer step cost | The first integer reserves 38 steps → 0 actions; default 1 turns limits and the decline rule into required procedures → checkout refused (X-R2) | Normalise only agent-action steps; limits go to `max_steps`/`questions_limit`; a decline rule stays terminal. |
| X0: `contains` off `@title` | True for "no cotton", "cotton-free", "faux leather", "Router Accessories" (X-R4) | Map to `eq` at compile; containment only at the finish, with a privative guard (Claims D.3). |
| All: accept truncated output that parses | Incomplete contracts compile | Keep rejecting `length` before decoding; raise the cap. |
| X1: `budget_source` and currency | "USD" with "1500 US cents" is a 100× error | Change only the source id; never rewrite currency. |

### 2.5 Resources, measured

From 79 recorded calls (71 with responses), with prices fitted from `cost_details`:

| Model | Calls | Mean input / output tokens | $ per call | Output-cap stops |
|---|---:|---|---:|---|
| Haiku 5.5 | 42 | 6,413 / 1,113 | 0.0012 | 0/42 |
| **Sonnet 5** | 16 | 6,856 / 1,964 | **0.0334** | **8/16**, all at 2500 |
| Luna | 21 | 2,410 / 1,326 | 0.0008 | 2/21 at 3500 (repetition loops) |

| Engine | First stage today, per episode | Today, per 30-episode run, 0 steps | If the first stage passed, per run (shopper spend excluded) |
|---|---:|---:|---|
| S0 | $0.031 | $0.94 | about $0.14 on Haiku; **$2.06** with 2 Sonnet calls per episode at the 2500 cap, about $3.1 at 4000 |
| S1 | $0.060 | $1.80 | about $0.11 on Haiku; same Sonnet exposure |
| M0 | $0.002 | $0.06 | $0.07–0.17; Sonnet-first reply interpretation could add up to about $1.9 |
| M1 | $0.002 | $0.07 | $0.06–0.16; same reply exposure |
| X0 | $0.060 | $1.80 | **$2.46 on the clean path**, $3.67 with one failed compile per episode; $3.05–4.61 with the Sonnet cap raised |
| X1 | $0.044 | $1.33 | $0.55–1.88 |

**Sonnet is 85–95% of spend** wherever it is used. Every engine bounds Sonnet per episode (2 calls) and none bounds spend per run, while the $2 cap applies to the run and the validator stops the whole sandbox on exhaustion. Raising Sonnet's 2500 cap to stop truncation makes X0 worse. Route repair and reply interpretation to Haiku first, or bound Sonnet calls across the run.

### 2.6 Interactions with the Claims follow-on plan

- **D.1 (finish a proven selection).** It never fires on real output until compile passes, and "fully verified" is judged against the compiled contract. A naive notes drop (M-R10), a lost ledger (S-R5) or an omitted `requires_cart` (M-R2) would let D.1 buy against an incomplete contract. Add those real-output shapes to D.1's acceptance cases. D.1's "no pending procedure" must not count limit or decline restatements as procedures (X-R2).
- **D.2 (code-built order-time procedures).** Real compiles drop procedures (S0: `procedures:[]`, 3/3), so a ledger must come first. Code-built messages must never send model fixed text such as "Nothing found? Just say so…" back to the shopper. The literal yes/no parse removes most Sonnet interpretation cost.
- **D.3 (word containment at the finish).** It doesn't bridge "5V" against 5 + "V", "+/- 6.00" or invented fields, and must not be widened to. X0's existing `@title` containment needs D.3's privative guard.
- **A.4 (query authoring).** It needs the source literal "5V", and must reject placeholder kinds ("product") and numeric literals ("+/- 6.00" was searched). X0's whole-request fallback is unreachable on all 30 public goals because of its bootstrap veto, so A.4 must relax that guard too.

---

## 3. Mixed findings

### 3.1 Replay on v21/v20

Notation: c3 is the episode's third call; H, S and L are Haiku, Sonnet and Luna.

| Goal | Engine | Calls / world calls | First-stage outcome and cause (line) |
|---|---|---|---|
| router | X0 v21 | 3 / 0 | c1 H: `procedures[0].steps` is text (`Procedure.__post_init__` 1276). c2 S: `length` dropped before decoding (7984). c3 H: `aisle_name contains` (`Constraint.__post_init__` 1116). The fallback search is vetoed by the bootstrap pattern (8187), so the episode ends `initial_plan_unresolved`. |
| dining | X0 | 3 / 0 | c1 H: "bench seating" with `contains` (1116); the same record also has text `steps` and `questions: []`. c2 S: `length`. c3 H: "category" with `contains`. |
| glasses | X0 | 16 / 9 | c3 H passes (`procedures: []`, `requirements_complete:false`); real calls c4–c8 make 9 search/detail calls; ends `no_progress_stop` at step 9. |
| router | X1 v20 (= v19) | 8 / 0 | `complete:false` (877); Sonnet operators `==`/`<=` (884); Luna `length` at 3500 (439); a Haiku echo of the input snapshot (815); Luna `stop` plus a second object, "Extra data" (445); `goals:null` (818). Then "no approved non-thinking inference path" (4294). |
| dining | X1 | 8 / 0 | `objective:null` (820); operator symbols (884); `complete:false` (877); `goals:null` (818); objective kind `satisfy_requirements` (920). |
| glasses | X1 | 7 / 0 | `complete:false`; operators `>=`/`==`/`<=`/`in` (884); Luna HTTP 400 "flagged as potentially violating usage policy" → "missing inference envelope" (416), which then bars Sonnet for the episode (X-R8); bare `next` without goals (818); Luna trailing text (445); a Luna `length` loop. |

### 3.2 Next-blocker chains (real first response, then scripted)

- **X0 router:**
  1. Text `steps` (1276) → N1, steps → 1.
  2. `questions: []` (1278, "invalid question cost") → N2, `[]` → 0. **This blocker isn't in the record.**
  3. The plan is accepted at call 1; the scripted run searches twice and opens 7 products.
  4. The correct product stays "unknown": "requirement plan is unresolved" (1435), because Haiku sent `requirements_complete:false`, and "requested product membership is unresolved" (7010), because there are no `item_intents`. Ends `no_progress_stop` at step 10. **No benign fix: these are the model's own statements.**
  5. Diagnostic continuation, supplying what Haiku omitted:
     - checkout is refused with "required process is unfinished" (1807), because N1 turned the limit and decline sentences into procedures;
     - with those removed: "the objective scope and meaning are unresolved" (2650), because Haiku sent criteria but no objective;
     - 0 orders.
- **X0 dining:** N1, N2 and N3 (`contains` → `eq`) → accepted → the same 1435 + 7010 pair → with diagnostic supplements, still unknown on "bench seating", a field the record doesn't have (`table_feature`). **Field-binding error, not benign.**
- **X0 glasses (the real pass):** continued past the test cap, it ends `no_progress_stop` at step 13 after 17 calls, on 1435 + 7010. With supplements, still unknown on `lens_power` (the record has `power_lenses` "+/- 6.00") and on `stock_ok`, which the model used as a facts field.
- **X1:** benign levels are tried in turn: null objective → absent, operator-symbol aliases, objective synonyms, `budget_source` 'shopper' → 'query' when the quote is verbatim, a string objective → object, re-sent goals ignored. Goals install only on dining (Luna c6). Later blockers:
  - "action has no actual interface binding" (1041): Sonnet sent no interfaces;
  - non-verbatim interface quotes (974; 26 of 75 real quotes);
  - re-sent goals (835);
  - checkout refused: "insertion cannot guess a condition or membership" (1876), because Luna's test is on a field the record lacks.

  **0 world actions on router and glasses; dining ends unresolved at step 9.**
- **Controls.** The same harness without recorded output buys the correct product on all 3 goals in both engines.

### 3.3 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| X-R1 | **P0** | X0 1435, 7010, 2650 | **With all three proposed X0 fixes, the real Haiku plans still can't buy.** In all 8 Haiku compiles: `requirements_complete:false` (8/8), no `item_intents` (8/8), no objective on cheapest goals. 0 orders on 3/3 goals. | P `b1_x0_chain`, `b2_x0_diag`, `b4_x0_last_blocker` |
| X-R2 | **P0** if adopted as worded | X0 protocol 2754 (untyped `steps`/`questions`, "include decline procedures"); `Procedure` 1276–1278; `schedule` 1804–1807 | **All 3 goals encode the limits and the no-substitute sentence as required procedures.** A default cost of 1 blocks checkout; the first integer reserves 38 steps and gives 0 actions. `questions: []` is a second blocker. | P `b1` L1/L2/L3naive, `b2`, `b4` |
| X-R5 | **P0** | X1 `validate_goals`, `receive`, `validate_interface`, `safety` | **X1's real failures are content variants, not wrappers:** `complete:false` (7), `budget_source:'shopper'` (9/9 Anthropic goal records), USD variants (6/9), operator symbols (Sonnet 5/5), duties without an effect (6), goals missing or echoed (5/9 Haiku), Luna unusable (5/8). After every benign fix, only dining installs goals, and interfaces, re-sent goals and non-record fields still block. 0 purchases. | P `a1_replay`, `b3_x1_chain`, `c1_twins` T4/T7 |
| X-R7 | **P0** (run level; MIXED's live failure) | X0 `InferenceModelPolicy` 2876–2897 | **X0 is over $2 on the clean path: $2.46 per 30-episode run**, and $3.67 with one real failed compile per episode. Every reply interpretation and plan repair goes to Sonnet first. Raising the Sonnet cap makes it worse ($3.05–4.61). | P `d1_resources` (measured prices × the offline call mix of all 30 public goals; shopper spend excluded) |
| X-R3 | P1 | X0 protocol 2751 vs `Constraint` 1115 | The protocol invites `contains`/`not_contains` on any field; the validator accepts only `contains` on `@title`, and never `not_contains`. 5 of 30 public goals say "Cross off". | C; P `c1` T1 |
| X-R4 | P1 | X0 `_compare` 1397, used directly for `contains` | Admitting `contains` off the title accepts negated and accessory values: "no cotton", "cotton-free", "faux leather", "leather-free", "no bench seating", "Router Accessories". | P `c1` T2 |
| X-R6 | P1 | provider healing vs X0 7984 / X1 439 | All 8 Sonnet `length` outputs parse; "it parses" must never be read as "complete". | P `c1` T3, T8 |
| X-R8 | P2 | X1 `receive` 413–416, `options` 398 | An explicit HTTP 400 (moderation) is treated as an unknown cost, which disables Sonnet repair for the rest of the episode; Luna is retried twice. | P `a1` glasses c3–c7; C |
| X-R9 | P2 | X0 8187 | The bootstrap veto matches all 30 public goals, so any first-compile failure means 0 world actions. | P `a2_bootstrap_regex.out` |
| X-R10 | P2, disagrees with the briefing | X1 Luna | 2 of the 4 "Extra data" cases are `finish=stop` with a re-declared second object and leaked prose; the 2 `length` cases are repetition loops. Raising the 3500 cap fixes neither. | P `c1` T7 |

### 3.4 Mixed resources

| Engine, model, purpose | n | Mean input tokens | Mean / max output | Cap (max use) | Cap stops | Mean $ |
|---|---:|---:|---|---|---|---:|
| X0 Haiku actor | 3 | 5,751 | 243 / 335 | 2500 (13%) | 0 | 0.0007 |
| X0 Haiku planner | 8 | 15,289 | 1,392 / 1,602 | 5000 (32%) | 0 | 0.0022 |
| X0 Sonnet repair | 3 | 14,184 | 2,500 / 2,500 | 2500 | **3/3** | **0.0534** |
| X1 Haiku | 9 | 6,157 | 1,136 / 2,506 | 3500 (72%) | 0 | 0.0012 |
| X1 Sonnet | 5 | 6,157 | 1,042 / 1,264 | 3500 (36%) | 0 | 0.0227 |
| X1 Luna (+1 HTTP 400) | 8 | 3,706 | 1,832 / 3,500 | 3500 | 2/8 (loops) | 0.0011 |

| Per 30-episode run | X0 | X1 |
|---|---|---|
| Clean path, all 30 public goals (offline call mix × measured prices) | **$2.46** at Sonnet's measured 2500-token output; $1.49 with Sonnet output at 0 tokens; break-even $2.00 at 1,350 tokens | **$0.55** |
| Plus one real failed first compile per episode | **$3.67** | **$1.88** |
| Sonnet cap raised to 4000 / 5000 / 8000 | $3.05 / $3.44 / $4.61 | below 72% of cap now; worst case about $1.9–2.0 |

These replace round 17's byte-based estimates: X0 $1.92–3.64 becomes $2.46 clean ($3.67 with repairs), and X1 $0.66–2.22 becomes $0.55–1.88. Shopper spend is excluded, and no real Sonnet interpretation call was recorded, so that part carries a sensitivity range.

## 4. Status

| Area | X0 v21 | X1 v20 |
|---|---|---|
| Replay exact on delivered bytes | identical bytes | identical requests (23/23) |
| First stage on real output | 1/3 (glasses) | 0/3 |
| Purchases after every proposed normalisation | 0/3 | 0/3 |
| Proposed fix unsafe as worded | step cost (X-R2), `contains` (X-R4) | — |
| Cost per 30-episode run, clean path | **$2.46 (over $2)** | $0.55 |
| Cost with one failed compile per episode | $3.67 | $1.88 |

## 5. Recommendation

1. **X0:**
   - normalise text `steps` only for records describing an agent action, and send limits to `max_steps`/`questions_limit` and the decline rule to a terminal decline (X-R2);
   - map `contains` to `eq` at compile time, with containment only at the finish under a privative guard (X-R3, X-R4);
   - repair `requirements_complete:false`, `item_intents` and a missing objective with a same-model repair (X-R1);
   - send reply interpretation and plan repair to Haiku first, and bound spend across the run (X-R7);
   - relax the bootstrap veto (X-R9).
2. **X1:**
   - normalise `budget_source` (source id only, never currency) and operator symbols through an exact alias table (X-R5);
   - reject Luna's trailing second objects (X-R10);
   - treat a moderation 400 as a definite rejection that doesn't bar Sonnet (X-R8);
   - require verbatim interface quotes, or have code derive the interfaces.
3. **Both:** keep rejecting `length` before decoding (X-R6), and build the real-model compile gate from recorded responses before any paid smoke run.

**X1.** Neither engine reaches a purchase from real output today. X0 also can't fit the $2 run budget even when everything works, which was the cause of mind's live zero; X1 can.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r18-bbd0acdb/mixed/`](../../notes/review-evidence/anthony-probes/r18-bbd0acdb/mixed/). Run `sh mixed/restore_mixed.sh` first: it recreates the X1 v19 control.
- **Reproduced from the repository copies:** `mixed/d1_resources.py`, and `mixed/a1_replay.py` (identical apart from the line printing absolute paths).
- **Concurrent reviews.** These arrived while this file was being written and were read only for this note. [REVIEW_Kevin_six_candidates_r18.md](REVIEW_Kevin_six_candidates_r18.md) reviewed the same frozen R17 set on real model output; [REVIEW_Wesley_six_candidates_r16.md](REVIEW_Wesley_six_candidates_r16.md) was still in progress. Kevin and Wesley lean **X0**; Kevin on glasses, the one goal where X0's first stage passes. This review prefers X1 on run cost (X-R7: X0 is $2.46 per run on the clean path, against the $2 cap), which their summaries don't address. Neither engine reaches a purchase from real output in this review's chains.
