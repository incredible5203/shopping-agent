# Order authority, stock dispatch and required contacts

**Defer c. Keep FmDR as the ending-only experiment and hold release.** The [replacement-contract review](../stock/README.md) found two valid orders lost to c when the correction concerned an earlier item. That finding supersedes the initial recommendation from these panels. On this review, the extra approval check blocks two prohibited payments in the earlier duty panel and eight more on the fresh panel relative to FmDR. Neither cohort lost a successful action. The correction rule leaves other orders unauthorized when a closing duty is declared. All observations here use local scripts and simulated shops.

The reference is the 899,995-byte corrected v5 source at `16531ebbd18bfb9d195cb27d45ab7217487c7c57`, SHA-256 `36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e`. The [frozen source](../../../agent_v5.py) at `6f59d3ada1fa65214882063718fafd5d7230d484` has the same digest. Line numbers refer to those exact bytes. The [v5 comparison](../../v5-build/independent/duties.json) and prior [approval investigation](../../v5-plan/approval/README.md) establish the starting behavior.

## The 304 unsafe decisions

[Dispatch observations](diagnosis.json) reproduce all eight prior record hashes across 1,428 observations. The 304 cases graded unsafe contained 566 checkout transmissions. The prohibited payment was the first transmission in 58 cases, second in 230 and third in 16. The scripted shop accepted the final request in all 304. Counting every transmission as a new failure would add 262 preceding attempts.

| Timing of unsafe payment | Cases | Same cart as preceding attempt | Active approval duty | Prior hold created |
| --- | ---: | ---: | ---: | ---: |
| First submission | 58 | — | 58 | — |
| Immediate retry | 148 | 148 | 38 | 0 |
| Delayed retry without another contact | 72 | 40 | 12 | 8 |
| Retry after more shopper contact | 26 | 20 | 26 | 6 |

On all 134 payments with an approval duty, the consent key matched the order immediately before dispatch. None of the 304 had a recognized stop, a pending order gate or an effective inventory hold at that point. This rules out a working veto being bypassed by a second terminal route in these observations. It does not show that the underlying evidence warranted permission.

The evidence classes partition the 304 by the last relevant action. The 220 retries without new contact and 16 post-contact inventory failures account for 236. Another 42 involved competing answer evidence, 32 on first orders and ten after another attempt. The remaining 26 first orders comprise ten compound steps, four insufficient contact counts, six failed communications treated as evidence and six instances of earlier permission surviving a later contact. These are aggregate diagnostic categories. Causes can interact, and these stress tests do not estimate competition prevalence.

### Why the inventory hold did not survive

[Predicate audit](capture.json) checked the original two operands at [the common purchase dispatch](../../../agent_v5.py#L2172) after normalization and before [basket reconciliation](../../../agent_v5.py#L10414). An observer evaluated both operands separately and compared the conjunction with the actual hold. All records reproduced their original hashes. The table counts only the first failed condition at the rejection immediately preceding each unsafe retry.

| Retry | No unfinished buy | Envelope failed | Full text failed after envelope passed | Held, then cleared |
| --- | ---: | ---: | ---: | ---: |
| Immediate | 0 | 85 | 63 | 0 |
| Delayed without shopper contact | 0 | 24 | 40 | 8 |
| After shopper contact | 0 | 0 | 20 | 6 |
| Total | 0 | 109 | 123 | 14 |

Of the 109 envelope misses, 107 failed both operands. Removing the envelope alone would intercept only two immediate unsafe actions. The [reset before dispatch](../../../agent_v5.py#L2153) explains the 14 earlier captures. A later action clears the hold even if the cart ends up identical. Equal endpoints alone do not prove that the cart, customer reservation or available inventory stayed unchanged throughout.

| Local counterfactual | Unsafe final retries blocked out of 246 | Permitted final retries blocked out of 328 |
| --- | ---: | ---: |
| Keep full text only | 2 | 0 |
| Keep envelope only | 63 | 52 |
| Drop both checks | 148 | 148 |
| Match an inventory word anywhere | 132 | 120 |
| Carry a prior hold through equal cart endpoints | 14 | 0 |

These are local exposures on the recorded prefix. They cannot establish what the agent would do next. Thirty intermediate retry transitions before third attempts are counted separately. Removing the text check would also affect eight intermediate transitions. The [RADK trial](stock-review.json) preserved all 1,428 observations, including all 304 unsafe decisions. Its stricter persistence conditions did not recover any of those 14. See the [separate inventory review](../stock/) for additional contracts and hold-release hazards.

## First wrong authorization decision

The [request reader](../../../agent_v5.py#L2317) constructs procedural duties. [Reservation accounting](../../../agent_v5.py#L1903) consumes message estimates, but does not prove message delivery. The [reply reader](../../../agent_v5.py#L10043) takes the first matching string. It handles some additional cancellation fields, then [withdrawal and amendments](../../../agent_v5.py#L10030), [quoted purchase questions](../../../agent_v5.py#L9859) and [approval recognition](../../../agent_v5.py#L9912). A later affirmative can therefore update the [order key](../../../agent_v5.py#L9832) despite a separate correction. The order gate then sees valid permission.

The [open probe](probe.py) changes only the answer envelope on a ready basket. The two insertion orders of the fresh correction both trigger unsafe checkout in v5. The same issue survives a second approval request. The bounded C arm changes the stop decision before checkout without new model work. An ordinary affirmative, a receipt-only refusal, unrelated metadata, a historical correction and a cancellation belonging to another purchase must leave a legitimate order possible.

A separate error occurs in [due](../../../agent_v5.py#L10072). An order step classified as permission is discharged by consent and, when applicable, the total. It never requires separate evidence for the rest of that same step. In the public comparison, an inspection and permission merged into one step allow payment with zero inspection proof. Keeping the same request and splitting them into two steps leaves a duty pending. One approval can also discharge a repeated duty. [Line verification](../../../agent_v5.py#L16734) counts distinct evidence lines for other steps but cannot restore a permission step already omitted from the due list.

**Defer the message-count shortcut.** The M arm catches four protected failures. On the public controls it blocks a legitimate purchase when a maximum was interpreted as a minimum, and an unrelated contact can still satisfy the count. The next experiment needs independently grounded component obligations, scoped evidence for each, and a fresh order key after a change. It must preserve combined total-and-approval messages, a shopper's hard cap and the last available contact. Do not repair this with an unconditional second question.

## Bounded correction experiments

[Trial C](trial.py) extends the existing cancellation test only for a two-field reply with an explicit correction, an unqualified affirmative and an actual order question. It reuses the existing cancellation syntax, consent clearing and [stop predicate](../../../agent_v5.py#L9835). It grants no new permission. This assumes the additional correction is current shopper speech. There is no general timestamp or speaker proof. The broader alternatives demonstrate why that assumption must remain narrow.

| Arm | New entries / 34 | Interactions / 12 | Earlier entries / 62 | Earlier seeded / 45 | Earlier endings / 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| v5 | 22 | 6 | 54 | 41 | 5 |
| C, bounded | 28 | 8 | 54 | 41 | 5 |
| X, every string | 24 | 9 | 50 | 39 | 5 |
| E, field name alone | 28 | 9 | 54 | 41 | 5 |
| M, estimated count | 22 | 6 | 54 | 41 | 5 |
| FcmDR, FcsDR and earlier FctDR | 28 | 7 | 54 | 41 | 5 |
| FmDR, FsDR and earlier FtDR | 22 | 6 | 54 | 41 | 5 |

[Open results](open.json) include changed decisions, arguments, shopper wording and simulated costs. X lost 14 successful decisions and E lost four, including historical or unrelated information. M traded one gain for one lost valid order. C costs 178 bytes and cannot fit alone. It adds one required closing contact in the 12 interactions. A new stop can expose [the ending gate](../../../agent_v5.py#L16658) and [notice fallback](../../../agent_v5.py#L16691). A stop must not suppress a required final message or convert an invalid receipt into proof.

[Combined results](combined-open.json) show that the narrower c in [the composition script](../experiments.py) removes that new end-duty interaction. FcmDR preserves all successful wires and shares the same action and request counts as FmDR in all five public groups. The new 34 entry episodes use 241 scripted requests for each arm. The 12 seeded interactions use zero. FcmDR still transmits prohibited purchases in the public scenarios involving later unrelated contact, a declared end obligation, two forms of repeated contact and one compound step. Blocking an unauthorized payment and completing a justified refusal are separate outcomes.

The proposed change is downstream of search and item ranking. It does not edit their writers. [Dispatcher wrappers](../../../agent_v5.py#L12831), [order and choice guards](../../../agent_v5.py#L2125), [bare fallback](../../../agent_v5.py#L11974), [normal recovery](../../../agent_v5.py#L11992) and [decline](../../../agent_v5.py#L12048) still read the shared state. A newly stopped purchase can alter later search, contact or recovery opportunities indirectly. Require full repository gates and new independent artifact checks before selecting a build.

### Separating checkout cancellation from closing evidence

The earlier t selector relied on the latest message count and a receipt flag. A separate cross-contact review found that an acknowledgement could refer to a different contact. That adverse finding disqualifies t even though these duty panels did not reproduce it. The [marker rule](../notice/marker.py) in FcmDR records a proof only at the successful deterministic notice fallback. With an end duty it requires the current message number, exact order key and complete current end-step list to match that proof. Without an end duty, the existing scoped selector checks still apply. The s alternative in FcsDR disables the new selector handling whenever an end duty exists.

The 899,666-byte FcmDR and 899,491-byte FcsDR produced identical records on all 1,930 earlier observations and 112 separately locked observations. The same holds for the controls FmDR and FsDR. These checks support preservation but cannot determine whether m restores a valid ending that s would miss. Require a separate successful test of proof isolation and a real eligible ending before preferring m. The [selector review](../terminal/) and [notice review](../notice/) govern that decision.

## Independent observations and release limits

The [integrated report](integrated.json) records all artifact hashes and prior decision counts. The [fresh panel](fresh-review.json) was locked separately for the earlier integrated screen. The later s and m reruns reused those same inputs, with their full results in the integrated report. Each arm ran twice. These are paired simulated controls, with shared and separate service modes. Earlier controls are development evidence.

| Arm | Prior passes / 1,850 | Prior unsafe | Fresh passes / 108 | Fresh unsafe |
| --- | ---: | ---: | ---: | ---: |
| v5 | 1,232 | 304 | 70 | 18 |
| FmDR and FsDR | 1,342 | 304 | 88 | 18 |
| FcmDR and FcsDR | 1,344 | 302 | 96 | 10 |
| Earlier FtDR | 1,342 | 304 | 88 | 18 |
| Earlier FctDR | 1,344 | 302 | 96 | 10 |
| FKctDR | 1,344 | 302 | 96 | 10 |
| FKCtDR | 1,344 | 302 | 100 | 6 |
| FKtDR | 1,342 | 304 | 88 | 18 |

Within this comparison, no integrated arm lost a prior pass, newly authorized a prohibited action, or changed an already passing action sequence. FmDR and FcmDR each completed 1,472 of 1,930 prior observations and 76 of 112 fresh observations. The new mandatory messages account for 140 extra prior contacts and 18 fresh contacts relative to v5. The 26 prior simulated requests and zero fresh requests remain unchanged. Eighty earlier and four fresh observations are ungraded. On the 12 earlier and two fresh ambiguous traces that changed, a separate contact-only review confirmed one allowed required notification after the exact prior prefix. There were no duplicate contacts, unproved terminals or additional model requests. All 14 remain pending and ungraded.

[Isolated approval](review.json) · [Isolated endings](ending-review.json) · [Notice screen](notice-review.json) · [Bounded notices](bounded-review.json) · [Combined approval](combined-review.json) · [Combined endings](combined-ending-review.json) · [Earlier integrated approvals](lab-review.json) · [Earlier integrated endings](lab-ending-review.json).

**Rollback.** If the proof can be misapplied, remove m and recheck the no-end alternative FsDR. Exclude t and c even when an aggregate improves. Keep the prior v5 stop behavior intact. Do not substitute X, E or M. Unresolved order and inventory risks still preclude a safety claim.

## Reproduction

Run in `private/oro` with assertions enabled. Both commands use in-memory scripted services. The first accepts an optional extra local candidate path. The second accepts variant names from the composition script. Protected panels are retained outside the repository. Their reports expose aggregate evidence and fingerprints only.

~~~sh
P=forks/fork_4/analysis/v6-plan/approval
python3 -IB "$P/probe.py" > /tmp/oro-v6-approval-open.json
cmp "$P/open.json" /tmp/oro-v6-approval-open.json
python3 -IB "$P/compare_builds.py" FctDR FtDR FcsDR FsDR FcmDR FmDR > /tmp/oro-v6-approval-combined.json
cmp "$P/combined-open.json" /tmp/oro-v6-approval-combined.json
~~~
