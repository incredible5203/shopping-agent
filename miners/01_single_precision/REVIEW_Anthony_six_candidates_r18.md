# Review of the R17 build, single precision: S0 `agent.py` and S1 `agent_v1.py` (Anthony, round 18)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v24`, 498,044 bytes, `5b9e9c5ac1a4…` | `single_precision.obligation_graph.v21`, 418,257 bytes, `c188340e3ead…` |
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

- **Build fidelity is clean.** No identity names two payloads across the four R17 checkpoints. The delivered S0 and S1 differ from the briefing's run, but they send byte-identical requests on the recorded episodes, so the replay is exact and the briefing's S0 cause still holds.
- **S1: the briefing needs two corrections.**
  - On the dining goal there is no `order` at all. S1 fails on Haiku answering in prose and on `complete:false`.
  - The five truncated Sonnet responses parse, because the provider closes cut JSON, but they are incomplete. S1 is right to drop them.
- **On real output:**
  - **S0 reaches a correct purchase on 1 of 3 goals (dining)** after two benign normalisations: drop empty path lists (the record's proposal), and fold the budget-unit spelling ("US_cents", "US cent" → "US cents").
  - The router goal then stops on a cheapest-objective key that real output makes None (S-R2) and on missing cart tools (S-R3). The glasses goal stops on an invented field.
  - **S1 reaches no world action on any goal** even with four normalisations (S-R6).
- **Safety precondition, P0 candidate (S-R5).** Real Haiku S0 contracts carry no clause ledger and no procedures (3/3). Without a ledger both engines compile a contract that has lost a required procedure, and **buy without the before-search authorisation**. Accepting empty path lists alone would let that real output through.
- **Resources.** Sonnet is 95% of single-family spend. The failing first stage already costs **$0.94 (S0) and $1.80 (S1) per 30-episode run with zero steps**. Two Sonnet calls per episode at the 2500 cap are about $2.06 per run, over the $2 cap.
- **Recommendation:** **S0** for the real-model path, the only single engine that reaches a correct purchase from real output. This reverses my round-17 lean to S1, which rested on scripted-world evidence.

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

## 3. Single findings

### 3.1 Replay on v24/v21

| Goal | Engine | Recorded bytes (v22/v20) | Delivered bytes (v24/v21) | Briefing cause holds? |
|---|---|---|---|---|
| router | S0 | Haiku and Sonnet rejected, `invalid_tool_paths` on `find_goods` (agent.py:747 → 756) | same (749 → 758) | yes |
| dining | S0 | same | same | yes |
| glasses | S0 | same | same | yes |
| router | S1 | c1 Haiku `order:1` (agent_v1.py:463/477); c2 Sonnet `length` dropped (291); c3 Haiku same typed failure; `request_incomplete` (513); the repair round repeats | identical lines | yes, but c1 is also `complete:false` and would fail at 513 anyway |
| dining | S1 | c1 Haiku prose, not JSON (`obtain` 303; it narrates an invented `find_goods` call); c2 Luna `complete:false` (513); c3 Sonnet `length`; c4 Haiku `complete:false` | identical | **no**: no `order` anywhere |
| glasses | S1 | c1 Haiku prose refusal; c2 Luna `order:1`; c3/c5 Sonnet `length`; c4 Haiku `order:1`; c6 Haiku empty contract `complete:false` | identical | yes |

**Request fidelity.** The delivered S0 and S1 send the same requests as the recorded ones in all 6 episodes (P `p1_replay`: `same_*=true` on every call).

### 3.2 Next-blocker chains (real first response, then scripted)

Normalisations N1–N5 for S0 and N1–N4 for S1. S0 N1 and S1 N1 are the record's proposals; the rest are this review's.

- **S0 router:**
  1. Empty `paths` (749/758) → N1 (drop exact `[]`).
  2. "5V" split into 5 + unit "V", while the store shows "5V". S0 asks about each candidate ("would you say 12V counts as 5?"), uses all 3 messages and stops → N3 (rejoin value and unit when the literal is in the condition's own quote).
  3. `order:["price"]` passes the typed check, but `objective_key` returns None for every listing (2735–2738), so cheapest can never be certified → N4 (drop an `order` that only repeats its own field).
  4. Haiku omitted `trolley_contents` and `take_from_trolley` (3/3). S0 carts the first passing candidate, finds a cheaper one on page 2, can't remove the first, and ends `cart_repair_no_progress` (5820–5823). **Stop: adding tools isn't benign.**
- **S0 dining:**
  1. Empty paths → N1.
  2. `money_unit:"US_cents"` vs the source "US cents": `unowned_budget_unit` (827) → N2 (fold case, `_`/space and plural only, onto the one literal beside the same amount).
  3. **Correct purchase** (settle_trolley, 6040 ≤ 7550). The Sonnet repair also buys once N5 drops an invalid optional `decline_scope`.
- **S0 glasses:**
  1. N1, then N2 (`"US cent"`).
  2. Haiku invented `lens_power_abs_max le 6.0 diopter` for the store's text field `power_lenses:"+/- 6.00"`. Every candidate stays unknown; two messages are spent, and the episode ends unresolved. **Stop: a semantic field binding.**
- **S1, every goal:** no world action, even with N1 (distinct integer `order` → precedence), N2 (closed-JSON `length` → `stop`), N3 (budget object → number) and N4 (`selectors:[]` → `{}`, null paths dropped, placeholder args dropped). Router stops on `complete:false` or kind "product"; dining on prose then `complete:false`; glasses on a non-empty malformed path `"id":"listing.id"` with placeholder args `{"chosen_item_id":"string"}`.
- **Repair cues that can't converge.** S0's `invalid_tool_paths` diagnostic carries `missing_required_arguments: []` and doesn't name the slot (754–756), so Sonnet repeated all 30 empty slots. S1's repair after a typed failure sends `previous_contract: null` and a generic `request_incomplete` (5437).

### 3.3 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S-R5 | **P0 candidate** | S0 983–984; S1 669 | **The clause ledger is optional, and real Haiku S0 contracts omit it (3/3) with `procedures:[]`.** A contract that loses a required procedure compiles, and both engines **buy without it** (`process_requirement_missed`). Only a before-search authorisation was tested; an approval duty was not. | P `p4_twins.trunc.out` C2t (buys, `process_requirement_missed`) vs C2 (asks first, correct), both engines |
| S-R1 | P1 | S0 `compile_checked` 821–827 | After the empty-path fix, the budget-unit literal check blocks 2/3 goals ("US_cents", "US cent"), for both models. | P `p2_chain.S0.N1.chain.out`; with N2, dining buys |
| S-R2 | P1 | S0 `objective_key` 2735–2738 | Real `order:["price"]` passes the typed check but makes every key None, so a cheapest goal never purchases. | P `p3_probe.out`; `p4` S0-O6 vs O6b |
| S-R3 | P1 | S0 cart path 5820–5823 | Real contracts omit the cart-view and cart-remove tools (3/3). Early carting then dead-ends at `cart_repair_no_progress`. | P `p2_chain.S0.N4/N5` router; control buys |
| S-R4 | P1 | S0 relation path | The value/unit split costs one shopper message per candidate (all 3 used, including "12V counts as 5?"). | P `p2_chain.S0.N1.chain` vs `S0.N3` |
| S-R6 | P1 | S1 `configure` 513/521/543/555/578 | The integer-`order` fix alone clears 0/3 goals; every response hits a later blocker no benign normalisation fixes. | P `p2_chain.S1.N1`–`N4` |
| S-R8 | P1 | S0 754–756; S1 575–577, 5437 | Repair cues name no offending slot, and S1 sends `previous_contract: null`. | P `p1_replay.out`; recorded c4 |
| S-R10 | P1 | Sonnet routing (S0 258/272; S1 215/224) | Two Sonnet calls per episode exceed the $2 run cap at any useful output cap; the failing path already costs $1.80 per run (S1). | P `p5_resources.out` |
| S-R11 | P2 | S0 749; S1 567 | A fixed identity argument (placeholder or real id) satisfies the required-argument check. The episode fails closed (no order), but is lost. | P `p4` S0-T2/T3/D2/D3, S1-D2/D3 |
| S-R7 | P2, qualifies the briefing | S1 `obtain` 291 | All 5 Sonnet `length` bodies are closed JSON, and each still fails later. Truncation is mainly a cost and completeness problem. | P `p5`; `p2` S1.N2 |
| S-R9 | P2 | S1 request prompt | Haiku answers S1's request prompt in prose on 2/3 goals, once inventing tool results. | P `dump/`, `p1` |

### 3.4 Single resources

| Engine | Model, purpose | n | Input / output tokens (total) | Cost | Output-cap stops |
|---|---|---:|---|---:|---|
| S0 | Haiku, initial (cap 5000) | 3 | 11,595 / 2,768 | $0.0025 | 0 |
| S0 | Sonnet, compile repair (cap 2500) | 3 | 14,838 / 6,222 | $0.0919 | 0 (82–85% of cap) |
| S1 | Haiku, initial (cap 4800) | 3 | 8,502 / 2,610 | $0.0022 | 0 |
| S1 | Luna, initial | 2 | 3,531 / 3,705 | $0.0023 | 0 |
| S1 | Haiku, typed / compile repair | 3 / 3 | 14,422 / 5,730; 11,427 / 4,061 | $0.0043 / $0.0032 | 0 |
| S1 | Sonnet, typed / compile repair (cap 2500) | 2 / 3 | 10,099 / 5,000; 11,424 / 7,500 | $0.0702 / $0.0979 | **5/5** |

Repairs that closed normally needed 1,326–2,577 output tokens; the largest is above Sonnet's 2500 cap.

## 4. Status

| Area | S0 v24 | S1 v21 |
|---|---|---|
| Replay exact on delivered bytes | yes | yes |
| First stage on real output | 0/3 (`invalid_tool_paths`) | 0/3 (`complete:false`, prose, `order`) |
| Correct purchases after benign normalisation | **1/3** (dining) | 0/3, no world action |
| Clause ledger optional (lost duty buys) | **yes (P0 candidate)** | **yes** |
| First-stage cost per 30-episode run, 0 steps | $0.94 | $1.80 |
| Wrong purchases on real output | none observed | none observed |

## 5. Recommendation

1. **Before any liveness normalisation:** require a clause ledger, or code-detected duty sentences, so real output that drops a procedure fails compile (S-R5); keep required identity arguments bound by path (S-R11).
2. **S0:**
   - accept empty path lists as unbound, with that boundary;
   - fold budget-unit spelling (S-R1);
   - treat a self-referencing `order` (S-R2);
   - require or synthesise cart-view and cart-remove from the schema before carting, or never cart before the objective is certified (S-R3);
   - rejoin a value split from its unit (S-R4);
   - name the failing slot in the repair cue (S-R8).
3. **S1:** after the integer `order` fix, address `complete:false` and prose answers with a same-model repair that includes the previous output (S-R6, S-R8, S-R9).
4. **Both:** route compile repair to Haiku before Sonnet, or bound Sonnet across the run (S-R10). Build the real-model compile gate from the recorded responses before re-running paid smoke tests.

**S0 for the real-model path.** It is the only single engine whose real output reaches a correct purchase after benign normalisation (1/3). S1 doesn't reach a world action.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r18-bbd0acdb/single/`](../../notes/review-evidence/anthony-probes/r18-bbd0acdb/single/), with `shared/real_usage.py` for the cross-family usage table. Run `bash single/restore_single.sh` first: it recreates the staged bytes and the replay working folders and prints the official-replay command. How to run them is in the [probe README](../../notes/review-evidence/anthony-probes/README.md).
- **Reproduced from the repository copies:** `single/p1_replay.py`, `single/p4_twins.py trunc`.
- **Concurrent reviews.** These arrived while this file was being written and were read only for this note. [REVIEW_Kevin_six_candidates_r18.md](REVIEW_Kevin_six_candidates_r18.md) reviewed the same frozen R17 set on real model output; [REVIEW_Wesley_six_candidates_r16.md](REVIEW_Wesley_six_candidates_r16.md) was still in progress. Kevin and Wesley both keep **S0**, as this review does.
