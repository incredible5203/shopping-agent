# v50 review and v51 development evidence

December 19, 2026 in Berlin · [Frozen control](../../freeze-agent-v50-Codex-2026-12-19.md) · [Failure analysis](review-agent-v50-Codex.md) · [Development decision](../../update-plan-agent-v51-Codex-2026-12-19.md) · [Test criteria](protocol-Codex.md)

The [audit](audit-Codex.json) checks the selected development trial against frozen v50. It also checks why the first design and wider alternatives were rejected. V51 has not been installed or submitted. All prices, shop actions and model charges in the new experiments are simulated. The experiments do not estimate a race score. The earlier paid observations and replayed records are identified separately.

## Reading the results

[Source generation](trials-Codex.py) pins the three copies at `08360530b1987221ca0d4d7cb428fb4650429d56`. The [manifest](sources-Codex.json) describes `u50` for frozen v50, `room` for the 1,800-byte reversible layout change, `a` for the conditional price change, `b` for the guarded end decision, and `ab` for their combination. The historical matrix uses `base` for the v35 reference. The selected temporary agent contains 899,761 bytes. The working agent remains v50.

| Evidence | What it establishes |
|---|---|
| [Call and state index](links-Codex.json), [117 paired paths](trace-Codex.json) and [mapping script](paths-Codex.py) | Static references, first state differences and actual checkout outcomes. The 96 older traces in [previous](previous-Codex.json) shift by six source lines when A is present. The audit verifies the recorded values. |
| [Frozen](observed-Codex.json), [price only](price-Codex.json), [combined](trial-Codex.json) and [observer](observe-Codex.py) | Seven public histories per version include actual shop and model calls, the approval context and final receipt. Identical runs without profiling check the observer. |
| [Opening decisions](clauses-Codex.json) | All 864 prior openings agree. Among 3,168 additional variants the price change recovers 80 conditions. It leaves the global scope and unrelated duties alone. |
| [Scheduled approval](duty-Codex.json), [ordinary contact](contact-Codex.json) and [independent repeat](frozen-Codex.json) | The first study moves from 27 to 31 clean histories in 48. The independent public store moves from 18 to 24 clean in 24. Without the scheduled process, the intended question may never reach the buyer. Check the message log before interpreting an answer. The independent 672 baskets remain unchanged. |
| [Additional prices](limits-Codex.json), [guard checks](limits-Codex.py) and [rejected alternatives](adverse-Codex.json) | The 192 fee cases improve from 160 to 180 clean. The 20 control-flow probes change one state after a real veto and intercept the next decision. They test when early refusal is justified. They do not measure subsequent recovery success. |
| [First sources](first-sources-Codex.json), [first answers](first-answers-Codex.json), [revised answers](answers-Codex.json) and [state transitions](revisions-Codex.json) | The first intervention changed four correct refusals. The revised one restores all four while preserving 14 gains. The [answer driver](answers-Codex.py) scores the revised amount independently of the original request. The [revision observer](revisions-Codex.py) traces ten responses for the frozen version and the selected trial. |
| [Combined answers](replies-Codex.json), [public entry](entry-Codex.json), [earlier baskets](focused-Codex.json), [additional controls](contrast-Codex.json), [dispatch](dispatch-Codex.json) and [comparison code](compare-Codex.py) | Keep the prior v50 oracles, including unresolved adverse cases. Compare all subsets and attach receipts to changed rows. A local block alone does not count as a store refusal. |
| [Historical panels](prior-Codex.json), [later panels](fresh-Codex.json), [recheck](rechecked-Codex.json), [preference](preference-Codex.json), [alternative decisions](separate-Codex.json) and [transfer](transfer-Codex.json) | Compare old successes, amendments, product facts and approval controls. The historical evidence covers a prior paid simulation. No outcome is assigned to an unobserved follow-up. |
| [Matrix](matrix-Codex.json), [preservation](preserve-Codex.json), [reserve](reserve-Codex.json), [endpoints](endpoints-Codex.json), [grants](grants-Codex.json), [additional grants](unseen-Codex.json) and [interactions](interaction-Codex.json) | Check action budgets and correct behavior outside the changed path. Counts include 3,531 passes retained in 4,156 cases and 1,318 separate preservation controls. |
| [v29 replay](grid-Codex.json) and [earlier replay](past-Codex.json) | Stop on a changed model request or shop contract. Both arms complete 362 of 370 histories with 252 recorded wins. Five prior model differences and three store differences leave eight unknown outcomes. |
| [Development builder](build-Codex.json), [current and historical checks](gates-Codex.json), [audit script](audit-Codex.py) | Check eligibility for development. The separate release check deliberately fails because unsafe payment and edit paths remain. |

The audit's `before` and `after` arrays list valid orders, forbidden payments, forbidden edits, contacts, store actions, model requests and modeled cost in dollars. `additional_calls_with_price_only` counts histories with an increase in requests or store actions. A diagnostic A can fail the cost test. The changes from A to the combined design must only remove that additional work. Every correct history on the frozen control is protected. The panels share instructions and must be read separately.

## Reproduction

Run from `private/oro` with the repository Python 3.12 environment. The quick audit reconstructs the trial and checks the records. The full command executes the controlled shops, replays existing archives and compares regenerated output to every saved report. It needs the local recordings in `../../local-runs` or an equivalent `ARCHIVES` directory. The optional argument to the shell script is a new empty directory. No API credentials are used.

```bash
python3 -IB forks/fork_2/analysis/v51-plan/audit-Codex.py
bash forks/fork_2/analysis/v51-plan/reproduce-Codex.sh
```

Pass `--working` to the audit only while the working source and distribution still match v50. The `--release` mode exits unsuccessfully with a stated reason. A new comparison inventory, changed builder or different team corpus can alter the build reports. Investigate such changes independently of the per-case comparisons.
