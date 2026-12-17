# V5 offline planning evidence · December 17, 2026

[Final scope and rollback](../../update-plan-agent-v5-2026-12-17.md) · [Planning procedure](../../AGENTS.md) · [Previous working build](../v4-build/README.md)

**Select LWGV for implementation and hold release.** This directory contains disposable source transformations, scripts and observations. No generated agent, protected test inputs or provider replies are stored here. The four matrices contain 47 distinct byte sequences. The [source generator](variants.py) pins the working v4 source and distribution in Git and checks the public copy and frozen v2. Each case marked as gained or lost uses the same comparator as the unchanged control. The panels overlap and have different units.

## Evidence map

| Question | Inputs and observations | Decision |
| --- | --- | --- |
| Can shared expressions fit safely? | [Final factorial comparison](panels.json), [execution counts](history.json), [static checks](static.json) | L recalculates 18 expressions. Expansion restores the earlier syntax tree and a deliberately wrong cart role fails. The new helpers all executed on recorded paths. No change to providers, prompts or prices. |
| Where should a duplicate order be blocked? | [Stock experiments](stock/README.md), [renewal and runtime trace](stock/renewal.json), [persistence comparisons](persistence.py) | W acts only on a purchase dispatch. S also prevented a question needed to hear a cancellation. A complete bound refusal, unchanged cart quantities and no intervening store call are necessary. |
| How can another answer withdraw an order? | [Approval experiments](approval/README.md), [actions](approval/rows.jsonl), [matrix](approval/matrix.json) | G separately stops ordering. Global cancellation A suppressed mandatory final notices. Refusing a receipt alone must leave checkout available. |
| Can an end obligation finish without a new model reply? | [Alternatives](notice.py), [open cases](closing.py), [results](closing.json) | V ties the stop to the contact number, permits at most one fallback attempt and requires receipt evidence. T duplicates sends. U avoids duplicates but can mistake explicit transport failure for success. X also admits other kinds of duty. |
| What if shopper instructions require two replies? | [Procedure tests](procedure/README.md) | Every tested change lost valid orders. Keep this separate from cancellation handling. |
| Can cheaper search use a different classification? | [Catalog and search tests](search/README.md) | Every redirect lost valid queries on at least one panel. No change to ownership, coverage or ranking. |

### Trials in order

* [First matrix](first-panels.json), [histories](first-history.json), [static scan](first-static.json) and [independent comparisons](independent/first.json) use D for ten extra shared expressions, S for a common readiness hold and A for global cancellation. The first 748 independent observations offered no evidence of improvement. The separate end-duty cases exposed the loss in A.
* [Second matrix](second-panels.json), [histories](second-history.json), [static scan](second-static.json), [combined controls](combined.json) and [independent review](independent/review.json) add a live comparison-tool lookup E and separate order stop G. R retains a hold across unchanged row reads, N also tries a literal identifier, and B admits further free text. Their added size and broader scope did not improve the 173 stock controls over S. None solves the historical six-line order. The first [resource review](independent/resources.json) exposed unfinished endings.
* [Closing matrix](notice-panels.json), [histories](notice-history.json), [static scan](notice-static.json) and [independent review](independent/closing.json) expand sharing to L, then test T and U. [Duplicate attempts](independent/resources-target.json) and [false delivery proofs](independent/resources-ack.json) independently rule them out. The [renewal check](stock/renewal.json) and [coupled comparison](independent/resources-final-coupled.json) also rule out S, even with improved notices.
* [Final matrix](panels.json), [histories](history.json), [integrated controls](integrated.json) and [independent comparison](independent/final.json) use W in place of S and add V. An isolated V without G has no cancellation contact to act on. The unshared arms are experimental controls that exceed the byte ceiling. EWG is the smaller contingency if the notice change fails. Every interpretation of these measurements is conditional on the tested inputs.

### Final checks and remaining risks

[The 1,210-observation independent report](independent/final.json) separates four graded cohorts, 34 ungraded observations and six candidate hashes. Fourteen fewer prohibited purchases, 278 remaining unsafe cases, 30 protocol failures, 1,186 completed observations, 4,202 actions, 1,066 messages and 26 simulated model calls. All versions used the same numbers of actions, messages and model calls on this comparison. The new 242-observation cohort was reserved for the last comparison. The 236 graded decisions improved from 166 to 172. The other six remained ungraded.

| Separate reviewer evidence | What it establishes |
| --- | --- |
| [Prior interface, resource and ending checks](independent/resources-final.json) | 331 prior observations matched and 31 resource checks passed. In a separate set of 79 observations, four previously unauthorized purchases became unfinished attempts. Four other corrections used an additional required contact and two extra scripted requests apiece. |
| [108 general closing checks](independent/resources-final-notice.json) | 12 correct terminals, 64 correct withholdings and 32 feasible unresolved endings. No additional gain from V on this set. |
| [80 targeted closing checks](independent/resources-final-target.json) | 27 valid terminals, up from four on v4 and eight on LWG. No duplicate attempts. |
| [54 receipt checks](independent/resources-final-ack.json) | Four of ten valid receipts recognized. All 32 explicit failures rejected and 12 uncertain observations left pending. |
| [48 stock and consent interactions](independent/resources-final-coupled.json) | 24 to 36 passes on 44 graded decisions. All eight remaining unsafe payments followed contacts without resolved inventory. Four ambiguous observations unchanged. |

These observations measure actions under scripted conditions. An attempted payment, an agent-selected terminal, a test-issued decline and a correct decision have different meanings. [The recorded execution checks](history.py) end immediately on any changed model request, shop operation or observation. The 65 terminal replays and nine partial histories all match v4. There is no new paid grade. Reviewers retain the independent cases. Treat every inspected result as development evidence and reserve additional independent inputs for the next implementation hash.

## Reproduction

Run in `private/oro` with CPython 3.12 and assertions enabled. [Verification](verify.py) reconstructs all recorded variant hashes, verifies the syntax and negative control, reruns the final open approval comparisons, and checks stored observations and protected aggregates. It requires the Git history and no provider credentials. It does not regenerate private fixtures or repeat the recorded model sessions.

~~~sh
V=forks/fork_4/analysis/v5-plan
python3 -IB "$V/verify.py"
mkdir -p /tmp/oro-f4-v1
T=$(mktemp -d /tmp/oro-f4-v1/v5-plan.XXXXXXXX)
python3 -IB "$V/variants.py" "$T" v4 S W EWG LWGV
python3 -IB "$V/stock/renewal.py" "$T" | cmp - "$V/stock/renewal.json"
python3 -IB "$V/approval/probe.py" "$T/LWGV.py"
python3 -IB "$V/closing.py" | cmp - "$V/closing.json"
python3 -IB "$V/procedure/probe.py" | cmp - "$V/procedure/results.json"
python3 -IB "$V/search/probe.py" | cmp - "$V/search/results.json"
python3 -IB "$V/../v1-build/originality.py" "$T/LWGV.py" --workers 3 > "$T/current-peers.json"
~~~

The [panel script](panels.py) runs the earlier scripted checks. The [combined script](integrate.py) additionally repeats cart and approval probes. Recorded prefixes and cart checks require the matching v2 recording directory. Peer coverage can change in another checkout. The historical commands deliberately include the rejected alternatives.

~~~sh
R=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$V/panels.py" | cmp - "$V/first-panels.json"
python3 -IB "$V/history.py" "$R" | cmp - "$V/first-history.json"
set -- v4 E S G SG ES EG ESG R N B
python3 -IB "$V/panels.py" "$@" | cmp - "$V/second-panels.json"
python3 -IB "$V/history.py" "$R" "$@" | cmp - "$V/second-history.json"
python3 -IB "$V/integrate.py" "$R" ESG "$@" | cmp - "$V/combined.json"
python3 -IB "$V/panels.py" v4 L S G LS LG SG LSG U SU GU SGU LU LSU LGU LSGU T ST GT SGT LSGT | cmp - "$V/notice-panels.json"
python3 -IB "$V/history.py" "$R" v4 L LSGU SGU LSGT LSG GU | cmp - "$V/notice-history.json"
python3 -IB "$V/panels.py" v4 L W G V LW LG LV WG WV GV LWG LWV LGV WGV LWGV E EWG | cmp - "$V/panels.json"
python3 -IB "$V/history.py" "$R" v4 LWGV LWG LGV WGV W EWG GV | cmp - "$V/history.json"
python3 -IB "$V/integrate.py" "$R" LWGV v4 W G WG GV WGV LWG LGV LWGV EWG | cmp - "$V/integrated.json"
~~~
