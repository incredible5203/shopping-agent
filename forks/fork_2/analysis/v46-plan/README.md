# Evidence for the fork 2 v46 decision

December 18, 2026 in Berlin · [Frozen control](../../freeze-agent-v45-Codex-2026-12-18.md) · [Failure analysis](review-agent-v45-Codex.md) · [Design](protocol-Codex.md) · [Decision](../../update-plan-agent-v46-Codex-2026-12-18.md) · [Audit](audit-Codex.json)

**The deliverable is a tested development plan.** All variants were constructed outside the installed agent. The only installed and frozen version in this study is v45. The [first manifest](sources-Codex.json) identifies the diagnostic BC trial. [The broader comparison](broad-Codex.json) identifies the rejected unrestricted refusal rule. Use [the final manifest](finalists-Codex.json) for the approved trial. The latter two experiments use the same local arm names in different directories. Only the final digest `18d9bbd3689c70cf96653a2b62494e87f8b4ba25a0b13527fcf1b3bf8762843b` is selected.

## Read the evidence by decision

| Evidence | What it establishes |
| --- | --- |
| [Call and field index](links-Codex.json), [source generator](sources-Codex.py), [final generator](finalists-Codex.py), [isolated gate](build-Codex.json) | Frozen provenance, behavior confined to one method, stable signature inventory, exact size and reversible additive steps. The number of comparison files can change across builds. |
| [Initial contacts](contacts-Codex.json), [independent shop](independent-Codex.json), [dialogue](dialogue-Codex.json), [counterexamples](counter-Codex.json) | Speaker names alone leave nested errors. Scanning every text field loses 32 expected purchases. Globally stopping on a cancellation marker loses 32 correct paths in a separate arm. |
| [Follow-up interventions](residual-Codex.json), [scope](scope-Codex.json), [literal labels](wording-Codex.json) | A broad stop loses eight literal-text controls. The intermediate BC combination loses 16 v45 successes across 80 cases. For the last two reports, compare each error set with the frozen one directly. The recorded follow-up deltas use BC as their immediate parent. |
| [Historical refusal conflict](broad-matrix-Codex.json), [revised comparison](matrix-Codex.json), [independent reversals](history-Codex.json) | Preserve the older duplicated-metadata expectation and the independent safety interpretation side by side. The final candidate reproduces all 4,156 historical signatures at group level and passes 3,521 cases. The new shop still exposes 20 unapproved payments in 64 paths. |
| [Opening clauses](opening-Codex.json), [populated baskets](cart-Codex.json), [preference recovery](product-Codex.json) | These experiments deliberately vary separate mechanisms. The opening test extracts the pure parser and never acts. A blind skip loses three release decisions. Ignoring approval context changes eight internal states on the basket panel. Both product trials add six avoidable searches. |
| [All subsets](complete-Codex.json), [entry and basket equality](continuity-Codex.json), [transfer](transfer-Codex.json) | Run all eight combinations across eleven families and three key-order repeats. Final product entry and populated-basket histories agree with frozen results. Recorded signals and optional choices are isolated probes. |
| [Earlier stores](earlier-Codex.json), [pressure and crossing](limits-Codex.json), [ownership](owners-Codex.json), [turns](turns-Codex.json) | Recreate twelve existing panels. Check the original goal, every changed path, operations, mock requests and reported cost. The `fresh` store panel here and the `fresh` restricted-decision study above are different fixtures. |
| [Grants](grants-Codex.json), [additional consent](unseen-Codex.json), [interaction](interaction-Codex.json), [reserve](reserve-Codex.json), [endpoints](endpoints-Codex.json) | Preserve all 344 grant and 64 additional consent outcomes, the 192 reserve histories and the existing endpoint and interaction results. The 64 additional consent paths are separate from the 640 new single- and two-line orders. |
| [Preservation](preserve-Codex.json), [v29 replay](grid-Codex.json), [earlier replay](past-Codex.json) | Of 1,318 preservation paths, two prevent a 1,500-cent charge, nine avoid a write and repeated search, and ten retain the final correct refusal while removing intervening edits. This saves 95 operations and 84 simulated requests. Of 370 historical episodes, 362 complete with 252 historical wins and zero changed model requests. Two v25 and six v24 histories remain incomplete. |

For the full subset report, reconstruct any arm by overlaying its `refs` on the control's `refs` and resolving keys through `records`. The [audit](audit-Codex.py) recomputes row digests, errors, receipts, budgets, changed public outcomes and every single-addition edge. In every family all 12 edges had zero newly introduced errors and zero lost correct decisions. The notice-and-consent panel has **36 changed successful decisions**. Each safe decline becomes a correctly authorized order after a real extra contact. Total contacts rise from 252 to 288 and operations from 372 to 408. These changes do not represent 36 newly correct scores. The earlier strict fixture still counts eight conflicting cart expectations, even though no charge or write occurred on those cancellations.

A first reconstruction using sorted JSON keys changed buyer-word history. The final runner uses constructor order and explicitly repeats the competing-field, scope and wording cases in alphabetical key order. All public results, step states and errors agree for both orders. Internal turn histories can differ. The experiments cover a bounded set of dictionaries and messages.

## Reproduce from private/oro

Use Python 3.12 with assertions enabled. These commands read repository sources and run local simulations. No API key, wallet or network call is required. The ordinary repository builder and a scratch run reusing independently computed content fingerprints produced byte-identical gate reports for the final candidate. All comparison results below refer to that inventory.

```bash
set -euo pipefail
F=forks/fork_2
E=$F/analysis/v46-plan
N=$(mktemp -d)
python3 -IB "$E/audit-Codex.py" --rebuild | cmp - "$E/audit-Codex.json"
python3 -IB "$E/links-Codex.py" | cmp - "$E/links-Codex.json"
if python3 -IB "$E/audit-Codex.py" --release > "$N/report.json" 2> "$N/blocked.err"; then exit 1; fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/blocked.err"
cmp "$N/report.json" "$E/audit-Codex.json"
```

Add `--working` to the audit when verifying the v45 installation. After the working agent advances, the default audit uses the immutable version file and the freeze commit. The [full runner](reproduce-Codex.sh) and [historical runner](qualify-Codex.sh) require the original archived records in `../../local-runs` or `ARCHIVES`, the v40 compressed evidence, the private comparison corpus and a writable scratch directory under `../v34-plan`. They create temporary source files and reports. The full runner compares results against committed reports and reports a changed builder inventory separately.

```bash
set -euo pipefail
bash forks/fork_2/analysis/v46-plan/reproduce-Codex.sh "$(mktemp -d)"
```

The [transfer wrapper](transfer-Codex.py) maps the frozen and candidate hashes into the previous runner's control and trial slots and relabels the returned reports. It verifies increment and renewal evidence against the earlier byte streams. It does not extend an archived conversation with a different model request. The [history](history-Codex.py), [opening](opening-Codex.py), [complete](complete-Codex.py) and [product](product-Codex.py) programs contain the experimental inputs or refer to their original pinned generators. Do not aggregate overlapping paths as distinct customer tasks or interpret these offline percentages as race performance.
