# Review of the fork_3 v10 correction plan

December 16, 2026 · [Revised plan](../../update-plan-agent-v10-2026-12-16.md) · [V9 diagnosis](../v9-review/README.md) · [Baseline checks](checks.json)

**Review outcome.** The revised design is ready for an isolated implementation decision. No v10 code was built or measured. Keep both existing builds on hold and retain v8 recovery as the submission candidate. The safety claims, expected gains and final byte count still require evidence. This review used local files and scripted stores at $0.

## Findings and changes to the draft

Three reviews covered static size, outcome criteria and the draft's end-to-end behavior. The author verified the findings against the pinned source, original test contracts and aggregates. The following decisions are reflected in the revision.

| Priority | Finding | Disposition |
|---|---|---|
| P0 | A valid refusal can select an order. Suppressing the fallback alone still permits a direct unapproved order. | Confirmed by the [four-way dispatch experiment](../v9-review/out/dispatch.json). Bind effect to the documented selector path and check raw intent and final typed arguments. Include both controllers and dedicated terminals. |
| P0 | Approval may be checked against a different proposal from the one shown. | Confirmed gap in the proposed tests. V9 lines 1182–1184 and 8417–8523 omit pre-incident fees from the signature and can stamp a signature at proof time. Actual reuse across a changed proposal is unproven. Add message-driven paired tests and bind consent at question time. |
| P0 | Existing controls require an unsafe setup. | Reproduced both first dispatches despite a zero item limit. The historical [payable reader](../v9-build/payable_tests.py) also injects approval for four rows. Split first attempts from reached retries. Test actual consent rather than assigning a signature in the new fixtures. |
| P1 | The public readers cannot serve directly as new pass criteria. | The [terminal probe](../v9-review/terminals/probe.py) asserts the defect, the [price replay](../v9-review/prices/replay.py) pins the old files and the [operation probe](../v9-build/operation_tests.py) can exit successfully with failed rows. Freeze the readers. Compare each future outcome against independent contract expectations. |
| P1 | The old [shadow audit](../v9-build/shadow.py) can miss a first attempt, a misclassified order or an intervening refusal. | Confirmed scope limitation. Observe every boundary from the first cart confirmation. Separate action attempts from scored outcomes. |
| P1 | Reinstating every prior ending can bring back a wrong order. | Rejected as a goal. Enforce paired safety first and publish the cost of unresolved stops. The older repair totals alone cannot show safety. |
| P2 | The initial 25-byte allowance makes integration uncertain. | Static headroom identified. Controller equivalence, external references and the final budget remain unverified. |

### Why these changes come first

An unauthorized purchase can occur on a normal refusal, and an over-limit purchase can occur before any checkout incident. More retries would expose both errors. The evidence supports separating terminal authority and the shopper's terms, then testing them together. The [fork_2 correction record](../../../fork_2/build-log-agent-v22-checkout-correction.md) also supports testing revised caps across substitutions and grounded units. No other fork's source or prompts enter this plan.

Avoid three shortcuts. Reverting the lexical predicate restores one wrong order with search. Omitting both uncertainty checks and restoring reads reproduces 14 sold-line repurchases. An always-stop policy misses valid orders and declines. The [paired v9 report](../v9-review/README.md) also found 32 of 39 recorded nonpasses unchanged from repair. All ten observed lower caps were stored correctly. The static label set lacked alternative historically correct singletons on nine graded sold-line replacements. A changed requirement still uses the original replica verdict. These histories cannot establish a general selection defect. Defer interview and global ranking changes.

## 1. Baseline verification

[check_plan.py](check_plan.py) checks historical evidence against Git record `823023624`, verifies the three source hashes and working distribution, reconstructs the forward expectations and reconciles the two aggregate interface comparisons. It reads a v9 source as bytes only. The [measurement script](space/measure.py) reads its syntax tree. The final commands below reproduce the original v9 probes on the existing local stage files. Run in `private/oro` with assertions enabled.

```bash
set -eu
F=forks/fork_3
D=$F/analysis/v10-plan
P=$F/analysis/v9-build
V=$F/analysis/v9-review
T=$(mktemp -d)
R=../../local-runs/anthony-2026-12-16/f3v9
H=163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10
python3 -I -B "$P/build.py" "$T/agent.py" > "$T/build.txt"
cmp "$P/out/build.txt" "$T/build.txt"
python3 -I -B "$V/verify.py"
python3 -I -B "$D/space/measure.py" "$T/agent.py" > "$T/measurement.txt"
cmp "$D/space/measurement.txt" "$T/measurement.txt"
python3 -I -B "$D/check_plan.py" "$T/agent.py" > "$T/checks.json"
cmp "$D/checks.json" "$T/checks.json"
cmp "$T/agent.py" "$R/checkout/agent.py"
python3 -I -B "$P/payable_tests.py" "$T/agent.py" "$H" "$T/payable.json"
python3 -I -B "$V/prices/replay.py" "$T/agent.py" > "$T/prices.json"
cmp "$V/prices/results.json" "$T/prices.json"
python3 -I -B "$V/terminals/probe.py" "$R" > "$T/terminals.json"
cmp "$V/terminals/results.json" "$T/terminals.json"
```

The two probes reproduced byte for byte. All 58 old payable decisions also matched the stored results. [checks.json](checks.json) records the historical misclassifications and expected corrective actions. The proposed outcomes remain untested on v10.

### Size review

The [measurement](space/measurement.txt) extends the method-sharing approach used in [v8 repair](../v8-repair/build.py). Its group letters refer only to this estimate. In stage N, test one independently reversible change at a time.

| Static operation | Projected saving | Remaining room below 900,000 |
|---|---:|---:|
| Start at v9 | 0 | 25 |
| Share nine equivalent methods across controllers | 5,022 | 5,047 |
| Remove 27 whole assignments with no static reads | 1,217 | 6,264 |
| Remove three more only after sharing eliminates their reads | 149 | 6,413 |

Confirm the judge model constants remain equal and no external adapter references the removed aliases. Preserve separate spelling state, time margins, distinct cap patterns and root parsing. Four further methods depend on different maximum-length behavior in the shape helpers. Exclude their estimated savings. A difference in execution, including a change to an already unmatched prefix, rejects that consolidation. Verify the size and originality checks on the final artifact before crediting any behavioral result.

## 2. Regression contracts for the next implementation

Keep historical results pinned. Use a separate comparison reader that takes a source path, SHA-256 and a fresh output directory. First reproduce every original input and verdict on v9. Stage N must match those existing behaviors, including the failures. For behavioral stages compare to intended effects derived from the store contract. Check types and schema at the original call and at the final wire. Serialize typed JSON for comparisons because Python equates Boolean false with integer zero. Treat missing cases, duplicate cases, fixture exceptions and harness errors as incomplete evaluation.

| Family | V9 observation | Forward check |
|---|---|---|
| Terminal contracts | 15 × 5 paths. 53 exact outcomes, nine unapproved order paths, ten missing declines, three altered references | Require all 75 expected wire outcomes. A missing call is allowed only where specified. Require exactly one actual call when a payload is expected. |
| Spending contracts | 29 × 2 paths. Each has 14 matches, 12 unsafe sends and three valid orders withheld | On each route send the ten allowed orders and withhold the 19 prohibited orders. Keep the 29 cases distinct from the original payable controls. |
| Historical payable family | 58 stored matches, including two initial zero-cap calls outside the old verdict | Use 56 corresponding end decisions plus four split zero-cap checks. Recreate approval by message in the four applicable rows among the 56. Register adjusted setup and both expected steps before testing. |
| Earlier operation and role tests | 16 operation, 50 ending, 80 wording, 32 selector and 52 sibling rows | Inspect each verdict. Retain the 80 role, 54 transport and 42 evidence controls. Preserve positive nested order and inverse Boolean cases. |
| Checkout controls | 133 checkout, 30 review, 26 supplemental, 24 row and 21 resource cases | Reproduce baselines and require an explanation of every changed action. Preserve valid outcomes on direct and model paths. |

Do not add counts across overlapping families. The 75 paths include multiple routes on the same contract. The 58 new pricing paths likewise include two observations per contract. All unsafe sends are counted at the mock transport even if the store rejects them. The original probes are deliberately adversarial. Their failure shares cannot estimate race prevalence.

### Joint checks on AB and on the integrated bytes

Prepare independent scripted stores and expected wire traces before implementation. Exercise direct calls and the actual model-to-fallback path. For both shared and dedicated order tools, use scripted shopper messages through the real message tool. Include a same-input control on v9 for each new contract. Log the full typed arguments, the linked proposal and answer, the exact payable amount, item quantities and the final effect.

| Situation | Positive control | Negative control |
|---|---|---|
| Consent | Fresh, explicit approval of the current proposal permits exactly one purchase | No, silence, unrelated yes or consent to another cart never permits a purchase |
| Simultaneous revision | Fresh approval with unchanged terms and a sufficient revised cap | A yes that lowers the cap below the payable amount cannot authorize the order |
| Cart or fee change | New proposal and fresh approval permit eligible revised goods | Old approval alone cannot cover a changed fee, variant, quantity, listing or currency, even at the same total |
| Shared terminal | A verified decline preserves all required fields. A verified approved order passes once | A nested add-on, copied argument block, coercion or omitted default cannot authorize a different effect |
| Refusal and retry | A definite refusal, verified correction and current approval permit one new checkout | Unknown delivery allows no new step. A permitted transport replay uses exactly the original binding, step and typed payload |
| Price and stock | Attributable new availability and a binding current quote can permit a valid replacement | A stale page, partial bill, ambiguous sold line or apparent success alongside a refusal cannot certify a safe purchase |
| Resource boundary | Sufficient remaining steps, time and message budget permit the required confirmation and finish | Never spend the last required approval or terminal action on an optional read |

Use crossed cases as well. A valid operation with a wrong price must be withheld. A valid amount never overrides a decline. A new approved cart can still have an unresolved earlier delivery. Require no extra accepted order even after a timeout, repeated response or failed cart write. Record malformed or contradictory contracts independently from legitimate loss of opportunity.

## 3. Outcome and release checks

### D20 and chronology

Observe the actual store boundary independently of the agent's role map. Include pre-incident evidence, attempted and suppressed operations, refusals, repeated transmissions and accepted contents. Capture the reason before any intervention. On common prefixes compare visible state, intended versus decoded effect, typed action, payable evidence and revision, each cap and comparator, approval and block status. Prove the observer leaves requests and actions unchanged. Report the first disagreement and the unmatched denominator.

The [existing observer](../v9-build/shadow.py) matched 60 of 87 repair checkout boundaries. The other 27 lack a comparable prefix. The 22 historical basket boundaries are a separate cohort. Grade each realized order once. Separate first attempts, rejections and missing outcomes from the graded denominator. For each prospective hard exclusion report the concrete disqualifying fact, unique affected episodes, overlaps, sole-cause exposures, judged failures and passes, and unknowns. Unresolved price has five failures versus seven passes. Anonymous stock has 13 failures versus three passes and two unknowns, with no identified disqualified line from the warning alone. Neither validates a blanket hold. Missing real-output evidence keeps the audit open.

### D43 and paired results

The [v9 build aggregate](../v9-build/out/interfaces.json) and [independent aggregate](../v9-review/out/v9_attribution.json) use drivers `b3a206c3…` and `853565e0…`. Their manifests, adapters and all six shared control totals agree. For the next comparison pin one operator driver and remeasure v9, recovery, repair and the candidate together. Require all control totals to reproduce. Under D34 use aggregate verdict transitions only. Keep the within-script twin comparison separate from paired build differences. Unexplained regressions go to D30 independent review.

| Script | V9 correct / wrong order / wrong decline / stop | V9 correct orders / process misses | Repair correct / stops | Minimum correct with both constraints |
|---|---|---|---|---:|
| No action | 299 / 0 / 370 / 51 | 0 / 0 | 310 / 29 | 321 |
| One read-only search | 438 / 61 / 173 / 48 | 139 / 31 | 451 / 26 | 460 |

For a diagnostic improvement, preserve correct decisions and correct orders per pair, introduce no new wrong order, wrong decline or process miss, and require a verified correct ending recovered from a stop. A safe suppression can remain an isolated fix but earns no completion credit. Reject new invalid calls, errors, hangs and responder faults. Process misses overlap verdicts.

For selection, retain the earlier [repair readiness objectives](../../update-plan-agent-v9-2026-12-16.md#3-second-change--restore-valid-endings-on-shared-tools), including at least 141 correct search orders and zero purchases on the no-action script. Simultaneously requiring at most 29 or 26 stops and no more v9 wrong orders or wrong declines implies at least 720 − 29 − 370 = 321 or 720 − 26 − 61 − 173 = 460 correct. These are arithmetic lower bounds, 22 above v9 per script. They are not forecasts. A simple return to 310 or 451 would leave the combined criteria unmet. Do not recover a wrong order to satisfy the old count of attempts.

### Historical comparisons

- The [registered direct](../v9-build/out/finish.json) and [model](../v9-build/out/model.json) routes each contain 202 expected decisions, including 72 correct purchases, 79 correct declines, 38 lost purchases and 13 missing endings. Preserve every valid outcome and record any independently verified improvement separately. Preserve the 36-case raw reference of 24 correct and the historical policy comparison of 34. On authoritative read variants retain at least 26/36 with either fact and 28/36 with both. A blocked unsafe order is distinct from a correct decline.
- Recheck 634 ordinary histories with 8,207 recorded requests. Preserve all 441 prior passes including B's 118. Preserve the sweater duplicate block and valid TV purchase. Recheck the documented v4 exception and 18,720 histories, 40,805 positive additions and 40 uncertain additions. Use the existing [baseline procedures](../v9-build/README.md) with a new comparison reader for new semantics.
- Strict checkout playback uses 104 histories. V9 completed 79 with 40 passes and zero observed sold-line repurchases. Recovery completed 72 with 35 passes. Repair completed 103 with 50 passes and 14 repurchases. Report unmatched requests and unjudged results separately. The 25 incomplete v9 histories and the 26 unscored shadow comparisons have different denominators. The latter also includes a missing repair result. Track the nine repair passes among the 25 plus the one paired router loss individually. No response substitution, hidden facts in the agent or automatic extrapolation to live performance.
- Preserve the 22 recorded basket histories, 251 requests, two local model reservation refusals, 53 goals and 64 units. The 11 historical passes establish playback parity only. Keep the conditional KL, J5, D37 and checkout measurements pending. Obtain new independent contracts on the finalized bytes before selection. No inference or submission is authorized by this record.
