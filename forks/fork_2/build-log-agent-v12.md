# fork_2 `agent_v12.py`: build log

Kept by Kevin's session under the [agent_v12 plan](update-plan-agent-v12-2026-12-12.md), which the user confirmed
(translated): "Confirm the plan and start the build."

**The starting point.**
- **The working source.** `agent.py` starts from v8's bytes (`1dab23ef…`), the version that raced in race 51 as
  `train` version 2. Before this build `agent.py` held v11's bytes (`731d6dfa…`), which stay frozen as `agent_v11.py`.
- **v11** is not a candidate.
- **v8** remains the last submitted version; it was eliminated in race 51.

**Spend.** D-F2-1 is at $12.3762 of $13.50, so $1.1238 is left. Paid runs fall under the user's standing approval of
the paid evaluations an update needs.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run64-f2v12-subject-replica | 08:31-08:47 | Smoke on the bytes to freeze (`4569ca72`, build `004f7e576`): the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper`) | 798,660 | $0.3741 | **30/30**; held-back revealed 7/8; no call refused |
| run65-f2v12-basket4-subject | 08:31-08:40 | The same bytes: six four-goal baskets (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.22 --workers 1 --per-episode-calls 120`) | same | $0.0911 | 4/6 complete, **20/24 goals**, none declined, none unjudged |

**Spend after run64-65.** $12.8414 of $13.50, leaving $0.6586.

## The build: C1 and C2 against v8

The whole diff against `agent_v8.py`:

| Plan item | v8 line | Change |
|---|---|---|
| C1 | 7881-7882 (`list_now`) | Deleted: `if len(self.items) > 1 and self.coverage_short(): return 1` |
| C1 | 7888-7894 | Deleted: `uncovered` and `coverage_short`, which have no other caller |
| C1 | 7975 (`ask_next`) | `if self.follow_up and (not (len(self.items) > 1 and self.coverage_short(...))):` becomes `if self.follow_up:` |
| C2 | 7943 (`next_ask`) | `self.lead_first(live[number], …)` becomes `live[number][:self.list_now() if self.listing else 1]` |
| C2 | 7946-7954 | Deleted: `lead_first`, which has no other caller |

**The result.** `list_now`, `next_ask` and `ask_next`'s follow-up branch now make the source's decisions
(`control/agent_v8.py:7364-7368, 7412-7418, 7439-7441`), read from the code. `lane_asked` is still written by
`settle` and no longer read; it is left as it is, as the plan says.

## The offline gates

**The build gate** (`build_fork.py --line fork_2 --all-public`, report `dist/gate-v12.json`). It passes:
- 798,660 bytes, SHA-256 `4569ca72a1b252ca849e031ebccbe165378e383431b29c188152ac7a21902dc5`, the size limit met;
- no security fault, identity finding or explanatory text;
- structural Jaccard 0.801 against `sasu_v8` (v8: 0.798).

**Team originality** (`team_check.py`) passes: at most 0.0124, no identical function, no shared prompt paragraph.

**Every offline check, on v8 and on v12 side by side** (the suite's 44 entries):
- **Identical except two.** Every check gives the same output for v12 as for v8, line for line, except
  `source_width` and `interview`.
- **v8's checks** at its freeze (`authority_r1_r2` 13/13, `review_v5_cases` 14/14, `review_v4_cases` 63/63,
  `d123_replay`, `finish` 13/13, `items` 5/5, `decline_tasks` 3/3 and the rest) all pass. `decline_other` gives 6,
  as v8.
- **The checks written for v9-v11** fail alike on both, because they test layers v12 does not carry. These are
  `purchase_validation` 1/7, `hearing_layer` 0/1, `approval_proof` 3/4 and `review_v10_cases` 12/25.
  `twin_pair`, `review_v9_cases` and `step_wordings` stop on a missing v9-v11 attribute. They are recorded, not gated,
  as the plan says.

**`checks/source_width.py` (new, plan section 2.4)** passes on v12, 10 of 10. v8 fails all 10.
- In several-item cases v8 asks one property per question (P-D).
- In the toy store's one-item case, too, v8 asks single questions. There A' reserves a lead for every free message
  and leaves no filler with three properties.
- v12 asks two properties per question until a pacing complaint, then the first one alone about the same item, then
  single questions. That is the source's rule.

**`checks/interview.py` changes role** (plan section 2.3). v12 scores 1/4 where v8 scored 4/4, as expected. After the
first pacing complaint v12 asks single questions, so with two to four messages it does not reach every item. Its pass
mark was P-D's premise and is no longer a gate.

**Recorded for comparison** (plan section 2.5). Both use the 13 known-point requests, which are one-item tasks, so only
C2 acts:

| Check | v12 | v8 |
|---|---|---|
| `lead_allocation.py`, agent's own arm (practice / qualifying) | **23/32, 23/32** | 19/32, 20/32 |
| `race_shopper.py`, without noise | 26/32 | 26/32 |
| `race_shopper.py`, race-49 calibration | 12.5/32 (39%) | 13.9/32 (44%) |
| `race_shopper.py`, race-50 calibration | 15.2/32 (48%) | 17.1/32 (54%) |

**Why the two readings differ.**
- **`lead_allocation`** counts points reached under the one-subject rule. There the source's lead order reaches more
  of them: it matches the v9-v11 I5 result.
- **`race_shopper`'s calibrations** reward a point placed first in a stacked question. A' places a distinct lead
  first in each message.
- **Neither instrument has several-item tasks.** A''s race record on one-item tasks was about 0 (plan C2).

These readings are not gates.

## The smoke on the bytes to freeze (plan section 3)

Both parts ran on the exact bytes, as the plan requires. The caps refused no call (`refused_by_limit` 0 in both
summaries), no episode erred or hung, and every replica episode sent 3 messages, within its task's limit.

| Measure | v12 (run64, run65) | v11 (run62, run63) | v8 (run53, run56) |
|---|---|---|---|
| Correct of 30 | **30** | 28 | 26 |
| Held-back revealed (`checks/held_back_reveals.py`) | **7/8** | 5/8 | 3/8 |
| Basket goals of 24 | **20** | 19 (+1 unjudged) | 16 |
| Baskets complete | 4/6 | 3/6 | 3/6 |
| Baskets declined | 0 | 0 | 1 |

**The plan's stop conditions.** None occurred:
- no error, refused call or message over a limit;
- the replica result is above the line's observed range floor (24/30);
- every basket goal v8 bought right, v12 bought right too, and nothing was declined.

**Held-back reveals.** v12 drew out two that v11 missed (`t-0040fbe66b` network, `t-4c419a2ae3` style). It missed
`t-0040fbe66b`'s maximum download speed, which v8 drew out.

**The four basket goals lost.** They are `needs_not_found` on the two baskets that hold `t-0040fbe66b`,
`t-108fbf1075`, `t-20fcb00ff0` and `t-6fd2a792df`, the same goals v11 and v8 lost.

> **Correction (December 12; [assessment](../../notes/review-fork2-v12-2026-12-12/assessment-kevin.md)).** The basket gain over v8 is basket 6 alone. Baskets 1-5 have the
> same 20 outcomes in v8, v11 and v12. Basket 6 has no known held-back requirement, and v8 declined it. The +4 is not
> evidence for C1 or C2.

**How this reading is used.** It is a safety check, not a ranking. The replica cannot rank builds (21 runs, chi²
p = 0.98), and one run's spread is about 2 tasks. Neither instrument has the race's several-item shape, where C1
acts. The result says that v12 broke nothing the instrument sees. It says nothing about the race gain, which the plan
puts at a few runs in 180.

## Frozen

The bytes are frozen as `agent_v12.py` ([record](agent_v12.json)):
- **Label:** "U13 (v12 plan: v8 with the source's question width and lead rules, C1-C2)".
- **Build commit:** `004f7e576`. These are the bytes run64 and run65 measured.
- **Size:** 798,660 bytes.
- **SHA-256:** `4569ca72a1b252ca849e031ebccbe165378e383431b29c188152ac7a21902dc5`.
- **Gate report:** `dist/gate-v12.json`. The record's gates all pass, with the same accepted identifier collisions
  as earlier versions ("free").

**Next (plan section 6).**
1. Codex's and Wesley's reviews of the v8-to-v12 diff.
2. The operational checks before any submission:
   - the inference account's balance against a race cycle (about $6.5 expected, $10 at worst);
   - no local paid run on that account while a race runs.
3. Submission is the user's decision, in a window after the reviews. v12 is not submitted.

The budget has $0.6586 left.

## Status

**v12 is the submission candidate.** The user decided this on December 12 (translated): "Keep v12 as a submission
candidate and tell me the next update options that were put off." The reviews, the operational checks and the
submission decision of section 6 still come first.

## Originality and similarity against `sasu_v8` (AGENTS.md, fork rule 3), December 12

Run on the user's instruction (translated): "Run a similarity check of v12 against sasu v8."
- **Tool:** [`analysis/tools/source_similarity.py`](analysis/tools/source_similarity.py). Files are parsed as text;
  nothing is executed.
- **Output:** [`analysis/source_similarity.out`](analysis/source_similarity.out) and
  [`.json`](analysis/source_similarity.json).
- **Comparison:** the source (`winners/research/consistency-2026-12-09/sources/06b18422-…/agent.py`, `5f958d10…`,
  the same bytes as `control/agent_v8.py`) against v0, v8, v11 and v12.

**The binding checks.**

| Check | Result for v12 |
|---|---|
| 1. The source is public first | `sasu_v8`'s `code_available_at` is 2026-12-10 01:31:23 UTC, before any submission of v12 |
| 2. No unpublished code or prompts | `team_check.py`: at most 0.0124, no identical function, no shared prompt paragraph |
| 3. Substantive reachable change | See below: 171 functions changed in logic or added, all reachable from `agent_main`; none added or changed that never runs |
| 4. Static anti-cheating | The build gate: no security fault, identity finding or team identity |

**Substantive reachable change, function by function.** Against the source's 1,043 functions, v12 has 1,142:

| Class | Count |
|---|---|
| Unchanged | 968 |
| Renamed or literals only (do not count) | 3 |
| Changed logic | 69 |
| Added | 102 |
| Removed | 3 |

- **Reachability** is a name-based over-approximation from `agent_main`, module-level code and class bases. 1,105 of
  v12's functions are reachable.
- **Every changed or added function is reachable.** An earlier pass reported nine as never reached. Each was traced
  to a real call, such as `part._state(self)`, `self.read_tools()` or `_resolved(...)`, reached through the class
  bases the first pass left out. The tool was fixed.
- **Unreachable functions: 3.**
  - `Interview.ask_group` and `Interview.groups_for` are unreachable in the source too.
  - `CartFit.unheld_kinds` is the source's own function, left unused since fork_2's P-C (`d2447ed6f`, December 10).
    P-C rewrote `missing_items`, its only caller. It is present in v0 to v12, and ORO accepted v0 and v8 with it.
  - Fork rule 2 says a removal must not leave unreachable code. Deleting these four lines is a housekeeping item for
    the next build. It is not a reason to rebuild v12.

**Measured and recorded (not binding).**

| Against `sasu_v8` | v0 (accepted) | v8 (accepted) | v11 | **v12** |
|---|---|---|---|---|
| Structural Jaccard, whole file | 0.890 | 0.798 | 0.756 | **0.801** |
| Structural Jaccard, reachable code only | 0.908 | 0.825 | 0.782 | **0.827** |
| Source contained in the fork | 0.966 | 0.944 | 0.936 | 0.945 |
| Fork contained in the source | 0.919 | 0.838 | 0.797 | 0.840 |
| Identical normalized functions | 976 | 951 | 943 | 953 |
| Prompt word-shingle Jaccard | 0.946 | 0.930 | 0.899 | 0.930 |
| Long prompt strings shared verbatim | 52 of 55 | 51 of 57 | 51 of 61 | 51 of 57 |

**Notes on the measurements.**
- **Against all 358 compared agents** (the build gate's `--all-public`), the nearest are the source (0.801),
  its public ancestor `sasu_v1` (0.779) and `claims-suite160-race46` (0.740). Every other public agent is at 0.18 or
  below.
- **Method.** The build gate counts identical functions as pairs (981); this tool counts distinct normalized functions
  (953). The whole-file Jaccard is the same in both (0.8008).

> **Addition (December 12; [assessment](../../notes/review-fork2-v12-2026-12-12/assessment-kevin.md)).** **Binding check 3's execution trace.** v12's changed lines run in every
> smoke episode. The short-list branch of `settle` ran on 88 of 90 replica messages (run64) and 17 of 18 basket messages
> (run65). Name-based reachability alone is not the trace the rule asks for.

**Reading.**
- **The binding checks pass.**
- **The calibration.** v12 sits between the team's two accepted forks of the same source: v0 at 0.890 and v8 at
  0.798. Other miners' accepted cross-miner forks measured 0.886-0.962
  (`notes/fork-similarity-calibration/`).
- **The limit.** ORO does not publish its detector, so passing these checks does not guarantee acceptance.
- **Next.** The team acceptances of v0 and v8 were missing from the calibration table and are added now.

