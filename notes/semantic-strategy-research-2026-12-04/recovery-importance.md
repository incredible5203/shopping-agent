# Recovery exposure and the next controller repairs

Research date: December 4, 2026. This is research and a proposed update, not an
implementation change or a new score measurement. Active miners remain the
artifacts committed in `c1976b5`.

## What can be measured

The [roster reconstruction](competition-recovery-evidence.json), produced by
[analyze_competition_recovery.py](analyze_competition_recovery.py), joins the
December 3 archive's 232 race identities to their actual public task rosters.
It cross-checks each roster against the earlier taxonomy; it does not infer a
task's hidden features from a label or winner's source.

| Preserved roster group | Completed races | What it establishes about recovery |
| --- | ---: | --- |
| Explicit TF families, including recovery | 16 | Recovery is a separately exposed task family. |
| Legacy Product/Shop/Voucher | 149 | No direct recovery-frequency measurement from these labels. |
| Composed | 20 | The combined capabilities inside each task are not exposed. |
| World | 42 | World labels do not identify the task's event/change requirements. |

Five other races were cancelled. In the 16 TF races, named recovery occupies
238 of 1,440 race-task slots: **16.53%**. Suite 140 has 13 of 90 slots (14.44%);
each of the other 15 races has 15 of 90 (16.67%). These are roster shares,
not independent sampled tasks or measured proportions of all errors. The
repeated race-task slots and multiple validator results must not be conflated.
It would be wrong to divide 16 by 227 and conclude that only that fraction of
competitions needs recovery: the other labels do not establish its absence.

The historical selected results also demonstrate a capability gap rather than
universal dominance: hioro's suite-140 recovery mean is approximately 0.577;
Destroyer's suite-144/race-10 recovery mean is 1.0. These are different task
sets and selected released versions, with historical partial rewards. They
are neither a head-to-head comparison nor proof of a recovery module's causal
effect. Exact versions, observation counts and sources are in the JSON record.

The current [official scoring contract](https://oroagents.com/docs/oro-bench)
is binary per task and averages tasks across the expected set. Recovery need
not have a separate label to matter: a stale stock, price or requirement can
invalidate an otherwise eligible final order. This does not establish a fixed
extra weight for recovery or its current hidden-task frequency.

## Actual delivered refusal exposure

The [data-only raw scan](raw-feedback-timing-scan.json) covers two selected
released corpora: 180 REIGN Race-42 observations and 180 Child Race-33
observations, 90 task IDs per corpus and two validator observations per task.
The corpora contain 180 distinct task IDs together. They are not a random
sample of all miners or current races, and the original requests are redacted.

| Observable count | REIGN | Child | Total |
| --- | ---: | ---: | ---: |
| Episode results | 180 | 180 | 360 |
| Episodes with a purchase attempt | 135 | 114 | 249 |
| Purchase attempts | 184 | 148 | 332 |
| All ending-tool calls, including decline attempts | 233 | 206 | 439 |
| Calls with a literal `observation.refusal` | 53 | 39 | 92 |
| Purchase attempts with that refusal field | 49 | 37 | 86 |

Each of these 92 literal refusals occurs in a different episode result:
**92/360 = 25.56% of the downloaded observations**, and 86/332 = 25.90% of
purchase calls. The denominator and selection matter. These are not 92
transport failures, 92 failed episodes, or 92 tasks that all require the same
repair. Some refusals follow a decline; some agents recover and finish; some
episodes never reach an ending action. Later copies under renamed wrapper
keys are not counted as new literal refusal events.

Literal wording flags identify price changes in 63 episodes, stockout in 19,
budget-revision language in 15 Child episodes and requirement-withdrawal
language in 10 REIGN episodes. Categories overlap and are wording-based,
not labels from a sealed state-transition trace. A report of one failure
category per episode cannot measure all encountered events, and successful
recovery does not appear as a failure category. In particular, zero
`changes_missed` labels would not prove no changes occurred.

The useful decision is that recovery deserves a common protected execution
path in all three families. The evidence does **not** justify turning every
request into a presumed recovery task, adding an unconditional stockout story,
or creating a fourth family solely from these counts.

## The actual result shape exposes a missing repair boundary

REIGN episode `28149fcc-e67b-427d-8ba2-6786fcf36959`, call 45, returns a nested
`observation.success_flag:true` **together with** a refusal list carrying price
change and heel-height reconsideration language. Child's corresponding
endpoints use other success-marker names. Exact pointers and caveats are in
[requirement-timing.md](requirement-timing.md). The released projection does
not preserve the actual transport `finished` flag or initial tool schemas.

Consequently, a low-level success marker is not an accepted order; absence of
`error` is not proof of acceptance. Conversely, an arbitrary seller string
cannot become shopper authority just because it mentions changing a request.
The world's supplied result contract and the actual observation route must
establish that meaning. Unsupported source identity needs confirmation through
an actual shopper tool, rather than silently updating constraints.

The [current-source probe](probe_nonterminal_refusal.py) isolates this boundary
using declared synthetic tools and scripted inference. It substitutes the
observed wrapper shape with stockout wording, explicitly returns
`finished:false`, and compares it with the existing delivered-error control.
It does not replay the real sealed task or prove natural-language accuracy.

| Current source | Delivered `error` control | Nonterminal refusal wrapper |
| --- | --- | --- |
| Single precision | Replaces with B; finishes in 18 steps | Nine rejected order attempts; begins replacement late; no finish by 28 steps. |
| Multi optimizer | Replaces with B; finishes in 27 steps | Returns after the first rejection, at 13 steps. |
| Mixed adaptive | Replaces with B; finishes in 14 steps | Finishes with B in 15 steps, after two rejected attempts. |

Full actions and source hashes are in
[nonterminal-refusal-probe.json](nonterminal-refusal-probe.json). Mixed's
scripted compiler already knows the changed stock, so its positive case proves
the controller can continue in that represented scenario; it does not prove
the live planner recognizes every refusal or applies genuine withdrawals.
All three still benefit from explicit event/result normalization and a bound
on repeating a known rejected proposal.

## Proposed result and authority model

Keep three independent questions in each implementation's own code:

1. **Transport:** was this exact bound envelope delivered, rejected before
   dispatch, or ambiguous? Ambiguity retains the same envelope and existing
   retry bound; it never creates a new purchase attempt on assumed failure.
2. **Business outcome:** was the action accepted, definitively refused with no
   order placed, or unresolved? Map actual response paths from the supplied
   tool contract. `finished` governs episode termination independently.
3. **New evidence:** which exact offer changed, which scoped shopper statement
   was actually delivered, and what authority establishes its source? Preserve
   the raw wrapper, path, call, observation step and exact quote.

A compound refusal may contain both store evidence and a shopper revision.
Parse those separately. A price change does not withdraw a color requirement;
a withdrawal does not prove stock or currency. Deduplicate repeated notices by
their semantic event identity and actual source lineage, not mere presence of
a new wrapper. Reconcile the current request and affected facts before another
ending action. A terminal response cannot be undone by this process.

Rejected proposals should be keyed to action plus relevant request/offer/cart
revisions. Prevent repetition in the same context. A genuinely new, verified
shopper revision may make identical action arguments appropriate later, but
only after current costs, stock and required consent have been re-established.
This must not weaken idempotency for uncertain transport or ambiguous effects.

Single's `finish`/`send`/`failed_action`, multi's `run`/`call`/`revise`, and
mixed's `run_episode`/`LivePlan.observe`/`revision_allowed` are separate repair
points. Do not copy one engine into another to obtain the same behavior.

## Evaluation and resource priorities

First establish paired controls for nonterminal refusal, mixed-origin compound
observations, genuine withdrawal versus bare refusal, and known rejection
versus ambiguous dispatch. Then check removal, alternative eligibility,
current total, revised hard conditions, reapproval and exact SKU quantity.
Include unchanged arguments after a genuine revision and no-change refusal
loops. Preserve safe unfinished behavior when a required capability is absent.

Recovery reserve must reflect the actual remaining sequence: reconciliation,
removal, necessary alternative inspection, insertion, quote, consent, refresh
and ending. A generic three-step reserve is not evidence that all eight can
fit. Already verified alternatives can reduce acquisition cost; optional
profiling/questions must not consume this reserve. Do not always add expensive
extra model calls or refresh every unaffected offer.

Future benefit must be measured by matched tasks/seeds and module ablations:
whole-request coverage only; plus query adaptation; plus evidence-based
question routing; plus structured recovery. Record final correctness,
unnecessary declines, repeated rejected mutations, steps, actual usage and
unknown billing separately. Small fixture success is not a race-score gain.

Reproduce the roster analysis with:

```bash
python3 notes/semantic-strategy-research-2026-12-04/analyze_competition_recovery.py --check
```

Run the narrow current-controller probe with the existing offline test
dependencies, without any real inference:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 notes/semantic-strategy-research-2026-12-04/probe_nonterminal_refusal.py --check
```
