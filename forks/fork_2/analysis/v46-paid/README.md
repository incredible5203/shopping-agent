# Verify the paid v46 simulation

December 18, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Evaluation](../../paid-eval-agent-v46-Codex-2026-12-18.md) · [Freeze](../../freeze-agent-v46-Codex-2026-12-18.md)

The [frozen agent](../../agent_v46.py), metadata, freeze gate and [runner](run-Codex.py) were committed together at `c1e7f8e215272699290ef4bdbcac65b013f58f2f`. Verification requires repository history and the [earlier v40 comparison archive](../../../../notes/race52-57-simulation-Codex/evidence.json.xz). Both commands run offline at the repository root. Neither needs an API key or private billing directory.

```bash
python3 -IB forks/fork_2/analysis/v46-paid/report-Codex.py
python3 -IB forks/fork_2/analysis/v46-paid/terminal-Codex.py
```

The [verifier](report-Codex.py) reads [compact evidence](evidence-Codex.json.xz), rebuilds the exact assignments, checks the frozen bytes, replays both versions in the local shop and reconciles each recorded cost. It regenerates the [metrics](results-Codex.json) and [paired results](paired-Codex.csv) in memory and checks both files byte for byte. It does not repeat inference. Original invoice identifiers were checked for duplicates during local collection and omitted from the archive. Model text, prompts and credentials are excluded. The archive retains tool arguments including messages written to simulated customers.

The [independent terminal check](terminal-Codex.py) reads the compressed catalog and both archives using the Python standard library. It independently computes eligible stock, minimum prices, quantities and affordability. It uses recorded clarification and consent flags verified by action replay. It checks the binary score on every trial, the count of valid baskets declined, each paired transition and the model charge totals. It makes no claim about dialogue types outside the local grader.

Each row of the CSV represents one task. The two version columns contain the local verdicts. `gain` and `loss` are relative to the archived v40 run. Contacts, steps, calls and USD refer to v46. The stage caps are committed in the runner. The paid tasks have already been assigned once. Keep the original stage directories separate from Git and do not resubmit those assignments.
