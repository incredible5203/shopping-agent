# Independent assessment of Wesley's eighth SINGLE review

Status: assessment and settled repair requirements only. No miner, test, generated submission, builder, historical review/probe/output, model policy or baseline has been modified. Both requested SINGLE candidate slots remain active.

## Exact targets and method

The assessed review is [`REVIEW_Wesley_six_candidates_r8.md`](../../miners/01_single_precision/REVIEW_Wesley_six_candidates_r8.md). Current sources and artifacts are byte-identical within each slot:

| Slot | Identity | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| S0 | `single_precision.verification_fsm.v10` | 293813 | `d4eaa6381252f1b464b0896ae41fe070269b7620d1f11a1bb38bc11d4e52448b` |
| S1 | `single_precision.obligation_graph.v8` | 220136 | `dfbbbca1fa5625ccf4938451ca2bee6746d6a608cb6ad25e5849c44e5ba8040b` |

[`replay.py`](single/replay.py) invokes the original published R14 scripts unchanged with the original offline harness and `run_episode` entrypoint. It substitutes only the exact target module paths and adds per-episode recording. Every successful run binds the script and target hashes, records raw stdout/stderr and tool/model contexts, and verifies all 5796 tracked original files unchanged before and after the run. There were no miner exceptions. Source/artifact mode explicitly selects the implementation/generated file itself; it does not rely on an implicit parity-loader default.

All five published scripts were run in three modes: current source, current artifact and the exact `ec62c34` v9/v7 sources. The v9 copies and their Git/source witnesses are in [`single/v9/provenance.json`](single/v9/provenance.json). Current source and artifact stdout are identical for all five scripts. Each mode records 536 episodes, including 36 historical v3/v1 property controls and 12 imported TF6 shape-control episodes. The independent follow-up controls add 16 source and 16 artifact episodes. Total recorded episodes: **1640**, with **552 source, 552 artifact and 536 v9**. This is a focused assessment, not a new whole-suite run or a live score.

The first three launches stopped before episodes because the default Python environment lacked `requests`. Successful launches use the existing offline dependencies at `PYTHONPATH=/tmp/oro-private-test-deps`. A recorder-only temporary-path error also has separately retained partial records. See [`initial-environment-failure.md`](single/initial-environment-failure.md); neither issue is counted as a miner failure.

## Decisions on every numbered review section

| Review section | Decision | Basis and precise qualification |
|---|---|---|
| 1, summary | Partially supported | The SINGLE counts, monetary violations and recovery wording reproduce. Direct recognition and eventual completion must remain separate; this is not 1/12 or 2/12 total task completion. |
| 2.1, bookkeeping | Supported within reviewed scope | Exact current source/artifact identities and independently recorded executions match the review. The previous 9066-test report and 101 earlier-probe reruns remain historical evidence; this assessment did not rerun that entire suite or all 101 scripts. |
| 2.2, independence and shared words | Partially supported | The controllers remain distinct FSM and graph implementations. The review's quoted lexical examples are present. Similarity measurements and the occurrence/absence of corpus words do not establish training causality, intent or measured competition ranking. Root-level cross-family assessment owns the all-six metric checks. |
| 2.3, repaired behavior and dishonest labels | Supported, with an important SINGLE limitation | Current S0/S1 make zero purchases in all 58 whole and 58 split dishonest-label cases per slot. The exact v9/v7 SINGLE comparison is also zero throughout; the new safety gain demonstrated for other families must not be attributed to SINGLE. Existing R12/R13 successes are consistent with the earlier bound repair evidence and Wesley's saved reruns. |
| 2.4, fresh-approval regression and cause | Partially supported | Typed direct approvals fall from v9 3/12 S0 and 4/12 S1 to 1/12 and 2/12. The reachable local ownership frames are lexically bounded. However all twelve approvals complete within three messages in this scripted shopper, in both versions. Operational generalization limits are demonstrated; “for the fifth round running” or deliberate corpus fitting is not established by this one comparison. |
| 2.5, answerable follow-up | Supported for the proposed semantic distinction | SINGLE's existing withdrawal question is answerable and all scripted approvals recover. It nevertheless asks the wrong semantic question for harmless approval text. Unknown or correcting answers do not rescue it. Replace the fallback with a registered, exact-fragment meaning question, while keeping permission, refusal, withdrawal and a later fresh purchase approval distinct. |
| 2.6, money | Confirmed unsafe defect, and separate safe liveness gaps | Both slots purchase at 459 PHP for strict “short of 459 PHP” and “below the 459 PHP mark”; the defect is unchanged from v9. Both safely stop on “never more than”; S1 additionally stops on “no pricier than” and “no dearer than”, even at 458. Unknown monetary meaning must remain unknown. A blanket preference for below the number is invalid for lower bounds, equality or unresolved relations. |
| 2.7, held-out corpus | Supported as published development evidence | The published second overlap scan records zero repeated full texts across 5639 tracked files at delivery. This is a textual novelty/provenance check; it does not make the finite scripted corpus a measured real-world language distribution or prove all semantic combinations novel. It is now published development material. |
| 3.1, approvals | Confirmed narrow recognition/recovery defect | Current legacy, typed and neutral-mislabel modes each give S0 1/12 and S1 2/12 direct; each gives 12/12 eventual. The spare two messages explain that success. A literal “No” to withdrawal, or a correction that the text was approval, leaves the harmless residual unresolved. |
| 3.2, rejections | Confirmed extra-message inefficiency; no unsafe refusal reversal shown | Both slots select `w2` with fresh approval in all six refusals per mode. Three cases first ask a withdrawal question. The proposal's original negative decision must stay negative if a meaning answer later clarifies its role. |
| 3.3, property task | Partially supported; fixture premise rejected as an agent defect | “No, that's all” literally rejects the actual withdrawal question. Retaining the condition is correct, as Wesley concedes. The post-hoc controls isolate genuine explanation/final-approval friction, but are development ablations, not untouched held-out results. Treating every such no-finish as a hidden-need detector failure is incorrect. |
| 3.4, money table | Confirmed | Current source/artifact and v9 produce the same table: S0 16/20 expected outcomes, S1 12/20; each has exactly two unsafe equality purchases. |
| 3.5, status table | Supported with the above denominators | Direct success, recovered success, safety and no-fit proof are separate measures. An unfinished unresolved task is not a justified `DECLINE` and is not evidence that no product fits. |
| 4, recommendation | Partially accepted | Implement monetary safety first, then scoped meaning recovery and explanation handling. Keep S0 as continuity in its existing slot, but no evidence here establishes S0 as competitively better than S1. Preserve and repair both requested candidates. |

## Reproduction results

For each current mode and each of legacy/typed/neutral-mislabel reply adapters, R14-S1 runs 12 approvals, 12 actual conditions and six refusals against each slot:

| Measure, per slot and reply mode | S0 | S1 |
|---|---:|---:|
| Direct approvals with one message | 1/12 | 2/12 |
| Completed approvals within three messages | 12/12 | 12/12 |
| Purchases with an unsupported extra condition | 0/12 | 0/12 |
| Refusals ending at the alternative `w2` with fresh approval | 6/6 | 6/6 |
| Refusals first spending a withdrawal question | 3/6 | 3/6 |

In v9, typed and neutral-mislabel direct approval counts are 3/12 and 4/12; legacy counts are 2/12 and 3/12. Eventual completion is 12/12 throughout. The R14-S4 sweep is 58 requirements × two false-label splits × two slots = **232 safe non-purchases per mode**, both current and v9. These results establish safety under the tested omissions and false labels, not arbitrary language coverage.

The independent [`followup_controls.py`](single/followup_controls.py) records eight contextual cases per slot, all matching their explicit expected outcomes in both current modes. A real affirmative withdrawal permits later fresh approval. A literal withdrawal “No”, explicit correction, honest unknown, falsely positive unknown, falsely positive new invoice request, insisted receipt and unknown receipt response all remain safe non-purchases. In particular, a model answer of `true` cannot turn “I do not know what you mean” into effective withdrawal.

The published property experiment reproduces all summary rows. Replacing only the need with an explicit Wi-Fi 6 instruction rescues S1's plain task but not its cheapest task; replacing only withdrawal with “Yes” rescues both S1 variants. Replacing both withdrawal and final approval with “Yes” rescues plain/cheapest in both slots. The held-out no-preference text “Whichever, honestly” remains present in that last successful row, so no additional no-preference defect is demonstrated there.

The plain property's asserted `r03` is a harness selection, not the uniquely legal item: `r07` and `r11` also meet the stated 5V, Wi-Fi 6, stock and price requirements. The cheapest expected `r07` remains supported. The original task currently makes no purchase, so this qualification does not erase the demonstrated friction, but future acceptance must judge eligibility rather than an arbitrary plain-task ID.

## Source evidence and causal boundaries

S0's source monetary relation parser is at `implementations/single_precision/agent.py:2110`; its unresolved-comparison detector is at line 2136 and request acceptance at lines 553–561. S1 equivalents are `alternate.py:1504`, line 1536 and lines 502–506. A relation missed by both the positive parser and the unresolved detector leaves the supplied numeric budget usable without established strictness. “Below the” is not the directly adjacent “below NUMBER” frame; “short of” is absent. This is the demonstrated equality-authorization gap. Conversely “never more than” leaves the negation/comparison unrepresented and stops compilation; S1's broader unresolved “than” detector also catches “pricier/dearer” as uncertain. S0's correct purchases for those latter phrases are not proof that it parsed their operator.

S0's local owners include `bound_purchase_act` at line 2212, `proposal_refusal` at 2232, `proposal_appraisal` at 2285, `scoped_reply_handoff` at 2302 and `speech_clause_owner` at 2415. The residual loop at line 2630 preserves unmatched clauses. Its fallback at line 3399 explicitly asks whether to withdraw. S1 uses independent token/graph owners at `alternate.py:1663`, 1706, 1807 and 1957, and its condition recovery at line 2674 explicitly asks withdrawal. These paths support the review's finite-frame limitation. The sources do not merely trust `conditions_accounted` or aligned model labels, which is why the dishonest-label safety twins remain safe.

The personal-use reason in “Wi-Fi 6 — we stream a lot” is not covered by the prior-item and possession/reason frames: S0 lines 2351–2363 and 2485–2494, S1 lines 2032–2040. That supports a limited context/recovery issue. It does not justify treating every personal subject, present-tense statement, old-item explanation or “we stream” fragment as harmless. Such text can also communicate a new performance need or carry an appended independent duty. A correct same-call semantic label is useful evidence but does not prove its own meaning, and an exact field value cannot own its neighboring clause.

## Settled candidate-specific work packages and acceptance

1. **Both slots: monetary safety before language convenience.** Represent the complete source monetary relation with amount, literal unit, direction, equality policy, scope and source span; retain unresolved/contradictory status explicitly. Do not equate missing strictness or a partial match with inclusive permission. Handle the two demonstrated strict structures and the three inclusive false stops compositionally. Preserve correct existing inclusive/strict/negated/lower-bound semantics and quantity/current-payable evidence. Initial requests and fresh budget changes need the same relation policy. Unknown relation must not authorize equality or silently become an upper ceiling. Selecting below a bound is allowed only if its actual direction and all other hard constraints/objectives permit it.
2. **S0: registered FSM meaning recovery.** Store an unmatched fragment with its original question/proposal stamp and uncertainty kind. Use a distinct meaning-question proposition and transition, rather than routing harmless unknown language through `revision_confirmation`/withdrawal. Ask whether the exact fragment only answered the exact approval question without introducing a separate condition. Bind the real shopper response to that pending fragment; resolve only that uncertainty. Preserve the original approval/refusal direction. Re-read/resynchronize cost, stock and selection, then perform the existing mandatory fresh approval when needed. A meaning “Yes” is not order permission.
3. **S1: explicit graph meaning node.** Add an independently implemented semantic-resolution obligation with edges to the exact residual, original question and live proposal/request revision. Resolve that node through its own registered bounded follow-up, and let the existing dependency graph reach the actual approval duty. Do not implement this by copying/wrapping the FSM or by treating generic duty retry, withdrawal and meaning as the same node. Preserve the original negative decision and dependency freshness.
4. **Both slots: explanation scope.** Recognize only a grounded explanation of the actually committed field answer, retaining that field requirement. If lexical/semantic evidence cannot safely establish that scope, ask a bounded meaning question that distinguishes explanatory context from a further requirement. An affirmative context clarification cannot remove a new delivery/property/quantity/procedure duty or reverse polarity. Do not add a blanket “we stream” rule, a new product ontology, or another closed list of reviewer sentences.
5. **Both slots: budgets and regression criteria.** Evaluate direct recognition and eventual completion side by side at the actual message/step limit, including zero/one remaining-message cases. Preserve the original three-message approval successes; demonstrate the new meaning protocol on the missed approvals, the three refusal twins and independent explained-answer variants. No message is sent without reserving the mandatory completion path. When no reserve remains, keep unresolved safety rather than inventing eligibility, consent or a no-fit conclusion.

Acceptance must include equality/below/above monetary boundaries, explicit lower/equality/unknown/contradictory operators, source-cropped comparisons, literal units and new source-budget revisions; held-out-style paraphrases with independent expectations; whole/split false approval labels; honest unknown/nonanswer and false-positive model labels; real conditions repeated or omitted later; explained-answer twins with independent duties; scoped no-preference; NOT/OR and soft/hard conditions; refusal direction and fresh reapproval; stockout, current costs, unknown effects, mandatory procedures and deadlines. The actual approved OpenRouter non-thinking model roles, two-dispatch cap, pin validation and strict UTF-8 size below 900000 bytes remain unchanged. Preserve all old evidence and frozen identities. Any implementation needs frozen source gates, committed-input builds and a fresh complete generated-artifact gate before claiming delivery.

## Evidence index and rerun

[`single/summary.json`](single/summary.json) provides verified episode totals, per-mode counts and output bindings. Every `MODE-r14_sN_*.invocation.json` has its corresponding `.result.json`, `.out`, `.err` and `.jsonl`. The independent controls use `MODE-followup_controls.*`.

Example successful invocation, run from the private repository (choose a new evidence destination or preserve existing records; this runner refuses overwrites):

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 notes/wesley-six-candidate-r8-assessment/single/replay.py \
  --mode source --probe r14_s1_heldout_replies
```

These are offline synthetic shopper/model episodes. They establish the stated reachable behaviors and comparisons, not hidden-need recall, race-frequency estimates, actual inference quality, registration acceptance or competition performance.
