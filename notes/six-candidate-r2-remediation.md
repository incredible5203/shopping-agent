# Second six-candidate remediation and validation

Status: implemented and verified offline. All six candidates are rebuilt from
committed inputs; the complete generated-artifact suite passes **3036 tests**,
including **367 new regression cases**. Size, model policy, source/artifact
identity, preserved history and all 15 local structural pairs are verified.

## Scope and provenance

The user authorized the settled changes in
[the second review assessment](wesley-six-candidate-r2-assessment.md), including
both the primary and independent alternative in each family. The starting
checkpoint is `44d2347`. [before.json](six-candidate-r2-remediation/before.json)
binds all 3267 original tracked files and the six previous review targets to Git.

The three families still have two candidates each, named `agent.py` and
`agent_v1.py`. Each has its own standalone source under `implementations/`.
The designated frozen v1 bases and preserved controls retain their original
identities. Original reviews, published probes, prior assessments and old
validation reports remain historical bytes rather than being rewritten as
evidence of this repair.

The first committed input checkpoint is `6583078`; its initial rebuilt-artifact
suite exposed 14 multi-family completion regressions (3008 passing cases).
[The unchanged initial XML](six-candidate-r2-remediation/first-artifact-suite.xml),
[failure index](six-candidate-r2-remediation/first-artifact-suite.json) and
[first build inventory](six-candidate-r2-remediation/first-build-inventory.json)
preserve that run rather than overwriting it as a pass. The follow-up repairs
retain the original behavioral assertions. The final six-file inventory is
rebuilt from the exact committed inputs at
`d017022438be9dd40bcf8b6ae7ce965fa1774b50`. Its complete artifact suite passes.

| Family | Primary revision | Independent alternative revision | Implementation record |
| --- | --- | --- | --- |
| Single precision | `single_precision.verification_fsm.v5` | `single_precision.obligation_graph.v3` | [Single](six-candidate-r2-remediation/single.md) |
| Multi optimizer | `multi_optimizer.constraint_table.v5` | `multi_optimizer.basket_frontier.v3` | [Multi](six-candidate-r2-remediation/multi.md) |
| Mixed adaptive | `mixed_adaptive.orchestrator.v5` | `mixed_adaptive.transaction_workflow.v3` | [Mixed](six-candidate-r2-remediation/mixed.md) |

| Current built candidate | UTF-8 bytes | Headroom below 900000 |
| --- | ---: | ---: |
| `miners/01_single_precision/agent.py` | 244514 | 655486 |
| `miners/01_single_precision/agent_v1.py` | 163154 | 736846 |
| `miners/02_multi_optimizer/agent.py` | 232703 | 667297 |
| `miners/02_multi_optimizer/agent_v1.py` | 149511 | 750489 |
| `miners/03_mixed_adaptive/agent.py` | 401810 | 498190 |
| `miners/03_mixed_adaptive/agent_v1.py` | 125807 | 774193 |

[The current inventory](../miners/six-candidates.json) binds the source,
artifact, architecture identity, approved model policy and unchanged frozen
development baseline for each row.

## Implemented packages

The family records state the final implementation, tests, exact source hashes
and remaining limits for every settled package. All settled packages are
implemented in both relevant independent sources.

- Account for actual shopper clauses in their question/source context, including
  property replies, approval/rejection, revisions and declared nested events.
  Separate neutral language, represented requirements, fresh proof and genuine
  unresolved content. Preserve a new condition even when its model flags omit it.
  An atom under NOT or in an optional OR branch is not, merely by appearing in
  a flat table, an active positive requirement that covers a new source clause.
  Coverage also preserves the asked item, actual `eq`/`ne` polarity and the
  strength of a set requirement; `red or blue` cannot cover a new `red only`.
- Keep proposition truth separate from its NOT/formula and reject contradictory
  source authority for all revision operations. Enforce strict source money
  bounds at current payable gates and retain them through later changes.
- Make cart-cost acquisition and recovery finite while preserving exact basket
  scope, quote validity, pre-cart permission, current stock and fresh approval.
  A historical measured total cannot manufacture a checkout price guarantee.
- Improve bounded typed repair, human message rendering, legal proposition
  combination, decision-relevant observed-field questions and partial Pareto
  proofs without removing unknown evidence or inventing latent requirements.

No package introduces a shared universal engine, renamed duplicate, product
lookup table, new provider/model, automatic thinking or extra specialist budget.
The two versions within each family retain independent execution algorithms.

## Feedback to Wesley

[The prepared English feedback](wesley-six-candidate-r2-feedback.md) identifies
incorrect premises and unsafe proposed remedies, gives the reason for each
decision and links the original independent reproductions. It also distinguishes
partial claims and unavailable exact fixtures from demonstrated defects.
The document was not sent through an external service.

The implementation must not weaken literal source quotes to satisfy a casing
fixture, inherit undeclared parent facts, accept missing conditions as proof of
absence, erase earlier conditions through generic approval, silently ignore
source-bearing nulls, infer no-order from a generic error, or bypass the actual
Sonnet pin/deadline policies. Existing correct boundaries remain regression
requirements.

## Compatibility and existing tests

Two current-version test selectors are updated with the new revision identities:

- `tests/test_mixed_alternate_contracts.py` expects transaction workflow v3.
- `tests/test_multi_six_remediation.py` selects the same frontier-specific
  failed-report assertion by the actual `BasketFrontierAgent` architecture,
  rather than the obsolete `.v2` suffix. Its behavioral assertions are unchanged.

One behavioral expectation in `tests/test_mixed_six_remediation.py` is corrected:
`Only if under 50 credits.` is a retained strict condition, not an unconditional
reason to stop. Its exact current 30-credit payable satisfies it; a fresh exact
approval may therefore complete. The same test still blocks a conflicting color
and an unresolved counterquestion. New regressions separately require a later
payable at or above the retained bound to block purchase. The original fixture
is preserved by its starting Git witness in `before.json`.

Two single-family shopper fixtures are adjusted for the settled readable field
rendering: the hint-priority test in `tests/test_single_six_remediation.py` and
the remaining-question test in `tests/test_single_v2_remediation.py` recognize
`wifi standard` in the displayed question. The first now requires that readable
label and rejects the raw `wifi_standard` spelling in the message. Their
interpreter/proof field remains exactly `wifi_standard`; all original source
quotes, selected-product assertions and question-budget checks remain intact.

`tests/test_multi_v2_remediation.py` also separates an evidence-proved stock
restatement from ambiguous replies. `Yes. It must be in stock, of course.` now
requires one exact approval message, instead of an unnecessary three-message
withdrawal/confirmation sequence. The task-pace ambiguity and the old scripted
unknown interpretation of `Yes, if it is still in stock.` retain their exact
three-message expectations. Every successful variant additionally requires a
fresh item read after the last shopper message. Original bytes remain Git-bound.

The shared primary loader in `tests/test_independent_family_contracts.py` now
honors explicit `ORO_PARITY_ARTIFACTS=0` source mode. Previously it selected the
last generated primary whenever the registry called it independent, including
during a prebuild family command. No behavioral assertion changes. The
specialist parity module must also be included in source gates so both versions
receive every shared external contract before rebuilding.

The new behavioral tests include successful completion and adversarial controls;
safe noncompletion alone does not demonstrate that normal answers work.
Archived defect probes remain unchanged.

## Validation and build workflow

New family regression loaders support `ORO_PARITY_ARTIFACTS=1`, allowing the
same worlds and assertions to run at the final six delivery paths. Source-focused
gates precede committed-input packaging. The final complete artifact suite,
source-size/model checks, preservation and 15-pair structural checks all pass.

| Initial prepackaging selected gate | Passed | New round-two cases |
| --- | ---: | ---: |
| Single precision | 748 | 136 |
| Multi optimizer | 644 | 98 |
| Mixed adaptive | 403 | 119 |

These are separate selected gates with overlapping shared fixtures, not a sum of
independent worlds. Source-specific fixtures used the new sources; some shared
primary fixtures still selected older generated artifacts. These counts therefore
do not establish complete parity for the then-unbuilt sources. The final complete
rebuilt-artifact suite below is the delivery gate. The first run contained 353
new cases. Fourteen additional multi safety cases bring the final new corpus to
367 cases: 136 single, 112 multi and 119 mixed. The corrected final-source multi
gate passes 868 cases with 318 unrelated cases deselected; the dedicated new
multi corpus passes all 112 cases. All 367 new cases also pass with artifact
parity enabled. The final-source multi oracle checks seeds 0 through 119 per
implementation: each gives 103 optimal purchases and 17 infeasible `OK-NONE`
worlds, with no invalid/nonoptimal/unfinished feasible outcome. See its
[source/script bindings](six-candidate-r2-remediation/multi-oracle.json) and
[exact summary stdout](six-candidate-r2-remediation/multi-oracle.out).

```bash
python3 prepare_miners.py
# Commit exact updated sources, builders and primary build inputs.
python3 prepare_six_miners.py --source-commit <committed-input-checkpoint>
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 verify_strategy_delivery.py --output notes/six-candidate-r2-remediation/delivery-validation.json
python3 candidate_structure.py --output notes/six-candidate-r2-remediation/structure.json
env ORO_PARITY_ARTIFACTS=1 PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q tests --basetemp /tmp/oro-r2-remediation-final \
  --junitxml notes/six-candidate-r2-remediation/full-suite.xml -o junit_family=legacy --tb=short
```

The test command records the actual temporary dependency path used in this
workspace; a configured development environment can supply those dependencies
normally. Both successful completion and deliberate safe-stop worlds are counted
as test cases, not as 3036 completed shopping episodes or independent live tasks.

## Final delivery evidence

| Gate | Final result and evidence |
| --- | --- |
| Complete rebuilt-artifact regression suite | **3036 passed in 197.00 seconds**, zero failures, errors or skips; [XML](six-candidate-r2-remediation/full-suite.xml), [bound summary](six-candidate-r2-remediation/full-suite.json). |
| New paired safety/completion corpus | **367 passed** in that same complete run: 136 single, 112 multi, 119 mixed; the three new `tests/test_*_r2_remediation.py` files. |
| Reproducible six-file build | `prepare_six_miners.py --check` passes against committed input `d017022`; all six artifact bytes and SHA-256 hashes equal their standalone source. [Inventory](../miners/six-candidates.json). |
| Source, size and inference contract | All six are readable UTF-8, strictly below 900000 bytes and have one synchronous `agent_main`. Approved OpenRouter roles and explicit non-thinking controls remain; pin, billing, deadline and two-Sonnet-dispatch policies retain their bounds. |
| Primary delivery/research provenance | [Delivery validation](six-candidate-r2-remediation/delivery-validation.json) is valid. Archive verification is static; no archived agent was executed. |
| Pairwise local structure | [Structure report](six-candidate-r2-remediation/structure.json): six distinct normalized architectures, all 15 pairs recorded. This is local evidence, not server integrity clearance. |
| Historical preservation | [Preservation report](six-candidate-r2-remediation/preservation.json): all 3267 original Git witnesses verified; 3231 original paths unchanged, 36 justified current paths updated, none removed. All 3151 protected original files and the six baseline identities remain unchanged. Review-history check preserves its 16 designated files. |
| Public reference | Clean at `cded183d1f67b74677a2e5600734a5b1064f9e90`; no public source changes. |

[The evidence manifest](six-candidate-r2-remediation/manifest.json) binds the
final six candidates, sources, tests, records, current reports and the retained
failed first run. Frozen baseline comparisons establish identity and byte
differences, not a measured improvement over those baselines. No source was
changed after the successful complete artifact gate.

## Limits

Scripted offline checks do not measure live language extraction accuracy,
competition score, provider latency/cost or server integrity acceptance.
Unsupported semantics, insufficient steps/messages, unresolved conditions,
missing quote/removal capabilities, incomplete competitive inventory and unknown
purchase effects must remain explicit rather than becoming permission to buy.
No local stock check reserves an item or controls a future external price change.
No live inference, wallet action, practice run, registration, submission or push
is part of this repair.
