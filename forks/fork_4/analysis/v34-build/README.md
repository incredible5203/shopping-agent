# fork_4 v34 build and verification

December 19, 2026 · [Revised plan](../../update-plan-agent-v34-2026-12-19.md) · [Edits](../v34-plan/trials.json) · [Race 58 review](../v34-race58/README.md) · [Audit](out/verified.json) · [Reproduction](replay.md)

The [v33 control](../../agent_v33.json) is pinned at `9664beb403a54d5897ce8f5b18b60aff5e3f5794`. The original measurements are at `1be645a69b07c43670431fa145f9669e25707765` and the reviewed plan at `d6f6c96b57a61da24ca81fe77053c03affa7337f`. Verified both sets before applying Q and I, each old span exactly once. [Source](../../agent.py) at `80f611718496015e964d15511c72da56231bbd2c` and [distribution](../../dist/agent.py) match the selected trial exactly, 898,637 bytes, SHA-256 `a24724bcd7ef687d05240435938098128dc3e8c3022d6b56b049f6e3763e6143`. The exclusive size bound leaves 1,362 usable bytes.

* **Q.** [Runtime.act](../../agent.py#L2535) separates review eligibility from transport freshness. A direct current detail must match the requested ID, have a consecutive integer step, add one transmission and explicitly report neither replay nor completion. The grouped offset must be attributable to verified extra reads without leftover or discarded observations. [CartLines.field_details](../../agent.py#L11344) keeps an explicit adverse value when multiple full-row fields agree after trimming and case folding and the item previously matched. Existing conflict and correction paths stay in place. Q creates no new permission to purchase.
* **I.** [CartGate.message_evidence](../../agent.py#L10753) recognizes explicit instructions in another answer field to wait for a reply to this request, wait until the amount has been reviewed, or hold off on placing or submitting the order. The order question, conflicting second field, absent confirmation marker and no pending end duty still constrain the rule. Acknowledgment alone grants no permission.
* [Source index](out/index-source.json) and [distribution index](out/index-distribution.json) agree on these three methods. No new method or persistent state appears. The rejected currency and notice variants, retry changes and broad end-duty veto are absent.

## Reproduction on each file

[Source jobs](out/jobs-source.json) and [distribution jobs](out/jobs-distribution.json) each cover 190 jobs in separate interpreters. A record identifies the physical file passed to the driver, row count where applicable and result digest. The audit checks the digests against [the pinned plan](../v34-plan/out/verified.json). The two timing checks per file run separately from the other jobs. Captured actions, arguments, shopper messages, terminal status and costs are part of the comparisons where the relevant driver records them.

| Group | Evidence per path | Result |
| --- | --- | --- |
| [131 families](../v34-plan/out/chosen-rows.json) | 16,598 rows | 16,540 unchanged. Of 58 changes, 54 stop wrong purchases and four avoid an unnecessary action on an already blocked path. |
| [Eight further planning panels](../v34-plan/README.md) | 857 rows | 93 wrong purchases stopped. Two other changes avoid an unnecessary leg. All observed valid outcomes retained. |
| [Historical drivers](../v34-plan/out/chosen-legacy.json) | 34 | 27 match the reference, six retain earlier differences and one retains the known rejection. |
| Diagnostics and regressions | 25 | [Decision panels](out/panels-source.json) retain 504 of 511 graded decisions across 523 observations, 211 supported purchases, zero prohibited orders on this panel and 2,367 scripted calls. |
| [Race 58 source](out/race-source.json) and [distribution](out/race-distribution.json) | 639 cases in nine panels | All match both the QI trial and v33. The 33 adverse cases keep the total pending. This includes unresolved missed purchases. |

Across 131 families, 22 early interventions save one request each and 36 holds add 138 requests at USD 0.00015 each. The 857 further observations include 90 additional requests in the notice cases and 36 in first-contact cases. In a separate [36-run scripted meter](../v34-plan/out/chosen-audit-cost.json) the count rises from 258 to 294 requests and cost from USD 0.0387 to 0.0441. Panels overlap. No count estimates a paid score.

The [attempted histories](../v34-plan/out/chosen-audit-coverage.json) and [accepted prefixes](../v34-plan/out/chosen-audit-accepted.json) preserve the earlier v26 boundaries for 283 successful purchases and 88 justified refusals among 540 tasks. The [separate history check](../v34-plan/out/chosen-check-history.json) matches 65 of 74 through the recorded endpoint, including all 44 credited histories. No transcript extends beyond its first changed request. The 155 flags across 14 older families and two prior [prefix differences](../v34-plan/out/chosen-audit-prefix.json) stay visible. This evidence shows no recovery of historical missed purchases.

The additional Race 58 checks reproduce 64 question fixtures, 25 disclosure tests per version and 258 nonempty basket observations with four mutations each. Loading sorted JSON initially changed eight prompt digests in the mixed-answer rows. The original generators restore reply field order and reproduce all rows exactly. The retained reordering control still sees those eight prompt changes on both files and no other difference in those controlled responses. A live model could respond differently to a changed prompt.

## Independent cases after fixing the source hash

These fixtures compare frozen v33, source and distribution on the same inputs. Each additional panel has a baseline row map and per-path changes. Use the union of the baseline and the changes to recover a file's rows. The action and store labels are local to the panel. In particular, a prevented wrong order does not earn credit for a correct refusal.

| Panel | Cases | Wrong orders v33 → v34 | Supported outcomes preserved | Checks |
| --- | ---: | ---: | ---: | --- |
| [Window catches](out/fresh-catches.json) | 120 | 44 → 42 | 34 | Direct and four-item reads, leftover or discarded responses, wrong offset, replay, identity, mixed fields, prior match and prior conflict. |
| [Two-character identifiers](out/fresh-short.json) | 120 | 47 → 47 | 55 | Same stores with shortened IDs. Existing evidence gap remains. |
| [Order question](out/fresh-later.json) | 192 | 112 → 72 | 80 | Both response orders, quotes, negation, unrelated instructions, message limits and final duty. All 192 complete. |
| [First contact](out/fresh-initial.json) | 192 | 42 → 27 | 30 | 144 graded. All 48 preference-first rows unchanged. Both files keep the baseline's 155 completions. |
| [Spend and steps](out/fresh-limits.json) | 48 | 24 → 0 | 24 | 48 completions, 272 requests each. Four spend levels crossed with three, six or ten steps. |
| [Charge and answer](out/fresh-price.json) | 72 | 6 → 0 | 4 | New charge, explicit hold, denial and instruction about a separate invoice. Eight ungraded orders remain. |
| [Reservations](out/fresh-conditions.json) | 129 | 17 → 17 | 87 | Same retries, 15 completions and 969 scripted requests. |

The two prevented product purchases are precisely the prior match changing to a triple adverse value on a direct read and a verified four-product group. The latter ends the detail at step six with three transmissions and three verified extra reads. Both save a request and a shopper contact. No stale or mismatched detail gains authority. The first dispatcher check expected one wire action for each requested action, overlooking a queued or discarded read. The final fixture includes the extra transmitted read in the exact expected sequence. In both ID lengths the discarded-read plus mismatched-ID pair leaves two different cart states. The store holds two units, the local cart is empty and the fixture stops before the order gate. All four divergences are present on v33 and v34 and receive no recovery credit.

The 40 later-contact changes add three requests in 30 cases and six in ten. The 15 initial-contact changes add three in ten and six in five. The increases cost USD 0.0225 and USD 0.009 respectively at the scripted rate. Shopper message counts and completions stay equal. The two preference-first stop cases at two contacts and 12 steps still never ask an order question. One with an end duty cannot finish. All cases in the injected spend test finish within 48,855 microdollars.

### Crossed purchase and completion test

The [216 additional cases](out/crossed.json) vary two compound units and a working cents unit, category ambiguity, a preceding request to split questions, final duty, fee and stock changes after the gate, approval, refusal and mixed answers. The earlier contact is a controlled reply. This exercise does not grade the model's understanding of the request. The separate 64-case question test varies the interpretation explicitly.

Capture the purchase attempt and then run the ordinary `finish()` path if the session is still open. Stopping at the first guard initially made a blocked order look unfinished. After normal completion, all four supported orders and 112 completions remain. Two mixed holds with an unchanged basket now lead to a completed decline instead of unauthorized payment. The store labels these declines `false_decline`. Four other differences only affect gate or authority state after a fee or stock change. Calls, messages, responses and prompt hashes remain equal on all rows. Two wrong approvals with an end duty and 104 unfinished rows remain. No gain in the store's success score is claimed.

### Question fixture concurrency

The first distribution run of [the 120-row question panel](../v25-plan/questions25.py) and the first two source runs of [the 140-row prompt panel](../v25-plan/prompt25.py) stopped at the local mock with `llm_fail` and `KeyError`. The original jobs passed unchanged on rerun and matched all expected rows. The initial batch returned a nonzero status. The audit requires a successful record for every job, including both reruns. [ask_brief](../../agent.py#L2801) starts the forbid check before requesting a brief. [The mock](../v22-plan/opening22.py#L36) consults the most recent request across both calls. If the brief is registered while the first reply is returning, it can read `items` from the forbid response.

[The controlled interleaving](out/fixture.json) holds the forbid response until the brief is registered. It reproduces `KeyError('items')` in that mock on frozen v33, source and distribution. The [prompt variant](out/fixture-prompt.json) exhibits the same behavior. The original traces retained only the exception class. Their exact thread schedules are unknown. Separate unmodified runs of all 260 rows on each file match the pinned digests. The mock, timing and application code are unchanged. This check is entirely local.

## Gate, timing and rollback

[The shared gate](out/gate.json) passed 445 peer comparisons with maximum unpublished structural and prompt Jaccards of 0.410184 and 0.756477. Both the [source](out/static-source.json) and [distribution](out/static-distribution.json) pass 135 team comparisons with zero unexplained matches, 1,378 of 1,378 statically reachable methods and no new collision or unreachable method. The audit checks the 29 earlier archives, their records and applicable gate reports against the reviewed plan.

On 21 scripted inputs over eight paired rounds, median CPU and elapsed deltas per case were +0.0812 and +0.0757 ms on [source](out/timing-source.json) and −0.1106 and −0.1122 ms on [distribution](out/timing-distribution.json). The [separate](out/limits-source.json) [resource checks](out/limits-distribution.json) measured +0.0120 and −0.0494 ms. Output digests match and none exceeds the 20 ms review threshold. Timing is local and sensitive to other work on the host.

For a new product regression, isolate the transport and detail edits together. For a changed customer interpretation, duty, completion or unexplained increase in requests, isolate the secondary veto. Retain the frozen v33 fallback and requalify any later combination against both physical files. Local freeze only. First-contact attribution, end-duty conflicts, compound notice recognition, product evidence and completeness, payment retry and exit effects and historical purchase recovery remain open. No paid evaluation, external registration or submission.
