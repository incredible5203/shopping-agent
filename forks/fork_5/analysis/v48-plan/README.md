# From v47 to v48 · controlled comparisons

20 December 2026 · [Frozen control](../../agent_v47.py) · [Release](../v47/README.md) · [Decision](../../update-plan-agent-v48-Codex-2026-12-20.md)

The study tests proposed edits in memory. All programs under test derive from this fork. No live model or competitor program is used. A scripted planner responds to its own current observations and prior actions. Once histories differ the next request is generated independently. The offline shopper can change or withdraw a requirement after discovery. A product grader can still award credit for that item, so the procedure and product records are reported separately.

## Reading the evidence

| Question | Evidence |
|---|---|
| What changed? | [Generator](trial48.py), [size and SHA per trial](sizes.json), [graph](dependencies.json.xz), [function and state map](related.csv). Raw trial names record switches. Some negative controls are only compiled. Behavioral claims use the rows actually present in each table. |
| Where did a wrong order start? | [All 1,680 hard paths](purchase.csv), [91 paired executions](routes.csv), [observations, actual decisions and calls](routes.json.xz). The first unknown is recorded before the initial insertion. A true conflict can occur before a later unresolved check. The lists overlap. An unknown late check does not imply a purchase by itself. |
| How are old comparisons reproduced? | [Basket driver](market48.py) verifies the complete v47 control digests against [the v47 data](../v47-plan/bounded.json.xz). [Control and catalog comparison](old.json.xz) stores every changed trajectory and groups with no differences. [Independent combined replay](confirmed.json.xz) binds all 3,152 selected records and rechecks the dense comparisons and historical observer. [Screen one](screen.json.xz) and [screen two](screen2.json.xz) use the first product family and open or approving cases from three groups. Missing keys in a completed group mean exact equality under that driver's filter. |
| Which results moved? | [Totals](totals.csv), [slices](formats.csv), [situations](breakdown.csv), [changes](changes.csv), [every prior wrong order and miss](residual.csv). Correct requires the complete target. Held means the simulator expected no purchase and the agent stopped correctly. A miss includes incomplete or unjustified non-purchase. The changes table also contains rejected alternatives. Costs are differences in simulated micro-units. |
| How much depends on the new examples? | [New cases](new48.py) and [all outcomes](new.json.xz), [short scenarios](limits48.py), [all short records](short.json.xz), [summary](limits.csv), [per-case ledger](short.csv), [paired hidden outcomes](twins.csv), [four visit orders](visits.json). The 80 joint cases are inside the 632. The separate short variants reuse designs. No sets are pooled into a score. |
| What if the same question gets a different answer? | [Two-turn fixture](dialog48.py), [108 answer states](turns.csv) and [128 procedural probes](duties.csv). The second question is deliberately supplied, so this measures interpretation after a repeated question and cannot establish how often the agent sends one. The reader can supply the intended operation, nothing or its prior value. Only delivered values should govern. |
| Which permissions change? | [Procedure tests](safety48.py), [raw results](safety.json.xz), [summary](authority.csv), [every changed row](transitions.csv), [delivery variants](safety-states.csv), [grant tests](safety-grants.csv), [turns](safety-turns.csv) and [duty variants](safety-duties.csv). The permission fixtures bypass unrelated stock and pricing checks. [Full shopper runs](dispatch48.py), [per-call records](dispatch.json.xz), [outcomes](dispatch.csv) and [totals](endings.csv) exercise acquisition through termination. In those runs a merchandise hit after cancellation or without the latest authorization is a procedure failure. |
| Did unrelated behavior change? | [Combined legacy comparison](inherited-HKFYO.json), [original separate trial](ordinary-HKF.json), [96-record order check](ordering.json.xz), [unchanged panels](replay.csv), [input hashes](summary.json). The old strict failures are retained. The isolated HKF ordering difference is explained in the decision. |

## Reproduction

Use an isolated checkout of this decision with working and distribution files still equal to v47, from private/oro, Python 3.12 with assertions enabled. Start with the short verification. The remaining commands regenerate evidence in that disposable checkout. A new execution can legitimately have a different order for concurrent calls. Keep the archived raw record and review such a difference before accepting it.

```sh
set -e
Y=forks/fork_5/analysis/v48-plan
python3 -IB "$Y/verify48.py" --full
python3 -IB "$Y/trial48.py"
python3 -IB "$Y/map48.py"
python3 -IB "$Y/observe48.py"
python3 -IB "$Y/market48.py" screen --screen P S A C R E REC W Q T D
python3 -IB "$Y/market48.py" screen2 --screen F U V HF
python3 -IB "$Y/market48.py" old B HKF
python3 -IB "$Y/confirm48.py"
python3 -IB "$Y/new48.py"
python3 -IB "$Y/new48.py" --visits
python3 -IB "$Y/limits48.py"
python3 -IB "$Y/routes48.py"
python3 -IB "$Y/dialog48.py"
python3 -IB "$Y/safety48.py"
python3 -IB "$Y/ordering48.py"
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
python3 -IB "$Y/dispatch48.py" "$D"
python3 -IB "$Y/report48.py"
python3 -IB "$Y/validation48.py"
for a in HKF HKFYO
do
    python3 -IB "$Y/replay48.py" "$D" "$a"
    python3 -IB "$Y/legacy48.py" "$a" --ordinary
done
python3 -IB "$Y/legacy48.py" HKFYO --additional
python3 -IB "$Y/verify48.py"
```
