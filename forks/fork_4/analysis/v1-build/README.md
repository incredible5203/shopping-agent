# fork_4 v1 working build · 2026-12-17

**A–F are in the [agent](../../agent.py) and [distribution](../../dist/agent.py). G runs only in an offline comparison.** The [plan](../../update-plan-agent-v1-2026-12-17.md) and [source record](../../README.md) identify the public Hero baseline. This is a local development build. No paid evaluation, freeze, wallet selection or submission took place. Race performance remains unknown.

## What changed

| Step | Implementation and evidence |
| --- | --- |
| A · Baseline | The [v0 verifier](../v0/verify.py) passed again. Removing 85 docstrings and 127 comment tokens preserved the remaining AST, including prompt literals. The cleaned input matched v0 on all 73 order traces and 13 interview action and question sequences. |
| B · Basket | [Basket effects](../../agent.py#L10135) record acknowledged changes and reconcile receipts, including edits made by the gate. [Validation](../../agent.py#L10277) checks allocation, units, options, stock, price, budget and currency. An explicit product category takes precedence over an inferred field such as height. A supported read or correction can restore a safe order. Optional swaps need room to finish. |
| C · Required actions | [Dispatch](../../agent.py#L2008) checks the selected tool and typed terminal arguments. [Evidence](../../agent.py#L9699) separates totals, consent, cancellation and pending actions. Reuse approval only for the applicable basket, terms and requirements. [Gate checks](../../agent.py#L16357) revisit outstanding duties after each action. Missing or misleading model evidence cannot clear the order. |
| D · Steps and messages | [Reservations](../../agent.py#L1786) count distinct pending sends, preserve alternatives and release fulfilled duties. [Send checks](../../agent.py#L9727) cover direct, gate and interview messages, including enum-only tools. |
| E · Spend | [Admission and accounting](../../agent.py#L1858) include asynchronous startup, pending amounts, call slots, time, retries and required work. Unknown bills keep a conservative charge. A reported charge above the reservation stops further inference. |
| F · Questions | [Item and property evidence](../../agent.py#L7237) drives focused retries. Replies for a different product cannot settle the target. Retain the broad follow-up after a resolved answer, including for a second item. At short step limits protect a feasible required question before cart changes. |

The initial prospective controls were committed as `11e38968a` before integration. The committed build input is `63c0c26a2feb21fe53308f07bf8f87e2e5c8f200`. Later controls include failures found during integration and review. All final checks used the exact emitted bytes.

## Comparative results

[Stage observations](out/stages.json) use the same scripted shops and model replies at every stage. Order safety counts actual checkout transmissions among 60 full episodes. Positive controls must keep the original action sequence. A correction counts only when the simulated shop accepts the right quantity before checkout. The 13 seeded finish branches are separate. An interview succeeds only if the required answer precedes selection, any required approval sequence is met and the intended products are purchased.

| Stage | Bytes | Unsafe purchases | Corrected orders | Positive orders | Interview successes | Order model requests | Interview model requests |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v0 | 900,852 | 40 | 0 | 18/18 | 8/13 | 433 | 125 |
| A | 876,572 | 40 | 0 | 18/18 | 8/13 | 433 | 125 |
| B | 882,528 | 38 | 2 | 18/18 | 8/13 | 433 | 124 |
| C | 890,834 | 0 | 12 | 18/18 | 8/13 | 459 | 130 |
| D | 892,277 | 0 | 12 | 18/18 | 9/13 | 459 | 122 |
| E | 897,077 | 0 | 12 | 18/18 | 9/13 | 459 | 122 |
| F · v1 | 898,354 | 0 | 12 | 18/18 | 13/13 | 459 | 122 |
| v1 without D | 897,014 | 0 | 12 | 18/18 | 12/13 | 459 | 130 |
| v1 without E | 893,637 | 0 | 12 | 18/18 | 13/13 | 459 | 122 |

* **Checkout and quantity.** In [60 completed episodes](out/orders.json), 12 explicit refusals and 18 missing, incomplete or failed proofs ended without purchase. All 12 wrong quantities were corrected and bought, adding 12 shop actions. All 13 seeded branches and 23 additional controls passed. The wall-clock run reproduced the simulated-clock order output byte for byte.
* **C needs D.** C alone prevented an unapproved checkout in the split-duty interview but could no longer complete that purchase. D reserved both messages and recovered it. Removing D from the final combination replicated the loss. F restored the four remaining pre-selection answers. [Interview evidence](out/interview.json) includes 34 component checks. [Interaction tests](out/interactions.json) passed 23/23, including required questions with 3, 4, 8 and 9 steps.
* **E protects the last affordable request.** With 5,300 microdollars remaining, the ordinary loop yielded to approval and the order still finished. With one or zero left, the variants without E dispatched a 500-microdollar call on each tested route. E and F blocked both routes and withheld the unapproved purchase. At ample balance all four variants finished the approval case.
* **Real work in the mock transport.** The order panel added 26 model requests. Missing, incomplete or failed approval proofs added 75 in total, while affirmative replies saved six and refusals saved 43. Quantity cases were unchanged. The interview panel saved three calls. v0's internal counter missed the asynchronous startup call on each interview, reporting 112 for 125 requests. E brought the counter into agreement. The tests compare proxy requests directly.
* **Preservation checks.** All [62 basket controls](out/basket.json) and [10 route checks](out/routes.json) passed, including sold-out replacements, cheaper alternatives, rejection of edits and maintaining valid approvals. The receipt parser matched 181 of 181 comparable receipts among 192 historical passing orders with known IDs supplied. Eleven lacked comparable receipts. This tests extraction alone. The released records omit the original request and model calls, so they cannot reproduce complete Hero runs.

[The stage runner](stages.py) reconstructs diagnostic inputs in a temporary directory, using [one-based inclusive source ranges](stage-inputs.json) and checking every digest. A–F are cumulative. The intermediate stages use small adapters for APIs that arrive later. B connects the basket observer to the original dispatch, pre-F controls leave selection to the original interviewer, and the variant without D uses the old maximum-message rule. These are isolated comparisons. Only F is the built agent. First differences in the JSON record the one-based case and action index, then the old and new action or question. A shared action name does not prove equal arguments.

## Independent review and G

The [independent review](independent/README.md) passed 43/43 seeded checks and 24/24 renamed-tool episodes, up from 11 and eight respectively. All eight allowed orders remained purchases. All 16 prohibited orders became declines. The renamed store saw 174 model requests against 164 on v0. The review found approval wording, amount and currency errors during development. The final rerun protects these fixes. It does not provide a blind score estimate.

[Experiment G](experiment_g.py) temporarily changes the ordering of equally eligible question topics in memory and restores it after each run. Both sides passed six of [eight paired cases](out/experiment_g.json). Moving glaze forward found one previously omitted answer but displaced the required pattern question in another case. Six cases were unchanged. Each side used eight model requests and three shop steps per case. The loss violates the no-regression criterion. The production path keeps F alone.

## Spend, build checks and remaining risks

[Spend controls](out/cost.json) cover 30 call purposes at six balances, 97,712 rounding assertions, 60 earlier boundary cases, retries, credit errors, cache reuse, late or absent usage, overlapping startup and scarce time. All 18 ordinary scripted full runs finished. Two additional startup tests deliberately billed 6,500 microdollars per response, above the reservation. Both stopped unfinished with no purchase. A provider charge can exceed an estimate once a call has left the agent. A budget projection cannot eliminate this risk.

The episode limit is 48,855 microdollars. With the [assumed validator share](../v1-plan/forecast.json) of 6,700 per episode the projections are $1.66665 over 30 and $4.99995 over 90. Ten previously saved fork_2 log files supplied 2,479 Haiku and 175 Sonnet receipts. No recorded charge exceeded the estimator in those samples. A fresh cap would shorten the configured maximum on 159 Sonnet requests, although their recorded outputs fit. The logs supply historical billing examples only. Current model availability, rates, live truncation, read quality and real Hero costs remain unverified.

1. The [builder](out/build.json) emitted 898,354 UTF-8 bytes with 1,645 bytes remaining under the strict limit. SHA-256 is `1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75`. The entry point, identity, explanatory-text and security checks passed. The default 49 comparisons include Hero. The full public archive scan remains outstanding.
2. The [originality audit](out/originality.json) checked 90 peer inputs with 77 distinct hashes. No unexplained normalized function or long prompt overlap beyond the public reference was found in the covered set. The reachable structural and prompt Jaccards versus v0 were 0.873278 and 0.990702. The static scan found no newly unreachable functions or method collisions. Server acceptance remains unknown.
3. [Execution traces](out/coverage.json) observed all 32 added functions and all 111 added or changed functions. Of the 111, 98 ran through `agent_main` and 13 only in seeded components. This leaves branch coverage and real-world behavior open.

Complex quantity ranges, ambiguous variants of a single SKU, unsupported cart semantics and unusual consent language can still require a read or a conservative stop. The tests do not establish preservation across every catalog, multi-item search or timing pattern. No new inferred product veto was introduced. General decline and ranking changes remain deferred. The independently approved D34 interface runner lacks a compatible Hero protocol. No practice world was run. D37 and live validation remain outstanding.

## Reproduction

Run from `private/oro` with the pinned v1 source checked out. The shared builder writes `dist/agent.py`. The receipt parser uses the local archive from the v0 audit. The extra historical billing comparison is optional. Leave the log path off `cost.py` for a fully scripted check. Simulated startup scheduling can vary the number of already admitted calls in the two injected overloads.

```sh
set -eo pipefail
f=forks/fork_4
p=$f/analysis/v1-build
a=$f/dist/agent.py
python3 -IB "$f/analysis/v0/verify.py"
python3 -IB forks/fork_1/build_fork.py --line fork_4
cmp "$f/agent.py" "$a"
python3 -IB "$p/originality.py" "$a"
python3 -IB "$p/stages.py" | cmp "$p/out/stages.json" -
for t in orders routes interactions experiment_g
do
    python3 -IB "$p/$t.py" "$a" | cmp "$p/out/$t.json" -
done
python3 -IB "$p/orders.py" "$a" --wall | cmp "$p/out/orders.json" -
python3 -IB "$p/interview.py" "$a" --require-duties | cmp "$p/out/interview.json" -
python3 -IB "$p/basket.py" "$a" --receipts | cmp "$p/out/basket.json" -
python3 -IB "$p/cost.py" "$a" ../../local-runs/fork2-v24-2026-12-17/paid
python3 -IB "$p/coverage.py" "$a"
python3 -IB "$p/independent/compare.py" "$a" 1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75 | cmp "$p/independent/comparison.json" -
```
