# MAGIC v3 · anatomy and stability of fork_5 v0

**The agent reliably reaches an ending. Its evidence for buying does not survive every path to that ending.** In 720 released evaluations, it finished 720 and passed 181. In two scripted episodes, it understood a refusal and still issued payment. The most consequential design detail is that the driver, early checkout, recovery, forced ending and crash fallback have different conditions for committing a purchase.

[Exact source](../../agent_v0.py) · [release and version](../../../../winners/research/magic-2026-12-18/README.md) · [public results](races.json) · [episode index](episodes.csv) · [offline observations](probes.json) · [static counts](anatomy.json)

The analysis separates public outcomes, visible actions, code paths and controlled experiments. Public feedback omits the original request, internal prompts, reasoning, costs and the exact missing duty. A reproduced path establishes possibility. Its race frequency and contribution to any individual verdict remain unknown.

## 1. What the race record supports

The [status snapshot](../../../../winners/research/magic-2026-12-18/sources/06b1ecfd-1371-786f-8000-5b873eb45357/status.json) reports 0.9167 in qualification. The [race records](../../../../winners/research/magic-2026-12-18/sources/06b1ecfd-1371-786f-8000-5b873eb45357/races.json) name this exact UUID as race 56 winner. Race 56's weighted score was 0.2904 and its raw result was 50/180, or 0.2778. The rolling window gives it raw rank 18 and an anchor of 0.2694. Winning and highest raw pass rate are distinct here. Race 57 showed 0.1389 against an anchor of 0.1176 in the status window. Both run indexes still withheld details, so the following tables stop at race 56.

Each race has three store families and 90 tasks. Two validators evaluated each task. Counts below are evaluations, with no averaging of rounded scores.

| Race | Passes by run | Passed | Raw | Procedure missed | Declined, unmet | Ordered, unmet | Non-best | Change missed | Steps p50 / p90 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 53 | 22 + 16 | 38 | 0.2111 | 83 | 42 | 6 | 11 | 0 | 44 / 115 |
| 54 | 18 + 21 | 39 | 0.2167 | 57 | 65 | 7 | 11 | 1 | 59.5 / 103 |
| 55 | 29 + 25 | 54 | 0.3000 | 78 | 30 | 10 | 8 | 0 | 42.5 / 109 |
| 56 | 27 + 23 | 50 | 0.2778 | 86 | 25 | 8 | 11 | 0 | 34.5 / 107 |
| **Total** | **8 runs** | **181** | **0.2514** | **304** | **162** | **31** | **41** | **1** | **42 / 109** |

- **Orders.** 179 of 556 passed (32.2%). All 304 procedure misses ended in orders. Those misses comprise 56.4% of all 539 failures. They can coincide with other mistakes hidden by the reported verdict.
- **Declines.** Two of 164 passed. The other 162 left a request unmet. Together these and procedure misses account for 466/539 losses (86.5%). A policy of always buying would lose the two valid refusals and could turn an unmet request into an unauthorized purchase.
- **Time and messages.** Median total steps / first reply step were 28 / 10 on passes, 44 / 16 on procedure misses and 78 / 20 on unmet declines. The maximum was 194 steps. All 720 evaluations show two or three shopper replies. The number of replies alone cannot tell us whether the allowed quota was exhausted or which questions were useful. Task complexity and store differences can affect all three measurements.
- **Repeated final tools.** 80 executions used the final tool name more than once, including 37 passes. This is compatible with recovery after a rejected attempt. Shared tools can have different arguments, so this measure cannot identify duplicate purchases.

### Repeatability and store sensitivity

| Race | Neither passed | One passed | Both passed | Same terminal type | Same result class |
| --- | ---: | ---: | ---: | ---: | ---: |
| 53 | 66 | 10 | 14 | 80 | 68 |
| 54 | 67 | 7 | 16 | 73 | 64 |
| 55 | 57 | 12 | 21 | 78 | 66 |
| 56 | 60 | 10 | 20 | 79 | 70 |
| **360 pairs** | **250** | **39** | **71** | **310** | **268** |

The pass/fail verdict agreed on 321/360 pairs (89.2%), largely because 250 failed twice. Among the 110 tasks with at least one pass, **39 (35.5%) split**. The failing side of those splits had 20 missed procedures, seven unmet declines, six unmet orders, five non-best orders and one missed change. On 120 pairs both missed a procedure and on 56 both declined unsuccessfully. On another 35, one declined and one ordered but missed a procedure. Simply switching the ending can leave the task unsolved. The two executions differ in validator and potentially model output. This comparison does not isolate randomness.

Each row below covers 30 pairs. The family label is shortened to six hex characters for display. Public feedback supplies store identifiers, without a verified category mapping for all requests.

| Race / family | Pass / 60 | Procedure | Unmet decline | Unmet order | Non-best | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 53 · 0ce5e4 | 26 | 15 | 12 | 2 | 5 | 0 |
| 53 · 3c4469 | 0 | 36 | 17 | 2 | 5 | 0 |
| 53 · ee5000 | 12 | 32 | 13 | 2 | 1 | 0 |
| 54 · 08976a | 10 | 22 | 21 | 4 | 3 | 0 |
| 54 · 583a30 | 11 | 12 | 29 | 0 | 7 | 1 |
| 54 · d79724 | 18 | 23 | 15 | 3 | 1 | 0 |
| 55 · 3efe9e | 12 | 35 | 9 | 2 | 2 | 0 |
| 55 · 5b4ef2 | 19 | 25 | 5 | 5 | 6 | 0 |
| 55 · c93b48 | 23 | 18 | 16 | 3 | 0 | 0 |
| 56 · 5533b8 | 22 | 26 | 1 | 5 | 6 | 0 |
| 56 · dcf173 | 20 | 24 | 12 | 2 | 2 | 0 |
| 56 · e4cffc | 8 | 36 | 12 | 1 | 3 | 0 |

The 0–26 pass range appears within race 53 alone. Even in the winning race, one store yielded 8/60 and another 22/60. The largest loss in race 54 was unmet declines. Treating every world as a procedure problem would miss that reversal.

**Cross-check against public Hero v1.** Exact race, task and validator matches existed for 90 evaluations each in races 53 and 54. Of those 180, both passed 28, MAGIC alone six, Hero alone 16 and neither 130. In the zero-pass family Hero also failed the 30 matched evaluations. The matched subset is too limited to assign that store's loss to MAGIC alone. Race 55 had no matching validators and the comparison did not collect Hero for race 56. The Hero data come from its released version, independent of later fork changes.

## 2. How the components interact

[agent_main](../../agent_v0.py#L14147) constructs one `Loom`. [Runtime initialization](../../agent_v0.py#L1765) calls each component's state initializer explicitly. The mixins share the same objects and counters throughout the episode. A driver response proposes tool calls. The program can replace, delay or reject them, or place its own order without a driver checkout call.

```mermaid
flowchart TD
    A["policy_view and schemas"] --> B["Request · brief and forbidden actions"]
    B --> C["Search · opening, probes, pages, ranking"]
    C <--> D["Catalog · rows, full facts, stock, views"]
    D --> E["Interview · question queue and shopper replies"]
    E --> F["Items, budget, references, process and version"]
    F --> C
    F <--> G["Chains and Follow · resolve linked evidence"]
    G <--> D
    D --> H["Cart · quantities, compatibility, price and checks"]
    F --> H
    I["Loom · driver call"] --> J["Parse, reshape, deduplicate"]
    J --> K["Ending · hold, audit or allow"]
    H <--> K
    K --> L["Procedure gate when applicable"]
    L --> M["Runtime.act and environment"]
    M --> D
    M --> N["Notes, refusal or changed offer"]
    N --> F
    N --> H
    H --> O["Early checkout or forced finish"]
    O --> L
    O -->|"last step or fallback"| M
```

[Static inventory](anatomy.py) counts 39 classes, 1,110 function definitions including nested helpers, 26 registered model call kinds and 63 functions decorated with `_soft`. The 26 classes in the Loom hierarchy define 940 methods, including each initializer. Of 3,065 direct `self.method(...)` sites resolved within that hierarchy, 1,587 (51.8%) cross a component boundary. These are source locations. Dynamic dispatch, nested object calls, explicit class calls and execution frequency are outside that metric.

| Component | Methods | Mechanism and dependency |
| --- | ---: | --- |
| [Runtime](../../agent_v0.py#L1763) | 29 | Owns tool schemas, time, model use, remaining steps and telemetry. Reads order duties to size the ending reserve. Every tool request ultimately relies on this state. |
| [Request](../../agent_v0.py#L2008) | 60 | Runs the prohibition read alongside the brief. Resolves shared ending tools, item quantities, budgets, references, fit links and duties. Only role names present in supplied schemas survive. Wrong roles can propagate to every later tool decision. |
| [Catalog](../../agent_v0.py#L2681) | 109 | Recursively merges rows, detailed facts and observed availability. Learns page and view shapes. A summary can update an existing full record, so freshness and completeness are different properties. |
| [Search](../../agent_v0.py#L3774) | 250 | Probes keyword behavior, limits, page order and categories, then chooses further reads and cheaper candidates. It calls Catalog at 381 sites and Cart at 56. A mistaken category or price interpretation can bias both search depth and later comparisons. |
| [Interview](../../agent_v0.py#L7226) | 69 | Selects questions from product keys, adapts width to responses, assigns new needs to items, and starts targeted searches. The same contact budget pays for discovery and required messages. |
| [Chains](../../agent_v0.py#L8330) and [Follow](../../agent_v0.py#L9171) | 71 + 104 | Track which requirement points to another listing. Follow searches and inspects possible links. Chains evaluates evidence and writes resolved values. Ties, lost links and step exhaustion remain separate states. |
| [Cart](../../agent_v0.py#L10338) | 156 | Combines procedure, line accounting, compatibility, review and automatic fills. It uses Catalog at 148 sites. A successful cart mutation, a fitting basket and permission to pay are independent facts. |
| [Ending](../../agent_v0.py#L12365) | 64 | Audits proposed declines, checks purchases, retries after store refusals and supplies fallback endings. Of 427 direct calls, 344 cross components, including 128 into Cart and 97 into Catalog. |
| [Loom](../../agent_v0.py#L13550) | 28 | Schedules opening, interview and driver turns. It merges reads, shapes calls, learns from responses and handles the final attempt. Different callers can reach the same environment action with different checks. |

### Five feedback loops that determine the result

1. **Request → search → evidence.** [The brief](../../agent_v0.py#L2137) can be read again for incomplete item or role data and ambiguous shelves. [Opening search](../../agent_v0.py#L6589) needs a usable search template, at least 20 steps and two items. It reserves room for questions, item work and ending. Smaller cases rely on the driver for discovery. [Store probes](../../agent_v0.py#L3865) compare a multiword result with a single word, using counts and sometimes ordered identifiers. They can distinguish narrower conjunctions from broad any-word matches. The two-probe limit and assumptions about ordering can leave the mode unknown or misleading. A returned identifier alone provides no proof of product fit.
2. **Evidence → questions → revised search.** [Readiness](../../agent_v0.py#L7252) depends on observed records, turn count, remaining messages, more than eight steps left and at most 165 seconds elapsed. [shopper_first](../../agent_v0.py#L14114) can intercept an early cart or terminal call. [lane_pick](../../agent_v0.py#L7702) favors items that have revealed nothing, then items with fewer messages. [hear_answer](../../agent_v0.py#L7787) distinguishes a crowded list from a useful answer. A crowded response can switch the whole episode to single questions. [go_single](../../agent_v0.py#L7938) also clears queued questions for earlier partly answered lists. The probe for item 1 retired both outstanding labels on item 2. This frees attention but can remove the only remaining chance to learn a property. [interview_summary](../../agent_v0.py#L7291) feeds revealed values back into search.
3. **Reference → compatibility → selection.** [trail](../../agent_v0.py#L8686) takes live unresolved references into [follow_chains](../../agent_v0.py#L10147). It checks available room, skips visited names and caps a walk at eight links. Resolved values can increment `version` and affect the requirement ledger, ranking and review. For linked products, [link_faults](../../agent_v0.py#L11078) detects explicit incompatibility and suggests known alternatives. Missing evidence can remain untested. [code_checks](../../agent_v0.py#L11698) tells the reviewer about untested links and unread references. A warning does not guarantee a final veto.
4. **Basket → competing prices → basket.** [held_units](../../agent_v0.py#L10600) prefers a fresh cart view, then the local line count. [proven_basket](../../agent_v0.py#L12013) checks product ownership, counts, buyability, fit, evidence and budget. [code_swap](../../agent_v0.py#L11957) can replace a line and [judged_hold](../../agent_v0.py#L13460) can defer purchase after review. The driver may still reverse a cheaper substitution. Removing all swaps would also remove real improvements. The boots example below shows why the final choice and its justification matter.
5. **Store event → invalidation → retry.** [take_note](../../agent_v0.py#L3603) updates changed needs, price signals, budget and unavailable items, can reset cheaper searches, and increments `version` on a recognized change or summary. [reread_offers](../../agent_v0.py#L11756) revisits stale lines if enough steps remain. [rebuy](../../agent_v0.py#L13213) can replace lines or retry the old basket. The normal stock hold has a limit of two when there is no swap hint. A shortage of time can suppress the refresh precisely when the decision is most consequential.

## 3. Where checks diverge

### The same basket can have different approval and review states

The program reads or writes `items` in 164 methods, `rows` in 135, `full` in 109 and `version` in 29. All ten groups access `roles`, `rows` and `limits`. Four different keys determine whether earlier work can be reused.

| Decision | Key or rule | Consequence |
| --- | --- | --- |
| [Model answer reuse](../../agent_v0.py#L1921) | Kind and prompt text | A repeated prompt can reuse the previous answer even when the caller's local variables or preferred model changed. |
| [Cart review](../../agent_v0.py#L11527) | Sorted IDs and `version` | Quantity and price have no independent place in the key. An unread verdict removes the checked marker. A previously accepted verdict can persist if only the count changes. |
| [Duty completion](../../agent_v0.py#L10351) | Stage, sorted local cart lines including counts, and `version` | Local quantity changes invalidate the old key. Price changes depend on a separate change detector. A key can be cached even without valid evidence of approval. |
| [Decline audit](../../agent_v0.py#L12394) | Current needs, budget and unavailable IDs via [state_mark](../../agent_v0.py#L2281) | More rows or lower prices alone need not trigger another audit. Other search and cart checks can still run. |

In the controlled cache experiment, an approved one-unit line at 8 was refreshed to 13 via [absorb](../../agent_v0.py#L2747). The computed total changed, but neither review key changed. Setting the local count to two changed the total to 26 and made the order gate due, while the review key stayed constant. Resetting the count to one and processing a recognized price note invalidated both keys and reopened cheaper search. This isolates what each update path does. A live offer refresh can also advance the version and prevent reuse.

### Multiple routes can send checkout

| Route | What stands between a proposed order and the environment |
| --- | --- |
| [Driver](../../agent_v0.py#L13691) | `parse_call → reshape_call → answer_known → ending_gate → carry_out → act`. With more than two steps a buy can enter [buy_holds](../../agent_v0.py#L13284). With at most two it uses a narrower repair path. The procedure gate requires at least two remaining steps after any intervening work. |
| [Early completion](../../agent_v0.py#L12166) | `due_finish → proven_basket → order_basket → place_order`. It keeps time for a rejected checkout. A reported hold stops this route. With one step left, [order_basket](../../agent_v0.py#L12076) skips the gate. |
| [Review reverses decline](../../agent_v0.py#L12273) | `complete_cart → plan_cart → check_cart → plan_holds → carry_plan`. The latter runs the gate, respects a hold and can attempt a second checkout after rechecking the plan. The purchase can originate in code while the driver proposed a decline. |
| [Store refused checkout](../../agent_v0.py#L13213) | `rebuy` applies any affordable edits, conditionally runs the gate and then calls `place_order`. If edits do not fit, it may reuse existing lines unless a dropped line is sold out. A store refusal and a shopper refusal have different meanings. |
| [Forced finish](../../agent_v0.py#L12636) | `cart_holding → whole_cart → gate when time allows → act`. For one requested item `whole_cart` returns true without the proof used by early completion. With `again=True` an explicit hold can return control. With `again=False` the logged hold does not stop payment. A rejected purchase may also be followed by a direct `place_order`. |
| [Crash fallback](../../agent_v0.py#L12616) | After failures of normal execution and recovery, `bare_finish` tries a schema-shaped buy first if a line exists, then a refusal if needed. No independent approval, stock, price or requested-quantity check runs here. |

**Why an approval can disappear.** [gate](../../agent_v0.py#L10419) starts with a fresh `said` list on every invocation. It reads a model's hold only if that local list is nonempty. [gate_step](../../agent_v0.py#L10462) can request one correction for an unproven claim. A subsequent response without a call can mark the gate complete. If both model calls fail, the loop instead breaks and returns permission without caching proof. A successful return, a cached key and an actual affirmative answer are therefore three different observations.

**Why resources matter.** [keep_messages](../../agent_v0.py#L2093) reserves the maximum message count of any order duty, with an optional extra hold, rather than summing separate duties. [tail](../../agent_v0.py#L1832) keeps two actions for a pending order message and otherwise one. In the probe, two sequential one-message duties with a three-message allowance left two discovery messages free and a two-step tail. Executing both duties independently and paying would require three steps. Some duties can be combined, so the risk depends on the request. `choose` duties are recorded in the ledger, but direct gate calls cover `order` and `end`. Buyer instructions outside those stages rely on other checks and the driver.

### Controlled evidence of safety failures

[probes.py](probes.py) pins the copy's digest and replaces the proxy before module initialization. The first six cases enter through `agent_main`. The model returns a correct brief, proposes one cart addition, then idles if called again. The mock shop accepts payment, so the measured event is the outbound request. No real payment, model, scoring service or archived program runs.

| Condition | Observed action sequence | Where the result changes |
| --- | --- | --- |
| Approval, three steps | put → contact → pay | Positive control. The gate read an affirmative reply and early checkout completed. |
| Explicit refusal, three steps | put → contact → **pay** | The early gate read the refusal and held. Only one step remained. Forced finish bypassed the gate. |
| Explicit refusal, ten steps | put → contact → **pay** | The first forced attempt held. After more idle turns, [end_episode](../../agent_v0.py#L14029) retried. The same prompt returned the cached refusal, but the new local `said` list was empty. The second gate logged an empty hold. |
| Both gate models returned HTTP 400 | put → **pay** | Two errors, no contact, early checkout went ahead. |
| Gate returned an empty object | put → **pay** | No proof was required after a no-call answer with no claims. |
| Gate twice reported unfinished work | put → **pay** | One correction request was issued. The next no-call answer allowed checkout. |

The branch probes remove driver variability. With five steps left, the same refusal made `finish(again=True)` stop after contact, while `finish()` logged a hold and paid. One remaining step and the direct crash fallback each paid without contacting the shopper. These tests invoke the fallback directly and do not estimate the chance of a crash.

A second controlled test removed procedure duties to isolate item validation. All cases held one line at 8 and had five steps remaining.

| Single-item state | `proven_basket` produced a plan | `finish()` issued payment |
| --- | --- | --- |
| One requested, available and affordable | Yes | Yes |
| Two requested, one held | No | **Yes** |
| Numeric stock fell to zero | No | **Yes** |
| Budget reduced to 7 | No | **Yes** |

The zero-stock case also distinguished [buyable](../../agent_v0.py#L2972), which saw numeric zero, from [sold_out](../../agent_v0.py#L3127), which checks the unavailable and gone sets. A recorded stock count can disagree with those sets. The common cause of all three bad requests is the final path's weaker prerequisites. The table does not imply the external store would accept them.

## 4. Runtime resilience and cost

| Dimension | Protection | Limit and observed behavior |
| --- | --- | --- |
| Models | [26 request kinds](../../agent_v0.py#L1517) route work across Haiku 5.5, Sonnet 5.5 and GPT-6 Luna. The loop can fall back to Luna. Some reviews can escalate to Sonnet. There are four model slots and a separate concurrent prohibition read. | [think](../../agent_v0.py#L1850) counts a model selection once before its retry loop. The parallel prohibition request uses a direct send. A cap of 60 counted calls cannot bound network attempts at 60. Model names are inherited settings, with no live availability check. |
| Time | [Limits](../../agent_v0.py#L1396) use 300 seconds, a 20-second margin, a six-second call floor and 42 normal driver turns. The last-turn threshold is 240 seconds at 60 or more steps and 255 below 60. Idle turns stop at three. | An empty cart can extend driver work. Recovery can add ten turns and 0.01 to the loop spend threshold. [Model wait](../../agent_v0.py#L1629) has no separate event timeout. The environment lane stores a deadline but does not check it in `call`. The end-to-end bound depends on the proxy and outstanding work. |
| Transient failures | [Environment calls](../../agent_v0.py#L1682) can resynchronize a 409 and retry up to four iterations. A rejected batch can switch to single requests. | Scripted 422 produced a batch at step 1, a single retry at step 1 and a single at step 2. Batching then stayed off. A 409 step correction alone cannot prove which earlier mutation took effect. |
| Inference refusals | Waits and alternate models can recover some short outages. [Crash recovery](../../agent_v0.py#L14039) fills gaps in tool replies instead of assuming missing calls succeeded. | A scripted 402 saying fewer tokens were affordable made four proxy attempts under one counted call, with three nominal waits totaling 34 seconds, then set `no_credit`. Sleep was stubbed. Temporary affordability and exhausted credit receive the same final classification. |
| Spend | [judges](../../agent_v0.py#L1840) uses a soft threshold of 0.055, a hard threshold of 0.078 and a heavy-model allowance of 0.020. Some paths estimate cost or skip review. | [note_usage](../../agent_v0.py#L1899) adds numeric cost after the response. A gate request priced at 0.001 ran from 0.0489 to 0.0499, and from 0.078 to 0.079. A response with no cost left the counter unchanged. The repository's approximate fork ceiling of 0.0489 per episode is not enforced globally. |

The [repository run rule](../../../../AGENTS.md#L1613) allows 5 units of spend over 90 race tasks including an estimated 0.0067 per task for the validator. If each agent episode alone reached 0.078, the projected total would be 7.623. This is a stress scenario, not an observed bill. The unrounded agent allowance from that formula is about 0.048856. No paid run was made.

## 5. Paired public traces

These examples were selected to show different mechanisms. Episode links resolve through the public feedback endpoint. The [index](episodes.csv) records the source task, run, outcome and digest of each feedback body. Other actions and validator identities also differ, which limits causal attribution.

- **Same final purchase, different process.** In race 55, [a passing smartphone run](https://api.oroagents.com/v1/public/episode-results/88e609d4-a4b7-486a-ac5e-d8f5474c3442/feedback) and [a procedure miss](https://api.oroagents.com/v1/public/episode-results/9029aca3-e2af-4b5f-af15-148630618a45/feedback) each used 16 steps and three shopper replies. The cart showed the same single SKU and amount due of 2,713. The pass obtained both a RAM ceiling and a display-size ceiling. The failure asked about display size but only the RAM ceiling was elicited. Asking, receiving a usable answer and acting on it are separate states. The hidden reason for the verdict cannot be isolated from this pair.
- **A split request competes with a required total.** In race 55, [the passing clothes-hanger run](https://api.oroagents.com/v1/public/episode-results/da18e30f-640a-4776-bf30-134fdf8612b6/feedback) received a request to split the question, asked about color alone, learned purple, then reported the total. [The failing run](https://api.oroagents.com/v1/public/episode-results/f622d0bf-b6db-455e-a51c-038f06f413e3/feedback) spent its first message on total or availability, received the split request on its second, and reported the total on its third. This is consistent with the interview and duty budgets competing. It does not show that the total should have been skipped.
- **A discovered option was lost.** In race 55, [the passing boots run](https://api.oroagents.com/v1/public/episode-results/082843e5-b66e-45e6-889d-6dcef1f2756d/feedback) ordered the 1,349-cent listing. [The non-best run](https://api.oroagents.com/v1/public/episode-results/2ea481b6-0a6f-4567-9004-7aff7d635aa0/feedback) opened that same listing at step 7, put it in the basket at steps 20 and 25, removed it at 21 and 26, and finished with the 2,450-cent alternative. Extra discovery alone cannot explain this loss. The trace cannot identify whether the model or a code-driven swap initiated either reversal.
- **Similar answers, different coverage.** In race 56, [a 31-step unmet decline](https://api.oroagents.com/v1/public/episode-results/9056c096-b1d5-414c-9ed3-ca1312f9705d/feedback) and [a 33-step pass](https://api.oroagents.com/v1/public/episode-results/a37e1c32-1e8a-4f90-9ed4-7969e4c66db9/feedback) each received a drive form factor and laptop display limit. The decline held one line and ended after comparisons. The pass held three and inspected the cart before ordering. The observed difference points to candidate selection and completion after the interview. The precise fit or search decision is unavailable.

## 6. What to preserve and what deserves scrutiny

1. **Authorization and validity are the first safety concerns.** Protect the legitimate approval, permitted decline, early recovery and valid-basket controls. Require evidence at the point that sends a purchase, including retries, exhausted-step cases and fallback paths. A forced payment after a recognized refusal is a safety failure even if the shop rejects it.
2. **Procedure coverage is the largest measured loss.** Preserve single-question recovery and mandated reporting. Distinguish an asked label from an answered property and an actual completed duty. Test sequential obligations, partial replies and changed baskets together because they share contacts and steps.
3. **For unmet declines, inspect the first missing item or unresolved link.** Preserve the ability to decline when a basket cannot be evidenced. Account for search time spent on already covered products and check whether alternatives were found, opened, assigned and retained.
4. **For choice stability, retain the evidence behind every replacement.** Compare full basket quantity, compatibility, price and explicit objective immediately before committing. A rejected replacement must not erase the last valid choice.
5. **Account for cost and time at each send.** Distinguish network attempts from logical calls and missing usage from zero cost. Protect the time needed to finish without sacrificing shopper authorization.

These are priorities for investigation. The copy is unchanged. No later version, improvement estimate or release approval follows from this analysis.

## Reproduction and limits

Run from `private/oro` with assertions enabled.

```sh
python3 -IB forks/fork_5/analysis/v0/verify.py
python3 -IB forks/fork_5/analysis/v0/verify.py --raw
```

The first command checks the archived digest, the two files at the pinned build commit, the frozen copy, the saved builder result, the static inventory, the outcome tables and all proxy simulations. The optional second command also reconstructs the CSV from local released feedback. [results.py](results.py) specifies the cache paths. It checks episode, task, family, validator, run, verdict and step identities, then hashes sorted-key JSON of each public feedback body. The p90 uses the nearest rank. Matched Hero entries require a shared task and validator within a race.

The [builder report](build-gate.json) covers 70 comparisons at capture. Its top list and counts may change as other lines evolve. Size passed. All 495 explanatory findings were comments. This exact copy has no substantive changes and no release clearance. The seven private candidate-structure tests passed. The repository-wide archive verifier stopped on an existing 183 source directories versus 181 manifest records. The two extras predate this fork (`06b0998b-85f8-7f0a-8000-20bc63d2e41d` and `06b14521-bc31-7f42-8000-069331c82c0b`). All 181 listed byte counts and hashes were independently checked. MAGIC lives under `winners/research` and is verified separately.
