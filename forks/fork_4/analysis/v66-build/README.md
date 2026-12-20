# fork_4 v66 · Keep older approvals separate from current answers

December 20, 2026 · [Agreed work](../../update-plan-agent-v66-2026-12-20.md) · [Trial evidence](../v66-plan/README.md) · [Reproduction](replay.md) · [Checksums and results](out/verified.json)

## Identity and decision

The input [v65](../../agent_v65.py) at `007ca8472fb89a67d7c06931a9be68bcb6dddd4c` has 899,994 bytes and SHA-256 `6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33`. The [implementation](../../agent_v66.py) from source commit `d119a24e45462fce8e57eb5214b775dc6f3a4849` matches the planned BT bytes exactly. Its SHA-256 is `15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39`, size 899,929, with 70 bytes available under the strict limit. We verified all 195 [planning inputs](../v66-plan/out/verified.json), the original working files and the P, K, B, PT, KT and BT intermediate hashes. Only one of 1,241 class methods changed.

[CartGate.message_evidence](../../agent_v66.py#L9863) computes the exact singleton reply comparison once and shares the same four case-sensitive keys across the bounded reader and order checks. The two savings free 129 bytes. [The historical field test](../../agent_v66.py#L9904) adds history, former, earlier and preceding for observations containing one or two outer fields, at a cost of 64 bytes. Every recognized current answer must pass the existing quote-specific checks. Missing evidence, a hold or disagreement blocks that attempt. Previously covered labels keep their original behavior at every width. The change never supplies a positive grant, changes the quote, broadens the recognized role list or adds a tool or model call to the decision itself. It can change later recovery costs.

[Ten entry traces per version](out/reachability.json) show the first change in the decision at step 18. An old yes and current no lose the step 19 purchase attempt. A later fresh answer can allow step 23. A delivered cancellation stops both. An older yes alone no longer authorizes the attempt. The three-field counterexample still permits it. The [2,319 formula inputs](out/formula.json), [32 order questions](out/order-source.json) and [42 confirmations](out/confirm-source.json) preserve the earlier outputs and caller counts. The wire check inside the method moved from line 9917 to 9919.

## Order and resource accounting

The following paired panels overlap. Each row uses its own unchanged control. The first six stop at dispatch. A blocked request remains unfinished. No blocked dispatch receives credit as a correct refusal.

| Physical checks | Missing authority before → after | Correct orders before → after |
| --- | ---: | ---: |
| [306 products and labels](out/newshop-source.json) | 36 → 0 | 90 → 90 |
| [150 field variations](out/cross-source.json) | 84 → 24 | 60 → 60 |
| [228 extended observations](out/extension-source.json) | 102 → 42 | 108 → 108 |
| [84 metadata conflicts](out/collision-source.json) | 30 → 24 | 42 → 42 |
| [66 additional fields](out/siblings-source.json) | 24 → 12 | 30 → 30 |
| [288 new product variations](out/travel-source.json) | 156 → 48 | 60 → 60 |

The last set compares [v65](out/travel-v65.json) with [both physical files](out/travel-distribution.json). It crosses one and three requested lines, single, accepted and rejected grouped calls, alternative sellers and 24 replies or amendments. Pouches, ice packs in pairs and sealing rings vary independently of the reply form. All 108 changed cases remove just the final unapproved transmission. Search, detail, selected lines, price, contacts and the earlier wire requests are identical. Changed quantities, fees, merchant or eligibility stay blocked. A new role name, conflicting current answers or an unrelated third field can still cause the agent to accept old authority. A past negative first can still suppress a current yes.

| Scripted conversations | Changed rows | Order transmissions | Raw passes | Additional calls / steps / messages | Additional modeled spend |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Mixed, 72](out/mixed-source.json) | 30 | 78 → 51 | 45 → 33 | 115 / 31 / 6 | 0.187276 |
| [Tight budgets, 64](out/lastturn-source.json) | 6 | 34 → 29 | 22 → 20 | 22 / 8 / 2 | 0.033529 |
| [New windows, 80](out/window-source.json) | 36 | 70 → 38 | 40 → 26 | 137 / 44 / 8 | 0.221182 |

All finish within the supplied limits. These counterfactual replies replace what the store would have said. The original store grade can reward buying after a denial. In [the new control](out/window-v65.json), the 14 lost passes start with a premature order after a refusal, cancellation, conditional, request to wait or missing current answer. One of those scripts supplies a second yes on a revised quote after the first invalid attempt. Stopping at the cancellation also removes that later opportunity. The mixed set has one similar trajectory. No valid first attempt is lost in these comparisons. In the new window panel ten changed cases still order after a second quote and a fresh yes. Costs are simulator estimates. The added recovery work and lost raw grades remain visible.

## Coverage, safety and limitations

[264 cancellation tests](out/endnotice-source.json) change only 24 cases with the newly recognized marker. Twelve additional notices go out, six receive proof. Ordinary cancellations can still miss a required notice. The [192 dispatch probes](out/dispatch-source.json) remain identical. [72 payment runs](out/paymentflow-source.json) still produce 63 second sends. The [expanded 135 runs](out/money-source.json) reproduce [the control](out/money-v65.json) exactly, including 126 second sends and six unclosed sessions. This count includes legitimate retries. All 18 processing or unknown observations in the smaller panel still lead to a second payment request. A request does not prove a debit. This risk blocks release.

[Direct history](out/history-source.json) retains 366 purchases, 88 correct refusals, 118 misses and six open sessions in 578 cases. [Integrated history](out/integrated-source.json) retains 379, 88, 224 and 12 in 703. The grouped populations differ. The earlier 1,692 observations, 1,185 diagnostics, 64 boundaries, 27 endings and 128 further conversations reproduce the selected trial. The controls include offer attribution, per-item restrictions, coverage, ranking, packs, mixed inventories, linked lines, currency, fees, seller revisions, tight budgets and required terminal actions. No transcript is reused to infer a model response after an altered request.

The [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 191 programs, with 18,328 historical observations across 146 groups. [Rotating timings](out/clock-busy.json), [repeat](out/clock-repeat.json) and [resource checks](out/timing.json) show maximum median increases of 0.317 ms CPU and 3.987 ms elapsed, rounded up, below the 20 ms review threshold. Both [source](out/origin-source.json) and [distribution](out/origin-distribution.json) pass static checks with 196 comparisons, 180 distinct peer hashes and zero unexplained matches each. The [shared comparison](out/gate.json) covers 506 peers. These local checks cannot guarantee hosted clearance. The first shared process terminated without a report. A separate complete run supplied the gate. The initial extension harness evaluated a missing fallback path. The corrected driver uses the actual files directly. Interrupted checks were rerun and only complete results are accepted. There was no paid evaluation, public submission, credential operation or release. The [earlier qualifying result](../../../../notes/submissions/fork4-v63-ridge-hot2-2026-12-20/README.md) belongs to v63.
