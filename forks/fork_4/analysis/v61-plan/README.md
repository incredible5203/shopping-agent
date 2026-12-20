# fork_4 · Evidence for the v61 decision

December 20, 2026 · [Decision and risk review](../../update-plan-agent-v61-2026-12-20.md) · [Executable study](replay.md) · [Integrity and comparisons](out/verified.json)

## Scope and reproducibility

Start from [v60](../../agent_v60.py) at `7cd795081af257b0d9861eaa6b7761d6963fe92b`, SHA-256 `004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8`. The [build](../v60-build/README.md) and [second local check](../../dist/gate-v60.json) precede this study. All trials use temporary copies. No change was made to the working agent or its distribution after freezing. The original source, distribution and archive have identical bytes. Keep the existing submission hold.

[Identities](out/variants.json) cover the control and 19 alternatives. E changes only `Loom.recovery_spent` and adds 318 bytes. It has 899,269 bytes and 730 usable bytes left before the exclusive cap. SHA-256 `2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673`. The [team comparison](out/origin-E.json) checked 181 entries with 165 distinct hashes, with no unexplained match. The [public comparison](out/scan-E.json) passed against 491 peers. Neither comparison predicts server acceptance.

The [reproduction](replay.md) uses the frozen v60 build reader and earlier pinned store harness. Older labels inside a test refer to fixture definitions. The loader selects the copy by its measured digest. Tool log digests cover tool names and arguments in order. Separate fields record contacts, replies, events, errors, terminal actions, grades and simulated costs. The 72 reserved trials save every observation as well. Case groups overlap. The sums below measure work on this replay, with no estimate of real race frequency, live model cost or leaderboard position.

## Selected comparison

| Panel | Records | Different records | Calls saved | Modeled spend saved |
| --- | ---: | ---: | ---: | ---: |
| [Nine reader and loop modes](out/matrix-E.json) | 207 | 0 | 0 | 0 |
| [Store, transport and budget changes](out/stress-E.json) | 178 | 11 | 20 | 0.041624 |
| [Faults](out/faults-E.json) | 24 | 3 | 6 | 0.013996 |
| [Reader prompts](out/reading-E.json) | 40 | 0 | 0 | 0 |
| [Contacts and interleaving](out/interleaved-E.json) | 43 | 4 | 12 | 0.023912 |
| [Reply and delivery controls](out/permission-E.json) | 180 | 0 | 0 | 0 |
| [Permission procedures](out/duty-E.json) | 144 | 0 | 0 | 0 |
| [Second quotes](out/repriced-E.json) | 16 | 0 | 0 | 0 |
| [Step and contact limits](out/limits-E.json) | 48 | 12 | 24 | 0.049078 |
| [Consent scope](out/state-E.json) | 56 | 16 | 16 | 0.032572 |
| [New answers and loop quality](out/unseen-E.json) | 96 | 42 | 68 | 0.148805 |
| [Indirect replies](out/indirect-E.json) | 36 | 0 | 0 | 0 |
| [Order of event delivery](out/news-E.json) | 36 | 20 | 44 | 0.088628 |
| [Additional checks on selected hash](out/reserved-E.json) | 72 | 16 | 30 | 0.062184 |
| **Paired records** | **1,176** | **124** | **220** | **0.460799** |

Calls fall from 20,312 to 20,092. Of the 124 changed records, 116 terminate with a decline and eight are already unfinished on v60. All 124 score zero on both copies. None changes a tool payload, terminal response, message, step, error, grade or overrun. Where finalization traces differ, the only differing field is simulated time. Of the 42 changed [new answer controls](out/unseen-v60.json), 22 shed one trailing LOOP call, 14 shed two and six shed three. Every retained model call has the same step and type. One existing faulty-reader run, R59-03, still sends two invalid messages. There is no new error.

On the [72 reserved controls](out/reserved-v60.json), the number of cases invoking a second work pass falls from 38 to 22. In two cases the skipped pass previously made zero calls. The other fourteen save 30 calls in total, from 1,194 to 1,164. Twenty runs still attempt an order and 18 end with an order. The additional refusal and message-boundary probes are reported separately in the [decision](../../update-plan-agent-v61-2026-12-20.md). Each inspected case becomes a development example.

## Historical and negative controls

- The [retained suite](out/retained-E.json) checks 180 programs, including 146 behavior groups with 18,328 observations and 34 inherited comparisons. The 11 additional audits and timing programs remain mandatory on both files at implementation. [Integrated](out/integrated-E.json) and [direct](out/history-E.json) histories reproduce 703 and 578 runs, with unchanged prefix, results, steps, contacts and action digests. The v60 [receipt replay](../v60-build/out/receipts-source.json) remains bounded at the first changed request. The study does not invent the missing nine suffixes.
- [Fee](out/fee58-E.json), [supported-wording](out/supported58-E.json), [roles](out/roles58-E.json) and [markets](out/market58-E.json) retain 504, 504, 20 and 36 cases. The last covers single, accepted and rejected grouped calls, changed order, one to three lines, approval and cancellation. The verifier checks the full previous output under the selected digest. A preserved defect remains a defect.
- [Early termination EF](out/unseen-EF.json) drops six existing final responses. [Last-contact veto W](out/repriced-W.json) drops eight valid second orders. [Unrestricted termination L](out/boundary-L.json) fires on ten additional unsafe or unproved states. [Procedure repair RSVQ](out/scope-RSVQ.json) acts on five of nine inapplicable instructions even after narrowing. [Broad negation B](out/indirect-B.json) suppresses six normal purchases. These failed alternatives remain in the evidence.
- [Effective intake](out/intake.json) and [edit ordering](out/edits.json) are method probes with controlled reader results. [Instrumented causes](out/causes-v60.json) and the [selected comparison](out/causes-E.json) use full simulated episodes. [A repeated decline](out/appeal-v60.json) is a test-only intervention. It can obtain a final response while ignoring genuinely new information. The [80 step and contact probes](out/axes-E.json) and [12 context controls](out/caps-E.json) sit outside the table. E preserves their terminal, tool, question and error fields and saves nine calls on five budget cases. K fixes a missing brief field on the regular template but gives the wrong budget on nine of twelve context controls. No paid calls, external submissions or market actions were performed.
