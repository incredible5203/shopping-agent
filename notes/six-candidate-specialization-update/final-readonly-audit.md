# Final read-only review of the six specialization sources

Control: `d90ceede6513bab0a37c72b6f77636b3f3343eef` (accepted C-common).
Review scope: the six frozen implementation diffs, their immediate native
eligibility, reserve, source-recovery and dispatch paths, and the recorded native
target/adverse comparisons. No source, test, helper, generated submission or
historical record was changed by this review. No live or paid call was made.
The MULTI implementer also performed this review; the MULTI portion is a final
self-check, not an independent replication of that family's measurements.

## Decision

No new blocking finding was identified in the reviewed specialization diffs.
The six policies retain different decision structures and optional priorities;
the changes do not replace them with one general scheduler. This is a bounded
source review, not proof of arbitrary natural-language completeness or live
competitive superiority.

| Candidate | Preserved niche and concrete review result |
| --- | --- |
| S0, verification FSM | `single_precision/agent.py:1676` skips semantic listing interpretation only when the existing `check(..., membership=False)` proves failure for every requested item. The unchanged Boolean/hard/stock checker at line 1656 remains authoritative. Raw string inequality does not create a new exclusion certificate, and no false membership memo is written. |
| S1, obligation graph | `single_precision/alternate.py:3147` chooses a live eligibility bottleneck instead of incidental optional discovery. Its preview at line 3116 is advisory; native eligibility at line 1055 still governs selection. The new asking/consumption boundary at line 993 admits only unitless, nonnumeric scalar string/Boolean equality or inequality, excluding numeric conversion and reference certificates. Source-hinted optional refinement retains priority in `plan`. |
| M0, ordered constraint table | `multi_optimizer/agent.py:3684` gates competitive proof priority on an actual multi-coordinate lexicographic objective. Pending source debt and actual unresolved hints retain priority. The change orders existing acquisition and basket proof; it does not relax possible-dominator, objective, payable, stock or consent checks. Viable observed rivals remain evidence for optional discovery after proof. |
| M1, joint heap frontier | `multi_optimizer/alternate.py:1396` propagates only forced live support domains through native partial-basket checks. Unknown support remains support. Line 1385 scopes caches to one frontier invocation and combines propagation work with heap work under the original limit. Atomic relation reuse at line 1261 includes actual offer stamps and request epoch; fresh scoped answers win. No additive quote or voucher bound is introduced. |
| X0, adaptive dialogue/work queue | `mixed_adaptive/agent.py:3993` ranks observed questions using current nonfailed exact-SKU domains and relation/hint impact. It replaces only unasked optional property work; required, semantic, money and retry work retain their bindings. Uniform properties remain candidates. Scoped question construction at line 5097 and the unchanged guard at line 5668 still enforce actual schema, process, message and finish reserves. |
| X1, transaction reducer | `mixed_adaptive/alternate.py:1268` ranks at most four proposed alternatives on isolated, native safety-checked previews. Required progress comes from actual bound duties, cart/quote/consent/freshness state, not model priority or `optional:false`. Unproved exploration is rechecked as optional. Runtime source recovery retains precedence; line 2637 rechecks the selected action against live state immediately before its single environment dispatch. The unchanged safety gate at line 1116 still validates actual scope, payable bounds, stock, optimum and fresh consent. |

All implementation paths in the table are relative to `implementations/`.

## Boundaries and adverse evidence

- M0 has a disclosed scarce-budget loss when a genuinely unhinted hidden need
  is discovered by C-common before the trial finishes ordered proof. Ample-budget
  discovery and source-hinted controls survive. An explicit objective certificate
  is not evidence that no hidden need exists.
- X0 has disclosed scarce-message adverse twins in which a varying distractor
  outranks a uniform hidden requirement. Uniformity does not prove irrelevance;
  the field remains eligible for later questions when resources permit.
- S1's bottleneck preview estimates eligibility effect without proving global
  question utility, membership or payable improvement. Its final native gates
  remain necessary. No global optimum of question selection is claimed.
- M1 avoids the rejected wide-domain propagation policy, which could spend the
  whole bound before a cheap native heap optimum. Forced-domain preprocessing
  can still add work on small cases. Its work metric counts heap pops, arc pops
  and pair probes, not every Python operation; native timing evidence remains
  relevant.
- X1 requires the model to propose a useful safe alternative. With no valid menu
  it retains legacy `next`; it does not invent an action. Its preview ranking is
  a fixed transaction-progress policy, not a separately measured live planner.
- Existing broad/common and focused native gates provide stronger regression
  evidence than this inspection alone. No additional full suite was rerun for
  this read-only audit. The coordinator reported the final source gate as
  1,586 passed with stable bound inputs; artifact build/full-suite acceptance
  remains the coordinator's separate delivery gate.

## Frozen source identities

| Source | UTF-8 bytes | SHA-256 |
| --- | ---: | --- |
| `single_precision/agent.py` | 326311 | `b2f7bc3b6e6ef881e88ac466a0709546ee28133bdfae7a8d55b959dbef58cba9` |
| `single_precision/alternate.py` | 256235 | `12292353c70194d518d1e6a947eb0a605c9f1a86a139a927cd1de906abf2a752` |
| `multi_optimizer/agent.py` | 307255 | `bc4b48e76d0ff8594ccd4b991c66447d09cd70f359228d4abe9ab96c6dc9f5ef` |
| `multi_optimizer/alternate.py` | 223347 | `d5ac06aa35241ce71079be2f76dd04e4ac0377664511372b2ffd1613a6445901` |
| `mixed_adaptive/agent.py` | 492876 | `f2f0f87b71572bf82a57c2384cccd4abb94e86734d764693cbfcfe99f6ec4d1a` |
| `mixed_adaptive/alternate.py` | 221933 | `e3f304c27be70258bd4216fe1dc1fe3fafa841f5b8070f03af2eb9bf1835f963` |

An AST comparison against the control found only these native method changes
or additions (no methods removed):

- S0: `VerificationFSM.interpret_listing`.
- S1: `PrecisionProofs.plan`, `predicate`, `atomic_value_applicable`,
  `decisive_question`, `proof_outcomes`.
- M0: `OptimizerEpisode.clarify_hints`, `run`, `ordered_proof_priority`.
- M1: `FrontierLedger._expand`, `frontier`, `relation`, `support_domains`.
- X0: `LivePlan.schedule_observed_question`, module `run_episode`.
- X1: `TransactionWorkflow.choose_action`, `progress`, module `run_episode`.

Thus all other native functions and methods, including model-policy methods,
retain their control AST. Constants and protocol text were reviewed in the
textual diff as well; X1's bounded alternative menu is an additive same-call
protocol change. Every reviewed implementation remains below 900,000 bytes;
generated submission size must still be checked after committed-input builds.
