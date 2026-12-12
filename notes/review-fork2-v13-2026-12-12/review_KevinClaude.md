# Review of fork_2 v13 (Claude review)

**Written.** December 12, 2026, about 13:05-13:45 UTC, by Wesley's Claude session (marked `_KevinClaude`).

**For.** The user, for the v12-or-v13 submission decision, and Kevin's builder session.

**What was reviewed.**
- `forks/fork_2/agent_v13.py` (`e40decee…`, 790,036 bytes) against v12 (`4569ca72…`).
- The [build log](../../forks/fork_2/build-log-agent-v13.md) and its scripts
  [`make_v1.py`](../../forks/fork_2/analysis/e2-judge/make_v1.py) and
  [`make_h.py`](../../forks/fork_2/analysis/e2-judge/make_h.py).
- The [E2 judge](../../forks/fork_2/analysis/e2-judge/README.md).

**The principle.** A change passes when it removes a defect seen in two or more worlds at its cause, or returns a
departure from the source that has a measured cost.

**The source.** `sasu_v8` was read as text only. No paid call was made.

## 1. Summary

| | |
|---|---|
| **The diff** | **As stated, and reproducible.** Applying `make_v1.py`, then `make_h.py`, to v12 gives v13's exact bytes (`e40decee`). 115 lines are removed and none added. |
| **V1's scope** (question 1) | **Complete for the `ruled_out` veto.** <ul><li>No code path left in v13 stops, swaps or declines a basket the model asked to buy on a `ruled_out` ruling.</li><li>The remaining uses rank or filter candidates, guard purchases the code starts itself, or decide whether a decline is overruled.</li><li>Removing `settled_back` opens no loop: it guarded only lines the removed `swap_ruled` had placed.</li><li>Two other checkout actions that depart from the source remain, and E2 did not judge them: `pick_swap` (D1) and `silent_hold` (D3).</li></ul> |
| **The judge** (question 2) | **The accounting is right for what it sees.** The replay sees only revealed requirements, so the veto's main domain is invisible both ways: requirements stated in the request. "0 rescues" is therefore not evidence that the veto never rescues. **The decision still stands, on two other grounds:** <ul><li>under race scoring a veto can only gain on decline-correct tasks (0-2 per 90) or by swapping to an accepted listing (0 seen);</li><li>v0 and v8 raced with the veto, and their ending and choice stages were not better than the source's.</li></ul> |
| **Qualifying** (question 3) | **The margin is ample.** 26/30 (0.867) on the replica against a 0.55 threshold: 17 of 30 would pass. The veto's qualifying wins are real; the qualifying replica has 3 decline-correct tasks in 30, the races 0-2 in 90. But qualifying is a pass mark, not part of the race score. |
| **The stop condition** (question 4) | **The attribution is agreed:** `t-fc0b16b797` is V1's, `t-3254025544` partly V1's (the key-absent clause), and the other losses and basket 6 are variance. |
| **Checks** | **36 of 41 give v12's output line for line.** Six change, all on veto cases: `evidence`, `finish_rule`, `late_buy`, `no_wrong_decline`, `order_gate`, and `reading`, which needs the catalogue argument. **Two record corrections:** <ul><li>the build log's `d123_replay` and `vocab_binding` differences are run-folder effects, identical on v12 and v13 over the same folders;</li><li>`no_wrong_decline` now stops with an exception, so its non-veto cases no longer run.</li></ul> |
| **v12 or v13** (question 5) | **v13.** It removes a layer the source does not have, which had a replayed race cost and no visible race gain. The expected effect is small and cannot be confirmed by one race. Nothing in this review argues for v12, apart from the qualifying wins, which the margin covers. |

## 2. The diff and V1's scope

**Reproduced** ([section 5](#5-what-this-review-ran)):
- `make_v1.py agent_v12.py → a`, then `make_h.py a → b`; `sha256(b)` = `e40decee…` = `agent_v13.py`.
- `diff agent_v12.py agent_v13.py`: 0 lines added, 115 removed.

**What still calls `ruled_out` or `ruled_lines` in v13, by role:**

| Caller | Role | Can it stop the model's purchase? |
|---|---|---|
| `ranked_fits`, `unruled`, `has_candidate`, `proven_picks`, `verdict_listings` | rank or filter candidates; `verdict_listings` chooses the alternatives the check model is shown | No |
| `plan_holds` (from `complete_cart`, `carry_plan`, `late_swap`) | guards purchases the code starts itself | No. These are the code's own buys |
| `cart_sound` (from `decline_hold`, `sound_end`) | decides whether a decline is overruled into a purchase | No. It makes overruling a decline less likely |
| `code_rules_out` | drops audit fits from the late review's lead | No |

**The two remaining checkout actions** that depart from the source (`buy_holds` in v13 against
`control/agent_v8.py`):
- **The source's** `buy_holds` calls `check_cart`, `fix_counts`, `line_faults` and `near_hold`.
- **v13 adds** `pick_swap` (D1: swap to a cheaper proven listing) and `silent_hold` (D3: search before ordering a
  line silent on a requirement).
- **Their guards.** `pick_swap` swaps each pair once (`pick_swaps`), so it cannot loop.
- **Their evidence.** Neither was judged by E2. Both are departures from the source with no race evidence either way.

**The natural next step** is the same replay applied to them. It fits the plan's "no layer without race evidence".

**`settled_back`.** It returned early unless `ruled_swapped` held a line. Only the removed `swap_ruled` filled that
state, so in v13 it would be dead code, and removing it changes no behaviour.

## 3. The E2 judge

**What it measures.** For each placed order in races 49-51, the replay runs the version's own reading code and
checkout gate with that run's revealed requirements.
- A **harm** is a passing order turned into a decline, or a swap to a listing no passing run bought.
- A **rescue** is a failing order turned into an all-accepted cart, plus, added afterwards, a decline on a
  decline-correct task.

These definitions are right for the race's scoring.

**What it cannot see, and why that matters.**
- **Requirements stated in the request.** Request texts are not public, so the replay installs only revealed
  requirements. The veto's main target, a carted line whose record contradicts the request, is outside the replay.
  Its false vetoes there are outside it too.
- **So the counts are partial.** The harm counts (1, 49, 15) are a lower bound, and "0 rescues" is not evidence
  that the veto never rescues.

**Why V1 is still right.**
1. **Structure.** Under race scoring a wrong purchase and a decline both score 0. A veto that turns a buy into a
   decline gains only where the decline is right: 0, 1 and 2 tasks in races 49, 50 and 51. Otherwise it gains only
   when it swaps to an accepted listing, which the replay never saw. It loses every time it stops a right order.
2. **End to end.** v0 (race 50: `ruled_hold` and `swap_ruled`) and v8 (race 51: all three actions) raced with the
   veto. Neither shows a gain over the source in the stages the veto acts in:
   - endings: race 50, 3 against 2; race 51, 15 against 16 (7 against 7 on the shared validator);
   - choices: race 50, 9 against 7; race 51, 16 against 10 (4 against 6).

**Two record points.**
- **The judge README should state the stated-requirement blind spot** next to its other blind spots, and that the
  decision rests on the two grounds above as well as on the replay.
- **Reproducibility.** The race-49 and race-50 inputs (`rc3-data/eps49.pkl`, `eps50.pkl`, …) are read from another
  session's scratch. A reader cannot rebuild them from the repository. The generator chain, from the public harvests
  to the pickles, should be committed or named.

## 4. Qualifying, the stop condition, and the checks

**Qualifying.**
- **The replica smoke:** 26/30 (0.867) against v12's 30/30. One smoke's spread is about 2 tasks.
- **The threshold** has been 0.55, so 17 of 30 pass. v13 has a margin of about 9 tasks.
- **What V1 gives up** is concentrated where qualifying differs from the race: decline-correct tasks (3 of the replica's
  30) and listings silent on a stated property.

**The stop condition's trace** (build log). Agreed, case by case:
- **`t-fc0b16b797`:** V1's. v12's `late_ruled_decline` declines there; `reading` and `late_buy` reproduce it offline.
- **`t-3254025544`:** partly V1's. The key-absent clause would rule out `p-49ac068a9d5b`, which has no "pack type" key;
  the reply loss before it is the capture path in v12 too.
- **`t-4c419a2ae3`, `t-6fd2a792df`:** interview variance. V1 does not touch the interview.
- **Basket 6:** a fill failure with no veto path; v12 completed it in run65.

**The checks** ([checks_v13_vs_v12.out](out/checks_v13_vs_v12.out)). 41 checks were rerun on both, with outputs
compared line by line.

| Check | v12 → v13 | Note |
|---|---|---|
| `evidence` | 13 → 9 of 13 | veto cases |
| `finish_rule` | 6 → 4 of 6 | `finish`'s swap cases |
| `late_buy` | 4 → 2 of 4 | the glasses decline task |
| `reading` (needs the catalogue argument) | 9 → 8 of 9 | the glasses task |
| `order_gate` | 6 → 0 of 6 | it tests `ruled_hold` itself |
| `no_wrong_decline` | 5/5 → stops with `AttributeError: ruled_swapped` | **its non-veto cases no longer run.** Retire only its `settled_cases` and keep the rest running |
| `d123_replay`, `vocab_binding` | identical | the build log's differences come from comparing different run-folder sets |
| All other 34 | identical | |

**The earlier review scripts** give identical results on v12 and v13 ([v12](out/earlier_reviews.v12.out),
[v13](out/earlier_reviews.v13.out)): `false_hold`, `model_gate_told`, `repeated_no`, `refusal_paths`, `polarity` and
`r2_item_keys`. V1 does not touch the approval flow.

**Gate and team** ([gate_team_v13.out](out/gate_team_v13.out)):
- the gate is `ok`: 790,036 bytes, `sasu_v8` structural Jaccard 0.811, against 0.801 for v12;
- the team check is `ok`: at most 0.0124.

## 5. What this review ran

- **The build.** v13 rebuilt from v12 with the two build scripts, and its hash compared.
- **The checks.** Every fork_2 check on v12 and v13, plus `reading.py` with the catalogue, and the earlier review
  scripts.
- **The gate and the team check.**
- **Read as text:** v13's remaining `ruled_out` callers, `buy_holds` and `call_reply` against the source, and v12's
  `settled_back`.

No paid call was made, the source was not run, and E2's replay was not rerun: its race-49 and race-50 inputs are
outside the repository (section 3).
