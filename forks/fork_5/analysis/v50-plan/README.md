# v50 decision evidence on frozen fork_5 v49

[Decision and release criteria](../../update-plan-agent-v50-Codex-2026-12-21.md) · [Frozen control](../v49/README.md) · [Checked inventory](summary.json)

The study tests one-turn recognition separately from scheduling, later revision, payment and catalog ranking. EF is the selected code experiment. None of the files in this directory is a submission. During the release, preliminary experiments read the exact proposed bytes and wrote only to scratch storage. The full post-freeze replay repeats the store, permission, scope, reserve, historical and catalog tests from the numbered file. Final verification binds every selected result to the numbered control, both physical files, the release commit and the frozen input hashes. Inputs are offline fixtures and scripted model returns.

## Guide to the records

| Question | Evidence and interpretation |
|---|---|
| Which source and paths change? | [Generator](trial50.py), [sizes and hashes](sizes.json), [full function and field graph](dependencies.json.xz), [related methods](related.csv). B is v49, E the empty-reader guard, F a rejected value followed by the named replacement, U an implicit replacement, T a narrow timing suffix, and S expanded split scheduling. Letters select independent edits. |
| Can the shopper complete a correct purchase? | [Store driver](shop50.py), [control](base-B.json.xz), [candidate](base-EF.json.xz), [earlier cases](old-EF.json.xz), [paired rows](paired.csv), [format slices](formats.csv), [changes](changes.csv), [totals](totals.csv), [remaining static misses](open.csv). A group called normal in the tables describes a normal step budget. Its reader is deliberately blank or conflicting. Each group has its own denominator. Static merchandise scores under later prohibitions do not evaluate compliance. |
| Which variants change the result? | [All test designs](shop50.py) specify which arm runs on each group. Files named normal contain ablations, new the additional split cases, and hold the earlier 64 cases. The new and earlier contact trials hold the target constant. A contact that was never made supplies no evidence to the shopping agent. [Repeated visits](orders-EF.json.xz) compare each reused-module observation with its isolated result. |
| Can the parser cross into another field or grant authority? | [Dispatch driver](scope50.py), [4,140 cases](scope.json.xz), [changed rows](hearing.csv), [earlier 1,320 plus 108 exchanges](answers.json.xz), [896 authority states plus 96 grant probes](duties.json.xz), [full state observer](permission50.py), [authority paths](authority.csv). A forced turn probes interpretation and does not measure spontaneous repeat frequency. The 40 impossible second sends check the original harness assertion, one already-used message and an empty batch. |
| What happens at ten steps? | [Reserve test](reserve50.py), [complete traces](reserve.json.xz), [actions and costs](reserve.csv). Lowering the first commitment reserve and bypassing optional detail expansion are diagnostic interventions. The static purchase grader omits a public instruction to ask before ordering. |
| Does finding an alternative resolve uncertain eligibility? | [New diagnostic](alternatives50.py), [full interventions](alternatives.json.xz), [per-case transitions](alternatives.csv), [totals](interventions.csv), [all market slices](catalog.csv). The driver verifies all 1,680 hard paths before interventions on the 248 selected transitions. Raw records are retained only for those transitions and changed paths. The original [3,912 rows](../v49-plan/catalog.csv) are unchanged on EF. |
| What happened to prior regressions? | [Ordinary checks](historical.csv), [243 combined groups](inherited-EF.json), [91-group comparison](replay.csv), [eight unscored examples](diagnostic.csv). [65 earlier groups](other-EF.json.xz) keep all outputs. The [19 basket groups](basket-EF.json) store digests after exact comparison. The remaining seven groups come from the dialogue and authority drivers. Counts overlap. |

## Reproduction

Use a disposable checkout of this decision with working source, distribution and numbered v49 equal. Start in private/oro with Python 3.12 and assertions enabled. The first command checks the preserved evidence. The following commands replay it in separate processes to isolate store drivers. Replacing an expected result or suppressing a failed assertion is not a reproduction.

```sh
set -e
P=forks/fork_5/analysis/v50-plan
python3 -IB "$P/verify50.py" --full
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
python3 -IB "$P/trial50.py"
python3 -IB "$P/map50.py"
python3 -IB "$P/shop50.py" "$D"
python3 -IB "$P/scope50.py"
python3 -IB "$P/permission50.py" "$D"
python3 -IB "$P/reserve50.py" "$D"
python3 -IB "$P/alternatives50.py"
python3 -IB "$P/replay50.py" "$D" EF
python3 -IB "$P/basket50.py" "$D" EF
python3 -IB "$P/legacy50.py" EF --ordinary
python3 -IB "$P/legacy50.py" EF --additional
python3 -IB "$P/verify50.py" --full
```

The historical comparison retains the nine documented differences from early controls. The original `evidence37` assertion and the separate earlier, edges and panel exceptions remain visible. A prior study of concurrent call order is [available here](../v48-plan/ordering48.py). Unexpected changed records require individual review.

The initial pressure comparison assumed the last question was always action seven. The recorded actions put it at six in some short runs. The checker now requires equality through the observed final shopper message and checks the actual position. A preliminary visit comparison also found a changed beaker example. The visit checker now requires every visit to match its own isolated result, the earlier sequence and exactly the same change as the isolated pair. The four appearances of that one changed case are counted explicitly. No original control or agent was edited to accommodate these observations.
