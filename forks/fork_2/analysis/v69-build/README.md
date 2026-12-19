# Independent checks for fork_2 v69

December 19, 2026 in Berlin · [Decision](../../update-plan-agent-v69-Codex-2026-12-19.md) · [Protocol](protocol-Codex.md) · [Build log](../../build-log-agent-v69-Codex.md) · [Verification](validation-Codex.json)

## Fountain components

The [new fixture](fountain-Codex.py) uses the [existing store simulator](../v67-build/travel-Codex.py) with new catalog entries, prices, tools, contracts and response formats. One cartridge pack costs 85 cents delivered. The four-line set with a pump, hose and coupler costs 693 cents delivered, plus 62 for a repeated pack. These are the original offers. A later fee can change the bill. The 332 visits include one or multiple sellers, a series mismatch, an adapter, changes in stock and price, pending and prefilled carts, a shared ending tool, a failed contact or merchant message, 18 and 27 steps, source tags, conflicting answers, explicitly equivalent apostrophes, method changes and a renewed approval.

| Program | Correct | Valid purchases | Prohibited purchases | Misses | Gains | Lost successes |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v68 | 132 | 102 | 176 | 12 | 0 | 0 |
| v69 | 221 | 102 | 87 | 12 | 89 | 0 |
| Delay substring | 175 | 60 | 91 | 54 | 85 | 42 |
| Reject all shop wrappers | 144 | 98 | 160 | 16 | 16 | 4 |
| Combined change with literal code comparison | 219 | 100 | 87 | 14 | 89 | 2 |

In the [visit histories](fountain-Codex.json), reconstruct a program by applying its changes to `programs.u68.changes`. Of the 89 gains, 44 involve a single line and 45 involve four. Eight address opposite answer fields in two insertion orders and 81 address payment delays. Every v69 gain preserves the prefix and ends in refusal with no bill or attempted charge. Both versions use 4,913 simulated model requests and 4,624 store steps. The overly broad sender rule uses 90 additional requests and gives 20 false reasons. Reordered execution for both versions interleaves 65 [shelving](../v68-plan/shelves-Codex.py) visits with the fountain visits. Each history must agree with the corresponding isolated execution. This is a carryover check on the same loaded program.

## Cart authorization

The [cart fixture](orders-Codex.py) fixes the proposed goods while varying customer rights. Each of 24 conversations crosses one or three lines, empty or prefilled cart and direct or automatic completion. The second run injects a price event before the first reply. This exposes timing effects independently of how often the store produces such an event. The [results](orders-Codex.json) contain the initial state, each response, resulting rights, actual calls, attempts, bills and errors.

| 192 visits per group | Correct | Unauthorized edits | Unauthorized payments | Missed purchases |
|---|---:|---:|---:|---:|
| Ordinary, v68 | 108 | 20 | 56 | 8 |
| Ordinary, v69 | 164 | 12 | 8 | 8 |
| Early price event, v68 | 92 | 20 | 72 | 8 |
| Early price event, v69 | 116 | 20 | 48 | 8 |

In the ordinary run, preserving the hold and limit accounts for 48 additional correct conclusions and retaining the stop accounts for eight more. The early event removes the second gain and reduces the first to 24. Maintaining a restriction after every question loses 12 earlier successes in the ordinary run and eight with the event. With one pump, 438 cents plus 71 cents in fees gives a bill of 509. Under the early marker, a grant after a delivery question can lose the 508-cent limit. A 509-cent limit should still allow the payment. The paired cases require opposite outcomes. A successful refusal can coexist with an unauthorized write. The verifier checks the actual cart, write history and every public difference. It checks hidden changes separately from gains.

## Reproduction

The [decision program generator](../v69-plan/trials-Codex.py) accepts a fresh temporary directory. From `private/oro` run the [decision reproduction procedure](../v69-plan/reproduce-Codex.sh) using its decision checkout, archives and contemporaneous peers for the historical comparison. The build rechecks the selected studies and keeps rejected decision experiments as historical controls. Run both new fixtures against the regenerated directory. Each writes JSON on stdout and progress on stderr. The [verifier](verify-Codex.py) accepts that directory as its first argument for a complete comparison of the 26 regenerated reports. Without the directory it verifies the saved reports, decision files and selected bytes. Add `--working` while the working version is v69.

The [installed gate](development-Codex.json), [current and historical checks](gates-Codex.json) and [independent team comparison](team-Codex.txt) are separate from the behavioral checks. The local gate does not establish a race score. Both studies retain prohibited payments. The cart study also retains unauthorized changes.
