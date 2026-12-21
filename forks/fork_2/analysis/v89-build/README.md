# fork_2 v89 implementation evidence

21 December 2026 in Berlin · [Approved scope](../../update-plan-agent-v89-Codex-2026-12-21.md) · [Build record](../../build-log-agent-v89-Codex.md) · [Checked results](validation-Codex.json)

## Identity and independent checks

[Source reconstruction](implement-Codex.py) hashes 87 tracked files from decision `bc5b1f2f44c7b063872b65825a06c3c625c3f761`. Both transformation orders produce identical code. A separate inverse restores every v88 byte. Removing just the body of `note_reply` from the two syntax trees leaves identical trees. No public entry, tool, discovery, model prompt or receipt code changed. The [common installed build](development-Codex.json) agrees with its scratch build after replacing the artifact path.

The two builders compared 143 paths. The [team report](team-Codex.txt) has 161 peer entries with zero extra overlap and all 354 public matches retained. Relative to v88, only the artifact hash and the additional fork_4 v70 row changed in that report. The live working tree advanced during testing. The measured peer snapshot is reproducible with fork_4 and fork_5 from `beef88b80` and the fork_5 distribution copied from its working source at that revision. The measured distributions were fork_4 `ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc` and fork_5 `1b421fc45aa15f6e573baecb15a74a84614dc8f204d5203ad82919f9bda417b3`. Reuse of parsed peer features was by content. A subsequent change to fork_4's distribution belongs to a later inventory.

## Evidence

* [Focused replays](focus-Codex.sh) reproduce every reviewed comparison and compressed record in the wording, field, closure, price, basket and combined revision experiments in [the plan](../v89-plan/README.md). Each family runs in its own directory. The 660 transfer and 400 protected-cart records are preserved, including previously failed cases. The revised-item and opening restrictions retain 800 and 768 observations respectively.
* Six retained reports cover 1,410 edit visits, 60 interruptions, 594 dialogue, 776 weaving, two 840 hardware sets, 920 orchard and 560 spelling observations. The [raw digests](observations-Codex.json) cover 71 files from the broader tests. All 51 outcome groups and 27 decision traces match, including 138 mixed, 74 stress and 14 minimal cases. Some panels overlap.
* The [historical comparison](history-Codex.py) reconciles 13 reports including 26 stores and mixed-order replay against the validated v88 run. It verifies all 470 executed statement locations within 96 instrumented cases, 374 of which moved. All 49 current local checks passed. The five older suites retain their previous failures, including the 38/42 legacy run with exit status one. The same 74 recorded episodes replayed 1,392 requests and 2,569 actions with identical results. No fresh model call was made.
* The independent [Tidelog test](tidelog-results-Codex.md) crosses six equipment profiles with two simultaneous ceilings, changes in authority, held units, refusal, sparse alternatives, events and mixed tool contracts. Alternating, reversed and fresh loads agree. Of 1,344 changed observations, 656 change internal state alone. All 688 changed public traces are recoveries. Sixteen unnecessary local repair prompts disappeared on recovered cancelled purchases with shortages. No extra contact or changed surviving prompt occurred. Supplied product, action and dialogue proposals isolate execution and authorization. They cannot establish autonomous discovery or live race performance.

## Reproduction

Run in `private/oro` with CPython 3.12.15. The first three commands check committed evidence. The last regenerates full results in a disposable checkout of this freeze using the measured peer snapshot above and the original local recordings. It runs the common distribution builder.

```sh
H=forks/fork_2/analysis/v89-build
python3 -IB "$H/implement-Codex.py"
python3 -IB "$H/tidelog-Codex.py" --archive
python3 -IB "$H/verify-Codex.py" --frozen
bash "$H/replay-Codex.sh"
```
