# fork_5 v42 decision evidence · 20 December 2026

[Decision](../../update-plan-agent-v42-Codex-2026-12-20.md) · [Frozen control](../../agent_v41.py) · [Release record](../../agent_v41.json) · [Summary](summary.json) · [Dependency map](related.csv)

Only trial G is selected for later implementation. Each alternative is generated in memory from the same v41 bytes. The release files stay unchanged. These are local, paired comparisons with scripted readers and stores. No provider response was bought or carried over after a changed request. The 670-case selector can use a disclosed target even when it was never stored. The separate 276-case selector and the new experiments use active stored conditions, public catalog facts, availability, condition and budget. A known target is used to grade an order, except where the older selector is explicitly identified.

## Design

| Records | What changes and what stays fixed |
|---|---|
| [Generator](trial42.py), [sizes and hashes](sizes.json) | B is v41. X changes indentation in Ending and Loom only. W recognizes additional whole requests to ask separately. H recovers an exact second answer after the v41 fallback. G also accepts a correctly recognized initial split with no other content. GW combines G and W. N accepts a unique catalog word anywhere. E accepts a sentence without catalog and ambiguity checks. C can replace a nonempty needs result. All use identical controls. |
| [Dependency graph](dependencies.json.xz), [slices](related.csv), [map](map42.py) | Source positions, callers, callees, reads, writes and mutations from the pinned release. Dynamic dispatch, externally supplied evidence and semantic equivalence require the runtime tests. |
| [Original cases](reading.json.xz), [runner](check42.py) | All nine variants on the 276 stored-condition cases. B, G, W and GW also repeat the 670 earlier cases. B is compared field by field with the release. The 276 cases overlap with the larger group. |
| [Additional products](fresh.json.xz), [visit order](order.json), [driver](fresh42.py) | 320 cases with different orders, question forms, products, split cues and readings, 90 scope and duty controls and 40 resource cases. Four new product families include an exact two-word value and a two-word key. Rows are reversed on two families. Another 88 answer probes deliberately include unavailable, ambiguous and contradictory evidence. They are excluded from grade totals. Charge and action deltas in this panel cover all 538 trials. The 13 sampled episodes also run in isolated modules and 64 grouped, reversed, interleaved or repeated visits per tested variant. |
| [Opportunity cost](cost.json.xz), [driver](cost42.py) | 252 orders per variant. Swap the cheapest item's eligibility, retain a genuine contrast, vary the reader, and cross seven step limits with three simulated latencies. Cases where the cheapest item already qualifies are positive controls. |
| [Conflict stress](conflict.json.xz), [driver](conflict42.py) | 96 cases per variant. The shopper and catalog are fixed within each pair. A conflicting nonempty response maps the correct pattern to its opposite. Only the reader is faulty. Compare a blank extraction on the same stores and test the cost of creating a new opportunity for error. |
| [Two real sends](responses.csv), [driver](answers42.py) | 95 transitions per variant. The second send is forced for observation even if production scheduling would stop. The model object and transport are injected. Compare active conditions, queue, resolved topics, refusal, mixed payloads, different fields, grants, case collisions and catalog sentinels. No score or dispatch success is inferred. |
| [Public observations](public.csv), [per-world totals](worlds.csv), [independent sentences](cues.csv), [driver](text42.py) | Map 2,998 archived answers to their original labels and preceding questions. Force the first-turn conditions to test vocabulary alone. Test the second-turn sentence shape on visible single questions, before eligibility or catalog filters. A missing match says nothing about a live model's ability to read the response. No archived implementation runs. |
| [Surface markers](forms.csv), [scan](forms42.py) | Measure literal echoed topics, digits, unit markers, possible comparisons, references and negative words on the 351 labelled disclosures. These markers can overlap and have lexical false positives. |
| [Action records](paths.json.xz), [driver](paths42.py) | Reconstruct the actual calls on all 288 timing controls, eight stored-answer examples and three disagreement controls. A different cart must re-read its own item. When the target-aware cart stays the same, all non-search actions must remain identical. |
| [Decision states](decisions.csv), [wrong orders](conflicts.csv), [store conditions](conditions.csv) | Partition the 276 scripted rows by disclosure and contacts. Join the preserved 1,680 hard orders to earlier action traces and diagnostic interventions by panel and case. A prior conflict belongs to a specific observation, not every visible alternative. |
| [Remaining groups](other-G.json.xz), [release reference](../v41/agent-panels.json) | The inner labels retain the v41 drivers' conventions. The outer run supplies G. Includes 2,560 cart records, 1,733 earlier store and wording cases, 24 paired traces, delivery traces, timing, archived replies and visit controls. Cart workers use separate interpreters because the two simulators install different proxy adapters. |
| [Historical results](inherited-G.json), [driver](legacy42.py) | 243 groups including the original historical exceptions, locations and static comparison. The 241 ordinary groups ran on the reviewed working bytes while the freeze checks ran. After the freeze the candidate was regenerated from the numbered file and both hashes verified. The 241 ordinary groups can run independently. A resumed comparison requires matching source and control hashes, then repeats the history and static checks against the release. |

[Totals](totals.csv), [per-capability decisions](detail.csv) and [individual changes](changes.csv) report gains, losses, wrong replacements, resource changes and first changed model request. The row identifier is local to the panel. A zero model index means the recorded request sequence did not differ. One micro-unit is one millionth of the simulated model charge. Item prices use the store's own units. A change in the action digest may occur with the same final cart. The first proposed check compared even the last inspected item across corrected orders. The actual calls show that the final inspection follows the new basket. Verification now checks each final read against that run’s exact purchased item and still compares all earlier non-search calls.

## Reproduction

Run from the private repository at the decision commit with Python 3.12 and assertions enabled. Use a disposable checkout for regeneration. The read-only checks require Git history and the recorded local inputs.

```sh
H=forks/fork_5/analysis/v42-plan
python3 -IB forks/fork_5/analysis/v41/verify.py
python3 -IB "$H/verify42.py"
```

Regenerate in this order. The review preparation verifies the local research handoff and extracts its simulation data. The store driver loads only this fork's generated program.

```sh
set -e
H=forks/fork_5/analysis/v42-plan
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
python3 -IB "$H/trial42.py" --record
python3 -IB "$H/map42.py"
for task in answers42 text42 forms42 check42 fresh42 cost42 conflict42 paths42
do
    python3 -IB "$H/$task.py" "$D"
done
python3 -IB "$H/check42.py" "$D" G
python3 -IB "$H/legacy42.py" G
python3 -IB "$H/verify42.py" --record
python3 -IB "$H/verify42.py"
```

Do not add counts across overlapping designs. Order checks detect leakage across independent episodes in a reused module. They do not measure a real mixed-world race. Semantic coverage, live reader reliability, hidden grading and actual fees remain unmeasured.
