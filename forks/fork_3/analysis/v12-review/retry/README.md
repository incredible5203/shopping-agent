# V12 checkout retry and held-item review

[Results](results.json) · [Diagnostic](check.py) · [Original expectations](../../v7-build/checks/b_fixtures_check.py#L26-L40) · [Build comparison](../../v12-build/out/summary.json)

## The single disagreement

The original suite remains **47/48**. Its B program reports **72/73**. The [old retry fixture](../../v7-build/probes/approval-retry-v6review-on-v7.py) expects payment at 10 using one earlier approval and no payment at 15. V12 asks once, submits once, receives a refusal and declines at both prices. It never pays. The signed permission is cleared at v12 lines 9446–47. The next order gate at 8617–22 rejects the retry with zero messages left. The instrumented and ordinary runs agree.

The refusal says “Check the current price.” Line 9454 does **not** mark a price change for those words. The missing bill is therefore not a second demonstrated blocker in this fixture. With no approval duty and a cap of 10 the same wording and a listing at 10 permit a retry. An explicit price-change warning blocks that retry. Both wordings block a displayed 15. Treat an explicit request to verify the payable price as a separate test for the next build. Distinguish an authoritative refresh from a listing echo, and include ordinary refusals unrelated to price.

Keep fresh approval. A newer binding revision for the original cart permits one payment of 10 with renewed approval or no approval duty. An exhausted message allowance, stale revision, nonbinding response, different cart or retained sold item each prevent payment. Nine [controlled stock substitutions](../../v11-build/recovery_checks.py) also meet their original expectations. They measure permission after a scripted edit, leaving autonomous selection untested.

## An ungraded contradiction

The B checker skips three cases when the old scope C function is absent. The unrelated and duplicate controls do not order. The assembled red bowl and **green** cup cost 21 despite an explicit **blue** cup request. The cup maps uniquely to goal 2. `states_needs` returns false, which prevents filling a missing line at 9323. A held line goes through `allocation_faults` at 10105–18. Its plain-value check requires a global “must be …” phrase. Adding “The cup must be blue.” blocks all three tested routes. Without it, `act`, `run_calls` and `finish` transmit the order. The blue controls still order.

Test a narrow contradiction check at final allocation. Require an active goal-specific constraint, an unambiguous owner and a directly conflicting value for the same attribute. Exercise absent and multi-valued fields, aliases, negation, revised requests, two differently colored cups, incidental text about another goal and the existing valid controls. Keep uncertainty separate from contradiction. The [older broad scope C change](../../../update-plan-agent-v8-2026-12-16.md#L60) missed its stock and retention thresholds.

## Historical checkout coverage

Of 104 histories, 79 scored and 40 passed. Against v8 repair, 78 paired results contain 40 retained passes, 37 shared failures and one loss. One further history became scorable. No accepted archived boundary required approval.

* In v7C/KE3 a cart receipt at step 76 established 759 + 148 + 18 = 925. The pass survives. The matching v6 task has a different prefix and remains unscored.
* In v6/KE2 the two listing prices total 1,539. The earlier order charged 1,753. With six steps and zero messages left, the only fault was an unverified changed payable. The matching v7C task remains unscored. Retain the veto unless a current bill establishes the amount and the objective still holds.
* The 25 stops comprise 23 extra requests and two changed message inputs. Nine prior passes are open, six with price uncertainty and three with stock uncertainty. Of 27 incomparable accepted retry boundaries, 24 overlap these stops. The [ledger](results.json) lists all 28 distinct histories in the union. Keep exact request matching. Test possible continuations separately with scripted stores and preserve archived grades.

## Reproduction

Run from `private/oro` with assertions enabled. Use the [isolated v12 build](../../v12-build/README.md). The optional second argument is its reviewed output directory with the original suite mirror available. This verifies the full build comparison and raw B output in addition to the pinned reports. Both invocations produced identical JSON. No paid calls or live stores were used.

```bash
R=forks/fork_3/analysis/v12-review/retry
P=../../local-runs/fork3-v12-2026-12-16/checkout/agent.py
python3 -IB "$R/check.py" "$P" | cmp "$R/results.json" -
```
