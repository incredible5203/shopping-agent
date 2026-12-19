# fork_4 v49 implementation and physical verification

December 19, 2026 · [Confirmed plan](../../update-plan-agent-v49-2026-12-19.md) · [Replay](replay.md) · [Checked manifest](out/verified.json) · [First public comparison](out/gate.json)

[Source](../../agent.py) at `be493ceb521bdc0c1a2564c6a4a9779b624ff8c4` and [distribution](../../dist/agent.py) reproduce AC from [frozen v48](../../agent_v48.py) at `037a1517d7f804326556d51cf0ee62e8b99d6041` and plan `682a5e5d7fcc60d70f76078943d44a30de785d81`. Both measure 899,342 bytes with SHA-256 `48425e45f86368336b87c63d1a5fde73f4db041f1f1529991c8fe08bb7e13dc6`. The strict limit leaves 657 usable bytes. All 44 earlier frozen triplets are checked.

## What changed

- A removes 528 optional spaces before parentheses at token boundaries. The [construction and tree checks](../v49-plan/replay.md#construct-isolated-alternatives) keep the parsed program, strings and prompts identical. Reject the transform on any tree difference.
- C spends 64 bytes in [CartGate.send_allowed](../../agent.py#L10304). For an occupied basket, US-cent request, permission question and no recorded charge, the existing tightly delimited second sentence now covers positive decimal rates, a spaced percent sign and an added handling surcharge. A zero rate, an included charge, an amount already recorded or a sentence about a product retains the existing checks. The net saving is 464 bytes.
- [Runtime.act](../../agent.py#L2207) uses the predicate before sending a question and binding approval. [HrCore.check_duties](../../agent.py#L18053) uses the same predicate for a clarification. Proposal generation, product ranking, the cart writer, message reserve, grant lifetime, dispatch, retry and refusal paths retain their prior logic. Return to the exact v48 bytes on a lost valid purchase, unexplained receipt difference or resource failure.

## Physical comparisons

Each of [source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) runs 191 jobs covering 146 retained families with 18,328 overlapping observations, 34 historical comparisons and [11 controls](out/controls-source.json). The 21 planning programs emit [36 records](out/panels-source.json) per path. An initial count of 30 omitted six outputs from the count. Both programs were checked again against the complete key set. Every payload matches the corresponding v49 planning result. Fourteen other comparisons and [570 held-cart cases](out/fresh-source.json) run per file.

[Ordinary replay](out/integrated-source.json) retains 331 orders, 88 justified refusals, 115 false refusals and six unfinished among 540 tasks. The 163 rejected-group repeats agree. [Direct hydration](out/history-source.json) retains 329 orders, 88 justified refusals, 117 false refusals and six unfinished, plus 38 unchanged repeats. The tasks overlap. [Saved requests](out/receipts-source.json) reproduce 65 of 74 episodes and 1,146 of 1,254 requests. Nine stop at the first differing request. No historical gain was measured.

[Three group repeats](out/repeat-group-3.json), [six runs of 153 challenges per file](out/repeat-checks.json) and [50 repetitions each of the reference, source and distribution](out/isolated-request.json) reproduce the expected decisions and wire records. See [timing and limits](out/timing.json) for two runs per path. Timing varies with machine load.

## Independent cases designed for the v49 hash

The [v48 control](out/independent49-base.json), [v49 source](out/independent49-source.json) and [v49 distribution](out/independent49-distribution.json) each run 1,275 cases. Filter kits in quantities of six, socket-compatible housings in pairs and braid by ten centimetres in quantities of nine exercise one to three lines, renamed tools, ordinary calls, partial, full and rejected groups. The probes check the prefix, held items, actual messages, approval, final calls and grading.

| Change from v48 per v49 file | Cases |
| --- | ---: |
| Previously credited purchase withheld before an unsupported question | 150 |
| Previously unfinished, now stopped before sending | 75 |
| Identical | 1,050 |

Each of five added expressions accounts for 45 stops. These synthetic questions contradict the recorded basket. The 150 lost simulator credits are a cost of blocking those questions. None earns justified-refusal credit. This panel is separate from the 540 ordinary tasks and overlaps earlier development mechanisms.

Open cases include a missing or malformed response step, replayed approval, unrecognized fee language, a selected pack changed only in prose, and a cheaper alternative learned after approval. Existing checks still stop the tested unit and link changes, cancellation, pending payment and exhausted action budget. A local replay cannot establish the rate of any of these events in a race.

**Hold release.** The first comparison passed against 473 peers. A separate public check on committed bytes is required for the archive. No paid evaluation, sealed practice, registration or submission.
