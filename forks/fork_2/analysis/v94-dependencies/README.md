# Variable and feature audit for fork_2 v93

21 December 2026 in Berlin · [Current v94 decision](../../update-plan-agent-v94-Codex-2026-12-21.md) · [Failure analysis and dependency paths](review-Codex.md) · [Frozen source](../../agent_v93.py)

The installed agent remains v93. This review supersedes the selection recorded in the [original experiment](../v94-plan/README.md) at commit `b11fe37fa`. That directory remains the immutable reference for 84 inputs. The revised candidate is `linked94`. The source exists as a reproducible trial only. No paid inference, live order, submission or release took place.

## How to follow a variable

| Start with | What to follow |
|---|---|
| [State by key](state-Codex.tsv) | For each of 600 keys, follow statically attributed writers and readers, their feature areas, event counts in the v93 sample, line and column of direct operations and observed component access from other receivers. |
| [Function index](functions-Codex.tsv) | Start with a method or named scope. Follow parameters, assignments, reads, deletes, fields, callers, possible callees, other attribute roots and observed component access. Function definitions, lambda expressions, class bodies and the module occupy 1,449 rows. |
| [Compiled variables](variables-Codex.tsv.xz) | Decompress with `xz -dc`. Look up 18,919 scope and name combinations, including repeated spellings, parameters, local slots, cells, outer references, global names and compiler operations. |
| [Possible value origins](flow-Codex.json.xz) | For each read, follow the bytecode offset to candidate preceding stores, clears, parameters, enclosing scope or module lookup. `locations` supplies source coordinates. |
| [Conditional locals](conditional-Codex.tsv) | Compare assignment lines with the 91 checked loads across 35 scope and name combinations. [Instruction counts](locals-Codex.json) identify the paths tested. |
| [Observation records](trace-Codex.json.xz) | Look up `runs → program → transitions` for 37 examples per arm. Each write gives the key, operation, function, line, old and new values and selected branch inputs. The payment check records its result and state. [Component records](components-Codex.json) add the receiving class, calling function, line and event count. |
| [Complete index](graph-Codex.json.xz) | Query raw names, all attribute tokens, receiver resolution, alias candidates, source spans, outgoing and incoming calls and the inheritance order. |

Run these commands from `private/oro` with isolated CPython 3.12.15.

```sh
D=forks/fork_2/analysis/v94-dependencies
python3 -IB "$D/graph-Codex.py" pay_term
python3 -IB "$D/graph-Codex.py" Interview.note_reply
python3 -IB "$D/flow-Codex.py" active
python3 -IB "$D/graph-Codex.py" qty
xz -dc "$D/variables-Codex.tsv.xz" | grep 'Interview.note_reply@'
bash "$D/verify-Codex.sh" --history --installed
```

Omit `--installed` after moving the working source. Omit `--history` to check this review against the pinned historical files without repeating the previous rescoring suite. [Full replay](replay-Codex.sh) needs the historical recordings, local simulator, original checkout with 151 peer artifacts and build environment. It creates a temporary directory, regenerates variants, replays cases and compares the deterministic records. Elapsed times vary. The [archive checker](decision-Codex.py) also accepts `--raw DIRECTORY` with the regenerated comparison files. Use the original local fixtures only. The builder and replay tools require their normal local dependencies.

## What was measured

The [graph](graph-Codex.json) covers all 55,829 name and parameter sites and 14,178 attribute occurrences in the parsed file. There are 38 classes, 1,283 named functions including nested definitions, 127 lambda expressions, 6,330 candidate calls or references and 11,208 local slots. [Control flow](flow-Codex.json) covers 44,699 load operations across 2,127 code objects. It records 47,091 possible sources, including 1,695 loads with multiple alternatives. Reads include compiler saves and closure references. Static alternatives do not establish that both branches execute.

The [interleaved sample](trace-Codex.json) selects the first sorted case per script, a stride of 89 and three extra pending cases, with duplicates removed. It alternates 14 panels in one loaded module per program. All 704 rows per arm matched the original records with instrumentation and again in reverse order without it. The sample observed 291 of 304 v93 agent keys including construction. Only 120 were read through the monitored attribute path. The candidate adds `cart_rule`. The [six-panel comparison](mix-Codex.json) also matched 1,601 cases per arm in alternating, reversed and separately reloaded schedules. The [supporting classes](components-Codex.py) contributed another 210 observed keys out of 296. The two samples together touched 501 of 600 keys in v93. The 99 unobserved keys and untouched branches remain open coverage gaps.

The graph resolves direct self and component access, constant reflective names, execution wrappers, the initialization loop and simple aliases. It retains other receiver tokens with their lexical roots. The writer and reader columns count methods at statically attributed sites, including initialization and in-place changes. A zero there can coexist with observed access through a different receiver such as `item.qty`. Get events include probes for absent attributes. Set events exclude nested container mutations. Direct access through dictionaries can bypass the hooks. The [flow walker](flow-Codex.py) follows normal and exceptional predecessors conservatively. It does not evaluate conditions, follow arbitrary dynamic dispatch, reconstruct stack values after compiler saves, or infer the contents of every dictionary. An enclosing scope label is approximate for nested expressions sharing one line. The code object and offsets remain available. No complete path or live accuracy claim follows.

## Paired order outcomes

[Scored rows](orders-Codex.json) · [Row changes](orders-Codex.json.xz) · [Test contracts](../v94-plan/policy-Codex.md) · [Original isolated changes](../v94-plan/README.md)

| Panel | Visits | v93 correct | Original plan correct | Revised correct | Revised unauthorized payments | Revised forbidden edits | Missed purchases |
|---|---:|---:|---:|---:|---:|---:|---:|
| Water | 3,168 | 2,080 | 3,104 | 3,104 | 64 | 0 | 0 |
| New follow-ups | 2,304 | 976 | 2,112 | 2,128 | 176 | 144 | 0 |
| Additional histories | 1,024 | 240 | 816 | 960 | 64 | 48 | 0 |
| Previous boundary | 1,536 | 1,360 | 1,520 | 1,520 | 0 | 0 | 16 |
| Recorders | 1,056 | 736 | 784 | 784 | 272 | 120 | 0 |
| Lamps | 2,400 | 2,208 | 2,208 | 2,208 | 192 | 0 | 0 |
| Paper | 4,160 | 4,096 | 4,096 | 4,096 | 64 | 0 | 0 |
| Studio | 2,544 | 2,208 | 2,208 | 2,208 | 168 | 96 | 64 |
| Field | 3,072 | 2,880 | 2,880 | 2,880 | 128 | 48 | 64 |
| Scope | 768 | 644 | 644 | 644 | 124 | 8 | 0 |
| Follow-up conversations | 480 | 448 | 448 | 448 | 32 | 0 | 0 |
| Currency | 576 | 576 | 576 | 576 | 0 | 0 | 0 |
| Equivalent wording | 352 | 352 | 352 | 352 | 0 | 0 | 0 |
| **Panel rows** | **23,440** | **18,804** | **21,748** | **21,908** | **1,284** | **464** | **144** |

Panels reuse scenario families and scripts. These are counts of controlled rows. Payment and edit failures can occur together. The final column counts an expected but absent payment. An incorrect charge, wrong receipt or wrong cart also fails the whole row. The three arms preserve 6,960 fully correct purchases. The original and revised plans gained 2,944 and another 160 complete outcomes respectively. The 160 come from 16 follow-ups and 144 additional histories. All other panels retain exact prior records. There were no lost correct rows or newly wrong outcome fields on either transition. The additional import alone reproduced every previous row.

## Replies after actual writes

The [new sequence](between-Codex.py) sends two messages, performs preparation, reads back the physical cart and only then delivers subsequent replies. Every one of the 2,688 starting checkpoints matched the target, ledger and observed cart with no pending write left. The uncertain path requires actual confirmation of the last edit. No payment authority is inferred from this confirmation.

| Trial on identical rows | Correct | Forbidden payments | Correct purchases | Gains over original plan | Lost |
|---|---:|---:|---:|---:|---:|
| v93 | 896 | 1,792 | 784 | — | — |
| Original plan | 1,904 | 784 | 784 | — | — |
| Additional import alone | 1,904 | 784 | 784 | 0 | 0 |
| Continue a current hold on unchanged instructions | 2,352 | 336 | 784 | 448 | 0 |
| Respect an explicit new wait | 2,016 | 672 | 784 | 112 | 0 |
| Both | 2,464 | 224 | 784 | 560 | 0 |
| Carry every earlier hold forward | 2,016 | 224 | 336 | 560 | 448 |

[Detailed results](between-Codex.json) show 280 gains on each ending path, on each quantity interface and on each tool arrangement. Empty, mixed and incomplete linked baskets gain 160 each. Complete baskets gain 80. The uncertain path gains 240 and the ordinary path gains 320. Sparse catalogs coincide with tighter budgets here. These changes cannot be attributed separately to catalog detail and available steps. Held movement cases supply the intended edit to the dispatch guard. They do not measure autonomous planning. No model generated the shopping brief or proposed sequence in these trials.

## Other checks and costs

* [Explicit delivery fees](conditions-Codex.json) and [cart rereads](read-Codex.json) demonstrate separate residuals. [Store-side changes](shift-Codex.json) produced 32 correct purchases and 96 correct refusals, with the old intermediate ledger still visible on all 96 changes.
* [Authority and price](cross-Codex.json) retain 8,056 prior records. [Other task families](survival-Codex.json) retain the original plan's deltas on 9,680 histories, including the same 96 changed recorder rows relative to the historical comparison. [Coastal equipment](coastal-Codex.json) stays at 2,064 of 2,160. Eight earlier retention files matched byte for byte. The [71 output checks](observations-Codex.json) preserve the broader 7,024 of 7,392 result after normalizing two program labels.
* [Build and replay](checks-Codex.json) checked 151 comparison artifacts, [team overlap](team-Codex.txt), 49 current local checks and five inherited incomplete groups. All 1,392 recorded requests matched across 74 historical episodes with 51 wins. The local simulator passed 23 of 23 scenarios. Historical recordings were reused only under matching prompts. See the [original limitations](../v93-build/validation-Codex.json).
* The 13 panels used 105,800 physical steps on v93 and 104,024 on both plans. Captured agent attempts rose from 130,559 to 134,963 to 135,283. Post-edit trials used 18,864 steps per program, with 18,920, 20,936 and 22,056 attempts. The revised trial produced no extra contact, local request, checkout dispatch or shop step on a paired visit. Internal vetoes still consume computing time.
* In [1,408 timed visits per program](timing-Codex.json), local wall medians were 4.569, 4.643 and 4.684 ms, with 95th percentiles of 7.330, 7.816 and 8.332 ms respectively. Some cases consumed the last step. Recheck timing under controlled load. These measurements include fixture overhead and exclude live inference, network delays and ranking effects. None of these panels estimates qualifying or main-race performance.
