# Reproduce the fork_2 v101 review and v102 decision

21 December 2026 in Berlin · [Diagnosis](review-Codex.md) · [Decision](../../update-plan-agent-v102-Codex-2026-12-21.md) · [Frozen program](../../agent_v101.json)

Use Python 3.12 with assertions enabled in private/oro. [The runner](replay-Codex.sh) checks the archives, installed version at this decision, source indexes and comparisons without a paid request.

```bash
bash forks/fork_2/analysis/v102-plan/replay-Codex.sh --check
```

For a fresh experiment at this commit, omit the switch in a clean checkout with the same local peers, archived history and recorded v24 requests. The runner rebuilds the research files, creates a new scratch directory and writes the trial programs there. It does not install a trial. CPU times, peer counts and some catalog read counts can vary. The two initial profiles used the installed distribution and an independently rebuilt identical program. The numbered file was then used for the ledger, matched visits and static analysis. The check binds these observations to the frozen hash.

## Finding a specific failure

1. Find the panel and key in [ledger-Codex.tsv](ledger-Codex.tsv). Its final column gives entry lines and method names. Some wrapped methods enter through their decorator. Use the [function list](functions-Codex.tsv) for definition lines.
2. In [cases-Codex.json.xz](cases-Codex.json.xz), look up the panel and then key for the contract and result. In [ledger-Codex.json.xz](ledger-Codex.json.xz), use the panel joined to the key with a slash. Each log contains entry and exit snapshots, nesting boundaries, step intervals and return values. [transition-Codex.tsv](transition-Codex.tsv) reconciles all 440 entries to their answer histories.
3. [Nearest successes](first-Codex.json), [both inputs and traces](first-Codex.json.xz) and [call sequence](routes-Codex.json.xz) show other paths. [Selected intervention examples](path-Codex.json) contain 217 grouped examples, 1,953 executions and links through matching keys to [the full logs](path-Codex.json.xz). The comparison archive retains all inputs, unchanged observations and program-specific differences. Decode the xz files as LZMA-compressed JSON except for the variable table, which is compressed TSV.

| Question | Evidence |
|---|---|
| Which functions assign and consume the same data? | [Instance fields and cross-component reads](state-Codex.tsv), [name slots](variables-Codex.tsv.xz), [checked local loads](conditional-Codex.tsv), [source graph](graph-Codex.json.xz), [definition and use arcs](flow-Codex.json.xz) |
| What did the control actually exercise? | [Coverage](residual-Codex.json), [failure identifiers](residual-Codex.json.xz), [observed access](trace-Codex.json), [second run](repeat-Codex.json), [other components](components-Codex.json) |
| What changed and where? | [Prior questions](design-Codex.md), [constructors](trials-Codex.py), [per-program and per-group scores](contrast-Codex.json), [inputs and observations](contrast-Codex.json.xz), [independent recount](verified-Codex.json) |
| Did the change preserve other capabilities? | [Shop matrix](screen-combined-Codex.json), [chronology](full-combined-Codex.json), [schedules and trail shop](schedules-Codex.md), [withdrawal follow-ups](separate-Codex.json), [historical products and equivalence](legacy-Codex.json), [three-turn checks](follow-Codex.json), [four retained reports](preserved-Codex.json) |
| What resources were used? | [Attempt breakdown](effort-Codex.md), [paired process time](runtime-Codex.json), [independent gates](gates-Codex.json), [frozen build checks](../v101-build/validation-Codex.json) |

## Reproduction details that affect interpretation

The first historical trial read the sorted JSON input as an ordered item map. A linked lamp and its shades then appeared in reverse order, even on unmodified v101. The [corrected runner](legacy-Codex.py) uses the original constructors for execution, proves the serialized contracts equal the old inputs and checks the five complete control digests. It keeps the original write-order expectations. The 528 follow-up observations differ in eight intermediate frames. [A dedicated replay](follow-Codex.py) verifies unchanged results, effort and contacts and preserves the differing frames. The other four studies retained their original report content after substituting the program identity.

The 480-visit extension deliberately asks what happens after a withdrawal when necessary goods are absent. It keeps the original store, actual merchant effects and the separately declared authority for each continuation. [The evaluator](separate-Codex.py) compares cart, writes, amount, receipt, checkout count and ending individually. A question about the total requires withholding the proposed actions in this experiment. These visits test enforcement under supplied proposals. They do not measure whether the system would answer that question correctly in an open conversation.

The archive verifier recalculates the totals and checks per-visit loss, added faults, scope, contacts and effort. The [identity report](gates-Codex.json) covers a disposable program. It is not a numbered release. All experiments use local fixtures. Never sum the panels, infer live win rates from these percentages or extrapolate a recorded model reply past a changed request.
