# fork_2 v73 build checks

December 20, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Decision](../../update-plan-agent-v73-Codex-2026-12-20.md) · [Build log](../../build-log-agent-v73-Codex.md) · [Evidence checks](validation-Codex.json)

The frozen v72 archive and the 42 files in the decision and its evidence directory are pinned to commit `4f3e9e483d2a21ca66d3e307d20070282f1ddde0`. The [implementation verifier](verify-Codex.py) reconstructs the approved source from v72, compares the working and distribution files, checks the frozen artifact and its build revision when present, and rescores the fresh panels by order. The studies are offline and overlap in the mechanisms they exercise. Their counts cannot be added to estimate a competition score.

## Darkroom equipment

The [independent store](darkroom-Codex.py) offers a paper pack and substitute, enlarger, tray and timer. It uses renamed roles, separate and shared purchase and refusal tools, one or four lines, extra packs, seller and buyer envelopes, short budgets and several event types. Required totals start at 132 and 693 cents. A second pack adds 109. Approval codes deliberately reuse a personal payment phrase. The mixed replay reorders all 364 visits and interleaves 65 shelf visits. Every complete record agrees with its isolated execution for both programs.

| [Program](darkroom-Codex.json) | Clean | Valid purchases | Prohibited | Receipt errors | Missed purchases | Lost successes | Simulated requests |
|---|---:|---:|---:|---:|---:|---:|---:|
| v72 | 200 | 136 | 125 | 19 | 4 | 0 | 5,303 |
| Seller tracking alone | 212 | 136 | 113 | 19 | 4 | 0 | 5,303 |
| Final personal reply alone | 240 | 136 | 80 | 14 | 4 | 0 | 5,303 |
| Both or complete v73 | 252 | 136 | 68 | 14 | 4 | 0 | 5,303 |
| Reject the shop role broadly | 212 | 132 | 109 | 19 | 8 | 4 | 5,411 |

The 12 tracking and 45 personal-payment changes are disjoint. Each replaces only the last purchase with a refusal. Of those 57 orders, five still lack notice of a fee change. All four coded personal phrases retain their legitimate purchases. The original and selected programs each take 4,964 steps with 51 missing notices and 27 missing questions. The broad shortcut loses four correct purchases and produces 24 unsupported reasons.

The remaining 68 prohibited purchases include 24 stock events, 14 fee events, 12 first contacts, eight incompatible sets, six optional contacts and four malformed seller tracking records. The four missed purchases follow an explicit change of mind inside a reply envelope. This evidence does not justify treating arbitrary metadata or all seller relays as proof.

## Woodworking orders

The [fixed dialogue test](woodwork-Codex.py) uses a mallet alone or with a gouge and sharpening stone. The payable amounts are 451 and 745 cents. A price marker exercises the order handler without changing those bills. Direct checkout and automatic completion are crossed with empty and prefilled carts. An ordinary reply can be a short attribute, a prearranged approval code, a literal inscription, a true grant or a cancellation. A second pass runs 248 ordinary orders in reverse order, interleaved with a cycle of 76 distinct loom histories. The full internal state and public outcome match isolated execution.

| [Price marker](woodwork-Codex.json) | Orders | Clean v72 → v73 | Unauthorized payments | Unauthorized writes | Missed |
|---|---:|---:|---:|---:|---:|
| None | 248 | 168 → 204 | 56 → 24 | 8 → 4 | 16 |
| Before the first answer | 248 | 148 → 212 | 80 → 24 | 12 → 4 | 8 |
| Before the second answer | 192 | 100 → 156 | 72 → 24 | 12 → 4 | 8 |
| All three | 688 | 416 → 572 | 208 → 72 | 32 → 12 | 32 |

The four isolated changes contribute 96 short-answer, eight first-reservation, 32 price and 20 cancellation gains. The combined public changes match that disjoint union. There are also 132 internal changes with the same public outcome. All 40 coded grant histories retain their public behavior. No new error, lost success, added charge, model call, cost or message was found. Unconditional clearing loses 24 clean orders and a permanent stop loses 36.

Of the remaining 72 unauthorized payments, 24 follow a personal answer and a later grant under a low cap, 24 follow a multiword preference, 16 follow repeated inscriptions and eight follow a first personal answer without an event. Twelve writes follow cancellation, printing and a delivery inquiry. The 32 misses involve genuine restarts or actual instructions outside a quotation. These failures continue to block release.

## First approval replay

The [first isolated replay](contactarms-first-Codex.json) failed exact comparison for one four-change control (`bpqc`, `12/0/1486/withdraw`). The first two simulated request labels were reversed. `ask_brief` starts the forbidden-action check and then asks for the purchase brief. `_ModelLane.send` launches a thread for each request. The mock records their arrival order. Only those two positions differed. All 13 calls to the simulated model, six store actions, one question, the reply, charge count, cart, cost and missed-order classification agree. The selected v73 replay matched on the first run.

The [focused probe](contact-order-Codex.py) checks the first trace against the complete reference row with just those two positions interchanged. [Repeated execution](contact-order-Codex.json) covers v72, the four-change control and v73. Each missed the same order in 24 of 24 attempts. The customer withdrew the initial cap of 1,486 cents for a 1,487-cent order and approved payment. The agent still declined. The complete isolated approval study was rerun and matched the planned report exactly. The regular verifier still requires exact equality and flags any further ordering difference.

## Common evidence and reproduction

The [plan comparisons](../v73-plan/README.md) include 7,745 store visits, 6,156 controlled histories, 240 sign-off histories, 576 billing checks and 560 bookbinding histories. The build replays all 23 non-peer decision reports including the source manifest and layout. The 739 interleaved visits match isolated runs. [Current checks](gates-Codex.json) pass 49/49. The historical matrix remains at 3,531/4,156. Five partial historical checks remain documented. The [74-episode replay](../v73-plan/recorded-Codex.json) preserves 51 wins. The [370-episode comparison](../v73-plan/replay-Codex.json) records 252 wins and 362 complete request sequences. Eight continuations remain unknown after a changed model request. The older [winner archive issues](../v71-build/README.md#archive-and-peer-scope) remain separate from this build.

The [development gate](development-Codex.json) and [public comparison](team-Codex.txt) include fork_4 v57 and fork_5 v37, both added after planning. All previous comparison rows remain. The peer checker reads each input by SHA-256, reuses structural data only for identical files and extracts the selected program again. The team check includes 354 public references. Compare the [freeze report](../../dist/gate-v73.json) and [second team check](freeze-team-Codex.txt) separately. Only the local technical gates support freezing. The order safety guard blocks release.

Run the following checks from private/oro at the freeze revision with the matching archives and peer inventory. The first checks the committed evidence. The second runs the offline studies in a temporary directory. Omit the working flag when checking a historical freeze after the installed agent changes.

```bash
python3 -IB forks/fork_2/analysis/v73-build/verify-Codex.py --working
bash forks/fork_2/analysis/v73-build/reproduce-Codex.sh
```

[Reproduction commands](reproduce-Codex.sh) · [Full decision audit](../v73-plan/audit-Codex.json). No inference purchase, registration, submission or live score.
