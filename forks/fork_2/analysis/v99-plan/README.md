# Reproduce the fork_2 v98 review and v99 experiments

21 December 2026 in Berlin · [Frozen control](../../freeze-agent-v98-Codex-2026-12-21.md) · [Study design](design-Codex.md) · [Mechanisms and evidence](review-Codex.md) · [Decision](../../update-plan-agent-v99-Codex-2026-12-21.md)

## Coverage and exclusions

| Axis | Tested evidence | What remains uncertain |
|---|---|---|
| World and order | 30 isolated store groups with 39,554 observations. The primary panel covers 22 groups. On 1,544 matched tasks compare grouped, interleaved and reverse-interleaved schedules for five programs. | The order experiment uses a sample. Store composition and any live race frequencies are unknown. |
| Inventory and request | Single-category and varied catalogs, held and empty carts, partial and linked orders, variants, colors, quantities, units, packs and accessories. The primary panel has one or two requested lines and one to five units. | Product count is distinct from catalog variety. No claim for unrestricted line counts, arbitrary pack equivalence or unseen languages. |
| Interface and process | Relative and exact quantity operations, set and movement tools, shared, split and double ending, direct and finishing, low and spare budgets, missing and corrected totals, fee increases and currency changes. | A different seller can use a field as notification, count or charge. Missing evidence is unresolved. |
| Dialogue | One to six replies, waiting, rewording, quotation, failed delivery, seller replies, approval, restated restriction, strict and inclusive bounds, later edit and release. | Generated phrases test mechanisms. Alternative phrasing remains open. The 1,216 additional visits challenge a discovered interaction and are exploratory. |
| Timing and cost | Store actions, quantities, contacts, requests, receipt, tracking, termination, earlier illegal writes and local attempts. The chronological set changes when editing becomes possible. | Internal attempts differ from dispatched calls. No live inference, official grader or spending measurement is involved. |

## Audit trail

* [The dependency inventory](state-Codex.tsv), [method map](functions-Codex.tsv), [name sites](variables-Codex.tsv.xz), [static graph](graph-Codex.json), [flow summary](flow-Codex.json), [observed access](trace-Codex.json) and [second run](repeat-Codex.json) refer to the numbered source. The extractor accounts for the private getattr spelling. A checked read is an inspection point.
* [The disjoint primary failures](residual-Codex.json) and [35 matched examples](first-Codex.json) include exact keys and control differences. The compressed companions retain observations. [Path comparisons](path-Codex.json) store the first changed reply and the later purchase decision for each selected example. The archive retains the complete traced calls.
* [Program definitions](trials-Codex.py) generate disposable sources under a fresh directory. [The contrast](contrast-Codex.json) records 13 programs, including the unchanged and rename-only controls. [The later challenge](challenge-Codex.json) compares ten. The complete input, control and observation differences are stored beside the summaries in .json.xz files. Per-arm order digests apply to the contrast. The first scoring attempt added a checkout counter absent from the field interface. Only the invalid extra key was removed. Original buyer instructions, required outcomes and store responses are unchanged.
* [Store comparison](screen-carry-Codex.json) checks the source on 30 groups in reverse key order where available. Hash-equal panels reuse checked control rows. Every changed observation stores its case, before and after results. The [full chronology](full-carry-Codex.json) reconstructs v98 from the previous complete trial deltas and verifies the input and result digest of each group against the independently run v98 artifact. Full runs also cover joint and narrow. [Retained checks](retained-carry-Codex.json) include 2,304 additional histories, 216 literal intervals and 304 quantity states.
* [Independent recount](verified-Codex.json) is derived from individual observations. It tests fault inclusion per visit, amounts, contacts, write differences, completion and step limits, including failures that stay failures. [Scratch gates](gates-Codex.json) bind the chosen bytes to peer, historical and current checks. The team report must complete before the dependent gate. A concurrent attempt saw an empty report and was discarded. The ordered run used a fresh output directory. Content-addressed public peer features were reused only for identical source hashes. The 49 current, 67 duty and 56 hold checks passed. The same five historical groups remain partial.

## Local reproduction

From private/oro at this decision commit, use isolated CPython 3.12 with assertions enabled and Git history available. The first command checks the committed evidence. The two queries illustrate individual state and variable lookups.

```sh
J=forks/fork_2/analysis/v99-plan
bash "$J/replay-Codex.sh" --check
python3 -IB "$J/index-Codex.py" Loom.cart_rule
python3 -IB "$J/index-Codex.py" --flow active
```

For a new experiment use `bash "$J/replay-Codex.sh"` in an isolated checkout with the same peer corpus and the local v24 regression archive. This regenerates evidence in the plan directory. Use a fresh scratch directory for each suite since partial result caches are local to the exact inputs. The comparison scripts use no live shop or inference endpoint. The original freeze is immutable. A different machine can produce different counts for the three allowed owner cache read sites. Investigate every other discrepancy, including changes to the peer set, before comparing results.
