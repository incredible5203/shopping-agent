# Development priorities from the winner research

Our mandatory starting point is a small, evidence-based store profile. The
[private implementation](../../agent.py) and [design note](../../notes/store-strategy.md)
make that requirement concrete; [AGENTS.md](../../AGENTS.md) preserves it for
future changes. The profile must guide actual queries, inspections, questions
and comparisons rather than merely produce a label in a log.

The December 3 [REIGN audit](2026-12-03-REIGN.md) explains why this matters. Its
early rows influence field roles, item/category ownership, questions, reference
lookups and cheaper-candidate search. Incorrect assumptions can spread between
those subsystems. A single shared profile with unknown/mixed states, category
scope and revisable evidence is easier to reason about than separate helpers
making incompatible guesses.

The measured historical outcomes also constrain priorities. Of 106 failures in
the 180 released REIGN observations, 44 are process failures, 44 unmet requests,
17 nonoptimal choices and one missed need. A domain classifier alone cannot fix
all of these. These are coarse historical feedback labels; they do not prove a
particular code path caused a failure or predict the gains from our design.

| Priority | Source evidence | Development response |
|---|---|---|
| Store understanding | REIGN can choose common metadata as a category and retain failed shape guesses. | Inspect a few real products, separate category/domain from currency/vendor/stock, retain uncertainty and revise after contradictory observations. |
| Procedure and hard requirements | REIGN's largest observed failure groups are process compliance and unmet requests; one trace buys a round item after an explicit oval preference. | Keep an item-specific requirement and procedure ledger. Parse shopper replies as evidence, preserve property paths, and revalidate the final cart against the current ledger. |
| Search behavior | REIGN learns ANY/ALL behavior but active prompt paths can still prescribe the opposite query change. | Use one observed search profile for every planner. Compare compatible queries, retain count/pagination uncertainty and avoid proving completeness from a few rows. |
| Final checks | REIGN's model review accepts missing verdicts and its cache omits quantities. Historical cartwright bypasses its normal recheck on fallback. | Share one final validation gate across normal, timeout and repair paths. Key any cache by quantity, requirements and evidence revisions; unknown is not a pass. |
| Optimality | REIGN's fractional price-floor search can miss cheaper fractional prices; its released traces contain 17 nonoptimal outcomes. | Preserve decimal amounts and units, distinguish price freshness from optimality, and record which candidate/search space has actually been covered. |
| Recovery | Historical giyu's out-of-stock guard applies only once; cartwright clears its initial budget before fallback. | Keep hard constraints throughout recovery, invalidate stale evidence, and require explicit positive stock/approval evidence every time it is needed. |
| Legacy basket reasoning | Early first/sharp paths omit voucher arithmetic; independent product searches can replace a failed same-shop join. | Treat Product, Shop and Voucher as different historical reasoning tasks. Do not copy their interfaces into current schema-driven worlds. |

Exact source lines and conditional counterexamples are in the REIGN audit,
[historical case studies](historical-case-studies.md), and each version's
`manual-findings.json` and generated `analysis.md`. The
[winner index](../WINNERS.md) covers every archived version. Automated triage
findings identify additional review surfaces; they are explicitly distinguished
from manual control-flow findings.

For subsequent development, use focused offline counterexamples before paid
practice runs: misleading metadata, sparse/heterogeneous samples, unknown field
names, rare compatibility requirements, contradictory search observations,
required actions before reading products, quantity-only changes, late shopper
revisions, lost model replies, and a nearly exhausted finishing budget. The
current private tests exercise profiling and protocol behavior; they do not
implement or verify every future ledger/optimality improvement in this table.

Evaluate later strategy changes against the same permitted practice worlds and
settings. Compare profiling enabled/disabled, sample budgets, question plans and
search adaptation, while reporting completion, failure categories, time, steps
and inference spend. Do not turn the redacted race feedback into guessed hidden
requests or claim a race improvement from offline regression results.
