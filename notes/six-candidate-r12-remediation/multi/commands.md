# MULTI R12 commands and retained development outputs

All commands ran in `/work/_tensor/oro/private/oro`, offline. Miner executions
used scripted inference, fake clocks and local fixtures. The common test prefix
was:

```sh
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 python3 -B -m pytest -q
```

| Output stem | Arguments after prefix | Result / qualification |
| --- | --- | --- |
| `focus1` | `tests/test_multi_r12_remediation.py` | 127 passed, 9 failed. Four quarantine tests incorrectly counted the harness's preflight callback as a delivered inference; new fixture corrected to use request number. Four neutral/omitted progress-act recoveries and the `Lets you` description exposed draft defects. |
| `focus2` | `tests/test_multi_r12_remediation.py tests/test_multi_r11_remediation_interfaces.py -k 'not optional_question'` | 238 passed, 2 explicitly deselected; partial development gate only. The excluded reserve controls are included in the full family gate. |
| `focus3` | `tests/test_multi_r12_remediation.py` | 168 passed, 4 failed. New fixture removed stock from the store's internal product, causing its search implementation to throw; corrected to remove it only from the actual returned search row, matching the independently reproduced defect. |
| `focus4` | `tests/test_multi_r12_remediation.py tests/test_multi_specialization_policy.py tests/test_specialist_candidate_parity.py` | 652 passed, 5 failed. Draft M0 trigger used the wrong local variable and a nonexistent Offer.step; M1's read counter improperly included legitimate repeated detail duties. Corrected within new implementation, preserving old assertions. |
| `focus5` | same as focus4 | 656 passed, 1 failed. Final M0 `Offer.step` use corrected to its actual source-step ledger. |
| `focus6` | `tests/test_multi_r12_remediation.py tests/test_multi_r11_remediation_interfaces.py tests/test_multi_specialization_policy.py tests/test_specialist_candidate_parity.py` | 777 passed. Earlier draft result, not a seal of final bytes. |
| `interfaces1` | `tests/test_multi_r12_interfaces.py` | 23 passed, 1 failed, 2 skips. Our historical-control replay has 22 unchanged cart inspections, rather than the published adapter's 21; compare actual matched native control and candidate, not an asserted published count. |
| `focus7` | `tests/test_multi_r12_remediation.py tests/test_multi_r12_interfaces.py` | 260 passed, 2 explicit M1-only skips. Final tests replace those skips with meaningful M0 known/missing-price controls. |

`empty-choice-quarantine.stdout` records an additional actual-entrypoint
malformed-receipt reproduction: under the fixed approved Haiku pin, an empty
choices list plus a billed reasoning token allowed both old draft callers to
retry the same model and purchase. This is the same accepted P0 receipt-order
category. It supplements the immutable R12 assessment's malformed-fence witness.

The `edit_*.py` files retain deterministic implementation-edit commands. They
are historical mutation scripts, not runnable validation helpers: do not rerun
them against already edited sources. The first `edit_money.py` command stopped
after the M0 edit because M1 uses `tokens` rather than `pattern`; the subsequent
M1-specific script completed that independent source. A first gate-runner
invocation used parents[4] and failed before pytest; corrected to parents[3].
Neither failure executed a miner, built an artifact or changed old tests.

The full-family command, environment, exact before/after hashes and actual
result are recorded by `run_family_gate.py` in `family-source.json`; its raw
stdout/stderr and JUnit XML are retained separately. Do not equate any source
mock test result with a race score, paid-model quality or server acceptance.

| Additional output stem | Recorded cohort / command qualification | Result / qualification |
| --- | --- | --- |
| `overlay1` | `tests/test_multi_r12_remediation.py tests/test_multi_r12_interfaces.py tests/test_multi_r8_remediation.py tests/test_multi_specialization_common.py tests/test_multi_r6_remediation.py tests/test_multi_specialization_policy.py tests/test_specialist_candidate_parity.py` | 2689 passed, 2 failed. The two failures depended on a hypothetical unasked future answer after complete actual deictic permission; coordinator independently adjudicated the exact two-case migration. |
| `anchor-overlay` | Filtered anchor/common development cohort; the exact historical filter was not saved in this raw log | 120 passed, 1672 deselected. Development only, on a temporary conservative anchor overlay; not final bytes. |
| `deictic-adjudication` | Filtered actual-delivery deictic/withdrawal cohort; the exact historical filter was not saved in this raw log | 28 passed, 272 deselected; actual native consent/withdrawal controls. |
| `receipt-coverage` | New interface unknown-usage/prefix-literal development cohort | 4 passed, 64 deselected. |
| `financial-coverage-repair` | `tests/test_multi_r12_interfaces.py tests/test_multi_r12_remediation.py tests/test_multi_specialization_common.py tests/test_multi_r11_remediation_interfaces.py -k 'money or bound or interval or quantity or lower or upper or source or financial or nonmoney or owned or payable or literal'` | 394 passed, 354 deselected; explicit financial-head foreign-unit repair, partial development gate only. |
| `comparison-coverage-repair` | same four files, `-k 'money or bound or interval or quantity or lower or upper or source or financial or nonmoney or owned or payable or literal or comparison or dimension'` | 418 passed, 2 failed, 354 deselected. Both compact `10USD` actual purchases exposed a numeric/unit spacing gap; raw failures preserved. |
| `comparison-coverage-repair-2` | same four files, `-k 'money or bound or interval or quantity or lower or upper or source or financial or nonmoney or owned or payable or literal or comparison or dimension or count'` | 428 passed, 352 deselected; compact literal correction and genuine native count ownership. |
| `comparison-coverage-repair-3` | same arguments as preceding row | 434 passed, 352 deselected; final finite owner check also rejects fake same-unit encompassing predicates. |

The filtered historical rows above distinguish recorded cohorts from a persisted
exact shell command; no missing old filter is inferred from its count. The
final affected command has no `-k` filter. It is generated verbatim in
`affected-source-final.json` by:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B notes/six-candidate-r12-remediation/multi/run_affected_gate_final.py
```

The historical full-family command was generated by `run_family_gate.py` and
retains 5570 passed / 44 failed / 2 skipped. The later
`run_family_gate_final.py` attempt was stopped explicitly with Ctrl-C before
source mutation: tool session 46805, exit 130. Its 2455 completed progress
symbols and unchanged input hashes are retained in
`family-source-final-interrupted.json`. Neither is a passing final full-family
claim.

The eight complete native actual-delivery traces came from:

```sh
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 python3 -B notes/six-candidate-r12-remediation/multi/deictic_traces.py
```

This was run against the exact pre-foreign-repair hashes recorded in each
trace. Do not rerun it into the same historical output names.
`repaired-source-freeze.json` records final owned Python, source sizes and
exact approved-policy AST comparisons. The separate architecture record
compares the real native methods with `git show 690fe2a:<source path>`; it is
not a claim that the entire controller or every contract method is unchanged.

| All-entry-route extension output | Exact arguments / command | Result / qualification |
| --- | --- | --- |
| `legacy-foreign-comparison-audit.stdout` | Inline offline actual-entrypoint loop, both source files; `Buy one widget under 100 credits; at most 10 TOKENS.` and compact `10TOKENS`; scalar budget 100 credits, product 30 credits | Four wrong purchases on the exact hashes printed in each trace. This proved the same P0 needed the legacy path too. |
| `financial-entry-routes` | Same four focused files as preceding comparison rows, `-k 'money or bound or interval or quantity or lower or upper or source or financial or nonmoney or owned or payable or literal or comparison or dimension or count or monetary or numbered'` | 474 passed, 6 failed, 332 deselected. Pending ranges incorrectly stopped before their registered exact correction. |
| `financial-entry-routes-2` | Same arguments | 480 passed, 332 deselected. Monetary debt owner now inherits only its actual staged budget unit; foreign comparisons remain unowned. Additional four fresh-answer sibling tests are executed in the final unfiltered affected gate. |

The first affected gate was explicitly stopped with Ctrl-C at tool session 2453,
exit 130, before the authorized legacy-route repair. The separate
`affected-source-final-interrupted.json` records unchanged owned Python and
observed progress; the process did not complete and is not reported as passing.
No bound source or test was mutated while either interrupted gate still ran.
The final current command, on `repaired-financial-routes-freeze.json` bytes, is:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B notes/six-candidate-r12-remediation/multi/run_affected_gate_final2.py
```

Its NEW outputs are `affected-source-final-2.{stdout,stderr,xml,json}`. It has no
`-k`, deselection or skip directive. Exact source, every family test, parity and
owned helper hashes are recorded before and after. Earlier results and freeze
files are preserved; their source identities are not silently replaced by the
final ones. Results overlap and must not be added as independent sample counts.

| Article lexer repair output | Exact arguments / command | Result / qualification |
| --- | --- | --- |
| `affected-source-final-2.*` | Exact command and environment in the bound JSON, using `run_affected_gate_final2.py` | Completed stable result 3261 passed / 8 failed, 260.50s pytest. All eight failures are old R8 positive money clauses where the new inventory mistook `the` for a literal prefix unit. The final article controls were not yet present: this run had 382 new tests, all passing; native 25 and parity 420 also passed. No final-pass claim. |
| `article-coverage-repair` | `tests/test_multi_r8_remediation.py::test_complete_initial_money_relation_not_extraction_flag_controls_boundary tests/test_multi_r8_remediation.py::test_article_and_suffix_do_not_erase_complete_operator tests/test_multi_r11_remediation.py::test_informative_same_operand_money_answer_uses_registered_scope tests/test_multi_r12_interfaces.py` | 388 passed, 2 failed. All original assertions passed. Two new nominal positives omitted the truthful monetary debt and precise registered answer; new fixture corrected to use the existing protocol. |
| `article-coverage-repair-2` | Same arguments | 390 passed in 26.79s. Actual article/real literal-unit positives and compact foreign-unit adverse controls included. |

The final current frozen command is:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B notes/six-candidate-r12-remediation/multi/run_affected_gate_final3.py
```

This also includes the entire old `test_multi_r11_remediation.py`, in addition
to the interface file. Current bound outputs use the NEW
`affected-source-final-3` stem. `final-article-source-freeze.json` freezes all
owned source/test/helper bytes after the finite grammatical repair. No further
source, test or helper mutation is authorized during the coordinated final gate.


Final owned affected gate: **3533 passed**, zero failures/errors/skips or
deselections, 291.05s pytest / 294.838s wrapper. `affected-source-final-3.json`
proves every bound source, family test and owned helper hash is unchanged.
The XML contains 398 new R12 cases, 25 native specialization cases and 420
specialist source-parity cases; these are subsets of 3533, not additional
independent results. `outcome.json` records exact counts per file and the
remaining coordinator artifact gate. No further source/test/helper write or
build/commit was performed by this worker.
