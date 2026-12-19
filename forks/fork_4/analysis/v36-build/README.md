# fork_4 v36 · implementation and freeze evidence

December 19, 2026. Compare the [decision](../../update-plan-agent-v36-2026-12-19.md), [planning inputs](../v36-plan/trials.json), [corrections](trials.json) and [replay instructions](replay.md). The reference is v35 at `efa64b945559316067e112cb2d933984f4e55943`. The plan is pinned at `75c4bb2f748d47d9f457138fed6312ee8362897c`. The final source revision is `99f061e78093cb66aba019f2d52727b7dfa060a7`.

## Why the first source was held

The intermediate source `480edd17a83f2301e3e368c6acb59d504e7be984` reproduced K, M and N exactly at 899,740 bytes. It was never frozen. Three findings changed the freeze decision.

* **X.** A mandatory category could itself say “No order”. Searching every string let a seven-character body pass. Inspect the first string produced by `message_args`. It inserts the selected message before required fillers and shaping preserves this order. Recheck that invariant if message construction changes.
* **Y.** The text parser could lose a supplied explicit reply requirement on an end notification. Keep the text-derived requirement and treat any supplied non-false reply flag conservatively at that stage. An explicit false cannot override a text requirement. A delivered status may only settle an informational end. Existing reply handling still applies.
* **Z.** The [first originality report](out/planned-static.json) found three unexplained function matches in the page wrappers. Share the remaining header assembly with the renderer, preserving the distinct empty cases, page order, formatting and cache changes. The separate static check and the shared builder both have to pass.

[Reproduction on 18 crossed cases per arm](out/challenge.json) varied field size, mandatory non-message metadata and the request to await a reply. The planned arm closed 16, including six clipped bodies and eight explicit reply duties. Those sets overlap. X alone left six reply errors and Y alone left three clipped endings. XY and XYZ each sent 12 intact notices and completed exactly the six supported endings. V35 sent 18 and closed none on these delivery-only observations. No arm ordered. Roll back the content guard and parser together if either check fails. For a renderer regression restore the v35 page paths and reopen capacity review. Hold the build in either event.

## What was measured

The [manifest](out/verified.json) binds physical file reads, run outputs and prior versions. [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each cover 191 jobs. These comprise 146 retained families with 18,328 overlapping observations, 34 inherited groups and 11 controls. The [source](out/controls-source.json) and [distribution](out/controls-distribution.json) controls include actual arguments, historical prefixes, cost, entry points, static checks and limits. Exact agreement on a retained defect counts as preservation only.

| Panel per path | Observation |
| --- | --- |
| [108 renderer checks](out/pages-source.json), [84 search cases](out/search-source.json), [210 product cases](out/product-source.json) | Same recorded outcomes, including the three empty-page conventions. |
| [639 race probes and 216 crossed cases](out/race-source.json), [342 layouts in three schedules](out/schedule-source.json) | Unchanged on separate, interleaved and shuffled inputs. These are offline stress cases. |
| [10,016 allocation masks](out/allocation-source.json), [972 purchase flows and 64 endings](out/action-source.json) | No infeasible allocation admitted. The legacy intersection still rejects 682 feasible masks. The 972 flows retain 968 terminals, 141 orders, four suboptimal and four insufficiently supported orders. Four one-action tails remain open. |
| [372 receipt cases](out/edge-source.json) | The 66 send-wording cases stayed unchanged. Two additional notifications closed in 66 cases and eight in a separate 240-row panel. Only a fresh compatible observation can settle the exact end duty. |
| [330 message shapes](out/shape-source.json) | V35 sent 220 messages with 140 fragments. V36 sent 160 with 80 intact short statements and zero fragments. Raw ends changed from 44 to 48. Sixteen intact ends remained, 16 received complete wording and 16 were added. Twelve prior endings based on “I” remain open. No transmission fits those one-character fields. |
| [768 new source cases](out/independent-source.json) and [768 distribution cases](out/independent-distribution.json) | 288 contact actions each, 192 short, 24 verified completions, no order or new consent. Tested different products, nested and nullable schemas, required metadata, min/max lengths, stale and malformed receipts, prior attempts, prohibited contact, reply requirements and short tails. An 11–15 character interval is a remaining gap. |

The initial challenge harness shadowed the duty override with a product. The corrected replay regenerates every arm. An early renderer comparison used a missing label and was repeated against frozen v35. Runs from a superseded source were excluded. The distribution final-questions fixture twice reported a mock inference KeyError. Instrumented and unchanged reruns on the same bytes passed with the expected digest. The exact timing or input condition for the intermittent mock error is unresolved.

## Build boundary

The [shared gate](out/gate.json) checked 450 peers. Highest unpublished structural and prompt similarities were 0.407864 and 0.756477. Both independent static reports have zero unexplained matches. The 36-case cost fixture held at 294 requests and simulated USD 0.0441. Paired median CPU and elapsed deltas were −0.051 and −3.9066 ms on source, −0.267 and −0.6797 ms on distribution. Separate limit medians were +6.5715 and −6.551 ms. No review flag fired. These noisy timings do not establish a speed gain.

The final files are 899,700 bytes, SHA-256 `debbb44331b9c4aa0e0a606f1240e9175db417bdc5ee453951774944afbf88c5`. The strict limit leaves 299 usable bytes. The one-time freeze requires committed verified inputs and a second shared gate. Keep release on hold. No paid call, practice execution, registration or submission.
