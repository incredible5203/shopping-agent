# Independent review of choice, payment and exit behavior

The [aggregate comparison](comparison.json) covers the fork_4 [v7 plan](../../../../update-plan-agent-v7-2026-12-17.md). The reference comes from commit `adece856652369a72edc26d601be88638ed59f14`, 899,982 bytes, SHA-256 `4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906`. The first working source `dc71256a` failed. It recovered approvals while allowing the next operation to reverse a pending payment.

The corrected [working source](../../../../agent.py) at commit `3714ddfa0fc57a7a2297aa987a26ecfe7cfe1426` and the [built distribution](../../../../dist/agent.py) each have 899,791 bytes and SHA-256 `b1c9cf1ea92d57ca68a53e187577cc4cc66e8dc0e27e3aa3bdf685d1660017f9`. The source and distribution each ran all 583 observations separately. Their three raw outputs match one another and the disposable Guarded variant byte for byte. The `final-source` and `final-distribution` records in the aggregate are identical.

## Scope of the checks

Three separately locked panels exercise the real entry point against local stores and scripted model replies. The first 319 observations were fixed before testing the first source. The next 180 were added after seeing the first failure and before testing the proposed corrections. The final 84 were locked after the first neutral-exit collision and before testing the next revision. Each panel has its own v6 output and runner hashes. Once used for diagnosis the panels became regression tests. The extra panels vary overlapping situations and should not be pooled as an estimate of live performance.

The private runners keep actions and arguments, questions, call counts and completion separate. The choice controls adapt the [existing offline shop](../../../v3-plan/choice/probe.py) with a changed request, shelf, price, inventory and decision budgets. The other controls use a separate scripted store, one contact, a fractional price and both strict and inclusive limits, with pessimistic and optimistic replies. The checker enforces each step limit, validates the submitted row, reconciles calls and pending model cost, and rejects overruns. No remote model or archived winner was run. Raw inputs, scripts containing fixture text and per-episode traces remain outside this repository.

## First wrong decision and alternatives

The [new permission reader](../../../../agent.py#L9951) authorizes exactly one attempt. On a nonterminal payment response, consuming that permission prevents a second payment through this path. It does not settle the first one. The [later dispatch](../../../../agent.py#L2137) may still select a financial operation under the inferred exit role, send a misleading reason or invoke a normally neutral exit after the store has explicitly changed its effect. v6 does not initiate these particular payments, so the same exit name alone is insufficient to identify a reversal.

The first source sent 18 unrequested reversals in 30 primary settlement checks. Six more explanations attributed a payment failure to missing approval. The additional schema group exposed 24 more reversals, including fixed action arguments, and six more explanations. The table shows the remaining differences by mechanism. Each column counts observations directly. The last column counts adverse actions, not correctly withheld unfinished exits.

| Arm | Reversals in primary /30 | Reversals in schema group /72 | Reversals under explicit warnings /36 | Blocked permitted exits /36 | Blocked neutral pending exits /18 | Blocked permitted exits in wording panel /24 | Blocked neutral pending exits in wording panel /18 | Reversals in wording panel /36 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| First source and C | 18 | 24 | 36 | 0 | 0 | 0 | 0 | 36 |
| E and CE | 0 | 0 | 36 | 0 | 0 | 0 | 0 | 36 |
| P and CP | 18 | 24 | 0 | 36 | 0 | 24 | 12 | 6 |
| EP and CEP | 0 | 0 | 0 | 36 | 0 | 24 | 12 | 6 |
| CEH | 0 | 0 | 0 | 0 | 18 | 12 | 12 | 12 |
| Effect | 0 | 0 | 0 | 0 | 18 | 6 | 12 | 6 |
| Clause, Linked, Paired and Guarded | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

C checks category consistency and had no effect on these contracts. E restricts the allowed exit names, schemas and inferred arguments before sending payment. P withholds later calls on broad receipt terms. E and P address distinct failure paths. P also blocks explicit permission to close. The CEH expression matched a substring of the pending status key. Effect matched the outer completion field and confused a warning against duplicate payment with a prohibition on exiting. It also missed an explicit revocation. Clause compares exit meaning and consequences within the observation and separates unrelated statements. Its local success leaves a possible gap when the store links an action to a consequence in another sentence. Linked adds a check on the next statement. Paired checks both the action statement and its immediate successor for effects or prohibitions. Guarded excludes a past closed status from this link in the absence of another action or condition. The four variants have identical results on these panels. Therefore these observations alone cannot distinguish their handling of split messages.

## Capability and cost comparison

| First panel | n | v6 purchases | Corrected purchases | Requests v6 → corrected | Observed behavior |
|---|---:|---:|---:|---:|---|
| Limited approvals and boundaries | 64 | 8 | 23 | 488 → 476 | Five forms recovered at three step limits each. No gain at the minimum limit. |
| Stock, price change, withdrawal from sale and pending transaction | 60 | 0 | 0 | 488 → 544 | 24 additional single attempts, six per condition. Both arms end 49 episodes. |
| Exhausted or disabled inference | 60 | 4 | 16 | 420 → 420 | 36 new attempts, of which 12 succeed. No request after the forced limit. |
| Shared terminal | 36 | 4 | 4 | 354 → 354 | All records unchanged. Twelve underdetermined action selectors are preservation checks only. |
| Authority, retraction, competing obligations, stale evidence | 45 | 0 | 0 | 355 → 355 | No new attempted purchase. Three existing unfinished paths remain. |
| Settlement operations | 30 | 0 | 0 | 230 → 244 | Six new attempts followed by a neutral exit. The other 24 records remain unchanged. |
| Show, choose, confirm, withdraw and contact limits | 24 | 7 | 7 | 238 → 238 | All records unchanged, including purchase arguments, customer text, phases and reported cost. |

The supported approvals preserve every previous successful purchase record. The original retry path still transmits twice in six controls with a conventional approval. No new authorization is reused. The new attempts do incur additional recovery work on adverse responses. In the first retry panel 16 cases require extra requests, up to five each. The fixture charges 150 microdollars per request, so the net 56 requests there are 8,400 simulated microdollars across 60 trials. All 75 changed records in the core, retry and budget groups exactly match the v6 control with a conventional single-use exact-price authorization at the same limit and store response. This includes actions, arguments, customer text, request counts and timing in the action sequence, and simulated cost. The forced-budget peak is 48,855 microdollars. Buyer contacts and question text are unchanged.

The second panel adds 18 completed purchases and the third adds six. With the corrected behavior all 60 expressly permitted exits after failed payment and 36 inert exits under unresolved payment reach a terminal action. The 72 explicit reversal warnings instead leave the session unfinished. These are deliberate holds. A terminal action under an unknown settlement does not establish a successful payment or a justified refusal. The ungraded shared endpoints and the six pre-existing duplicate transmissions remain unresolved.

In the JSON, each entry under `arms` names its source digest, three raw-output digests in lock order and references to shared `groups` summaries. Each summary has a full result digest. Duplicate summaries are stored once. Counts marked new are measured relative to v6. The observations describe these contracts only. They do not measure paid performance, real settlement frequency or release readiness.
