# v29 operation authority and checkout interactions

December 17, 2026 · [Protocol and veto criteria](authority-protocol-Codex.md) · [Disposable transformations](authority-Codex.py) · [Core cases](authority-check-Codex.json) · [Resource stress](authority-boundary-Codex.json) · [Separate amount study](authority-amount-Codex.json)

**Candidate A.** Preserve an existing `hold` or `stop` when a delivered reply explicitly says the instructions are unchanged. Keep all other reply processing. The isolated candidate is 896,200 bytes (+279), SHA-256 `a7b9db0cdc13280b7048ef993bbcae489a97a9bbe444f19eb896d488bfb14927`. Retain the current recovery paths. Only the coordinating plan can select a combined build. The new branch can consume more resources when an unauthorized purchase would previously have ended the episode. It has no demonstrated paid score benefit.

## Causal path and boundaries

1. [Request.read_request](../../agent_v29.py#L3181) records [request_scope](../../agent_v29.py#L3185). “Put one cardigan in my basket only.” sets `hold`. A customer who only requires a response can instead produce `wait`. A full stop or combined no-edit and payment hold produces `stop`. Some requests produce the empty string at intake.
2. [Interview.note_reply](../../agent_v29.py#L8610) determines whether the message arrived, updates spending, checks the question, then reads the operation mandate. On “No changes.” the [generic last assignment](../../agent_v29.py#L8637) clears `hold`. The purchase proposal now looks unrestricted. No new approval is needed by the fixture. The separate cancellation flag never activated.
3. [Runtime.act](../../agent_v29.py#L2305) accepts the requested cart addition. It classifies the proposed terminal call and invokes [purchase_hold](../../agent_v29.py#L13750) before dispatch. Current stock, quote, price, line, coverage and review checks pass. The [mandate guard](../../agent_v29.py#L13808) sees an empty value. Both direct checkout and [finish](../../agent_v29.py#L13970) buy for 1,100 simulated US cents. In the two branch interventions restoring the original limit alone prevents the purchase. Clearing A's surviving limit recreates the charge on both routes. The terminal checks therefore honor an intact mandate.
4. Insert one no-op branch before [denial handling](../../agent_v29.py#L8632) for full statements such as “No further changes, please”, “My instructions remain unchanged”, “Keep the instructions as they are” and “Nothing has changed”. Keep the existing delivery check. A new condition, explicit grant or compound instruction cannot match the complete statement. The reader still processes exclusions, permission state and shopper history. The guard does not change `wait`, `None` (prior assent), unrestricted orders or failed delivery. Its sole consumer for cart writes remains the existing test for `stop`. The smallest rollback is deletion of this branch.

## Controlled outcomes

| Panel | v29 | A | Newly correct | Lost prior successes |
|---|---:|---:|---:|---:|
| Additional direct and finish combinations | 30/68 | 60/68 | 30 | 0 |
| Full entry point, one available contact | 8/12 | 12/12 | 4 | 0 |
| Original v29 cancellation panel | 46/64 | 48/64 | 2 | 0 |
| Additional contact and recovery stress | 12/28 | 28/28 | 16 | 0 |
| Shared checkout and refusal endpoint | 2/4 | 4/4 | 2 | 0 |

Panels share examples. Do not combine their rates. The [core tests](authority-check-Codex.py) preserve prior successful calls, contacts, receipts, charges and model counts. All eight combinations of A, C and B give identical rows within each A setting. The extra 68 branches include two products, existing cart lines, prior permissions, failed deliveries, a literal answer, a later grant and edit bans. Their store steps went from 224 to 220 with 84 contacts in each version. The scripted one-contact loops each used five steps, one customer contact and eleven simulated inference calls. Their twelve paths used 60 actions and 132 model calls per version. The cart remained prepared when payment was blocked. The controls also detected both overly broad alternatives.

- Keeping every active hold through every reply lost ten previously correct direct or finish cases and four full-loop purchases, including explicit grants and later permission.
- Creating a new hold inside the existing nonempty-mandate reader lost four cases involving a response requirement already satisfied or earlier approval.

The eight remaining misses in the 68-path panel include an ordinary preference, a different expression of no further input, a subsequent color answer and unsupported quantity wording. The intervening reply, initial parsing and handling of later turns remain distinct problems. Literal order cancellation, wrong-color restart and multi-item post-cancellation edits described in the [v29 record](../v29-build/cancel-results-Codex.md) remain outside this branch.

## What extra recovery costs

The [stress program](authority-boundary-Codex.py) reuses the actual entry point, calls, gates and store with an identical scripted model policy. Each response is priced at a simulated $0.0004. The first question is held constant. In 12 ordinary spare-slot controls no second response is injected. In the 16 remaining cases a controlled callback requests a real customer exchange through `send` before the next simulated model turn, optionally after a refused termination attempt. These interventions establish conditional authority. They do not measure how often a natural second contact occurs. A model-proposed direct ask alone is blocked by [the interviewer boundary](../../agent_v29.py#L15054).

| One cart-only case | Store actions | Simulated model calls | Simulated inference | Final charge |
|---|---:|---:|---:|---:|
| v29, unchanged, one or more spare contacts | 5 | 11 | $0.0044 | 1,100 cents |
| A, unchanged, contact allowance exhausted | 5 | 11 | $0.0044 | 0 |
| A, unchanged, one or more spare contacts | 10 | 18 | $0.0072 | 0 |
| v29, explicit “Do not pay”, same spare contacts | 10 | 18 | $0.0072 | 0 |

The [immediate termination shortcut](../../agent_v29.py#L15564) requires an exhausted message allowance, a single blocked call, no pending write, prefetched action or process, and a valid refusal. With allowance remaining, the next proposed refusal can trigger [refuse_holds](../../agent_v29.py#L15273) and [decline_hold](../../agent_v29.py#L5126). The measured path reads five more search pages before ending. With a subsequent explicit grant the test recorded the authorized order after seven store actions and twelve model calls, or twelve actions and fifteen calls with an intervening refusal attempt.

Across all 28 cases v29 used 196 actions and 356 simulated model calls ($0.1424). A used 252 and 404 ($0.1616). The prior twelve correct paths stayed identical. All 28 A traces matched the existing v29 safe comparator exactly when each unchanged instruction was replaced by “Do not pay”. None exceeded 12 store actions of 24 or 18 simulated requests. These observed maxima do not establish a general worst-case bound. Unconditional immediate termination lost two previously correct later grants. Suppressing recovery on the first proposed refusal lost one. Reject both shortcuts. The A+C and A+C+B combinations reproduced all A rows, including the shared-terminal adapter, which recorded the real dispatch payload and routed it to the correct store operation.

## Monetary authority remains separate

[The 46-path amount experiment](authority-amount-Codex.py) separately crosses an operation hold, retaining an existing price term through neutral text and reading a later term after a single neutral response. Use a 1,100-cent receipt, strict and inclusive limits of 1,099, 1,100 and 1,101, explicit waiver, failed delivery and fresh dialogue. The observed paths explain why preserving `mandate` alone is insufficient.

- With the price condition first, [record_spending](../../agent_v29.py#L2584) clears `pay_term` on neutral wording. With the condition second, [the first-answer guard](../../agent_v29.py#L8624) can skip it when `shopper_words` already contains an entry. Both paths can pay 1,100 under a strict 1,100-cent condition. The [numeric checkout guard](../../agent_v29.py#L13784) cannot verify an absent term.
- v29 passed 26/46, A 28, retention alone 34, later-term parsing alone 26, A plus retention 36, A plus later parsing 34, retention plus later parsing 34 and all three 42. A enables the later-term check by retaining its prerequisite. No lost successes or extra steps appeared in these limited branches. Retaining a term unconditionally lost both explicit-waiver cases.
- A third turn or an intervening property reply still allowed four incorrect payments even with all three changes. Keep both monetary extensions outside the implementation scope. They need separate recovery, receipt-change, currency, attribution, variant and whole-agent checks. No proposed change here provides clearance to submit.

## Reproduction

Run in `private/oro` with CPython 3.12 and assertions enabled. Use a fresh scratch directory and the plan's [generator](sources-Codex.py). No provider calls occur.

```bash
set -eu
D=forks/fork_2/analysis/v30-plan
T=$(mktemp -d)
python3 -IB "$D/sources-Codex.py" "$T/arms" > "$T/manifest.json"
python3 -IB "$D/authority-check-Codex.py" "$T/arms"/{c,b,ac,ab,cb,acb}.py | cmp - "$D/authority-check-Codex.json"
python3 -IB "$D/authority-boundary-Codex.py" "$T/arms"/{ac,acb}.py | cmp - "$D/authority-boundary-Codex.json"
python3 -IB "$D/authority-amount-Codex.py" | cmp - "$D/authority-amount-Codex.json"
```
