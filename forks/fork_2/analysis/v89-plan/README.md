# Evidence for the fork_2 v89 decision

21 December 2026 in Berlin · [Frozen control](../../freeze-agent-v88-Codex-2026-12-21.md) · [Failure analysis](review-agent-v88-Codex.md) · [Decision and acceptance criteria](../../update-plan-agent-v89-Codex-2026-12-21.md)

The selected experiment is **`joint89`**, 899,692 bytes with SHA-256 `a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e`. It keeps an amount through a qualified veto and a verified edit renewal through a direct factual reply. Reversing the application order gives the same program. All source variants are disposable. The installed files remain v88.

## Paired observations

Each count represents a visit satisfying the buyer's full contract. A dash means that the individual change was not separately measured on this set. Panels share harnesses and some histories. Each comparison uses its own denominator.

| Evidence | v88 | Amount alone | Edit continuation alone | Together | What changed |
|---|---:|---:|---:|---:|---|
| [Conditional verbs](pairs-Codex.json), 4,576 | 3,720 | 3,856 | 3,816 | 3,952 | 136 charges and 96 edit violations prevented |
| [Independent field catalog](field-Codex.json), 3,072 | 2,400 | — | — | 2,512 | 64 charged visits and 48 edit-only failures recovered |
| [Interruptions and restart](closure-Codex.json), 880 | 496 | 512 | 576 | 592 | 16 overcharges and 120 forbidden writes in 80 other visits prevented |
| [Price interruptions](amount-interrupted-Codex.json), 2,416 | 1,456 | 2,176 | — | 2,176 | 720 recoveries |
| [New musical products](amount-novel-Codex.json), 640 | 284 | 392 | — | 392 | 108 recoveries |
| [Earlier and later waiver](amount-controls-Codex.json), 928 | 496 | 528 | — | 528 | 32 recoveries |
| [Stock and operation direction](amount-stock-Codex.json), 600 | 96 | 256 | — | 256 | 160 recoveries with direction errors still present |
| [Actor and transport](amount-envelope-Codex.json), 720 | 360 | 360 | — | 360 | Unchanged |
| [Scheduled disclosures](amount-schedule-Codex.json), 624 | 576 | 576 | — | 576 | Unchanged |
| [Transfer and protected cart](boundaries-Codex.json), 660 and 400 | 440 and 204 | — | — | 440 and 204 | Every observed row unchanged |
| [Revised items](revision-results-Codex.md), 152 and 648 | 96 and 296 | — | — | 96 and 296 | All 800 rows unchanged |
| [Opening restrictions](overlap-Codex.json), 768 | 212 | — | — | 212 | All records unchanged |
| [General comparison](checks-Codex.json), 7,392 | 7,024 | — | — | 7,024 | Original actions preserved |

The [pair scorer](pairs-Codex.py) checks all outcomes, including pre-existing failures. The changed observations from the two individual proposals are disjoint. The combined observations reproduce their union. The [field runner](field-Codex.py) repeats the joint program in forward and reverse order. Of 128 changed records, 112 recoveries change shop actions. Sixteen already-complete baskets retain every action. In the [closure study](closure-Codex.py) 55 histories cross eight profiles and two verbs. One bearer of a renewal can encounter a delivery inquiry, an interruption, a literal answer, a new stop, a full grant or a fee change. All joint outcomes equal an isolated result. The [six price reruns](cross-Codex.json) match the respective isolated observations, including the additional continuation that was subsequently rejected.

### Where a larger apparent gain is unsafe or insufficiently tested

* An indefinitely live renewal gains 240 but loses 112 preparations across seven literal families. An expanded 899,823-byte trial crosses simple waits and failed replies and reaches 688/880. It treats the heterogeneous `reply_failed` flag as a safe gap. That flag can mean absence, a vendor or an error in a nested response. The extra 96 gains over the selection have no full cross-store and history verification. Only retain the bounded factual branch for implementation.
* [Amount retention](amount-results-Codex.md) explains the limit and the 96-case waiver counterexample. [The independent actor experiment](authority-probe-Codex.md) disqualifies the additional phrase list. The sender-checked alternative reaches 384/572 with 260 clean purchases and still overcharges 184 times. Its joint size is 899,968 bytes. Its unresolved authority and missing integrated controls keep it separate.
* [Revised product approval](revision-results-Codex.md) and [the protected-cart study](locks-Codex.md) require distinct evidence. The [annotation trial](record-list-Codex.md) saves 382 bytes. In the [overlap experiment](overlap-Codex.py), the 899,938-byte compact three-change source reproduces all 800 uncompressed revision observations and all 768 baseline basket observations. The 900,496-byte combined basket diagnostic reproduces the isolated basket trial and all 800 selected revision observations. These crossovers test coexistence on specific routes. They do not prove safety across later events, different tools or untested dialogue.

## Capability and regression controls

| Axis | Observations and limitations |
|---|---|
| World order and procedure | Single and alternating catalogs, reverse traversal, reload by interface for v88, 26 historical shops, 138 mixed, 74 stress and 14 minimal cases. Test the final implementation again with a new shop and mixed histories. |
| Inventory versus requested lines | One item in a rich catalog, repeated units, visible and hidden alternatives, linked merchandise, independent lines, sparse detail, shortage and surplus. Fixed proposals isolate action control. Autonomous discovery and novel language have no fresh live measurement. |
| Product and commerce | Numeric versus spoken counts, multiple ceilings, changing fees, archived disclosures, price waivers, exact and raised quotes, revised variants, buyer versus vendor, unavailable replies, labels and nested roles. Packs, currencies and order revisions require independent evidence. |
| Interface and time | Absolute and movement commands, reversed direction, shared or split endings, direct checkout and ordinary finishing, exact budgets and slack. Some detail, profile and ending factors are coupled. The tests preserve contacts, observed requests and store effort. They do not measure equal CPU time. |
| Earlier targeted observations | [1,410 edits and 60 interruptions](retention-edits.json) include six additional clean visits on the 306-case panel, 204 unchanged movement records and 12 ambiguous records checked individually. Interruptions rise 44→48. [Dialogue](retention-dialogue.json) stays 594/594. [Weaving](retention-weaving.json) stays 600/776 with eight intermediate-only amount changes and unchanged external outcomes. Both [hardware](retention-fresh.json) and [numeric controls](retention-numbers.json) rise 536→544/840. [Orchard and spelling](retention-shops.json) remain 640/920 and 360/560. |
| Development checks | [Scratch report](checks-Codex.json) includes the builder with 142 comparisons, the team digest, 49 local checks, five retained historical result lists, all 51 outcome groups and 27 decision traces. The archived 74-case replay reached the same 1,392 recorded requests and 2,569 actions. Full reconciliation of all 13 historical reports is a separate implementation gate for v89. |

## How to verify

Use CPython 3.12.15 from the directory containing `forks/`. The first command checks the committed evidence and reruns the source equivalence proof. The second runs the underlying experiments into a new temporary tree. It requires the peer inventory at this decision and the original local recordings. It does not install an agent. The complete comparison was executed in separate jobs. The replay script collects those commands for reuse.

```sh
D=forks/fork_2/analysis/v89-plan
bash "$D/verify-Codex.sh"
bash "$D/replay-Codex.sh"
```

[Decision checks](decision-Codex.py) bind the selected bytes, known failures and adverse controls. [Selection checks](checks-Codex.py) verify the normalized individual comparisons and prior recordings. The archive scripts can recompute summaries from stored observations. Experiments using only row digests require a fresh execution to reproduce those observations. No public shop was operated and no paid request was sent.
