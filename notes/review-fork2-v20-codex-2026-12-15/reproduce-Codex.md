# Reproducing the fork_2 v20 review

Run these commands from the `private/oro` Git root on the review machine. The scripts use the existing offline fixtures and Python standard library. The synthetic checks need only the repository. The paid and race analyses require the already saved local inputs. Use only trusted locally generated pickle files. The race 54 pipeline rebuilds temporary files from public JSON feedback. Keep that working directory separate from the original harvest.

## Inputs and local controls

```bash
F=forks/fork_2
R=$(realpath notes/review-fork2-v20-codex-2026-12-15)
W=$(realpath ../../local-runs/anthony-2026-12-15)
RAW=$(realpath ../../local-runs/wesley-2026-12-15/race54/raw)
T=$(mktemp -d)
sha256sum "$F"/{agent_v19,agent_v20,agent,dist/agent}.py
(
  cd "$F"
  for probe in finish distinct shape approval
  do
    python3 -I -B "$R/scripts/$probe-Codex.py"
  done
)
```

The controls use prefilled carts and known item records. The test scripts replace network clients with the repository's offline store or scripted responses. The quantity, partial-cart and distinct-item probes enter through a simulated budget stop. The direct calls are separate controls. [Finish](out/finish.jsonl), [identity](out/distinct.jsonl), [cart schemas](out/shape.jsonl) and [approval and verdicts](out/approval.txt) contain the observed outcomes.

## Suite and stored model calls

```bash
for v in v19 v20
do
  bash "$F/analysis/v20-prep/suite_all.sh" "$v" "$F/agent_$v.py" "$T"
done
bash notes/fork2-v19-wesley-2026-12-14/scripts/suite_compare.sh \
  v19 "$F/agent_v19.py" v20 "$F/agent_v20.py" "$T"
python3 -I -B "$F/analysis/v20-build/cross_replay_v20.py" "$F/agent_v20.py"
python3 -I -B "$R/scripts/reverse-Codex.py" "$W"
(
  cd "$F"
  python3 -I -B "$R/scripts/paid-Codex.py" "$W"
  python3 -I -B "$R/scripts/cost-Codex.py" "$W"
  python3 -I -B analysis/v20-prep/f-trial/f_bars.py \
    --f "$W"/p2/KL6-v20-s? --v19 "$W"/p1/KL6-v19-s?
)
```

The suite uses the locally available practice pack as data. Each output carries the check's exit code. Compare [suite](out/suite.txt), [forward](out/cross.txt) and [reverse](out/reverse.txt). Reverse playback uses the original replica variants and seeds. A second control replaces only `Runtime.call_guess` in a fresh v20 module in memory for divergent episodes. “Matches” checks the number of matched model requests, store calls and final part labels. Repricing instead evaluates each saved call at its recorded prefix, even if v19 would have stopped earlier. [Observed outcomes](out/paid.txt), [cost audit](out/cost.txt) and [KL6 extension](out/kl6.txt) are separate measurements.

## Race replays

```bash
python3 -I -B "$R/scripts/replay-Codex.py" "$W"
for race in 49 50 51 52 53
do
  python3 -I -B "$R/scripts/cart-coverage-Codex.py" "$F" "$race" "$W/replay$race"
done
python3 -I -B "$R/scripts/needs-coverage-Codex.py" "$F" 53 "$W/replay53"
D="$T/replay54"
bash "$F/analysis/e2-judge/replay/run_pipeline.sh" 54 "$RAW" "$D"
python3 -I -B "$F/analysis/v20-prep/roles_check.py" 54 "$D"
python3 -I -B "$R/scripts/cart-coverage-Codex.py" "$F" 54 "$D"
python3 -I -B "$R/scripts/needs-coverage-Codex.py" "$F" 54 "$D"
python3 -I -B "$R/scripts/snapshot54-Codex.py" "$F" "$D"
bash "$R/scripts/race54-replays-Codex.sh" "$F" "$D"
(cd "$D" && python3 -I -B "$R/scripts/judge54-Codex.py")
python3 -I -B "$R/scripts/world54-Codex.py" "$D"
```

[The stock audit](out/replay.txt) reads the builder's paired finish records and rescans the original observations using the same stock flags. It replays every changed or stock-flagged record with the original store, then with a checkout-only stock refusal. In each arm the three numbers are original net, symmetric corrected net and net after the agent can recover. `min` means the constructed minimum ending steps. The dictionary counts outcomes that change after the refusal.

[Cart coverage](out/cart-coverage.txt), [section inference](out/needs-coverage.txt), [role inference](out/roles54.txt) and [verified views](out/snapshot54.txt) test distinct stages of the instrument. The [race 54 summary](out/race54.txt) and [per-store comparison](out/world54.txt) use the original engine. The product and tool names in the audit scripts identify data fields in the recorded public schemas only. No submitted logic or historical data was changed.
