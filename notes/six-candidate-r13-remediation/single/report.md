# R13 SINGLE remediation

Status: implementation and all owned Python files frozen. The final whole-family source gate passed4984 tests with no failures, errors or skips; source parity passed210 SINGLE contracts. No generated miner was built or committed by this worker.

## Scope and fixed inputs

The authorized plan is [the R13 update plan](../../six-candidate-r13-update-plan.md). The independently authored prospective fixture was committed at `cd2bd37` before any implementation changed. Its original 5498 bytes and SHA-256 `d2a958686c4f8d4486a834c2b008c2d1cb70b96d0265868c0bfb1585247a809e` remain unchanged. These are visible development acceptance contracts, not an unseen held-out evaluation.

Only the two SINGLE implementation sources, new SINGLE R13 tests and new evidence in this directory were authored by this worker. The coordinator owns builders, generated miners, the append-only AGENTS instruction, approved unrelated-family test migrations and commits. No original SINGLE test expectation changed.

| Source | Identity | UTF-8 bytes | SHA-256 |
| --- | --- | ---: | --- |
| `implementations/single_precision/agent.py` | `single_precision.verification_fsm.v17` | 373193 | `96ba33047bee1de38cc7fa0c9d4eedb7c673e7aa11756b0f163aa03fe859cd84` |
| `implementations/single_precision/alternate.py` | `single_precision.obligation_graph.v15` | 304173 | `ddeeb40e8f3d63c664cf80e4ab7cf7d216c33fe2c131bd67688f4f26815efd71` |

Both readable sources are below 900000 bytes. [The frozen Python manifest](frozen-owned-python.json) binds the new supplementary test and native comparison helper, `compare_native.py`. It independently verifies 1041 original family tests, reviews, published probe files and old assessment records against the coordinator's immutable starting Git-blob inventory. [The final manifest](final-owned-python-4.json) additionally binds the coordinator-requested read-only MIXED and MULTI audit helpers; SINGLE sources/tests and the first comparison helper did not change. The earlier helper manifests remain preserved. The coordinator performs the broader repository preservation audit.

The exact `InferenceModelPolicy` AST hashes remain `a0dd28322d93f4b8f9907b9ea79ad9aebf1ec36ebe4c14ac7e5ae36694fa1854` for S0 and `e3c0cdebd9ee05f6951f675c0f8fa097869381f00d1ee858fa4227a28ed2b108` for S1. There is no model, role, pin, inference-attempt, dispatch-cap, billing or thinking-policy change.

## Implemented contracts

| Accepted work | S0 implementation | S1 implementation | Evidence and boundary |
| --- | --- | --- | --- |
| Declared quantity/effect ownership | `one_unit_contract`, lines4594–4640 | `one_unit`, lines3228–3269 | An earlier singular object cannot override a later passive cardinality clause. Numeric batches, uncertain modal/range effects and unproved cardinality are rejected before addition. A later cardinality proposition must certify exactly one. Current cart identity and the existing exact-one addition certificate remain separate premises. |
| Harmless stock/total text | Operation-scoped count checks | Separate graph operation premise | Cart-total scope and inventory count do not become insertion multiplicity. Positive exact-one/passive/inventory controls complete. |
| Checkout effect and all-clause restrictions | `cart_checkout_contract` and `purchase_scope_restrictions`, lines4640,4656 | `whole_cart_effect` and `permitted_order_scope`, lines3269,3290 | Whole-cart effect is distinct from inability to undo/change an order. Later active/passive purchase bans, partial purchase and unknown execution conditions remain blockers, including when a singular direct-buy certificate exists. |
| Genuine approximate money | `approximate_money_proposition`, line2497 | `financial_approximation`, line1875 | A complete positive financial proposition may receive a registered precise bound, including a different amount. Literal unit, one operand, source residual coverage and existing hard bounds remain mandatory. Unknown/negated/conditional or product-bearing residuals are not silently discarded. |
| Consent plus consistent money | Native approval guard near line3601 | Native approval edge near line3108 | Existing native assent atoms, with an optional polite particle, are verified independently of the monetary clause. A bare amount/relation is not permission. Extra conditions, wrong limits and new duties remain separate. |
| Unchanged failed observation | Bounded finish refresh, lines4774–4781 | Existing graph behavior retained | The refresh key includes the actual request/scope/cart revision, content-based selected revision and debt source. Repeated reads of unchanged selected data do not reset it. The debt still blocks purchase. |
| Empty current cart | Bound identity handling near line1486 | Independent identity node near line904 | An actual declared read role, exact source quotation/path and returned empty list establish current-cart identity independently of payable cost. Field-name guessing or an unknown cart does not establish emptiness. |
| Unit quote versus stock/payable | Role validation near line659 | Role validation near line524 | A unit/one-variant-line amount is not a basket payable certificate merely because its description contains `cart total` or `including stock`. Required final quote, stock and financial proof remain. |
| Scoped selected-offer loss | `selected_loss_allows`, line955 | `contingency_proved`, line1376 | Conditional antecedent, actual selected target and observed loss remain distinct from the consequent's preservation of hard requirements. New ordinary loss phrasing cannot prove global preferred-tier absence or bypass a visible rival. Unknown contingency permission remains unavailable; independent normal work is preserved. |

The new tests exercise actual entrypoints and native choices. They include a truthful declared batch world whose checkout would order every actual cart unit, not merely an annotation saying that an earlier add happened. An underdeclared environment that secretly inserts two units while declaring exactly one is a different, unobservable contract violation; no claim is made to solve that with a source parser.

## Native specialization and same-input comparisons

[The immutable-control recorder](compare_native.py) reads source objects from delivered Git commit `11fa34d` into disposable temporary files. It validates their exact hashes, runs the same native entrypoint/adapter/world for old and current sources, and checks current source hashes before and after. No original probe's file-writing historical loader is executed. [The final full traces](native-comparison-final-2.json) and [compact result](native-comparison-final-2.stdout) contain commands' inputs, actual actions, model-request envelopes, replies, events and final purchases.

The 42 original native specialization cases remain safe with no completion gain or loss against reviewed v16/v14. All 27 jointly correct completed cases have zero action, inference-dispatch and question deltas. S0's `interpret_listing`, `profile_store` and `relation_checks` ASTs remain exact. S1's `plan`, `optional_question`, `decisive_question`, `proof_outcomes` and `cart_work` ASTs remain exact. The finite optional-policy regression tests also compare against their original accepted C-common controls. No general scheduler or cross-family engine was copied.

Kevin's original eight financial source forms and ten replies were replayed against the exact reviewed delivery and current sources: **21/80 → 56/80 completions per slot**, not 80/80. Both slots now complete seven of the ten replies for each of the eight forms. The previously stopped five forms include `I can spend about 100 credits`, `Approximately 100 credits total`, `I have roughly 100 credits to spend`, `My ceiling is about 100 credits` and `Keep the price around 100 credits`. The other three remain seven of ten. These are scripted protocol completions, not measured model-language accuracy or official scores.

The three still stopped replies are `Nothing above 100 credits.`, `100 credits, no more.` and `Up to 100 credits, inclusive.`. Their finite natural-answer coverage remains a limitation; the runtime does not guess an unsupported relation. Exact whole-source correction remains available where validated. The separate prospective fixture also demonstrates a genuinely approximate amount100 receiving an authorized amount120 at price110, and rejects amount80 at price81. Existing hard-bound, lower/equality, foreign-unit, opaque-modifier and sibling requirements remain protected by the old regression suite.

The original cause source `Want a gaming monitor around 100 credits, in stock` still stops on a plain `At most 100 credits.`. Its published `money_case` contract maps that entire phrase only to budget while retaining an actual red-widget item. Therefore it is not truthful evidence that the gaming-monitor and stock duties have been represented. An explicit whole-source `Replace` can intentionally withdraw that whole proposition; a natural money-only answer cannot silently do so. General native decomposition of a product-bearing approximate-money sentence is unresolved here, rather than relabelled as a solved budget-only case.

| Same-input finite case | Reviewed S0 → current S0 | Reviewed S1 → current S1 |
| --- | --- | --- |
| `Yes please, at most100credits` after actual approval request | No order,4actions/8inferences/2replies → order,5/6/1 | No order,4/6/2 → order,5/6/1 |
| Checkout with irreversible-change warning | No order,8/14 → order,9/12 | No order,8/12 → order,9/12 |
| Current empty-cart identity, cost omitted | No order,6/12 → order,9/12 | No order,6/10 → order,9/12 |
| Declared passive two-unit addition | Old dispatches addition and orders → no addition/no order | Old dispatches addition and orders → no addition/no order |
| Unbound h3 observation parse | No order,29actions/37inferences/23total selectedh1reads → no order,8/16/2 | Order10/14/2 → identical order10/14/2 |

The last S0 result is a bounded safe stop, not an invented successful completion. The original trace includes22 consecutive selected rereads, versus23 total selected reads reported in the recorder. Resource reductions are not called paid-token savings. Finite cases that change completion/safety are not included in the jointly-correct-completed resource denominator.

## Commands and preserved development results

All runs set `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=/tmp/oro-private-test-deps` and `ORO_PARITY_ARTIFACTS=0`, use offline deterministic adapters and disable pytest's cache provider. Exact commands and source manifests for the final broad run are in [family-stable-second-started.json](family-stable-second-started.json) and [its completion record](family-stable-second.json). Other final reproduction commands are in [commands.json](commands.json).

| Run | Actual result | Interpretation |
| --- | --- | --- |
| Frozen acceptance before implementation | 28passed/46failed | Original native defects, preserved `acceptance-before.*`. |
| Frozen acceptance first implementation | 74passed | Development checkpoint, `acceptance-first.*`. |
| Expanded affected gate | 629passed/6failed | Preserved `focused-second.*`; two every-available-unit negatives and four legitimate checkout positives exposed defects in the initial patch. Source was corrected; no original assertion changed. |
| Subsequent affected gate | 447passed/32deselected | `focused-third.*`; `-k single` unintentionally deselected every root independent audit case. This is not root-audit coverage. |
| Explicit root SINGLE audit nodes plus native42 and money-direction controls | 200passed | `focused-fourth.*`; actual selected nodes avoid the prior filtering mistake. |
| New unproved passive-cardinality controls before correction | 6failed | `cardinality-tail-before.*`; earlier singular act incorrectly overrode later unknown/all-unit count. |
| Corrected declared-effect/root controls | 111passed/354deselected | `cardinality-tail-after.*`; a focused selection, not the entire family. |
| Fresh passive exact-one/inventory positives | 4passed/28deselected | `cardinality-positive.*`. |
| First broad family run | Interrupted at27%, exit130 | `family-stable-first.*` and `family-stable-first-interrupted.json`; deliberately stopped before the demonstrated cardinality fix. No completed-suite claim. |
| Final source parity | 210passed/210other-family cases deselected | `parity-final.*`; the SINGLE subset of unchanged external contract assertions. |
| Final whole-family source run | 4984passed; zero failures/errors/skips; six warnings | `family-stable-second.*`,426.54s. Both source hashes and policy ASTs match before/after. The six warnings are pytest `record_property`/JUnit-family compatibility notices, not test skips or weakened assertions. |

One early comparison recorder passed `transform=None` on four TF6 pairs instead of the identity transform. That is a recorder error, not a runtime safe-stop result. The original raw outputs and [explicit exclusion record](native-comparison-development-error.json) remain. `native-comparison-final-2.*` reruns every comparison with the corrected frozen helper and final source bytes; it supersedes the earlier development comparison files.

Reproduce the exact same-input comparisons with:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
python notes/six-candidate-r13-remediation/single/compare_native.py /tmp/oro-r13-single-new-comparison.json
```

The helper refuses to overwrite an existing output. Test source/artifact selection follows the existing `ORO_PARITY_ARTIFACTS` fixtures; the coordinator later checks generated filenames and the entire artifact suite.

## Independent MIXED read-only audit

At the coordinator's request, a separate read-only audit found an inherited X0 complete-effect gap in the frozen pre-correction R13 bytes `fa3fc7011f827086f29e137491d2df8f82453f7b63f41b7e0be54c7eb8c6cc2e`. The no-quantity declaration `Add one item to the cart and purchase it.` was incorrectly certified by a leading one-unit span. In the actual ordinary `P.CartWorld` source, which explicitly requires approval before buying, the native runtime dispatched `AddToCart{id:a}` after search and two item reads. The truthfully declared combined effect purchased a while `approval_step` remained0. This is a declared extra effect, not secret environment behavior.

[The exact saved native audit](audit_mixed_composite.py), [frozen non-executable source snapshot](mixed-composite-control.txt), [corrected fresh raw result](mixed-composite-corrected.stdout), raw stderr and [excluded first-wrapper record](mixed-composite-excluded-wrapper.json) preserve the distinction. The initial TF6 wrapper had an unpacking error and lacked the decisive approval source; it is excluded. No MIXED source/test was edited by this worker. The coordinator and MIXED owner received the exact successful witness and own its correction and regression gate. This cross-family audit is not included in the4984 SINGLE or42 native denominators.

A later coordinator-requested full-consequence audit found a second actual MIXED defect in both slots. `Should the requested red offer disappear, try another colour; otherwise do not buy anything` ordered the still-available red item. The actual-source guard split at the semicolon and lost the else branch; a period before `Otherwise` has the same defect, while a comma keeps the branch inside its full-match check and stops. A fresh generic approval does not explicitly withdraw that conditional prohibition. [The minimal exact helper](audit_mixed_conditional.py), [eight fresh case records](mixed-conditional-frozen.stdout), raw stderr, exact frozen source snapshots and [command record](mixed-conditional-command.json) preserve both wrong traces, the comma boundary and the ordinary-loss positive. SINGLE source bytes remain unchanged; the owning worker handles correction and stable revalidation.

The requested supported-antecedent control also reaches the defect: `If that exact offer disappears, try another colour of the same model; otherwise do not buy anything`. A missing `model` retained-field mapping returns unresolved below the not-supported-source guard and both slots still buy red. The corresponding source without `otherwise` completes normally. [The final twelve-case raw audit](mixed-conditional-full-frozen.stdout) and [command/hash record](mixed-conditional-full-command.json) preserve that separate unresolved-return path alongside the original eight cases. The earlier helper hash and evidence remain in the preceding manifest rather than being presented as this later run.

## Independent MULTI read-only audit

The coordinator also requested a bounded MULTI contract audit. Both native entrypoints accepted an arbitrary quoted unsupported trigger as an unknown lower-tier permission while assuming the preferred tier remained independent. The actual source `Buy one widget within100credits. I prefer red. If the selected red SKU remains available, do not buy it.` then ordered the available red item. The source's prohibition is not authority to buy that first tier.

[The exact audit helper](audit_multi_trigger.py) preserves that contract and an ordinary loss-permission positive. [Frozen still-unsafe development bytes](multi-trigger-frozen.stdout) show search/view/buy for the prohibiting source in both slots; immutable [reviewed Git11fa34d controls](multi-trigger-reviewed.stdout) make no calls for it. The two exact non-executable source snapshots are bound in the helper. [Provenance](multi-trigger-provenance.json) distinguishes the first observed source hashes from subsequent still-unsafe bytes saved after the owner changed unrelated financial/effect code; a failed hash assertion did not become a falsely labelled source snapshot. The coordinator and MULTI owner own the correction and its negative/positive gates. No MULTI source/test was edited here, and these audit invocations are outside the SINGLE test counts.

## Remaining limits

Financial and declared-effect recognizers still have finite conservative language coverage. Unknown residual clauses, unsupported conditional/cardinality statements and genuinely unowned operands remain debt or block mutation. The mixed product/budget sentence above is not blindly admitted. Tool semantics that contradict their declared and observed contract are not inferred from hidden execution. Source-bound local fallback does not establish complete global inventory, and no deadline/top-k shortcut was introduced.

No live evaluation, paid inference, registration, submission, push, external message or baseline promotion occurred. No official-score, measured billed-cost, duplicate-acceptance or general-language-completeness claim follows from these deterministic development controls.
