# fork_2 v93 build record

21 December 2026 in Berlin · [Decision](update-plan-agent-v93-Codex-2026-12-21.md) · [Verification and reproduction](analysis/v93-build/README.md) · [Water supply counter](analysis/v93-build/filters-results-Codex.md)

The [reply handler](agent.py#L8196) now distinguishes permission to pay for current contents from permission to change the cart. For a supported first buyer answer, it pauses edits and preserves the strictest applicable limit. The final amount check still includes the observed fees. A ready basket can be purchased under the limit. A missing line cannot be added using that permission. The [48 state traces](analysis/v93-build/execution-Codex.json) include literal wording, unknown senders, failed delivery, zero and strict equality.

Sharing 236 calls to the standard search function saves 913 bytes. The behavioral change uses 737. Source, distribution and selected trial are identical at 899,735 bytes, SHA-256 `e8c0894680d649aa424eebbe171a8e832c500e3499890788caaf020ae27bf314`. This leaves 264 usable bytes below 900,000. The [generator](analysis/v93-build/implement-Codex.py) recovers the prior source and syntax tree in reverse.

| Local buyer contracts | v92 | v93 | Previously correct outcomes lost |
|---|---:|---:|---:|
| Independent water supply counter | 992 / 3,168 | 2,080 / 3,168 | 0 |
| Lighting | 1,904 / 2,400 | 2,208 / 2,400 | 0 |
| Boundary conditions | 608 / 1,536 | 1,360 / 1,536 | 0 |
| Recorder kits | 520 / 1,056 | 736 / 1,056 | 0 |
| Stationery | 3,936 / 4,160 | 4,096 / 4,160 | 0 |
| Print studio | 2,168 / 2,544 | 2,208 / 2,544 | 0 |
| Field supplies | 2,832 / 3,072 | 2,880 / 3,072 | 0 |
| Approval and price scope | 644 / 768 | 644 / 768 | 0 |
| Follow-up histories | 448 / 480 | 448 / 480 | 0 |
| Currency and withdrawal | 576 / 576 | 576 / 576 | 0 |
| Equivalent wording | 352 / 352 | 352 / 352 | 0 |
| Broad primary comparison | 7,024 / 7,392 | 7,024 / 7,392 | 0 |

The [ten prior panels](analysis/v93-plan/README.md) reproduce their complete paired results. The water supply counter retains all 960 legitimate sales and prevents 992 forbidden charges. It also exposes 848 additional internal proposals, 1,088 remaining prohibited payments and 480 visits with unauthorized edits. The shop received 1,456 fewer physical actions. The broad comparison retains 184 unauthorized payments, 176 missed purchases and eight repeated rejected writes. Panels share harnesses and control cases. Their results cannot be combined into an estimated race score.

The [common build](analysis/v93-build/development-Codex.json) compares 150 artifacts. [Historical verification](analysis/v93-build/validation-Codex.json) retains 49 passing current checks, 13 reconciled result collections and five older incomplete check groups. The latter include an inherited 38/42 result with a failing exit. The broad job stopped after writing all 71 results. Their digests were individually confirmed and the panel validation and reconciliation were rerun. [Team comparison](analysis/v93-build/team-Codex.txt) reports zero additional overlap under the recorded test. There was no paid evaluation, public submission or remote purchase.
