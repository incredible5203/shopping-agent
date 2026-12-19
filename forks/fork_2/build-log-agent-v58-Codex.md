# fork_2 v58 implementation

December 19, 2026 in Berlin · [Approved scope](update-plan-agent-v58-Codex-2026-12-19.md) · [Verification](analysis/v58-build/README.md) · [Audit](analysis/v58-build/audit-Codex.json)

U59 installs the approved BCT program. Its 899,974 bytes have SHA-256 `115d264989bd3038d3aefc7e86f1906845b4e0a841b5066637c5dcf62f1986b8`. It adds 77 bytes with 25 left under the exclusive 900,000-byte limit. Reversing the application order gives the same bytes. Only three existing method bodies changed. The 1,279 definitions and their signatures remain intact.

* [Request.read_budget](agent.py#L2532) excludes a complete request to prepare the cart or basket from the numerical clause list when no process is scheduled. Every remaining condition must be recognized. This cannot supply a grant.
* [Interview.note_reply](agent.py#L8816) retains an active price condition when the customer's complete answer introduces the payment instruction with “I approve this order.” The existing authority, topic, revision and event checks remain in force.
* [Runtime.opening_block](agent.py#L2314) applies the existing time qualifiers to “I will arrange my own payment” and its contraction. The first request still has to match the goods and every following clause. [Runtime.act](agent.py#L2319) and [purchase_hold](agent.py#L14026) keep separate responsibility for edits and payment.

The [seven prior stores](analysis/v58-plan/README.md) improved from 1,389 to 1,434 correct decisions in 1,660, retaining all 619 valid purchases. The 225 interleaved histories improved from 107 to 176, retaining all 101 valid purchases. The 672 dialogue histories improved from 480 to 504, retaining 216 valid orders. They still include 132 payments outside authority, 24 prohibited edits and 24 missed purchases. No approval to upload follows from a passing local build.

Independent checks improved from 142 to 226 correct in 300 aquarium histories, from 76 to 88 in 120 prepared price paths and from 42 to 44 in 48 scheduled approvals. Valid purchases remained at 106, 48 and 16 respectively. The [full record](analysis/v58-build/README.md) distinguishes preserved purchases from newly correct restrictions, traces the internal comparison adjustment and reports the remaining errors.

All measurements are offline. There was no spending, live qualification, main-stage run or submission. The rejected scope expansion and the separate capacity experiment stayed out of this build.
