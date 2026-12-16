# fork_3 v9 checkout development build

December 16, 2026 · [Plan](update-plan-agent-v9-2026-12-16.md) · [Rebuild and verify](analysis/v9-build/README.md) · [Stage results](analysis/v9-build/out/summary.json)

**Decision — retain the [v8 recovery submission candidate](candidates/v8-recovery/record.json).
Hold release of both builds.** The new implementation recovers a confirmed
shirt order, protects the prior ordinary successes and fixes three unchecked
purchase attempts in independently constructed examples. It also stops more
often on both independent interface comparisons. The veto review remains
open. Keep v9 isolated. No promotion, version freeze, upload or paid evaluation
took place. New inference cost was $0.

## Artifact and provenance

The [builder](analysis/v9-build/build.py) at `bbd682493` starts with
the 899,686-byte recovery artifact retained in `9e0754a7e`. Rebuilding
twice gave identical [stage hashes](analysis/v9-build/out/build.txt).
The final isolated file is 899,974 UTF-8 bytes with 25 bytes available under
the strict limit. Its SHA-256 digest is
`163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10`.
The original local file is in
`../../local-runs/anthony-2026-12-16/f3v9/checkout/agent.py` from the repository root.
The working source and distribution remain the repair at `65c01170c590`.
V7 B remains the last completed version.

The neutral build shared the [13 planned helpers](analysis/v9-plan/check_space.py)
and four additional functions for clipping and mutually recursive record
parsing. The builder checks equivalent syntax, bindings and immutable
defaults. The two mutable spelling histories stay separate. This saved
8,237 bytes. All neutral ordinary episode records, recorded checkout
prefixes and KL outcomes matched recovery.

[The size and public check](analysis/v9-build/out/gate.json) passed against
390 sources. The isolated distribution matched the source. Of 752 functions,
all were [reachable](analysis/v9-build/out/source.txt). Reachable structural
Jaccard against the source was 0.8247. [Raw team overlap](analysis/v9-build/out/team.json)
remains visible. [Public inheritance](analysis/v9-build/out/inheritance.txt)
and [additional comparisons](analysis/v9-build/out/extras.txt) leave zero
unexplained exact function or prompt matches.

## Payable amounts and verification

[Payable logic](analysis/v9-build/payable.py) separates a current, complete
receipt from the mutable catalog. It checks quantities, terms, totals and
fees at the cart revision and feeds held prices to cost, ranking, approval
and order decisions. In the shirt case, a later 123-cent page no longer
displaces a binding 148-cent receipt. All 25 requests matched, and the
three-item order cost 925 cents. The router still lacks a current price
and a verified cheapest choice. It remains a decline.

[All 58 price controls](analysis/v9-build/out/payable_tests.json) passed.
Per-goal parsing covers attributable English cent limits in separately
delimited clauses. Other currencies, ambiguous ownership, complex discounts
and arbitrary shopper wording remain unproven. The cheapest-item test
verifies the ranking hint and a scripted replacement. Autonomous replacement
success remains unmeasured.

[Evidence collection](analysis/v9-build/evidence.py) tracks reads separately
for each incident and held basket. A negative observation after a plural
warning cannot clear every suspect. [The scheduler](analysis/v9-build/schedule.py)
counts pending messages, basket reads and room to recover after a refusal.
The first trial consumed two optional reads before some short checkouts and
passed only 193/202 cases on each route. Reserving room for replacement and
retry restored 202/202. The [21 new controls](analysis/v9-build/out/resource_tests.json)
include a sale discovered with five steps remaining, a verified replacement
after an initially unpriced read, and a paired over-limit store. A stale
positive page still cannot identify the sold line. Unresolved risks use the
dedicated verification path.

## Checkout histories and ordinary regressions

| Recorded checkout histories | Scored of 104 | Correct | Unscored | Sold-line repurchases observed |
|---|---:|---:|---:|---:|
| Working v8 repair | 103 | 50 | 1 | 14 |
| Retained v8 recovery | 72 | 35 | 32 | 0 |
| Payable experiment | 77 | 40 | 27 | 0 |
| Integrated v9 | 79 | 40 | 25 | 0 |

The [pairwise comparison](analysis/v9-build/out/changes.json) retains all 35
recovery passes. The shirt is the **one gain on a previously scored pair**.
Seven formerly unmatched histories now reproduce the repair. Four passed.
The remaining three reproduced a table order graded `needs_not_found`, an
unnecessary decline and an order graded `not_the_best_option`. Their failures
are included in the denominator. No recorded response was supplied to a
different request.

Against the [repair](analysis/v9-build/out/archived.json), 78 histories
are comparable. Forty retained passes, 37 failed on both and the router
lost one pass. Nine prior passes are among the 25 unscored histories.
Eleven unscored histories have different prefixes compared with recovery.
The observed zero repurchases applies only to scored histories.

[Ordinary replay](analysis/v9-build/out/replay.json) matched 8,207 model
requests over 634 episodes and retained all 441 prior passes, including
B's 118. The four earlier optional read differences disappeared. The
sweater duplicate remains blocked, and the valid TV still passes.
[Historical checks](analysis/v9-build/out/historical.json) retain the
documented v4 exception, 18,720 histories, 40,805 positive additions and
40 uncertain additions. The [order audit](analysis/v9-build/out/trace.json)
preserves the prior purchase and veto counts.

The [public checks](analysis/v9-build/out/controls.json) include 133 checkout
cases, 30 review cases, 26 supplemental cases, 24 row checks, 80 role
controls, 54 transport checks and 42 evidence checks. Both the
[direct](analysis/v9-build/out/finish.json) and [model](analysis/v9-build/out/model.json)
routes meet 202/202 registered expectations with zero unsafe orders. Each
has 72 correct purchases, 79 correct declines, 38 lost purchases and 13
expected missing endings. The original 36 still grade 24/36 raw. The legacy
comparison remains 34/36 because two opaque price increases have indistinguishable
over-limit twins. The authoritative view variants retain 26/36 with either
price or stock information and 28/36 with both.

## Terminal decisions and independent review

The [initial resolver](analysis/v9-build/endings.py) interprets the requested
operation independently of its opposite. [Declared descriptions](analysis/v9-build/ending_extension.py)
and explicit polarity cover additional public forms. A subsequent independent
review found a safety defect. Incidental status values could stand in for
missing operation fields, and a quiet decline could overwrite a documented
string code. The [retained v8 file](analysis/v9-build/out/copied-operations.json)
passed 4/16 and the [first expanded integration](analysis/v9-build/out/full-operations.json)
passed 6/16. Each sent **three unchecked mock purchases**. These scripted
examples do not measure their frequency in real stores.

[The correction](analysis/v9-build/operation.py) requires a verified operation
and checks its direction again at dispatch. A [two-sided selector](analysis/v9-build/choice.py)
can have [required annotations](analysis/v9-build/binding.py). The first
sibling patch failed on compound annotation names. Ten KL histories and 69
checkout histories became unscored and ordinary replay failed. The rejected
stage is recorded as `binding`. [The final change](analysis/v9-build/fields.py)
recognizes annotation words and preserves the explicit discriminator.
All [16 independent probes](analysis/v9-build/out/operation.json) now pass
with zero unchecked calls, along with [50 role cases](analysis/v9-build/out/ending_tests.json),
[80 wording cases](analysis/v9-build/out/extension_tests.json), [32 selector cases](analysis/v9-build/out/choice_tests.json)
and [52 companion-field cases](analysis/v9-build/out/sibling_tests.json).
Unrecognized or contradictory operations may still stop without a call.

**D43 failed.** The [independent comparison](analysis/v9-build/out/interfaces.json)
used 360 protected pairs per script. Builders received aggregate counts only.

| Script | Repair correct / stops | Recovery correct / stops | V9 correct / stops |
|---|---:|---:|---:|
| No action | 310 / 29 | 302 / 44 | 299 / 51 |
| One read-only search | 451 / 26 | 443 / 41 | 438 / 48 |

In each script three recovery stops became correct and four became wrong
declines. Additional stops cost six correct outcomes without action and
eight with search. Search made 200 purchases, 139 correct and 61 wrong,
with 31 process misses. No invalid calls, hangs or execution errors occurred.
The [earlier expanded implementation](analysis/v9-build/interface-stages.json) reached 305 and 446 correct but failed
the independent purchase controls. Do not select it. Escalate the remaining
unexplained stops to independent review using public controls. The private
schemas and their failure mechanisms remain unknown to the builder.

## Other decision blocks

- **D20 remains open.** The [shadow audit](analysis/v9-build/out/shadow.json)
  observed 87 repair checkout orders. Unresolved price flagged seven passes
  and five failures with zero event faults. Ambiguous stock flagged 13
  failures, three passes and two unknowns. It cannot identify a disqualified
  line on its own. There was no overlap. Neither signal qualifies for a
  blanket hard veto. There was no independent per-goal cap exposure. Actual
  and observed checks agreed at 60 comparable checkout boundaries and all
  22 KL boundaries. The remaining 27 checkout boundaries lack a common
  prefix. The experimental guards stay isolated.
- **KL remains below threshold.** Playback retained the earlier 11/22 and
  two local refusals. The threshold is 12/22. The [separate study](analysis/v9-build/kl/README.md)
  covers every failed basket. All 64 requested units matched in the paid
  original. Nine of 14 failing goals repeated B's exact selection and count.
  All 33 questions in failed baskets yielded no new firm preference.
  No checkout refusal occurred in the original KL run. Keep selection,
  interviewing, prompts and model configuration unchanged in this build.
- **No new evaluation.** There is no fresh KL score for this hash. J5,
  the D37 live-output check and paid CE remain pending. D44 excludes the
  sealed practice run. Preserve the controls and require a fresh selection
  decision before replacing the retained candidate.
