# Independent v34 post-event checks

December 18, 2026 in Berlin · [Protocol](stock-protocol-Codex.md) · [Reproducer](stock-Codex.py) · [Actions and receipts](stock-Codex.json)

**The installed pair matched the exact DCIS trial. The local differential check passed. Unauthorized actions remain.** SHA-256 `8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25`, 899,816 bytes. The disposable candidate run and the distribution run produced identical output.

The new ottoman shop actually rejected checkout for the 832-cent item, once for stock only and once with a simultaneous 1,810-cent budget revision. Both the held 1,431-cent item and 1,709-cent replacement were affordable. A separate ordinary store covered original checkout without a refusal. After scripted answers, direct purchase, automatic finish and an attempted replacement exercised real cart and checkout tools. These are controlled store tests. No planner decision or commercial inference was sampled.

| Source | Clean / 141 | Clean orders | Prohibited payment | Prohibited edit | Missing or wrong receipt | Contacts | Actions |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen v33 | 74 | 46 | 57 | 13 | 8 | 300 | 1,042 |
| Installed v34 | 103 | 46 | 30 | 8 | 8 | 300 | 1,032 |
| Persistent stop control | 112 | 33 | 6 | 2 | 21 | 300 | 1,006 |

No new fault, lost success, changed protected public trace, higher step count, increased payment or extra contact occurred with v34. All 141 paths terminated in at most 32 steps with zero inference cost. The persistent stop control lost 13 clean results and produced 17 rows with a new fault, including nine lost full renewals.

The 29 repairs comprised 18 explicit edit-only cases, six delivered preferences, three ordinary prohibitions and two revocations with a proposed switch. Of the 38 remaining failures, 18 followed repeated bans, six followed an edit-only instruction after payment authorization, six used an alternate switch instruction, six missed full restart after cancellation and two paid for a substituted item on current-item authorization. A correct payment refusal never cancels out an earlier edit.

Run from `private/oro` with the installed pair or the later immutable version at the recorded hash. When the working pair changes, omit `--installed` and supply the immutable path.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v34-build
python3 -IB "$T/stock-Codex.py" "$F/dist/agent.py" --installed | cmp - "$T/stock-Codex.json"
```
