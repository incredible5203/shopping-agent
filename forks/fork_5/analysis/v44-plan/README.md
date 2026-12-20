# From fork_5 v43 to the v44 decision

[Decision](../../update-plan-agent-v44-Codex-2026-12-20.md) · [Frozen source](../../agent_v43.py) · [Release verification](../v43/README.md) · [Results and hashes](summary.json)

This is an offline study. It creates no numbered release. The generated alternatives exist in memory only. All decisions use the v43 digest, 898,095 bytes. The paired experiments used the verified working and distribution files during the build. After freezing, the numbered copy was compared byte for byte, the baseline and selected 488-case panels, state checks and visit orders were rerun, and the graphs, comparisons and new interventions were checked against that copy.

## What the files measure

* [Source map](dependencies.json.xz) covers all definitions and tracks state. [Method view](related.csv) groups callers, callees, reads, writes and mutations. Static reachability shows a possible path. The action sequences and observations establish which paths were exercised.
* [Generator](trial44.py) and [program sizes](sizes.json) define 16 alternatives. B is v43. X compresses indentation in Request and CatalogRows with equal syntax trees and 2,021 matching compiled units. C applies a single contact prohibition. Q separates question withdrawal from a complete ban. D holds a purchase at dispatch, H adds the normal ending and L also stops further planning. R extends the recognized wording. S includes a request with an explicit same-field statement absent from recorded state. A holds every order after the base set of stop forms. N searches substrings. See the [decision](../../update-plan-agent-v44-Codex-2026-12-20.md) for combinations and rejected alternatives.
* [Order driver](orders44.py) and [records](orders.json.xz) cover 488 tasks per arm. Each record contains observed tool calls, arguments, state at communication and cart changes, outcomes, model request fingerprints and costs. The 96 inherited controls must reproduce the prior TRVJ results. There are also 136 new wording cases, 128 request contexts, 80 under time pressure and 48 controls with stored evidence or an already suitable cheap choice. The last 48 include 16 deliberately seeded valid facts. They test use of existing evidence. They do not measure extraction accuracy.
* [Totals](totals.csv), [format breakdown](formats.csv) and [decisions](decisions.csv) report effects in both directions. IDs are zero-based in the order emitted by `cases()`. The ledger contains B and QLRS in full and adverse or grade-changing differences for other arms. `before` and `after` in the totals count delivered stops followed by a question in the eight specified forms. `blocked` counts declines on the specified unresolved requests. `target` is the simulator's raw correct count. `new_wrong` counts moves into wrong purchases including those after a prohibited follow-up was removed. Resource differences are signed totals. A zero change index means no model request difference. A shorter sequence is a difference. Simulated responses are generated afresh for each run.
* [Opposite preferences](twins.csv) and [extra controls](twins.json.xz) align 36 pairs with equal observable histories and opposite hidden targets. Another 12 pairs use the same request with and without a recorded fact. The [state and duty driver](fields44.py) isolates 512 state and 384 duty checks per arm. See [records](fields.json.xz) and [summary](signals.csv). Dispatch reaches a recording stub. Basket eligibility and refresh are controlled here. No payment, stock confirmation or actual delivery receipt is inferred from this fixture.
* [Resequencing](visits.json) checks 16 isolated tasks against 80 forward, reverse, interleaved and repeated visits per tested program. [Independent follow-up](confirm44.py) also branches at a known event on 56 cases, with four policies and fresh model requests. [Outcomes](probe.csv) and [records](probe.json.xz) isolate consequences of ideal recognition. These interventions have access to the experimental event and cannot establish classifier quality.
* [Replay](replay.csv) compares 48 prior groups. [All records](other-QLRS.json.xz) retain the historical driver's inner labels. [Changes](changes.csv) list every difference, including 24 cases already in the 488. [Remaining failures](residual.csv) starts with v43's 173 misses. [Basket results](basket.csv) regroup the [existing 1,680 trials](../v39-plan/after-v38/purchase.csv) after checking equality of every basket group. These groups have overlapping views and cannot be summed as independent games.
* [Visible interactions](visible.csv) join the actual reply hashes, positions and categories. [Nine worlds](worlds.csv) count mentions independently from decisions. The driver places each visible reply in a clean carrier, with an explicit one-item request, to measure potential recognition. It does not run other agents, reconstruct hidden demands or establish a competition score.
* [Prompt fingerprints](prompts.csv) and [repeat pairs](repeated.csv) match the same race, world, task and whitespace-normalized question. Each further episode is compared to the first seen. The signature comparison uses the same item phrase and sorted topic list on recognizable templates and omits identical prompts. It is a second view, which may overlap the exact comparisons. No repeated identical prompt appeared within a trajectory under this definition.
* [Inherited checks](inherited-QLRS.json) use the original expectations, including the three recorded strict history mismatches. An exploratory QLR run passed 240 ordinary groups and failed the uneven order of `store/combined/pending` in `sequence` once. Three fresh QLR repeats passed that group. The cause was not established. QLRS passed the group in its normal run. The exploratory run is excluded from evidence for the selected program.

The v43 check has 221 direct matches and 20 comparisons with source positions removed. On QLRS the inherited driver reports 219 direct and 22 such comparisons. The first verification attempt assumed an identical set of 20 and failed. We reran [paths25](delta-paths25.json.xz) and [paths26](delta-paths26.json.xz) on both versions. The [line check](locations44.py) verifies the original digests, all non-line fields and the entire ordered source text of executed lines after excluding only the new question test in 12 records and the new purchase test in 11 per group. These are expected extra guard evaluations and line shifts. All callers and call counts match. The static comparison and the 32-part history complete the 243 groups.

## Reproduction

Use Python 3.12 with assertions enabled in the private repository at this decision commit. The first two commands below read the stored records. Run regeneration only in a disposable checkout. A later live peer inventory can differ. The authorized-model list used by the build is retained in the release directory.

```sh
set -e
P=forks/fork_5/analysis/v44-plan
python3 -IB forks/fork_5/analysis/v43/verify.py
python3 -IB "$P/verify44.py"
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
python3 -IB "$P/trial44.py" --record
python3 -IB "$P/map44.py"
python3 -IB "$P/orders44.py" "$D"
python3 -IB "$P/fields44.py"
python3 -IB "$P/twins44.py" "$D"
python3 -IB "$P/confirm44.py" "$D"
python3 -IB "$P/visible44.py" "$D"
python3 -IB "$P/repeat44.py" "$D"
python3 -IB "$P/replay44.py" "$D" QLRS
python3 -IB "$P/legacy44.py" QLRS
python3 -IB "$P/locations44.py"
python3 -IB "$P/verify44.py" --record
python3 -IB "$P/verify44.py"
```
