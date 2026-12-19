# v31 independent verification · December 19, 2026

[Plan](../../update-plan-agent-v31-2026-12-18.md) · [Initial edits](../v31-plan/trials.json) · [Correction U](refresh.json) · [Reproduction](replay.md) · [Audit](out/verified.json)

## Decision

Freeze locally and hold release. The source at `793f8358f958bdcf0a057f9ea1780100add5a833` and distribution are 897,107 bytes, SHA-256 `11b77db9175d2662b6b2b4f0fd3797d1759094cd284ad70fea11de6a36d672d5`. The strict byte limit leaves 2,892 usable bytes. The [builder](out/gate.json) passed 440 comparisons. The largest structural and prompt Jaccards in the unpublished comparison were 0.410736 and 0.759230. The [source](out/static-source.json) and [distribution](out/static-distribution.json) comparisons found 1,378 of 1,378 methods statically reachable, no new collisions and no unexplained matches in 130 comparisons. Neither check establishes live performance.

The base is [v30](../../agent_v30.json) at `417c8c6b8c93c67ea3082a5be2115e01eccbab3c`. The planned ILFJG candidate at `683d12223190033918204d924caf3703b25c65c9` passed its [preliminary static gate](out/rejected-gate.json). Independent behavior checks **rejected** its bytes. Only the corrected build is eligible for the version record. No paid calls, submissions or wallet changes.

## Correction before freeze

A shopper supplied a precise shade, then a later message had a null answer. J retained the preference as a veto. `field_answer` cleared `named_terms`, so `field_details` returned before updating `named_rows` on a new direct detail for the same SKU. `basket_ok` consulted the old row and skipped G for a known SKU. This both blocked a real correction and allowed a newly incompatible product. [The ablation](out/isolation-catalog.json) isolates J from the catalog fallback, holds and approval logic.

| 32 same-SKU checks | Supported orders | Wrong orders | Unverified orders |
| --- | ---: | ---: | ---: |
| v30 or G alone | 6 | 20 | 6 |
| J, JG or [initial ILFJG](out/rejected-catalog.json) | 4 | 6 | 6 |
| [ILFJG with U](out/fresh-catalog.json) | 6 | 0 | 6 |

The losses are `0/0/3/restored/red` and `0/1/3/restored/red`, with a single read and a grouped prefix. U lets the existing field parser use a retained known preference on one fresh direct detail. It checks request identity, a previously known row, category, exact response envelope, explicit false replay flag, successive logical step and one transport attempt. It keeps existing handling of ordinary active terms. A partial category, ambiguous value, malformed reply or replay cannot turn a previous conflict into a match through this branch. Negative evidence still cannot authorize a checkout. A separate [48-row store](out/fresh-detail.json) used napkin rings with a tight final step and changed response sources. All four fresh corrections succeeded. The other 44 wrong purchases on v30 were stopped. This store was added after the correction. The first 32 checks became development cases.

## Independent stores on both files

The two physical readers agree on each full row. Rows include observed actions, arguments, state and budget counts. Some drivers stop at the action boundary. Suppressing an order there earns no credit for a decline. The initial candidate was also measured on [requests](out/rejected-request.json), [notices](out/rejected-notices.json) and [offers](out/rejected-offers.json). U preserves those three complete row sets.

| Family | Rows | Wrong v30 → v31 | Supported v30 → v31 | Other observations |
| --- | ---: | ---: | ---: | --- |
| [Renewed approval](out/fresh-request.json) | 96 | 40 → 0 | 8 → 8 | Start 0 or 6, single or grouped, last contact and 0/1/3 spare actions. Eight outcomes remain unverified. |
| [Same SKU](out/fresh-catalog.json) | 32 | 20 → 0 | 6 → 6 | Includes changed, omitted, blank and duplicate facts. Six outcomes remain unverified. |
| [Direct revalidation](out/fresh-detail.json) | 48 | 44 → 0 | 4 → 4 | Replay, missing marker, changed ID, ambiguous source, error and category controls. |
| [Final duties](out/fresh-notices.json) | 126 | 54 → 34 | 27 → 27 | 117 completions on both sides. Seven stale first grants without an ending duty and 27 adverse orders with one remain. |
| [Material offers](out/fresh-offers.json) | 288 | 36 → 18 | 84 → 84 | All 288 finish. The remaining flags concern Nylon and Lycra. |

The [row audit](out/verified.json) preserves the keys and increments. None of the 590 inputs gains a new adverse action, loses a supported outcome or adds a shopper message. With permission still due after an invalid reply there are 32 additional gate proposals in 96 request cases. Stopping a purchase in the 126 duty cases costs 86 additional scripted requests across 20 cases, three, four or six per affected row. The additional steps are recovery and finalization attempts after losing the order path. These rows need separate cost monitoring. There are 20 fewer calls in the catalog store and 44 fewer in the direct store. The prior [cost exercise](../v31-plan/out/chosen-audit-cost.json) also retains a local scripted increase from 258 to 294 requests. No inference charges were incurred.

## Retained controls

* [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 147 jobs. The 91 paired panels cover 10,873 observations across overlapping families. U preserves 90 complete panel digests. In [the opening panel](out/opening-source.json) three rows record one or two additional reads of `field_terms`. In [the legacy entry driver](out/entry-source.json) eight rows record one extra read each. In [the store driver](out/stores-source.json) eight rows add ten reads. The new direct-detail condition checks whether terms are active before the existing parser reads them. The verifier retains both sets of counts and checks that every other observation, including the wire, charges and outcomes, is equal. This accounts for two new differences in the legacy drivers. The 34 inherited drivers and separate payment observations also retain the documented earlier exceptions. The 26 earlier numbered archives, records and applicable gates match the planning commit.
* [Decision controls](out/panels-source.json) retain 504/511 graded decisions among 523 observations, 211 supported orders, zero prohibited orders in that panel and 2,367 scripted requests. [Matrix](out/matrix-source.json), [interactions](out/interactions-source.json) and [decision variants](out/decisions-source.json) compare against the original arms with verified file identities. The underlying v7 check asserts full result equality before calculating an identity-dependent digest.
* [Data flow](out/index-source.json) finds four changed methods and no new indexed state. [The control plan](../v31-plan/out/verified.json) supplies the before rows. The [coverage](../v31-plan/out/chosen-audit-coverage.json) and [accepted groups](../v31-plan/out/chosen-audit-accepted.json) cover the same 540 historical prefixes with 283 supported submissions and 88 retained justified-decline prefixes. [History](../v31-plan/out/chosen-check-history.json) keeps 65/74 exact including the 44 credited episodes. Model transcript reuse stops at divergence.
* [Payment](../v31-plan/out/chosen-diagnosis-payment15.json) preserves 578 closure and 226 reserve comparisons. [Trace](../v31-plan/out/chosen-diagnosis-trace.json) keeps 27 action traces and 16 post-attempt observations. Earlier differences include the 153-case challenge rejection, four legacy comparisons, the two-field prefix disagreement and the historical reader and payment differences. Passing the pinned comparisons does not remove these older discrepancies.

## Timing and rollback

[Source timing](out/timing-source.json) and [distribution timing](out/timing-distribution.json) interleave 21 checkout controls for eight measured rounds. Median CPU differences per case versus v30 were +0.0355 and +0.0789 ms, elapsed +0.8921 and +0.2293 ms. The [source](out/limits-source.json) and [distribution](out/limits-distribution.json) resource runs recorded −0.1686 and +1.3973 ms. All results are under the +20 ms review line. Shared host load prevents a speed claim.

U depends on J. Rolling back U alone reintroduces the lost corrections. Disable J with its refresh branch on a new correction failure, then repeat both catalog stores and the prior recheck panels. Keep G, L, F and the scoped grant check independently testable. Restore the exact v30 bytes in a fresh working build if these controls fail. Never modify a frozen record.
