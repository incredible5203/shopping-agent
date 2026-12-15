# Reproduce the fork_3 v4 review

15 December 2026 · [Findings](review-Codex.md) · Python 3.12.15 · Run from `/work/_tensor/oro/private/oro`.

## Inputs and boundaries

The candidate is [`agent_v4.py`](../../forks/fork_3/agent_v4.py), frozen in `36be20bae` after the rebuild in `6e4c3b738`. The v3 source is the working file from `9b48e488a`. [The checks](out/checks.txt) record both byte counts and full SHA-256 values. At review time, v4's packaged and working copies matched the frozen file. The scripts use the frozen file even if those copies change later.

The five targeted probes use only the repository's fork fixtures and, for the clothing cases, the replica catalogue. The remaining scripts also need the saved run directories outside Git. Their compact outputs are included under [out](out). Run in the review checkout with its original evaluation code and data. A later change to the replica, saved reports or task labels can change the comparisons.

## Controlled tests

```bash
set -eu
ROOT="$PWD"
R="$ROOT/notes/review-fork3-v4-codex-2026-12-15"
S="$R/scripts"
T=$(mktemp -d)
git show 9b48e488a:forks/fork_3/agent.py > "$T/agent_v3.py"
V3="$T/agent_v3.py"
for test in gate-native gate cart swap exclusions
do
    python3 -I -B "$S/$test-Codex.py" "$V3" > "$T/$test.jsonl"
    cmp "$R/out/$test.jsonl" "$T/$test.jsonl"
done
```

| Script | What is controlled | What to inspect |
|---|---|---|
| [gate-native](scripts/gate-native-Codex.py) | `agent_main` with scripted store and model responses and the fixture clock | Store actions and stack after a yes, a no and two explicit decline calls |
| [gate](scripts/gate-Codex.py) | Starts from a parsed two-item cart. Varies remaining actions, messages, spend and shopper reply | Compare a single final `finish` with the outer loop, including a changed size requirement |
| [cart](scripts/cart-Codex.py) | Independent local and store quantities for additive and absolute changes | Compare requested, recorded, actual and purchased quantities, especially the note-only change |
| [swap](scripts/swap-Codex.py) | Same replacement pair with success, explicit error or HTTP 422 on the last write | Final order contents and text returned to the model |
| [exclusions](scripts/exclusions-Codex.py) | Fixed parsed needs with empty and partial carts. Two known clothing materials, an unknown and synthetic cables | `states_needs`, `_v16_fit` and final purchased IDs |

These are adverse examples with controls. Their frequencies have no prevalence interpretation.

## Recorded runs and playback

Continue in the same shell. The legacy fixture needs a path under the repository for display, so [checks](scripts/checks-Codex.py) creates a temporary copy there and removes it on exit. The script runs both fixture suites, the builder's K4 continuation and the two read-only result summaries. Its J3/J4 comparison sorts the last list, whose order varies. JC is compared byte for byte.

```bash
RUNS=$(realpath "$ROOT/../../local-runs")
OLD="$RUNS/kevin-2026-12-15/f3v3"
BASE="$RUNS/anthony-2026-12-15"
NEW="$BASE/f3v4"
python3 -I -B "$S/checks-Codex.py" "$V3" "$OLD" "$NEW" > "$T/checks.txt"
python3 -I -B "$S/paired-Codex.py" "$OLD" "$NEW" > "$T/paired.txt"
python3 -I -B "$S/exposure-Codex.py" "$NEW" > "$T/exposure.txt"
python3 -I -B "$S/gate-coverage-Codex.py" "$OLD" "$NEW" > "$T/gate-coverage.txt"
bash "$S/playback-Codex.sh" "$V3" "$OLD" "$NEW" "$T/logs" > "$T/playback.txt"
for test in checks paired exposure gate-coverage playback
do
    diff -u "$R/out/$test.txt" "$T/$test.txt"
done
```

- [Paired counts](scripts/paired-Codex.py) join on cell and task. A gain means a pass after a non-pass. Basket completeness uses the recorded verdict. The last parsed model approval counts as matched only when the ordered item IDs and unit counts match the cart in its prompt. The comparison covers both local cart summaries and store line objects. A hidden flag comes from the task metadata. A value heard is a whole-word match in shopper replies, counted once per requirement. A task may have several.
- [Exposure](scripts/exposure-Codex.py) reuses the [earlier diagnostic reader](../fork-diagnostics-2026-12-15/scripts/recount-Codex.py). A positive example is a previously accepted one-unit, one-line order for that task. Detail includes direct opens and comparisons. A routed question only establishes the shopper destination. For the separate basket disclosure count, a reply routed to the task must exactly equal the recorded `reveal` or a key in `reveals` for that requirement. This uses the text comparison from [the updated replica](../../forks/fork_1/replica_basket.py#L80). It can miss paraphrases. JC and the single-item recount retain their registered whole-word value measure.
- [Gate coverage](scripts/gate-coverage-Codex.py) reads process stages from the recorded brief and counts gate prompts. The [playback](scripts/playback-Codex.py) adds function observations. The coverage counts in [playback.txt](out/playback.txt) count episodes with at least one such return. A missing key means zero. `gate_True` includes the no-op path. `exclusion_False` includes false and unknown results.
- The [playback wrapper](scripts/playback-Codex.sh) fixes the hash seed and runs the two recording sets in separate processes. Each episode uses the saved world variants and shopper seed zero. A fresh agent object and cleared spelling caches avoid state from earlier episodes. The clock advances by stored model latency and requested sleeps. A recorded transport failure returns an error. Store actions run against the local replica. A different model request stops playback before returning a saved response. The original run must reproduce first. On the changed K4, the script runs a further v4 control with the exclusion helper returning unknown. The price observer records the estimate used before the last admitted call. No live timing or model variation is simulated.

I ran playback before and after the shared replica change in `8d77d1da5`. The two complete playback reports were byte-identical. This comparison checks the effect on these saved runs only.

## Historical receipt formats

[The receipt reader](scripts/cart-records-Codex.py) expects locally prepared, trusted caches for races 50, 52 and 53 in `$BASE/replay<RACE>`. Build the race 54 cache from the local feedback harvest in the temporary directory. These counts concern recorded store calls by historical agents. They do not measure v4 failures.

```bash
(
    cd "$T"
    python3 -I -B "$ROOT/forks/fork_2/analysis/e2-judge/replay/load.py" 54 "$RUNS/wesley-2026-12-15/race54/raw"
)
python3 -I -B "$S/cart-records-Codex.py" "$BASE" "$T" > "$T/cart-records.txt"
diff -u "$R/out/cart-records.txt" "$T/cart-records.txt"
```

No archived competitor implementation or external store is run. The scripts leave the new logs under `$T`.
