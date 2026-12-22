# Reproduce the frozen v125 review and the v126 selection

22 December 2026 in Berlin · [Findings](review-Codex.md) · [Decision](../../update-plan-agent-v126-Codex-2026-12-22.md) · [Evidence manifest](decision-Codex.json)

Use isolated Python 3.12 from the private repository. The checks use local fixtures. To verify the retained sources, case tables, counterexamples, fields, graphs and selected program against the frozen control, run the following.

```bash
f=forks/fork_2
a=$f/analysis
p=$a/v126-plan
python3 -IB "$a/v125-build/verify-Codex.py" --source
python3 -IB "$p/evidence-Codex.py" --source
```

For a fresh replay use a disposable checkout of this decision with the original comparison corpus. `--capture` writes the local plan evidence. Compare all stored records after regeneration. The experimental Python files stay in the temporary tree.

```bash
t=$(mktemp -d)
python3 -IB "$p/trials-Codex.py" "$f/agent_v125.py" "$t/proposed"
python3 -IB "$p/replay-Codex.py" "$t"
python3 -IB "$p/confirm-Codex.py" "$t"
python3 -IB "$p/alternatives-Codex.py" "$t"
python3 -IB "$p/fees-Codex.py" "$t"
python3 -IB "$p/freight-Codex.py" "$t"
python3 -IB "$p/evidence-Codex.py" "$t" --capture
python3 -IB "$p/evidence-Codex.py" --source
```

## Evidence index

| Question | Procedures and stored keys |
|---|---|
| What changed in each arm? | [Reversible extraction and candidates](trials-Codex.py). [Binding transitions](bindings-Codex.tsv.xz) include old and new use sites. [Field paths](dependencies-Codex.tsv) connect access sites to callers. [Compiler comparison](relations-Codex.py) covers `share`, `case`, `growth` and `combined`. See `final/relations-<arm>` for the full graph, flow and added names. |
| Did the shop actually change? | [Direction oracle](direction-Codex.py) compares intended motion and actual seller quantities. `final/direction` contains the entire baseline and changed trial rows. [Frozen-file replay](confirm-Codex.py) reverses order and captures 24 line and state traces in `final/confirm`. `final/merchants` supplies independent adverse controls. |
| Is the fee observable before the write? | [Ordinary freight](fees-Codex.py) and [paired seller](freight-Codex.py) produce `fees/fees` and `fees/freight`. The latter checks that pre-write action histories are equal across the zero and positive fee worlds. |
| What about broader recovery? | [Separate arms](alternatives-Codex.py) test restarts and cache clearing. `separate/joint` and `separate/omission` expose wrong payments that a single success total can hide. |
| What stays unchanged? | [Runner](replay-Codex.py), [isolated reconciliation](isolated-Codex.py), [entry traces](../v125-plan/watch-Codex.py), [money](../v125-plan/money-Codex.py), [revision audit](../v125-plan/revisions-Codex.py) and [frozen inventory](../v125-build/README-Codex.md). `history` repeats seven historical controls with their historical reference roles. Compare the selected program with the selected program in the previous archive. |

[Report tables](experiments-Codex.tsv) use the local scorer's own denominators. [Changes](effects-Codex.tsv) include error and effort differences. Look up a report in [observations](observations-Codex.zip) by group and panel, read its `archive` digest and decompress `rows/<digest>.xz` as JSON. In sparse records the base row supplies missing keys. `mixed-*` stores differences relative to an older common reference. The two current mixed digests and each isolated visit are independently checked. The fixture adapters retain the earlier scoring contracts. In `direction` the simulated merchant accepts each advertised operation spelling and canonicalizes its private receipt. No model or external endpoint participates in that test.
