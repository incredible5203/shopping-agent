# Reproducing the fork_2 v29 planning experiments

See the [decision and priorities](../../update-plan-agent-v29-Codex-2026-12-17.md), [frozen v28](../../freeze-agent-v28-Codex-2026-12-17.md) and [protocol](protocol-Codex.md). Only the isolated reserve check qualifies for implementation. In particular, the later [substitution challenge](edit-survivors-Codex.json) supersedes the provisional cart recommendation in the first [edit study](edit-notes-Codex.md). Names like `full` identify test inputs. None is a v29 release.

## Reading the evidence

- The [first matrix](matrix-Codex.json) compares all 16 subsets of `e` (refined cart permissions), `p` (price and reply package), `c` (narrow coverage) and `t` (one-action reserve). `u` replays the prior scope, price, reply and `itv` transforms without the gate shortcut. `p` adds the separate 71-byte price change to `u`. Two extra arms test `u` and `eu`. The 49 overlapping groups contain 4,156 checks per arm. Group keys retain the original inputs, gain and loss IDs, resource increases and remaining failures. [Original edit tests](edit-check-Codex.json), [shared terminal tests](edit-end-check-Codex.json), [price cases](price-check-Codex.json), [scripted shopping loops](price-loops-Codex.json) and [basket cases](coverage-Codex.json) provide the individual counterexamples.
- [Budget](budget-Codex.json) tests guard layout in isolation (`lean`) and on the terminal-aware edit trial E2. `rights` is E2 plus `t`, `amount` also includes `p`. Both earlier coverage combinations (`basket` and `all`) failed a prior check on a missing shelf. [Selection](selection-Codex.json) records the errors and the corrected order of the shelf test. `limited` adds corrected coverage to `rights`, `prior` also includes `u`, `full` uses `p` in place of `u`. [Later matrix](final-matrix-Codex.json) results preserve the same 49 groups. [Paired substitution results](survival-Codex.json) show why those groups alone are insufficient.
- [Solo](solo-endpoints-Codex.json) and [combined](endpoints-Codex.json) endpoints retain per-case references into a local legend. `positions` measures policy outcomes on controlled baskets. `orders` runs the agent loop with a scripted question and model. `mixed` changes the request after a real simulated receipt or an empty start and drives the payment and finish routes. It records both edits and purchases. `targeted` includes 112 older checks. `terminal.synthetic` exercises dispatch only. The other terminal groups check orders and waivers. [Compound trials](compound-endpoints-Codex.json) isolate intake (`I`) and explicit denial (`D`). [Additional contexts](compound-check-Codex.json) expose residual errors. The prefilled tests drive selected methods directly, so their frequencies do not estimate traffic.
- [Reserve controls](t-reserve-Codex.json) count method entries, compare terminal observations and retain paths lost by the negative controls. [Historical coverage](coverage-history-Codex.json) includes the observed per-owner evidence gaps. The history runner uses the frozen v27 control, verifies the original records and stops each comparison at the first changed request, action, observation or shopper state. The original costs and judgments apply only to complete matches. Each replay report includes cell totals, incomplete paths and a digest over task rows. [Reserve history](t-replay-Codex.json) and [earlier combinations](replay-Codex.json) cover the four archives. Files named `vNN-final-Codex.json` split the same run by archive for the later combinations.

## Offline commands

Run from `private/oro` with the repository's Python 3.12 environment. The quick audit reads committed evidence, needs no paid archives and does not run the trials. The other commands require the local fixtures, historical git objects and, where specified, archived paid directories. They make no paid requests. Use a disposable checkout to regenerate the two coverage files since those scripts write their results next to the scripts.

```bash
set -eu
P=forks/fork_2/analysis/v29-plan
G=forks/fork_2/analysis/v28-plan
python3 -IB "$P/audit-Codex.py"
T=$(mktemp -d)
S=$T/verified
D27=../../local-runs/fork2-v27-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D24=../../local-runs/fork2-v24-2026-12-17/paid
python3 -IB "$P/sources-Codex.py" "$S" > "$T/sources.json"
python3 -IB "$P/budget-Codex.py" "$T/reduced" > "$T/budget.json"
python3 -IB "$P/selection-Codex.py" "$T/final" "$T/reduced" > "$T/selection.json"
python3 -IB "$P/compound-Codex.py" "$T/compound" "$T/final" > "$T/compound.json"
python3 -IB "$P/audit-Codex.py" "$T"
for k in edit-check edit-end-check price-check price-loops; do
  python3 -IB "$P/$k-Codex.py" > "$T/$k.json"
done
python3 -IB "$P/edit-survivors-Codex.py" "$T/final/rights.py" > "$T/edit-survivors.json"
python3 -IB "$P/survival-Codex.py" "$S" "$T/final" "$T/compound" > "$T/survival.json"
python3 -IB "$P/coverage-check-Codex.py"
python3 -IB "$P/coverage-history-Codex.py" "$D27" "$S"
python3 -IB "$P/matrix-Codex.py" "$S" "$D26" 3 "$T/sources.json" > "$T/matrix.json"
python3 -IB "$P/matrix-Codex.py" "$T/final" "$D26" 3 "$T/selection.json" > "$T/final-matrix.json"
python3 -IB "$P/endpoints-Codex.py" "$S" "$T/sources.json" base,t,u,p > "$T/solo-endpoints.json"
python3 -IB "$P/endpoints-Codex.py" "$T/final" > "$T/endpoints.json"
python3 -IB "$P/endpoints-Codex.py" "$T/compound" "$T/compound.json" > "$T/compound-endpoints.json"
python3 -IB "$P/compound-check-Codex.py" "$T/compound" > "$T/compound-check.json"
python3 -IB "$P/reserve-check-Codex.py" "$S" "$T/sources.json" base,t > "$T/t-reserve.json"
python3 -IB "$P/reserve-check-Codex.py" "$T/reduced" "$T/budget.json" base,lean,rights,amount,basket,all > "$T/reserve-check.json"
python3 -IB "$P/reserve-check-Codex.py" "$T/final" "$T/selection.json" base,lean,rights,amount,limited,prior,full > "$T/final-reserve.json"
for k in t et ept rights full; do
  path=$S/$k.py
  if [ ! -f "$path" ]; then path=$T/final/$k.py; fi
  python3 -IB "$G/gates-Codex.py" "$path" "$T/gate-$k" "$D24" > "$T/$k-gates.json"
done
for k in t basket all rights full; do
  path=$T/reduced/$k.py
  if [ "$k" = t ]; then path=$S/t.py; fi
  if [ "$k" = full ]; then path=$T/final/full.py; fi
  python3 -IB "$P/paired-Codex.py" "$path" "$T/paired-$k" "$D25" > "$T/$k-paired.json"
done
python3 -IB "$G/replay-Codex.py" "$S" base,et,ept 4 "$D27" "$D26" "$D25" "$D24" > "$T/replay.json"
python3 -IB "$G/replay-Codex.py" "$S" base,t 4 "$D27" "$D26" "$D25" "$D24" > "$T/t-replay.json"
for n in 27 26 25 24; do
  dir=../../local-runs/fork2-v$n-2026-12-17/paid
  python3 -IB "$G/replay-Codex.py" "$T/final" base,rights,amount,full 5 "$dir" > "$T/v$n-final.json"
done
```

Compare the generated JSON with the corresponding `*-Codex.json` here. Scripts use the committed pins to detect source drift. The optional argument to `audit-Codex.py` additionally checks the regenerated Python files. Use the same interpreter for compiled-code digests. A timing-dependent replay assertion or a truncated output is an incomplete run. Re-run the affected archive from the beginning with the original assertions. Never combine partial records or invent a continuation.
