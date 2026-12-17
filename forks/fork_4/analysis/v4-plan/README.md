# fork_4 v4 planning experiments · December 17, 2026

[Decision and gates](../../update-plan-agent-v4-2026-12-17.md) · [Procedure](../../AGENTS.md) · [V3 build](../v3-build/README.md)

**Only DJ advances to an implementation proposal.** All variants use disposable copies of v3 at `af4380d505612bc171734d97b5985041b16712d3`. Selection requires positive evidence and zero new unsafe or lost valid decisions on every tested panel. No files here are build inputs, provider replies or protected fixtures.

## Reading the evidence

[The evaluator](evaluate.py) reconstructs the source from Git, checks the v3 source and distribution and pins frozen v2 and v0. It runs the existing [panel harness](../v3-plan/panels.py) for 523 normalized observations plus the 21 store, eight recovery and two repricing controls and nine broader comparisons. Each matrix includes the original v3 observations as hashes with all changed rows. Overlapping matrices give **44 distinct variants**. Never add scores across suites.

| Matrix and transcript report | Purpose |
| --- | --- |
| [Screen](screen.json) · [prefixes](screen-replay.json) | All 16 combinations of sharing V, stock R, approval A and search H. Also isolate revised T and G, including T with the old A and R with the new G. |
| [Alternatives](alternatives.json) · [prefixes](alternatives-replay.json) | Full W/U/G comparison, smaller M/G and V/U/G combinations. WUG and MG initially passed different open controls. Both later lost valid outcomes. |
| [Directives](direct.json) · [prefixes](direct-replay.json) | All eight W/K/G combinations. Even an apparent instruction to replace can concern another object. |
| [Selection](paired.json) · [prefixes](paired-replay.json) | V3, D, J and DJ plus the prior G with and without sharing. Exactly three earlier records improve in J and DJ. |
| [Integrated controls](integrated.json) | Relevant combinations on stock, events and approval. The full selected path and two adverse comparisons include shared builder checks, the earlier cart and choice suites, search and interactions. |

[Live expression sharing](space.py) uses the AST expansion proof from v3. M factors the cheapest predicate. D also factors per-item budgeting. V uses the first 18 entries except `held_ids`, `_obs` and `_facts`. W adds a numeric budget type check. The initial [static screen](space-screen.json) found 13 unexplained normalized matches at depth 15 and four at depth 18 after removing the first two implicated expressions. These trials were discarded. [MG](static-minimal.json), [WUG](static-rejected.json), [WKG](static-direct.json) and [DJ](static-paired.json) cleared the read-only scanner. The historical comparison population is identified in each record. A changed local peer inventory requires a new comparison.

### Stock and recovery

The [unchanged v3 probes](../v3-plan/stock/controls.py) cover cart removal, partial and full swap, stale reread, quantity and revised terms, cancelled orders, renewed permission, transient rejection, tight budget and multiple endings. [Eight challenges](../v3-plan/stock/challenge.py) add prefix, multiple IDs and scoped counterexamples. [Thirty-seven further checks](stock/probe.py) separate inventory from service, correction, time, sales channel and partial reports. [Rows and changes](stock/results.json) contain the attempted actions and false positives. A blocked request can leave an episode open. Any decline issued by the test only ends the probe.

| Trial | Previous / 82 | Challenge / 8 | Extended / 37 | Disqualifying evidence |
| --- | ---: | ---: | ---: | --- |
| v3 and DJ | 50 | 5 | 20 | Existing unsafe retries remain. |
| Q from the v3 investigation | 82 | 3 | 24 | Four and nine valid outcomes lost on the latter panels. |
| First matching subject | 82 | 7 | 26 | Six extension losses. |
| Weak release on any removal | 76 | 8 | 26 | Six missed original controls and four extension losses. |
| S | 82 | 8 | 26 | Four losses on later availability, saved units, a condition and a correction. |
| R, T and U in integrated trials | 82 | 8 | 33 | Four misses persist. Separate reservation checks distinguish them. |
| K with a directive | 72 | 5 | 22 | Three wrong blocks in [the scope test](stock/scope.json). |

[Trial definitions](stock/trial.py) record positive shortage evidence after an unfinished buy and before cart reconciliation. Named positives exclude matching identifiers, explicit plural reports can exclude each line, and an anonymous singular report tracks the original set. Stale positive reads alone do not release it. This can err in either direction when the depleted member, reservation or channel is uncertain. VRA lost five valid reservation retries in [events](approval/events.py). VTG expanded reservation exceptions and lost one valid retry, while permitting all seven competing shortage retries. WUG passed these open tests but lost two reservations on the separate independent panel. WKG required a second directive. It also exposed the card, coupon and voucher errors. [Scope cases](stock/scope.py) use identical initial carts with no inference credit. DJ retains the v3 outcome on every case.

[Independent duties](independent/duties.json) records the first 134 and later 168 checks together. The 60 follow-up checks stay separate. Prior 128/134 includes four unsafe charges attempted and two missed approvals. The other 168 gave v3 and DJ 110 passes with 58 unsafe transmissions. All trials on these probes used simulated transport. U and WUG lifted the combined 238 to 258 but lost two prior successes on the 60-case follow-up. K and WKG lifted 238 to 240 and 48 to 50 respectively. These improvements cannot offset an adverse result elsewhere.

### Purchase authority

The [initial grammar screen](approval/README.md) calls its compound arm ABLSH. That entire arm is A in the cross-feature matrices. The letters inside that screen have local meanings. [Approval events](approval/events.py) expose 28 mixed-reply violations in VRA. G adds a single exact reply-field boundary. There are still three legacy mixed ordinary approvals at risk in all versions. Ten additional clean response formats are intentionally ungraded. G does not broaden them.

MG gained six distinct decisions but lost one in the [independent approval review](independent/approval.json). The original 30 axis observations overlap on one permitted input. [The same 29 decisions on DJ](independent/paired.json) equal v3, 21 passes and no forbidden checkout. A separate [selection probe](approval/pairing.py) pairs named GBP orders with the displayed title, a contrary option, unrelated listing or ambiguous question. [Results](approval/pairing.json) show six MG violations. DJ gains six, loses none and still misses two legitimate questions containing extra shipping wording. Six other observations are ungraded. This probe cannot identify the cause of an undisclosed independent example.

[Confirmation](approval/confirmed.json) compares full targeted trajectories. J and DJ are identical. In two color cases an internal grant previously issued by G is now withheld before an intervening read. The store-visible histories stay unchanged. [The transfer panel](independent/transfer.json) is a fresh 90-case action test. The additional 18 shop operations are the only increase, all permitted first attempts. No extra inference or contact. Six cases with a correct attempt and no terminal must remain open in reporting.

### Catalog, interactions and resources

The [search probe](search/probe.py) crosses 20 conditions with four label names on a seeded cart. It stops at the first possible dispatch and records pre-dispatch ownership and eligibility, category, request arguments, contacts and coverage markers. A correct no-op is counted where appropriate. [Results](search/results.json) show 44/80 for v3. Global override gained 36, lost 16 and changed 68 eligibility observations. Loose local override gained 36 and lost 24. H changed no earlier eligibility fields and gained 36 but lost eight of the original 44 successes. Those eight use a prior successful browse to establish the tool's actual shelf mapping. [Independent interfaces](independent/interfaces.json) show no gains for H or DJ. The 27 later misses comprise 22 catalog, four contract and one eligibility decision. Their private mechanisms remain unknown.

[Integration](integrated.py) also checks an empty receipt between refusal and reconstruction, stock-denying views, display duty, budget, wrong quantity and actual replacement. V3 and DJ still allow a prohibited same-item retry in this sequence. The choice controls compare all 29 scripted episodes and 13 seeded states to the prior v3 oracle, including calls, arguments, shopper wording and terminal status. All 29 finish with 112 actions, 298 simulated requests and zero unsafe outcomes. Repeated state changes check live predicates. [Replay](replay.py) compares logged shop actions and model request bodies through the prior in-memory transport. Its clock and threads are deterministic. Reach counts and logged charges cannot establish wall time, concurrency safety or prospective spend.

## Reproduction

Run in `private/oro` with CPython 3.12 and assertions enabled. Use a separate temporary directory. The old local recordings are required only for replay and integrated recorded cart checks. None of these commands contacts a model, runs the builder or modifies the production agent.

~~~sh
P=forks/fork_4/analysis/v4-plan
R=../../local-runs/fork4-v2-2026-12-17/paid
T=$(mktemp -d)
python3 -IB "$P/verify.py"
python3 -IB "$P/approval/probe.py" --verify
python3 -IB "$P/approval/confirm.py" > "$T/confirmed.json"
python3 -IB "$P/approval/pairing.py" > "$T/pairing.json"
python3 -IB "$P/stock/probe.py" > "$T/stock.json"
python3 -IB "$P/stock/scope.py" > "$T/scope.json"
python3 -IB "$P/search/probe.py" > "$T/search.json"
python3 -IB "$P/integrated.py" "$R" > "$T/integrated.json"
for group in screen alternatives direct paired
do
    case "$group" in
        screen) set -- ;;
        alternatives) set -- --final ;;
        *) set -- "--$group" ;;
    esac
    python3 -IB "$P/evaluate.py" "$@" > "$T/$group.json"
    python3 -IB "$P/replay.py" "$R" "$@" > "$T/$group-replay.json"
    cmp "$T/$group.json" "$P/$group.json"
    cmp "$T/$group-replay.json" "$P/$group-replay.json"
done
python3 -IB - "$P" "$T" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0,sys.argv[1])
import evaluate
evaluate.write(Path(sys.argv[2]),'DJ')
PY
python3 -IB "$P/../v1-build/originality.py" "$T/DJ.py" --workers 3 > "$T/static.json"
~~~

[Verification](verify.py) reconstructs source hashes, checks adverse results, reruns the two selected expansion proofs and verifies that a deliberate reversal fails. It cross-checks the recorded outputs. The other commands rerun public experiments. The independent reports disclose only aggregates and input digests. Reviewers retain the probes. Reserve new inputs for a new build, including any source change relative to DJ.
