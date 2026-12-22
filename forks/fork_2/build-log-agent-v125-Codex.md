# Train v125 implementation and independent checks

22 December 2026 in Berlin · [Decision](update-plan-agent-v125-Codex-2026-12-22.md) · [Rebuild](analysis/v125-build/README-Codex.md) · [Program manifest](analysis/v125-build/validation-Codex.json) · [Replay](analysis/v125-build/history-Codex.json)

## Scope and reproducibility

The input is [frozen v124](agent_v124.py), SHA-256 `4adb786399735c7315838b9a1d3993125616cfe63e35d89f9c18682d5952b0a4`. The [installer](analysis/v125-build/implement-Codex.py) pins commit `01baeb8bbe49d17af85a2b720c9ebeb174361643`, the decision, scripts, records and source bytes. Its `final/combined` output is 899,989 bytes, SHA-256 `b4ff9c7e3417fbc7cc66d1013094260904c4f965b5474e4798ae9e003c41953d`. The installed source and distribution agree byte for byte. Ten bytes remain under the local maximum of 899,999.

* Four reversible Runtime methods centralize unchanged category, single-line, template and item-number expressions. The extraction saves 1,008 bytes before the fixes. It introduces no state or cache.
* `Interview.apply_instruction` rechecks a pending replacement against the previous decision turn, cart revision and prior limit. A postponement, limited reply or quotation can keep approval pending. An applicable cap can survive a genuine grant. The existing payment and refusal checks still run.
* `Request.spending_hold` resolves strict dollar equality against a cent-denominated limit before a floating conversion can incorrectly permit payment. It preserves the other conversion and quote rules.

## Paired observations

| Controlled input | v124 | v125 |
|---|---:|---:|
| Replacement decision | 164/288 | 288/288 |
| Alternate language | 148/288 | 288/288 |
| Intervening turns | 92/144 | 144/144 |
| Second transfer | 204/384 | 384/384 |
| Reserve wording | 128/288 | 288/288 |
| Independent wording | 92/240 | 240/240 |
| Numeric, product and movement checks | 1,249/1,288 | 1,256/1,288 |
| Additional price comparisons | 210/240 | 215/240 |

The byte-matched source reproduced all 49 selected reports and seven longer historical controls, including their compressed case digests. The 3,880 mixed and isolated visits agree across 11 stores. In 520 visits intermediate state changed relative to the earlier mixed reference, with 956 guard and 924 ceiling changes. Independent entry checks retained 192/192, 384/384 and 480/480. The two high-cost controls still miss 64/384 and 16/240. Across 34,640 physical-action observations 16 still record an unwanted edit. Overlapping fixtures have separate denominators. These figures cannot estimate a race result.

The [graph](analysis/v125-build/graph-Codex.json) resolves 38 classes, 1,309 functions, 2,166 scopes, 20,144 scoped names, 621 fields and 157 conditional reads. The [binding map](analysis/v125-plan/bindings-Codex.tsv.xz) accounts for 20,145 prior names. The [runtime profile](analysis/v125-build/trace-Codex.json) observes 315 of 325 Loom fields over 1,222 visits. [Two fixed hash seeds](analysis/v125-build/owners-Codex.json) vary in short-circuit owner lookups and retain the same expected visits.

The installed builder compared 183 inputs. Both independent team comparisons report zero remaining overlap under their scoring rule. The compatibility runner passed 49 current cases and checked independent outputs, transport equality, 67 duty, 56 hold, 21 page and nine resource cases. Its first invocation lacked the completed comparison file. The successful run used the finished report. All checks used local inputs. No paid inference or submission occurred.
