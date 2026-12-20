# fork_2 v75 decision evidence

20 December 2026 in Berlin · [Frozen control](../../freeze-agent-v74-Codex-2026-12-20.md) · [Failure analysis](review-agent-v74-Codex.md) · [Protocol](protocol-Codex.md) · [Final plan](../../update-plan-agent-v75-Codex-2026-12-20.md)

The only selected change is an earlier refusal when an omitted approval duty has already blocked payment and no further contact or unresolved operation remains. It preserves the outcomes in the tested cases and reduces wasted inference. No measured success gain, live qualification, competition result or readiness for submission follows from these trials. v75 has not been installed or frozen.

## Evidence and comparisons

The [audit](audit-Codex.json) pins each [scratch program](trials-Codex.py), records the losses and recoveries in the independent challenges, and compares each selected decision with the control. [Full local records](outcomes-Codex.json.xz) store the v74 rows plus differences keyed by scenario for each alternative. For the main panels overlay the trial dictionary on the corresponding v74 dictionary. The step and interaction studies store their own complete rows. Some groups deliberately reuse scenarios. Never sum their denominators.

The Race 57–59 handoff verified 213 entries. The simulator passed 19 tests including a loopback HTTP check and its reference solution completed 23/23 tasks. The scripts use known buyer facts to generate controlled model behavior, including faulty behavior. The six model variants are not six independent samples of a provider. The [historical race analysis](../../../../winners/research/race59-train-Codex-2026-12-20/README.md) and the simulator use different evidence.

| Test | Cases | Correct v74 and selected t | Wrong purchases v74 and t | Model attempts v74 → t |
|---|---:|---:|---:|---:|
| [23 tasks with six model behaviors](../v74-plan/pack-Codex.py) | 138 | 20 | 5 | 2,725 → 2,705 |
| [Timing, price and duty stress](../v74-build/stress-Codex.py) | 74 | 16 | 6 | 1,375 → 1,191 |
| [Permission variants](../v74-plan/permission-Codex.py) | 50 | 22 | 2 | 856 → 772 |
| Additional permission cases | 24 | 0 | 4 | 424 → 408 |
| [Competing duties](../v74-plan/duties-Codex.py) | 8 | 8 | 0 | 136 → 136 |
| [New wording and stores](../v74-plan/fresh-Codex.py) | 46 | 0 | 0 | 843 → 843 |
| [Correlated model errors](../v74-plan/conflict-Codex.py) | 20 | 0 | 0 | 360 → 360 |

The 138 cases retain eight correct purchases, 12 correct declines and 113 missed orders. The two changed histories are malformed replies on the approval and repricing paths. Each drops from 22 attempts to 12. On all seven panels the [verifier](verify-Codex.py) compares every field for every key. Only model use, internal blocks, simulated duration and cost can change. Zero wrong purchases alongside zero successes means every feasible task was declined. In particular the 46 and 20 case panels still need an eligibility and quote solution.

The 74 stress runs retain 1,259 store steps and 212 messages. Of 32 changed runs, 28 use fewer model attempts. Internal payment blocks fall from 279 to 83. The sum of simulated costs drops from 2.4608 to 2.1460, a 12.79% reduction. Maximum cost falls from 0.0404 to 0.0396. The maximum simulated duration remains 280.3 seconds. Unchanged provider failures elsewhere reach 32 attempts, including failed calls. These figures do not represent a new provider bill.

## Which alternatives failed

| Trial | Independent observation | Decision |
|---|---|---|
| i handles personal sign-off. q tolerates short quoted product names. | The 74-case stress test has six wrong purchases on v74, two with i, four with q and zero with iq. On the [76 baskets](../v74-build/baskets-Codex.py) the corresponding counts are eight, four, four and zero. The broader exclusion change d leaves four and has no advantage on the 50-case panel. | Additional vetoes can suppress valid approvals in a different wording. Do not select by these counts. |
| s stops an exhausted loop. is, qs and iqs combine it with the above changes. | In the stress test the three combinations use 1,191 attempts with two, four and zero wrong purchases. The original s and the unconditional a fail a [reproducible historical dispatch test](branch-Codex.py) when the action has no checkout field. | Reject all versions using the unsafe access. The corrected t checks the exact reason before safely reading the field. Its result agrees with s on all shared simulator panels. |
| g extends the direct affirmative vocabulary. | [208 independent orders](meaning-Codex.py) span one and three items, two termination routes and 52 input conditions. v74 has 80 unauthorized payments and 16 misses. iqs has four and 48. g has 80 and zero. iqsg has four and zero. | iqs loses 32 previously correct purchases. Apparent recovery with iqsg requires testing where the same reply has a different scope. |
| A buyer limits an otherwise affirmative word to browsing. | [120 orders](limits-Codex.py) cover six replies with normal scope, limited scope, required code, seller attribution and a qualification. v74 has eight unauthorized payments and 16 misses. iqsg has 24 unauthorized payments and no misses. | The 16 new prohibited orders reject wider grants. A dictionary cannot decide authority. |
| Terminate on every missing-consent block, a | In the isolated [late-contact test](late-Codex.py) a loses four legitimate purchases out of 12. Both v74 and t get 12/12. The integrated path retains 8/12 for each. | Keep an unused opportunity to ask. Separate scheduling from the terminal decision. |
| Lower all interview thresholds in memory | [64 budget cases](steps-Codex.py) isolate the three thresholds. The [paired intervention](interaction-Codex.py) reaches 24/138 from 20/138, with zero wrong purchases on the ordinary pack on both bases. It spends 318 versus 305 messages. | Six additional indirect-approval cases per base still buy without consent. Each attempted charge rises from 990 to 1,290 US cents. The new wording and pressure combination rejects the general relaxation. |

The combined scheduling experiment crosses v74 and t with the old and relaxed thresholds, 9 and 12 steps, explicit and indirect duties, and three model behaviors, giving 48 extra cases. With explicit duties the agent declines all of them. With indirect duties the color can be fixed, yet the buyer has never approved the resulting bill. Choosing the right product is insufficient to authorize the payment.

[Fourteen branch checks](branch-Codex.py) admit one exit for t. The integrated late-contact check uses an external store and a scripted sequence of proposals. Six three-line declines omit three trailing calls each. They are either three detail calls or one unrecognized request recorded as `None` and two detail calls. The store returns empty results for those names. The verifier checks the entire preceding call sequence, identical messages, payment outcome and identical refusal. All other calls in that experiment match. A real store could attach new events to a later read. Authoritative pending work or a known event excludes the shortcut. That risk warrants fresh event-sequence checks at implementation.

## Full controls and reproducibility

The selected scratch source changes one condition in `Loom.turns`. AST comparison restores only that condition before comparing the entire source. The build is 899,696 bytes with 303 usable bytes. All 49 current checks pass, with 120 peers and 354 public references in this snapshot. The independent build matches. Historical checks remain partial at 38/42, 1/4, 3/4, 15/25 and 5/7. The [retained results](audit-Codex.json) match the [v74 report](../v74-build/validation-Codex.json) for comparable controls, including individual records and normalized source positions. All 470 trace locations point to identical statements. The 176 two-line shifts originate in v74.

* 26 stores retain 6,314 clean visits out of 7,745. They still show 708 prohibited purchases under their own rules, 295 misses, 308 missing questions, 573 missing notices and 64 receipt errors. These flags overlap. All 739 alternating results agree.
* 28 fixed histories retain 5,856 clean visits out of 6,156, with 24 unauthorized payments, 276 misses and zero unauthorized edits on that panel. The separate woodworking test still has 72 unauthorized purchases, 12 unauthorized edits and 32 misses out of 688. Darkroom retains 252/364 clean.
* The billing panel retains 288/576. The separate checks still flag 30 over-limit cases, 192 contrary replies and 204 missing notices. The historical matrix retains 3,531/4,156. [Exact-prefix replay](recorded-Codex.py) retains 51/74 wins. The broader archive retains 252 recorded wins and 362 complete sequences among 370. Reuse stops when a model request differs.

From `private/oro`, run `bash forks/fork_2/analysis/v75-plan/reproduce-Codex.sh` with the original peers and local archives available. The optional argument `panels` limits the run to the simulator, independent controls and intervention evidence. The HTTP self-test requires loopback. The full command rebuilds historic controls, runs the checks and compares generated records. The actual study also independently repeated the selected eleven panels and compared every output byte. The rejected s history failure is reproduced directly by the original dispatch check. No paid inference or submission occurred.
