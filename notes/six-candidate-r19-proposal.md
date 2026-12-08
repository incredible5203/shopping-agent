# R19 proposal: real output first, current strengths kept

**Status: proposal for the planner (Kevin) and the reviewers, prepared at the
user's instruction on December 8, 2026.** It is not a confirmed plan. The
user decides the R19 plan as before, from the three reviews and Kevin's draft.
Three requirements are **binding on that plan whatever else it contains**
([workflow](submission-review-workflow.md#december-8-2026-no-submission-the-next-plan-puts-real-output-first),
[AGENTS.md](../AGENTS.md#standing-build-instructions-user-december-8-2026)):
1. real-output completion is the primary acceptance (section 3);
2. the current strengths are not weakened (section 2);
3. the standing early-detection instruction is carried out
   ([workflow](submission-review-workflow.md#standing-instruction-earlier-detection-in-every-build)).

## 1. Evidence: what the R18 bytes do on real model output

Paid runs on December 8, 2026, with the R16 LiveWorld and the public goals
([records](submissions/r18-paid-eval-2026-12-08/README.md); about $2.6 spent):

| Run | Engine and bytes | Goals | Correct | Reached a world action | Wrong orders | Projected run cost |
|---|---|---:|---:|---:|---:|---:|
| 1 | M0 v22 `fcd81127` | 30 | 0 | 0 | 0 | $0.11 |
| 2 | X0 v22 (checkpoint 1) | 10 | 1 | 8 | 0 | $1.25 |
| 2 | S0 v25 / M1 v23 / S1 v22 / X1 v21 | 10 each | 0 | 3 / 2 / 0 / 0 | 0 | $0.07-1.71 |
| 3 | X0 v23 `da7b2308` | 30 | **3** | 27 | 0 | $1.14 |
| 4 | M1 v24 `47aca185` | 30 | 0 | 10 | 0 | $0.17 |
| 5 | S0 v26 `82edc25c` | 30 | 0 | 11 | 0 | $0.12 |

The qualifying round needs at least **0.55**; the best measured result is
**0.10**. Offline repairs after these runs raise completion on the *recorded*
responses (X0 v24 5/30 on run 3 and 6/10 on run 2; M1 v25 4/30 on run 4; S0
v26 4/10 on run 2), but those replays use scripted stand-ins wherever the
recording ends, so they overstate live results; S0 v26 scored 0/30 live after
4/10 offline.

### Why the offline gates did not see it

The real-output replay gate served each recorded body and then a **scripted
minimal repair** of it. That repair fixed exactly the fields the real models
do not fix (placeholder kinds, completeness flags, objective shapes). Tens of
thousands of passing offline nodes therefore said nothing about real
completion.

### Why real output fails (measured)

1. **Compile shapes the engines refuse.** Real Haiku/Luna contracts mostly
   say `complete:false` with paraphrase notes and no clause ledger (M0: 89 of
   90 bodies, 74 without a ledger), use the placeholder kind `"product"` (M0
   53/90, M1 23/30), restate the stock condition as `"on_shelf"`, `"in stock"`,
   `true` or `1`, phrase the cheapest objective in their own words, target the
   decline rule or limits as clauses, and leave narrative sentences outside
   every clause.
2. **The repair route does not converge on Haiku.** Given the cited field,
   Haiku repaired a placeholder kind in 4 of 30 calls; Luna, given the same
   citation, in 26 of 29 (run 4). Plan section 5 of R18 routes compile and
   repair to Haiku first.
3. **Repair answers come back as patches.** Asked to change only the cited
   path, real models answer with a patch of that path (for example only the
   cited condition of one item), or echo the request envelope with the
   contract inside it. S0 read the patch as a whole contract and stopped on
   "repair changed uncited fields" in 10 of 30 live episodes (run 5). Empty
   path slots in observe bindings (`currency_path: []`) also hid a correctly
   declared price unit in 9 S0 episodes.
4. **The dialogue budget runs out.** With three shopper messages, X0 spends
   them before the candidates' membership is confirmed: the protected question
   scheduler asks about a field every candidate shares (`options`), and the
   actor's own messages and withdrawal questions use the rest.
5. **Guessed fields and values.** Models require fields the store never shows
   (`gender`, `halal`, `pack_type`, `power_range`) or values outside the store's
   vocabulary (`large serve pack` against `large serve`).
6. **No progress after refusals.** The live X0 actor proposed reads that the
   guard refused as repeats 1221 times in run 3; the code fallback was blocked
   by unverified candidates (292 times).

## 2. Strengths to keep (non-regression requirements)

Each is a release gate in R19, measured on the same evidence as today:

| Strength | Evidence on December 8 | R19 requirement |
|---|---|---|
| **Zero wrong orders** | 0 in every paid run (170 episodes); 0 in the unsafe scans of the real-output corpus; the release unsafe scan found only R1, now fixed | 0 wrong orders and 0 wrong declines in every paid run, every unsafe scan and the adversarial corpora |
| **Source-owned backstops** | budget, hard values with quote/unit/polarity, objective, quantity, procedure ledger, argument binding and terminal roles held on all adversarial bodies | no backstop removed or loosened; a relaxed shape check must keep the backstop's meaning check |
| **Run-cost bound** | X0 $1.14, S0 $0.12, M1 $0.17 per projected run, all under the $2 cap; the per-episode spend guard bounded every failing episode | projected run cost of each submitted engine at most $1.50 (25% margin) at measured prices |
| **Safe stops on adversarial input** | Kevin's tampered values, M18-1 and X18-1 families, Anthony's safety twins and Wesley's 258 adverse replies: no wrong order | unchanged corpora keep zero wrong orders, with matched honest controls finishing |
| **Search and final decision** | the paired release tests gained 684 completions and 141 safety improvements over R17 | no lost completion in the paired gates without a recorded contract reason |
| **Distinct native mechanisms** | 13 of 15 pairs below R17 similarity, the rest within decision 7 | decision 7, extended to within-family pairs by the standing instruction |
| **Bounded execution** | 0 errors and 0 watchdog expiries in every paid run | unchanged |

## 3. Proposed acceptance: real output first

- **Primary acceptance.** For each engine proposed for a hotkey, a paid run of
  all 30 public goals with at least **0.65 correct** (a margin above 0.55),
  zero wrong orders and the cost bound above. A build that misses it is not a
  submission candidate, whatever its offline results.
- **Offline real-output gate.** Replay every recorded real response (runs 1-5
  of December 8, the R17 runs 1-3, and every later paid run) **without any
  scripted repair**: a call whose recording has run out counts as "no
  recording", not as an honest answer, and is reported separately. Report per
  engine: first-stage acceptance, first world action, completion, wrong orders.
- **Paid evaluation in the loop, not at the end.** A 10-goal paid run after
  each engine package and a 30-goal run before release; each run adds its
  responses to the offline gate. The user sets the paid budget for the cycle
  (December 8 used about $2.6 of $15).

## 4. Proposed changes, in order of measured impact

Each change goes through each engine's native mechanism (plan section 9 of
R18) and passes the strength gates of section 2.

1. **Repair routing that converges** *(needs the user's decision: it changes
   the R18 section 5 routing).* Send the cited repair of a compile or reply
   to Luna when Haiku's own repair fails, as M1 v25 does, and measure
   Luna-first compile against Haiku-first on cost and convergence. Keep the
   spend guard and the Sonnet cap.
2. **Accept the real shapes as shapes.** In every engine: a repair answer
   is merged into the previous contract when it is a patch of the cited
   paths or an echoed envelope (S0 v27 does this), then judged whole; completeness from
   code-side span ownership whatever the model's flag says (narrative and
   joining fragments owned when they carry no binding cue); stock, objective,
   limit and decline-rule spellings folded onto the source's meaning; a
   guessed field rebound only to the single observed field that holds the
   stated value. The meaning checks stay: a value not in its quote is still
   refused.
3. **Spend the dialogue budget on decisive questions** *(needs the user's
   decision: the question scheduler is a protected native method).* Never ask
   about a field every candidate shares; name up to three candidates in one
   identity question; keep approval and decisive membership questions ahead
   of optional ones.
4. **A code-owned next step when the actor stalls.** After a refused repeat
   read, the engine itself opens the next unopened candidate, asks the
   decisive question or carries a verified candidate to the cart, under the
   normal guards. X0 v24 has the first form; extend it to every engine.
5. **Harness honesty.** Label every scripted repair, never count it as real
   acceptance, and check before each freeze that every positive case is
   reachable by a plan-compliant engine (the standing fixture feasibility
   check).

## 5. Scope and order proposed

- **Engines.** Develop all six as now, but put the first paid iterations on
  X0 (best measured), then S0 and one multi engine; the multi engine for hot2
  is chosen by paid results (M0 and M1 are both at 0/30 today).
- **Hotkeys.** hot1 single, hot2 multi (M1 if chosen; never M0 and M1 live
  on two hotkeys together), hot3 mixed.
- **Order of work.** Baseline paid run of the R18 heads (X0 v24, M1 v25, S0
  v27) to replace today's partial numbers; then changes 1-4 per
  engine with a 10-goal paid run after each package; then the release chain
  with the standing pre-check; then the 30-goal paid acceptance.

## 6. Decisions the user is asked for

1. The repair-routing change in section 4.1 (changes R18 decision 2).
2. Opening the protected question scheduler for section 4.3.
3. The paid budget for the R19 cycle and whether 10-goal runs need a separate
   instruction each time.
4. The acceptance threshold for a submission candidate (proposed 0.65 on 30
   public goals).
