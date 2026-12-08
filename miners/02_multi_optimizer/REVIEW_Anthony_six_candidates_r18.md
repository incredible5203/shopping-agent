# Review of the R17 build, multi-attribute optimization: M0 `agent.py` and M1 `agent_v1.py` (Anthony, round 18)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v21`, 487,905 bytes, `b5690509a773…` (= hot2 payload `06b16db3`) | `multi_optimizer.basket_frontier.v22`, 415,195 bytes, `b4faa5896f02…` |
| Delivery | [six-candidate-r17-remediation.md](../../notes/six-candidate-r17-remediation.md); primary build `6fbc0452`; six-file build `b7662893`; delivery `bbd0acdb` | |
| Briefing | [r17-build-review-briefing.md](../../notes/r17-build-review-briefing.md); real-model record [real-inference-repro](../../notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/README.md); hot2 record [README](../../notes/submissions/r17-m0-hot2-2026-12-07/README.md) | |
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

- **The delivered M0 is byte for byte the hot2 payload that scored 0.0.** The recorded causes apply exactly. M1 v22 sends the same request sequence as the recorded M1 v19 (9/9 runs), so the replay transfers fully.
- **The briefing needs two corrections:**
  - M1's first blocker is mainly Haiku's generic item kind "product" (3/3 goals); the proposed `{value, unit}` quantity fix clears 0/3 (M-R5).
  - Both engines already send one repair, to the other model, with only the exception text and no previous answer, and Luna then fails elsewhere in 6/6 (M-R6). The fix is a same-model repair naming the exact clause, not a new repair.
- **On real output:**
  - **M0 reaches a correct purchase in 4 of 6 starts, but every one needs at least one non-benign repair** (kind, record route, field). The glasses goal never finishes, because "+/- 6.00" is read as a comparison with unit "+/-" (M-R4).
  - **M1 reaches no purchase in 6 of 6**; its runtime stops persist after every scripted repair (M-R15).
- **Latent defects behind the first stage:**
  - **M-R1, P0:** an empty slot list, present in 10/12 real responses, crashes the first detail read.
  - **M-R7, P0:** the search rows path is wrong in 12/12, and the route repair can't fix a present-but-wrong path.
  - **M-R2:** `requires_cart` is omitted in 11/12, so checkout runs on an empty trolley, or **buys a stale trolley line**.
- **Naive remediation is unsafe:**
  - dropping interpretive notes buys a listing that violates a condition stated only in a note (M-R10);
  - trusting fixed purchase args buys the wrong quantity or listing (M-R9);
  - deriving checkout from "ends the session" makes `walk_away` the purchase (M-R11).
- **Resources:** the first stage costs $0.002 per episode. If it passed, $0.07–0.17 per run, but Sonnet-first reply interpretation could add up to about $1.9, and there is no USD guard.
- **Recommendation:** **M0** for the real-model path; it is the only multi engine whose real compile output reaches a purchase at all. **Don't resubmit M0 v21 unchanged.**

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

## 3. Multi findings

### 3.1 Replay on v21/v22

| Goal | Engine | Call 1, Haiku (real): cause and line | Call 2, Luna (real): cause and line |
|---|---|---|---|
| router | M0 v21 | `_validate_contract:2333` "request compilation is incomplete": the 5 `unresolved` entries are paraphrases, not request substrings (`quoted():78`) | `:2440` "purchase contract unresolved" (checkout labelled `procedure`) |
| dining | M0 v21 | `:2333` (7 notes) | `verified_money_bounds:347` via `:2359` |
| glasses | M0 v21 | `:2333` (10 notes) | `verify_money_coverage:607` via `:2360`; operand "6.00 +/-" with unit "+/-" |
| router | M1 v22 | `_validate:2126` "unbound item/quantity": quantity `{value:1, unit:"unit"}` **and** kind "product" | `:2246` "invalid required procedure" (duty `kind:"decline"`) |
| dining | M1 v22 | `:2126`: only kind "product"; quantity is already the integer 1 | `native_price_intervals:423` |
| glasses | M1 v22 | `:2126`: only kind "product" | `:2249` "fixed procedure text not requested" (`exact_text:"Nothing found."`) |

- M1's line numbers shift by +39 between v19 and v22; the outcomes are identical, and the v22 additions are never reached (P `s1_stage_replay.out`, `reqdiff.out`).
- M0 does accept `complete:false`, but only when every `unresolved` entry is a verbatim request span (2326–2336).

### 3.2 Next-blocker chains (real compile, scripted afterwards)

Classes: **R** = proposed in the record; **B** = narrow and judged benign here; **X** = not benign, a semantic repair a model would have to make (scripted honest substitute). Leave-one-out ablation confirmed each step is needed (P `ablate.out`).

- **M0 router, Haiku:**
  1. `2333` → R notes.
  2. `2341` "item kind must come from the request" (kind "product") → **X kind** (the benign chain ends here).
  3. Latent blockers, each shown to be needed:
     - `2440` → R checkout;
     - `344` "money bound source is absent" → R money_dup;
     - unit "US_cents" → B unit spelling;
     - an empty `sku: []` slot crashes at `put:49 ← instantiate:2851` → B empty slots (M-R1);
     - rows path `[]` is rejected by the route repair at `4899` → X records (M-R7);
     - a `stock_ok` plain-field predicate is never verified → B (M-R13);
     - with `requires_cart` absent, checkout runs on an empty trolley (`6176`) → R requires_cart (M-R2).
  4. **Correct purchase**: 11 world calls, 5 inferences.
- **M0 router, Luna:** checkout R → the "Nothing found? Just say so" sentence given as an approval duty (`2461`) → B → empty slots B → placeholder token R → X records → R requires_cart. **Correct.**
- **M0 dining, Haiku:** notes R → **X kind** → budget restated as a predicate R → the no-substitute sentence as a message duty B → empty slots B → X records → field "table feature bench seating" **X** → free-text qualifiers **X** → requires_cart R. **Correct.**
- **M0 dining, Luna:** money_dup R → the stock clause as a `read` duty **X** → bounded decline B → empty slots B → X records → requires_cart R. **Correct** (13 world calls including one message).
- **M0 glasses:** Haiku: notes R → X kind → `607`, "+/-" as a literal unit: no benign normalisation, since relabelling a numeric range changes its meaning (M-R4). Luna stops on the same check.
- **M1, all 6 starts: no purchase.** After the quantity fix and X kind, M1 hits:
  - "single-variant cart declaration is not grounded" (2385);
  - "uncovered request text" (2295, narrative sentences: X);
  - runtime stops: "unresolved shopper update" (3173), a `ValueError('bounded unchanged read debt')` escaping at 3799 → 4721 → 4731 with a line left in the trolley, a trolley add/remove loop over 25 world calls, and "global inventory scope is incomplete";
  - in dining, an `AttributeError` at `_declarations:2381–2382` on `cart: null`, although M1's prompt says optional collections may be null (M-R8).
- **Control.** The honest scripted contract buys correctly in 6/6 goal × engine cases on the same world and bytes.

### 3.3 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| M-R1 | **P0**, latent, both engines | M0 `put:47–49`, `instantiate:2843–2851`, `run:6061`; M1 `path_write:42–43`, `concrete:2424`, `run:4649` | **An empty slot list (`sku: []`, in 10/12 real responses) raises at the first detail read and ends the episode after the searches.** This is the S0 empty-path class, appearing at runtime instead of compile. | P `ablate.out` (needed in 4/4 terminal chains), `twins.out` T6; C as cited; control without the slot is correct |
| M-R7 | **P0**, latent | M0 `repair_record_routes` 4857–4930 (4899, 4901) | **The search rows path is wrong in 12/12 real responses** (`[]`, `["results"]`, `["rows"]`). The description never names `listings_set`, so the model can't know it at compile time, and the route repair only fills missing holes, so a present-but-wrong path stays wrong: "no verified feasible basket". | P `chain.out`, `ablate.out`; C 4884–4899 |
| M-R10 | **P0** if implemented naively | the proposal "M0 notes are not unresolved" | Dropping non-verbatim notes makes both engines buy a listing that violates a condition stated only in a note (Haiku's real wording "Lens color 'clear or multicolor' requires…"). | P `twins.out` T1; control with the predicate present is correct; the boundary rule stops safely |
| M-R2 | P1; P0 if a trolley can be non-empty at the start | M0 2441–2442; M1 2238 | `requires_cart` is omitted in 6/6 M0 and 5/6 M1 responses, and the derivation patterns miss "Buy everything currently in the trolley". Checkout is sent without adding: no order on an empty trolley, a **wrong purchase** of a stale line otherwise. | P `twins.out` T2b with the `requires_cart=True` control |
| M-R9 | P1, wrong-purchase consequence | M0/M1 instantiation of purchase args | Fixed purchase args are trusted: `how_many:2` buys 2 for a one-item request, a fixed id overrides the selection, and placeholder literals are sent verbatim. | P `twins.out` T3 with an honest control |
| M-R5 | P1, disagrees with the briefing | M0 2341; M1 2126 | **Haiku writes kind "product" in 6/6 responses.** It is M1's first cause in 2/3 goals and M0's next blocker after notes in 3/3; the quantity fix clears 0/3. | P `chain.out` |
| M-R3 | P1 | M0 `verified_money_relation` 259/347; M1 `declared_money_interval`/423 | The money-interval parser accepts 0/30 public budget sentences that the budget path itself accepts, so any `money_bounds` row restating the budget fails on every goal. | P `money_parse.out`, `chain.out` |
| M-R4 | P1 | M0 `verify_money_coverage` 607; M1 `price_interval_coverage` 612 | "+/- 6.00" is parsed as a comparison with unit "+/-". 3/4 real representations fail; this is an engine false positive (1/30 public goals), not something output normalisation can fix. | P `s1_stage_replay.out`, `chain.out` |
| M-R13 | P1, scripted relate | M0 predicate evaluation | A predicate on the top-level observed field `stock_ok` (3/6 Haiku responses) is never verified: "no verified feasible basket". | P `ablate.out` |
| M-R15 | P1, not isolated | M1 3799 → 4721 → 4731, 3173, 3204 | After every scripted repair M1 still stops at runtime: an escaping read-debt error, "unresolved shopper update", or a trolley add/remove loop. | P `chain.out` |
| M-R6 | P2, corrects the briefing | M0 4846–4850; M1 3673–3676 | A single cross-model repair exists, carrying only the exception string and no previous answer. Extend it to a same-model repair with the exact clause instead of adding one. | P `reqdiff.out` repair payloads |
| M-R8 | P2 | M1 `_declarations` 2381–2382 | `cart: null` crashes the validator (AttributeError, then compile failure), contrary to M1's own prompt. | P `chain.out` (M1 dining, Luna) |
| M-R11 | P2 | M0 purchase dispatch | A model-labelled `walk_away` purchase is sent as the order after adding to the trolley; the description isn't checked as affirmative. | P `twins.out` T2 |
| M-R12 | P2 | M0 search refinement | The engine searches `"+/- 6.00"` on its own. | P `chain.out` |
| M-R14 | P2, estimate | M0 1699–1702; M1 1599–1605 | Sonnet-first reply interpretation could reach about $1.9 per run; there is no USD guard. | P `resources.out` |

### 3.4 Multi resources

| Engine / model (`max_tokens`) | Calls | Input tokens | Output tokens | $ per call | Output-cap stops |
|---|---:|---|---|---|---|
| M0 Haiku (5000) | 3 | 5,429–5,486 | 1,334–1,510 | 0.00121–0.00130 | 0/3 |
| M0 Luna (5000) | 3 | 3,365–3,408 | 898–1,303 | 0.00077–0.00087 | 0/3 |
| M1 Haiku (5000) | 3 | 3,979–4,036 | 1,318–2,428 | 0.00106–0.00162 | 0/3 |
| M1 Luna (5000) | 3 | 2,391–2,434 | 1,227–2,623 | 0.00092–0.00142 | 0/3 |

- **No truncation** in multi; the largest output is 52% of the cap.
- **A failed episode costs $0.002**: the live R17 M0 run cost $0.050–0.058 per 30 episodes.
- **A same-model Haiku repair** adds about $0.0013 per episode, about $0.04 per run.
- **If the first stage passed**: $0.07–0.17 per run (M0) and $0.06–0.16 (M1). Reply interpretation goes to Sonnet first, up to 2 calls per episode, for up to about $1.9 per run if every episode asks twice.

## 4. Status

| Area | M0 v21 (= hot2 payload) | M1 v22 |
|---|---|---|
| Replay exact on delivered bytes | identical bytes | identical requests (9/9) |
| First stage on real output | 0/3 | 0/3 |
| Correct purchases with benign normalisation only | 0/6 | 0/6 |
| Correct purchases allowing scripted semantic repairs | 4/6 | 0/6 |
| Latent P0s behind the first stage | empty slot crash; wrong rows path | empty slot crash |
| Unsafe if normalised naively | notes drop, fixed args, `walk_away` | notes drop, fixed args |
| First-stage cost per 30-episode run | $0.06 | $0.07 |

## 5. Recommendation

1. **Before liveness work:** a real-model compile gate from the recorded responses (§2.3), and the safety boundaries in §2.4. Never drop a note that isn't covered, never trust fixed purchase args, purchase role only from an affirmative verb.
2. **Both:**
   - treat empty slot lists as absent at every write site, not only at compile (M-R1);
   - learn the rows path from the first observation, and let the route repair replace a wrong path (M-R7);
   - derive `requires_cart` from the schema and description (M-R2);
   - reject placeholder kinds with a same-model repair naming the clause and including the previous answer (M-R5, M-R6);
   - make the money-interval parser accept what the budget path accepts (M-R3);
   - stop reading "+/-" as a unit (M-R4).
3. **M1:** handle `cart: null` (M-R8) and isolate the runtime stops (M-R15).
4. **Both:** parse a literal yes or no before Sonnet (Claims D.2) and add a run-level spend bound (M-R14).

**M0 for the real-model path.** Its real compile output reaches a correct purchase in 4/6 starts once the semantic repairs are made; M1's never does. Neither file is ready: the delivered M0 is the payload that scored 0.0.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r18-bbd0acdb/multi/`](../../notes/review-evidence/anthony-probes/r18-bbd0acdb/multi/). Run `bash multi/s1_stage_replay.sh` first: it stages the bytes from Git and runs the briefing's replay tools. Its first lines print absolute paths, which differ by location.
- **Reproduced from the repository copies:** `multi/reqdiff.py`, `multi/twins.py`, and the staging replay (identical apart from printed paths).
- **Concurrent reviews.** These arrived while this file was being written and were read only for this note. [REVIEW_Kevin_six_candidates_r18.md](REVIEW_Kevin_six_candidates_r18.md) reviewed the same frozen R17 set on real model output; [REVIEW_Wesley_six_candidates_r16.md](REVIEW_Wesley_six_candidates_r16.md) was still in progress. Kevin prefers **M1, slightly**: he finds the two engines share every real-output blocker and the same 11 adversarial wrong orders. Wesley provisionally keeps M0. This review prefers M0 because only M0's real compile output reaches a purchase once the semantic repairs are made (4/6 against 0/6). Kevin's 11 wrong orders weren't exercised here.
