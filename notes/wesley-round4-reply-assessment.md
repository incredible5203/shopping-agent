# Assessment of Wesley's round-four reply and published probes

Assessment date: December 4, 2026. Reply commit: `40ecb7d`; probe publication:
`07dad85`. The inspected agents remain byte-identical to implementation commit
`1211214`. This assessment updates decisions and evidence, not miner code.

## Decision

Wesley accepts the factual corrections, rejected recommendations and repair
order in the [decision record](wesley-round4-decisions.md). His
[reply](wesley-round4-reply.md) is the errata for the unchanged original reviews.
Keep the accepted consent, revision, tool/cart compatibility, local recovery,
stockout and separately identified mixed-version repairs.

Two points now have explicit dispositions:

| Point | Final disposition | Effect on development |
| --- | --- | --- |
| O2: the suite-160 sentence "Nothing found? Just say so, and don't offer a substitute." | The sentence alone does **not** authorize a search-limited terminal decline. This is the chosen interpretation of its scope, not a result proved by a synthetic world. | Preserve global no-fit semantics. A genuinely explicit search-limited rule may be represented separately with its actual scope and stopping condition. |
| O13: selection-dependent messages | **Confirmed representation and scheduling gap.** Wesley's P8.5 uses no invented phase field. | Add dependencies on actual selection/cart/quote/approval, selected-product identity and required message content. Preserve genuine initial duties and fixed-text requirements. |

The implementation order stays the same: consent/requirements, recoverable
actions and stock, tool/cart/procedure capabilities, feasibility/acquisition,
a separately identified repaired mixed version, then delivery validation.

## O2: explicit bounded-search decline decision

All 30 requests in the frozen public suite-160 snapshot contain the sentence;
its scope remains `public_qualifying_request_only_not_race`. The sentence permits
reporting failure and forbids substitution. It does not specify a candidate
subset, number of queries, acceptable omitted inventory or a condition saying
to terminate after an unsuccessful limited search. The overall step/message
limits constrain execution; they do not themselves authorize a weaker outcome.

The upstream [miner guide](../../../public/oro/docs/miner-guide.md) describes
decline when the request cannot be met, requires a fully correct finish, and
explicitly lists declining when the agent should have ordered as "request not
met". That supports the conservative interpretation. It does not expose the
hidden suite-160 grader or conclusively settle every natural-language reading.
Wesley's question is legitimate; asking it is not an incorrect factual claim.

The decision is therefore **no automatic conversion based on this sentence** in
any of the three families. This preserves the already settled correctness
policy. Do not select different behavior by suite ID or literal sentence
matching. Extract actual request scope and procedures from current evidence.

The new [contrast probe](review-evidence/wesley-reply-2026-12-04/decline-scope-probe.py)
and [results](review-evidence/wesley-reply-2026-12-04/decline-scope-results.json)
exercise both current specialist entrypoints with this sentence. For each
family, one catalog has ten unsuitable products; the other adds a suitable
eleventh product hidden by the top-10 search. The actual actions and observed
results are identical in both worlds. Single ends unfinished after 11 steps
and 22 scripted model calls; multi after 11 steps and 11 calls. Thus those
observations cannot establish global no-fit. The probe demonstrates an
information limit; it does not determine the sentence's intended meaning or
the effectiveness of future retrieval strategies.

**Reachability cost:** in the reviewed BM25-only paths, with no other sound
infeasibility proof or explicit search-limited authorization, this sentence
does not unblock terminal decline. A genuinely infeasible task can therefore
remain unfinished and score zero. This is an accepted limitation, not a claim
that a safe decline fix has been implemented. Do not extend it into a claim
about every hidden world or every possible no-fit proof.

For future implementation, keep these outcomes distinct:

- **Global no-fit:** supported relevant scope and infeasibility evidence under
  every hard condition, quantity, payable budget and joint basket rule.
- **Explicit search-limited decline:** an actual request or authoritative fresh
  instruction defines the permitted search scope/stopping condition. Record
  that source, queries/pages/filters, inspected candidates, local failures,
  stopping reason and remaining budgets. Do not treat unresolved plausible
  candidates as demonstrated failures or invent a completed search effort.
- **Unresolved search:** incomplete inventory or evidence without such an
  authorization. Improve bounded retrieval and preserve uncertainty.

Neither scoped decline nor a deadline changes a global cheapest objective.
The nine visible cheapest requests continue to require their actual global
scope. No automatic purchase of an observed-sample winner is authorized here.

## O13: correction to our earlier qualification

Wesley's actual
[P8.5](review-evidence/wesley-probes/round4-1211214/multi/p08_hidden_needs.py)
compiles a message duty with `depends_on: []` and fixed text
`I picked a widget.`. It supplies **no** `when` or `phase` field. The shopper's
actual request says to tell them which widget was picked before buying.

The replay sends that message as the first action, before any search, then
buys product a in nine steps. The current duty protocol cannot carry the
selection dependency. The text also does not identify a selected widget;
moving that vague sentence later alone would not satisfy the full request.

Our earlier independent fixture added `when:after_selection`. That was our
fixture extension. Using its invented-field caveat to qualify Wesley's
different, now available fixture was unwarranted. We withdraw that qualification
and update O13 from partial support to a confirmed representation/scheduling
gap. The already accepted repair remains the same.

Acceptance must cover messages after real selection that name the exact
product/SKU, dependency invalidation after reselection, fresh cart/quote and
approval stages, preserved mandatory wording, genuine pre-search duties and
rejected cyclic/unsupported obligations. Unsupported scheduling must not be
silently treated as completed procedure evidence.

## Reproducibility and limits

Replay summaries, raw output, narrow comparison rules and input identities are
bound by [the new evidence manifest](review-evidence/wesley-reply-2026-12-04/manifest.json).

| Replay | Result | Meaning |
| --- | --- | --- |
| [Single](review-evidence/wesley-reply-2026-12-04/single/assessment.md): all 18 original entry scripts | 15 match after narrow time/address normalization; two match after independently verified sibling-import leading blocks; one varies by hash seed. | No unexplained differences. |
| Single `probe7`, controlled seeds 0–5 | All six saved seed-result lines reproduced exactly; the final captured pass has 23 child executions including the primary seed-0 run. | The original field-order/wrong-selection case is now independently reproduced. S9 remains partial because its other semantic qualifications still apply. |
| [Multi](review-evidence/wesley-reply-2026-12-04/multi/assessment.md): all 11 original entry scripts | Ten raw-exact matches; all eleven match after time/address normalization. | Zero normalized mismatches. Output has 88 distinct scenario titles, including one isolated table check; six imported repeats are not new episodes. |
| New decline-scope contrast | Four actual-entrypoint cases; two pairs of identical observed histories. | Partial search cannot establish global no-fit; request-scope policy is decided separately. |

Together, 26 of the 29 primary original script outputs match with the stated
narrow normalization. The other three have the explained import-prefix or
hash-seed differences above. Neither a full-output match nor a successful
script exit is a repaired-behavior regression pass.
Single replay preparation involved three passes and 69 child executions; the
repeated passes are not additional independent coverage.

The published scripts also refine the evidence assessment:

- **S6/probe9:** the original no-question-limit fixture now reproduces 25
  identical approval prompts. This strengthens the repeated-prompt finding;
  it does not imply 25 messages are possible under a three-message quota or
  that fresh later consent is a bypass.
- **O1/P1.5:** a tool promises the entire catalog, limited to 50 **per page**,
  then returns all three rows, `total:3` and `has_more:false`. The broad
  `at most` check rejects completeness. Correct this capability false negative
  while retaining rejection of actual top-k truncation. This fits the existing
  capability work package, without relaxing global correctness.
- **S5/probe4b:** the original query omits a budget, while the scripted
  compilation inserts 30 credits. That isolated fixture is not fully grounded.
  The earlier independent `S5_budget_only_no_fit_True` case has an explicit
  30-credit request and still establishes the accepted budget-decline defect.
- **S9/probe3 and the single harness:** one hook hardens hedged blue preference
  to `hard:true`; another comparison uses literal case-folded string equality
  for `5V` and `5 V`. Keep the prior soft-versus-hard, exact-versus-semantic
  qualifications. An "ideal model" label does not make every scripted
  extraction correct.
- **Multi P11.3:** the scientific-notation price yields no escaped arithmetic
  exception. Its script comment alone is not evidence of such a defect.
- **Single S13:** dedicated `probe8d` reproduces the escaping decimal overflow.
  The earlier huge-price case in `probe8` returns normally; use the actual
  overflowing operation as evidence, not its broader comment.

## Structural measurements now supported

The published AST-only analysis makes the numerical diagnostics reproducible.
The evidence in [independence](review-evidence/wesley-reply-2026-12-04/independence/)
uses the original core normalization/shingle/function APIs and a separate
long-literal measurement. The completed archive sweep uses Wesley's exact
`winners_scan.py`. No current, historical or archived agent is imported or
executed for these checks.

| Pair | First source contained in second | Reverse direction |
| --- | ---: | ---: |
| Single / multi | 3.1% | 3.0% |
| Single / mixed | 3.3% | 1.6% |
| Multi / mixed | 3.7% | 1.8% |
| Historical pre-rebuild single / mixed | 100% | 100% |

Exact normalized full-function matches are zero for single/multi, one numeric
parser for single/mixed and one token counter for multi/mixed. Across 333
archived winner/raw-leader sources, all parse successfully; the maximum
containment of the new source in one archived source is 4.6% for single and
5.2% for multi. These support the qualified "about 3–5%" diagnostics, with
directionality and denominators retained.

The longest identical contiguous run between the single/multi concatenations
of string literals of at least 200 characters is 65 characters. Their sequence
ratio is 0.242948; single/mixed and multi/mixed ratios are 0.089567 and 0.091008.
This reproduces the reported long-text numbers. The collection includes all
qualifying long literals, not a separately validated semantic prompt set.

The shingle sequences contain AST **type names in breadth-first traversal
order**, not statement semantics. They are order-sensitive. The analysis
script's opening claim about reordering resistance is stronger than this
metric establishes. The optional expensive near-function diagnostic in the
full `structure.py` invocation did not complete and is not reported as
reproduced. Its completed core metrics are identified separately.

These are local diagnostics alongside the already distinct execution designs.
They do not establish server acceptance, a safe similarity threshold, semantic
independence by percentage alone or remote submission history. No miner was
changed or tuned to reduce a detector score.

The original probes and outputs remain unchanged. A successful replay exit
means recorded behavior was reproduced; many cases intentionally expose bugs.
These are not passing repaired-behavior regression tests. The published scripts
replace the earlier availability limitation, but do not validate every expected
outcome, fixture assumption or universal review headline.

Rounds 1–3 are preserved historical inputs, not rerun here against replacements
they did not review. The previous 1,070-test baseline result is unchanged and
was not rerun for this documentation-only assessment. No paid inference,
real-model accuracy, cost, live performance, hidden grader, remote submission
history or server admission was measured. Frozen v1 files, all three current
agents and the mixed control remain unchanged.
