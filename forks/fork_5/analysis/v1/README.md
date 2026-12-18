# fork_5 v1 · Order checks and inference accounting

**2026-12-18 · Frozen for offline evaluation. Release held.** The [candidate](../../agent_v1.py) and [version record](../../agent_v1.json) preserve the build from `e7017b013fce12a541e369f910e72869707167cd`. The [decision study](../../update-plan-agent-v1-Codex-2026-12-18.md) explains the rejected alternatives. The [reference](../../agent_v0.py) is unchanged.

## What changed together

A positive model assessment could survive a refusal, a missing answer or a changed basket. A separate forced finish could still pay after the normal check failed. The repair therefore covers the evidence, its lifetime and the last point that can transmit a purchase. The following line numbers refer to the frozen candidate. Look up the case names under `episodes.cases`, `planned`, `challenges` and `additional` in the [execution record](checks.json).

| Decision | Functions and interaction | Observed control |
| --- | --- | --- |
| Read the selected lines separately from the discovery catalog. | `note_cart` (11120) records write evidence. `read_basket` (10240) separates counts, unit prices and totals. `order_view` (10320) checks freshness, uncertain writes, listing conflicts, currencies and stock. A local count remains available when the store supplied no structured cart and the write is unambiguous. | `short`, `extra`, `fees`, `no-price`, `unavailable` and `write-failed` all stop before contacting the shopper. `valid-limit` and `two` pay. |
| Allocate every unit once. | `basket_issue` (10367) checks requested counts and identifiable categories. When several requested items can use a line, it can reassign earlier units to leave the scarce match for a stricter item. It consults stored conflicts and compatibility using available information. The last check sends no inference or store query. | `reassign-scarce-line` accepts red and blue cups when only one must be red, then rejects the pair when red disappears. `crossed` and `balanced-wrong` stop even with the correct overall unit count. `two-valid` pays. |
| Tie duties to the current terms. | `read_limits` (2211) recovers an obvious omitted approval duty. `order_signature` (10457) includes revision, cart write, lines, prices, total, currency, duties, budget scope and current needs. `keep_receipt` (10529) and `prove_order` (10565) check the actual operation, its result and referenced log entries. `gate` (10634) limits retries for missing evidence. | `merged` covers the total and approval in one contact. `report` and `inspect` preserve independent obligations. `omission`, `wrong-amount`, `currency`, `conditional`, `delivery-failed`, `failed-check` and `cancel` block payment. Changing only the total invalidates the previous grant. |
| Enforce the decision across normal, forced and crash exits. | `carry_out` (13916), `finish` (12808), `bare_finish` (12790) and `decline_now` (12894) reach `act` (2067). `dispatch_issue` (2052) distinguishes terminal roles and argument types, checks the current evidence and repeats the basket check. `_EnvLane.call` (1677) keeps an ending separate from grouped reads. | `fallback` recovers from two injected exceptions. `conflict`, `missing-mode` and `bool-as-number` prevent ambiguous terminal calls. The read batch still handles 422. |
| Preserve repair after an explicit store rejection. | A transmitted purchase stays pending until completion or recognized rejection. `purchase_refused` (2038) checks status, typed acceptance, refusal details and specific error text. A rejected purchase may be tried again subject to the same current checks. An uncertain transmission blocks further payment and decline, including both recovery exits. | `retry`, `refusal`, `reject` and `review` finish after an explicit rejection. The 503 case named `timeout` and the pending response each send exactly one purchase. A separate 409 test exercises both finish paths. |

Interview scheduling, search expansion, general choice and ending procedures, fit scoring and product replacement remain outside this change. A safety veto leaves the existing driver a chance to repair the cart. That choice uses additional inference even when the simulated driver offers no correction.

## What the simulations establish

The [harness](check.py) loads the local version with a scripted proxy, a fixed monotonic clock and deterministic replies. The cases below overlap in purpose. They do not measure elapsed time, store success rates or paid evaluation performance.

| Evidence | Result |
| --- | --- |
| Planned checks | All 92 reproduced. The 69 behavior cases cover 27 duties, 18 baskets, six terminal roles, six retries and 12 complete runs. The other 23 cover resources. The former unpriced fallback now has a quote. A separate unknown model is denied. |
| Additional controls | Seven counterexamples from the study reproduced. Another 34 recorded checks cover reservation boundaries, errors, stale evidence, allocation, typed arguments and transport. |
| Twelve planned complete runs | The six cases use two tool vocabularies. Each finishes with the original basket and no increase in contacts or environment steps. For each vocabulary, model calls change from 5 to 5 on approval, 8 to 5 and 11 to 8 on refusal, 5 to 6 on outage, 4 to 5 on an empty response and 5 to 5 on incomplete evidence. |
| 36 further paired runs through `agent_main` | 21 action sequences change and 15 stay the same. Models receive 198 requests on v0 and 224 on v1. Five invalid baskets account for 20 of the 26 net extra requests. The [paired records](checks.json) retain the actions and counts for each case. |
| Endings in the 36 runs | 32 record a normal completed end. One injected double failure finishes the purchase through the emergency path without an ordinary end record. Two uncertain purchases and one ambiguous terminal mapping remain open. No success is inferred for an open case. |

The proxy's simulated charges are deliberately simple. The request counts explain the pressure on the budget. The checks do not supply a dollar estimate for a live task.

## Released observations

The [receipt reader test](observations.py) verifies the hashes of all 720 cached feedback bodies from races 53–56. It supplies the known listing IDs to isolate parsing. The [results by store family](observations.json) cover 1,276 recognizable structured cart observations, including 248 from passing episodes. All 1,276 agree on IDs, counts and totals. On 49 rows in one family, the earlier analysis read `amount` as quantity. Each row satisfies `sum(number × amount) == total`. This check uses `number` for quantity and preserves the historical study files. The check excludes incomplete or unrecognized observations.

In 74 earlier calls matching the same episode's final purchase tool and arguments, the store sent a recognizable refusal in every case. This supports retaining repair after rejection. It does not settle a pending order. These observations contain no new model responses to changed requests.

## Independent accounting

`start_forbid` (2327) and `think` (1893) share `start_request` (1868). Each transmission checks the time left, attempt count, confirmed exhaustion and the sum of settled, outstanding, unknown and proposed costs. `settle_request` (1938) rounds reported usage up to integer microdollars once per attempt, including charged errors. It retains an unresolved quote when the response or charge is uncertain. Selected explicit HTTP refusals without response data release the reservation. `failed_call` (1998) separates key exhaustion, an affordable shorter request and transient failure. The shorter provider retry is allowed once for the same request.

The agent allowance is **48,855 microdollars per episode**. Adding the provisional validator allowance of 6,700 gives $1.66665 for 30 episodes and $4.99995 for 90 when every episode consumes that allocation. These are arithmetic projections. A different validator share or a charge above the reserve can exceed them.

The [ORO model list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) was [captured on December 18](allowlist.json). All three inherited names are present. The following reservation coefficients are local assumptions in microdollars per serialized input byte and per allowed output token. Pricing references were checked on December 18.

| Route | Input / output | Basis |
| --- | --- | --- |
| Light | 0.14 / 0.55, rising to 0.70 / 2.75 at 100,000 framed bytes | [Haiku](https://openrouter.ai/anthropic/claude-haiku-5.5) and [archived endpoint tiers](../../../../notes/model-selection-evidence/2026-12-03/endpoints-anthropic-claude-haiku-5.5.json) |
| Heavy | 2.75 / 11 | [Sonnet](https://openrouter.ai/anthropic/claude-sonnet-5.5) and [archived endpoint tiers](../../../../notes/model-selection-evidence/2026-12-03/endpoints-anthropic-claude-sonnet-5.5.json) |
| Fallback | 0.20 / 1 | [Luna](https://openrouter.ai/openai/gpt-6-luna) fast route. No historical fallback sample. |

`request_quote` (1852) adds 512 bytes, 24 per message and 128 per tool. Before observing a paid model response, it reserves at least 7,500 microdollars for light or fallback and 33,000 for heavy. A heavy request can reduce its output limit before transmission if at least 512 tokens fit. In one test the original 6,000 became 4,264 locally and 2,132 after an affordability refusal.

For a separate stress check, [1,296 historical request dimensions](../v1-plan/dimensions.json) from 74 streams of a different line were reconstructed with synthetic content of equivalent byte length. No individual quote fell below its recorded charge. Across streams 382 requests fit unchanged before the first difference. All 74 streams then needed a shorter output allowance. The simulation stopped each stream at that difference. The effect on answer quality and real cost remains unmeasured.

## Build and reproduction

The [shared build](build.json) checked 71 comparisons. The candidate measures 800,611 UTF-8 bytes with 99,388 bytes of room under the strict limit. Removing inherited comments contributes to the size difference. No new team identity, task identity, security or explanatory text finding remained. The [separate comparison](audit.json) measures reachable code and checks new normalized functions and long text against the local archive and team sources. It covers 468 paths and 445 distinct source hashes, including 349 under the public archive. Its method differs from the shared builder.

The [comparison script](audit.py) uses 12-node structural shingles, seven-word shingles for strings of at least 200 characters, normalized functions of at least 25 nodes and case-folded lines of at least 80 characters. Relative to MAGIC v3, structural Jaccard is 0.925815, candidate containment 0.942708, reference containment 0.981012 and prompt Jaccard 0.991389. There are 1,036 normalized function matches with the public parent. No new matching function or long paragraph beyond inherited content was found. All 1,106 named functions are reachable under the static approximation. The entrypoint simulations exercised all 54 changed or added functions at least once. The old separate `Runtime.call_model` path was removed. Function execution does not imply full branch coverage or external acceptance.

Run from `private/oro` with assertions enabled. The raw modes require the existing local feedback caches. The [v1 verifier](verify.py) checks the frozen source against both committed build files and reproduces the stored behavioral results.

```sh
python3 -IB forks/fork_5/analysis/v1/verify.py --raw
python3 -IB forks/fork_5/analysis/v0/verify.py --raw
python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py --tb=short
```

The four repository suites passed 144 tests in the local test environment. To refresh comparisons while the working source matches v1, run `python3 -IB forks/fork_5/analysis/v1/audit.py` and capture stdout separately. The peer inventory changes as other lines advance.

**Release decision.** Keep the candidate offline. A pending purchase still needs a contract-supported status or safe exit, and a shared terminal needs unambiguous arguments. Free-form consent, unknown currencies, unfamiliar fee structures, live timing and shortened output quality need further evidence. Recheck public release status, peer overlap, model availability and the cost projection at staging. No paid run, wallet selection or submission took place.
