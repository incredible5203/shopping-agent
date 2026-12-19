# v34 offline comparison on frozen fork_4 v33

[Decision and dependencies](../../update-plan-agent-v34-2026-12-19.md) · [Baseline](../../agent_v33.json) · [Exact edits](trials.json) · [Replay](replay.md) · [Verified manifest](out/verified.json)

The frozen source, distribution and archive at `9664beb403a54d5897ce8f5b18b60aff5e3f5794` all have SHA-256 `bb8755ebbc554e2e62f0c48e377e67da2c4bbc7be5d9da720470f08e1e6a6a3a`. The planning copies are never installed. Only QI is selected at 898,637 bytes and SHA-256 `a24724bcd7ef687d05240435938098128dc3e8c3022d6b56b049f6e3763e6143`. The selected changes require the same customer-facing and transport tests on any future physical build.

## How to inspect a result

* The first two Bash blocks in [replay.md](replay.md) reconstruct the edits in memory and verify the checked-in evidence from the repository root at this revision. Later blocks regenerate measurements with the local fixtures, history and peer inventory. The auditor checks candidate identities, row digests, assertion boundaries, rejected arms, state traces and preservation. Each output is hashed in [verified.json](out/verified.json) except the manifest itself.
* [The v33 study](../v33-plan/out/verified.json) supplies 115 retained family references. [The physical build](../v33-build/out/verified.json) supplies nine prior planning panels under `planned-` and seven then-independent panels under `novel-`. The frozen control must match its recorded digest before comparing a screened input. In the 48 screens and eight `custom-` files the full v33 rows are under `base.rows`. Apply an arm's `changes` by row key and compare `before`, the resulting digest, order arguments, text, completion and costs where observed. A preserved successful store verdict and a supported valid outcome are checked independently.
* [DI rows](out/trial-rows.json) and [QI rows](out/chosen-rows.json) each cover 131 families and 16,598 paired observations. Unchanged families carry the control digest. Each has a separate set of 34 retained jobs and 25 controls, as well as a peer scan. The eight new panels are outside the 131. Each trial uses the same fixed input and grading as its control. Case counts overlap. A changed row need not be a new success.
* [Witnesses](out/witness.json) capture attempted function calls and state before and after each call for 20 combinations per arm. Replay checks all 128 output rows per arm against [the original cross](out/custom-cross.json). A local veto can leave `submit_purchase` in the attempted action list without advancing the step or issuing payment. Read it alongside the order outcome and physical transmission count.

## Selected and rejected changes

| Arm | Observed result |
| --- | --- |
| M | Merge duplicate normalization without granting additional authority. No change in the screened product controls. |
| D and DI | A direct-only response check misses grouped offsets and accepts flagless details. [One supported purchase is lost](out/custom-spoof.json). Exclude both. |
| Q | Require explicit fresh detail evidence, consecutive steps and an explained physical count. Preserve both older guarded branches. No new persistent state. |
| I | Recognize whole secondary holds about a pending request, review or explicit instruction to postpone placing or submitting the order. The existing final-duty and confirmation exclusions remain. |
| QI | [58 changed rows](out/chosen-rows.json), 54 fewer wrong orders, zero new wrong orders or lost valid purchases in the measured inputs. [The combined cross](out/custom-cross.json) leaves four contradictions. |
| U, J, X, L, G, E, T | [Duplicate acceptance](out/planned-marked.json), [missing refreshes](out/follow-switch.json), [short IDs](out/planned-brief.json) and [source authority](out/planned-inverted.json) each have adverse counterexamples. |
| A, W, H, Z | [First-reply assertions](out/diagnose-contracts.json), [negated language](out/custom-notices.json) or [completion](out/test-new-end.json) blocks broader changes. |
| F, C, K | [Valid reservations](out/custom-billing.json), [preservation-only retries](../v33-plan/out/retries.json) and [unsafe exits](out/diagnose-fresh-settlement.json) require a separate payment decision. |
| Y, B, N, P, R, MR | [Ownership](out/extra-owners.json), [order-question suffix](out/planned-two.json) and [unseen prices](out/planned-known.json) introduce wrong orders. Standalone R fails at 900,036 bytes. The paired approval runs were repeated using MR, which preserves the R rule and fits the size bound. Both results are retained. |

## Additional panels created after the v33 freeze

| Test | Rows | Wrong v33 → QI | Valid retained | First relevant distinction |
| --- | ---: | ---: | ---: | --- |
| [Transport](out/custom-authority.json) | 88 | 42 → 40 | 16 | Only explicit clean direct and grouped responses change |
| [Unreliable details](out/custom-spoof.json) | 72 | 10 → 10 | 36 | Unchanged truth with a contrary reported value, including missing replay marker |
| [Repeated facts](out/custom-echo.json) | 72 | 22 → 12 | 26 | Exact and normalized copies versus mixed, blank or null values |
| [Joint cases](out/custom-cross.json) | 128 | 28 → 4 | 32 | Q alone leaves 22 and I alone leaves eight |
| [Spend and steps](out/custom-budget.json) | 48 | 24 → 0 | 24 | All complete, no extra requests |
| [Order question](out/custom-notices.json) | 160 | 80 → 56 | 80 | Secondary value, field order, scoped wording and final duties |
| [Initial contact](out/custom-initial.json) | 160 | 30 → 21 | 30 | 120 graded and 40 preference-first, 130 completed |
| [Discontinuation](out/custom-billing.json) | 129 | 20 → 20 | 87 | Same retries and endings under QI |

The original transport fixture tried to rewind the mock server's step and hit its action-consistency assertion before the shopping decision. The type test uses an equal-valued noninteger step. Old envelopes are tested separately. The initial-contact mock requires the chosen main answer to appear in the model prompt. A reversed `value` field can violate that assumption because the agent chooses `reply` first. The two-order first-contact probe uses `answer` and `reply`. The secondary `value` case remains covered on order questions. These are fixture limits. No failed assertion counts as a successful order.

The retained 36 holds add 138 simulated calls. The 22 changed product rows save 22. In the separate 857 new observations, the two message panels add 126 calls and the product and crossed panels save 20. No live model or paid request was made. Timing and gate outputs are in [the selected controls](out/chosen-audit-timing.json), [static checks](out/chosen-check-static.json) and [peer report](out/chosen-scan.json). All inspected inputs are development data. Keep fresh cases for the future physical artifact.
