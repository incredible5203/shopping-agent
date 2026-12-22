# v91 pre-freeze correction · Which observation can release a held line?

December 22, 2026 · [Original decision](../../update-plan-agent-v91-2026-12-22.md) · [Frozen control](../../agent_v90.py) · [Trials](replay.md) · [Action paths](out/layers.json) · [Local bindings](out/locals.csv)

## First failure

The first v91 source at `e37db4677f5c3626dd306aea73f23a89318615ee` matches KSP, 899,998 bytes, SHA-256 `37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff`. The [planned tests](../v91-plan/out/integrity.json) covered negative flags in the same object as the cart. Fresh simulated stores returned a failed outer observation carrying a valid-looking inner snapshot. The user required a particular seller or pack size. The first edit returned a different value. In a read of the held SKU the old parser replaced the envelope with the inner dictionary, discarded the failure and removed `line_hold`. A generic approval and a purchase followed. A successful wrapper with an identical inner cart must still work. Rejecting all nested results loses those purchases.

[CartLines.basket_effect](../../agent.py#L10268) reads `reply.observation`, possibly its own `observation`, then the recognized `basket`, `bag` and `cart` dictionaries. A line may also declare that it is stale or refused. [Ending.recorded](../../agent.py#L11602) checks transport and time. A fresh transport envelope makes no guarantee about the result it contains. The issue occurs after quantity, price and charge parsing, before `basket_key` is compared and before any approval. The candidate must leave the evidence held if any participating object reports a problem.

## Controlled comparison

The added study holds the store, first contradiction, question, initial inference and returned line constant within each pair. Two independent product types and tool contracts, seller and pack restrictions and 46 read variants give 184 complete visits per arm. Every arm runs through the public entry point. The experiment crosses wrapper checks W and line checks L, with and without local compaction K. The labels apply to the correction only. The flat control accepts only a direct observation. All twelve positive controls must survive. Refusal, explicit error, partial or stale data, truncation, incomplete pagination, failure and nonacceptance are varied independently at the outer, intermediate, inner and line levels. Stock, price, absent fields, replay and Boolean values remain separate controls.

| Arm | Bytes | Unsafe requests | Valid orders lost | Calls | Contacts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial KSP | 899,998 | 76 | 0 | 1,588 | 88 |
| K | 899,782 | 76 | 0 | 1,588 | 88 |
| W / KW | 900,136 / 899,920 | 32 | 0 | 1,808 | 44 |
| L / KL | 900,074 / 899,858 | 28 | 0 | 1,828 | 40 |
| WL / KWL | 900,140 / 899,924 | 0 | 0 | 1,968 | 12 |
| Drop all wrapped restorations | 900,009 | 0 | 8 | 2,008 | 4 |

All paths close in this particular comparison. The additional 380 simulated calls in KWL are five per prevented order. The flat rule loses eight valid corrections. The line-only trial also checks the final dictionary after unwrapping. It still misses warnings on earlier levels.

K shortens three local names in `Runtime.act`. It restores the original syntax tree exactly on inversion. The 62 sites include 30 uses of the edit role, 22 of the pre-call count and ten of the observation. No string, signature, external field, tool name or step alias changes. K alone and each K pair must give identical records. W keeps the traversed dictionary references until the end of one call. L tests the parsed line too. The list is local, unpersisted and never added to model context. Only an existing hold can consume it. Preserve all typed equality, current step, stock, price, duty and approval checks. No change to the initial rule or the store interface.

## Revised decision

Select KWL on top of KSP, 899,924 bytes, SHA-256 `84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387`. The recheck supersedes only the original recovery predicate, local substitutions and pin. The control file remains v90. Discard preliminary build results for acceptance. Repeat size, originality, two archive comparisons, all historical jobs and the 72 planned groups on both corrected files. Preserve every existing outcome and compare the actual read paths against the adverse study. Reject any invalid release, added authorization, lost supported purchase, unexplained cost, new open case or evidence mismatch. Revert the correction as one unit and hold the build on failure. The flat fallback is ineligible. A seller label differing in case or spacing on restoration has no verified identity equivalence in these interfaces. Keep exact typed equality pending evidence of an alias contract. Monitor recovery after removal and re-addition independently.
