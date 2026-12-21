# fork_2 v90 implementation evidence

21 December 2026 in Berlin · [Approved scope](../../update-plan-agent-v90-Codex-2026-12-21.md) · [Build record](../../build-log-agent-v90-Codex.md) · [Validation](validation-Codex.json)

## Identity and independent checks

[Source reconstruction](implement-Codex.py) checks 101 tracked inputs at decision `aa11a73a31262da8c7e3659ac6a7a85bfd48e665`. Both approved orders produce identical code. Independently removing two branches and expanding one private record-list alias restores every v89 byte. The expanded syntax trees agree outside the body of `note_reply`. The [annotation checks](../v90-plan/annotation-Codex.json) cover 40 annotation sites, 2,123 non-module code streams, resolved types and the public signature. Internal annotation text and the private module dictionary change. Discovery, prompts, tool dispatch, receipt handling and stock recovery keep their existing code.

The [installed common build](development-Codex.json) agrees with the separate scratch build after accounting for the path. Both compare 148 paths. The [team report](team-Codex.txt) has 166 peers, zero additional overlap and 354 of 354 valid public matches. Against the previous report there are five new numbered peers in fork_4 and fork_5 and one more source paragraph. The reference inventory was measured during concurrent work using the peer versions at `5fd4420f1de4c82d520db76c185463fad4d1870d`. Later changes to sibling distributions can change the inventory. Keep comparison inputs fixed when reproducing hashes.

## Behavioral evidence

* The [focused runs](focus-Codex.sh) reproduce the approved field, scope, coastal, other, product, cart and price comparisons, including their compressed observations. The [plan review](../v90-plan/README.md) distinguishes actions from internal differences. The six retained families include edit, interruption, dialogue, weaving, hardware, quantity, spelling and orchard controls.
* [71 raw digests](observations-Codex.json) cover the broader comparison. All 51 outcome groups and 27 decision traces agree, including 138 mixed, 74 stress and 14 minimal cases. Missing older source copies in the first scratch directory were restored from the frozen controls before rerunning the affected comparisons. The local store self-test used loopback. It passed 19 tests and 23 scenarios.
* [Historical reconciliation](history-Codex.py) covers 13 reports and all 470 executed statement locations within 96 instrumented cases. Every location moved and retained its statement. All 49 current local checks passed. Five older observations retain their prior failures, including the 38/42 legacy run with exit status one. The same 74 recorded episodes replayed 1,392 requests and 2,569 actions. No fresh model call was made.
* The [print studio](bench-results-Codex.md) gained 320 complete contracts with no lost success. It also exposed an incompatible substitution on both versions. Distinct test families overlap. These are execution and authorization comparisons using controlled inputs.

## Reproduction

Run in `private/oro` with CPython 3.12.15. The first three commands check committed evidence. The last rebuilds in a disposable checkout of this freeze with the original recordings, local loopback and the measured peer inventory. It runs the common distribution builder.

```sh
H=forks/fork_2/analysis/v90-build
python3 -IB "$H/implement-Codex.py"
python3 -IB "$H/bench-Codex.py" --archive
python3 -IB "$H/verify-Codex.py" --frozen
bash "$H/replay-Codex.sh"
```
