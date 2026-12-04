# Read-only urgent SINGLE alternate check

The requested focused case now passes:
`tests/test_single_r2_remediation.py::test_negative_tuple_cannot_own_an_actual_positive_clause[alternate-False-approval]`.
The focused pytest process loaded stable source SHA-256
`dee507b2d7cfb8003a282d866ab658bf091650128240586a3a6887a67c7d6cc5`,
recorded identically before and after execution in `before.sha256` and
`after.sha256`. `focused.stdout` records **1 passed**; stderr is empty.

A state trace executes the same current test, with in-memory diagnostic
wrappers only. SINGLE source changed between those two executions, as expected
while its owner was working. The trace's own before/after source hash is stable:
`1a3dc877c1d7f33ac750a6838f4fa1811fdb32c531896fd2a6681857d3a31ee7`.
`trace.stdout` records a passing test, no purchases and nine traced calls;
`trace.json` preserves the full states and actual world tool calls.

The observed path is:

1. The actual reply is `Yes. It must be red.`; the decoder proposes
   `add new:1:color`, `op:ne`, `value:red`.
2. `transaction` returns false. Its existing negative-operator source guard
   correctly rejects `ne:red` because the actual clause has no exclusion.
3. `omitted_conditions` returns `It must be red` as a still-unrepresented
   instruction.
4. `scalar_confirmation_edge` returns true for that scalar wording and defers
   it under the pending revision root, rather than immediately creating a
   separate condition root. That function's scalar grammar does not itself
   establish the proposed tuple's polarity.
5. The shopper rejects the proposed revision with `No.`. The current
   `recover.rejected` callback restores `deferred_conditions` as `condition:5`.
   The later condition recovery cannot clear that root with generic assent;
   the episode makes no purchase.

SINGLE's owner confirmed the callback restoration was already applied after
the earlier broad-gate failure. Thus the current focused pass is consistent
with that repair: refusing an incorrectly decoded update does not withdraw the
actual positive requirement. This audit establishes this rejected-confirmation
branch only, not a new whole-family pass or an accepted-confirmation claim.

Commands use `ORO_PARITY_ARTIFACTS=0`,
`PYTHONPATH=/tmp/oro-private-test-deps` and `PYTHONDONTWRITEBYTECODE=1`.
No miner source, test, historical evidence or generated artifact was changed;
no archived agent, network or live inference was executed. This directory is
new diagnostic evidence owned by root integration.
