# fork_4 v46 implementation and physical verification

December 19, 2026 · [Confirmed plan](../../update-plan-agent-v46-2026-12-19.md) · [Rebuild and verify](replay.md) · [Manifest](out/verified.json) · [First public gate](out/gate.json)

[Source](../../agent.py) at `a7ac59c5fa57b279718df5f68da6cd220f49c969` and [distribution](../../dist/agent.py) match AEDF reconstructed from [v45](../../agent_v45.py) with plan `8c2184d418937d749797790f57791ed9c9373edf`. Both measure 899,109 bytes, SHA-256 `8c0264d0e83bd7f2e1dc2c9402021e74621b3e01aa27b634c5de6b06c835f0ce`. Reducing indentation on 551 lines preserved the syntax tree and saved 1,102 bytes. The two behavioral edits consume 284 bytes together. Net savings are 818 bytes with 890 bytes usable below the strict limit. Verification includes all 41 prior frozen triplets.

## Changes and rollback

- [Runtime.act](../../agent.py#L2474) makes the delivered answer ineligible for a bound grant on a truthy outer error, exact false success or exact true truncation flag. Retain the delivery and message count. Preserve the existing grant check before purchase and the final order key. No new retry, customer contact or grant.
- [CartGate.send_allowed](../../agent.py#L10301) checks the supported US-cent payable statements in the approval question, including “The amount due is now” and “You will pay”. A mismatch with the supported basket claim suppresses transmission. A separate rule stops explicit additional US-cent delivery or shipping and percentage tax instructions in the covered position when no charge is recorded.
- Revert either wording check independently if an otherwise valid question is suppressed. Keep the delivery check independent of both. If the receipt contract changes, retest grant creation, cached replies and the final read before changing delivery handling. Restoring v45 loses all three protections. Any byte change requires another two-path evaluation.

## Results per file

[Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and [11 controls](out/controls-source.json). [Three runs of 153](out/stability-source.json) agree. [25 planning results](out/panels-source.json) reproduce AEDF across approval, wording, receipt lifetime, recovery, grouping, dispatch, interruption, route and proof controls. [570 earlier trials](out/fresh-source.json) and fourteen additional comparisons preserve the selected controls.

[Ordinary observation](out/integrated-source.json) preserves 329 correct orders, 88 justified refusals, 117 false refusals and six unfinished among 540 histories. All 163 rejected-group repeats agree. [Direct hydration](out/history-source.json) preserves 328, 88, 118 and six, plus 38 repeats. The modes overlap. [Archived requests](out/receipts-source.json) stop at first divergence. 65 of 74 finish exactly, nine stop, 1,146 of 1,254 requests are used. [Held baskets](out/housed-source.json), [150 other cases](out/unseen-source.json) and seven other continuity panels agree.

## Independent observation

The same 77 conditions on [v45](out/independent46-base.json), [source](out/independent46-source.json) and [distribution](out/independent46-distribution.json) each yield 1,155 observations. Cross one to three lines of tripod feet, threaded plates and lens cloth by metre with quantities 2, 3 and 5, product ties and cheaper nonmatches. Exercise single reads, successful groups, partial delivery, rejected groups and renamed tools.

| Observation | Result on each v46 file relative to v45 |
| --- | --- |
| Unsupported amount or added charge | 150 messages suppressed before delivery. No order. |
| Outer error, failure, truncation or failed retry | 60 purchase attempts withheld after contact. |
| Remaining controls | 945 unchanged, including known limitations. |

These stops are unfinished and earn no justified-refusal credit. The panel becomes development evidence. Unknown nested flags, ambiguous delivery metadata, changed legacy descriptions and charge breakdowns that disagree with the recorded aggregate still need independent work. The separate recovery trial in the plan is excluded.

**Hold release.** The first public comparison passed against 467 peers. Require a second run on committed bytes for archival. No paid evaluation, sealed practice, registration or submission.
