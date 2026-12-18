# Evidence for the fork_5 v8 review · 18 December 2026

[Decision, implementation sequence and rollback](../../update-plan-agent-v9-Codex-2026-12-18.md) · [Study design and changes after counterexamples](protocol.md) · [Results](summary.json) · [Source analysis](dependencies.json)

The pinned agent is [v8](../../agent_v8.py). All interventions run on strings in an isolated offline runner. No trial is an artifact. Buyer replies, elapsed time and model charges are simulated. No archived third-party agent runs. The only shopping inference is scripted. Results cannot establish a race score, autonomous recovery, real latency or cost.

## Reproduction

Run in the private ORO checkout with v8 as the working version.

```sh
python3 -IB forks/fork_5/analysis/v8/verify.py --full
python3 -IB forks/fork_5/analysis/v9-plan/verify9.py
python3 -IB forks/fork_5/analysis/v9-plan/verify9.py --full --workers 6
```

[The verifier](verify9.py) checks Git objects, bytes, ledger hashes, proposal order, grades from the original shop, contact and tool limits, the previous typed rows, all outcome summaries and both difference tables. It also reproduces the static inventory, sequences, interaction tests, instructions and return traces. The full command repeats both source comparisons, earlier controls, the 8,091 decision comparison, 1,036 store entries and 27,006 new decision runs. Worker count changes only scheduling. The originality check uses the frozen peer hashes and the prior audit cache. If a historical digest has disappeared from both the cache and local peers, restore that exact input before comparing. The next build must check current peers independently.

## Reading the evidence

| Files | Unit of observation |
|---|---|
| [observe9.py](observe9.py), [dependencies.json](dependencies.json) | Frozen SHA, callers, source ranges, calls and shared state for 1,124 functions and 518 attribute names. A syntactic edge is a place to investigate. The traces establish the paths exercised. |
| [trial9.py](trial9.py), [comparison.json](comparison.json), [guarded-comparison.json](guarded-comparison.json) | Disposable source changes, digest, reachability and normalized comparison against the same 458 peer digests. The price trial passed the static checks and failed shopper requirements. |
| [panel9.py](panel9.py), [decision records](panel.csv.xz), [differences](effects.csv), [unresolved price cases](remaining.csv) | 78 configurations on the same 540 tasks. The difference table pairs v8 separately with HJKR and HJKRPVWG. The residual table covers the latter's full-menu, stopped and resumed cases, including all seven category-only failures. |
| [stores9.py](stores9.py), [entrypoint records](stores.json.xz), [store table](stores.csv) | 37 scripted stores through `agent_main` for each of 28 variants including v8. The archive retains tool arguments, receipts, contacts and model request digests. A payment alone says nothing about whether it met the request. |
| [chains9.py](chains9.py), [sequences](chains.json), [combine9.py](combine9.py), [interactions](combined.json) | Twenty-five two-edit histories with repeated gates, additional stock and category controls, then three bad first responses crossed with four continuations under ten variants. Four histories stop at controlled pending, cancelled, paused or late states. |
| [raw9.py](raw9.py), [instruction records](raw.json) | Eleven requests per variant. Nine have an additional requirement omitted from the brief. The other two retain it or omit it from the request entirely. Each failed purchase lacks supporting evidence for the additional requirement. |
| [diagnose9.py](diagnose9.py), [return traces](diagnosis.json) | Fifteen scenarios per variant. The paper examples explicitly contradict or satisfy the additional requirement. The stock controls record actual return values before and after the last quote. |
| [preserve9.py](preserve9.py), [preservation](preserved.json), [price control](guarded-preserved.json), [restore9.py](restore9.py), [prior panel](restored-panel.json) | The new tests supplement the v8 histories. A one-based first-change index of 1 means the first request or action diverged. Blank means equal. The decision table compares action names and also stores a digest of the complete exchange. The store table compares arguments as well. |

The full decision archive includes original and proposed products, all offered choices, the actual cart, requests and actions, consent, grade and cost. The `bad` column counts options violating the original line or minimum price. It can exceed the number of cases. `uncertain` is captured before the final gate. `reads` counts basket reads. `steps` includes other environment actions. `paid` is simulated microdollars for scripted model requests. Neither the decision driver nor its choice of proposals uses a paid model. Numeric limits in these fixtures are local to the supplied store. The agent must honor each actual world.

## Experimental key

| Symbol | Intervention |
|---|---|
| H, X | Follow unreliable ancestors to a cart group, or overreach into unrelated branches. |
| D, J | Detect negative statuses and typed duplicate quantities. D also duplicates the stock check. J keeps the original stock path. |
| K, R, Y | Retain unresolved history across an incremental edit, qualify a narrow acknowledgement for the existing read, or retain uncertainty even after a valid full replacement. R by itself marks only qualifying acknowledgements. |
| P, V, W | Suggest a verified cheaper choice, veto a dominated purchase, and allow visible price evidence to prompt further inspection while pages remain. The choice itself waits for coverage. |
| G, U, Z | Exclude specified raw restriction words, expand to lines without an explicit property, or rank without the normal property and intent checks. All three are counterexamples to a safe general ranking change. |
| HJKR | Selected for implementation. HJKRPVW and HJKRPVWG add rejected price behavior. HDKRPV and HDKRPVW retain the superseded D parser. |

| Driver | Initial evidence and choices |
|---|---|
| `history` | The previous v8 typed schedule with 540 eligible and 539 conflicting proposals. Compare every prior field except the renamed driver and variant. |
| `price` | One proposal per task. On the first shelf with two distinct eligible prices choose the next price above the minimum. Otherwise retain all minimum choices. Inspect the full menu and accept the suggested edit. |
| `ignore` | The 168 dearer proposals with full details. Repeat the original choice after advice. |
| `prefix`, `resume` | Inspect the first page and proposed products. After a page notice repeat immediately or read all remaining pages before reconsidering. These policies coincide if no notice is triggered. |
| `good`, `gap`, `lost` | The same 163 eligible multi-line proposals. Model an explicit success on each add, then mark the first acknowledgement stale, then also remove that line from the actual store. Each run starts in a fresh store. |

The panel invokes the real order and refusal dispatch paths after supplied choices. The separate store fixture exercises the complete entrypoint. A first-page study can show when a lower match was visible. Only the independent grader sees the full catalog for scoring. Repeated inputs are paired counterfactuals, never independent estimates of live error rates.
