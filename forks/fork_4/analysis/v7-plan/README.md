# fork_4 v7 planning evidence

[Decision, exact change sequence and rollback](../../update-plan-agent-v7-2026-12-17.md) · [Verification result](verified.json) · [v6 build](../v6-build/README.md)

**Select only TAKLBNR for a future implementation.** This is a disposable trial on the private v6 source. V6 remains the working version and v5 remains frozen. The trial gains ten previously withheld purchases in the earlier tests and no previously valid purchase or refusal was lost there. The strict input contract excludes all [74 historical assignments](ranking/reach.json). No inference provider was contacted.

## Reading the result

| Observation set | v6 | Selected trial | Interpretation |
|---|---:|---:|---|
| [523 controls](panels.json) | 494/511 graded | 504/511 graded | Same 12 ungraded rows, 201 → 211 permitted purchases where permission is graded separately. Zero prohibited purchases in this specific panel. |
| [Independent primary](independent/comparison.json) | 1,176/1,311 | 1,239/1,311 | 63 new supported purchases, 12 older payments retained, 1,164 required withholdings and 267 ungraded episodes preserved. |
| [Independent transfer](independent/README.md) | 198/230 | 212/230 | 14 new supported purchases. All 80 ungraded outcomes preserved. A separate 144 intermediate states remained unchanged. |
| [Three and eight steps](independent/lifetime.json) | 2,016 simulated calls | 2,410 simulated calls | 112 newly exposed attempts, 14 purchases, 98 subsequent exits, zero repeat transmissions. No terminal credit inferred from an exit. |
| [Four steps](independent/reserve.json) | 1,008 simulated calls | 1,010 simulated calls | Same 14 purchases and 98 subsequent exits at the first eligible step limit. |
| [Exhausted or disabled inference](limits.json) | 168 requests each | 168 requests each | No new inference after the answer. One contact per episode. |
| [Original v2 receipts](prefixes.json) | 65 exact, nine stopped | 65 exact, nine stopped | All prior v6 replay boundaries and 44 credits preserved. This selected subset supplies no evidence of improvement. |

These observations deliberately repeat products, replies, budgets and control states. Do not add gains across panels. The extra rejection work was measured against v6's earlier incorrect refusal and separately against the existing single-use approval behavior. On the same authorized attempts, the latter performed the same work. The [uncertain-status review](independent/settlement.json) distinguishes one attempt, refusal and actual settlement.

## Where the change acts

[The decision traces](decisions.json) use a fixed single-unit store and vary the answer and step limit. For a strict ceiling above the total, the inherited reply amount check fails before it can interpret the inequality. For an inclusive equal ceiling, a named item only, a matching price with no substitutions, and an explicitly waived receipt, the amount check succeeds but the old grant reader still returns false. Ordinary affirmative and exact-price answers pass through the original route. Revocations are handled before the grant reader. Every new checkout carries the same item, quantity, observed price, contact and order key. The trace measures the single-use marker before and after the transmitted call.

[Static references](dependencies.json) use line numbers in the generated candidate. They trace explicit class calls and direct field reads, writes and selected mutations. Dynamic dispatch, aliases and values inside containers require the runtime controls too. The [syntax comparison](structure.json) finds just two changed methods, `Runtime.act` and `CartGate.message_evidence`, plus three new ones, `direct_result`, `simple_view` and `limited`. The original grant reader, order key, receipt reconciliation and terminal guards remain intact. [Local originality](originality.json) checked 94 comparisons with 80 distinct hashes and found no unexplained matches. All 1,353 functions have a static path. The full committed-source builder remains an implementation gate.

[The 37 variants](matrix.json) separate the two spacing tiers S and T, the authority checks A, the cart and reply checks K, the spare step L, and the four answer families. B handles a numeric ceiling, N the restricted single-item order, R an unnecessary receipt, and G an excluded wrapping service. G remains diagnostic. Each of the 15 nonempty family combinations runs with and without L under the complete A and K checks. The baseline, two layout controls and four early candidates make up the remaining seven. Failed authority and side-effect tests are retained in the [independent review](independent/README.md).

[Combined tests](interactions.json) pair TAKLBNR with the strongest deferred choice proposal Q. In isolation and together the two proposals retained their own changes, including Q's adverse action changes. All four variants retained the v6 receipt, shared-selector, re-entry, approval, ordered-step, combined-duty and replacement records. The oversized pair was executed solely for diagnosis. [Choice](choice/README.md) and [ranking](ranking/README.md) document why wider recovery is deferred.

## Reproduction

Run from the private repository root on CPython 3.12 with assertions enabled. [Verification](verify.py) reconstructs the trial and checks saved evidence, including protected-panel aggregates. The historical commands additionally require the original local recording directory. The private definitions and raw results of the independent approval review stay outside the repository. Those controls require the independent reviewer to replay them.

```sh
p=forks/fork_4/analysis/v7-plan
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$p/verify.py" | cmp - "$p/verified.json"
python3 -IB "$p/structure.py" | cmp - "$p/structure.json"
python3 -IB "$p/structure.py" --index | cmp - "$p/dependencies.json"
python3 -IB "$p/matrix.py" | cmp - "$p/matrix.json"
python3 -IB "$p/decisions.py" | cmp - "$p/decisions.json"
python3 -IB "$p/panels.py" | cmp - "$p/panels.json"
python3 -IB "$p/interactions.py" | cmp - "$p/interactions.json"
python3 -IB "$p/limits.py"
python3 -IB "$p/choice/report.py" --verify
python3 -IB "$p/ranking/controls.py" | cmp - "$p/ranking/controls.json"
python3 -IB "$p/ranking/reach.py" "$paid" | cmp - "$p/ranking/reach.json"
python3 -IB "$p/ranking/probe.py" "$paid" | cmp - "$p/ranking/replay.json"
python3 -IB "$p/prefixes.py" TAKLBNR "$paid" | cmp - "$p/prefixes.json"
python3 -IB "$p/trials.py" TAKLBNR
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v7-plan/TAKLBNR.py --workers 3 --cache /tmp/oro-f4-v1/v6-peer
```

The timing sample is machine-dependent. The static peer list changes as other lines advance. Compare their actual outputs with the recorded gates. Do not overwrite any working, archived or frozen agent with a trial. All inspected examples are development evidence. Use fresh independent contracts and real source and distribution files during implementation.
