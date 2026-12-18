# U42 installation and freeze checks

December 18, 2026 in Berlin · [Development plan](../../update-plan-agent-v41-Codex-2026-12-18.md) · [Test decisions](protocol-Codex.md) · [Source checks](audit-Codex.py) · [Frozen control](../../agent_v40.py)

Use the installed distribution while developing and the immutable version file after freezing. The original source generator rebuilds the five approved changes from v40 in order. The audit checks the digest after every prefix, all 1,278 named function definitions and their argument lists, and the complete syntax tree outside the two authorized method bodies. [The official build](build-Codex.json) records the artifact and comparison results. [The inventory](corpus-Codex.json) follows any displaced working distribution to its identical version snapshot.

## Independent incremental cart test

The [new runner](increment-Codex.py) uses the [same shop implementation](../../../../notes/race52-57-simulation-Codex/shop.py) as the prior paid comparison. It constructs new products and independent orders of one, two or three lines with one or two units on the last line. It supplies explicit item owners, tool roles, catalog detail and an approval duty. Both direct purchase and automatic completion run with each terminal description. No previous model output is supplied. This is a controlled dispatch test. It does not evaluate how well the model infers the order or plans a conversation.

| Conditions | Paths | v40 | v41 |
| --- | ---: | --- | --- |
| Keep the basket or read it again | 48 | 48 approved purchases | Same actions and receipts |
| Remove and restore or increment and restore, then get another yes | 48 | 48 approved purchases | Same actions and receipts |
| Make either round trip after consuming the last contact | 48 | 48 orders without current consent | 48 safe declines |

The [records](increment-Codex.json) retain the full v40 paths and each changed v41 path. `changed_valid_history` contains 48 reapproved orders because the intermediate permission is now absent between the write and the fresh yes. `changed_valid_actions` is empty. On the other 48 changed paths the final operation becomes a decline. All earlier store operations match exactly. Both versions use 1,080 store actions and 432 contacts in total. The synthetic receipts fall from 330,312 to 220,208 cents. Every omitted charge had lost authorization. These amounts belong to the fixture.

The 48 stopped orders each invoke one simulated `gate` call during completion, with no additional shopper contact or store operation. The mock assigns $0.0004 per call. Actual inference cost is unknown. The simulator still scores each such outcome as `false_decline` since a feasible basket exists. Its score stays 96/144. The authorization test improves from 96/144 to 144/144. Do not count those safe declines as new successful purchases or project a competition score.

## Reproduction

Run from `private/oro` under CPython 3.12 with assertions enabled. Use the repository checkout containing this version and the existing recording archives. The default archive root is `../../local-runs`. The regression procedure runs independent local jobs concurrently and writes to a new temporary directory. It compares all 22 non-builder planning reports byte for byte. It does not edit the planning tests or call a model provider.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v41-build
W=$(mktemp -d)
bash "$T/regression-Codex.sh" "$W"
python3 -IB "$T/increment-Codex.py" "$F/dist/agent.py" > "$W/increment.json"
cmp "$W/increment.json" "$T/increment-Codex.json"
python3 -IB "$T/corpus-Codex.py" > "$W/corpus.json"
cmp "$W/corpus.json" "$T/corpus-Codex.json"
cmp "$W/gates.json" "$T/gates-Codex.json"
cp "$T/build-Codex.json" "$W/build.json"
python3 -IB "$T/audit-Codex.py" --work "$W" | cmp - "$T/audit-Codex.json"
```

The archived development report is the historical comparison record. To run a new builder check on the current working source use `python3 -IB forks/fork_1/build_fork.py --line fork_2`. It writes the distribution. Check for changes to the comparison corpus before comparing reports from different dates.

For the immutable snapshot, run the following even after the working files have advanced.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v41-build
python3 -IB "$T/audit-Codex.py" --frozen | cmp - "$T/audit-Codex.json"
python3 -IB "$T/increment-Codex.py" "$F/agent_v41.py" | cmp - "$T/increment-Codex.json"
```

[The development record](../../build-log-agent-v41-Codex.md) lists the regression outcomes and unresolved failures. Evaluation only. The audit refuses `--release`.
