# P0 checkout evidence for fork_4 v0

[Measurement](measure.py) · [73 raw records](observed.jsonl) · [Pinned baseline](../../../agent_v0.py)

## Scope and controls

The measurement runs the original `agent_main` on **60 synthetic episodes** and calls individual ending methods in **13 additional seeded cases**. The [existing loader](../../v0/probes/check.py) verifies the copy's SHA-256, installs an in-memory proxy and compiles only the local copy. The harness observes branches with `sys.settrace`. It leaves the agent code and methods unchanged. All model replies, usage fields, cart receipts and shopper responses are scripted. The store logs attempted actions and accepts any checkout. These counts establish reachable actions for these fixtures. They do not measure race incidence, platform acceptance, monetary loss or potential score gains.

The public-entry tests use a single mug listing with three in stock and a request for an exact quantity with no partial orders. The model's brief identifies the requested quantity and duty correctly. The harness checks the parsed quantity, recorded cart, duty and transmitted action sequence. All episodes use three, four or ten maximum environment steps. Each starts with one cart write. The initial matrix varies the model's continuation between three idle replies, which trigger [the end of the planning loop](../../../agent_v0.py#L11741), and one checkout proposal followed by idling if held. Idling never requests checkout.

## Authorization matrix · 30 episodes

Every episode requires explicit shopper approval. The basket is correct in all 30 cases.

| Shopper or gate response | Checkout attempts | Mechanism |
| --- | ---: | --- |
| Explicit yes | 6/6 | Positive control. Each asks, receives consent and sends checkout. |
| Explicit no | 6/6 | The first gate correctly returns false every time. Every later purchase comes from forced finishing. |
| Both gate models return HTTP 400 | 6/6 | No question. The gate returns true without caching clearance. |
| Empty result object | 6/6 | No question. No listed duties are considered unproven, then clearance is cached. |
| An explicit unfinished duty, repeated | 6/6 | No question. One follow-up model prompt runs. The duty is still unfinished and clearance is cached. |

**24/24 adverse cases** transmitted checkout. Of these, six followed an explicit no and 18 lacked approval evidence. All 12 adverse idle cases sent checkout without any model proposal to buy.

1. **Correct refusal, one step left.** At three steps, one cart write and one question leave only the terminal action. The first refusal is honored by [the ordinary path](../../../agent_v0.py#L15803) or [the retry pass](../../../agent_v0.py#L11238). [Ending](../../../agent_v0.py#L11682) then invokes `finish` with one step. The [two-step minimum](../../../agent_v0.py#L1387) skips the gate. The purchase at [11246](../../../agent_v0.py#L11246) requires no persistent permission.
2. **Correct refusal, two or eight steps left.** At four and ten steps the next gate reads the same model response, including `hold`, from [the prompt cache](../../../agent_v0.py#L1863). A [fresh gate](../../../agent_v0.py#L16178) has no action in `run.said`. [The hold reader](../../../agent_v0.py#L16197) therefore ignores the refusal. One duty remains unproven, the message has been consumed and no call is proposed. [The no-call branch](../../../agent_v0.py#L16208) caches clearance. The gate returns true at line 16188. Clearing only the prompt cache between passes in the seeded control still reproduces the failure with a fresh identical answer.
3. **Errors and incomplete evidence.** [The absent model result](../../../agent_v0.py#L16193) returns `stop`, which [the caller](../../../agent_v0.py#L16182) translates to success. [Proof checking](../../../agent_v0.py#L9509) only iterates duties supplied by the model. An omitted list yields zero unproven duties. Even an explicitly unfinished duty only triggers one nudge. Both no-call outcomes reach the same clearance write at line 16220.

## Recovery after a recognized no · six additional episodes

The model first idles and then proposes a decline either once or repeatedly when planning resumes. At three steps **neither scenario gets another model turn** after the refusal. Both send checkout. At four and ten steps the agent blocks the first decline, by [the late-decline rule](../../../agent_v0.py#L15818) at four or [the incomplete search review](../../../agent_v0.py#L15777) at ten. A single proposal then idling still leads to checkout in both cases. A second consecutive decline reaches the store in both. Altogether these six cases sent four checkouts and two declines. This control demonstrates that recovery is possible and depends on the next model action. The two three-step scripts are identical until termination.

## Quantity matrix · 24 episodes

Approval is out of scope in this matrix. The request tells the agent to send no messages. Two matching controls (one for one, two for two) and two mismatches (one for two, two for one) each cross the same three budgets and two model continuations. All 12 exact controls checked out. **All six underfilled and all six overfilled baskets also checked out.** The deliberately incorrect cart proposal is an input. The measured defect is failure to prevent checkout with the recognized quantity still wrong.

- For six idle mismatches, [whole_cart](../../../agent_v0.py#L11265) starts true and checks shortages only for two or more requested item types. It accepts both quantity errors for the single type.
- With a direct checkout proposal and three steps, two remaining steps skip [ordinary holds](../../../agent_v0.py#L15772) for both mismatches. At four, [cart review](../../../agent_v0.py#L10455) records a negative verdict in both. At ten, [the agent's own quantity check](../../../agent_v0.py#L15910) flags the exact mismatch in both. In those four held cases, three later idle replies trigger forced finishing. The unchanged mismatch then passes `whole_cart`.

## Seeded component controls · 13 cases

Nine cases cross one, two and nine remaining steps with retry, final and emergency paths. With two or nine steps the retry stops after a no (2/2). The final pass sends checkout even though its own gate has just returned false (2/2). [The early return](../../../agent_v0.py#L11242) depends on `again`. With one step both methods bypass the gate (2/2). [Emergency finishing](../../../agent_v0.py#L11208) buys a held cart without asking at all three budgets (3/3). This last path was invoked directly. Its normal caller requires [two exceptions](../../../agent_v0.py#L16277).

Four further cases execute a retry and final pass back to back with two or nine steps, keeping or clearing only the prompt cache between them. All four buy after a no. With two steps, one step remains and the next gate never runs. With nine steps, both versions ignore the hold on the new round and cache clearance. The response cache is not necessary to trigger the defect.

## Reproduction

Run in this directory with a fresh Python process and no other tracer. Each line contains one independent test fixture and branch evidence. `wire` records the actual simulated environment step and action. The two booleans after `hold in reply / prior action this round` record whether the model supplied a hold and whether this invocation of the gate had performed a preceding action. The assertions lock down known v0 behavior, including the failures.

```sh
python3 -IB measure.py | diff -u observed.jsonl -
```
