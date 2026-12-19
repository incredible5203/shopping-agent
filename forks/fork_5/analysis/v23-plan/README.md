# Offline decision record for fork_5 v23 · 19 December 2026

[Decision, causes and trade-offs](../../update-plan-agent-v23-Codex-2026-12-19.md) · [Frozen control](../../agent_v22.json) · [Release verification](../v22/README.md) · [Study design](protocol.md) · [Decision checks](verify23.py) · [Results and digests](summary.json)

The frozen, working and distribution files stay at v22. Every trial is assembled in memory from the verified release. These are deterministic store sessions, model scripts or prepared downstream calls. There is no live inference. A request digest records the request, not the reply the provider would have generated. New histories proceed with independent scripted replies. The results describe these cases only.

## Reading the evidence

| Question | Start here |
| --- | --- |
| Which code and state are connected? | [Function ledger](methods.csv) lists the 11 changed or new functions, their original ranges, incoming and outgoing references, field reads, writes and mutations, and observed parents. [All 1,132 v22 definitions and 522 fields](dependencies.json.xz) include static possibilities. [Twelve paired calls](data/DRGM/paths23.json.xz) cover the proposed changes, ten from `agent_main` and two prepared downstream. The [comparison](data/DRGM/compare.json.xz) includes 1,133 reachable functions and 481 distinct reference digests. |
| How did individual orders change? | The [5,060-row ledger](coverage.csv) reports group, fixture, format, policy outcome, first differing model request where recorded, store actions, contacts, simulated spend, terminal result and underlying order or fee evidence where available. Zero in `first_request` means no differing recorded request. Some groups are prepared decisions. They cannot establish a full order. The [1,298 customer rows](answers.csv) and [discovery states](discovery.csv) are separate measures. |
| Why does a shelf probe change the cart? | [Page drivers](pages23.py), [14 strategies and subset sizes](pages23.json), [raw trajectories](pages23.json.xz), [40 extra buyer-wording cases](data/DRGM/page_text.json.xz). The 256-row design includes 66 exact repeats. `distinct_grid` checks each repeated record against its twin and retains 190. Eight additional controls omit the collision. Wrong basket, any charge, explicit prohibition, acceptable outcome and a missing order are separate columns in the grouped results. |
| Why does the first affordable replacement fail? | [Replacement drivers](replace23.py) and [ablation, edits and traces](replace23.json.xz) include 136 ordinary and six deliberate receipt-stress rows. The [one-shot](data/DRGM/repairs.json.xz) and [repeated](data/DRGM/repeat.json.xz) 24-case panels stay separate. Look at actual cart, amount, terminal and receipt together. A concealed append causes two new wrong purchases in the stress set. |
| Was the lookup authorized, current and possible before time ran out? | [Terms](terms23.py) · [comparisons](terms23.json) · [raw episodes](terms23.json.xz) · [480 deadline pairs](deadline.csv) · [45 follow-up probes and six receipt twins](data/DRGM/extended.json.xz). The 660 ordinary controls record paid, stale and pending states separately from order accuracy. The timing grid deliberately omits the private target and two outcome labels when matching histories, retaining the actual model and store records. The 46 lost wins correspond to 22 distinct old histories. |
| Which monetary assumptions affected the result? | [Monetary study](money23.py) · [nine strategies](money23.json) · [records](money23.json.xz) · [72 direct boundaries](limits23.py). The original conditional cases are preserved. Apply [the previously documented scoring correction](../v22-plan/prices22.py) equally to both sides. A threshold of one USD allows a six-US-cent price. No live currency rates are used. |
| Can earlier stores alter later decisions? | [Original schedules](data/DRGM/sequence.json.xz) and [new schedules](data/DRGM/sequence23.json.xz) compare isolated states with 96 and 57 reused-module launches. The latter include collisions, qualified requests, replacements, stale quotations and monetary replies. Two of twelve are prepared customer cases. Every replay must reproduce its isolated result. |

## Candidates

| In-memory code | Bytes | Disposition |
| --- | ---: | --- |
| [PRFM](data/PRFM/compare.json.xz) | 899,664 | Reject. Early paid reads disappear, but an exposed item can reach payment without a fresh check when the deadline expires. |
| [PRGM](data/PRGM/compare.json.xz) | 899,833 | The added deadline block avoids that failure. The rigid wording used for late cheaper products introduces 16 wrong purchases on the 40 extra text cases. |
| [ERGM](data/ERGM/compare.json.xz) | 899,891 | Reject. Treating every mentioned attribute as a reason to retain the original product leaves six new wrong payments on the same text cases. |
| [DRGM](data/DRGM/compare.json.xz) | 899,889 | Retain. Recognize which observed value is required or excluded. The known timing and dishonest-store costs are recorded separately. |

[Assembly and comparison](trial23.py) defines P, E and D as successive page rules, R as replacement and receipt logic, F and G as successive approval and timing rules, and M as the one-unit price rule. [Shared setup](core23.py) asserts layout equivalence. Comparison normalizes only location metadata on the historical traces. The old strict comparator still matches seven of ten groups with inherited differences in `earlier`, `edges` and `panel`. That comparator is distinct from the 80 verified v22 release groups plus four new comparison groups. In the 84 main groups the proposals affect nine sets of observations or requests. The remaining records include the same recorded negative controls.

## Reproduce from the private repository

Use the repository at this decision commit. The first command checks the recorded release. The second recomputes the decision checks, including stage digests, graph, model set, spend, peer inventory, standalone corroboration, paired losses, CSVs and input manifest. The later commands rerun store simulations. Use assertions. Running without `--record` compares against the archived evidence and leaves the studies unchanged.

```sh
P=forks/fork_5/analysis/v22
Q=forks/fork_5/analysis/v23-plan
python3 -IBu "$P/verify.py"
python3 -IBu "$Q/verify23.py"
for study in money23 replace23 terms23 pages23
do
    python3 -IBu "$Q/$study.py"
done
python3 -IBu "$Q/trial23.py" v22 new
for arm in PRFM PRGM ERGM DRGM
do
    python3 -IBu "$Q/trial23.py" "$arm" all
done
python3 -IBu "$Q/limits23.py" v22 M PRFM PRGM ERGM DRGM
python3 -IBu "$Q/trace23.py" v22 PRFM PRGM ERGM DRGM
python3 -IBu "$Q/extensions23.py" v22 PRFM PRGM ERGM DRGM
python3 -IBu "$Q/deadline23.py" v22 PRFM PRGM ERGM DRGM
python3 -IBu "$Q/extra23.py" DRGM page_text
```

[The extra driver](extra23.py) compiles the immutable source once, creating a fresh module on each load. It can replay the newer helper, schedule, timing, contact, and trace checks. The archived group `holdout` is an earlier test. `page_text` names the new 40-case grid. Individual XZ files contain UTF-8 JSON. For example, `xzcat "$Q/data/DRGM/compare.json.xz"` shows the chosen source digest and its function list.
