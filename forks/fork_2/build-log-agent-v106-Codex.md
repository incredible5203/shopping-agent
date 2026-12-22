# fork_2 v106 implementation and regression record

22 December 2026 in Berlin · [Revised decision](update-plan-agent-v106-Codex-2026-12-22.md) · [Construction](analysis/v106-build/implement-Codex.py) · [Validation](analysis/v106-build/validation-Codex.json) · [Reproduction](analysis/v106-build/README.md)

## Implementation

When a buyer limits checkout to the current contents and then confirms an amount, [note_reply](agent_v106.py#L8214) keeps the first cart revision and a detached quantity map. Repeating the amount cannot absorb a later edit. An eligible whole-message grant to change the goods can now retire that reference after an intervening reply. A preparation-only grant retains the payment wait and the amount comparison. Quoted wording on a label, sign, card or tag is treated as text within the bounded follow-up context. [purchase_hold](agent_v106.py#L12974) refuses payment when the protected quantities or revision have changed. The cart dispatcher, merchant schema, model instructions and ranking are unchanged.

[The revised selection](analysis/v106-plan/recheck/verified-Codex.json) pins the decision from commit b6c152176. Starting at 899,790 bytes, three reversible private helper substitutions recover 417 bytes. The two method changes use 534 bytes, yielding **899,907 bytes** and 92 bytes of usable room. The digest is `cb5cc75c338683b174f90f2c8bf77f1965cb3178d4690e59071d1851da3ee197`. Reversing the helper spellings and comparing the remaining syntax trees checked the scope. The isolated name changes preserved 1,522 focused and 4,032 additional observations.

## Results and limitations

| Local measure | v105 | v106 |
|---|---:|---:|
| Primary correct / 34,640 | 34,624 | 34,624 |
| Primary valid purchases / missed | 10,672 / 0 | 10,672 / 0 |
| Primary prohibited payments / visits with prohibited writes | 0 / 16 | 0 / 16 |
| Chronological correct / 10,704 | 8,208 | 8,208 |
| Chronological forbidden payments / edit operations | 864 / 2,816 | 0 / 2,816 |
| Chronological internal proposals / seller calls | 88,258 / 74,824 | 89,266 / 74,824 |
| Protected correct / 568 | 552 | 552 |
| Interrupted dialogue correct / 2,304 | 960 | 960 |
| Prohibited payments in interrupted dialogues | 576 | 0 |
| Restricted or invalid authority correct / 1,728 | 384 | 768 |
| Prohibited payments on that restricted panel | 1,008 | 0 |

All 39,554 [shop observations](analysis/v106-build/physical-Codex.json) agree with v105. The [chronology comparison](analysis/v106-build/authority-Codex.json) changes 1,152 histories, including 864 different seller action sequences. All prevented payments in that panel follow earlier forbidden writes. This explains the unchanged number of fully compliant visits. There are still 336 missed sales, 24 unfinished visits, and 960 apparently successful endings concealing an earlier violation. Counts from different panels overlap.

[The additional checks](analysis/v106-build/contracts-Codex.json) preserve the 1,536 intended purchases in interrupted dialogues. The first serial focused run reported a discrepancy confined to the internal attempts of one staged bad-total refusal. The case agreed on three isolated retries and the complete 1,522-case suite agreed with the original digest in all three orders, including the original grouped order. No expectation was changed. The transient cause remains unconfirmed. The [mixed shop timings](analysis/v106-build/mix-Codex.json) are local measurements.

The common checks compared 165 sources. The team check reported zero as the worst result across 182 entries. All 49 current independent tests passed. Five older incomplete suites remain separately recorded. The simulator passed 19 tests and 23 scenarios. All 470 recorded state locations and 13 retained groups reconcile. Recorded inference covers 74 cases and 1,392 requests with 51 wins. These results establish local behavior on the cited inputs. No paid, qualifying or main-race run or submission took place.
