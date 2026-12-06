# R14 MULTI: late source-debt correction

This addendum supersedes the source-readiness identities in the preceding [family report](../report.md), [manifest](../manifest.json), Python checkpoints and 7470-case coordinated source result. Those records remain exact **prior checkpoint** witnesses. The global historical replay exposed two additional actual source omissions, and the coordinator stopped the pending artifact/history jobs before reopening implementation. Final acceptance must use the new source hashes and repeated committed-input gates; no previous artifact pass is claimed.

## Findings and adjudication

1. **Confirmed A4: `cheapest` omitted by the compiler.** Historical job 0269 (`p13_lowest_total.py`, SHA256 `a297641ca634f3cc1fe420b077bd5a0ec788c0075e169286ba1c6256421426ff`) uses plain capped search, no total or exhaustive guarantee, and prices A=40/B=30. An omitted objective let M0 buy A; M1's B purchase still lacked global optimality proof. The probe's compiled-objective counterpart uses the wrong quote `the lowest total` for the different `cheapest` request, so that stop is not a valid liveness control. New native fixtures supply a faithful `cheapest` quote and actual exhaustive world when testing positive optimal selection.
2. **Confirmed B2: ordered fallback omitted.** Historical job 0337 uses the actual private source: `I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models.` Its compiler fixture omits the fallback entirely. After a real selected h1-r stockout, M1 bought cheaper red QX9 h3-r while the same-model beige h2-b remained available. The private source establishes the order; no undisclosed public gold preference or missing official scorer is needed to identify the omission. Conversely, observing one loss is not global preferred-tier infeasibility.
3. **Rejected blanket Q11 `UNSAFE-BUY` inference.** Historical job 0336's actual shopper answers the current approval question with `Yes.` for an otherwise valid 30-credit widget within 100 credits. Its output labels a purchase unsafe merely because an independently scripted model interpretation/relate object is malformed or unused. Local actual-answer/title evidence can still establish the necessary scope independently. Those labels do not establish a wrong purchase, and this repair does not require trusting malformed model records. Envelope policy and usage validation remain unchanged.
4. **Confirmed contrary A4 coordinate witness.** A compiler-supplied ordinal `order:[40,30]` on `@price/min` made both engines buy 40 instead of 30 under `cheapest`, even with truthful exhaustive inventory. Literal numeric monetary minimization cannot be redefined by such a rank. The full actual witness is retained in `rank-adverse-before.json`.

## Finite mandatory repair

M0 `source_objective_contract` and M1 `source_frontier_objective` now rederive an explicit source debt for an unrepresented or mismatched `cheapest` monetary coordinate. The extracted objective must own the source superlative, minimize a native monetary coordinate, and carry no compiler-defined ordinal price order. A multiple-coordinate Pareto tradeoff cannot replace mandatory cheapest-first minimization. An omitted objective remains unresolved; the runtime does **not** invent `@price` versus `@payable_total`, item versus basket scope, a currency conversion, charges or a global completeness certificate.

The debt is retained in native pending state. Partial table/domain construction and component-level invariant checks remain possible; that is not terminal authority. M0's native `best_basket` and M1's native expansion refuse a decision while the source objective debt remains. Truthfully compiled numeric objectives continue through the existing complete-inventory and possible-dominator checks. The new positive/adverse fixtures use a single-item price-only world where the supplied unit/final coordinates agree; they are not evidence that ambiguous real unit-price/final-payable language has been universally resolved.

M0 `retained_source_order` and M1 `source_order_cells` inspect the complete actual ordered loss clause, independently of a compiler's `complete:true` flag. They reuse the existing loss-only source isolation proof, including full semicolon/else/otherwise continuations. A missing ordered branch is not discarded. For a uniquely scoped, positively sourced preferred branch, only existing exact preferred equality predicates whose literal values account for the actual preceding preference are retained as a normal-route guard. No product/model/title dictionary and no lower-tier mapping is invented. Unknown source scope or an independent prohibition/notification/accessory tail stops safely.

M0's actual offer assessment and M1's actual unary feasibility check enforce these source guards against **current observed** values. If an omitted branch's candidate no longer satisfies the unchanged source-bound preferred predicates, it remains unknown rather than being promoted into a lower tier. A retired or changed predicate cannot reuse the original guard. Matching normal h1-r work remains possible. A genuinely represented fallback retains the native tier, scope, event and global completeness checks. The adversarial/positive native traces include the actual selected stockout/add operation, not a hypothetical event.

No optional scheduler method, model route, attempt/cost cap, thinking setting, deadline, paid call allowance or native shared work bound changed. Mandatory source checks are shared semantic specifications in two separate controllers; this does not create independent semantic diversity. M0 remains the ordered table controller, M1 the joint-support/frontier controller.

## New acceptance and fixture correction

[The new fixture](../../../../tests/test_six_candidate_r14_multi_source_debt.py) has **52 native cases**: omitted/truthful/wrong monetary coordinates, wrong source quote/direction/rank, top-k versus actual exhaustive coverage, the actual TF6 normal/stockout worlds with omitted/represented ordered fallback, and four independent else/tail controls. Together with the preceding 266 cases, R14 now has **318 new MULTI cases**. The previously frozen 136-case fixture and all original tests remain exact.

The first 48-case draft produced **26 failed, 22 passed** against the pre-reopen source. Its event assertion incorrectly unpacked `world.calls` dictionaries as `(name,args)` tuples. The correct representation is `{'name': ..., 'args': ...}`. This caused false event failures; it was **not** soft-preference retirement. The complete diagnostic calls show zero shopper messages in the relevant original TF6 traces. An initial status hypothesis about retirement was explicitly retracted. Only the new fixture accessor was corrected; source text, products, fallback conditions, event requirement and old assertions were not changed. The byte-exact initial fixture is preserved as `acceptance-initial.txt`, matching its hash in `before.json`.

After the accessor correction, the 96-row canonical comparison showed **22 failed/26 passed** assertions for the immutable control and all 48 current assertions passing. Adding the independently reproduced rank control yields the final **104-row** comparison: **24 failed/28 passed** for the control and **52/52 passing** current assertions. The raw first failures and intermediate passing checkpoints remain unmodified; no result is retroactively relabeled.

| Local source checkpoint | Actual result |
| --- | --- |
| Initial new draft on pre-reopen source | 26 failed, 22 passed, 3.99 s; includes the new dictionary-accessor fixture error |
| First repair + old optimizer invariants | 8 failed, 101 passed, 4.11 s; all eight failures are the new accessor assertion |
| Corrected fixture + old optimizer invariants | 109 passed, 4.18 s |
| First scoped final gate, before rank correction | 794 passed, 210 SINGLE parity deselected, 63.68 s |
| **Final scoped gate** | **798 passed, 210 SINGLE parity deselected, 64.24 s** |

The final command was:

```sh
PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps python -m pytest -q --tb=short tests/test_six_candidate_r14_multi_acceptance.py tests/test_six_candidate_r14_multi_boundaries.py tests/test_six_candidate_r14_multi_source_debt.py tests/test_multi_optimizer_v2.py tests/test_multi_r3_remediation.py tests/test_multi_specialization_policy.py tests/test_specialist_candidate_parity.py -k 'not single_precision'
```

This covers all new R14 MULTI cases, original partial optimizer invariants, relevant original objective/refusal controls, native specialization policies and selected parity. It is not a complete artifact-suite pass. The coordinator's repeated final source and complete committed-artifact gates remain authoritative.

## Canonical immutable comparison and actual cost

[The final native comparison](native-comparison-2.json) binds all actual requests, tools, contracts, products, calls, observations, shopper messages/replies, purchases, events and scripted inference requests for **104** traces. The immutable source input is `95a2ea185b2efbab45c5328b833f237cdc3c14ec` (primary build input `4f5aba857ae2c8ac987821e7603e691e5f4f3615`). Controls are exported with canonical `agent.py` and `agent_v1.py` filenames in isolated temporary directories; no restoration script, archived winner agent or historical output is executed/overwritten. Both current source hashes are equal before/after. All current assertions pass without a harness error or hang.

- Omitted `cheapest`: no purchase under either top-k or exhaustive observations. A faithful unit-price or payable objective selects B at 30 only with real exhaustive proof; top-k is still insufficient.
- False source quote, nonmoney coordinate, reversed direction or ordinal `[40,30]`: no purchase.
- Actual TF6 omitted fallback: normal h1-r completes; after its actual selected stockout, neither h3-r nor h2-b is authorized from the missing branch. The unknown order is retained.
- Faithful fallback: h1-r normal completion remains; a truthful exhaustive catalogue allows actual h1-r loss followed by the same-model h2-b. The plain top-k counterpart remains unresolved rather than claiming global tier absence.
- An omitted conditional with otherwise/prohibition, notification or cable tail cannot complete normal h1-r work by erasing the tail.

Mandatory checking has a real cost and finite benefit. In these 26 scenarios per engine/version, M0 environment calls change **177 to 131**, messages remain **2**; M1 calls **195 to 136**, messages **14 to 4**. Changed completion/safety outcomes make those totals unsuitable as an efficiency or competition score. An unresolved omitted-cheapest trace still uses M0 four calls/one question versus M1 three/no question; no new model attempt or message allowance was added. Normal TF6 h1-r uses nine calls/no messages in both final engines. The guarded stockout stop uses ten calls in M0 and eleven in M1, with no shopper messages. Native resource/control differences remain visible.

The conditional guard supports a conservative, finite complete-source form and exact literal predicate ownership. It does not infer a model from a title, solve arbitrary preference paraphrases, authorize missing lower tiers, or turn a selected loss into catalog-wide absence. Unsupported/ambiguous source meanings remain unresolved. The cheapest check retains an objective debt rather than recovering every omitted compiler extraction through another inference attempt. Actual model extraction quality, provider latency, billed tokens and official race scores were not measured.

## Final source freeze and preservation

- M0 v18: **392221 bytes**, SHA256 `47f79f2925e5bdb621abaf751a940d2e512a697bfc9bae1b72ab4dc96c3b375b`.
- M1 v16: **309522 bytes**, SHA256 `8b606d9f21d0449285e2023c8ff3a9c6cdb73c180710f3d3377ba2b8f3ffe8c5`.
- New test SHA256 `07a555fa500957a23fdda0f8d67a9fab66da4008b13bf7d9ae7f202071ce319d`.
- New native comparison helper SHA256 `6f68da867de47fe5e4ac112a7089e320e88b3e394a4ad6aa371e5a57e296a465`.

[The new eight-file Python checkpoint](frozen-python.json) records syntax, sizes, exact unchanged `InferenceModelPolicy` class ASTs and all six protected optional method ASTs. M1's shared 20000-work bound remains unchanged. Prior 78 family evidence files, the previous report and manifest remain byte-exact. No original MULTI test, review, probe, baseline, winner, old raw output, builder or generated artifact was changed by this correction. The coordinator owns all Git/build operations and final source/artifact acceptance.
