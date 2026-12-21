# Evidence for the fork_2 v103 decision

21 December 2026 in Berlin · [Frozen control](../../agent_v102.json) · [Diagnosis](review-Codex.md) · [Approved scope](../../update-plan-agent-v103-Codex-2026-12-21.md)

Use isolated Python 3.12 with assertions enabled from private/oro. Run the archived checks in a checkout containing the numbered files and their historical studies.

```bash
bash forks/fork_2/analysis/v103-plan/replay-Codex.sh --check
```

For fresh execution use a separate checkout at this decision and omit the switch. This writes new measurements in the evidence directory and prints a fresh temporary directory for the disposable sources. The common checks require the historical local recordings in the standard local-runs layout or ARCHIVES. Host timing, traversal counts and the evolving number of local team files may vary. Do not mix scratch caches between source revisions. No remote model call is required.

| Question | Reproduction and data |
|---|---|
| Which definitions and object writes can reach each use? | [Index builder](index-Codex.py), [graph](graph-Codex.json.xz), [definition flow](flow-Codex.json.xz), [scoped names](variables-Codex.tsv.xz), [function index](functions-Codex.tsv), [field ownership](state-Codex.tsv) and [guarded loads](conditional-Codex.tsv). |
| Which visits fail and what did they actually call? | [Profile](profile-Codex.py), [complete failure list and examples](residual-Codex.json.xz), [profile repeat](repeat-Codex.json), [ordered ledger](ledger-Codex.tsv), [state intervals](ledger-Codex.json.xz), [transition counts](transition-Codex.tsv), [matched controls](first-Codex.json), [call paths](routes-Codex.json.xz). The ordered ledger indexes intervals by panel and key. Rows in cases-Codex.json.xz contain the corresponding input and uninstrumented observation. |
| What did each intervention change? | [Original questions](design-Codex.md), [constructors](trials-Codex.py), [input builder](contrast-Codex.py), [per-group scores](contrast-Codex.json), [raw differences](contrast-Codex.json.xz), [paired traces](path-Codex.json.xz). Apply changes for each program and group over its base rows by key. Both the proposed and rejected store screens have their own compressed differences. |
| Which actions were safe at their actual time? | [Schedules and lighting](schedules-Codex.md), [withdrawal controls](../v102-plan/separate-Codex.json.xz), [fee observations](shipping-Codex.json.xz), [late empty answers](later-Codex.json.xz), [local effort](effort-Codex.md), [CPU samples](runtime-Codex.json). |
| Can the decision be reproduced without rebuilding the miner? | [Verification](verify-Codex.py) regenerates program identities and scores, reconciles each failure and reconstructs the chronology. [Independent outcome checks](audit-Codex.py) test actual action prefixes, fees and late answers. [Result](verified-Codex.json) pins evidence digests. [Separate local checks](gates-Codex.json) bind build and team results to the selected bytes. |

The grouped comparison has 25 programs. The late-answer study adds a separate research variant. The label `later` in the grouped comparison means the three permissions after an explicit withdrawal. The label `carry` in the additional study means retaining a wait after an empty subsequent delivery. Only `scoped` is selected. No v103 release is present here.
