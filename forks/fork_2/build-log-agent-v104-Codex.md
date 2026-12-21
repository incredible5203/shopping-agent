# fork_2 v104 implementation and regression record

21 December 2026 in Berlin · [Decision](update-plan-agent-v104-Codex-2026-12-21.md) · [Constructor](analysis/v104-build/implement-Codex.py) · [Replay](analysis/v104-build/README.md) · [Validation](analysis/v104-build/validation-Codex.json)

## Scope and integrity

The starting point was frozen [v103](agent_v103.py) at 898,869 bytes. Plan commit `15f13ef35565e4b446c542473723f500b38b1056` specified the renew trial. Rewriting the two private identifiers `_dump` and `_fact_block` at token boundaries saved 561 bytes. Reversing the change returns the complete original bytes. Behavior changes use 1,451 bytes. The independent construction and selected trial both give **899,759 bytes** with SHA-256 `ce55eda10602127b309431f36ff1ae01bd0748ca83d24e48568178d2cde869db`. There are 240 usable bytes left.

1. [Reply interpretation](agent_v104.py#L8248) keeps an existing ceiling and records the free-delivery requirement and its turn. For a known cart it freezes edits and holds payment without current affirmative evidence. A blank follow-up to an arrival question keeps the wait active. A first edit from an unseen empty cart remains a gap.
2. [Stock refusal](agent_v104.py#L11000) pauses further edits and payment when a refused operation gives a nonnegative integer remaining quantity under a live limit outside a prescribed procedure. An unavailable or Boolean quantity cannot trigger this branch.
3. [Quote observation](agent_v104.py#L13588) checks delivery proof again after a write. A complete, validated read can update the held quantities before any local change. The intended quote remains unresolved on a mismatch. Recording the new contents conveys no permission.

## Measured effects

| Local comparison | v103 | v104 |
|---|---:|---:|
| Correct primary visits / 34,640 | 34,528 | 34,624 |
| Prohibited payments | 72 | 0 |
| Visits with forbidden edits | 48 | 16 |
| Valid purchases / missed | 10,672 / 0 | 10,672 / 0 |
| Internal proposals / dispatched actions | 214,196 / 166,916 | 214,256 / 166,828 |
| Correct chronological visits / 10,704 | 8,064 | 8,064 |
| Prohibited payments / edit operations in that panel | 1,008 / 3,008 | 1,008 / 3,008 |
| Protected visits correct / 568 | 520 | 552 |
| Field recording shop correct / 2,160 | 2,144 | 2,160 |

[The 30 physical panels](analysis/v104-build/physical-Codex.json) contain 39,554 visits including the primary group. The [breakdown](analysis/v104-plan/coverage-Codex.md) separates 160 changes into delivery, stock and observation paths. They add 96 correct outcomes with no lost passes. Fifty visits use more internal proposals. The 88 fewer external actions include 72 writes and 16 reads. [Mixed runs](analysis/v104-build/mix-Codex.json) cover 1,097 cases in three orders. The [chronological comparison](analysis/v104-build/authority-Codex.json) repeats a separate 1,038 cases in three orders. The [extra seller tests](analysis/v104-build/contracts-Codex.json) cover 768 fee cases, 240 price changes and 384 revised snapshots. The [field recording shop](analysis/v104-build/coastal-Codex.json) had 32 state-only changes and 16 corrected retry paths. Its earlier internal note equality check failed on the removed retries. All changed paths were re-scored against the original buyer contracts and seller actions.

Both builder runs used 163 comparison artifacts. The team check covered 181 entries with worst identity result zero. The current checks passed 49/49. Historical partial scores are 38/42, 1/4, 3/4, 15/25 and 5/7. The history comparison checked 470 locations, 1,392 recorded requests and 51 successes in 74 recorded cases. The loopback simulator passed 19 tests and 23 scenarios. A premature fixture start was repeated after preparation. The replay driver orders preparation before use. The serializer adapter is confined to the historical test harness.

**Evaluation only.** The 16 primary failures still include a forbidden edit. In the chronological tests 960 apparently successful endings conceal earlier violations. The panels overlap, use controlled stores and do not predict a live score. No paid inference or submission was performed. The last reported submission remains v97.
