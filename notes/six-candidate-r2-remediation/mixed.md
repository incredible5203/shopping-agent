# Mixed candidates: second-review remediation

Status: independent source implementations updated; final artifact delivery and
the joint six-candidate verification belong to the parent delivery record.
This document records the mixed source gate, not a live benchmark, submission
or promotion of a frozen development baseline.

The decisions follow the
[independent mixed assessment](../wesley-six-candidate-r2-assessment/mixed.md).
The reviewed source checkpoint was `85eba17`, its delivery was `5447b8e`, and
Wesley's review was committed as `77844117512407fcfa671abd730d967c71f15c8b`.
Original reviews, probes, saved evidence, frozen bases and controls were not
edited by the mixed implementation task.

| Source | New identity | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| [Primary](../../implementations/mixed_adaptive/agent.py) | `mixed_adaptive.orchestrator.v5` | 401,810 | `31e9d96795668b6c50624762eea9cdc36d2b6bfd96e97a296b56da9a60fb74ec` |
| [Alternative](../../implementations/mixed_adaptive/alternate.py) | `mixed_adaptive.transaction_workflow.v3` | 125,807 | `551767a666568080294b075e87044500d8d6786c0b285b129b575aa2a2d5c59c` |

## Completed implementation packages

| Package | Result and conflict protection |
|---|---|
| **X0-A: actual-source accounting** | `LivePlan` reconciles each actual shopper statement after plan updates. Harmless grammar, actual represented predicates and scoped reminders do not become unrelated withdrawal obligations. Independent delivery/brightness content remains pending even when an extractor attaches the entire answer as the quote for LED only. The same check applies to property replies, approval/revision replies and declared nested shopper sources. Structured condition siblings remain content; a typed event sidecar is excluded only after actual matching runtime authority exists. A valid exact negative answer on the observed field can install a persistent independent exclusion, rather than disappear into the positive answer. |
| **X0-B: bound confirmations and natural responses** | The runtime records the target-aware decision once on the exact delivered source and uses that decision for its generated confirmation authority. Value-bearing Yes, unit-bearing Yes and old-value keep/no forms resolve their own proposal. Ordinary affirmations and scoped natural rejections no longer create condition latches. Existing refusal stamps still block repeated unchanged rejected purchase proposals. The confirmation never authorizes another target or an additional conditional tail. |
| **X0-C: price-only reapproval** | A valid membership snapshot no longer causes a combined membership/approval request to be skipped. Price changes retain identity evidence but produce fresh approval text bound to the new payable. The named 2400→2450 case completes with three messages; stockout still reselects L04. Final stock, price, budget, quantity and order-effect gates remain mandatory. |
| **X1-A: staged clause accounting** | The workflow accounts for a source after the complete successful staged batch, retaining actual committed updates and dispositions. Split LED plus a soft USB preference no longer leaves a false residual. Whole quotes are not semantic coverage: independent hard clauses remain pending, including structured siblings and declared nested refusal statements. Failed staged updates contribute no coverage or partial goal mutation. Exact scoped no-change dispositions resolve only their validated source. |
| **X1-B: operation and target polarity** | Negated withdrawals, weakening, budget increases and positive assignments to contrastively rejected values are rejected before commitment. The check applies to operations rather than banning the word `not`. A withdrawal/strength change must identify its actual existing target. Positive withdrawals, positive softening, literal budget changes and legitimate negative additions remain supported. Both reproduced white-purchase paths are covered by controller tests. |
| **X1-C: exact concise consent and recovery** | Approval rendering omits internal canonical keys and irrelevant attributes while preserving identity, quantity, payable, currency and relevant visible qualifiers. Flexible 60/100-character schemas have concise forms; prescribed fixed text is preserved. Compact combined text retains the SKU and material property values. Combined membership/approval requires the same exact item/SKU/quantity in both propositions, a valid single-item proposal, actual duty dependencies and the correct cart/quote phase. A required after-cart approval cannot be completed by a before-insertion membership answer. Named-kind baseline plus one stock/price recovery fits three messages in the legal direct-buy fixture. |
| **X1-D: optional-null and typed repair** | Null optional `updates`, `profile`, `members` and `dispositions` envelopes mean no supplied entries. They do not prove that a new requirement was represented. Semantic goals such as duties, clauses and logic remain typed: null requires bounded repair and cannot erase approval or coverage requirements. A one-response malformed goal is repaired by the existing bounded inference path; repeated missing interpretation stays unresolved. |
| **Both: strict and persistent payable bounds** | Source-backed initial `under`/`below` limits remain strict at the actual payable gate, including quantity and actual charges. `At most` and `at or below` remain inclusive. A represented approval condition such as `Only if under 50 credits` is retained across later prices: fresh 30 plus fresh consent succeeds, while equality 50 and 51 never buy. Literal units remain separate; no conversion or arbitrary headroom was added. |
| **Both: formula, item and proof scope** | Restatement coverage requires an entailed positive condition, not merely a leaf that exists under NOT, an optional OR branch, a fallback-only tier or a soft preference. AND unions and OR intersections preserve the actual expression. A non-singleton `one_of` set cannot cover a stricter scalar condition merely because that scalar is one alternative; singleton equivalence remains supported. A rule on item 1 cannot cover an item-2 property answer; ambiguous multi-item approval remains pending. Fresh independently committed soft preferences can coexist with the answer to another property without changing hard requirements. |
| **Both: bounded work and inference cost** | Reconciliation is deterministic and uses the existing interpretation output; no extra inference is added for every polite reply. Repeated unchanged questions/proposals remain bounded. Existing pre-call remaining-time checks, SDK timeouts, approved model pins, non-thinking controls, unknown-billing suppression and the two-attempt Sonnet cap remain unchanged and retain their regressions. |

X0 remains its broad orchestration/evidence implementation; X1 remains its
transaction reducer. No planner engine, winner implementation, fixed property
table, calendar switch, compression or obfuscation was introduced. The two
implementations share behavioral contracts rather than an imported engine.

## Validation

The initial new controller corpus demonstrated **27 failures and 11 passes**
before implementation. It was subsequently extended with scoped operation,
formula, item, typed-repair and actual monetary-bound controls. The final new
file is [test_mixed_r2_remediation.py](../../tests/test_mixed_r2_remediation.py).

Final selected source-family gate:

```bash
env ORO_PARITY_ARTIFACTS=0 PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH=/tmp/oro-private-test-deps \
  python3 -m pytest -q tests/test_mixed* --tb=short
```

The gate passed **403 tests in 39.83 seconds, including 119 new round-two cases**. The parent
delivery must still run this corpus against the rebuilt artifacts with
`ORO_PARITY_ARTIFACTS=1`, along with the entire repository suite and the build,
preservation, model and 15-pair structural checks.

Both sources pass `prepare_miners.preflight_source` and
`prepare_miners.validate_model_contract`: readable UTF-8, valid syntax, one
synchronous entrypoint, standard-library imports plus the actual proxy client,
and source strictly below 900,000 bytes. Size headroom is 498,190 bytes for X0
and 774,193 bytes for X1. Inference remains OpenRouter-only: Haiku 5.5,
Sonnet 5 and GPT-6 Luna in their existing roles; Anthropic thinking is disabled
and Luna uses effort `none`.

The parent task owns the compatibility changes to the expected revision ID and
the old under-50 test. The latter now accepts a retained strict condition proved
by fresh payable 30 and a separate fresh approval; it also requires at least two
actual approval messages. New equality-50 and above-50 controls prevent this
from becoming a condition-dropping shortcut. No behavioral assertion in an old
mixed test was edited by this implementation task.

The final bounded cross-family check added actual approval and property
entrypoint controls with an initially feasible blue basket and no pre-existing
red obligation. An erroneous `ne(red)` update cannot cover actual
`It must be red`; X0 retains the positive residual in
`LivePlan.account_shopper_statements`, while X1 also rejects the unsupported
negative update in `TransactionWorkflow.reduce`. Actual `Not red` remains a
valid independent condition and completes a blue purchase after fresh detail,
cart and approval. The test shopper rejects an explicit withdrawal request;
it supplies a fresh Yes only to a purchase approval, avoiding accidental
authorization to remove the condition. Both original multi-value `one_of`
entrypoints reproduced a blue purchase after the scalar-red condition; the
final accounting guards retain that condition instead. The targeted polarity,
formula and singleton-equivalence corpus passed 22 cases.

## Concrete limits

- Natural-language accounting is bounded and conservative. Its grammatical
  recognition and source-backed interpretation do not prove universal semantic
  completeness; novel wording, ambiguous fields, unknown units or unrepresented
  conditions can still end unresolved. It never uses product prevalence as a
  hidden answer or automatically buys after an unresolved source.
- Multi-value `one_of` restatements require an exact committed interpretation
  or a scoped clarification. The lightweight scalar-restatement recognizer
  credits singleton sets only; it does not guess whether a new list means the
  same permitted set or a stricter scalar requirement.
- Combined consent works only where the actual duty, tool schema and stage
  permit it. Fixed wording, long exact SKU/qualifier text or separate before-cart
  and after-cart duties can make completion within a tight message allowance
  impossible. Insufficient schema space remains unresolved.
- A persistent conditional money bound is a terminal dependency, not a price
  lock. Source accounting and the existing model-visible evidence do not control
  future external changes. Unsupported cross-cart quote reuse, incomplete global
  cheapest/no-fit evidence and unknown order effects remain blocking.
- Deadline behavior is deliberately bounded. Nine actual 30-second model calls
  cannot fit a 270-second episode with an eight-second dispatch reserve; the
  timeout-respecting path stops safely. No late purchase or thinking-enabled
  escalation was added to force completion.
- These scripted offline tests do not measure race performance, real extraction
  accuracy, real provider cost/latency or server integrity acceptance. Generated
  artifacts, commits, full-suite evidence and final delivery are the parent
  task's responsibility; no live inference, wallet action, submission or push
  occurred here.
