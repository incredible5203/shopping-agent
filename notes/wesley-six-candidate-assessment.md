# Independent six-candidate assessment and repair plan

Status: assessment complete; implementation is pending. The six reviewed miner files and implementation
sources remain unchanged. This record assesses the review and specifies future
repairs. It does not report those repairs as implemented.

## Targets and evidence

Wesley's review commit is `3aeecaca518479ce0840c89cd4baa1ea60f17933`.
It adds three review documents for source checkpoint
`f85f1bc03d4b6a4bc97c2ea86907539f907003b3`, built in `36a046b`.
The exact six identities remain bound by
[six-candidates.json](../miners/six-candidates.json).

| Family | Primary | Alternative | Detailed assessment |
| --- | --- | --- | --- |
| Single precision | S0, `single_precision.verification_fsm.v3` | S1, `single_precision.obligation_graph.v1` | [Single findings](wesley-six-candidate-assessment/single.md) |
| Multi optimizer | M0, `multi_optimizer.constraint_table.v3` | M1, `multi_optimizer.basket_frontier.v1` | [Multi findings](wesley-six-candidate-assessment/multi.md) |
| Mixed adaptive | X0, `mixed_adaptive.orchestrator.v3` | X1, `mixed_adaptive.transaction_workflow.v1` | [Mixed findings](wesley-six-candidate-assessment/mixed.md) |

The review does **not** say all primaries are defect-free. It prefers their
current reliability over the alternatives while identifying primary defects.
Retain the primary architectures as repair bases, and retain the independent
alternatives as experimental candidates with blockers. Neither recommendation
is permission to ignore a demonstrated wrong purchase in a primary.

Only the three review documents were committed. The cited `review6/*` and
`six-independence` scratch scripts were not supplied in that commit and were not
found in the targeted task scratch locations. The new family probes are
independent reproductions, not replays of Wesley's unpublished scripts. Exact
reported fuzz rates, CPU times and hidden-need success rates remain unverified
unless separately reproduced. A small counterexample establishes a reachable
defect, not its live frequency.

The unchanged full suite was rerun with `ORO_PARITY_ARTIFACTS=1`:
**2,177 passed in 108.32 seconds**, zero failed/errored/skipped. Raw evidence:
[baseline-suite.xml](wesley-six-candidate-assessment/baseline-suite.xml).
The new counterexamples therefore expose coverage gaps in that suite; the
earlier passing result was not proof of complete feature or safety equivalence.

The new evidence consists of **251 named diagnostic records**, not 251 new
passing tests: 82 single entrypoint cases; 84 multi entrypoint cases and six
direct proof cases; and 79 mixed entrypoint/helper/simulated-clock cases. Some
deliberately demonstrate unsafe actions, failures or bounded interruption.
Scripted model output isolates executor and validation behavior; it does not
measure how often a live extractor makes the same mistake. Each family note
links its runner, results, exact source references and case-specific boundaries.

The existing local structure report was independently reproduced for all 15
candidate pairs and matches
[structure.json](six-agent-delivery/structure.json). This verifies that local
report, not Wesley's unavailable scripts, the archived 333-source comparison,
or a server originality decision. Source/build checks passed with all six
artifacts byte-identical to their source inputs. The new
[assessment manifest](wesley-six-candidate-assessment/manifest.json) binds the
review targets, protected evidence and assessment outputs.

## Verified decisions and corrections

| Claim | Assessment and resulting decision |
| --- | --- |
| Originals are fine; only variants need work | **Rejected as a blanket conclusion.** S0 shares wrong-SKU and revision-polarity purchase defects with S1. M0 has stale stock interpretation and obsolete consent-condition stalls; X0 has unresolved ordinary/negative replies and scheduling waste. Retain the architectures, repair the demonstrated paths. |
| Single variants inherit parent attributes safely | **Confirmed unsafe in both versions.** An undeclared parent `color:red` can justify buying a blue SKU whose variant evidence lacks the required color. Missing variant evidence stays unknown unless an actual shared-field guarantee applies. |
| Conditional approval is a low-severity S1 issue | **Confirmed safety blocker.** An actual delivery condition can disappear after a later bare Yes without evidence or withdrawal. Keep the condition independently of approval attempts. |
| Multi alternative has only an approval busy loop | **Confirmed loop plus an additional safety defect.** Cost acquisition can add to cart before the expressly required before-cart approval. Every mutation path needs the same phase-specific permission gate. |
| M0 buys against an explicitly disclosed sugar condition | **Unresolved for the exact review trace.** Independent explicit text-stock disclosures stall safely; a separate wrong latent-need selection occurs without ever receiving the sugar instruction. Test both classes; do not describe an unasked need as a dropped sourced condition. |
| One503 necessarily ends M1 | **Rejected in that scope.** Both versions recover one503. M1 terminates after bounded interpretation attempts for one listing exhaust instead of continuing eligible evidence. Repair the local exhaustion boundary. |
| X1 cannot reach Luna | **Rejected globally.** Served-model mismatch quarantines Haiku and reaches Luna; ordinary400/429/503 paths still starve the intended fallback. Correct those paths, preserving bounded calls and billing uncertainty. |
| X1 polarity, malformed shapes and grouped withdrawal are harmless | **Confirmed blockers.** A miscompiled “Keep red, not blue” can buy blue; malformed decoded shapes escape, and post-question grouped withdrawal can raise outside containment. Repair source authorization, typed boundaries and transaction handling before completion tuning. |
| Current production has no shopper event channel outside an ask | **Unsupported blanket extension.** The current adapter differs from historical outer `user_message`, but preserves runtime observations; declared nested authoritative statements already have passing controls. Preserve that boundary without granting authority to product prose. |

Every original numbered finding, including accepted earlier repairs, partial
claims and unresolved exact fixtures, is assessed in the three family notes.
The order below follows demonstrated action safety before completion, robustness
and efficiency. No live performance ranking is established.

## Contract boundaries

The read-only [contract probe](wesley-six-candidate-assessment/contracts.py) and
[evidence](wesley-six-candidate-assessment/contracts.json) bind inspected public
reference commit `cded183d1f67b74677a2e5600734a5b1064f9e90` and two recorded
TF5/TF6 fixtures.

- The inspected single-call adapter returns `observation`, `finished`, `step`
  and `replayed`; batched calls add `observations`. It does not forward the old
  separate `user_message` field. The reference agent reads shopper replies from
  the message tool's observation. Treat the old separate response channel as a
  compatibility distinction, not a proven current missing-consent defect.
- The adapter preserves arbitrary runtime observations. It does not prove that
  deployed worlds can never deliver an unprompted or nested shopper event.
  Existing passing private controls already handle declared authoritative
  shopper statements inside non-message tool observations. Undeclared seller or
  product prose must still not become shopper authority.
- Recorded TF5/TF6 tool schemas include quantity-less variant insertion,
  argumentless cart inspection and optional order arguments. Cart reads have
  no quantity or total; historical mutation results include current price while
  cart inspection may expose only price at insertion. These are useful grounded
  tool-shape tests; the historical full transport is not a live current replay.
- A cart-view capability does not itself declare a mandatory final-total tool.
  A price-only path still needs fresh exact SKU price, currency, quantity and
  actual cart scope. Declared charges, unknown payable costs, quote duties and
  expired evidence cannot be bypassed to make a test finish.
- TF5 asks for one choice that is not strictly dominated. A fully known
  incomparable Pareto alternative is distinct from an unknown comparison.
  Delivering an entire frontier is a separate request requiring its own actual
  output interface. Incomplete competitive inventory remains a separate proof
  limit.
- An incomplete search or a generic business error does not prove no-fit or
  no-order. Do not repair liveness by dropping hard conditions, treating a
  factual answer as consent, retrying an unknown order, or deleting a real
  conditional approval.

## Repair order and implementation boundaries

Keep the current six filenames: `agent.py` and `agent_v1.py` in each family.
Edit `implementations/<family>/agent.py` for a primary and `alternate.py` for
its alternative; rebuild generated files only after source gates pass. No
additional family, copied universal engine, selector wrapper, renamed duplicate
or obfuscation is needed.

### Stage 1: prevent demonstrated unsafe actions

1. **S0 and S1: exact variant fact scope.** Separate parent display context from
   the selected SKU's evidence. Read a parent property for a variant only through
   an affirmative source-backed invariant/shared-field declaration. A missing
   SKU property is unknown. Test conflicting parent/SKU facts, an absent binding,
   an explicit valid shared field, and a genuine alternate SKU.
2. **S0, S1 and X1: target and polarity of revisions.** Validate the source
   clause against the proposed target/value/operator, including contrast and
   negated spans. A positive replacement extracted from a rejected value must
   not apply directly. Use a short exact old/new confirmation for ambiguity.
   Preserve legitimate direct negative constraints such as `color != blue`;
   routing every sentence containing `not` to a question would over-block them.
   Separately repair S0's nonexact natural-value inequality under NOT: different
   strings alone do not prove semantic exclusion (for example a shade versus its
   broader color). Retain legitimate exact opaque-value comparisons; use grounded
   meaning evidence or an unresolved result for nonexact natural values.
3. **S1: retain conditions across approval attempts.** Store the real delivery,
   budget or other condition independently of an approval attempt. A later bare
   Yes approves only its exact proposal; it does not withdraw an earlier
   unfulfilled condition. Obtain grounded evidence or explicit scoped withdrawal
   before purchase. This is a safety blocker even though the review lists it
   among low-severity items.
4. **M1: enforce pre-cart procedure order at every acquisition path.** A quote
   acquisition or missing-cost path must not insert goods before an explicit
   before-cart approval. Re-open invalidated approval duties consistently, and
   distinguish phase-specific consent from final proposal consent. A progress
   guard must diagnose inconsistent completed-duty/consent state rather than
   spin until the deadline.

All accepted scoped negative controls must block the unsafe action, not merely
replace it with a different unchecked mutation. Preserve stockout recovery,
quantities, hard budgets, exact consent and unknown business-effect protection.

### Stage 2: restore alternative completion paths

| Source | Concrete work | Acceptance boundary |
| --- | --- | --- |
| S1 obligation graph | Break the cost/cart dependency cycle: provisionally screen offers, reconcile the cart, acquire only actually required payable evidence, then approve and commit. Support grounded cart paths and argumentless quote tools. | No-total price-only cart and total-bearing/quote-required cart positives; declared unknown charges, wrong quantity and stale quote negatives. |
| S1 obligation graph | Commit negative membership/atom answers, bound retries by unchanged context, advance past unbindable listings, distinguish a new grounded query from replay of a failed query, fit readable messages, and re-interpret live facts after sourced new conditions. | Membership No selects a verified alternative; malformed/unbindable evidence cannot dominate all work; persistent failure stops with a reason; no stale interpretation proves an optimum. |
| S1 obligation graph | Separate an absent budget from an unknown currency, normalize only harmless optional nulls, and provide typed field/clause diagnostics plus documented compiler vocabulary. | No-budget same-unit purchase; incomparable objective units remain unknown; required null conditions or explicit incomplete coverage still block. |
| M1 basket frontier | Bring the independent compile prompt into agreement with runtime-consumed action/line/cart/objective/evidence fields; preserve its own vocabulary and design. | A prompt-faithful extractor produces executable contracts; tests must not secretly inject undocumented required fields. |
| M1 basket frontier | Separate defined Pareto incomparability from unknown evidence; return a verified permissible non-dominated choice where the actual request allows one. | Several known non-dominated choices can complete; a possible unknown dominator or unsupported full-frontier output cannot be guessed away. |
| M1 basket frontier | Return a first fully verified basket for objective none only after all hard, procedure, ordered fallback and mandatory preference/priority obligations are resolved; add only proven admissible bounds/dominance for optimization, cache reusable assessments and keep work inside the actual deadline. | Bounded multi-item cases finish without exhaustive work where proof is unnecessary; compare small cases with an independent exhaustive oracle. Unknown membership cannot be pruned merely by a different kind label. |
| M1 basket frontier | Contain failed listing extraction locally, correct condition/consent lifecycles and model-purpose routing, and add typed/regex/schema failure diagnostics. | A failed irrelevant listing does not erase another verified option; a required unresolved fact still blocks; unknown-cost specialists remain suppressed. |
| X1 transaction workflow | Guard every decoded shape and contain per-round exceptions across validation, reduction and observation. Dry-run proposed changes before asking; retain delivered-message/effect records before atomic goal installation and reduction. | Malformed next/question/interfaces/updates/profile and grouped withdrawal cannot escape `agent_main`, partially mutate goals, or dispatch an unsafe action. Exception handling must not blindly retry an unknown order effect. |
| X1 transaction workflow | Attempt the next approved model within the bounded round for applicable provider failures, with purpose/shape-scoped incompatibility and accurate billing uncertainty. | 400/429/503 and mismatch/thinking-output controls; reachable Luna when appropriate; two Sonnet attempts maximum, explicit pins honored, no automatic thinking. |
| X1 transaction workflow | Separate unresolved approval attempts from unresolved requirement changes; allow scoped fresh approval or explicit no-change evidence to settle only its own state. | Ordinary fresh approval can recover from an unclassified prior attempt; a true condition, counter-question or unrelated revision remains pending. |
| X1 transaction workflow | Render titled, property-aware membership/approval questions, combine only permitted propositions, and reserve every necessary message/refresh/finish action. Restore opening, price-unit, bounded-decline and parsing capabilities within actual contracts. | Named-kind recovery and revision complete where a legal evidence/message path fits; otherwise retain a clear safe unresolved result. Exact fixed wording and declared charges stay mandatory; unsupported price/unit/status semantics stay unknown. |
| X1 transaction workflow | Cap each inference/tool HTTP timeout and retry by the actual remaining deadline, leaving bookkeeping and any required finishing reserve. | A simulated admitted turn cannot chain fixed40-second attempts beyond the episode deadline; uncertain delivery remains uncertain. This is a deadline guard, not a measured live latency improvement. |

### Stage 3: targeted primary repairs and shared behavioral obligations

- **S0:** handle later optional-null extraction safely; bound futile cart reads;
  repair scoped restoration questions; improve evidence-ranked hidden-need work
  under real finishing reserves. Avoid using a repeated read as fabricated new
  evidence.
- **M0:** separate raw offer/stock freshness from request-dependent semantic
  interpretation. A new condition must trigger its re-evaluation without
  needlessly discarding unchanged physical facts. A real store event still
  invalidates affected stock, cost and consent. Fix stale consent-condition
  entries, natural scoped condition answers and applicable bounded basket
  search; do not infer a forgotten hard requirement from an unasked latent need.
- **X0:** settle scoped negative revision answers, ordinary approval wordings and
  concise questions; preserve actual approval reserves. While an order effect
  is unknown, spend no new reapproval message for a replacement purchase that
  cannot yet be dispatched. Add a scoped adapter test for a declared cart-order
  operation with omitted optional identity arguments, including an identity-bound
  role; preserve required-identity schema rejection and all terminal cart gates.
- **All affected sources:** retain known positive, negative, no-preference and
  unresolved answers per property. Use actual observed fields, explicit request
  hints, discriminating values and remaining question value to select a useful
  question. Test reordered field dictionaries and irrelevant decoys. Better
  scheduling cannot guarantee recovery of arbitrary unspoken preferences; no
  fixed product-to-property table or hidden oracle is permitted.

Keep hard requirements, objectives, procedural duties, cart state, approval
attempts and uncertain business effects separate. Specify evidence dependencies
explicitly in each architecture rather than sharing a new universal runtime.

## Completion gates for the later implementation

1. Convert confirmed counterexamples into externally observable failing
   regression contracts. Include positives and scoped negatives, not only
   helper-return assertions or added regex examples. Record which cases require
   a faithful extractor and which deliberately test a plausible model error.
2. Exercise cart capability combinations: quantity or unit-only insertion;
   `cart` or `lines`; no total, actual current total or separate quote; required
   charges, shared SKU quantities, expired cost and postapproval changes. Use
   current response transport and keep legacy-transport tests separately named.
3. Exercise revision/consent/procedure combinations: direct and negated changes,
   valid negative requirements, conditional Yes, scoped No, no-change reminder,
   counter-question, required before-cart approval, missing message allowance and
   unknown/accepted/refused order effects. A bare later Yes must not erase a
   separate hard condition.
4. Run both versions in each family against identical worlds, budgets and
   expected outcomes. Keep independent algorithm implementations. Validate
   bounded search against an exhaustive oracle on small domains, and assert
   work/progress bounds for larger cases without inventing a live CPU claim.
5. Add malformed-shape cases throughout extraction and observation and report
   their actual corpus/seed/limits. Do not reuse unpublished 300/600-case metrics
   as acceptance evidence. Verify model fallback, billing uncertainty, output
   validation, explicit nonthinking controls and remaining deadline before each
   HTTP attempt.
6. Preserve current review targets in Git and record their hashes. After source
   changes pass, update architecture revision IDs and their builder mappings,
   rebuild primaries, commit exact inputs, then build all six from that source
   checkpoint. Retain `development_baseline`, frozen v1 and original controls;
   do not promote a baseline or rewrite old reviews/manifests as new evidence.
7. Check readable standalone UTF-8 below 900,000 bytes per file, one synchronous
   `agent_main`, approved OpenRouter models, no encoding/compression/exec/eval or
   padding. Re-run the entire offline suite at generated paths, preservation and
   source/hash checks, and all 15 local structural pairs. Record behavior and
   originality evidence separately from unmeasured live/race performance.

No registration or deployment decision follows from this assessment. The next
implementation must pass the new safety and completion gates before any
alternative is considered ready for renewed comparative review.
