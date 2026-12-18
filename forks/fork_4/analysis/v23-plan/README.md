# Offline tests for the fork_4 v23 plan

[Decision and rollback rules](../../update-plan-agent-v23-2026-12-18.md) · [Frozen control](../../agent_v22.json) · [Selected comparison](out/CNSELYTFHIK.json) · [Verification manifest](out/verified.json)

## Scope and evidence

All generated agent files belong under `/tmp/oro-f4-v1/v23-plan`. [candidate23.py](candidate23.py) obtains the exact v22 bytes from Git and asserts a single match for each intervention. The shared gate uses a temporary copy. [anatomy23.py](anatomy23.py) indexes definitions, callers and state access across both versions, including the nested environment. Line numbers in the before and after maps refer to different byte streams.

* [window23.py](window23.py) reuses the [pinned v20 simulation reader](../v21-plan/paid21.py). After each public response the projection selects by category, named evidence, available stock, price and requested quantity. Only the offline observer checks the selected basket against the simulator. It counts changed quantities, one approval if needed and a terminal action against 55 actions and three contacts. `proved` is the first nonterminal observation with all required public evidence and a correct projected order. `feasible` also requires sufficient actions and contacts. `early` precedes the first edit or occurs in a history without one. A word such as “feasible” makes no claim about model behavior, costs, internal reachability or the grade of an unobserved suffix.
* [detail23.py](detail23.py) holds the opening and candidate policy fixed. Its shop changes only the answer to an injected detail read. `live` returns the hidden value, `empty` omits the key in an otherwise populated detail block and `cached` flags a replay. The driver never asks the picker to use the grade. `spare` reserves two actions. `force` also spends the second-to-last action. This is a controlled intervention in the seeded picker.
* [paths23.py](paths23.py) and [reach23.py](reach23.py) stop at request divergence on the separate corpus of 74 recordings. [overlap23.py](overlap23.py) changes the environment step type or injects pending state after a response. These last two controls diagnose different paths and do not implement a receipt policy.
* [probe23.py](probe23.py) first requires v22 to reproduce all archived rows from [v22 planning](../v22-plan/out) or [v22 physical checks](../v22-build/out). It exposes two assertion failures as measured outcomes in adverse trials. The original delivery and receipt graders remain in force. Each `changes` mapping overlays the reference by case name. Wires include argument values and buyer messages. Valid outcomes in payment panels are required retransmissions. An injected edit experiment ends at its attempted next payment.
* [fresh23.py](fresh23.py) adds independent scripted scenarios. The product driver repeats an untransmitted edit proposal and credits a natural answer when it identifies a matching liner. It holds unknown, empty and extra-instruction cases for preservation. An age marker simulates an unsupported envelope. An earlier diagnostic using an impossible step zero violated the shop’s sequencing assertion and supplies no graded evidence. The consent driver checks the live basket after approval. Color compatibility and currency units are bounded fixture assumptions. [carryprice23.py](carryprice23.py) checks the broad price carry against earlier protected decisions.
* [carry23.py](carry23.py) runs 35 earlier comparisons with only the final trial replaced and verifies exact equality after replacing the trial label, SHA-256 and corresponding sizes. The older intermediate controls, including `OT` and `PR`, keep their original definitions. The reports store a digest when equal. The 36th comparison pairs timing with v22 directly, alternating order for eight measured rounds after warmup. [batch23.py](batch23.py) also runs four diagnostic reports and ten final comparisons. [controls23.py](controls23.py) runs the common checks. Timing, peer inventory and request counts are separate measurements.

## Trial labels

| Labels | Meaning |
| --- | --- |
| C, X | Enumerated extra units for a changed total, or any three-letter string. |
| N, S, U | Negative-only warnings from a replay marker or integer zero, a string third step, or a deliberately relaxed receipt. |
| E, L, R | Preserve a bound pending order across a matching edit, include the two-step prefix for N and S, or experimentally persist any new total. |
| A, D, Y, G | Drop the direct instruction check, strip a prefix, accept only the exact additional sentence, or allow an extra ending obligation. |
| T, W | Block a small set of incompatible shade claims, or reject every unequal color spelling. |
| F, J, H, I, K | Ask on short openings, extend to long ones, guard edits and checkout, narrow task context and deliver the summary, verify stock and the actual value. |
| `CNSEDGTFH`, `CNSEDTFHI` | Early combinations. The second passed retained controls before additional scenarios exposed malformed approval and incomplete pending-state coverage. |
| `CNSELYTFHIK` | Selected disposable combination. Each fresh panel must match the corresponding local unit case by case. |

## Reproduce

Run from `private/oro` at the v22 freeze with the planning files present and assertions enabled. Check saved evidence first. The remaining commands regenerate reports in place and require the original local recordings for historical replay. No network or paid call is needed. The first command compares the manifest against the files on disk. A regenerated timing or peer report needs a new manifest after review.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v23-plan
lab=/tmp/oro-f4-v1/v23-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/candidate23.py" base CNSEDTFHI CNSELYTFHIK
python3 -IB "$z/probe23.py" new-permission D G DG CNSEDGTFH > "$z/out/new-permission.json"
python3 -IB "$z/probe23.py" opening22 F FH JH CNSEDGTFH > "$z/out/opening22.json"
python3 -IB "$z/probe23.py" claims T W CNSEDGTFH > "$z/out/claims.json"
python3 -IB "$z/probe23.py" charge N S E NS NSE CNSEDGTFH > "$z/out/charge.json"
python3 -IB "$z/probe23.py" new-payments C N NS E CNSEDGTFH > "$z/out/new-payments.json"
python3 -IB "$z/probe23.py" authorization G DG CNSEDGTFH > "$z/out/authorization.json"
python3 -IB "$z/probe23.py" checkout N S E NS NSE U CNSEDGTFH > "$z/out/checkout.json"
python3 -IB "$z/probe23.py" payment NS E NSE CNSEDGTFH > "$z/out/payment.json"
python3 -IB "$z/probe23.py" opening22 FHI JHI CNSEDTFHI > "$z/out/opening-guard.json"
python3 -IB "$z/batch23.py" "$recordings" 6
for case_name in product shade consent payment
do
  python3 -IB "$z/fresh23.py" "$case_name" > "$z/out/fresh-$case_name.json"
done
for name in carryprice23 detail23 window23
do
  python3 -IB "$z/$name.py" > "$z/out/$name.json"
done
for arm in CNSEDTFHI CNSELYTFHIK
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls23.py" "$arm" static > "$z/out/originality-$arm.json"
  python3 -IB "$z/controls23.py" "$arm" scan "$recordings"
  cp "$lab/$arm-scan.json" "$z/out/gate-$arm.json"
  python3 -IB "$z/controls23.py" "$arm" history "$recordings" > "$z/out/history-$arm.json"
  for name in panels prefixes matrix interactions decisions limits trace
  do
    python3 -IB "$z/controls23.py" "$arm" "$name" "$recordings"
  done
  python3 -IB "$z/controls23.py" "$arm" collect "$recordings" > "$z/out/$arm.json"
done
python3 -IB "$z/verify.py" > "$lab/verified.json"
```

The batch accepts individual report names after the worker count. Inspect `$lab/<name>.log` on failure. [verify.py](verify.py) reconstructs the trial identifiers, dependency graph and per-case deltas. A saved report digest cannot substitute for repeating the experiment on a built file. All inspected examples are development data.
