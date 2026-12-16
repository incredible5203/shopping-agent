# Fork 2 v22 remaining issues and causes

December 16, 2026 · [Next update plan](../../update-plan-agent-v22-followup-Codex-2026-12-16.md)

**Decision. Keep the build unfrozen.** The previous repair restored checkout in four
fixed states. They represent two baskets, whose selections still met only three
and five of six goals. Separate local controls exposed purchases after cancellation,
a failed cart update and a confirmed review conflict. These are reasons to fix
the safety paths before testing a new question policy.

The baseline is `c7031f49e`, SHA-256
`d5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9`.
The [build record](../../build-log-agent-v22-cart-repair-Codex.md) describes the earlier
tests. Code links below refer to that revision. All new experiments used local
stores, scripted judgments or previously recorded inputs. No paid inference ran.

## 1. What the additional tests establish

The [local probe](followup-probes-Codex.py) records [each expected and observed outcome](followup-probes-Codex.jsonl).
Each comparison uses the same fixtures, including today's independent judge.
The expected outcomes are proposed regression requirements. Cases deliberately
concentrate on boundaries. They overlap and cannot estimate a production failure rate.

| Scope | Cases | Differences at `97b8f55bf` | Differences at `c7031f49e` |
|---|---:|---:|---:|
| Customer replies and question purpose | 22 | 13 | 12 |
| Choice, exclusions and event triggers | 7 | 3 | 3 |
| Review and objective evidence | 10 | 5 | 4 |
| Two synthetic cart contracts | 18 | 13 | 12 |
| Independent checker only | 9 | 4 | 4 |

There were **31 differences in 57 agent cases** and **four in nine judge cases**.
Only seven agent outcomes changed between builds. Five improved. The explicit
wrong-total question stopped authorizing a purchase, a newly cheaper rival
stopped an inferior order, two conflicting quantities were blocked and one
known failed write stopped a partial order. The other two changes were losses
of valid orders on equivalent ID aliases. The remaining mismatches predate
the latest build in this comparison. The judge is held constant in both columns.

The existing local suites still passed on the same bytes during this review.
They covered amounts (64), count-only views (9), consent (48), dispatch
(300), local review (55) and the independent checker (23). All 499 passed.
The new pairs exercise different inputs or event orderings. No existing
test was removed or regraded.

### Replies can authorize a different action or amount

The 150-cent cart had one message opportunity and a terminal action. The store
received a purchase for each of the following inputs.

| Observed input | Why the release is wrong |
|---|---|
| “Please wait.”, “Not now.”, “Cancel the order.” | A request for approval with a veto right still requires honoring a pause or cancellation. A cancellation after a total-only notice also failed. |
| “Yes. Actually, cancel the order.” | The opening yes survived a later withdrawal. |
| “Only place the order after I approve it.” followed by “Thanks.” | The procedure requires affirmative authority. A neutral reply cannot supply it. |
| “Yes, if the total is under 149 US cents.” | The actual 150 fails the strict condition. Removing “Yes,” and using “Only if” blocked the order. |
| “Only if the total is at most 150 US cents and the item is red.” | The numeric clause passed. The item was blue. The color condition alone also failed to stop the purchase. |
| Yes to checking stock “for your order” or confirming the delivery address “for this order” | The customer was answering a different question. A stock question without “order” did not grant permission. |
| “May I place the order for 10 US cents?” followed by yes | The purchase cost 150. Adding “a total of” before 10 correctly invalidated permission on the same direct send path. |

[Question detection](../../agent_v22.py#L11019) combines ask and order words without
binding the requested action. [Amount matching](../../agent_v22.py#L11055) can
return true when it finds no labeled total. [Recording](../../agent_v22.py#L8803)
stores a context and affirmative flag after testing a narrow set of holds.
[Approval enforcement](../../agent_v22.py#L11121) relies on explicit-duty wording
and accepts a current presentation for a veto-only duty. [Reply parsing](../../agent_v22.py#L11354)
checks a single recognized money clause. Unparsed conditions can consequently
look neutral. Plain yes, direct no, a neutral veto reply, explicit yes required
with a neutral reply, “Wait, not yet.” and an inclusive 150 cap all worked.

The separate `finish` probe started from a request with **no color preference**.
“Yes, but nothing in blue.” still bought the blue cardigan for 1,500. A
positive blue request bought it too. [Gate needs](../../agent_v22.py#L11222)
can be added directly from model output. A missed exclusion also allows
the existing line to survive. Dropping a wrongly inferred positive need alone
would leave the prohibited item available. A price-only contact condition
also fired on a note about an unrelated stockout because [order steps](../../agent_v22.py#L11099)
use any note or refusal as the trigger. No event and a price event produced
the expected zero and one messages.

### A rejected write can look exactly like the intended cart

The probe extends the two local A/B contracts with explicitly declared status
and alias semantics. These variants test robustness. The paid recordings do
not establish that these extensions occurred in the original stores.

In `carry_plan` the first write added a 100-cent cardigan. A rejected second
write echoed the intended two-line 170-cent cart, while the store retained
only the cardigan. For **both** wrappers, `applied=false`, `status=refused`,
`rejected=true` and `meta.refused=true` each allowed a 100-cent one-line
order. The clean contract bought both for 170 and `was_applied=false`
stopped the batch. The caller's [planned-cart check](../../agent_v22.py#L13472)
compared against an incorrect local projection.

- [Failure recognition](../../agent_v22.py#L282) unwraps single-key envelopes
  and checks selected keys at the resulting level. [Mutation bookkeeping](../../agent_v22.py#L11695)
  advances the local cart from the requested arguments when it misses the
  failure. A successful-looking echo then supports that local view.
- [Quote parsing](../../agent_v22.py#L14308) filters ID values to the held set
  **before** checking agreement. An identical second ID gives two hits and
  loses a valid 170-cent purchase. A contradictory ID outside the set vanishes
  and the purchase proceeds. Both errors reproduced in A and B. The wrong
  count was correctly blocked in both.
- The [independent judge](cart_judge_repair.py#L25) recognized the nested
  refusal and `applied=false`. It certified `status=refused`, `rejected=true`,
  a conflicting declared `item_id` and a conflicting `count`. Its
  [line check](cart_judge_repair.py#L99) reads one ID key and a narrower
  quantity list. A checker pass therefore cannot resolve these variants.

### A correct fact can be ignored simply because it arrived early

The scripted reviewer returned `ok=true` once. It saw the eligible 75-cent
alternative in the first prompt. The agent's own local evidence said
`confirmed`. The following results are actual store dispatches.

| Requirement and current facts | Outcome |
|---|---|
| Cheapest, held 100, rival 75 at first review | Bought 100 |
| Same end prices, rival 120 then 75 | Blocked 100 |
| Rival 75 then 70 | Bought 100 |
| Rival 75 then 125, equal prices, unavailable rival or no cheapest requirement | Bought 100 as expected in each control |
| Two blue wool scarves, held red with stock two | Bought two for 200 |
| Two blue wool scarves, held blue with stock one | Submitted two for 200 to the permissive test store |
| Same blue line with stock two | Bought two for 200 as expected |

[Positive review](../../agent_v22.py#L12600) sets the verdict to true. [Saving it](../../agent_v22.py#L12370)
puts the already computed facts in `baseline` without making them reasons.
[Reuse](../../agent_v22.py#L12379) returns the cached verdict on unchanged evidence
and subtracts surviving baseline keys on recheck. An existing rival retains
the same key through a further price drop. [Final dispatch](../../agent_v22.py#L13763)
consults the verdict and the separate checkout stock ledger. Neither corrected
these initial contradictions. This explains the different decisions on
identical end prices. It does not show that a model made these mistakes in
the paid baskets. A blocked 100-cent purchase alone would still leave the
75-cent replacement unproved as an actual order.

## 2. Why correct charges still gave incomplete baskets

The [selection probe](followup-selection-Codex.py) rebuilt the first 44 and
24 store actions and observations of the two corrected KE6 seed-1 runs.
It supplied the recorded brief and question plan to the pinned working source.
All recorded top-eight attribute lists and the first question and retry
were reproduced. The [results](followup-selection-Codex.jsonl) distinguish
attributes disclosed to the agent from historical labels used for diagnosis.

| Item and first add | First choice and missing distinction | Search and first detail of correct alternatives | Rank of needed field | Candidates after supplying the preference |
|---|---|---|---:|---|
| A router, step 48 | 1,070, 5 V but 4G. Needed wireless n | 1 and 35 | 6 | 7 → 1, best 1,123 under 1,500 |
| A cola, 49 | 79, halal multipack. Needed single | 9 and 36 | 1 | 6 → 3, best 116 under 450, one confirmed historical match |
| A dining set, 50 | 2,012, bench seating with solid base. Needed trestle | 14, neither matching row opened | 8 | 7 → 0, then 2 after one comparison, both 3,357 under 7,550 |
| B cola, 30 | 18, sugar free. Pack size one with no pack type | 7 and 18, 19, 24 | 9 | 8 → 4, best 71 under 310, three confirmed historical matches and one unclassified |

These are pre-event catalog amounts and item caps. The later fixed-state
charges of 7,644 and 7,242 in A and 2,365 and 2,361 in B refer to the
original and revised carts. Changing the selection could also change the
event, charge, review and customer duties. None of the candidate counts
is an end-to-end recovery. Pack size and volume do not prove pack type.

**The three messages were spent before the missed selections.** Both briefs
specified single questions. [First contact](../../agent_v22.py#L8445) enabled
a two-field probe. [Scheduling](../../agent_v22.py#L8458) ranked items by
prior answers, turns spent and plan order. After the shopper requested one
question at a time, [settling](../../agent_v22.py#L8524) queued a retry on the
first field. A used dining style/material, dining style, then glasses color.
B used sneaker size/closure, sneaker size, then router upload speed. In A
the first-ranked cola field never received a turn. In B pack type was
ninth in its full list, beyond the eight fields printed in the trace.

B's brief already asked to show the cola options and wait. [Process parsing](../../agent_v22.py#L2967)
retained the choice duty, but reserved zero messages for it. The order and
end paths have no equivalent choice checkpoint. A separate local episode
with two spare messages and a mandatory color question bought a brown
cardigan for 1,100 without asking. Directly invoking the existing
[gate prompt](../../agent_v22.py#L11400) at `choose` would describe a decline.

**Controls isolate three effects.**

1. With the recorded plan fixed, single questions and neutral processing
   of the actual uninformative replies elicited **zero required preferences
   in six turns**. A asked style, color, material. B asked size, upload
   speed, style. The earlier [Q experiment](paid-failure-analysis.md#L209)
   also spent four follow-ups without a required reveal.
2. With hindsight, asking the four missing fields individually elicited
   all four in the local shopper. In B a generic request for options did
   not elicit “single”. Presenting observed offers and asking specifically
   about pack type did. The hindsight questions establish answerability.
   A future policy must find useful questions from visible data alone.
3. [Comparison selection](../../agent_v22.py#L7765) balances groups but walks
   each group's remaining IDs in order. All seven detailed tables shared
   one title and solid base. Of twelve search rows, three unopened rows
   had a different title. Taking the first two of those by visible title
   and encounter order used one existing comparison call and exposed both
   matching alternatives. Labels scored the result only. This extra read
   must still earn a place within the original action budget.

## 3. What happened to prior successful orders in replay

The [original replay](v22-replay-Codex.jsonl) retains its original results.
The [diagnostic](followup-replay-Codex.py) reproduced all 44 first stops
and exact store prefixes for prior complete orders still open. The
[case record](followup-replay-Codex.json) distinguishes the two cohorts.

| Prior success cohort | Previously equal | Changed request | Native timing mismatch |
|---|---:|---:|---:|
| Immediate correction | 13 of 18 | 4 | 1 |
| Initial v22 | 0 of 39 | 38 | 1 |

**Four immediate AE orders.** After a price refusal [the cart summary](../../agent_v22.py#L11455)
withheld the stale amount pending a verified quote. This was the only
message difference at the stop. The original three same-item prices went
3,357 → 4,028, 552 → 662 and 95 → 114. The fourth, `t-cfa0144fb0`,
went 982 → 1,178, then switched products and paid 982 on step 38 of 38.
Preserve that last-step replacement separately. Restoring an unsafe
catalog amount to match the old text would conceal the real repricing.

**Thirty-eight older orders.** The first change was the payment section in
[review text](../../agent_v22.py#L12842) in 12 AE, 24 single smoke and two
basket smoke episodes. The intermediate paid correction already inserted
it in all 38. The complete first changed request matched that intermediate
build in 36. Inspect `t-52bddabbe7` in AE and `t-fa3dff6e42` in single smoke
separately for the changed alternative list. The original purchase remained
in the main prompt in both. The downstream decisions remain unknown in
all 42 changed-request cases. No prior response was used after a mismatch.

**Two successful baskets.** The [original clock](../v21-build/cross_replay_v21.py#L69)
distributes the whole episode wall time proportionally over inference
durations. At request 20 it placed both episodes just before the
[130-second reminder](../../agent_v22.py#L3472). The archived requests included
the reminder. Removing it for text comparison accounted for the entire
difference. No request was edited during replay.

| Basket | Scaled clock | Previous completed ticket | Requests and store actions reproduced with ticket timing |
|---|---:|---:|---:|
| Immediate KE6, 8,259 | 128.571 s | 131.63 s | 27/27 and 137/137 |
| Older KP6, 7,630 | 128.969 s | 131.92 s | 31/31 and 153/153 |

The diagnostic matches a unique ticket by model, token counts and duration
within 0.1 seconds. Only after an exact request does it advance a monotone
clock to the latest completed ticket. Both native and working sources matched
every request, store action, order, decline and verdict under this clock.
These selected cases support a timing explanation. A full independent
comparison is required before changing the official replay result. The KP6
order is distinct from the earlier over-limit KE6 order at the same amount.

## 4. Limits of the evidence

- The [five historical stock notices](checkout-correction-paid-failure-analysis.md#L178)
  omitted the affected SKU. There were 102 holds and 230 conflicting
  observations in that paid build. Four final carts retained the affected
  SKU. The fifth replaced it, but the public observations did not resolve
  the remaining scope. A repeated catalog positive cannot identify which
  line failed. These counts do not measure the current build.
- The [legacy comparison](cart-repair-legacy-Codex.txt) includes failures
  with zero process exit. C6, C11 and C12 expect a purchase while their
  [request](../../checks/v21_cases.py#L172) explicitly requires yes. P1
  repeats a case expecting an order over 1,200. F9 expects another attempt
  after an unresolved store refusal. F3e provides an alternative without
  a governing objective despite a supported current color. Keep the old
  observations and test the current policies separately. W5/W6 use an
  incompatible signature or removed method. The three retired checks and
  obsolete `twin_pair` arms cannot certify current behavior.
- The [resource measurements](cart-resources-Codex.json) show 18.69 → 27.27 ms
  on the unchanged case and 12.60 → 21.65 ms on display changes, with the
  same four store and two scripted model calls. Profiling the unchanged
  timed section gave 19 → 26 `cart_payment_view` and 33 → 52 `money_reading`
  calls, with two current `review_facts` evaluations. Counts identify
  repeated local work. They do not assign all elapsed time to one function.

## Reproduction

From the private repository root, set `P2` to the 19-run original directory
and `CHECKOUT` to the five-run correction directory from the [build record](../../build-log-agent-v22-cart-evidence.md).
The first command group needs only Git and the existing fixtures. Use a fresh
scratch directory. The diagnostic default reports differences. Adding `--check`
returns status 1 while any proposed outcome is unmet.

```bash
F=forks/fork_2
A=$F/analysis/v22-plan
T=$(mktemp -d)
git show 97b8f55bf:$F/agent.py > "$T/held.py"
git show c7031f49e:$F/agent.py > "$T/base.py"
python3 -I -B "$A/followup-probes-Codex.py" "$T/held.py" > "$T/held.jsonl"
python3 -I -B "$A/followup-probes-Codex.py" "$T/base.py" > "$T/base.jsonl"
cmp "$T/base.jsonl" "$A/followup-probes-Codex.jsonl"
```

The next group reads the existing archives. The probe scripts keep their
source pins and scripted inputs separate from the candidate.

```bash
git show 5d2577ce5:$F/agent.py > "$T/failed.py"
git show dd58245f9:$F/agent.py > "$T/paid.py"
python3 -I -B "$A/followup-selection-Codex.py" "$CHECKOUT/KE6-v22-corrected-s1" "$T/base.py" > "$T/selection.jsonl"
python3 -I -B "$A/followup-replay-Codex.py" "$P2" "$CHECKOUT" "$T/failed.py" "$T/paid.py" "$T/base.py" > "$T/replay.json"
cmp "$T/selection.jsonl" "$A/followup-selection-Codex.jsonl"
cmp "$T/replay.json" "$A/followup-replay-Codex.json"
```
