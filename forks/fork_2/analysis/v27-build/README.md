# Fork 2 v27 development checks

December 17, 2026 · [Build decisions and limitations](../../build-log-agent-v27-Codex.md) · [Original plan](../../update-plan-agent-v27-Codex-2026-12-17.md) · [Follow-up](../../update-plan-agent-v27-followup-Codex-2026-12-17.md) · [Frozen control](../../agent_v26.py)

Use CPython 3.12 from `private/oro`. Every simulated checkout stays in a local fixture. No inference credentials or remote calls are needed. The standard build command rewrites the distribution from the working source. It does not freeze a version. The scripts use the existing checks and their original assertions.

## Source and independent fixtures

```bash
set -eu
F=forks/fork_2
B=$F/analysis/v27-build
H=$F/analysis/v24-build
G=$F/analysis/v25-build
P=$F/analysis/v26-plan
V=$F/agent.py
T=$(mktemp -d)
D=$T/arms
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
git show a25f6be85:forks/fork_2/agent_v26.py | cmp - "$F/agent_v26.py"
python3 -IB "$B/source-Codex.py" "$D" > "$T/source.json"
cmp "$D/actual.py" "$V"
cmp "$T/source.json" "$B/source-Codex.json"
python3 -IB "$B/independent-Codex.py" "$D" > "$T/independent.json"
cmp "$T/independent.json" "$B/independent-Codex.json"
python3 -IB "$B/resources-Codex.py" "$V" > "$T/resources.json"
```

[Source manifest](source-Codex.json) pins every stage and lists each group of callers. [Independent shop tests](independent-Codex.json) retain the same 51 expected outcomes for all sources. Each `actual` array indexes the common trace list in case order. The decimal grid exercises the comparison helper separately. [CPU and traced allocations](resources-Codex.json) are machine-dependent. Compare the decisions and additional work rather than exact timings.

| Trial | Contents |
|---|---|
| `numbers`, `prior` | Numeric checks, followed by isolated comparison bindings and trace |
| `planned` | First implementation from the follow-up plan, including the direction error |
| `corrected` | Requires a property identifying a range or span. Still ambiguous about upper limits. |
| `lists` | Prior source with the reversible list extraction alone |
| `bounded`, `candidate` | Exclude phrases suggesting a ceiling, without and with list extraction. Both failed. |
| `evidence`, `actual` | Require one matching explicit coverage expression, without and with list extraction. Only `actual` is the working build. |

The `bounded` and `evidence` diagnostics exceed the file limit. They allow isolated behavioral comparison and must stay in the temporary directory.

## Build and regression gates

```bash
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$T/build.json"
cmp "$F/dist/agent.py" "$V"
python3 -IB "$F/analysis/v23-build/team.py" "$V" > "$T/team.txt"
python3 -IB "$H/verify.py" "$V" "$T/logs" --workers 4 > "$T/rev-checks.json"
python3 -IB "$G/duties.py" "$V" --records "$D24" --require > "$T/rev-duties.json"
python3 -IB "$G/local_tests.py" "$V" > "$T/rev-holds.json"
python3 -IB "$G/independent.py" "$V" > "$T/rev-ind.json"
python3 -IB "$G/transport.py" "$V" > "$T/transport.txt"
cmp "$F/analysis/v26-build/transport-Codex.txt" "$T/transport.txt"
python3 -IB "$P/verification-Codex.py" "$V" "$T/rev" > "$T/verification.json"
python3 -IB "$B/preservation-Codex.py" "$V" "$T/branches" "$D25" > "$T/preservation.json"
python3 -IB "$B/validation-Codex.py" "$V" "$D" "$D26" > "$T/validation.json"
for check in verification preservation validation
do
    cmp "$T/$check.json" "$B/$check-Codex.json"
done
```

The [standard build](build-Codex.json) and [team comparison](team-Codex.txt) depend on the comparison sources available locally. [Verification](verification-Codex.json) retains the five historical diagnostic totals. [Preservation](preservation-Codex.json) checks original admission, customer restrictions, purchase and refusal cases, then runs both sources on the union of their variant seeds. [Validation](validation-Codex.json) exercises the original preview, authority, quotation, final-step, unit and interaction fixtures. Unchanged failures remain visible. In particular, some old synthetic observations were provided to the structured brief without corresponding shopper language.

## Archive replay

```bash
python3 -IB "$B/replay-Codex.py" "$V" "$D/lists.py" "$D/evidence.py" "$D24" "$D25" "$D26" > "$T/replay.json"
cmp "$T/replay.json" "$B/replay-Codex.json"
```

The [222 paired records](replay-Codex.json) require three local archives and reproduce native versions before comparing v26 and the three trials on identical inputs. A changed store history or model request stops reuse. Charges in the shop are cents. Inference costs in USD refer to the previous responses only. Held, ordered and credited positions describe distinct outcomes. Incomplete prefixes do not contribute to final totals.
