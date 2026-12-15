# Reproduce the fork_3 v5 review

15 December 2026 · [Findings and interpretation](review-Codex.md)

Run from `/work/_tensor/oro/private/oro` with Python 3.12.15. The review uses [v5](../../forks/fork_3/agent_v5.py) from freeze `9af80b18f` and [v4](../../forks/fork_3/agent_v4.py) from `36be20bae`. The [ledger](../../notes/submissions/fork3-v5-ridge-hot1-2026-12-15/README.md) records the upload. The scripts use local code, saved data and scripted proxies. No API credentials, live stores or new model calls are needed.

## Controlled probes

These probes need only the repository with its Git history and qualifying catalogue. They print what the frozen files do, including incorrect outcomes. A matching output confirms reproducibility. It does not certify that the behavior is desirable.

```bash
set -eu
R=notes/review-fork3-v5-codex-2026-12-15
S="$R/scripts"
T=$(mktemp -d)
for name in receipts retry approval exclusions
do
    python3 -I -B "$S/$name-Codex.py" > "$T/$name.jsonl"
    cmp "$R/out/$name.jsonl" "$T/$name.jsonl"
done
python3 -I -B "$S/checks-Codex.py" > "$T/local-checks.txt"
head -n 12 "$R/out/checks.txt" | diff -u - "$T/local-checks.txt"
```

| Script | Inputs and comparison |
|---|---|
| [receipts](scripts/receipts-Codex.py) | A two-item basket in a store using the race 50 `set_selection` fields. The store holds its own quantities. Two pairs reverse only the order of the request rows. A separate pair caps the second item's quantity. |
| [retry](scripts/retry-Codex.py) | Distinguishes setting and adding. Each accepted addition increments the live test cart. A cap, missing acknowledgement or available cart view varies independently. Uses the real fallback and captures which function attempted each write. |
| [approval](scripts/approval-Codex.py) | Unmodified `agent_main` with scripted replies and the offline proxy. The store records the actual order. A gate callback reads the pending hold while the agent runs. The work loop sends no checkout request. |
| [exclusions](scripts/exclusions-Codex.py) | Fixed natural-language requests and deliberately varied parsed requirements. Records are drawn directly from the repository catalogue. The optional red bowl is synthetic. Counts of literal values are independent of the exclusion helper's vocabulary. |
| [checks](scripts/checks-Codex.py) | Verifies the frozen hash and saved build gate. Recreates the builder's directory layout in a temporary directory, using frozen v5 and v3 restored from Git. Regenerates all five probe files before running the build assertions. Its two working-copy comparisons describe review-time state and may change in a later checkout. |

## Full historical and evaluation checks

Continue in the same shell. These steps require the original local feedback and evaluation directories outside Git. The compact reports are included under [out](out). A later change to evaluation code or local data may change output.

```bash
python3 -I -B "$S/checks-Codex.py" --runs > "$T/checks.txt"
python3 -I -B "$S/outcomes-Codex.py" > "$T/outcomes.txt"
python3 -I -B "$S/history-Codex.py" > "$T/history.txt"
for v in 4 5
do
    PYTHONHASHSEED=0 python3 -s -P -B "$S/playback-Codex.py" "$v" > "$T/playback-v$v.txt"
done
for name in checks outcomes history playback-v4 playback-v5
do
    diff -u "$R/out/$name.txt" "$T/$name.txt"
done
```

### Historical writes

[History](scripts/history-Codex.py) reads only JSON observations and arguments from the six roots named in the [original comparison](../review-fork3-v4-wesley-2026-12-15/out/positive_evidence.out). Race 52's `raw` contributes zero feedback records and `raw2` supplies its data. It never executes a historical participant. The original filter requires a product ID and positive integers and excludes apparent retrievals and removals. A positive means an observed true flag within depth three or all written IDs present in the response. This broad screen can include malformed requests.

For each historical call both frozen receipt functions see only the IDs in earlier observations. They have no tool schema or cart readback, matching the original stand-in. The independent exact comparison inspects five explicit whole-cart schemas. It checks unique IDs and matching positive integer quantities, counts mixed orders, proves every rejected exact response had the first quantity above the smallest, and rechecks the same receipt after sorting only the requested rows. One race 53 write repeated an ID and was excluded from the exact set. Counts are calls and can include multiple attempts per task.

### Recorded runs

- [Outcomes](scripts/outcomes-Codex.py) reads `local-runs/kevin-2026-12-14/f3v0` and `local-runs/anthony-2026-12-15/f3v4` and `f3v5` under the workspace root. It checks candidate hashes, task lists and recorded variants before pairing by cell and task. A gain or loss switches whole-episode success. A single is jointly judged when neither side has the category `unjudged`.
- Hidden requirements are counted from the task metadata. A disclosure requires a reply routed to that task matching its recorded `reveal` or a key in `reveals`. This can miss paraphrases. The registered JC2 calculation retains its original value-matching rule. A final approval matches an order when the last check said yes and the IDs and counts match the final lines. The clock measure for question planning uses the recorded elapsed time of the plan call.
- [Playback](scripts/playback-Codex.py) uses the local replica with recorded variants and shopper seed zero. A synthetic clock advances by stored model latency and requested sleeps. Both engines start each episode with clean spelling caches. The proxy checks each entire model request before returning its recorded response. The original version must first reproduce request count, store calls, orders, declines and component verdicts. The other version stops at any differing model request. The script observes receipt checks, gate returns, exclusion decisions and the price estimate at admission without changing the decisions.
- The full checks also require `f3v5-jc2` beside `f3v5` and the builder's K4 input under `local-runs/kevin-2026-12-15/f3v3`. J3/J4 comparison sorts the last list in the saved report. The K4 comparison ignores the displayed filename. Both checks use the frozen build's data.
