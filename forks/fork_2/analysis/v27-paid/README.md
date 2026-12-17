# Fork 2 v27 paid evaluation records

December 17, 2026 · [Findings](../../paid-eval-agent-v27-Codex-2026-12-17.md) · [Frozen source](../../agent_v27.py) · [Version record](../../agent_v27.json) · [Local gate](../../dist/gate-v27.json) · [Build checks](../v27-build/README.md)

## Reproduce the analysis offline

Run from `private/oro` with CPython 3.12 and the private archives. The commands below need no credentials and make no provider requests. The v24 directory also holds the v18 control. Keep the compact results beside the scripts for the checks that validate the original file hashes before replay.

```bash
set -eu
F=forks/fork_2
B=$F/analysis/v27-paid
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D27=../../local-runs/fork2-v27-2026-12-17/paid
T=$(mktemp -d)
pin=0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940
echo "$pin  $F/agent_v27.py" | sha256sum -c -
git show 1d129dc8d320095f8676a5d40fd6d9455eb69f1e:forks/fork_2/agent.py | cmp - "$F/agent_v27.py"
cmp "$F/dist/gate-v27.json" "$F/analysis/v27-build/build-Codex.json"
python3 -IB "$B/audit-Codex.py" "$D24" "$D25" "$D26" "$D27" "$T"
cmp "$T/results-Codex.json" "$B/results-Codex.json"
cmp "$T/episodes-Codex.jsonl" "$B/episodes-Codex.jsonl"
python3 -IB "$B/details-Codex.py" --self-test "$D25" "$D26" > "$T/old-details.json"
python3 -IB "$B/details-Codex.py" "$D26" "$D27" > "$T/details-Codex.json"
python3 -IB "$B/impact-Codex.py" --self-test "$D26" > "$T/reverse.json"
python3 -IB "$B/impact-Codex.py" "$D27" > "$T/impact-Codex.json"
cmp "$T/details-Codex.json" "$B/details-Codex.json"
cmp "$T/impact-Codex.json" "$B/impact-Codex.json"
python3 -IB "$B/choices-Codex.py" "$D27" > "$T/choices-Codex.json"
cmp "$T/choices-Codex.json" "$B/choices-Codex.json"
```

## Evidence and limits

The [provider logger](../../../../notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py) assigns each call its number on dispatch and writes its row when the response arrives. Two concurrent calls in one ordinary single-item episode completed in reverse order. The [ordering check](order-Codex.py) requires exactly one row for each dispatch number in each episode. It presents a temporary file with intact rows in dispatch order to the older readers and records both hashes and every moved row. The original logs stay unchanged. The replay verifies the raw hash first and orders each episode in memory.

- [Launcher](run-Codex.py) checks the source at the build commit, the version record and the staged bytes. Default mode stops after the first simulated zero-cost response in each group. The separately authorized paid run used the same five assignments, models from the frozen source, shopper seed, variants, worker counts, per-episode call limits and group dollar limits as v26. The two single-item groups settle before the three basket groups start. The launcher checks actual call charges and remaining funds between batches. A new run needs a fresh output directory and separate authorization.
- [Audit](audit-Codex.py) uses the [existing shop judge](../v24-paid/audit-Codex.py) to reconstruct observations, stock changes, orders, spending checks, declines and grades. It compares all 296 control episodes with the earlier records. [Results](results-Codex.json) include paired changes, predeclared floors, projected costs, reported charges and both settlements. [Episode rows](episodes-Codex.jsonl) cover only the new v27 run. In pair codes the older score comes first. `01` is a gain and `10` a loss.
- [Order and response analysis](details-Codex.py) checks charges, messages, steps and product lines. [Details](details-Codex.json) distinguish the final cart from purchased and credited positions. Positions start at one in task order. Each changed line gives the listing, quantity and variant. The first difference compares full model requests and visible answers including tool arguments, ignoring provider IDs and reasoning. Search exposure cannot establish why a line was chosen.
- [Replay](impact-Codex.py) first reproduces v27 on each recorded history using a scaled clock or a clock estimated from provider timestamps. It then supplies identical observations and model answers to v26 only while the inputs match. [Activity](impact-Codex.json) counts completed histories separately from prefixes. The reverse self-test checks that v26 shared its temporary comparison containers on the known historical case and that v27 isolated them.
- [Choice checks](choices-Codex.py) profile the three reproduced episodes with held cart edits. [Exit counts](choices-Codex.json) give the frozen source line, candidate and field counts where available, and remaining messages. Each profiled replay must match its original activity record. No checkout rule was changed.
- [Team scan](team-Codex.txt) records the source pool available at freeze. A later source pool may differ. The frozen version matches the earlier [build scan](../v27-build/team-Codex.txt). The private archives retain the raw model and shop logs outside the repository.
