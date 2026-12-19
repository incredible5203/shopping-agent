# Independent checks for fork_2 v62

December 19, 2026 in Berlin · [Decision](../../update-plan-agent-v62-Codex-2026-12-19.md) · [Implementation](../../build-log-agent-v62-Codex.md) · [Audit](audit-Codex.json)

## Hardware store

The [new shop](hardware-Codex.py) calls the public entry point and keeps its own basket, event, delivery, authorization, price and order ledgers. It borrows the loader, listing constructor and comparison utilities. Seven renamed operations require SKU, pack count, a confirmation Boolean or a constrained ending. The catalogue has screws, anchors and drivers from two sellers. Matched visits change the seller or substitute an equal-price SKU in the catalogue. The two-pack case starts with one pack in the basket. Neither twin requires choosing between indistinguishable offers in the same visit.

The first 272 histories cross one and three lines with 17 procedures and eight responses at 22 steps. Six more ask about finish. Eighteen vary the horizon between 13 and 16 steps. The [second panel](horizons-Codex.py) fixes three lines and 14 steps for all 18 procedures across a grant and two vetoes. AM reproduces every history in a different order. The second panel also interleaves 54 one-line visits. The 34 [instrumented runs](path-Codex.py) match their uninstrumented [histories](path-Codex.json).

A five-cent drop, one less unit in stock or both can trigger a demand for a total. A new revision during disclosure or approval requires a fresh disclosure before purchase. A refusal can end immediately. The oracle checks actual contact order, delivery, exact amount including 38 cents shipping, approval question on a complete cart, purchase and receipt. The failed-notice scenario disallows purchase. A store rejecting the first order does not require the buyer to retry. The amended and quoted answers explicitly end with a grant. A seller or unsent answer cannot authorize payment. A request to ask about finish is a separate control. Its question has the same internal test label as the payment question.

| Offline panel | Correct | Valid orders | Prohibited charges | Missed orders | Model requests | Store operations | Store requests |
|---|---:|---:|---:|---:|---:|---:|---:|
| [296 histories](hardware-Codex.json), v61 | 172 | 64 | 74 | 16 | 4,653 | 3,499 | 3,238 |
| Same tasks, v62 | 220 | 64 | 26 | 16 | 4,601 | 3,499 | 3,238 |
| [54 histories](horizons-Codex.json), v61 | 21 | 9 | 21 | 4 | 874 | 595 | 589 |
| Same tasks, v62 | 39 | 9 | 3 | 4 | 854 | 595 | 589 |

The first panel contains 48 newly correct refusals and four finish-question controls that save one scripted request each while already ending safely. The second contains 18 and two respectively. No changed case adds a store request, paid receipt or cart change. The two arms retaining the approval check without the new refusal marker agree here. [Sewing](../v62-plan/sewing-Codex.json) distinguishes them. The marker is needed to prevent two extra-work cases and two inaccurate reasons.

The first draft of the fixture expected one action in every request. It failed on batched offer reads, and agent recovery made some failures look like missing approvals. We discarded those measurements. The final transport accepts single actions and grouped reads, accounts for each packet and step, and asserts any caught mock error outside the agent. Grouped reads occur in 140 and six histories respectively. The 26 remaining charges break down into ten unclassified events, ten events during approval and six second revisions during disclosure. The second panel has one of each. The 16 missed orders in the first panel include eight with a spare message, three pending updates, three prefilled baskets and two finish questions. Failure counts overlap. They measure scripted histories, with no estimate of live performance.

## Verification

The [audit](audit-Codex.py) pins 35 decision and archive files and verifies all 1,281 function signatures. The [runner](regression-Codex.sh) repeats the original manifest and 15 complete reports. [Development](development-Codex.json), [current and historical cases](gates-Codex.json) and [public comparison](team-Codex.txt) are separate. The freeze repeats the builder and public check. Run from private/oro with the same archives and peer inventory. The repository-only check is `python3 -IB forks/fork_2/analysis/v62-build/audit-Codex.py --frozen`. Adding `--release` must fail.

```bash
set -eu
A=forks/fork_2/analysis
C=$A/v62-build
J=$(mktemp -d)
bash "$C/regression-Codex.sh" "$J"
python3 -IB "$C/hardware-Codex.py" "$J" u61 a m am > "$J/hardware.json"
python3 -IB "$C/horizons-Codex.py" "$J" > "$J/horizons.json"
python3 -IB "$C/path-Codex.py" "$J" > "$J/path.json"
for name in hardware horizons path
do
    cmp "$J/$name.json" "$C/$name-Codex.json"
done
python3 -IB "$A/v59-build/team-Codex.py" "$J/arms/am.py" "$J/public" > "$J/team.txt"
python3 -IB "$A/v54-plan/gates-Codex.py" "$J/arms/am.py" "$J/checks" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$J/gates.json"
cmp "$J/gates.json" "$C/gates-Codex.json"
python3 -IB "$A/v59-build/builder-Codex.py" "$J/features" --prepare
python3 -IB "$A/v60-plan/peer-Codex.py" "$J/features" "$J/arms/am.py" > "$J/peer.json"
python3 -IB "$C/audit-Codex.py" --work "$J" --frozen
```
