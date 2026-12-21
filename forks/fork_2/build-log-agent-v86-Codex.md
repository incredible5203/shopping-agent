# fork_2 v86 build record

21 December 2026 in Berlin · U87 · [Decision](update-plan-agent-v86-Codex-2026-12-21.md) · [Verification](analysis/v86-build/README.md) · [Independent buyer tests](analysis/v86-build/orchard-results-Codex.md)

The working and distribution files match the selected trial from revision `b3acd9f1f`. They contain 899,957 bytes, SHA-256 `2570d27ed7472c04b378af9b33890de5aed220e4fc69c3611d9698df78c5da65`. The 727 added bytes leave 42 bytes below the inclusive maximum. The [generator](analysis/v86-build/implement-Codex.py) independently reverses all changes to recover frozen v85.

## Implementation and limits

A cancellation could stop payment while an edit still reached the shop. In `note_reply` a direct first reply cancelling the whole order now sets a separate edit restriction for a recognized priced hold, on the relevant question with no scheduled process or active event. The sender and delivery checks remain active during that restriction. Specific non-grant continuations preserve it. In `act` the cart guard stops the actual mutation, including a proposed repair, before tool dispatch. Clearing this extra condition grants no authority. The ordinary edit, payment, refusal, shared-tool and pending-effect checks remain. No operation direction, cart unit, buyer grant, budget, prompt, model or discovery rule changed.

## Evidence

| Local contracts | v85 | v86 | Observation |
|---|---:|---:|---|
| Cancellation and restart | 312/798 | 576/798 | 334 fewer prohibited writes and 474 fewer steps. 264 prohibited writes in 198 visits remain. |
| Wax blocks and hinges | 36/90 | 72/90 | 46 fewer writes and 66 fewer steps. |
| Quantity movements | 54/144 | 90/144 | No edit on 36 cancellations or 60 additional wording checks. |
| Weaving | 144/396 | 162/396 | 24 cancelled writes prevented. 106 prohibited payments remain. |
| Ribbons | 684/1,284 | 696/1,284 | The only changed group among the 51 earlier groups. |
| New orchard | 448/920 | 640/920 | 600 to 320 prohibited writes. All 120 correct purchases retained. |
| Primary | 7,024/7,392 | 7,024/7,392 | Every recorded effect retained. |

These populations overlap. The [prior controls](analysis/v86-plan/panels-Codex.json) cover 18,632 records, 27 decision paths, 138 mixed product cases, 74 stress cases and 14 minimal cases. Primary use remains 2,172 authorized charges, 5,056 writes, 21,334 contacts and 43,854 steps. The orchard ran in three orders per version with no lost successes, increased effort, changed questions or changed gate requests. It uses supplied interpretations. Four cases have forbidden writes hidden by the ending contents.

The [verification record](analysis/v86-build/validation-Codex.json) reconciles all 13 historical reports. The 74 recorded replays retained 51 wins, 1,392 requests and 2,569 actions. All 49 current local checks passed. Older suites still show 38/42, 1/4, 3/4, 15/25 and 5/7. The [builder](analysis/v86-build/development-Codex.json) checked 140 peers. The [team scan](analysis/v86-build/team-Codex.txt) found zero residual overlap across 158 entries.

**Local evaluation only.** Primary failures still include 184 prohibited payments, 176 missed purchases and eight repeated rejected edits. Sixteen receipt errors overlap them. The orchard still has 208 unauthorized edit visits, 40 missed purchases and 32 prohibited charges. Revert all three edits together using the preserved v85 bytes if any of the comparisons fails. No new paid evaluation, submission or wallet action.
