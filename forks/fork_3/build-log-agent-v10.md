# fork_3 v10 checkout experiment

December 16, 2026 · [Correction plan](update-plan-agent-v10-2026-12-16.md) · [Rebuild instructions](analysis/v10-build/README.md) · [Stage record](analysis/v10-build/out/summary.json)

**Decision — keep the experiment on hold.** Keep [v8 recovery](candidates/v8-recovery/record.json) as the submission candidate. Its existing release blockers still apply. The v10 build preserved the recorded successes and closed the independently reproduced spending errors. It lost 25 correct search outcomes against v9 in D43. The real-order audit also leaves 27 checkout boundaries incomparable. V7 B remains the last completed version.

The [builder](analysis/v10-build/build.py) produced identical bytes on two paths. The isolated file is `local-runs/anthony-2026-12-16/f3v10/checkout/agent.py` from the workspace root. It is 899,700 UTF-8 bytes with 299 bytes free under the strict limit. SHA-256 is `08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb`. The [build check](analysis/v10-build/out/gate.json) compared 390 public inputs. The [team and inheritance review](analysis/v10-build/out/extras.txt) found zero remaining shared unpublished functions or prompt paragraphs. The [source check](analysis/v10-build/out/source.txt) found no unreachable changes. The working repair, its distribution, the retained source and the pinned v9 parent remain unchanged. No promotion, upload, freeze, live order or paid evaluation occurred. New inference cost was $0.

## Changes and tests

| Area | Result |
| --- | --- |
| Space | Rebuilt v9 at 899,974 bytes. Sharing equivalent methods and removing unused assignments produced 893,586 bytes. Keeping each controller's shape handler separately bound freed another 8,470 bytes. Both intermediate builds preserved v9 ordinary and archived results. |
| Terminal actions | Decode the typed operation and its scope before and after shaping. Preserve merchant references and recognize documented order selectors in nested arguments. All [75 original, 81 control and 10 additional paths](analysis/v10-build/out/terminal.json) passed. |
| Limits and charges | Track revisions by goal, unit and basket. Check item extensions, fees, discounts, revisions and binding totals before the first purchase and on retry. [72 scope and ingestion cases](analysis/v10-build/out/limit_tests.json) and [222 pricing cases](analysis/v10-build/out/price_tests.json) passed, including 29 original cases on each dispatch route. |
| Consent | Bind the reply to its actual message, action, quantities, terms and charge. Process conditions in the same reply. [120 joint cases](analysis/v10-build/out/joint_tests.json) passed. The [53 forward groups](analysis/v10-build/out/historical.json) used actual messages for previously injected approvals. |
| Recovery | The combined A and B changes met 44 of 58 recovery expectations. Adding evidence alone met 53, scheduling alone met 49 and combining both met [58 of 58](analysis/v10-build/out/evidence_tests.json). The tests cover binding price changes, stock attribution and remaining steps for reads and approval. |
| Independent checks | [280 cases](analysis/v10-build/independent/findings.md) agreed on whether to buy. The buyer ordered in 96 of 96 valid cases and withheld in 184 of 184. Exact wire outcomes matched 262 times. In 18 cases the native finish sent a decline when silence was expected. The separate [D30 check](analysis/v10-build/d30/checkout.md) passed 31 of 31 public contracts. |

These groups overlap. A passing count measures the specified mock contract. It cannot establish a qualification score.

### Adverse evidence retained

- An early revision treated the last item cap as the basket cap. Another interpreted a message limit as money. The current reader uses local item context and distinguishes monetary language. Unknown phrases and ambiguous owners remain a risk.
- Independent probes found that a conditional yes could authorize an unaffordable order. Subsequent probes caught different expressions of the same condition. The final public readers retain the failed proposals and the later positive and negative controls.
- [D30](analysis/v10-build/d30/README.md) reproduced a 12-dollar purchase under a five-dollar limit when a quantity was interpreted as a monetary total. The first attempted fix misread mass, and excluding count fields also dropped valid containers of cart rows. Reject that build. A broader positive interpretation still accepted `total_items`. The checkout revision separates the allowed monetary suffixes from the cart's row containers. It also recognizes a dedicated completion verb and fills an absent required decline reason while preserving a supplied reference.
- The [full controls](analysis/v10-build/out/controls.json) retain the two earlier legacy losses and three raw setups with injected signatures. The replacement controls verify the corresponding approvals through real mock messages. In each of two 202-case routes, 72 correct purchases, 79 correct declines, 38 lost purchases and 13 missing endings match the registered outcomes. Agreement preserves the losses as well.

## Recorded outcomes and limitations

The [ordinary replay](analysis/v10-build/out/replay.json) retained 441 of 441 previous successes across 634 histories with no unscored case. Of 29 changes against the native recordings, 24 preserved the original free-text decline instead of rewriting it. Four omitted one detail read while retaining the purchased lines and charge. The existing excess-cart case still declined. The replay reader requests review for these differences.

The [historical suite](analysis/v10-build/out/suite.json) passed 47 of 48 checks. The remaining fixture family passed 72 of 73. A shopper authorized 10, the store refused and requested a current price check, and no new price or fresh consent followed. The historical case expects a second purchase at 10. V10 declined. This is a real compatibility loss. Keep the approved rule requiring verified recovery after refusal. The [175 disconnected snapshots](analysis/v10-build/out/trace.json) retained the previously affected excess-cart case.

The [checkout comparison](analysis/v10-build/out/archived.json) retained all 40 v9 successes, including the 925-cent shirt basket and all 35 older recovery successes. Of 104 histories, 79 remained scored and 25 lacked matching model inputs. No recorded repurchase of a sold line occurred. Six declines changed only the note. One unsuccessful episode dropped a rejected checkout attempt before declining. The older repair comparison still has one lost success and nine previously successful histories without a comparable ending. All 22 earlier basket histories matched, with 11 correct. These are historical outcomes.

The [D20 audit](analysis/v10-build/audit.md) matched the first 99 checkout attempts and 22 basket attempts. Of 87 accepted repair orders, 60 could be compared and 27 could not. The isolated unresolved-price signal would block seven successes and five failures. The unidentified stock warning covered three successes, 13 failures and two unknowns. No real approval exposure established the behavior of the new consent check. Keep these questions open.

## Independent interface comparison

Each script in the [D43 report](analysis/v10-build/interfaces/interfaces.json) used 360 pairs and 720 worlds. The independent operator reproduced the three earlier baselines. Only aggregate results and paired transitions were available to the builder.

| Script | Correct, v9 → v10 | Wrong order | Wrong decline | Stop |
| --- | ---: | ---: | ---: | ---: |
| No action | 299 → 298 | 0 → 0 | 370 → 367 | 51 → 55 |
| Read-only search | 438 → 413 | 61 → 46 | 173 → 210 | 48 → 51 |

Search lost 24 correct purchases and 25 correct outcomes. Of the 25, 23 became wrong declines and two stopped. Another 15 wrong purchases became wrong declines. There were no new wrong orders or process misses, and neither script recovered a correct result from a stop. The D30 public fixes did not change these aggregate transitions. The causes of the protected losses remain unverified. D43 fails.

Keep the paid steps prospective, including D37 and qualification. D44 excludes a sealed practice run. No paid result or new submission decision follows from this build.
