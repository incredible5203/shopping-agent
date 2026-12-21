# fork_2 v91 implementation evidence

21 December 2026 in Berlin · [Approved scope](../../update-plan-agent-v91-Codex-2026-12-21.md) · [Build record](../../build-log-agent-v91-Codex.md) · [Validation](validation-Codex.json)

## Identity and technical checks

[Source reconstruction](implement-Codex.py) hashes 55 tracked inputs from decision `cf5ad1b6db7decb784a0facc6a9bef20abca4a0c`. Both transformation orders and the selected proposal produce the same bytes. Independently reversing the four behavior changes and expanding only the two new aliases restores frozen v90 exactly. The expanded syntax trees match outside the body of `note_reply`. The [alias comparison](../v91-plan/types-Codex.json) verifies 14 frozen sets and 37 sets of strings in addition to the 40 existing record-list annotations, with equal resolved types, public signatures, exports and compiled behavior for each compacted and expanded pair. There are 2,123 non-module code streams in the control and 2,124 in the proposal. The new sender test introduces a generator. Private annotation strings and bindings change.

The [installed common build](development-Codex.json) and isolated common build agree apart from the output path. Each compared 149 paths, including the new fork_4 v74. The [team report](team-Codex.txt) has 167 entries, zero additional overlap and 354 of 354 valid public matches. Before and after the checks, the 145 working, numbered and distribution files in sibling forks had the same hashes as revision `61b7a12984d051fccdb87dce70f38076c972dc8c`. Later sibling versions will change that inventory.

## Behavioral comparisons

* [The paired contract runs](contracts-Codex.json) reproduce every observed field of the frozen and selected programs on print, follow-up, scope and field histories. The [scorer](contracts-Codex.py) also rechecks the physical print receipts, changes, events and notices. Print checkout proposals increased from 3,392 to 3,742. Internal vetoes increased from 2,064 to 2,734. Actual checkout dispatches fell from 1,328 to 1,008. The same 12,748 external steps and 68 unavailable local model requests were recorded. This leaves extra internal decision work. No elapsed-time improvement was measured.
* [Focused replays](focus-Codex.sh) reproduce the nine price panels, eleven product and language comparisons, 2,160 coastal histories, 989 mixed visits across three schedules, and the alias checks. Each uses a separate output directory. The [retained comparisons](../v91-plan/retention-Codex.py) reproduce edit, interruption, dialogue, spelling, orchard, weaving, hardware and number-word controls. These groups overlap.
* The [71 raw digests](observations-Codex.json) have three differences from v90. Two are identical after restoring the old program label in result keys. The [third comparison](../v91-plan/panels-Codex.py) checks exactly 12 changed third-contact flags during waivers. All fourth grants, payments, receipts, contacts and unrelated fields agree. The 51 outcome groups and 27 traces retain their earlier outcomes, as do the mixed, stress and minimal controls. The local loopback store passed 19 tests and 23 scenarios.
* [Historical reconciliation](history-Codex.py) compares 13 reports against the previously validated v90 run. It verifies all 470 shifted statement locations within 96 instrumented cases. The 49 current local checks passed. Five older observations retain their earlier failures, including the legacy 38/42 result with exit status one. The same 74 recorded episodes replayed 1,392 requests and 2,569 actions with identical results. No paid inference was used.
* [The stationery comparison](paper-results-Codex.md) separates detail and capacity from action schema, tests an additional shop alone and interleaved, and gains 2,048 contracts with no loss of a successful purchase. There remain 480 failed visits. This evidence concerns controlled execution and authorization only.

## Reproduction

Run in `private/oro` with CPython 3.12.15. The first two commands reconstruct the proposal and verify the installed bytes and saved observations. The last runs the full comparison in a disposable checkout of this build with the same peers, local recordings and loopback. It invokes the distribution builder.

```sh
H=forks/fork_2/analysis/v91-build
python3 -IB "$H/implement-Codex.py"
python3 -IB "$H/verify-Codex.py" --installed
bash "$H/replay-Codex.sh"
```
