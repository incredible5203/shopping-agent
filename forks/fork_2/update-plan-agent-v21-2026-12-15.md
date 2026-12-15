# fork_2 update plan: agent v21 (draft, December 15, 2026)

Anthony's builder session. **Status: approved by the user (December 15; translated: "I approve the plan. Leave the
notice and carry out phase I"). Phases I, R and X are done ([analysis/v21-instruments/README.md](analysis/v21-instruments/README.md)); I10 waits for the fork_3 session's check before any paid use; C2's reader is `veto2` (approved). **v21 is built and passes every offline bar** ([build log](build-log-agent-v21.md)). P1 and P2 approved by the user; P2 without the checkout events is done (every bar passes, $1.6559; D-F2-1 $33.8209 of $43). The event cells ran after the fork_3 session's check (`c17a329f7`; $3.0473; D-F2-1 $36.8682 of $43): bar B2 (no order over a limit the shopper stated) failed for v21 (2), as for v19 and v20 (1 each); repaired in stage G with the user's approval (`68b81645…`; every bar passes; the six-goal event cells again $0.4891; D-F2-1 $37.3573 of $43). **Frozen as `agent_v21.py`** on the user's word ("Freeze v21"). Nothing is built, and no paid step runs before
the user's word.** Draft: `7475fcabb`.

**The instruction** (translated): "I approve the record corrections. Write the v21 plan draft. Shouldn't the
instrument repairs come first? The fork_3 session uses the instruments too, so there must be no conflict or
misunderstanding between the two. Confirm the root cause of every defect and set the direction of its repair."

**The answer to the question, in short: yes.** All three of v20's instruments that should have caught its defects could
not have caught them:
- **The fixtures** tested the intended outcomes only, against a store that accepts every write.
- **The race replay** has no budget, no process and no model.
- **The paid cells** run in a store that never refuses a checkout.

So this plan repairs the instruments first (phase I), registers the fixtures next (phase X), and builds last.

**Where it comes from.**
- The [review assessment](../../notes/review-fork2-v20-wesley-2026-12-15/assessment-anthony.md) (`2b93696f4`).
- [Kevin's Codex review](../../notes/review-fork2-v20-codex-2026-12-15/review-Codex.md) (`14ee5f0a4`).
- [Wesley's review](../../notes/review-fork2-v20-wesley-2026-12-15/review_AnthonyClaude.md) (`2a3d8c432`).
- The [v20 build log](build-log-agent-v20.md) with the approved corrections (`f8e91f6e0`).

**What v20 is.** v20 is not to be submitted, and v18 stays the submitted version. v20 is v19 + A + B + C + D + F (see
the [v20 plan](update-plan-agent-v20-2026-12-15.md)).

## 0. Principles

1. **Instruments before the agent.**
   - Each instrument repair has its own check, and is committed before any agent change.
   - A bar is registered before the build, and is not re-read after the data.
2. **A bar must be able to see the defect it guards.**
   - **The replay** judges item choice only: no budget, no consent.
   - **Repairs of A, B and C** are judged on fixtures with a store that refuses writes and checkouts (I9), and on the
     replica's checkout events (I10).
3. **Past records must still reproduce.**
   - An instrument that earlier records or reviews import is versioned, not edited in place.
   - `engine51.py` is imported by v12 to v20 evidence scripts, Codex's and Wesley's included. It stays as it is.
4. **The shared replica changes only by new opt-in names, and only after the fork_3 session has been told.**
   - Defaults are unchanged.
   - The coordination is in section 2.
5. **The end path has no reader, so each of its actions must check its own result.**
   - This is the root cause behind A1-A4 (section 1.1).
   - The buy path's helpers are safe there: the model sees their result, and a re-test follows. In the end path,
     nothing reads what they did.

## 1. The defects and their root causes

For each defect: the witness, since when it exists, the design assumption that does not hold, and the repair's
direction. **"v20"** means v20 brought it. **"Inherited"** means v19 has it too.

### 1.1 The code's own checkout (A)

**The common root cause.**
- A moved buy-path helpers (`fix_counts`, `run_count_calls`, `order_proven` → `cart_basket`) into `finish`.
- In the buy path, their result goes back to the model, and `line_faults(True)` runs again
  ([line 13634](agent_v20.py#L13634)).
- In `finish` no one reads that result. `finish` also keeps the decision it made before them: `holding` and `whole`
  are computed at [line 12797](agent_v20.py#L12797), and `end_repaired` runs after them.

| | Defect (witness, re-run identical) | Since | The assumption that does not hold | Repair direction |
|---|---|---|---|---|
| **A1** | **Partial order.** 3 steps left, cart 1,500 + 900, cap 2,000. `cart_basket` drops `p-c00001`, the add of `p-c00009` is refused, and `finish` checks out the 900 hoodie alone (trace: `end_faults`, `proven_order`, `proven_order_refused`, `forced_buy`) | v20 | "A failed repair leaves the cart as it was". `cart_basket` returns `None`/`False` both when nothing changed and when the cart changed and the repair failed | (a) **Add before drop.** Order the writes so that a refused add leaves the original cart. (b) **Recompute after any write.** After a cart write in the ending, `finish` recomputes `holding`, `whole` and the faults from the cart as the store's replies left it. (c) **No order of a cart A broke.** A cart that A changed and could not complete is not ordered. "A never declines" stays true for the cart A found, never for a cart A broke |
| **A2** | **Over the cap.** One 1,500 line held, two asked, total cap 2,000, no alternative: v19 buys 1; v20 sets 2 and buys 3,000 | v20 | "The quantity repair only moves the cart toward the request", and "the fallback orders v19's cart". The fallback orders the cart *after* the repair | **Test before writing.** Test the planned cart (the quantities after the fix) with the same price predicate (B1) before writing. Skip a fix that creates a price fault. The fallback orders only an untouched cart |
| **A3** | **A refused edit recorded as fixed** (`end_counts_fixed` after "p-c00001=2 refused") | inherited in `run_count_calls`; exposed by A | "A write that was called was done". `done` lists attempts, and in the buy path the model reads the store's reply text | **Record only confirmed changes.** `run_count_calls` returns only the writes the store accepted (`_cart_refused` checked per reply); the refused ones are returned apart |
| **A4** | **A fixed reserve blocks a feasible set-and-buy** with 2 or 3 steps left (`fix_calls_keep = 3`) | inherited constant; exposed by A | "Three steps are always needed after a fix" | **Reserve what remains to do.** The reserve is the steps still due: the checkout (1) plus the approval steps if an order-stage process step is due, as `cart_basket` already counts them |
| **A5** | **A's fault test is narrower than the approved plan.** `end_faults` keeps the sold-out, forbidden-value and price tests of `line_faults(False)`, and drops missing, duplicate, quantity, label and ownership. Codex's three `shape` controls: a wrong cart bought by both versions | a build deviation, unrecorded | none: the build log gives no reason, and the builder session cannot reconstruct one from the record | **Use `line_faults(False)`, as the v20 plan named.** Each fault class gets a fixture (X). Any class left out is named in the plan with its reason |

### 1.2 Basket selection (B)

| | Defect | Since | The assumption that does not hold | Repair direction |
|---|---|---|---|---|
| **B1** | **"Each" means two things.** Two units, 1,200 each: `proven_candidates` tests price × quantity ≤ 1,200, so the 2 × 1,000 pair is excluded; `price_faults` tests the unit price. v19 bought the pair through `rebuild_cart`; v20 declines | inherited ([line 12911](agent_v20.py#L12911)); decisive since `rebuild_cart` went | "One budget scope has one reading everywhere". The code has no single budget predicate | **One budget predicate.** `fits_budget(lines)` used by `proven_candidates`, `price_faults`, `proven_basket` and the cart construction. **What "each" means is measured first** (R1), not chosen |
| **B2** | **A store refusal teaches nothing.** Store limit 1,200 below the local cap of 2,000: v20 sends the 1,500 basket three times and declines; v19 rebuilt to 1,000 | v20 (the held-first pass meets no rebuild after it) | "A basket that fits locally is accepted". `proven_refused` records refused *cart adds* only; a refused *checkout* changes no selection | **Remember refused baskets.** A refused checkout is recorded with the basket's signature and its stated ground: price or budget, stock, or a requirement changed (the race grounds, R3). The proven basket excludes a refused basket, and on a price ground any basket at or above its total. Selection then enumerates proven combinations by total, not just two passes |
| **B3** | **Distinct items merged.** Two blue cardigans plus one *different* cotton cardigan; with the cheap blue also cotton, the second pass sums quantities on one ID and buys three identical units | v20 (the second pass, [line 13007](agent_v20.py#L13007)) | "Items chosen one by one make a valid basket". Joint selection has no notion of item identity | **One listing serves one item.** A listing serves another item only when the request allows sharing and no distinct proven basket exists. Fixtures cover both permitted sharing and required separation. **How often the race's goals allow sharing is measured** (R4) |
| (B) | **The removal of `rebuild_cart`.** Removing its unproven fills was right (the `finish` hoodie). But its proven recoveries went with it | v20 | "The proven basket covers what the rebuild recovered" | B1 + B2 restore a **proven-only** recovery after a refused checkout. The `finish` hoodie stays out |

### 1.3 Approval (C)

**The common root cause.**
- **Approval is read as "go unless a veto is seen".** `HOLD_REPLY` lists refusals; anything else counts as consent,
  and so does a gate that ends without a verdict.
- C routed a new case (a verdict with unproven steps) into `code_gate`. `code_gate` was written for the case "no
  verdict at all", and holds no proof of what is done.

| | Defect | Since | The assumption that does not hold | Repair direction |
|---|---|---|---|---|
| **C1** | **An order after a recorded refusal** (`refused_lost`: "No, do not place the order.", then one unresolved verdict and 503s; bought with `refusal_stands=True`) | v20's path; the exit rule is inherited | "A refusal is read again at the next gate". `gate` checks a standing refusal only when no question is possible, and any loop exit after one answer returns go ([line 10646](agent_v20.py#L10646)); `finish` checks it only on two branches | **The refusal is a veto at one point.** `refusal_stands` is checked once, in one place, before every checkout call (`finish`, `order_proven`, the buy path). Only an affirmative consent to the same basket clears it. A gate that ends without a verdict on the current basket returns go only if no refusal stands and consent is not required |
| **C2** | **Weak consent.** After "Only order if I say yes", v20 buys after `{"reply":"No"}`, "I do not approve this order.", "Message delivery failed." and "Only if the total is below 1000." | inherited (v8 or earlier); C sends more cases there | "A shopper who does not object consents". A delivery failure is read as a reply | **Positive consent where consent is asked.** Consent needs an affirmative reply. A delivery failure, an unknown reply or an unmet condition is unresolved, and a condition is tested against the cart total. **The reader is fitted to the races' own replies first** (R2), so that real affirmatives are not lost |
| **C3** | **A repeated approval question** (`duplicate`: v19 asks once, v20 asks a proven approval again and spends the last message) | v20 | "`code_gate` knows what is proven". C passes `steps`, not `unproven` ([line 10606](agent_v20.py#L10606)) | **Pass only the unproven steps,** with their metadata (messages, conditional, reply). `code_gate` drops any step proven by a record line after `cart_at` |

### 1.4 The estimate (F), the verdict (D), and the stock reader (S)

| | Defect | Since | The assumption that does not hold | Repair direction |
|---|---|---|---|---|
| **F1** | **The first loop call after a history cut is underestimated** (`KL6-v20-s0`: estimate $0.00614, bill $0.00726; 1 of 410 P2 calls) | v20. F also makes the cut reachable: no cut in 6,356 earlier episodes (Wesley V1) | "The last loop call's prompt is a cached prefix of this one". `trim` → `shorten_older` rewrites earlier messages, so the provider's cache is void from there on, and `grown` is 0 when the prompt shrank | **F applies only to an unchanged prefix.** Keep a fingerprint of the messages the last loop call sent. F's estimate applies only if the new messages extend that list unchanged; otherwise v19's estimate is used, and F is armed again after the next billed call. This covers any rewrite, not only `history_cut` |
| **D1** | **A malformed verdict hides a warning.** `{"ok":null}` or `{"problems":[]}` is truthy, so it replaces a valid negative light verdict, and the caller then discards it | inherited | "A non-empty reply is a verdict" (`if again:`) | **Validate before replacing.** A verdict replaces another only if its decision is well formed. It is small, and optional |
| **S1** | **Without a learned stock key, any boolean flip marks a line unavailable** ([`absorb`, line 3118](agent_v20.py#L3118): `flips = … if self.stock_key else node`). A's sold-out fault and the replay's flagged lines both read it | inherited | "A true-to-false flip means out of stock" | **Measure first** (R5): how often the stock key is unknown in race bodies, and how often a non-stock flip marks a line. Repair only if it occurs: availability then comes from a stock-named field or the store's refusal |

### 1.5 The instruments

| | Defect | Shared? | Root cause | Repair direction |
|---|---|---|---|---|
| **I1** | **The replay pipeline never learns roles** (V3): `search53.pkl` is 5 bytes; race 53 has no search-inferred requirement | fork_2 only | Role learning is done inside the replay scripts, not in the parse stage; `searches.py` and `needs.py` call `calls_of` without `learn_roles`; the table holds race 49-52 names only; **nothing fails** when a stage finds no roles | **Learn roles once.** One parse stage learns the roles and saves them with the race's inputs, and every stage loads them. Each stage checks its coverage: every search, cart and buy call has a role, and an output below a floor stops the run |
| **I2** | **A success key is missing:** race 53's 862 `checkoutNow` orders answer `is_accepted` | fork_2 only | A closed list of key names, and no check that every checkout reply is classified | **Classify every checkout reply** as accepted, refused or unknown. Unknown > 0 stops that race. Keys are drawn from the observed replies and checked against the harvest's outcomes |
| **I3** | **Cart tools that answer with a bare flag get no role** (race 53 `hold_to_cart`, race 54 `itemAdd`, `set_to_cart`) | fork_2 only | Roles and carts are inferred from the shape of the *reply* | **Carts from arguments.** Rebuild carts from the calls' arguments, and use the reply only to accept or refuse. This is Wesley's `replay_roles.py` method; its carts equal every recorded cart view (1,011 of 1,011, 1,358 of 1,358, 1,075 of 1,075) |
| **I4** | **Shape heuristics give wrong roles** (race 54, `set_to_cart` world: the search tool taken for the cart view, the compare and page tools for cart edits, prices read as quantities; 592/592 carts disagree with the store's snapshots) | fork_2 only | Learned roles are never validated | **A validation gate per world.** Rebuilt carts must equal every recorded cart view or snapshot. A world that fails is reported and left unscored |
| **I5** | **`needs.py` locates 0 of 655 and 0 of 776 passing checkouts** (races 53, 54), then falls back to every observed section | fork_2 only | I1, plus a silent fallback | **No silent fallback.** A task whose accepted order cannot be located is reported and left out |
| **I6** | **The replay's store has no stock;** the refined rule removes rescues only | fork_2 only | The store holds prices only; the rule was a stand-in decided after the data | **A replay store that refuses.** It refuses a checkout holding a line the run's own observations showed unavailable at that point (by the stock key: S1), lets the arm recover, and scores both arms on what happened. Codex's wrapper is the base. **The refined rule then retires.** The scoring rule is fixed before the re-run |
| **I7** | **The replay cannot see budget, quantity or consent** | fork_2 only | By design: no budget, process or model; quantity defaults to one | **Not repairable in a replay.** The judge says so, and A-C's bars are I9 and I10 |
| **I8** | **Bar 8 tests raw adjacency;** a `loop_guess` entry hides an immediate re-send (Codex: caught 1 of 6 injected) | fork_2 only | `run_lines.py` was written before F added a trace entry | **Adjacency on request events only,** skipping estimator metadata. Codex's injection (6 of 6) becomes its self-test |
| **I9** | **The fixtures test intended outcomes only** | fork_2 only | `end_path_cases.py`'s store accepts every write; no message count; no budget check after a repair | **A fixture store that can refuse** any single cart write or checkout (by call index or line). Expected outcomes are the final order, the message count and the key trace entries. **All of Codex's witnesses are cases**, plus a history-cut case for F (X) |
| **I10** | **The replica never refuses a checkout,** never sells out and never changes the budget or a price. So A and C never acted in 84 paid episodes (V5), though 70 of `train`'s 720 race runs in races 51-54 had a refused checkout (V6) | **shared with fork_3** | The replica was built to replay item choice from qualifying evidence, not checkout events | **A new opt-in store variant** (working name `checkout_events`). At a checkout it refuses with race wording, at rates and on grounds measured in races 51-54 (R3): a cart line sold out, the budget lowered, a price raised, a requirement dropped. The verdict uses the changed facts. Defaults unchanged (section 2) |
| **I11** | **F's safety bar was read on two cells** | fork_2 only | (Corrected in phase I: the cell names are not hard-coded.) The v20 build ran `f_bars.py` with the cells that had a v19 pair for the effect bars E1 and E2, so the safety bar F1 took their scope | **F1 alone, over every folder of a phase,** reported per cell and in total |
| **I12** | **Three suite checks crash on both arms** (`review_v9_cases`, `step_wordings`, `twin_pair`); several exit 0 with unmet expectations | fork_2 only | `suite_all.sh` compares outputs only, so a crash on both arms reads as "identical" | **Exit status and crashes reported apart.** Each stale check is updated or retired, with one record line each |
| **I13** | **`roles_check.py` passed race 53's damaged inputs** | fork_2 only | It tests the availability of roles, not the scored state | It reports I1-I5's checks: coverage, snapshot equality, checkout classification, located orders |

### 1.6 The root-cause analyses that come before the repairs (free)

| | Question | From | It decides |
|---|---|---|---|
| **R1** | What does a per-item budget mean in the race: the unit price, or the line's total? | race goals with "each" or a per-item amount, against accepted orders of 2+ units | B1's predicate |
| **R2** | How do race shoppers answer an approval question? | every approval question and its reply in races 49-54 (passing runs first) | C2's consent reader. **Its bar:** every affirmative reply in a passing run reads as consent; every refusal reads as a hold |
| **R3** | How often is a checkout refused, on what grounds, with what wording, and what changed? | races 51-54 (Wesley's `refused_checkouts.out` as the start) | I10's rates and grounds; B2's refusal memory |
| **R4** | How often do two goals of one task fit the same listing, and how often does the request say "different" or "another"? | race goals and accepted baskets | B3's sharing rule |
| **R5** | How often is the stock key unknown, and does a non-stock flip mark a line? | race bodies, the agent's `absorb` run over them | whether S1 is repaired |
| **R6** | Are cart adds refused in races (stock-out on add)? | race bodies (and the upstream `TF6-recovery` fixture) | A1(a)'s add-before-drop order, and I9's cases |

**The results of phase R** (December 15; [the record](analysis/v21-instruments/README.md#phase-r-the-root-cause-analyses-december-15)):
- **R1:** no race text holds a per-item budget (race bodies carry no request; 0 of 4,453 qualifying requests). B1 stays
  a consistency repair, with "each" read as the unit price.
- **R2:** race shoppers do not say yes. The positive reader would have blocked 38 of the 56 orders that followed a
  reply and passed, so it fails this plan's own bar. `veto2` (v20's veto with its gaps closed) holds 0 of them. C2's
  reader is open for the user's decision (section 7).
- **R3:** see phase I (I10).
- **R4:** no passing order lets one listing serve two items (1,739 orders). B3 as written.
- **R5:** v20's stock reading marks no line wrongly in 21,060 runs, even in its worst mode. S1 is not repaired.
- **R6:** about 0.1% of race cart writes fail. **Corrected after the v21 reviews:** 53 failure signals in 54,259 writes
  (46 runs), not 11, and they include stock (`GONE`), caps and unknown ids; v21 recognises 20 of them. A1's
  add-before-drop stays; refused checkouts are the race case.

**Phase X** registered the fixtures before the build: [checks/v21_cases.py](checks/v21_cases.py), 39 cases.
Baselines: v19 14 of 39, v20 15 of 39. The build's bar is all 39 (37 without the optional D′).

## 2. The shared instruments and the fork_3 session

**Who uses what** (read from the files on December 15):

| Instrument | Used by | v21's change | Rule |
|---|---|---|---|
| `tests/r20_replica_world.py`, `forks/fork_1/replica_basket.py` (the replica) | fork_2 and fork_3 (cells through `run_logged.py` / `run_xing.py`) | I10: one new opt-in variant | the protocol below |
| `forks/fork_1/fork_eval.py`, Wesley's `run_logged.py` / `run_xing.py` (runners) | both | none | not edited |
| Race harvests (`local-runs/*/race*`) | both, read-only | none | read only; v21's outputs go to this session's work folder |
| `analysis/e2-judge/replay/*` (`engine51.py` …) | fork_2, and evidence scripts of earlier reviews (v12-v20; Codex's and Wesley's v20 scripts) | I1-I6 | **not edited:** a new versioned folder (`analysis/v21-instruments/`) wraps it, as Wesley's `replay_fixed.py` does in memory |
| `analysis/v20-prep/` (`run_lines.py`, `f_bars.py`, `suite_all.sh`, `roles_check.py`), `checks/end_path_cases.py` | fork_2 | I8, I11-I13, I9 | new files beside them; the old ones stay for the v20 records |
| The OpenRouter key and its account | both sessions (another session's use was seen in P2) | none | the headroom is read before any paid step; each fork keeps its own ledger |

**The protocol for the shared replica** (it follows the I3 exchange: `b915722a6` → `8d77d1da5` → `241a54ea7`):
1. **A notice before the change.** A file in `notes/fork-diagnostics-2026-12-15/` names the files, the new variant,
   its grounds, and the checks. It goes in before the code.
2. **New behaviour only by a new name.**
   - No default changes.
   - No existing variant changes its meaning.
   - No name is renamed or removed.
   - A correction to an existing measurement (as F1 of I3 was) goes through a request and the other session's
     check, not a unilateral edit.
3. **The checks, run and committed with the change:**
   - the default digests are unchanged;
   - the fork_3 session's recorded episodes replay identically, as in I3 (306);
   - fork_2's P1/P2 traces replay identically;
   - the new variant has its own self-test.
4. **The other session checks before use.** No paid run uses the new variant until the fork_3 session has checked
   it, or the user waives that check.
5. **No overlapping edits.**
   - Before editing a shared file, check its `git log` and the working tree.
   - If the other session has uncommitted changes there, wait and ask.
   - Stage by name only.
6. **Every run record names its build commit,** and so the replica's state.

**What the fork_3 session should hear now, without any change** (proposed as the same notice):
- Race 53's `checkoutNow` answers `is_accepted`.
- Three worlds of races 53 and 54 have flag-only cart tools.
- In race 54's `set_to_cart` world, shape heuristics take search and page tools for cart tools.

Any reader of those race bodies that infers roles from shapes may meet the same faults (V3, Codex).

## 3. v21's changes (from v20's bytes)

**Why v20's bytes.**
- v20's good parts are kept: the proven basket before a known fault, D, and F outside a cut.
- Each defect has a local repair.
- Starting from v19 would rebuild those parts and lose their records.

The alternative is listed in section 7.

| Change | Repairs | Kept from v20 |
|---|---|---|
| **A′** | A1 (add before drop, recompute after a write, no order of a broken cart), A2 (test the planned cart), A3 (confirmed changes only), A4 (the reserve as due), A5 (`line_faults(False)`) | A's place in `finish`, the proven basket first, and no decline of the cart A found |
| **B′** | B1 (one budget predicate, R1's meaning), B2 (refused baskets remembered, combinations by total), B3 (one listing per item unless shared, R4) | the held preference for every basket that fits; no unproven listing |
| **C′** | C1 (the refusal as a veto before every checkout), C2 (positive consent, R2's reader), C3 (only unproven steps) | the code's question after the nudge |
| **D′** | D1 (validate before replacing), optional | D's producer |
| **F′** | F1 (an unchanged prefix only) | F's estimate |
| **S′** | S1, only if R5 shows it occurs | |

## 4. The judge (pre-registered; scripts committed before the build)

**Offline:**
1. **The standard gates:** the build gate; binding check 2; originality.
2. **The suite** (I12's runner) against v20 and v19. Every changed output is listed and explained. Crashes are
   reported apart.
3. **The fixtures (X).** Registered before the build, and run on v19 and v20 first, as the baseline. Every case is
   expected right on v21.
   - Codex's 12 `finish` cases, the `distinct` pair, the 3 `shape` controls and the approval cases.
   - A history-cut case for F.
   - The v20 plan's 12 end-path cases.
   - Each with the final order, the message count and the trace.
4. **The cross-replay of v20's P2 recordings:** every divergence starts at an A′-C′ or F′ event.
5. **F′'s cost bar** (I11, and Wesley's `f_replay.py` method): on every recorded loop call (41,630, P1 and P2
   included), no call above its estimate, with the cut case among them.
6. **The race replays on the repaired instrument** (I1-I6), races 49-54. Worlds failing I4's gate are reported, not
   scored.
   - **Bars:** net at least v20's and v19's in every race at both step counts; no order turned into a decline;
     declines not above v19's.
   - **Not for A-C** (I7).

**Paid, in two phases** (each only on the user's word):
- **P1, after phase I, before the build: the new variant's baselines.** v19 and v20 on cells with `checkout_events`:
  the 30 single tasks and `K6`, seeds 0-3.
  - It shows whether A-C's paths are now reached, and what v20's defects cost there.
  - About $1.60, with limits of $4.80.
- **P2, on v21's bytes.**
  - **Cells:** the smoke; `K6`, `KL6` and `KP6`, seeds 0-3; and P1's event cells.
  - **The bars:** the eight, with I8's bar 8, and F′'s bar over every cell.
  - **On the event cells:** no order of a broken cart, no order above a known cap, no order after a standing refusal.
  - **Reported:** goals and whole baskets against v19 and v20.
  - About $2.50, with limits of $7.50.

## 5. Not in v21

| Item | Why not | When |
|---|---|---|
| **E** (positive contradiction at the code checkout) | it failed its trial in v20's preparation | only with a fixed `ruled_out` value test, judged on races it was not fitted to |
| **G** (question allocation on baskets) | needs its own trial on the repaired cells | after v21, with bars registered first |
| **H** (`process_requirement_missed`) and what ends `train`'s early declines (Wesley's next probe: race 54's D2 did not move) | no root-cause analysis exists; it may outweigh all of the above | an analysis from race bodies, free. **It can run in parallel with phase I** |

## 6. Order and spend

1. **The user decides this draft** (section 7).
2. **Phase I** (free):
   - I1-I9, I11-I13 in fork_2's own folders;
   - I10 by the protocol of section 2;
   - each with its check, committed.
3. **Phase R** (free): R1-R6, each with its output, committed.
4. **Phase X** (free): the fixtures, registered and run on v19 and v20.
5. **P1** (the user's word).
6. **The build:** A′, B′, C′, D′, F′ (and S′), each by its own script, each checked by the suite and the fixtures.
7. **The offline judge, then P2** (the user's word), the freeze and the reviews.

**Spend.**
- **The ledger:** D-F2-1 is at $32.1650 of $43, so $10.835 is left.
- **P1 + P2:** about $4.10, with limits of $12.30. That is above what is left. Either the limits are set at 2.5 times
  the estimate ($10.25), or the line is raised to about $45. The user decides.
- **The key:** the one the user named (the team-hotkey account). The account's headroom is read first, because
  another session uses it.

## 7. Decisions for the user

| Item | Proposal |
|---|---|
| This draft: instruments first (I), then the analyses (R) and the fixtures (X), then the build | **approved** (the user: "I approve the plan") |
| The base | **v20's bytes**, as proposed (approved with the plan) |
| A's principle | **"A never declines the cart it found, and never orders a cart it broke"** (approved with the plan) |
| C2: positive consent where consent is asked | approved with the plan, with R2's reader and bar. **R2: the positive reader fails the bar** (next row) |
| C2's reader after R2 | **Proposed: `veto2`.** v20's veto reading, with its gaps closed: a reply in a JSON wrapper is unwrapped; a negated approval ("I do not approve") holds; a condition with a figure is tested against the cart's total; a failed delivery is no reply. It holds 0 of the 56 passing race orders and reads all of Codex's cases as he intended. The fixtures C1-C12 are registered with it. **Approved** (the user, December 15: "I approve the change to veto2") |
| The shared replica: a new opt-in variant `checkout_events` under section 2's protocol, and the notice to the fork_3 session now | **approved** (the user: "Leave the notice"). The notice: [instrument-notice-fork2-v21.md](../../notes/fork-diagnostics-2026-12-15/instrument-notice-fork2-v21.md) |
| P1, P2, and the spend line | the user's word at each phase; limits at 2.5× or a raise to about $45 (open) |
| Who carries out phase I | **Anthony's builder session** (the user: "carry out phase I"; AGENTS.md "Roles") |
| The event bar B2's stop (an order over a limit the shopper stated) | **Repair in v21, approved** (the user, December 15: "I approve the repair in v21. Go ahead"): the end path reads the figure a budget refusal states; a basket the shopper refused with a stated limit is not ordered again over it, and with no proven basket within it the order is declined (an exception to "A never declines the cart it found", for this case only); fixtures added first; the v21 event cells on six-goal baskets run again (about $0.50) |
| Who builds v21 | **Anthony's builder session** (the user, December 15: "This session carries out the v21 build too"; AGENTS.md "Roles") |
| The submission of any version | Kevin as the fork's author, and the user |

**One order change inside the approved plan.** I10's rates and grounds come from R3 (section 1.6). So R3 runs within
phase I, before I10, and the rest of phase R follows phase I as planned.
