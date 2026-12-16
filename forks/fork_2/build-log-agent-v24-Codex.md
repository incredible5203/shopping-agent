# Fork 2 v24 development build

December 16, 2026 · [Plan](update-plan-agent-v23-followup-Codex-2026-12-16.md) · [Verification](analysis/v24-build/README.md) · [Local build report](analysis/v24-build/build-gate-Codex.json)

**Decision.** Keep v24 as the working development build. The source and distribution match byte for byte. The user reported a service-side static rejection of v23. The service supplied no code location. This work preserves v23 and makes no inference about the precise rejection cause. No v24 freeze, paid evaluation, registration or submission took place. Service acceptance remains unverified.

| Source | UTF-8 bytes | SHA-256 |
|---|---:|---|
| Retained [v22](agent_v22.py) | 881,727 | `d5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9` |
| Frozen [v23](agent_v23.py) from `01d0b0cbc` | 899,995 | `3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9` |
| v24 [source](agent.py) and [distribution](dist/agent.py) | 899,289 | `cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926` |

## Space and provenance

The [size check](analysis/v24-build/size-Codex.json) starts from the [reviewed v23 trials](analysis/v23-review/sizes-Codex.json). Removing nine unused definitions saved 4,011 bytes. Sharing repeated operations saved 2,913 more, bringing the base to 893,071 bytes. The isolated basket adapter still runs without the agent's other helper methods.

Removing annotations from 159 local empty list or dictionary initializations saved 2,627 bytes. Restoring those annotations in memory produces the same nested bytecode, constants and argument layout. Function signatures and class field annotations were left intact. The implementation changes used a net 8,845 bytes on the typed base. Overall the file is **706 bytes smaller** than v23. Only **710 additional bytes** fit under the strict limit of 900,000.

The local builder reported no security, identity or explanatory-text findings. The [team comparison](analysis/v24-build/team-Codex.txt) covered 352 public files and 42 team comparisons. All team rows had zero shared functions and long paragraphs after excluding public material. The [source inventory](analysis/v24-build/inventory-Codex.json) found no identical function bodies. Its conservative graph links 1,218 of 1,219 directly defined functions. The existing `Ending.over_stated_limit` remains outside that graph. A graph alone cannot establish that every branch ran.

## Changes and measured effects

The following comparisons use unchanged expectations from the [v23 review](analysis/v23-review/review-Codex.md). Counts measure scripted outcomes. Several suites exercise overlapping behaviors.

| Offline check | v23 | v24 |
|---|---:|---:|
| [Transaction evidence, permission, totals and allocation](analysis/v24-build/impact-Codex.jsonl) | 24/48 | 48/48 |
| [Checkout routes under short action budgets](analysis/v24-build/early-Codex.jsonl) | 48/96 | 96/96 |
| [Delivered choices, substitutions and later replies](analysis/v24-build/choice_envelopes-Codex.jsonl) | 11/25 | 25/25 |
| Historical procedure cases | 6/8 | 8/8 |
| Historical justified-purchase cases | 2/3 | 3/3 |
| [Four recorded plans, 40 seeds each](analysis/v24-build/lead-Codex.jsonl) | 80 disclosures, 0 captured | 160 disclosures, 160 captured |
| [Synthetic choice variants](analysis/v24-build/lead-v23-Codex.jsonl) | 12/13 | 13/13 |

**Cart writes.** [Transaction handling](agent.py#L287) distinguishes a refusal from incomplete or ambiguous evidence before accepting a write. A pending result requires reconciliation against the intended cart. A copied line or a success flag alone cannot erase conflicting evidence. The [recovery cases](analysis/v24-build/recovery-Codex.jsonl) cover absent, resolved and unresolved reads. All 25 passed. The [write matrix](analysis/v24-build/write_matrix.py) passed 60 cases across add, set, delete and replacement. The separate [receipt checker](analysis/v24-build/receipts.py) passed 26 previous and 57 additional cases across canonical, displayed and line records.

**Permission and amounts.** A later withdrawal, a failed condition, a conflicting amount or a changed charge can invalidate a reply. [Amount parsing](agent.py#L11144) distinguishes quantities from monetary claims and supports decimal and lowercase money forms. During integration, interpreting a trailing “now” as a currency broke three spending controls, including two correct orders in replay. Correcting that ambiguity restored the orders. The [money tests](analysis/v24-build/monetary_edges-Codex.jsonl) passed 117/117. All 24 ordinary approvals in the short-route matrix checked out on the requested route. None of the 72 negative variants checked out.

**Assignment and stock.** The [final decision](agent.py#L14070) checks requested totals and stock, including lines without an obvious owner. It accepts a direct assignment when each item has a unique line with the right quantity. For overlapping candidates, [integer allocation](agent.py#L11609) can reassign earlier matches without expanding quantities into individual units. Distinct-product requirements constrain compatible line counts. A same-product instruction can rule out a split. A graph above 4,096 line and item pairs is held. The [independent oracle](analysis/v24-build/assignment_tests-Codex.jsonl) agreed on 74,896 small combinations, four extreme counts and 31 store cases. Mixed instructions outside the patterns covered here remain a risk.

**Choices and product evidence.** [Displayed groups](agent.py#L8134) retain product identities. An invalidating substitution reopens a choice, and a later delivered answer can replace an earlier one. Explicitly requested fields take priority. Generic questions use the fields and values on eligible listings, including incomplete coverage. Product-specific pack conversions and the fixed property-priority vocabulary were removed. The [alternative visibility checks](analysis/v24-build/guard_reviews.py) allow corroborated fallback suggestions without granting purchase authority. This restored a 70-cent order whose review had omitted two listings in an intermediate build. Unfamiliar titles with multiple trailing descriptors can still hide a valid rival.

**Result boundary.** [The entry point](agent.py#L15940) returns request, model-call and step counts plus a minimal crash marker on an exception. Seven [scripted boundary tests](analysis/v24-build/privacy.py) cover normal completion, construction failure, both fallbacks and exceptions after completion. Internal state still exists during the episode. Consumers of the old detailed return trace will receive less diagnostic information.

## Replay and outstanding risks

The [strict replay](analysis/v24-build/replay-Codex.jsonl) verifies the original agent first. A changed model request stops the comparison. The continuation then remains unknown.

| Archive and clock | Episodes | Equal | Changed request | Native mismatch | Different ending | Prior complete orders reproduced | Correct declines reproduced |
|---|---:|---:|---:|---:|---:|---:|---:|
| Recent, original | 46 | 18 | 20 | 8 | 0 | 12/18 | 1/2 |
| Recent, ticket | 46 | 22 | 24 | 0 | 0 | 13/18 | 1/2 |
| Earlier, original | 130 | 9 | 109 | 10 | 2 | 0/39 | 2/4 |
| Earlier, ticket | 130 | 11 | 116 | 0 | 3 | 1/39 | 2/4 |

All 46 recent episode summaries match [v23](analysis/v23-build/replay-Codex.jsonl) on each clock. No previously reproduced correct order or correct decline lost its match. The earlier 71-cent episode now stops at request 6 instead of 8. A separate six-item episode still stops at request 31 with a changed cart action. Reusing the old response would confound these comparisons.

All three [changed ticket-clock endings](analysis/v24-build/endings-Codex.jsonl) previously failed the second of six requirements. One 5,331-cent order now corrects the cart in two additional steps and receives six correct verdicts. The other 5,331-cent order and the 5,420-cent order end in a decline. Those declines avoid an incorrect purchase and earn no demonstrated completion credit. The original clock reproduces only the first two comparisons. This is a local replay result. Overall live accuracy remains unknown.

The shopper study used **480 messages instead of 400** over 160 runs, within the fixture allowance. It demonstrates improved disclosure on one recorded task. The [archived price cases](analysis/v24-build/price-Codex.jsonl) passed 16/16. In the [prescribed alternative basket](analysis/v24-build/basket-Codex.jsonl), the new choice led to a 2,428-cent order. That experiment supplies other lines and reads explicitly.

[Property evidence](agent.py#L12404) uses the current shelf and revision. It distinguishes competing field names before selecting matching values. All 12 [focused cases](analysis/v24-build/binding_audit.py) passed, including distinctions between the item and its packaging. Of six [recorded readings](analysis/v24-build/binding-v24-Codex.jsonl), five retain [v23 coverage](analysis/v24-build/binding-v23-Codex.jsonl). Strict proof of `frame style` from a different field falls from 7/7 to 0/7. Both `frame` and `frame type` still prove all seven. This loss of inferred evidence could reduce valid choices.

## Wider checks

The [historical comparison](analysis/v24-build/history-Codex.txt) has 41 matching outputs, six changes, three retired checks and no missing runs. Equal output can include a known failure. The [vocabulary sweep](analysis/v24-build/vocabulary-Codex.txt) newly reports failure. All ten synthetic examples passed, but the sweep marks 13 expansions of `dietary` or `age` as unsupported. It tests every extra word against the candidate's old fixed `FACET_WORDS` set and defaults to an empty set when absent. This also flags a positive mapping required by the same synthetic tests. The 13 flags require independent interpretation. Six [same-ID revision checks](analysis/v24-build/revision-Codex.jsonl) confirmed that new conflicts invalidate an earlier match and a subsequent correction restores it. The field inference gap above remains open.

The [check summary](analysis/v24-build/checks-Codex.json) records 49 current invocations and five older diagnostics. The two dispatch matrices passed 408/408 and 300/300. All three 36-case seeded runs passed. Seven runs of 29 combined cases passed. The 57 earlier agent checks and nine historical receipt checks retained their expected outcomes. All [21 pagination comparisons](analysis/v24-build/pages-Codex.jsonl) matched. The archive-backed extensions passed 28/28 choice, 80/80 review, 24/24 spending and 37/37 correction checks.

The [paired measurements](analysis/v24-build/paired-resources-Codex.json) cover nine timelines. [Three paired rounds](analysis/v24-build/timing-Codex.json) preserved store calls, model calls, prompt bytes, review counts, customer messages and outcomes. Across 27 comparisons, the median increase in local elapsed time was 588 microseconds. The largest additional traced allocation was 62 bytes. Profiling highlighted monetary normalization and repeated receipt inspection. Timing is local and sensitive to other workloads.

The active arm of the historical question-allocation check held at 24/32 on practice data and improved from 22/32 to 24/32 on qualifying data. The entire gain came from the single shelf-choice task above. The full script still reports failures from older comparison arms calling removed methods. The separate shopper simulation passed on both sources. Its two local disclosure estimates moved from 12.5 to 13.5 and from 15.4 to 16.1 out of 32. Neither estimate measures live purchases.

- The [original v22 checks](analysis/v24-build/legacy-Codex.json) remain at 220/221. The old refresh case expects another cart read after a verified replacement. The 1,500-cent refusal and 1,600-cent purchase both occur.
- v21 remains at 38/42. Three expectations authorize purchases without an affirmative reply and one includes an above-limit purchase. Earlier interview, approval, review and validation diagnostics retain their individual failures.
- The old brown-item fixture expects a contradictory purchase attempt and stops on its assertion. The older quote script reproduces steps 105 and 165, reports a difference at 59 and stops before 78 when the choice is outstanding.
- The shared subset remains at 98/99. The `checkout_events` variant fails `test_variants_keep_the_verdicts`. A separate mixed-agent baseline still fails `test_cart_recovery[agent.py-baseline-1-a]`. Shared tests and graders were left intact. The entire repository test suite was not run.

Keep the new source available for further evaluation. Before promotion, resolve or explicitly accept the inference gap, measure the value of the additional contacts and obtain fresh responses for changed requests in an authorized evaluation.
