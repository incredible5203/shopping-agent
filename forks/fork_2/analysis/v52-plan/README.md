# Cross-world evidence for the fork_2 v52 decision

December 19, 2026 in Berlin · [Coverage by format](coverage-Codex.md) · [Review of v51](review-agent-v51-Codex.md) · [Decision](../../update-plan-agent-v52-Codex-2026-12-19.md) · [Protocol](protocol-Codex.md) · [Audit](audit-Codex.json)

Use the [frozen v51](../../agent_v51.py) as the rollback point. All other sources here are reproducible experiments created in temporary directories. The selected trial is eligible for development only. No live model, real shop, new paid evaluation, competition entry or registered miner was changed.

## Reading the evidence

| Scope | Experiment and observations | How to interpret it |
|---|---|---|
| Historical outcomes | [Counter](field-Codex.py) and [strata](field-Codex.json) | Recount the 540 earlier simulated tasks and 180 v48 race attempts independently. The simulation table records task labels and the original verdict. `exposed` counts distinct aisles in the supplied fixture. `needed` counts requested categories. `3+` includes three. `paid_peer` counts successful SPAIN attempts. |
| Source integrity | [Generator](trials-Codex.py), [final manifest](sources-Codex.json), [first](first-sources-Codex.json) and [second](second-sources-Codex.json) experiments | `u51` is frozen v51. `room` saves spaces. `a` binds a veto. `b` handles the terminal local block. `ab` combines both. `base` is the older v35 matrix anchor. Both construction orders must agree. |
| Actual public entry | [Shop driver](stores-Codex.py), [first comparison](first-stores-Codex.json), [second comparison](second-stores-Codex.json), [final histories](stores-Codex.json) | The buyer, brief and model are scripted. The agent runs `agent_main`. The store applies every action. Combine `rows.u51` with an arm's changed rows by key. Each key is world, step limit, tax and reply. Each row has the expected lines, contact, actual call arguments, model roles, bill and outcome. Cost uses a fixed simulated price per request. No measured inference latency or paid score follows. |
| Reordered shops | [Sequence driver](rotation-Codex.py) and [80 matched histories](rotation-Codex.json) | Fresh and shared modules, homogeneous tasks, mixed tasks and reversed order. Cross renamed tools with familiar and replacement products. |
| Linked products | [Handoff driver](links-Codex.py) and [planning outcomes](links-Codex.json) | Start at a stipulated lookup result. Separate live, unresolved and inconsistent evidence. The two incorrect cache cases differ only in the external facts required to judge the result. |
| Internal state | [Trace driver](routes-Codex.py) and [callers, state, histories and negative controls](routes-Codex.json) | The observer repeats every recorded history without instrumentation. The interrupted guard tests observe the next decision only. A simulated continuation is no proof of eventual recovery. |
| Catalog and detail | [Catalog experiment](catalog-Codex.py) with [selection results](catalog-Codex.json), [fragment reader](fragments-Codex.py) with [order results](fragments-Codex.json) | Separate schema discovery from requests. The first experiment ends at basket planning. The second uses actual local cart calls. `bound` supplies the correct record scope externally to measure the value of that missing evidence. |
| Selection and dialogue | [Product driver](products-Codex.py) with [260 histories](products-Codex.json), [contact driver](questions-Codex.py) with [240 comparisons](questions-Codex.json) | Fully observed catalogs isolate suitability. The two orientations also move the challenged requirement between the first and last item when there are several. The question experiment scripts the first list and parsing. The next answer depends on the actual question. These two fixtures supply different amounts of information. |
| Receipt and authority | [Crossed tests](boundaries-Codex.py) and [outcomes](boundaries-Codex.json), [revision checks](rebind-Codex.py) and [16 checks per source](rebind-Codex.json) | `original` and `typed` vary one reader with or without a stipulated contract. `shop` also reruns the earlier unsafe shortcuts. The same charge can fail multiple policies. `notice` and `permission` are independent. |
| Preservation | [Controls](controls-Codex.py) and [per-panel digests](controls-Codex.json), [archive runner](archives-Codex.sh), [per-group checks](regression-Codex.py) and [results](regression-Codex.json) | Compare every arm on 12 retained studies against the previously recorded v51 decisions. Retain the original expectations, including historical safety failures. Reduce the archive and matrix reports only after matching the old groups, exceptions and individual change records. |
| Local acceptance | [Builder](build-Codex.json), [current and historical checks](gates-Codex.json), [decision audit](audit-Codex.py) and [verified result](audit-Codex.json) | Size, originality, protected logic, changed orders and release hold are checked separately. Approval for development conveys no permission to submit. |

The five public shop conditions are a single binder, three scarves, one bottle among unrelated goods, a binder with an adapter, and two bottles with an adapter and a scarf. They vary product quantities independently of how many categories the store displays. The study has one required total notice. Free-form questions, separate approval, missing products, refusal and amended prices have their own panels. Synthetic message counts and deliberately difficult replies do not predict the distribution of future races.

## Reproduction

Run from `private/oro` with Python 3.12 and the original Git history. The short check regenerates trial sources, validates the stored reports and verifies that the working and distributed sources still equal v51. Omit `--working` once the active version advances. The second command must exit unsuccessfully with the release message shown below.

```bash
P=forks/fork_2/analysis/v52-plan
python3 -IB "$P/audit-Codex.py" --working | cmp - "$P/audit-Codex.json"
python3 -IB "$P/audit-Codex.py" --release
```

Expected release message is `Unresolved payment and cart authority. Release blocked.`

[The full script](reproduce-Codex.sh) uses an unused directory, the original public and peer inventory and the offline recordings under `../../local-runs` or `ARCHIVES`. Later peer versions can change the builder record. Investigate inventory changes before accepting a new comparison. Use `bash forks/fork_2/analysis/v52-plan/reproduce-Codex.sh` to regenerate all reports. The component checks ran separately during this investigation. The recorded results came from their actual executions. One preliminary replay without the prepared bytecode cache stopped in the native transcript check. It supplied no success evidence. The final replay used the repository's checked-hash cache preparation and retained all first-divergence rules.
