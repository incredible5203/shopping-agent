# Evidence for the fork_4 v43 decision

December 19, 2026 · [Decision and cause analysis](../../update-plan-agent-v43-2026-12-19.md) · [Frozen v42](../../agent_v42.json) · [Run instructions](replay.md) · [Manifest](out/verified.json)

The frozen program stays in place. The candidate selected for later implementation is KVF, SHA-256 `c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad`. It checks the order state across the question and its response. There is no live performance estimate.

## How to inspect the decision

| Question | Saved evidence |
| --- | --- |
| Which code was measured? | [Reference and nine candidate sizes](out/capacity.json), [static checks](out/origin-KVF.json) and [public comparison](out/scan-KVF.json). |
| Where do unresolved histories stop? | [132 return traces](out/anatomy.json), [540 task classifications and 816 mixtures](out/coverage.json), [ordinary and direct comparisons](out/history-KVF.json) and [74 prior request sequences](out/receipts-KVF.json). |
| Which positives are safe? | Compare [frozen](out/fault-base.json), [key alone](out/fault-K.json), [whole rows](out/fault-KVB.json), [wide delivery veto](out/fault-RSKVB.json) and [selected](out/fault-KVF.json). The same nine baskets face 44 conditions. Grant-only rows are marked with `commit=false`. |
| What changes after the reply? | Compare [frozen](out/boundary-base.json), [whole rows](out/boundary-KVB.json) and [material fields](out/boundary-KVF.json) across 252 conditions each. The [repetition map](out/permutations.json) isolates nested ordering and changes on the last line. |
| Are amount, intent and permission equivalent? | [Wording](out/syntax-KVF.json), [v42 physical quotations](../v42-build/out/freshquote-source.json), [nine prior route maps](out/routes-KVF.json) and [nine continuity panels](out/continuity-KVF.json). |
| Why reject the broad veto? | [Original job results](out/jobs-RSKVB.json), [14 paired maps](out/disputed.json) and [two separate suites](out/legacy.json). These changed inputs are not removed from the comparison. |
| What if selection begins earlier? | [First edit](out/early.json), [no further reads](out/cache.json), [frozen execution](out/dispatch-base.json), [trial execution](out/dispatch-KVF.json) and [200 interruptions and controls](out/interrupt-KVF.json). These are separate simulator branches. |
| Did the retained checks change? | [191 jobs](out/jobs-KVF.json) and [45 detailed comparisons](out/controls-KVF.json). [The whole-row alternative](out/jobs-KVB.json) explains why passing this suite alone is insufficient. |

The first two shell blocks verify stored evidence without rebuilding the candidate files. Regeneration needs the pinned local inputs and archived request records. All candidate programs live under a temporary directory. Historical panel names designate fixtures. Grouped repeats, mixtures and overlapping stress panels do not enlarge the task denominator. All inspected examples are development inputs. Reserve fresh independent checks for the next physical build.
