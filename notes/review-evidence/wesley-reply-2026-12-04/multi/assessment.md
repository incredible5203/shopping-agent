# Replay and errata assessment: Wesley's round-four multi probes

Date: 2026-12-04. Reply commit: `40ecb7d`. Probe commit/current inspected HEAD:
`07dad85`. The source and generated multi artifact remain byte-identical to the
reviewed implementation, 116,147 bytes, SHA-256
`787bf830b87d9d5567b54cfbe87a00073b32c0a3a75e71ff6f3f44299210dcdf`.

This is a new evidence record. It does not replace or edit the original review,
reply, probe scripts, saved `.out` files, earlier assessments, or runtime code.

## Replay results

The [runner](runner.py) audits and executes **all eleven** committed multi
`p*.py` scripts. `harness.py` is imported as the original scripts require;
`summarize.py` is not executed. Workers have a Python audit guard denying
network calls, subprocess creation, archived winner execution and writes outside
this new evidence directory. Inference and stores use the original scripted
fixtures. No real inference, network request, wallet, submission, archived miner
execution, broad test suite or runtime modification was performed.

- 11/11 scripts exited successfully.
- 10/11 stdout captures match the original `.out` byte for byte.
- 11/11 match after the two narrowly specified normalizations; **zero normalized
  mismatches**.
- Only `p11_extra.py` differs raw, in its two `elapsed_seconds` telemetry values.
  The original/replayed object repr address normalization was available but not
  needed to obtain any additional match.
- The output contains 94 scenario blocks: 93 JSON summaries and one table-level
  text result. Six P2 scenarios are printed twice because `p11_extra.py` imports
  `p02_mo2.py`. Therefore there are **88 distinct scenario titles: 87 episode
  summaries plus one isolated candidate-table bound check**, not 94 independent
  episode tests.

The raw, unnormalized combined stdout/stderr captures are under [raw](raw/).
The sole raw mismatch is preserved as
[p11_extra.raw.diff](raw/p11_extra.raw.diff). [results.json](results.json) records
each original input hash, output hash, exit status, comparison and parsed summary.
All original input/runtime hashes are checked before/after replay.

Normalization replaces only JSON `elapsed_seconds` numeric values and an address
inside an object repr immediately following ` at ` and preceding `>`. It does
not remove lines, leading imported blocks, scenario titles, model choices,
actions, prices, errors, payload sizes, costs or case outcomes. stdout and stderr
share one pipe, preserving the original `.out` capture order.

Reproduce from `private/oro`:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/review-evidence/wesley-reply-2026-12-04/multi/runner.py
```

## O13: correction to our earlier qualification

**Wesley's reply is correct: his original P8.5 uses no invented phase field.**
The now-committed
`notes/review-evidence/wesley-probes/round4-1211214/multi/p08_hidden_needs.py:86–91`
declares this duty:

```json
{
  "key": "tell",
  "kind": "message",
  "quote": "tell me which widget you picked before buying",
  "action": {"tool": "message", "args": {"content": "I picked a widget."}},
  "repeat_on_change": true,
  "depends_on": []
}
```

There is no `when`, `phase` or `after_selection` field. The request asks the miner
to report which widget it selected. Replay exactly reproduces the saved result:
the **first environment action** sends "I picked a widget.", before the first
search. It then inspects products and ultimately buys product a in nine steps.
The message does not identify that selected product. The synthetic world marks
purchase finished but does not independently grade this procedural obligation.

Our own earlier independent probe added `when:after_selection` to demonstrate
that the runtime ignores it. That was **our fixture**, not Wesley's. The earlier
assessment's caveat about an invented phase cannot fairly rebut his original
case. Retain the prior evidence unchanged, and apply this explicit correction.

The exact representation/execution gap is:

1. `_COMPILE` at `implementations/multi_optimizer/agent.py:1236–1241` represents
   duties using a fixed exact action and `depends_on:[keys]`. The extension
   mentions `when:before_cart`, not a selected-product phase or a runtime binding
   for that duty's selected product/title/SKU.
2. `depends_on` refers to other completed duty keys. It has no supported
   selection/quote/cart-state event sentinel. Inventing an undeclared key would
   leave the duty blocked; treating an empty dependency list as proof that the
   shopper requested a preliminary message is also incorrect.
3. Contract validation at 371–399 accepts the sourced quote and schema-valid
   fixed action. It cannot establish that "I picked a widget" identifies the
   actual selected widget or preserves the request's temporal relationship.
4. The loop at 1722–1742 executes every pending nonapproval/non-decline duty as
   soon as its duty-key dependencies are complete, before selection and search.
   It marks the action completed without selection-dependent evidence.

**Settled correction:** O13 is a **confirmed missing selection-dependent
procedure representation and scheduling capability**, rather than a failure
caused by Wesley inventing a phase value. This does not claim that a documented
`after_selection` interface regressed; that interface was never supplied. It
also does not mean every nonapproval duty should move later: actual required
pre-search procedures and valid duty-to-duty dependencies remain correct.

The scripted compiler declares `complete:true` while its fixed vague message
does not fully represent the request. That limits the review's general claim
that all scripted compilation is ideal. It does not remove the product-dependent
requirement or make the current representation capable of fulfilling it. Before
support is implemented, a genuinely unsupported compilation should remain
unresolved rather than claim this duty is satisfied.

The already accepted repair is unchanged: define validated phases/dependencies
for selection, actual cart, quote and approval, plus evidence-backed dynamic
message bindings. The selected-product report must follow real selection,
identify the chosen product/SKU/quantity as required, retain exact shopper-fixed
text where applicable, invalidate on affected selection changes, and be executed
before purchase. Unknown/cyclic dependencies cannot authorize terminal execution.

## Other multi dispositions after replay

| Finding | Replay implication and settled disposition |
| --- | --- |
| O1 | BM25 cheapest remains unknown; full-catalogue positive succeeds. Keep the existing partial verdict and reject automatic sample-optimum substitution. P1.5 additionally gives committed evidence of a lexical completeness false negative: a tool promising the entire catalogue, with "at most 50 per page", returns total3, all3 rows and `has_more:false`, yet `at most` at source659 vetoes scope. Distinguish a page limit from a result-set truncation when the actual guarantee/count/traversal are established. This fits the accepted capability-discovery repair and does not authorize BM25 completeness. |
| O2 | All-over-budget, accessories-only and zero-hit BM25 remain unfinished as reported. No new proof establishes globally exhaustive no-fit. The reply's exact "Nothing found?" wording requires the separate explicit task-level decline-scope decision requested from the parent; these synthetic fixtures do not settle that interpretation or hidden grader correctness. |
| O3 | Upstream Message/Chat/Talk wording rejects approval compilation or fails when asking. Compatibility defect remains confirmed; Wesley now withdraws blind compiled-role trust. Keep actual effect/authority checks. |
| O4 | Original no-limit cases reproduce long identical refusal/counterquestion loops. No new consent-bypass premise is established; fresh explicit Yes may legitimately reverse No. Proposal-scoped memory and bounded recovery remain accepted. |
| O5 | Original new-requirement and `predicate:material` cases remain pending after confirmation. The gap is confirmed for new unsolicited revisions; other observed-field/opening addition paths remain supported. |
| O6 | Original hidden steel fixture buys plastic after asking brand, and two-message+approval skips the optional question. This is a demonstrated synthetic miss, not a measured real detection rate. Wesley explicitly withdraws the generic open question; keep observed-field scheduling and exact reserve repairs. |
| O7 | All three reported interface/phase failures replay. Original quantity-less cart tool does **not** declare one-unit row semantics, so unknown quantity must not default to1 or be invented by a model. Its repeated view loop is still wasteful; the prior independent stronger unit-row guarantee case separately establishes the missing supported adapter. |
| O8 | Definitive purchase error returns unfinished; one view error repeatedly resets/researches the store. Confirmed local recovery gaps remain; preserved stockout and identical transport recovery paths are not disproved. |
| O9 | Both-attempt failure, malformed reply/null revisions and no semantic compile repair reproduce. Single-call fallback remains present and Wesley accepts the headline correction. The actual soft-preference/whitespace/capitalization fixtures are now inspectable; reject invalid/incomplete compilation safely, then permit bounded source-preserving repair rather than accepting fabricated source quotes. |
| O10 | Fixed text queries miss the real product ranked below accessories. Query refinement gap is confirmed, while dynamic cursor continuation still disproves the literal compile-time-only claim. Wesley accepts this correction. |
| O11 | 503 suppresses Sonnet while429 retains it; within-purpose400 quarantines later relation requests. Existing partial verdict holds. Wesley accepts conservative dispatched-cost uncertainty; arbitrary changed record content is not proof of a different valid wire shape. |
| O12 | Original wrapped conditional buys60 despite under50 condition when the deliberately wrong model says Yes; bare form blocks. The original source quote is valid inner reply text. Confirmed deterministic wrapper/consent boundary gap; no real inference error frequency is measured. |
| O13 | **Correct the earlier invented-phase qualification as detailed above.** Missing selection-dependent procedure representation/scheduling is confirmed; accepted repair remains unchanged. |
| O14 | Generated approval uses internal line JSON without title; presentation improvement remains confirmed. Real confusion/accuracy effect is still unmeasured. |
| O15 | Negated budget substring is wrongly applied, preferences repeat, and unknown-price membership questions occur as reported. Keep the previous five-way assessment. Wesley withdraws calling the postapproval refresh waste; eliminating a nonmember rival can still resolve an optimum. Specialist-reservation benefit is not measured. |

The additional P11.3 scientific-notation price case has **no escaped exception**;
the strict numeric parser treats that unsupported string as unknown and stops
without buying. Its script comment/title about an "uncaught arithmetic escape"
does not establish such a bug. Do not add a multi arithmetic-crash finding from
that label alone.

No other multi finding requires reversal of its settled implementation action.
Newly available originals remove prior uncertainty about what the fixtures did;
matching scripted outputs do not establish live model reliability, shape
prevalence, provider billing, race scores or server acceptance.
