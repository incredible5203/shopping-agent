# Fork 2 v26 offline checks

The [build log](../../build-log-agent-v26-Codex.md) explains the decisions and limitations. The [plan](../../update-plan-agent-v26-Codex-2026-12-17.md) defines the acceptance criteria. The working source is [agent.py](../../agent.py). The immutable control is [agent_v25.py](../../agent_v25.py).

Run from `private/oro`. The archive checks require both original local evaluation directories. These commands do not call a live shop or inference service. The standard build copies the working source to `dist/agent.py`. It does not create a versioned file.

```bash
set -eu
F=forks/fork_2
B=$F/analysis/v26-build
P=$F/analysis/v26-plan
G=$F/analysis/v25-build
H=$F/analysis/v24-build
V=$F/agent.py
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
T=$(mktemp -d)
sha256sum "$V" "$F/agent_v25.py"
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$T/build.json"
cmp "$F/dist/agent.py" "$V"
python3 -IB "$F/analysis/v23-build/team.py" "$V" > "$T/team.txt"
python3 -IB "$B/space-Codex.py" "$D24" > "$T/space.json"
python3 -IB "$B/reserve-Codex.py" "$D24" > "$T/reserve.json"
python3 -IB "$B/delta-Codex.py" "$V" "$T/behavior.diff" > "$T/delta.json"
```

Review `$T/behavior.diff` to see the behavior change separately from the space savings. [Space](space-Codex.json) and [reserve](reserve-Codex.json) verify reversible extractions on top of the [logging control](../v26-plan/matrix-Codex.py). [Delta](delta-Codex.json) checks the source, artifact and method-level differences after those extractions. The [build report](build-Codex.json) and [team comparison](team-Codex.txt) depend on the other sources available at the time.

## Historical and independent checks

```bash
python3 -IB "$H/verify.py" "$V" "$T/logs" --workers 4 > "$T/rev-checks.json"
python3 -IB "$G/duties.py" "$V" --records "$D24" --require > "$T/rev-duties.json"
python3 -IB "$G/local_tests.py" "$V" > "$T/rev-holds.json"
python3 -IB "$G/independent.py" "$V" > "$T/rev-ind.json"
python3 -IB "$G/transport.py" "$V" > "$T/transport.txt"
python3 -IB "$P/verification-Codex.py" "$V" "$T/rev" > "$T/verification.json"
cmp "$B/verification-Codex.json" "$T/verification.json"
cmp "$B/transport-Codex.txt" "$T/transport.txt"
```

[Verification](verification-Codex.json) compares the original expectations and all five historical diagnostic totals. It normalizes the source hash and machine-dependent resource measurements for the prior independent checks. [Transport](transport-Codex.txt) covers ordinary retries and an intervening operation on both endpoint shapes.

## Strict replay and controlled branches

```bash
python3 -IB "$B/arms-Codex.py" "$V" "$D24" "$D25" > "$T/arms.json"
python3 -IB "$B/replay-Codex.py" "$V" "$D24" "$D25" > "$T/replay.json"
for test in guards decisions variants refusal actions
do
    python3 -IB "$B/$test-Codex.py" "$V" "$D25" > "$T/$test.json"
done
```

- [Four-way comparison](arms-Codex.json) runs the frozen control, cleaned control, isolated read with the note suppressed, and integrated source. Every matching model request also needs the same prior shop actions, observations and cart. The first changed input stops the recorded run.
- [Replay](replay-Codex.json) records the first differing request, payload hashes, changed cache markers, estimated cost and terminal behavior under separate synthetic responses. The six old v24 differences are kept separate from v26 changes. Recorded requests use the matched clocks from the planning study.
- [Guard injections](guards-Codex.json) test the two pre-call states against early changes, changes during dispatch and malformed replies. Deliberately leaking the comparison into the catalog while canceling must fail both the state and advice checks.
- [Decisions](decisions-Codex.json) measure pre-call limits, retry behavior, context refresh and message ownership. The original invitation, product scope and independent counterexamples are compared directly with v25. An unchanged failure remains a failure.
- [Variants](variants-Codex.json) move the missing item, remap category and budget indexes, vary observed order, prices and supply, and introduce stale replies. The 12 seeds vary synthetic state on two known prefixes. They do not sample new shoppers.
- [Decline comparison](refusal-Codex.json) restores only the legacy recovery path in a disposable copy. It requires the very same supplemented request and scripted response in each pair.
- [Explicit actions](actions-Codex.json) use a fresh scripted open, add and later checkout, with a favorable scripted review if requested. Changes to consent, stock or price limits arrive after the edit. The negative cases stop at the checkout veto. They do not test how a subsequent model turn would resolve the cart.

A scripted model reply cannot establish a paid win. Only local observations and the recorded prefixes are real evidence about the previous runs. No archive or customer transcript is needed by the working agent.
