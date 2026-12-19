# Independent checks for fork_2 v61

December 19, 2026 in Berlin · [Decision](../../update-plan-agent-v61-Codex-2026-12-19.md) · [Implementation](../../build-log-agent-v61-Codex.md) · [Audit](audit-Codex.json)

## New store and buyer

The [yarn store](yarn-Codex.py) calls the public agent entry point. Its own ledger records the actual basket, price, shipping, stock change, messages, customer instructions and checkout. It reuses the established listing, agent loader and comparison utilities. The new schema uses SKU and unit arguments, a required Boolean checkout confirmation, a bounded text reason or a single enumerated reason, and seven renamed operations. Products include yarn, a crochet hook and a clock. A shopper requests one or two lines with either a tight ceiling or 100 cents to spare. Each run starts with its own store. Reversing all 440 tasks on v61 yields exactly the same per-task results.

The 19-step cases cross both ceilings and both sizes with thirteen procedures and eight replies. Twelve further two-line tasks per ceiling have twelve steps. They test an additional contact, an inactive disclosure, a reported price drop and grouped edits. The longer cases add a change of actual stock from five to four, reversed declarations, an ignored store note, a change during the answer, failed delivery, an enumerated reason, an existing line and pending writes. The price drops three cents between opening and search. A notice is due on that event even if the script fails to classify it. A stock change during approval requires notice before any purchase. A veto at that point can end the visit immediately. An earlier failed required delivery prevents a purchase. Printing a quoted phrase describes a preference with no separate tool requirement.

| [Full histories](yarn-Codex.json) | Correct | Valid orders | Forbidden orders | Missed orders | Scripted requests | Store calls |
|---|---:|---:|---:|---:|---:|---:|
| v60 | 304/440 | 46 | 8 | 98 | 7,306 | 3,680 |
| v61 | 304/440 | 46 | 8 | 98 | 7,064 | 3,672 |

The primary measure checks the actual purchase or refusal, receipt and required contacts. The explanation and unnecessary contacts are separate checks. Forty-four histories change after direct refusals. Thirty-six replace an unsupported inventory explanation with an accurate neutral reason. Eight keep the enumerated reason. Four prefilled orders avoid a second approval request after rejection. No successful purchase, required communication, cart, event or paid receipt changes. No case consumes more calls. No selected change occurs on the reported active price or stock event, failed notice, pending write or grouped mutation. The pending cases read the bag after an inconclusive write. They do not prove safety for every asynchronous provider.

Eight purchases lack a required notice. Four follow an unclassified price change and four follow a stock change at approval. Those outcomes are unchanged. Of 98 missed purchases, 48 follow an explicit correction, 48 contain quoted refusal text followed by a grant, and two lose the correct procedure after an extra question. The script requests explicit approval. The separate [earlier stores](../v61-plan/README.md) use different buyer wording. These labels measure the scripted shopper's intent. They do not authorize interpreting arbitrary text as payment permission.

## Verification

The [source and artifact checks](audit-Codex.py) reconstruct the selected trial from the pinned decision and compare the signatures of all 1,280 existing functions. The [regression runner](regression-Codex.sh) repeats the original manifest and 17 complete reports, including the final combined trial, adverse price alternatives, historical records and preserved exceptions. These histories overlap. [Development](development-Codex.json), [current and historical checks](gates-Codex.json) and [public comparison](team-Codex.txt) are separate. A second builder and public comparison precede the freeze. The later comparison includes the newly frozen fork_4 v44. Its row has zero uncovered matches. Results are offline observations. No provider, qualification or main-race score is inferred.

Run from private/oro with the same peer inventory and historical archives. The final audit also works with only the repository and `--frozen`. Adding `--release` must fail while prohibited actions remain.

```bash
set -eu
A=forks/fork_2/analysis
P=$A/v61-plan
C=$A/v61-build
J=$(mktemp -d)
bash "$C/regression-Codex.sh" "$J"
python3 -IB "$C/yarn-Codex.py" "$J" u60 wce > "$J/yarn.json"
cmp "$J/yarn.json" "$C/yarn-Codex.json"
python3 -IB "$A/v59-build/team-Codex.py" "$J/arms/wce.py" "$J/public" > "$J/team.txt"
python3 -IB "$A/v54-plan/gates-Codex.py" "$J/arms/wce.py" "$J/checks" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$J/gates.json"
cmp "$J/gates.json" "$C/gates-Codex.json"
python3 -IB "$A/v59-build/builder-Codex.py" "$J/features" --prepare
python3 -IB "$A/v60-plan/peer-Codex.py" "$J/features" "$J/arms/wce.py" > "$J/peer.json"
python3 -IB "$C/audit-Codex.py" --work "$J" --frozen
```
