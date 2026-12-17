# Hero v1 in fork_4 v0 · P0 and P1 audit · 2026-12-17

**P0 is a reproducible loss of purchase safeguards and cost control. P1 is most strongly associated with failing to elicit specific product constraints within the available messages.** The two can interact when a mandatory question no longer fits. Public race data do not establish how many orders actually lacked required consent or exceeded a cost ceiling.

The [reference](../../agent_v0.py) has SHA-256 `050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f`. This audit leaves it unchanged. All controlled executions load only the verified fork copy under an in-memory shop and model proxy. A checkout is a transmitted shop action. Model replies, costs, stock and step limits in these tests are scripted. The observations describe code behavior under stated conditions. Frequencies across the test cases have no statistical interpretation for a race.

## P0 · authorization and quantities

[Branch traces and reproduction](purchase/README.md) · [73 observations](purchase/observed.jsonl) · [public permission review](consent/README.md)

| Controlled case | Observed checkout attempts |
| --- | ---: |
| Explicit approval, positive control | 6/6 |
| Explicit refusal, initial matrix | 6/6 |
| Explicit refusal, alternative recovery continuations | 4/6 |
| Missing proof, explicitly unfinished duty or both gate models unavailable | 18/18 |
| Correct quantity, no approval duty | 12/12 |
| Underfilled, then overfilled | 6/6 and 6/6 |

The 60 full episodes include 12 explicit refusals. **Ten led to checkout.** The other two preserved the refusal when the model proposed declining twice and enough time remained. Thirteen separate component tests isolate the following behavior.

1. The first approval check recognized every explicit refusal in the base matrix. With one action left, [finish](../../agent_v0.py#L11238) skips approval. With more actions left, [a new gate](../../agent_v0.py#L16197) reads a hold only after it has acted in that same invocation. The new invocation ignores a still-valid refusal and can cache clearance. Clearing the prompt cache did not prevent the error.
2. A failed gate model or unfinished step can end the loop with `stop`, which [gate](../../agent_v0.py#L16182) treats as permission. A negative decision prevents a purchase only on the retry branch of [forced finishing](../../agent_v0.py#L11242). [Emergency finishing](../../agent_v0.py#L11208) can buy without checking approval.
3. [whole_cart](../../agent_v0.py#L11265) starts true for a single requested product type, even if the required number of units differs. In two ten-step cases, a [normal quantity warning](../../agent_v0.py#L15910) correctly detected the error. A later forced finish still bought the unchanged quantity.

**Race evidence.** Across 549 placed orders and 1,381 shopper exchanges, the review found no unambiguous shopper cancellation in the visible replies. Five direct requests for permission were followed immediately by order attempts. Two replies asked for a repeat or clarification, two acknowledged the message, and one delegated the choice. Four episodes received a procedure miss and one passed. An additional price-rise notice in a different episode contained possible pause language. The initial request was absent in all 720 evaluations. The approval requirement and requested units cannot be recovered reliably from the basket alone.

## P0 · inference spending

[Boundary matrix, usage checks and error handling](cost/README.md) · [dispatch evidence](cost/observed.json) · [public fields](cost/public.json)

The internal fork rule uses a rounded $0.0489 episode allowance. At 14 selected starting balances at or above that amount, the ordinary planning loop admitted more calls in nine cases, the recovery loop in 12, and the approval path in all 14. They use different stopping conditions. [Dispatch](../../agent_v0.py#L1792) checks time and call counts without reserving the next call's cost. Normal and recovery iterations use $0.072 and $0.082. The approval path supplies its own model selection. [Accounting](../../agent_v0.py#L1841) depends on numeric usage cost.

Starting at zero, six scripted calls at $0.00815 reached $0.04890. Two approval calls then produced $0.06520. Across six full cases with known numeric costs, 14 of 49 calls began at or above the comparison limit. A seventh run supplied token counts alone and recorded zero spend. Repeating the seven episodes with the original clock matched the simulated-clock data. Actual inference bills are missing from all 720 public records. The public reward flag measures outcome.

## P1 · observed losses and controlled causes

[All 300 procedure failures](public/misses.csv) · [matching method and counterexamples](public/README.md) · [controlled interviews](interview/README.md)

- Among 300 misses, 247 received no explicit product constraint in the shopper replies. In 226 of those, the shopper requested clarification or fewer questions at once. There were also 73 successful orders with no such constraint. All 300 misses and all 194 passes reached their race and world's observed maximum reply count.
- One hundred misses had a passing order on the same task in the 12,780-record sample. In **92**, every passing order received more replies containing a concrete constraint. Manual review identified 49 with a relevant topic bundled into a multi-property question and 43 without an explicit question on the topic for that item. Eight had equal counts. Two hundred lacked a passing control. These are observational categories. They do not predict how many points can be recovered.
- The difference persisted in 46 of 52 with a shared validator, 12 of 14 with matching visible cart and total, and two of three with both. For the other exact match the property and total were identical. The causal explanation remains open.
- In the [13 controlled interviews](interview/observed.json), unresolved and explicitly unrestricted properties could both be marked used. [HwReach](../../agent_v0.py#L12013) can expand the final question to eight properties. [HeKeep](../../agent_v0.py#L15260) treats a reply to the second property as also settling the first. A three-label limit alone still lost the required answer. In real records 116 procedure failures showed a clarification request followed by four or more labels. Only 30 of those are in the set of 92 above. Adding the two counts would double-count failures.
- With a three-message ceiling, expressing two sequential order duties as one message each made [keep_messages](../../agent_v0.py#L2032) reserve one. A second interview question consumed the slot for approval. [The gate](../../agent_v0.py#L16222) could no longer ask and allowed checkout. With the same user request and a grouped two-message duty, the total and approval were both completed.

The priority is to preserve outstanding refusals and exact quantities through the final action, check the budget before dispatch including retries, and distinguish unresolved properties from real answers. Preserve the observed single-question recovery after an explicit pacing request, ordinary approved purchases and correct orders with no approval duty. No changes were made to order policy, prompts, thresholds or release status during measurement.
