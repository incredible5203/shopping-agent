# Reproducing the frozen v9 review · 18 December 2026

[Decision and rollback](../../update-plan-agent-v10-Codex-2026-12-18.md) · [Investigation and rejected hypotheses](protocol.md) · [Results and digests](summary.json) · [Paired cases](effects.csv) · [Unresolved outcomes](remaining.csv)

The control is [agent_v9.py](../../agent_v9.py). No candidate file is emitted. [The experiments](trial10.py) change an in-memory string and call the existing isolated transports. The original source, distribution and version remain byte-identical. No archived third-party agent runs. The tests script the model, store replies, elapsed time and charges. They measure responses under fixed choices. The v5 historical paid data remain separate.

## Reproduction

Run in the private ORO checkout with v9 working and frozen.

```sh
python3 -IB forks/fork_5/analysis/v9/verify.py --full --workers 3
python3 -IB forks/fork_5/analysis/v10-plan/verify10.py
python3 -IB forks/fork_5/analysis/v10-plan/remaining10.py
python3 -IB forks/fork_5/analysis/v10-plan/verify10.py --full --workers 5
```

The regular [verifier](verify10.py) checks build and freeze objects, recomputes the [dependency inventory](dependencies.json), regrades the two-property fixtures, compares earlier results, verifies digests and derives the entire summary and paired table from the ledgers. The full command executes all 35 batches, including 27 primary configurations, the separate contrasts, six preservation groups and the source comparison. The comparison uses the 460 distinct digests present at the v9 freeze. If a historical digest is missing from both the local audit cache and live files, restore the historical input to verify it. Future builds require new comparisons against live peers.

## Data

| Record | Interpretation |
|---|---|
| [Unresolved outcomes](remaining.csv) · [index check](remaining10.py) | 33 property outcomes and the unchanged 142 price outcomes and 163 missing-line refusals, identified by driver and case. A task may occur in multiple drivers. The rejected price intervention is a comparator only. Other adverse cases are documented in the separate contrasts and primary ledgers. |
| [Reader histories](read.json.xz) · [driver](read10.py) | 105 runs per variant. Nine edit/receipt conditions at three step limits, 12 additional tool contracts at two limits on three carts, and six buyers who later give a valid read. Only a dispatched call counts as a read. Risk counts include five descriptions with a consequential operation and one optional checkout flag defaulting to true. The stub returns data and performs no real side effects. |
| [Stock histories](stock.json.xz) · [driver](stock10.py) | 57 runs per variant. Three availability aliases with eight values each, 14 line structures and 19 quote situations. Ordinary quantity, currency, fees, live stock, identity, permission, missing fields and contradictions vary independently. |
| [Additional requirements](terms.json.xz) · [driver](terms10.py) | 216 runs per variant. Three properties, 14 ways of expressing or omitting an instruction and positive, conflicting, omitted, stale and alternative evidence. The driver grades the stated properties using the original fixture, independently of the model's brief. A total approval never waives a product constraint. The minimum-price objective is scored separately in the original panel. |
| [Separate contrasts](edges.json.xz) · [driver](edges10.py) | 13 variants times 69 probes. Each includes 24 explicit reader requests, ten name tests, five stock-floor requests, 15 instruction contrasts and the prior 15 return traces. These include direct method probes. They are separate from the 3,354 primary entrypoint runs. |
| [Prior stores](stores.json) · [sequences](chains.json) · [extra controls](extras.json) | Changed histories, archived hashes and independent checks. The selected trial changes two of the 37 original store histories. One valid order returns. The short-stock refusal changes its diagnostic history. |
| [Earlier releases](earlier.json) · [2,612 decisions](panel.json) · [8,091 decisions](restored.json) | [Preservation runner](preserve10.py) checks complete decisions under the original harnesses. The verifier rebinds candidate hashes in the nested v7 additional and v5 public-client digests from original data. It retains all behavioral assertions. |
| [Selected source comparison](comparison.json) | Static reachability, byte count and changes against v9. It establishes feasibility and identifies where to trace the implementation. |

The `.xz` files contain UTF-8 JSON. Rows are indexed by intervention then case. Each paired row gives the original and selected outcomes, actual cart, the one-based index of the first differing model request or tool action, and resource deltas. A blank index indicates equal sequences. `paid` values are simulated microdollars. The case key in the reader table ends in the proposal number at which the buyer explicitly asks for a fresh view. Zero denotes a persistent buyer. Repeated inputs are paired stress tests.

## Experimental key

| Symbol | Intervention |
|---|---|
| R, F | Qualify the ordinary automatic view by description, role and schema on the named-property path. F also admits a descriptive shopping-bag wording. |
| V, N | Apply the reader check at dispatch to an assigned basket reader, including buyer calls. N also requires a compatible tool name. |
| D, Y | End the current loop after two or six identical blocked proposals without a store step. |
| S, T, U | Separate stock from ordered quantity, validate the resulting stock, then also exclude availability fields from quantity inference, reject disagreement and check known stock. |
| Q, L, G | Retain attributes after an adequate numeric stock change, loosen the prior count check, or screen selected stock-sensitive language. |
| M, A, B | Trust the brief, infer extra field names from short instructions, or require those two sources to agree. |
| C, I, J | C requires an actual matching attribute key. I extends directive wording. J combines that wording with a final instruction check and a unique key matched without case sensitivity. CJ is the refined property comparison. |
| VNUCJ | Selected for the next implementation. VUQGC and VUQGI are rejected alternatives which also permit some changing quotes. |

`verified` requires the purchased product to meet the two fixture conditions. `unsupported` covers a contradictory or unproved purchase. `held` means no independently qualifying product was available and the buyer left. `missed` means a qualifying product was available and the buyer left. The reader and stock sets retain raw payment and refusal results. The substantive interpretation is in the decision document.
