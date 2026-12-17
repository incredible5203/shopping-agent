# fork_3: fork of XING v2

**Retired on December 17, 2026 by user decision.** All builds, evaluations and submissions have stopped. The former v8 recovery designation is withdrawn. All versions, experiments and ledgers below are historical. Preserve their bytes for comparison. The new line is [fork_4, Hero](../fork_4/README.md).

| | |
|---|---|
| Forked miner | `XING` version 2, agent version `06b1adc2-b034-7c57-8000-8e1f4caa8b0e` (agent `648f4069-f1e7-4ae9-8924-a8c045892028`, miner hotkey `5EsaB2mhnUeY8LYUrKVH8SDAJXZevZXdXDhRuCn9B8nE5fXC`) |
| Source bytes | 954,481 bytes, SHA-256 `85dc68342e607b389f90685a5d3fa10a155f230eadfd0094b2455f639269ca4e`. No comments; 213 docstrings of one truncated line each |
| Release observation | <ul><li>Submitted 2026-12-10 17:06:51 UTC.</li><li>Raced 49, 71 and 42 passes of 180 in races 51-53, and won race 53.</li><li>`released_at` and `code_available_at` are 2026-12-14 01:18:06 UTC, the moment race 53 completed.</li><li>Downloaded 2026-12-14 03:29:21 UTC through the public artifact API, by Wesley's session.</li></ul> |
| Unmodified original | [`winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py`](../../winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py), kept byte-for-byte and unexecuted, with its [metadata](../../winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/metadata.json). Its public ancestors A v1 to v4, Ken v9 and v10, and Lecoo v9 are kept beside it |
| Working source | [v8 checkout repair](agent.py) built from the [paid v8 build](build-log-agent-v8.md) using [build.py](analysis/v8-repair/build.py). The [repair record](build-log-agent-v8-repair.md) documents the continuing hold. |
| Former submission candidate | [v8 checkout recovery](candidates/v8-recovery/agent.py) · [historical record](candidates/v8-recovery/record.json) · 899,686 bytes. Withdrawn on December 17. |
| Frozen v14 experiment | [Snapshot](candidates/v14/agent.py) · [Record](candidates/v14/record.json) · [Build log](build-log-agent-v14.md) · [Plan](update-plan-agent-v14-2026-12-17.md). Local retention on December 17, 2026 from `ff8ba0b0e`, 899,149 bytes. Release on hold. The working repair and designated submission candidate remain unchanged. |
| V14 verification | [Public review](analysis/v14-build/independent/README.md) rose from 113 to 224 of 227. [Independent interfaces](analysis/v14-build/out/interfaces.json) matched v13 at 298 and 413 of 720. [Audit](analysis/v14-build/audit/README.md) found no isolated graded exposure. [Available historical checks](analysis/v14-build/out/partial.json) matched 44 of 48. |
| Latest review | [V13 root causes](analysis/v13-review/README.md) · [Paired bounds](analysis/v13-review/analysis.json). Public tests exposed missed and unauthorized purchases, filtered-search declines and empty checkout attempts after an interrupted experimental swap. |
| V13 experiment | [v13 checkout](build-log-agent-v13.md) · [Rebuild](analysis/v13-build/README.md) · [Evidence](analysis/v13-build/out/summary.json). Isolated, 892,769 bytes. All 441 ordinary and 40 measured checkout successes retained. Seven wrong search declines became stops. Release on hold. |
| V13 verification | [Public review](analysis/v13-build/independent/README.md) · [Legacy disagreements](analysis/v13-build/independent/legacy.md) · [D20](analysis/v13-build/audit/summary.json) · [D43](analysis/v13-build/out/interfaces.json). Five historical readers stopped early. Neither proposed veto had an isolated graded exposure. Both independent accuracy floors failed. |
| V12 reference | [v12 checkout](build-log-agent-v12.md) · [Rebuild](analysis/v12-build/README.md) · [Evidence](analysis/v12-build/out/summary.json). Isolated, 898,616 bytes. All 441 ordinary and 40 measured checkout successes retained. Hold. |
| V12 review | [V12 root causes](analysis/v12-review/README.md) · [Measured bounds](analysis/v12-review/analysis.json). Public replays exposed wrong-field approval, a held-item contradiction, 14 declines with unrequested options and a missed cheaper basket under a strict cap. The retry mismatch at 10 was caused by spent approval. |
| V13 plan | [Purchase decisions and recovery](update-plan-agent-v13-2026-12-16.md) · [Independent objections and safeguards](update-plan-agent-v13-2026-12-16.md#3-independent-challenge-and-integration-controls) · [Paired stage trials](analysis/v13-build/out/paired.json). |
| V12 verification | [Independent public cases](analysis/v12-build/independent/README.md) rose from 33/42 to 42/42. The [legacy review](analysis/v12-build/independent/legacy.md) records two exact-action disagreements and unwanted ancillary options. Four property contrasts remain open. [D43](analysis/v12-build/out/interfaces.json) matched v11 on every pair and missed both floors. |
| V12 plan | [Verified orders and lawful endings](update-plan-agent-v12-2026-12-16.md) · [Stage comparisons](analysis/v12-build/out/paired.json) · [Rollback evidence](analysis/v12-build/out/alternatives.json) · [Shared-code inventory](analysis/v12-build/out/inventory.json). |
| V11 experiment | [v11 checkout](build-log-agent-v11.md) · [Rebuild](analysis/v11-build/README.md) · [Shared-code inventory](analysis/v11-build/out/inventory.json). Isolated, 895,383 bytes. All 441 ordinary and 40 checkout successes retained. D43 remains below both floors. Hold. |
| V11 review | [V11 root causes and public counterexamples](analysis/v11-review/README.md) · [Independent stage comparisons](analysis/v11-review/interfaces.json). The consent edit converted 28 wrong orders to wrong declines on search. New public checks found unsafe purchases and missed valid orders after the [original 70 checks](analysis/v11-build/independent/README.md) passed. |
| V11 plan | [Checkout and completion](update-plan-agent-v11-2026-12-16.md) · [Preservation tests](analysis/v11-plan/controls.md) · [Recomputed baseline](analysis/v11-plan/baseline.json). |
| V10 experiment | [v10 checkout](build-log-agent-v10.md) · [Regression analysis](analysis/v10-review/README.md) · [Repair design](analysis/v10-review/solution.md). Receipt handling lost 24 valid search orders against v9. |
| Prior experiment | [v9 checkout](build-log-agent-v9.md) · [Independent findings](analysis/v9-review/README.md) · [V10 plan](update-plan-agent-v10-2026-12-16.md) · [Registered checks](analysis/v10-plan/README.md) |
| Former paths | none |

**Status and history through December 16, 2026**
- **v0** is frozen as [`agent_v0.py`](agent_v0.py) ([record](agent_v0.json), [build log](build-log-agent-v0.md)) and
  races in race 54 as `me` on `ridge`/`hot1`.
  - Wesley's [v0 review](../../notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-v0-review.md) found that its plan call
    to the light model returns no plan on long requests
    ([assessment](../../notes/xing-v2-vs-fork2-wesley-2026-12-14/assessment-kevin.md)).
- **v1** (the review's L1-L3; `f161da7f…`, built in `09308008b`) is built and judged, not frozen
  ([build log](build-log-agent-v1.md)).
  - Its plans came back, but on the dearest long basket the heavy plan left too little for the loop: two empty-cart
    declines, and 28 goals of 49 on four and five goals, against v0's 33.
- **v2** (v0 with L2 and L3; `03120746…`, built in `d1eb55918`) is built and judged, not frozen
  ([build log](build-log-agent-v2.md)).
  - The light model's plan at effort "low" works: 12 of 12 returned a plan in 12-17 seconds. Four goals reached 19 of
    24, against v0's 16.
  - The light decline review returned nothing on both baskets that reached it (the plan's defect again), and both
    were declined with an empty cart. Four and five goals came to 32 of 49, against v0's 33.
  - Cell B fell 4 against v0, 3 of them `unjudged` orders.
- **v3** (v2 with the light decline review at effort "low"; `58bf45d2…`, built in `9b48e488a`) is built and its
  offline gates pass ([build log](build-log-agent-v3.md)).
  - The replay of every logged light decline review at "low" answered 45 of 45
    ([v3-prep](analysis/v3-prep/README.md)). The user approved the one 20.27-second basket call as an exception.
  - Judges 3 and 4 (December 15, $3.72): every plan call and decline review answered. But the dearest long basket was
    again declined with an empty cart when its money ran out. Four and five goals came to 30 of 49, against v0's 33.
    Not proposed for freezing.
- **v4** (v3 with A1, A2 and B of the [v4 plan](update-plan-agent-v4-2026-12-15.md); `cc58443e…`, 898,325 bytes,
  built in `6e4c3b738` by Anthony's builder session; first build `ab189881a` corrected) passes its offline gates and fixtures; its paid judges J3 + J4
  and JC are registered and not run ([build log](build-log-agent-v4.md)). The C arm (`0ccd55bf…`,
  `analysis/v4-build/agent_v4c.py`) enters only through JC. J3 + J4 passed every binding bar (108 of 153 against v3's 107); JC kept C out. **Frozen as [`agent_v4.py`](agent_v4.py)** on the user's decision; race 55 preparation under way, not submitted.
- **v5** (v4 with B′, A1′ and A2′ for the v4 reviews' confirmed defects; `e0358796…`, 890,562 bytes) is **frozen as [`agent_v5.py`](agent_v5.py)** and **submitted** (`me` v2, qualifying 0.85, [eliminated in race 55](analysis/race55/results-race55.md) with raw score 0.2389) ([build log](build-log-agent-v5.md), [ledger](../../notes/submissions/fork3-v5-ridge-hot1-2026-12-15/README.md)).
- **[Race 55 readout](analysis/race55/readout-race55-v5.md).** v5 passed 43/180, against 45 for
  `sasu_v8` and 42 for `train`. R4, R9 and R12 found zero stops or prohibited orders. R13a had no
  opportunity. V5 passed 0/28 inferred long tasks, declined 14 and passed 4 of 14 runs with a refused
  checkout. R14 found one plausible exclusion miss. No race stop rule fired.
- **v5's reviews** (December 15): Kevin's and Wesley's reviews found five purchase defects, none rejected ([assessment](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v5-reviews.md)). The largest is new in v5: the receipt check refuses a correct several-line cart write when a later line's count is below the first (1,542 of 40,814 store-taken race additions, as first written; corrected: of the 40,805 store-taken additions, 40,814 with the 9 failures). [Cause analysis](analysis/v6-prep/root-causes-v5-defects.md).
- **v6** (v5 with C0, C1, C2 and C3 of the v6 plan; `a08512e5…`, 896,882 bytes) is **frozen as [`agent_v6.py`](agent_v6.py)** ([build log](build-log-agent-v6.md)); never staged. The v7 correction supersedes this build. Offline: playback identical on v5's and v4's 153 recordings; all 40,805 store-taken race additions taken (v5 refused 1,542); C3's label bar waived by the user (2 of 52 synonym pairs). Paid ($8.49): JC3 keeps C out; J5 108 of 153 (v5 107); CE1 B2 and B3 pass.
- **v7** was [frozen](agent_v7.json) on December 16 from the tested [scope B source](agent_v7.py).
  [Scope C failed S2 and S3](build-log-agent-v7.md#scope-c-decision). B met J5 (106/153) and KL (12/22).
  [One failed KL3 order](build-log-agent-v7.md#kl-and-a-known-overpurchase) bought two sweaters for one
  request and exceeded that item's budget by 1,743 cents. The [duplicate purchase verification](analysis/v7-duplicate-check/README.md)
  reproduced the failure on the frozen file. Hold the upload. No staging or submission.
- **[v8 build](build-log-agent-v8.md) · Hold after KL.** The [checkout changes](update-plan-agent-v8-2026-12-16.md)
  passed 133 offline cases and retained 441 replay passes. The old duplicate ended in a safe
  decline. [Paid KL](build-log-agent-v8.md#paid-kl-results-and-decision) matched all 53 quantities
  but finished 11/22 against a minimum of 12. Two model attempts were refused by the harness
  budget. Cost was $0.785624. J5 and CE did not start. No v8 freeze or upload.
- **[v8 checkout repair](build-log-agent-v8-repair.md) · Hold continues.** The working
  candidate passed 30 review cases, 26 new controls and all 133 original checkout cases.
  Archived KL playback still yields 11/22. No additional inference, freeze or submission.
- **[Residual checkout failures](analysis/v8-residuals/README.md).** The 36 refusal
  trials include eight sold-item orders, six over-budget orders and nine missing
  endings. Paired playback separates what the agent saw from the replica's stock label.
- **[v8 checkout recovery](build-log-agent-v8-recovery.md) · Submission candidate. Release on hold.**
  The [implementation](analysis/v8-recovery/README.md) passed 202 controlled cases per route
  and preserved 441 ordinary replay passes. Two prior checkout-event successes became declines,
  32 event histories became unscored and both protected comparisons lost eight passes.
  The working source and distribution remain on the repair. See the [plan](update-plan-agent-v8-recovery-2026-12-16.md)
  and [review](analysis/v8-recovery-plan/README.md).
- **[Checkout recovery root causes](analysis/v8-recovery-rca/README.md).**
  Separate missing prices from receipt conflicts. The replay study identifies 28 extra
  and four changed requests. Independent controls isolate the protected regression to
  the classification of shared ending tools. The release hold continues.
- **[v10 checkout development build](build-log-agent-v10.md) · Hold.** Preserved the submission candidate
  and working repair. The [isolated builder](analysis/v10-build/README.md) adds checkout authority,
  scoped limits, price reconciliation and message-bound approval. The [independent public review](analysis/v10-build/d30/checkout.md)
  passed after corrections. The [independent interface comparison](analysis/v10-build/interfaces/interfaces.json)
  and the [D20 audit](analysis/v10-build/audit.md) leave selection blocked.
- **[v9 checkout development build](build-log-agent-v9.md) · Hold.** Built at `bbd682493`
  under the [v9 plan](update-plan-agent-v9-2026-12-16.md). Recovered the 925-cent
  order and kept the 441 ordinary passes. D43 lost three and five correct
  outcomes against recovery. The [build procedure](analysis/v9-build/README.md)
  leaves the working source, distribution and submission candidate intact.
- **Earlier drafts.** The v8 plan supersedes the [checkout proposal](update-plan-duplicate-purchase-2026-12-16.md).
  The [interview draft](update-plan-agent-v7-draft-2026-12-15.md), originally written for v7 and
  deferred to v8, remains a separate study with no version assigned. See
  [section 7](update-plan-agent-v8-2026-12-16.md#7-disposition-of-the-interview-draft).
- **Plan of v6:** [update-plan-agent-v6-2026-12-15.md](update-plan-agent-v6-2026-12-15.md): C1 (the receipt check on the agent's own model of a write, read by value), C2 (approval from the shopper's answer), C3 (exclusions accepted only when nothing is shared), O1 (C on more seeds, optional). Reviewed by Kevin and Wesley ([assessment](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v6-plan-reviews.md)) and revised: C0 (one final check before any purchase) added, and C1-C3, the race check, the judges and the order of work corrected. Approved by the user on December 15 with J5, CE1 and O1.
- **Plan of v5:** [update-plan-agent-v5-2026-12-15.md](update-plan-agent-v5-2026-12-15.md), completed after Kevin's and Wesley's reviews of v4 ([assessment](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v4-reviews.md)): B′, A1′ and A2′ for the reviews' confirmed defects; R4 and C (JC2) each through its judge. For the user's approval.
- **v0's race 54:** eliminated with a race score of 0.1775, against XING v2's 0.2286 (public status API). Its
  registered readout comes next.

## Selection

- **The selector.** Wesley's Claude session, on the user's instruction of December 14: find what XING v2 does
  better than our miner, and how to fork it. The analysis is
  [the study of XING v2](../../notes/xing-v2-vs-fork2-wesley-2026-12-14/analysis.md).
- **The user's decision** (December 14, about 06:20 UTC, translated): "XING v2 becomes the third fork." The other
  decisions of that time are in [the fork plan](../../notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-plan.md),
  section 1:
  - the cost ceiling "as recommended";
  - whether fork_2 v18 races is the user's decision;
  - the hotkey is decided after the build (ridge/hot1 is foreseen).
- **Why XING v2** (study, sections 3-4).
  - In race 53 it took 42 passes against our source's 34 and fork_2 v17's 25.
  - It is the same family as our line (Ken v8's `Cairn`, with nine stacked internal versions).
  - Its lead over the source is in the worlds with a budget of two messages.
  - Over three races it declines 97 times, against the source's 138 and our line's 159.

## Strengths and weaknesses, and what v0 does with each (fork rule 2)

| | From the study | v0 |
|---|---|---|
| Strength | Its race level: 0.7, 12.6 and 8.6 runs over the anchor in races 51-53 | **Kept.** v0 changes nothing of its search, interview, cart judgment or ending but what F1 and F3 name |
| Strength | Fewer declines; five code paths that order in place of a decline | Kept |
| Strength | The cart judge sees 15 other listings, cheapest first, unscreened | Kept |
| Weakness | **Cost.** The validator stopped 25 of its 180 episodes in race 53 for a spent run key. It has five money limits ($0.05 to $0.082) and checks no call's cost before the call | **F1:** one ceiling for an episode, $0.0489, checked before every model call, with a rule for what the question plan may take |
| Weakness | Key refusals: the buyer engine folds every 402 into a spent key; the interviewer reads "can only afford" as a spent key | **F1, rule 6:** read as the validator reads them |
| Weakness | `stated_switch` turns the interview off on one wording of the request ("The X of the Y is Z.") | **F3:** removed |
| Weakness | The hinted property asked alone at a budget of three | Not in v0. F2 is tested first (plan, section 8.2) |
| Weakness | Large baskets end with a median of 33.5 steps unused, and pass no more often than the source's | Not addressed in v0 |
| Weakness | No schema unions; one pick rule and one budget for the whole order | Not in v0 (F4, each needs its own evidence) |
| Housekeeping | 954,481 bytes, above the team's 900,000; 26 units no code reaches; 213 docstrings | **F0:** removed |

**What v0 must not contain** (plan, section 4). It contains none of the following, and nothing of fork_2's code
or prompts (team check, build log):
- fork_2's record reading and proofs by code (classes P and E);
- the planner rule H4 and the spelling rule S1;
- the rule for a refused cart write;
- fork_2's shorter check prompt.

## Versions

| Version | Completed | Build | Bytes | SHA-256 | Gates and judges | Paid evaluations | Submissions | Status |
|---|---|---|---|---|---|---|---|---|
| [v0](agent_v0.py) ([record](agent_v0.json)) | 2026-12-14 | `950028c8d` (source bytes from `599b9c70a`) | 894,830 | `45b23a83a874f0d857e669942f9a92734bf5cb456f11dd6dad8e5ac3aeb737b5` | <ul><li>[Gate](dist/gate-v0.json): pass against 386 files (size, security, identity, no explanatory text); the 0.98 ceiling on unpublished files only, worst 0.080 / 0.381</li><li>Measured against the source: structural Jaccard 0.937, prompt Jaccard 0.987</li><li>Team code: none beyond public inheritance</li><li>32 substantive reachable changes, none unreached</li><li>Judge 2 on M0's logs: pass</li><li>35 of 35 fixtures</li></ul> | <ul><li>Judges 3 and 4 (December 14, $3.58, [build log](build-log-agent-v0.md)): one-item 97 of 120 against XING v2's 95; baskets of two and three goals level; four and five goals 33 of 49 against 37; one episode $0.0001 above the ceiling</li></ul> | **Submitted and eligible** on `ridge`/`hot1` as `me` version 1 (`06b1fd44-3a9a-706c-8000-6b115b672865`, December 14, 11:34 UTC): `ELIGIBLE`, qualifying score 0.8833, 53 of 60; in race 54 ([ledger](../../notes/submissions/fork3-v0-ridge-hot1-2026-12-14/README.md)) | submitted |
| [v4](agent_v4.py) ([record](agent_v4.json)) | 2026-12-15 | `6e4c3b738` (the record names `346764665`, the HEAD when it was frozen, which holds the same source bytes) | 898,325 | `cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed` | <ul><li>[Gate](dist/gate-v4.json): pass against all public agents (size, security, identity, no explanatory text)</li><li>38 substantive reachable changes, none unreached; structural Jaccard 0.925 against XING v2</li><li>Team code: none beyond public inheritance</li><li>v3's 42 checks and v4's 24 fixtures pass</li><li>Frozen as v4 by the user's decision (numbers 1-3 unused; AGENTS.md, Roles)</li></ul> | <ul><li>J3 + J4 (December 15, [build log](build-log-agent-v4.md)): 108 of 153 (one-item 94, complete baskets 14) against v3's 107; every binding bar passes</li><li>JC: the C arm stays out (heard +3 of the 4 required; passes 64 against 68)</li><li>$7.5619 for the wave</li></ul> | race 55 preparation: readout [registered](analysis/race55/preregistration-race55-v4.md); hotkey checks in [the ledger](../../notes/submissions/fork3-v4-ridge-hot1-2026-12-15/README.md) | frozen, not submitted |
| [v5](agent_v5.py) ([record](agent_v5.json)) | 2026-12-15 | `841ffd633` (the record names `cae16e060`, the HEAD when it was frozen, with the same source bytes) | 890,562 | `e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5` | <ul><li>[Gate](dist/gate-v5.json): pass against all public agents</li><li>46 substantive reachable changes, none unreached</li><li>Team code: none beyond public inheritance</li><li>v3's 42 fixtures; the v4 reviews' probes and wordings 69 of 69 (68 of 69 on the purchased map: [corrections](build-log-agent-v5.md#corrections-after-the-v5-reviews-december-15-2026-about-1345-utc)); catalogue false accepts 0 of 755 (v4 162); playback identical on v4's 153 recordings</li></ul> | <ul><li>J3 + J4 (December 15, [build log](build-log-agent-v5.md)): 107 of 153 against v4's 108; every binding bar passes</li><li>JC2: C stays out (race-weighted heard +3.2 of the 4 required; passes z +0.64)</li><li>R4 replay: out (35% agreement)</li><li>$7.68 for the wave, $0.50 for the replay</li></ul> | **Submitted and eligible** on `ridge`/`hot1` as `me` version 2 (`06b21289-8008-77b2-8000-49da91954453`, December 15, 11:46 UTC): `ELIGIBLE`, qualifying score 0.85, 51 of 60; in race 55 ([ledger](../../notes/submissions/fork3-v5-ridge-hot1-2026-12-15/README.md)) | submitted |
| [v6](agent_v6.py) ([record](agent_v6.json)) | 2026-12-15 | `fda55bff7` (the record names `afafc4476`, the HEAD when it was frozen, with the same source bytes) | 896,882 | `a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913` | <ul><li>[Gate](dist/gate-v6.json): pass against all public agents</li><li>57 substantive reachable changes, none unreached</li><li>Team code: none beyond public inheritance</li><li>v3's 42; v4's 24 (one corrected); v5's 69 with purchased maps; playback identical on v5's and v4's 153 recordings; race check: 40,805 of 40,805 store-taken additions taken, no failure confirmed; C3's label bar waived (2 of 52)</li></ul> | <ul><li>JC3 (December 15): C stays out (seeds 4-7 heard −6.40; pooled −3.20 of the 8 required)</li><li>J5: 108 of 153 against v5's 107; every bar passes</li><li>CE1 (`checkout_events`): B2 and B3 pass</li><li>$8.49 for the waves</li></ul> | never staged, superseded by v7 | frozen |
| [v7](agent_v7.py) ([record](agent_v7.json)) | 2026-12-16 | `c9422c400` matches the paid scope B build `99f901c77` | 895,199 | `82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a` | [Gate](dist/gate-v7.json) passed. 58 substantive reachable changes, 0 unreached. 73/73 B fixtures and 459/459 recordings. | [J5 106/153 and KL 12/22](build-log-agent-v7.md#j5-and-the-fallback-decision) against 108 and 8. B cost $4.339024. Excluded C cost $7.671190 including two reservations. | Hold for duplicate order review. Race 55 checks complete. | frozen |
