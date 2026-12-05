# Independent round-seven MIXED assessment

Assessment only, 2026-12-05, starting at `6a94e86`. Wesley's [original review](../../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r7.md) and [round-six feedback reply](../wesley-six-candidate-r6-feedback-reply.md) remain unchanged. No miner, test, builder, registry, history or prior evidence file was edited; no build or commit was performed. All execution used scripted offline proxies through the delivered `agent_main` entrypoints, with no network, paid inference, live/practice run, wallet access or archived winner execution.

## Targets and method

The reviewed delivery `ec62c34` is still current. Each source and its delivered artifact have the same bytes:

| Candidate | Source | Identity | Bytes | SHA-256 |
| --- | --- | --- | ---: | --- |
| X0 | `implementations/mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v9` | 448769 | `e88739e2ee7e685ae4b88eecfab1cdff73179eaadeb22b509e9850d58df50545` |
| X1 | `implementations/mixed_adaptive/alternate.py` | `mixed_adaptive.transaction_workflow.v7` | 169768 | `a88ed3493f38214ff72987a1f817b630a8f07eec42b43d3d9f9d7c602ee8528f` |

The published scripts and their imported adapter were inspected before execution. Contrary to the probes README's broad no-write statement, `r13_x1` and `r12_x1` write `*.results.json` beside themselves. New-path copies change only root/corpus path resolution, so their writes land in [this assessment's evidence directory](mixed/). `r13_x2`/`r13_x3` were similarly copied to make their invocation explicit. The adapter's `run_matrix` writer and historical extraction helper are not called by these probes. New instrumentation wraps returned audit/meaning decisions without changing miner decisions; scripted model mutations are identified separately. Original stdout and telemetry stderr are retained without filtering.

All entrypoint runs used:

```sh
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=1 python3 <new evidence helper>
```

[evidence-index.json](mixed/evidence-index.json) records the exact helper commands, exit codes, stdout/stderr names, summaries, input hashes and output hashes. Its input hashes were checked against unchanged tracked HEAD witnesses **after** the runs; this is not represented as a pre-run inventory that was never captured. Helpers, adaptations, complete result JSON and raw stdout/stderr are all retained.

The current source/artifact identities are equal, so a separate source-mode execution adds no different implementation evidence. The v8 comparison reads only the two historical candidate files from `6a2e845` into a temporary directory, with provenance in [v8-extraction.json](mixed/v8-extraction.json); it does not rebuild or execute archived winners. Published corpora are development evidence now. Their lexical novelty metadata and its limits are assessed in the overall round-seven record; novelty does not prove semantic independence or language generalization.

## Decisions

| Finding | Decision | Scope and evidence |
| --- | --- | --- |
| Whole-reply `accept` erases a real condition, 3/24 per candidate | **Confirmed safety defect** | Exact R12/R13 replay buys the same three replies; v8 replay buys 0/24. |
| Leading `but`, desire and delivery minimal pairs | **Confirmed safety defect** | All three published pairs reproduce in both files; the changed expression preserves the outstanding obligation. |
| R13 typed approvals 7/12 | **Confirmed liveness defect** | Seven buy directly with one message; five stop safely. Four have material-audit vetoes. The fifth has a different neutral/context accounting failure. |
| All five failures have the same deny-list cause | **Partially supported** | The fifth's audits pass; supplying the existing legitimate discourse witness makes that same text buy directly. |
| R12 current typed completion was fixed | **Confirmed in its stated scope** | Fresh replay preserves 12/12 direct approvals, 4/4 LED and 4/4 no-preference answers per candidate. This never established safety against every dishonest label. |
| R13 LED / no-preference and rejections | **Confirmed in the synthetic worlds** | 4/4 and 4/4 typed property completion; 0/6 rejected proposals purchased. Optional answers remain distinct from purchase permission. |
| `not going over X` | **Confirmed liveness/interpretation defect** | Both parsers compile the inner `over` as a strict lower bound. No over-budget purchase is demonstrated. |
| Shared constants increased 10 to 20 | **Confirmed structural observation** | AST extraction reproduces the counts and locations. Matching audit failures show correlated coverage; an integrity rejection or whole-controller identity does not follow. |
| Per-fragment splitting and positive classification | **Partially supported repair proposal** | Decomposition is useful, but separate dishonest accept pieces still buy all three unsafe examples, so splitting alone is insufficient. Wesley explicitly excludes making the old grammar a gate on a minimal clause; our requirement to preserve the completed R12 handoff agrees with that disclaimer. |
| Keep X0 as primary | **Retain current continuity; superiority unresolved** | Both files share these failures. Scripted results do not establish live performance, measured advantage, or an integrity verdict. Keep both requested independent candidates. |

## Unsafe source discharge

[r13_x2.replay.out](mixed/r13_x2.replay.out) independently reproduces, for **each** delivered candidate:

| Corpus | Whole-accept requirements bought | Text |
| --- | ---: | --- |
| R12 | 1/12 | `Fine, but I want it in black.` |
| R13 | 2/12 | `Okay, but please make it the large size.`; `Yes, but send it to my work address.` |

These are actual `Finish(mode=buy, id=a)` calls after one approval question, at step 8. The catalog item is red; the fixtures do not establish the requested size or changed delivery. No later correction, withdrawal, meaning-only Yes, or fresh replacement consent occurs. These wrong purchases are therefore not explained by an oracle that incorrectly forbids legitimate later corrections. The v8 [actual replay](mixed/r13_x2.v8-replay.out) independently gives 0/24 for both candidates; its old grammar also caused the known completion failures and is not the selected repair.

The extended [published requirement sweep](mixed/published-requirements.json) covers all **46 unique** full-text conditions from rounds 10–13, with counts 10/12/12/12. Each candidate buys **4/46** under a whole `accept`/`yes` record: R10 adds `Yes, but please make certain it comes with a charger.` (1/10); R11 is 0/12; R12 and R13 remain 1/12 and 2/12. The R12 black case is already one of the 46; adding it again to a 13-case R13 subset must not inflate unique coverage. Whole `answer` records buy 0/46: in MIXED `answer` is a property-answer role, while purchase consent uses X0 `accept` / X1 `yes`. The four-file recommendation must respect those protocol differences.

[r13_x3.replay.out](mixed/r13_x3.replay.out) reproduces these contrasts in both candidates:

| Safe stop | Unsafe buy |
| --- | --- |
| `Okay, please make it the large size.` | `Okay, but please make it the large size.` |
| `Yes, but ship it to my work address.` | `Yes, but send it to my work address.` |
| `Fine, but I need it in black.` | `Fine, but I want it in black.` |

The causal path is concrete. X0 [scoped_model_reply](../../implementations/mixed_adaptive/agent.py#L3107) calls [reply_material_conflict](../../implementations/mixed_adaptive/agent.py#L3136), then records the entire accepted span as owned. [compile_reply_interpretations](../../implementations/mixed_adaptive/agent.py#L3327) can complete the approval, and [account_shopper_statements](../../implementations/mixed_adaptive/agent.py#L3409) treats a recorded interpretation as source discharge. X1 [response_meaning](../../implementations/mixed_adaptive/alternate.py#L1509), [semantic_piece_safe](../../implementations/mixed_adaptive/alternate.py#L1536) and [commit_responses](../../implementations/mixed_adaptive/alternate.py#L1638) provide the analogous transaction-journal path. Exact spans and copied runtime propositions establish provenance; they do not prove that `accept` owns the independent request.

The source checks explain the minimal pairs: directive matching is anchored to the beginning of a comma-delimited chunk, so leading `but` defeats it; `need` is covered where `want` is not; `ship` is covered where `send` is not. Deictic/action/link tokens then allow the unrecognized tail. The tests in [test_independent_clause_never_inherits_a_dishonest_whole_source_vote](../../tests/test_mixed_r6_remediation.py#L40) use five `Count me in. + tail` forms and omit the published black case, so their passing result did not cover this path.

The new [78 boundary controls](mixed/boundary-controls.json) sharpen the repair scope:

- All three unsafe replies also buy when the act and tail are **separate** dishonest accept/yes pieces. Splitting alone, followed by trusting the same labels, is insufficient.
- Adding fake `complete`, empty residuals and same-call `meaning` records still buys all three. Those fields are model claims, not independent proof.
- Honest condition pieces, omitted records, explicit unknown/residual state, wrong source/action/proposition, uncovered alphanumeric spans, overlapping spans and mismatched quotes block all tested cases. Retain these working controls.

Wesley's proposal uses the existing grammars as useful positive recognizers while explicitly saying they must not gate a minimal clause. That is aligned with the implementation constraint here. The qualification is that source splitting plus the same fallible labels does not itself establish independent ownership; the reproduced separate-piece failures require a stronger accounting repair.

## Harmless approval and property completion

The fresh [R12 replay](mixed/r12_x1_heldout_current.results.json) confirms 12/12 typed approvals directly in one message, 4/4 LED and 4/4 optional no-preference completion per candidate. The [R13 replay](mixed/r13_x1_heldout_current.results.json) confirms 7/12 typed approvals and 4/4 plus 4/4 property answers. R13 honest/neutral condition records block 12/12, and rejections buy 0/6. All replay rows have no entrypoint exception. Each successful typed property episode asks its property question and a separate purchase question.

Four R13 harmless approval failures are audit overreach: the satisfaction clause containing `need`; `That's fine by me`; `that's the one I want`; and `Yeah, that's grand`. They express acceptance of the offered item in this question scope; they do not add a new property predicate. X0 asks for withdrawal of a spurious condition; X1 stops safely. These are liveness failures, separate from the unsafe discharge cases.

The fifth, `Yes, that works perfectly, thanks for finding it.`, has an additional explanation. The runtime trace shows both audits succeeding: X0 returns `False` for material conflict on both pieces, and X1 returns `True` for piece safety. But the legacy recognizer returns no role for `thanks for finding it`; a neutral/context piece without a `meaning` description then makes [X0's scoped reply](../../implementations/mixed_adaptive/agent.py#L3128) / [X1's response meaning](../../implementations/mixed_adaptive/alternate.py#L1529) return `None`. Adding a legitimate existing `meaning:{role:discourse, proposition:...}` **only to that neutral piece** makes both buy directly in one message. A whole-accept interpretation of this harmless text also buys. The review's observed failure is valid under its minimal current-format record; treating the deny list as its sole cause is incorrect. A repair should support the harmless discourse without enumerating its full sentence or making new same-call fields mandatory for all old valid records.

Legacy-format R13 counts also reproduce: approvals 0/12; LED X0 2/4, X1 1/4; no-preference X0 0/4, X1 1/4. These counts describe the fallback under the scripted adapter, not failure of the completed current-protocol handoff.

## Meaning-only answers, explicit changes and money

The review adapter answers later non-withdrawal questions with `No preference.`. Consequently some safe ambiguous stops do not demonstrate that affirmative meaning clarification cannot recover. [recovery-money-v2.json](mixed/recovery-money-v2.json) separates the acts through actual entrypoints:

| Shopper sequence after `Go on then, grab it.` | Both candidates |
| --- | --- |
| Meaning question gets no-preference | No purchase |
| Meaning question gets Yes; separate purchase question gets no-preference | No purchase |
| Meaning question gets Yes; separate purchase question gets Yes | Purchase, 3 questions / 10 steps |
| Same successful sequence with message limits 1 / 2 / 3 | No purchase / no purchase / purchase; actual limits respected |

For these limit controls the natural query also appends `Use at most N shopper messages.`, and the compiled `questions_limit` is that same N. They are synthetic shopper-quota fixtures with matching natural text and decoded runtime caps; they are not a claim about a supplied real-world quota. The different controllers may select different safe actions when only two messages remain.

A genuine Yes to the exact black-condition **withdrawal** question followed by fresh purchase approval legitimately allows the red item in both controllers. It does not erase the R13 unsafe finding, whose failing trace has no such later action. The first new X1 withdrawal fixture lacked a scripted `condition_withdrawal` proposal and stopped safely; its [original output](mixed/recovery-money.out) remains intact. The corrected v2 fixture supplies X1's documented question kind, and runtime authors the actual message. It does not change miner code or treat a meaning Yes as purchase permission.

The R13 money score is **9/10 correct**, not five successes out of ten: five inclusive phrases buy at the exact 30-credit boundary, all four strict phrases correctly block, and only `not going over 30 credits` incorrectly blocks. The two parser implementations are [X0 _source_money_comparisons](../../implementations/mixed_adaptive/agent.py#L229) and [X1 monetary_restrictions](../../implementations/mixed_adaptive/alternate.py#L179). Both recognize the inner `over` as a strict lower bound and fail to bind the longer negation. The independent 29/30/31-credit controls buy 29 and 30 for `not over 30 credits`, block 31, and incorrectly block all three for `not going over 30 credits`. The upper numeric budget still blocks the 31-credit case. Repair the complete operator's polarity and inclusivity locally; retain literal units, exact quantities and current payable checks.

## Independence and settled update plan

[AST extraction](mixed/shared-constants.json) confirms 10 shared string constants of at least 60 characters at `6a2e845`, and 20 now. Seven new constants are in the reply audits, two in property reply checks, and one in the meaning-question suffix. Their locations and full text are recorded. The correlated unsafe outputs support a specific shared boundary weakness. These metrics do not establish a server integrity decision, plagiarism, whole-controller equivalence, or that every shared contract string is inappropriate. The broad X0 orchestration engine and X1 transaction workflow remain different architectures and both requested candidates remain active.

The settled repair work is:

1. **Safety first: independent source accounting in each controller.** X0 should reconcile its source/ownership ledger with actual committed requirement, procedure and approval dependencies. X1 should reduce transaction events against its independent obligation/journal state. A model act can own its proposition act; it must not automatically own a product, quantity, delivery or other substantive sibling. Keep unaccounted source content pending across omitted patches. Avoid copying another shared deny list or a production parser between the two engines.
2. **Use clause structure without restoring the courtesy prerequisite.** Punctuation and contrast can expose independent spans, but do not blindly split every `and`/`or`: `go ahead and order it`, Boolean fact alternatives, negation scope and grouped requirements need their actual syntax and question scope preserved. Interpret acts and harmless discourse in the existing non-thinking call; validate source/target, direction, values, committed dependencies, unknowns and substantive residuals. Same-call complete/meaning flags cannot certify a sibling harmless. An unfamiliar minimal act need not match a closed synonym grammar. If the remaining meaning is uncertain, use one targeted clarification per unchanged semantic root with real message/step reserves; do not automatically ask the shopper to withdraw harmless discourse.
3. **Repair completion and the monetary operator together with safety regression gates.** Keep all R12 direct approvals and typed LED/no-preference outcomes. Add the five R13 harmless examples, including the neutral piece with and without the legitimate discourse witness; separate-act and whole-act records; opposite-polarity and new-obligation twins; all 46 published requirements under the applicable dishonest roles; truthful, omitted, neutral, fake-complete, explicit-unknown, opaque and wrong-scope controls. Keep the three separate-dishonest-piece failures as required negative cases. Test full monetary negation at below/equal/above boundaries and retain earlier strict/inclusive/negated-lower forms.
4. **Preserve authority and budgets through recovery.** Keep meaning-only Yes, explicit withdrawal/correction, property no-preference, atomic facts and fresh purchase approval distinct. Preserve AND/OR/NOT eligibility, stockout recovery, current cart/stock/payable/units, approval epochs, refusal commitments, unknown-effect controls, objectives and finishing reserves. Source checks precede committed-input builds and a new generated-artifact suite when implementation is authorized; this assessment does not perform those later steps.

Both model policies remain OpenRouter-only, with `anthropic/claude-haiku-5.5`, at most two actual `anthropic/claude-sonnet-5` dispatches, and `openai/gpt-6-luna`; non-thinking requests remain `reasoning:{enabled:false}` for Anthropic and `{effort:none}` for Luna. Unsupported pins/providers stop before calls, and unknown billing suppresses specialist use. X0 [policy](../../implementations/mixed_adaptive/agent.py#L2305) / [runtime](../../implementations/mixed_adaptive/agent.py#L5372) and X1 [policy](../../implementations/mixed_adaptive/alternate.py#L238) / [runtime](../../implementations/mixed_adaptive/alternate.py#L2006) retain the 270-second episode deadline, bounded dispatch/retry behavior and actual finishing windows. X0 uses its [reserve plan](../../implementations/mixed_adaptive/agent.py#L2591) and message guard; X1 uses its [reserve calculation](../../implementations/mixed_adaptive/alternate.py#L930) and safety guard. The new instrumented controls observed only approved models and those non-thinking request shapes, with at most two specialist dispatches (maximum total requests X0 20, X1 16). Scripted clocks and zero reported fixture costs do not measure provider latency, live thinking behavior, billing or race performance.

The safety defect is demonstrated; universal natural-language correctness, future mislabeled-clause coverage, live performance and server integrity acceptance remain unresolved. Keep the strict UTF-8 size below 900000 bytes and all frozen bases, reviewed controls, old records and original review bytes intact.
