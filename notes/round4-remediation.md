# Round-four miner remediation and validation

Date: December 4, 2026. Implements the accepted scopes in the
[round-four decisions](wesley-round4-decisions.md) and
[published-probe reply assessment](wesley-round4-reply-assessment.md).
The historical review documents, original probes and raw observations are
preserved. Desired-behavior regressions are separate from those historical
bug-reproduction scripts.

## Delivery structure and preservation

There remain exactly three active functional families. Each has a readable
standalone source under `implementations/<family>/agent.py` and a generated
submission under its existing `miners/` family folder. Single and multi retain
their independent FSM and candidate-table designs. Mixed retains its own broad
evidence/procedure orchestration under `mixed_adaptive.orchestrator.v2`.

Before changing any active mixed output, commit `bde6137` preserves the original
agent, child registry, README, original control manifest and snapshot metadata
under `miners/03_mixed_adaptive/controls/preserved_round3/`.
The migrated [control manifest](../miners/refactor-control.json) binds those
copies to the original Git paths at `9fff25e` and its v1 manifest to `60b3598`.
Changing a snapshot digest cannot bypass the original-manifest witness.
The original README's relative links describe its original location.

All three frozen v1 sources, their baseline IDs and `miners/baselines.json`
remain unchanged. The control snapshot is not a fourth active strategy and is
never rebuilt. Selected-family builds retain unrelated active outputs and
reject stale unselected-source provenance. Every selected source is preflighted
before generated outputs change.
Output destinations and their ancestors must also be ordinary workspace paths;
symlinks and multiply linked files are rejected before any write, including a
generated path aliased to an immutable control file.

## Accepted repairs

| Family | Implemented scope |
| --- | --- |
| Single precision, S1–S5 | Quoted availability and actually declared money units; guaranteed one-unit orders and verified argumentless cart checkout; authoritative full search records; grounded tool effects; listing-local business errors; complete-scope payable no-fit. |
| Single precision, S6–S11 | Exact human-readable proposal identity; bounded refusal/counterquestion recovery; locally scoped pending changes and explicit unit confirmation; bounded whole-reply conditional interpretation; observed-field follow-up and affected semantic rechecks; stable observation bindings; schema-fitting questions. |
| Single precision, S12–S13 | Existing conservative billing/quarantine policy retained; arithmetic overflow remains locally unknown; construction errors are caught. No artificial third identical delivery was added. |
| Multi optimizer, O1–O7 | Page bounds distinguished from truncated scope; separately authorized bounded-search decline; grounded message paraphrases; proposal-scoped refusal; typed new observed predicates; field-question scheduling; actual unit rows, argumentless cart checkout and pre-cart duties. |
| Multi optimizer, O8–O15 | Local detail/order recovery; typed bounded compilation/reply repair; evidence-based query refinements; full conditional and negated replies; real selection/cart/quote/approval dependencies; fixed wording plus actual chosen identity; human-readable approval and next-action quote freshness. Conservative billing remains intact. |
| Mixed adaptive, M1/M3/M4 and accepted X/MA/MO findings | A separately versioned broad orchestrator with approved-only miner pins, definite-rejection accounting and request-shape quarantine; scoped ordinary replies/revisions; grounded catalogue coverage; compact questions, combined membership/approval boundaries, item-local competitive pruning and actual-cart recovery. |

Single and multi combine repeated logical selections of one physical SKU for
cart, quote and order quantities. Their dynamic joint-stock cases start at
quantity two, then observe stock falling to one after insertion or approval;
they require a valid aggregated replacement rather than two individually
plausible but jointly unavailable lines. Multi also preserves same-seller and
basket-cost coupling during this recovery.

Actual-entrypoint cart fixtures distinguish successful orders from rejected
attempts. Recovery requires removing unavailable lines with the real tool,
retaining quantity and hard conditions, obtaining current payable cost and
requesting any required fresh approval. A delivered approval-time stock change
is inspected before ordering. A definitive atomic rejection can trigger
reselection; an ambiguous dispatch cannot be assumed unsuccessful.
Single's integration checks also exposed a price counterquestion being accepted
when a scripted extractor falsely returned a quoted `answer:true`. The actual
interrogative now blocks approval; the next bounded proposal supplies the
current factual total and still requires a fresh affirmative response. Repeated
counterquestions stop without buying.

The family sources' [single](../implementations/single_precision/README.md),
[multi](../implementations/multi_optimizer/README.md) and
[mixed](../implementations/mixed_adaptive/README.md) records describe their
separate mechanisms and limits. The original reviews and assessments remain
historical records rather than being rewritten to claim every allegation was
correct. In particular, global completeness, missing facts, tool authority,
thinking controls and conservative uncertain billing were not weakened to
force a finish.

## Behavioral requirements retained

- Hard conditions, optimization objectives and procedural duties remain
  separate. Store profiles and search samples prioritize acquisition without
  inventing eligibility, units or complete coverage.
- The sentence "Nothing found? Just say so, and don't offer a substitute"
  alone does not authorize search-limited decline. Unqualified cheapest and
  global no-fit obligations keep their actual scope.
- Missing stock/currency remains unknown. Actual contract-backed unit rows,
  full search records, currency semantics and availability may be interpreted
  only from observed evidence.
- Shopper consent is bound to the exact proposal, current requirements, cart,
  payable cost and procedural action. Full negation/conditions survive reply
  normalization. A genuine fresh consent may reverse an earlier refusal.
- All active inference uses the three approved OpenRouter roles with thinking
  OFF, approved-only pins, bounded recovery and conservative unknown billing.
  The reference `SANDBOX_MODEL` does not choose an active miner model.
- A final stock read cannot reserve inventory. Definitive atomic order
  rejection requires scoped recovery; ambiguous transport retains identical
  envelopes and cannot be treated as a confirmed failed or successful order.

## Validation results

The final complete private suite passed **1,244 tests**, with zero failures,
errors or skips. This includes 46 single, 44 multi and 51 mixed focused
remediation cases, 18 shared actual-cart cases, 34 build/submission checks,
the existing behavioral contracts and historical algorithm regressions.
These are test executions, not independent samples of real model quality.
The [saved evidence](remediation-evidence/round4-2026-12-04/README.md) contains
raw JUnit, exact invocation, per-module counts, hashes and rebuild results.

| Generated submission | UTF-8 bytes | SHA-256 prefix | Bytes below 900,000 |
| --- | ---: | --- | ---: |
| [Single precision](../miners/01_single_precision/agent.py) | 148,763 | `c9578787` | 751,237 |
| [Multi optimizer](../miners/02_multi_optimizer/agent.py) | 144,577 | `80adeb10` | 755,423 |
| [Mixed adaptive](../miners/03_mixed_adaptive/agent.py) | 322,754 | `2b7ae428` | 577,246 |

Each submission is byte-identical to its standalone source. Model preflight
accepts only the three approved OpenRouter roles and their explicit OFF
controls. Default rebuild and selected mixed rebuild reproduce all 35 miner
files exactly, including unrelated metadata, frozen bases and the control
snapshot. The baseline registry and three frozen v1 sources also match the
pre-remediation Git reference `60b3598`. Build tests reject modified controls,
changed expected hashes, altered witnesses, stale unselected sources and
symlink/hardlink aliases before changing outputs.

The complete suite was run with:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q tests --basetemp /tmp/oro-round4-delivery-tests \
  --junitxml=/tmp/oro-round4-delivery-tests.xml -o junit_family=legacy
```

The initial integration run recorded 1,237 passes and three failures in
`initial-suite.xml`, with source and fixture hashes in `initial-summary.json`.
Independent paired checks found fixture incompatibilities, not reasons to
weaken the repaired gates:

1. The opening-authority callback denied a store statement, then answered Yes
   to having another finish requirement and No to the value question. Safe
   pending behavior was correct. It now explicitly declares no finish
   preference for the optional question; confirmed-opening and product-refusal
   branches are retained.
2. Two mixed internal-gate tests supplied no observed currency, while assuming
   an ungrounded planner literal proved it. They now use actual record currency
   and its binding, and exercise both active v2 and the immutable own control.
   Active missing-unit negatives remain in the focused mixed suite.

The repaired fixtures' focused checks passed: four opening-authority cases and
eight versioned mixed internal-gate cases. No production source changed to
make an unknown requirement or unit pass.

Final repository checks also passed:

- `python3 winners/verify_archive.py`: 181 original versions, 232 race records
  and 14,708 local links verified, without executing winner source.
- `python3 winners/research/validate_strategy_research.py`: 232 race joins,
  227 released progress matrices, 180 score reconstructions and 30 public
  request annotations verified.
- `python3 verify_strategy_delivery.py`: all three active candidates, exact
  source rebuilds, model controls, baseline identities and original-control
  preservation valid; combined artifact size is 616,094 bytes.

## Remaining limits

- Natural-language compilation and scoped interpretations still require
  source-grounded model output or fresh shopper confirmation. Unsupported
  meanings, unresolved new fields and incomplete replies can prevent a finish.
- Incomplete BM25 observations cannot establish global cheapest or global
  no-fit. Explicit bounded decline supports the documented narrow forms,
  rather than arbitrary stopping prose or the generic "Nothing found" clause.
- Recovery needs actual removal/current-cart/quote/message capabilities and
  sufficient steps. Single freezes further purchasing when an order error
  lacks a definite recoverable rejection. Multi's coupled dynamic shared-SKU
  stress cases allow 40 steps; smaller budgets may remain unresolved.
- Mixed's joint stock guard is tested separately. Integrated dynamic
  multi-item shared-SKU/voucher/seller replacement and every pre-cart approval
  variant remain unmeasured; unsupported recovery stays unfinished. Its
  direct exact-SKU freshness check is distinct from full cart-SKU recovery.
- All evidence is offline with scripted inference and tools. Provider-side
  thinking compliance, real extraction quality, cost, live performance and
  server acceptance remain unmeasured. Local structure/provenance checks do
  not certify the server's similarity decision. Nothing was registered,
  submitted, pushed or automatically promoted to a new development baseline.
