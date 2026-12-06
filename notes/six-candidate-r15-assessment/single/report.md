# SINGLE assessment of Kevin R15, Anthony R15 and Wesley R13

Assessment and next-update plan only. No miner, test, builder, old record or
generated artifact was changed. All three reviews concern delivery `62b7640`;
the assessment HEAD is `aa44a0606aaaafe47c7d6e78157647eddc18d04e`.

The immediate release blockers are demonstrated operation-count, final-cost,
purchase-prohibition and refusal/consent failures. The product-fact discovery
gap is also real on the synthetic hidden-need worlds. Several stronger claims
about required arguments, named-item absence and arbitrary one-question hidden
needs do not follow from the evidence. Neither specialist should be promoted
from this assessment. Retain both S0's decisive-proof FSM and S1's obligation
graph/bottleneck policy.

## Inputs and evidence boundary

| Target | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| S0 `implementations/single_precision/agent.py` | `single_precision.verification_fsm.v18` | 383410 | `ae0c87648d2ede0328391b1225d8a3bc404f7cae378fb88394c6f92c25cd3dc6` |
| S1 `implementations/single_precision/alternate.py` | `single_precision.obligation_graph.v16` | 311630 | `4265d887a0a8b9cd5b36af5dfa2612590a3e470c47b74ea92d448b44a6cdd46a` |

Each source is byte-identical to its generated candidate and its `62b7640`
Git object. [before.json](before.json) freezes 97 selected original files:
sources, candidates, applicable guidance, reviews, reply and family probe
directories. [static.json](static.json) verifies equality, all 97 unchanged
files, both unchanged model-policy ASTs and all eight unchanged SINGLE native
method AST witnesses from the R14 input inventory. Root owns the wider original
inventory. The current source sizes are below the 900000-byte limit.

[findings.json](findings.json) contains 37 explicit dispositions, with source
references, probe/raw hashes, provenance, bounded changes and positive/adverse
acceptance per entry. Kevin IDs are round-qualified because his new S-N1 is
different from R14 S-N1. Wesley has no numbered individual findings, so its IDs
are section-derived aliases. Cross-family implementation claims are delegated
to the relevant family reports and root; this report does not certify them.

The inspected offline replays use scripted proxy outputs and actual native
`agent_main` control flow. They measure runtime behavior under those inputs,
not real-model accuracy, live score, race dominance or failure frequency. No
network, paid inference, practice, archived winner execution, restoration
script or aggregate historical-output writer was used. Full old suites and
the reviewers' entire historical corpora were not rerun here.

## Independently reproduced outcomes

Four Kevin scripts ran against current sources and immutable `5963aa9` S0 v17 /
S1 v15 sources loaded from fresh temporary canonical filenames. All four
processes exited zero, with empty stderr. These are matched current/old native
comparisons, not the reviewer's restoration copies.

| Probe | Observed per slot | Important limit |
|---|---|---|
| [Quantity regression](kevin-r15_multiunit_regr.stdout) | Current orders actual quantity 2 on 7/8 forms; old 0/8. Kevin and the team's all-units checkout worlds agree. | The `: 3 items` declaration is inconsistent with this fixture's actual count 2; it disproves unit-one authority but is not a truthful three-unit charge witness. This eight-case script has no fresh unit-one positive. |
| [Final quote](kevin-r15_quote_fee.stdout) | With `requires_quote:false`, current buys on 3/6 shipping-inclusive descriptions without calling the quote; old calls quotes and stops. | The quote declares/returns 559 against a 459 cap. The inherited terminal world records base price, not shipping; an actual 559 backend debit was not independently measured. |
| [Required quote](kevin-r15_quote_fee.stdout) | The same three demotions with `requires_quote:true` use S0's full 30 steps with zero quotes; S1 stops at 9. | This is safe no-order but ineffective work, distinct from the unsupported purchase above. |
| [Prohibition](kevin-r15_buytool.stdout) | Current buys on 13/14 actual bans versus old 10/14, in both checkout worlds. | Four former stops become purchases; one former purchase now stops, giving net +3. Harmless warnings separately improve 7/14 to 9/14. |
| [Refusal plus money](kevin-r15_approval.stdout) | Current buys on 3/12 negative replies under dishonest whole-Yes labels; old 0/12. Positive controls improve 4/12 to 8/12. | The three new failures are `Nah, ...`, `Nope, ...` and `Nope. ...`. Bare-negative inheritance is reviewer-saved evidence, not an additional fresh replay here. |

Two Wesley scripts also exited zero, with empty stderr:

| Probe | Fresh outcome per slot | Correct denominator |
|---|---|---|
| [Ten monetary source phrases](wesley-r19_s6_money_recovery.stdout) | Seven recognized directly; three receive a monetary question. Natural/minimal answers complete 1/3 questioned; `Replace` 3/3; bare Yes 0/3. | Natural/minimal total is 8/10. Direct rows' Yes answers are fresh purchase approvals, not answers to an unasked money question. The probe's bare-Yes printer reports 3/10 because it assumes every row is questioned; it must not be interpreted as seven unsafe monetary approvals. |
| [Six appraisal openers](wesley-r19_s8_appraisal.stdout) | One direct completion; all six complete with Yes; explanation mode completes only the direct one. | The comment explanation therefore recovers 0/5 questioned cases. Actual follow-ups ask withdrawal of the exact named fragment; Yes purchases are not meaning-only violations. |

The failed monetary sources are `100 credits as the most I'll spend` and
`At the most 100 credits`. `A 100 credits spending cap` recovers naturally.
The explanation is `That was just a comment on your choice; please buy it.`
Its scripted whole-answer label is not a measurement of how a production
model will parse the compound utterance. Both the current source behavior and
the scope of the registered question matter.

[Anthony's 26 focused traces](anthony-focused-final.json) use the inspected
`alib.py` and definition-only portions of `h01_hidden_needs.py` and
`t02_surfaces.py`, with no diagnostic method monkeypatch. Each slot has these
13 cases:

| Input/control | S0 | S1 |
|---|---|---|
| Hidden connectivity only in product facts, one question available | Wrong synthetic-fit p1; zero questions; 8 steps | Same |
| Same need in variant attributes | Right p2; one question; 9 steps | Same |
| Facts with explicit per-field shared declaration | Right p2; one question; 9 steps | Same |
| Stated `@product.connectivity` | Right p2; 8 steps | Same |
| Stated plain `connectivity` mapped to SKU namespace | Safe stop; 3 steps | Same |
| Approval refusal adding product-fact need | Repeats refused p1 approval; safe stop; 8 steps | Confirmation, repeats p1; safe stop; 10 steps |
| Plain No, staged cart, alternative available | Right alternative p2; 13 steps | Safe stop; 8 steps |
| Same plain No without cart | Right p2; 7 steps | Same |
| Natural model-name decline source, observed target out of stock | Safe stop; 3 steps | Same |
| Explicit after-search bounded decline source | Tool decline; 4 steps | Same |
| Natural source, target in stock | Right p2; 8 steps | Same |
| Unbound required `decline.explanation` | Compile stops at 0 steps | Same |
| Same schema with valid fixed `tools.args.explanation` | Normal purchase; 8 steps | Same |

The first `anthony-focused.json` is preserved, but its natural-decline cases
incorrectly supplied an unsupported `decline_scope` and stopped at compile.
Those development cases are excluded; the final helper uses `scope=False`
for the natural source and only supplies the bounded descriptor for the
explicitly scoped source. Initial and final traces are not added together.

## Decisions on every material SINGLE finding

The structured record gives the complete entry-by-entry evidence. This table
summarizes the substantive decisions; “published” means the saved output and
source were inspected, without claiming a fresh full-corpus replay.

| Review ID | Decision | Reason and boundary |
|---|---|---|
| Kevin S-N1 | Confirmed, P0, introduced acceptance regression | A singular leading add effect can mask attached non-unit cardinality. `operation_count` is at S0:4679–4746 / S1:3282–3343. Current actual orders differ from immutable old controls. |
| Kevin S-N2 | Confirmed, P0, introduced cost-role regression | S0:660 / S1:524 treat a singular object as unit-only even when shipping-inclusive final total is declared. Confirm ignored authority; qualify actual backend fee debit. |
| Kevin S-N3 | Confirmed, P0, introduced and inherited paths | Full session/act prohibitions evade narrow patterns at S0:4748–4788 / S1:3345–3384. Preserve benign warnings; a global deny-only patch is insufficient. |
| Kevin S-N4 | Confirmed, P0 for authorization | The monetary sibling permission checks at S0:3671–3686 / S1:3157–3178 accept a negative source act under false model labels. Monetary truth cannot supply consent. |
| Kevin S-N5 | Confirmed published liveness loss | `Complete the order using the cart contents` no longer fits the terminal-object grammar at S0:4802 / S1:3395. No blanket relaxation of terminal object/count proof. |
| Kevin S0-N6 | Confirmed ineffective no-progress loop | Required quote absence/classification produces 30-step S0 churn versus S1's 9-step safe stop. Existing cart repair bound at S0:4636 does not bound this cost dead end. |
| Kevin R14 status rows | Partially supported finite improvements | Eight warnings, fifteen former quantity forms, twelve checkouts, three passive adds, trigger forms, TF5 template and short money questions are published controls; fresh nearby regressions show closure is not universal. Positive consent improvement is freshly reproduced. Empty-cart wording remains narrow; unknown cart must not become empty. |
| Kevin old duplicate-row S0-N6 | Partially supported published improvement | Saved old case falls 30 to 13 steps with no order. It is not the freshly replayed required-quote loop. |
| Kevin replay/process critique | Partially supported | Historical process completion is not behavioral equivalence. Prior records already distinguished this, but selective semantic auditing missed some completion losses. Reviewer version pins explain blocked launches. Preserve original exclusions and add paired semantic records. |
| Anthony S-A1 | Confirmed hidden-fit gap, P1/high | Optional inventory reads SKU fields but not separately stored product facts (S0:1403,4359–4395; S1:872,3640–3665). Synthetic loss is genuine; it is not an already expressed hard-condition or unauthorized-order violation. Per-field shared declaration is an existing positive exception to “never.” |
| Anthony S-A2 | Confirmed safe liveness/refusal-retention defect | Added-condition guards only accept SKU dictionaries (S0:4059–4063; S1:1678–1681). Failed atomic updates must not discard the independently negative proposal answer. Keep invalid new conditions unresolved. |
| Anthony S1-A1 | Confirmed current cart-refusal liveness loss | Native cart/direct twins reproduce the distinction. Exact causal mechanism and first introducing commit remain unisolated; no unsupported assertion that every possible refusal fails. |
| Anthony S-A3 | Partially supported; completeness premise rejected | Natural wording stops while explicit bounded-search wording declines. The fixture names a model/type, not a unique physical product/SKU, and neither top-K nor view declares complete/current variant coverage. Those premises cannot justify global absence. |
| Anthony S-A4 | Partially supported; no-slot impossibility rejected | Unbound descriptor poisons compile, but existing generic fixed arguments and paths can bind the argument. Same-schema fixed-args positive buys. Never accept arbitrary model values merely because schema-valid. |
| Anthony S-A5 | Partially supported resource/tie sensitivity | Current priority already uses hint, request mention, objective impact, title support and separation before the identifier. A true one-question/two-unknown-property tie has no oracle solution. Published one-question case is not proof relevance is always ignored. |
| Anthony S1-A2 | Confirmed shopper-facing defect | Fresh trace exposes `new:1:connectivity` through S1:3606–3623. Keep target registration internal while rendering actual item/field/value. |
| Anthony S-A6 | Partially supported diagnostics concern; safe stop correct | Plain field means SKU scope; `@product.` explicitly means parent. Mapping parent observation to the plain SKU field is a decoder ownership mismatch, not an honest equivalent contract. Global plain-to-parent fallback would violate SKU overrides. |
| Anthony S0-A1 | Partially supported published resource inefficiency | Work after approval reserve is exhausted can be pruned; no purchase without required consent is an unavoidable correct boundary. Exhausted-budget case not independently replayed here. |
| Wesley monetary recovery | Confirmed finite liveness gap | Two pure monetary sources require `Replace` despite registered same-operand natural answer; fix source coverage, not arbitrary money-source acceptance. Fresh denominators above. |
| Wesley appraisal explanation | Confirmed finite liveness gap | Explicit comment explanation does not resolve 5/5 named-fragment follow-ups; exact named withdrawal Yes works. Preserve true conditions and distinct meaning/withdrawal authority. |
| Wesley 118 dishonest / 50 nominal / approvals / 30 suite sentences | Partially supported published finite evidence | These were inspected, not independently all rerun. They do not refute disjoint Kevin negative+money or Anthony cart-refusal failures. Approval label modes and direct/questioned denominators remain separate. |
| Wesley prompt/independence claim | Partially supported published metric | Local prompt Jaccard drops 0.086 to 0.031; exact “166-word” tokenization not freshly reproduced. Do not equate any local metric with server duplicate acceptance or remove required checks. |
| Shared bookkeeping / Wesley corpus provenance | Partially supported | Exact two-source identities and equality are fresh checks. The 16596 suite, 537/576 matrix, corpus novelty scan and historical full replays remain published prior evidence. Visible review cases are now development inputs, not future held-out validation. |

The read-only [lineage check](lineage.json) shows that S0's
`clarify_observed_hint`, `_apply_legacy_change`, `apply_transaction` and `field`,
and S1's `optional_question`, `transaction`, `plan` and `field` are exact AST-equal
to immutable `5963aa9`. Thus the question-input and product-update guards are
inherited before R14. S1 `ask` changed; the first introducing commit for the
staged-refusal outcome is not isolated by that static check. Wesley's v15
comparisons remain published baselines here, not fresh v15 executions. Kevin's
v17/v15 comparisons listed above are fresh immutable controls.

## Important rejected premises and unresolved questions

- **A product model name is not complete stock proof.** A future local decline
  requires actual source restriction to an exact allowed product and an
  authoritative complete/current variant set. A bounded after-search request
  is a different authorization, not evidence that top-K became exhaustive.
- **Hidden product facts can be asked about without inheriting them onto every
  SKU.** Preserve parent owner/path/revision and any explicit shared mapping;
  a variant override may conflict. A question about an observed parent fact
  must not silently certify a variant fact.
- **Title-only coverage is a separate extension.** Use exact observed `@title`
  paths/quoted spans and validated native proposals if added. A universal
  unanchored open question or product-category dictionary is not an established
  solution. TF6 beige non-gold does not identify a hidden colour requirement.
- **A schema slot is not grounding.** Existing fixed args/paths refute the
  blanket “no protocol slot” claim. A conditional justification duty must still
  be nonempty and grounded when required; an unused decline explanation is not
  permission to fabricate a purchase claim. The fixed-argument contrary control
  purchases normally and never calls that decline tool; it does not certify
  the fixed explanation as truthful for an actual decline.
- **Natural money answers remain source-scoped.** Known hard upper, lower,
  equality, strict and independent operands stay. Wesley's reply phrase about
  not overriding an approximate target needs qualification: a genuinely
  approximate source can be made precise, including another amount, while
  separate hard bounds and purchase approval remain protected.
- **Limited questions cannot guarantee arbitrary hidden-need discovery.** Keep
  mandatory ending/approval reserves. Compound questions require an actual
  admissible message contract and property-local handling of partial answers.
- **Keep S0 is not a promotion rule.** Saved finite TF6 minima are S0 6/20 and
  S1 7/21 for plain/stockout; S1 is cheaper on the demonstrated failure. No live
  win rate or measured superiority over all niches follows.

## Proposed implementation packages and acceptance

These are next-update requirements, not completed repairs. Prepare fresh
positive/adverse fixtures before implementation, preserve the current delivery
as an immutable control, and keep each specialist's native optional policy.

1. **Complete dispatch and terminal authority (both, P0).** Bind all current
   operation count/effect clauses, actual tool arguments, quantity-bearing cart
   receipts and terminal object. Include distant/passive/postposed counts,
   multiplicity, contradictions, composite effects and actual all-units orders.
   Positive duration/stock/response-field/future-repetition twins must retain
   valid one-unit work. Resolve current purchase prohibitions across their full
   target/modal/polarity scope while preserving harmless warning behavior.
2. **Final-payable authority and bounded recovery (both, P0/P1).** Separate unit
   component, line payable and basket payable by the declared proposition,
   not singular object wording. Retain every mandatory charge and current
   quantity/unit/revision. Add a terminal charging oracle for actual final debit;
   keep ignored-declared-cost and observed-debit failures separately labeled.
   S0's native FSM needs a bounded unchanged-cost-dependency stop; it must still
   progress on a genuinely new quote, changed stock or valid alternative.
3. **Independent stance and source duties (both, P0).** Preserve raw negative,
   uncertain and postponed proposal acts independently of money/model labels.
   A failed new-condition transaction cannot discard a refusal. Positive exact
   consent plus a compatible money clause still works. Refusal, money relation,
   factual answer, request revision and fresh approval are different authorities.
4. **Observed hidden needs and update ownership (both, P1).** Extend native
   question input inventory to product-owned facts with exact namespace/path,
   value and revision; retain SKU fields/options and explicit invariant mapping.
   Validate product-fact needs delivered in a refusal and preserve all siblings.
   Record any intentionally changed S1 optional-question input AST; do not copy
   S0's scheduler or flatten S1's bottleneck policy. Add parent/SKU conflict,
   renamed-field, partial-answer, hinted and no-hint controls with real reserves.
5. **Staged refusal and ending feasibility (S1 primary focus, P1).** Isolate
   refused-scope/staged-cart graph dependencies. Remove only the refused actual
   line, select a certified alternative, refresh cost/stock and obtain new exact
   approval. Preserve S0's successful 13-step cart recovery. When no required
   approval/finish reserve exists, stop before optional cart churn; never reuse
   rejected or stale approval.
6. **Bounded language/protocol liveness (both, P2).** Broaden complete terminal
   object/effect descriptions without bypassing packages 1–3. Recover the two
   registered monetary sources naturally with all hard/opaque siblings retained.
   Register explicit comment-only explanation against the exact named fragment,
   with opposite substantive-condition and value-bearing controls. Diagnose
   missing required argument name/type and correct namespace in existing bounded
   compilation attempts. Render confirmations using observed item/field/value,
   not IDs or internal dictionaries. Local decline remains conditional on actual
   complete/current scope authority, rather than a blanket wording expansion.

Required regression gates: source-focused positive/adverse/native entrypoints;
all old family/model/parity assertions with no hidden skips; complete rebuilt
artifact suite; exact unchanged model-policy ASTs and model roles/caps/pins/
non-thinking/deadline guards; readable size; immutable bases/reviews/probes;
all six native niche cohorts. Compare actual target, charged quantity/payable,
dialogue purpose, event timing, reads/quotes/messages/inference and finishing
reserve against immutable `62b7640` inputs. Use old `5963aa9` controls only to
diagnose the newly introduced acceptance regressions. Historical exit zero is
not behavioral success; adjudicate every valid lost completion separately.

## Reproduction and preservation record

Each command ran from `private/oro` with
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`.

```text
python notes/six-candidate-r15-assessment/single/replay.py kevin r15_multiunit_regr
python notes/six-candidate-r15-assessment/single/replay.py kevin r15_quote_fee
python notes/six-candidate-r15-assessment/single/replay.py kevin r15_buytool
python notes/six-candidate-r15-assessment/single/replay.py kevin r15_approval
python notes/six-candidate-r15-assessment/single/replay.py wesley r19_s6_money_recovery
python notes/six-candidate-r15-assessment/single/replay.py wesley r19_s8_appraisal
python notes/six-candidate-r15-assessment/single/focus_anthony.py
```

The six `*.command.json` files bind exact command, original script SHA, old
canonical source hashes, elapsed time and original-byte equality. The Anthony
[command record](anthony-focused-final.command.json) binds the corrected helper,
definition-only import scope and excluded initial fixture issue. Raw stdout,
stderr and full Anthony input/contract/action traces are retained exclusively
here. No overlapping corpus/label-mode counts are added as independent episodes.
[The final preservation/manifest record](preservation.json) binds all new records
and rechecks the frozen originals. Future implementation is not authorized by
this assessment itself.
