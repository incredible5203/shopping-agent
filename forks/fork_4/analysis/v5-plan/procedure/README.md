# Repeated order permission · December 17, 2026

**Defer the count changes.** Every tested rule lost at least one valid order on both direct checkout and fallback. [The probe](probe.py) reconstructs v4 from `be67e48d5ebd6a37720133b72833c694686e512b`, SHA-256 `07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f`. All variants use disposable copies. [The observations](results.json) include baseline actions, changes, per-turn state and five extra gate trials for each version.

## First error and shared state

The shopper requests two separate approvals. With one mug at 9 USD, one valid ordinary affirmative reply sets [the consent key](../../../agent.py#L9988). The [duty reader](../../../agent.py#L9995) removes a permission-like step when that key matches, including a two-reply step. The same key can also clear both order permission and a separate delivery-date approval. The latter case has two pending steps before the reply and zero after it. Both [ordinary dispatch](../../../agent.py#L2077) and [bare finish](../../../agent.py#L11897) can send checkout. The seeded reproduction requires zero model calls. The basket and currency are valid. A different price or spending cap changes the key, yet one new approval still clears a two-reply duty on v4. One permission for a simple order, and a total notice followed by one permission, are valid uses of these paths.

An unrelated question or a wrong-price answer can consume a contact without authorizing the order. The model's process description can overstate the number of approvals required. It can also omit a duty in the original request. The discrepancy controls deliberately inject such process descriptions. Their prevalence is unknown. A search for the step text anywhere in the request also matches a discarded instruction quoted by the shopper.

## Fixed comparisons

Each arm runs 54 seeded situations twice, once on each route. All have a fixed scripted question sequence and the minimum number of shopper contacts needed for that sequence. Price, spending and stock changes are injected state transitions. A pass compares actual order transmission to the permission expected from the shopper. Withholding checkout on the direct route can leave the episode open. A fallback decline only records an exit. Neither establishes that the shopping task warranted refusal.

| Arm | Additional bytes | Pass / 108 | Gains | Lost valid orders | Unsafe orders |
| --- | ---: | ---: | ---: | ---: | ---: |
| v4 | 0 | 54 | 0 | 0 | 52 |
| Count all contacts for multi-message steps | 39 | 62 | 14 | 6 | 38 |
| Require consecutive valid grants for multi-message steps | 104 | 88 | 44 | 10 | 8 |
| Count all contacts for explicit double approval | 206 | 60 | 10 | 4 | 42 |
| Require two matching grants for explicit double approval | 271 | 88 | 38 | 4 | 14 |
| Also require step text in the original request | 312 | 90 | 38 | 2 | 14 |

The broad grant rule blocks a real total notice or warranty disclosure followed by one valid approval. The narrower grant rule detects an explicit demand for two approvals, even with an unrelated contact between them. It misses other wording, compound instructions and separate approval topics. Each arm leaves the scripted contact counts unchanged. All added variants exceed the strict byte limit on the unshared v4 base.

In five further [gate](../../../agent.py#L16596) trials v4 paid after one affirmative reply. The explicit two-grant trial asked again and paid after a second approval, or declined after a denial. With no model credit, no contact or only one action left it withheld checkout and the test invoked fallback. All five finished. The exhausted-contact and last-action cases each used an extra scripted model request even though no second question could be sent. Each such request costs 150 simulated microdollars. These checks cover bounded gate recovery and actual store calls in memory.

Keep the existing gate for this update and retain the safety hold. Investigate separate evidence for the subject of each obligation, confirmation of active shopper instructions, the corresponding order revision and actual accepted replies. Audit message reserves, duplicate asks and termination with no resources before revisiting. Restore both the grant writer and the duty reader together if a required approval bypasses verification or a prior valid order is lost.

From `private/oro` with CPython 3.12, Git history and assertions enabled, run the following command twice to compare the record. The test only uses scripted local transports.

~~~sh
P=forks/fork_4/analysis/v5-plan/procedure
python3 -IB "$P/probe.py" | cmp - "$P/results.json"
~~~
