# Independent MULTI assessment of Wesley's eighth six-candidate review

Status: assessment and next repair plan only. No miner, generated artifact,
existing test, review, probe, saved output, frozen base or controller changed.
No build, live model call, network operation, registration or submission ran.

## Reviewed identities and method

The immutable reviewed delivery is `0e4b26d`; the current review commit is
`4586ac8aac32a320451a05a187db7ef705c76997`.
[Wesley's review](../../miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r8.md)
and his original evidence remain unchanged.

| Candidate | Independent source | Standalone target | Identity | UTF-8 bytes | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| M0 | `implementations/multi_optimizer/agent.py` | `miners/02_multi_optimizer/agent.py` | `multi_optimizer.constraint_table.v10` | 275129 | `963bc9372338b5d5853c6e20c71e95f9ecaf1b287bd58cb8f21a4394943ed0bd` |
| M1 | `implementations/multi_optimizer/alternate.py` | `miners/02_multi_optimizer/agent_v1.py` | `multi_optimizer.basket_frontier.v8` | 190352 | `73c4f035037334c343b1e7552c95cee6193e320ee2738a08778a2d80f23c399e` |

Both targets equal their corresponding source bytes. The read-only replay
imports the published current-protocol adapter and harness definitions, never
their output-writing main functions. M0 receives its `clauses[].basis` with
the exact current question, item and approval/refusal act; M1 receives its
independent `clauses[].response_to`. Atomic fact answers receive the actual
predicate target, rather than a fabricated purchase-act basis. The round-seven
and round-ten `h7.py` harness files are byte-identical.

All runs invoke the real `run_episode` through a scripted proxy and an explicit
deterministic clock. The replay does not replace either controller or provide
product truth through an approval label. Inputs, commands, modes and SHA-256
bindings are retained in each new invocation/result pair. Every successful
gate records stable input bytes and zero escaped errors or hangs.

The authoritative executions comprise 996 diagnostic episodes, including
observed defects rather than 996 passing behavioral assertions, plus 16 passing
unchanged preference/refusal contract tests:

| New record | Source mode | Artifact mode | Scope |
| --- | --- | --- | --- |
| `*-published.json` | 140 episodes | 140 episodes | Exact R14-M1 protocol/corpus, atomic controls and TF6 money task |
| `*-recovery.json` | 58 episodes | 58 episodes | R14-M3 recovery twins and five R14-M4 follow-up variants |
| `*-controls-v2.json` | 264 episodes | 264 episodes | 58 whole/split false-label requirements per candidate, unresolved-clause and extra scoped controls |
| `focused-v2-results.json` | 36 episodes | 36 episodes | Full request/source state, nonliteral withdrawals, money boundaries and actual fact authority |
| `preference-refusal-*-result.json` | 8 passed | 8 passed | Soft/hard strength, actual refusal, property no-preference and fresh replacement approval |

The [summary](multi/summary.json) authenticates the reports and maps functions
to exact current source lines. All 140 newly produced artifact result objects
equal Wesley's saved `r14_m1_heldout_current.results.json` objects, and all 140
source objects equal the artifact objects except for their mode label. His
saved v9 outputs are compared and their prior Git objects authenticated; no
historical miner is executed. That corroborates his comparison data without
independently establishing the environment of his original v9 run.

The previous full generated-artifact suite's 9066 passes are preserved prior
delivery evidence; the whole suite and all 101 historical probe scripts were
not rerun for this assessment. The focused gates below establish the current
new findings. They do not measure race rewards or general natural-language
accuracy.

## Decisions on every MULTI finding

Counts are per candidate; current source and artifact results agree.

| Review claim | Decision and exact observed scope |
| --- | --- |
| §2.1 bookkeeping and identity | **Confirmed for current MULTI identities.** Source/artifact hashes match the manifest. The prior 9066 suite and 101 reruns are historical validation records, not newly executed assessment gates. Root assessment checks common bookkeeping separately. |
| §2.2 common vocabulary and independence | **Partially supported.** Both local act reducers contain corpus-shaped vocabulary and fixed constructions. That proves a shared semantic bottleneck, not identical controllers, winner containment, server acceptance or a live quality ranking. Keep all six requested candidates. |
| §2.3/§3.3 false labels | **Confirmed in the finite sweep.** Each candidate buys 0/58 under whole `answer` and 0/58 under split `answer` labels in both modes. The source-aligned dishonest labels use the correct family protocol. Honest R14 conditions and neutral mislabels also buy 0/12. Unknown/unresolved clause controls remain blocked. |
| §2.3 R12/R13 corpora fixed | **Supported by preserved unchanged-source delivery gates and Wesley's saved reruns.** We did not independently repeat every old script; do not describe the new R14 runs as those old gates. |
| §2.4/§3.1 fresh approvals regress | **Confirmed.** M0 and M1 buy 3/12 directly, each with one message; the other nine stop after two messages. The preserved same-corpus v9 outputs buy 8/12 each. |
| §2.4 closed frames cause the misses | **Confirmed for the reproduced path.** A valid typed approval alone does not own its source; the finite reducer returns no role, and the same finite legacy recognizer denies the meaning-question route. This is a conservative safety decision followed by an unusable completion transition. A whole-repair claim of pure corpus memorization is unsupported: previously unseen requirements are also blocked successfully. |
| §2.5/§3.1 natural follow-up fails | **Confirmed.** The natural answer produces no extra purchases: 3/12 total, unchanged from direct completion; all 12 requirement-restatement twins remain blocked. The five-choice diagnostic completes only for its explicit quoted withdrawal. |
| §2.5 only literal `I withdraw...` can recover | **Rejected as a universal statement.** Actual three-message episodes also complete for quoted `Please drop...` and `Remove...` in both candidates. M0 additionally completes for `I no longer require...`; M1 currently does not. The original claim is correct only within its five tested wordings. |
| §2.6 strict monetary phrases | **Confirmed, P0.** Both candidates buy `h1-r` at 459 for `short of 459 PHP` and `below the 459 PHP mark`, although the strict task requires the 399 fallback. Synthetic below/equal/above checks reproduce buying at 29 and 30 but rejecting 31 for a strict bound of 30. |
| §2.6 `never more than` stops in all six | **Rejected for MULTI.** Both our 140-row artifact reproduction and Wesley's own saved objects buy `h1-r` at 459 correctly. MULTI's 8/10 money summary agrees with the data; the shared all-six prose does not. |
| §2.6 prefer below whenever an operator is unknown | **Partially supported proposal.** Equality must not be licensed by missing meaning, but an unknown relation might be lower, exact, range or contradictory. A below-bound choice needs established upper direction, literal unit and quantity, and all other hard/objective/fallback rules. |
| §2.7 held-out novelty | **Limited to published provenance.** The root assessment reproduces the immutable lexical scan. Lexical nonoverlap is not a statistical accuracy guarantee or proof of corpus creation time. These texts are now development evidence. |
| §3.2 rejections | **Confirmed.** Three of six buy the freshly approved alternative `b`; none buys rejected `a`. Nine missing approvals and three missing alternative completions are distinct from an unsafe purchase. |
| §3.2 explained facts | **Confirmed for the four selected cases per candidate.** NOT(eq) and flat `ne`, two explanation styles, buy 0/4. Positive controls buy `b` 2/2; contradictory-polarity and independent-tail controls buy 0/2 each. Not every explanation is rejected. |
| §3.2 refusal plus a need | **Confirmed for corrected refusal-first fixtures.** Two of four variants reach steel `b`, both without and with a three-message limit. The earlier preference-first empty-refusal-quote problem is absent. Existing correctly scoped soft and hard refusal controls still pass and preserve strength. |
| §4 keep M0 | **Accepted as filename/development continuity, not proven superiority.** Both candidates require repairs. M0's extra withdrawal completion is a concrete local difference, not a race-score ranking or reason to remove M1. |

## Reachable causes and qualifications

### Unknown proposal meaning is treated as a product condition

In [M0 source](../../implementations/multi_optimizer/agent.py),
`proposal_unit_role` (297–385) returns no role for `I approve of that one`.
`bound_proposal_event` retains that local residual, and
`retain_source_conditions` (2110–2247) creates the pending record at line 2244.
Its `reply_scope` flag calls `local_stance` (409–411), which merely asks whether
the legacy `proposal_parts` grammar recognizes the same fragment. Thus a miss
in one positive frame gate also prevents the existing `speech_scope` path.
`choose_acquisition` (3118–3126) asks for an exact property or explicit
withdrawal; `ask` (2923–2931) clears this path through explicit withdrawal.

In [M1 source](../../implementations/multi_optimizer/alternate.py),
`selection_cell` (272–356) is the independent local reducer;
`retain_instruction` (1288–1414) creates an analogous pending source cell.
Its `response_scope` flag uses `response_attitude` (379–381), which again calls
the finite legacy recognizer. The workflow at 2021–2029 asks for a property or
withdrawal. Both candidates already have typed meaning scopes; the repaired
transition must make those scopes reachable without treating an unrecognized
approval as an established new product requirement.

The natural follow-up still has to be analyzed in its actual question scope.
A typed `yes` to a property/withdrawal question is not an implicit answer to a
different, unasked meaning question. The present stop is safe; the defect is
the question/transition design. A replacement should explicitly quote the
uncertain source and register the intended meaning question before dispatch.

The literal-only claim is disproved by
[focused traces](multi/focused-v2-results.json). `Please drop` and `Remove`
followed by fresh approval buy within three messages for both candidates.
For `I no longer require`, M1's line 1753 recognizes and commits the withdrawal,
but its `retain_instruction.witnessed` rule at 1327 recognizes only
`withdraw|drop|remove`. A new source residual remains and blocks the final
approval. M0's common explicit-withdrawal recognizer consistently handles the
same wording. Align M1's committed witness with its actual withdrawal reducer;
do not fix it by deleting residuals globally.

### Explanation truth, scope and purchase authority are separate

M0 `fact_span` (183–228) and M1 `explanation_fragment` (171–209), through
`explained_vote` (212–213), recognize selected
local factual constructions. In the first R14 NOT(eq) episode, the answer for
Tritan, `Yes, Tritan copolyester counts as plastic.`, is accepted. The next
answer, `No, steel is not a plastic material.`, is not accounted as the same
atomic proposition and becomes an unresolved condition. Other fresh
explanations fail at related local grammar/referent boundaries.

The adapter supplies factual target `plastic` to an actual question comparing
the observed material with plastic. It deliberately does not invent an
approval basis for that fact. The two positive controls succeed through this
same protocol, so a wholesale adapter-role defect does not explain the four
selected failures. Bare exact Yes/No answers correctly select steel `b` in
new controls. When a later actual purchase question receives No, or only an
unscoped material explanation, no purchase occurs. Preserve that distinction,
the original NOT/flat-ne polarity, contradictory controls and independent
instruction tails. No material ontology or global synonym table is justified.

The new unchanged-contract tests also confirm that correctly scoped
preference-first refusal can commit steel as either soft or hard, retain
property no-preference, refuse the original selection and obtain a fresh
second approval within three messages. R14's two missing refusal-first
completions must not be repaired by hardening every preference or conflating
refusal with permission for the replacement.

### Money uncertainty currently becomes inclusive permission

M0 `bound_strictness` (127–171), installation at 804–807, and final budget
comparison at 1845 show the path. M1 `money_operator` (95–136), installation
at 615–619, and price comparison at 1109 behave likewise. Both strict phrases
return no relation; an omitted strict flag remains absent and final equality
is accepted. Recognized inclusive `never more than` correctly resolves to an
inclusive upper bound and must keep working.

The extra `above the 30 credits threshold` diagnostic intentionally supplies a
faulty compiler's upper-budget record. It demonstrates that the same unknown
path admits 29/30 and rejects 31 despite the source's lower direction. This
is an adversarial extraction control, not a claim that the actual LLM produced
that compiler output. It disproves the safety of a universal below-bound
fallback. In TF6, unknown equality also cannot establish that the preferred
BL22B group is infeasible, so it cannot alone authorize the QX9 fallback.

## Settled candidate-specific repair acceptance

1. **M0 table:** keep role-unknown cells separate from established requirement
   cells. Register a targeted meaning question with the exact source span,
   previous question, live proposal/field, expected direction, quantity,
   payable/unit and relevant revisions. A scoped answer can discharge only
   that semantic uncertainty. Use the existing non-thinking interpretation
   call; do not add another courtesy whitelist or unconditional model call.
2. **M1 frontier:** implement the same external contract through its own source
   journal and workflow transitions. Bind the new question before dispatch and
   reconcile its fresh answer before advancing the frontier. Fix the
   `no longer require` commit/witness mismatch using the actually committed
   scoped withdrawal, without copying M0's controller.
3. **Both meaning paths:** test direct recognition separately from completion
   after a valid recovery. Preserve all 58 whole/split false-label cases,
   explicit unknowns, omitted updates and fabricated complete records.
   Ordinary generic Yes cannot erase independent invoice, material, delivery,
   recipient or quantity conditions. A genuine condition remains pending
   until an explicit scoped correction/withdrawal or satisfiable commitment.
   Known soft/hard strength and property-specific indifference remain separate.
4. **Both fact/refusal paths:** recover the exact atomic proposition or refusal
   meaning without manufacturing facts or changing NOT/OR. A Yes to a meaning
   question about refusal confirms refusal. Test actual original exclusion,
   replacement choice, fresh approval, later No and stale payable separately.
   Recovery must fit the actual three-message/step reserve; safe unresolved
   stopping is preferable to an unproved purchase or false no-fit decline.
5. **Both monetary paths, P0:** represent relation direction and equality
   permission distinctly from unknown. Cover strict/inclusive upper and lower,
   negation, equality/range, unknown operators, exact units, quantity, conflicting
   extraction flags and later budget revisions at below/equal/above values.
   Equality under both reviewed strict phrases must never buy; a proven
   inclusive cap must still allow equality. Preserve objectives, ranked
   fallback, possible-dominator, catalog-completeness and current-cost gates.
6. Preserve independent controllers, frozen baseline identities, approved
   OpenRouter-only non-thinking models, actual dispatch caps, all source/model
   budgets, stockout/unknown-effect/procedure freshness and strict standalone
   size below 900000 bytes. After authorized source repairs, run family/shared
   source gates before committed-input builds and a new whole artifact suite.
   This assessment is not implementation proof or a ranking of the candidates.

## Reproduction and retained diagnostic failures

All exact Python commands and environments are in the invocation records.
The main diagnostic command is
`PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r8-assessment/multi/replay.py --mode source --group published`,
with `artifact` and `recovery` selecting the corresponding other successful
records. The corrected controls use `replay_controls.py`; detailed state
controls use `focused_v2.py`.

The first controls runner completed its episodes but shadowed its output label
with `split` while serializing. Its raw outputs and tracebacks remain in
`source-controls.out/.err` and `artifact-controls.out/.err`; no result JSON was
created. The unchanged first runner and successful published/recovery reports
are preserved. The new corrected runner writes only `*-controls-v2.*`.

The first focused runner likewise completed its episodes, then could not
serialize tuple-keyed internal dictionaries. Its stdout, stderr, invocation
and original truncated result bytes remain; the partial result was renamed
`focused-results.json.partial` to distinguish it from a valid JSON record.
`focused_v2.py` serializes dictionary coordinates explicitly and writes only
new `focused-v2.*` paths. These are assessment recorder errors, not miner
failures, and are not counted as additional successful validation.

The [evidence index](multi/evidence-index.json) binds all new records and this
family document. It excludes itself; the final repository commit binds it.
No original evidence path was overwritten by either failed or successful run.
