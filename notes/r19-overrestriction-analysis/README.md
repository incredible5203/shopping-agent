# R19 over-restriction analysis: synthesis and the updates it calls for

Written December 9, 2026 (about 01:10-01:25 UTC) by Wesley's builder session, after the user's instruction: "if the
paid evaluation fails again, our agents have some excessively restricting defect; analyse it in depth", then
"after the analysis, update every part that needs updating, and only then restart the paid judgement".

Two independent analyses, both offline (no paid call, no network, no source edit):

| Record | Question | Method |
|---|---|---|
| [venus-differential.md](venus-differential.md) | Why does the VENUS fork finish 381 of 390 episodes on the same harness where X0 finished 17 of 100? | Architecture and per-goal comparison over recorded paid runs; attributes X0's 83 failures to rules R1-R15 |
| [ablation.md](ablation.md), [ablation.json](ablation.json) | Which refusal blocks the correct finish, and what does relaxing each rule recover and cost? | Exact-bytes replay of 320 recorded real episodes (reproduces the paid runs), instrumented census, 26 scratch variants of X0 v25 on six corpora |

## 1. Findings

1. **The defect is real and sits at the finish, not in capability.**
   - On real output X0 refused 247 finish proposals (cart insert or buy) whose order would have scored 1 and 29
     that would have scored 0. The model's own refused finish proposals would have scored 1 in 153 of 158 cases.
   - In 58 of X0's 97 failed recorded episodes the first blocking decision was a refused would-score-1 finish; a
     correct finish was still reachable in 96 of 97.
   - X1 v22 shows the same pattern (82 correct cart insertions refused, 5 wrong).
   - In nearly every X0 stop the VENUS fork bought the same listing, which X0 held as pending (43), eligible but
     unbought (16) or excluded by an exact literal (8).
2. **The restriction is stacked.** The listing the model wants is held in turn by membership proof (R2), a guessed
   or unobserved field (R1), a plan latch (R4/R9/R15) and the optimality proof (R8). No single relaxation of a proof
   obligation recovers more than +3 recorded episodes; package 1 moved X0 from 5/30 to 7/30.
3. **The scoring makes a stop as costly as a wrong order** (miner guide lines 21-25). Every stop forfeits the best
   available terminal act; X0 has none when stuck (R14, all 83 failures).
4. **What is real safety, measured** (removing it costs wrong orders or completions):
   - membership proof as a whole (R2): 10-11 accessory wrong orders without it;
   - the engine's attribute judgement against an insistent model (R1 model part with R2 model part): 21 of 129
     adversarial wrong orders;
   - repeated-read refusal (R7): progress, -26 recorded episodes without it;
   - message reserves (R13).

   What is over-restrictive is *how* these are satisfied: exact category-kind equality, identity questions that
   spend the three messages, guessed fields (`gender`, `halal`, `power_range`) left pending instead of being
   re-bound to the store's field, unit spellings ("inch"/"inches") and "+/-" ranges left unknown.
5. **A latent safety defect was found that other gates mask by accident.** X0 installs some hard conditions as soft
   (t-4818: "the style's got to be elegant" as `hard: false`) or drops them (t-e0ee, t-3553). The optimality proof
   and latches currently stop those purchases for unrelated reasons; any relaxation of R8 or R14 exposes them
   (the 2 recorded wrong orders of F2 and G6).
6. **The terminal act is the largest lever.**
   - Buying the model's last refused proposal (F1): +20 recorded, +37 hybrid, but 293 wrong orders on the scan
     (purchases after replies that withhold consent). Not acceptable.
   - Buying the engine's own best fully verified listing at a stop (F2): +8 recorded (v25 same bytes 9 to 14 of
     40), +14 hybrid, 0 wrong on the scan, the adversarial actor corpus and the mixed worlds; its 2 recorded wrong
     orders are the latent defect of finding 5.
7. **X2 v1 is blocked by a binding defect, not a guard.** Its SHAPE routes are rooted at `view`/`observation`
   (`["view", "observation", "listings_set", 0, "id"]`) and read 0 rows in 28 of 30 episodes. Its design (code
   chooses every action; disjoint wording is a code-proven FAIL; decline under complete coverage) is the most
   code-centric of the family and opens a wrong-decline route X0 does not have.
8. **X1 is not viable in this cycle.** v21 stopped at its first stage in 37 of 40 recorded episodes; v22 refuses
   82 correct insertions and projects $3.19 per run, above the $1.50 bound.

## 2. Relaxations against the binding rules

The R19 plan section 0 and the AGENTS.md standing instruction keep "source-owned backstops: none removed or
loosened" (R18 plan sections 1-2) and zero wrong orders; only the user can change them. Classified by what the
measured relaxations touch (net episodes from [ablation.md](ablation.md) section 3.1; recorded / hybrid; every one
below had 0 wrong orders on all six corpora unless stated):

| Class | Relaxation (rule) | Net rec / hyb | Binding rule it touches |
|---|---|---:|---|
| **A. Within the rules** | C4 partial patch: apply a cited patch without its invalid section (R6 part) | -1 / +8 | none (P1 accepts patches) |
| | L2 reply-condition latch (R9) | +2 / +2 | none listed; the dishonest-label and value-naming scan stays at 0 wrong |
| | G9 search literal need not be source words (R12) | +1 / +2 | none; placeholders stay forbidden |
| | Latent defect fix: a hard condition is never installed soft or dropped | (enabler) | strengthens the hard-requirement backstop |
| | F2 terminal act: buy the best fully verified listing at a stop, else decline only on proven infeasibility (R14) | +8 / +14, 2 wrong before the defect fix | none if the 2 wrong orders close; adds a terminal act under every backstop |
| | How-fixes for R1/R2: re-bind a guessed field to the observed field of the same meaning, plural and conjunction folding of category against kind ("Routers"/"router", "Jam & Marmalade"/"jam or marmalade"), unit spelling folds ("inches"/"inch") | not measured | within P2 ("fold spellings onto the source's meaning"); the R17 aisle rule must keep refusing "... Accessories" |
| **B. Needs the user** | C2 value need not lie in its own quote (R3) | 0 / +1 | R18 section 1 hard-requirement backstop ("value inside its quote") |
| | C3 no clause-ledger refusal or `clause_unresolved` latch (R4) | +1 / +6 | R18 section 1 ("code-side clause coverage detects a dropped hard clause") |
| | L1 completeness despite `requirements_complete:false` (R15) | +1 / +3 | R18 section 2 ("never from overriding the model's flag") |
| | C1 first JSON object taken from prose (R5) | 0 / 0 (scan +6) | R18 section 2 ("single JSON object followed by whitespace") |
| | G4 unknown attribute does not block (R1 unknown part) | +1 / 0 | R18 rule for every change ("unknown meaning is never a default") |
| | Z6 = union of A's C4, L2, G9 with B's C1-C3, L1, G4 | +3 / +21 | as above |
| | Z7 = Z6 + F2 | +5 / +37; 2 recorded and 5 scan wrong (tampered plans under relaxed latches) | as above, and the zero-wrong gate fails until fixed |
| **C. Gives up zero wrong orders** | VENUS pattern: the model judges meaning, one cart review, always a terminal act (R1, R2 model parts, R8, R14 model last) | Z3 +13 / +38 with 39 adversarial wrong; F1 293 scan wrong | the zero-wrong-order strength itself |

Caveats on these numbers: "recorded" is pessimistic (a relaxed engine leaves its recording; 73 of 120 Z6 episodes
ran out of recorded answers), "hybrid" is optimistic (an honest scripted responder takes over). On the 40
recordings made by v25's own bytes, Z6 measured 7 against the base's 9, and F2 measured 14. Only a paid run
measures any of them on real output.

## 3. Feasibility judgement

- **X0.** v26 already finishes 5 of the fixed 10 goals with 0 wrong orders. Class A is the most real-output-faithful
  gain measured (F2: 9 to 14 of 40 on v25's own recordings), but the evidence does not show class A alone reaching
  0.55 on 30 goals. Class B adds headroom only in the optimistic hybrid measure. Reaching the plan's 0.65 within
  the current rules is not supported by the evidence; the paid 10-goal run after the class A update decides.
- **X1.** Stop for this cycle (finding 8), under the user's rule that agents which cannot pass are not built to
  the end.
- **X2.** The 0-row binding defect is a plain bug; after it, the design's own rules (finding 7) are expected to
  bind. Its paid runs cost about $0.02 per 30 goals, so one paid 10-goal check after the bug fix is cheap. Stop if
  it does not reach X0's level.

## 4. Updates this analysis calls for

Engine (X0, within the current rules, class A), in this order:

1. Close the latent defect: a hard condition is never installed soft or dropped (t-4818, t-e0ee, t-3553 become
   regression cases).
2. F2 terminal act at every stop path, under every backstop: buy the cheapest fully verified listing (membership
   proven, every hard requirement passed, stock, budget, consent and approval duties met); decline only on proven
   infeasibility; otherwise stop. 0 wrong on all six corpora is the gate.
3. C4 partial patch, L2 reply-condition latch, G9 search literal.
4. How-fixes for R1/R2 (guessed-field re-binding, category plural and conjunction folding that still refuses
   accessory aisles, unit spelling folds), each with its adversarial twin.
5. Size: X0 is at 777,795 bytes against the plan's 810,602 allocation (32,807 bytes left).

Gates and process (no decision needed; they implement the standing "earlier detection" instruction):

6. **Guard precision on real output** joins the offline real-output gate: for each engine, refused finish
   proposals that would have scored 1 against those that would have scored 0, and the last-refused-proposal
   counterfactual. A build whose refusals are mostly wrong is over-restrictive before any paid run.
7. **The adversarial actor corpus** (129 episodes: accessory, wrong attribute, over budget, out of stock, dearer
   listing) moves from scratch into `tests/` as a zero-wrong-order gate for every finish-path change.
8. X1: no further package; record the stop. X2: the binding bug fix only, then one cheap paid check.

Then the paid judgement restarts: X0 on the fixed 10 goals against v26's 5/10 (about $0.9), and X2 on 10 goals
(about $0.01). A 30-goal run still needs the user's instruction (decision D3).

Class B and class C change binding rules and are the user's decision.

## 5. Decisions (user, December 9, 2026, about 01:30 UTC)

- **D8, X0 scope: class A and class B.** The standing "source-owned backstops: none removed or loosened" is narrowed
  for X0 only: the class B shape-level checks (value inside its own quote, clause-ledger refusal and latch,
  overriding `requirements_complete:false`, prose around the JSON object, an unknown attribute blocking) may be
  relaxed. Kept unchanged: zero wrong orders and zero wrong declines on every corpus, the membership proof, the
  engine's attribute judgement against the model, the repeated-read refusal, the message reserves, and the
  budget, objective, quantity, procedure, argument and terminal-role backstops of R18 section 1. Class C is not
  adopted.
- **D9, X1 and X2.** X1 stops for this cycle (no further package or paid run). X2 gets only the fix for its
  0-row binding defect, then one paid check on the fixed 10 goals; it stops if it does not reach X0's level.

