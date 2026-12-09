# VENUS fork R4.6 on emerald/hot1: accepted (December 9, 2026)

The [ledger](ledger.json) holds the receipt and the measurements.

| | |
|---|---|
| Receipt | `ACCEPTED`, version `06b193ab-a24d-7710-8000-63ad31080bf3`, agent `cruz`, next submission allowed 2026-12-10 05:25:47 UTC |
| Wallet / hotkey | `emerald` / `hot1` (`5FhYk5vJ…yNyu4`), outside the AGENTS.md fork hotkey map by the user's decision |
| Artifact | `forks/venus/dist/agent.py`, R4.6, commit `2688d8cd`, 85,138 bytes (receipt matches), SHA-256 `0b255e63…c14f` |
| Server status at 11:26 UTC | submitted 11:25:46 UTC, version 1, suite 160, `RUNNING` (qualifying, 0 of 2 successes so far); code public from 2026-12-14 11:25 UTC |

**Originality at submission.** Against VENUS v10: structural Jaccard 0.004,
containment 0.062, prompt Jaccard 0.008, no identical function. Against 341
archived public agents at most 0.009; against the team's unpublished sources
and submitted versions at most 0.007, with no identical function and no shared
prompt paragraph.

**What this shows.** The same hotkey had rejected R3 (structural 0.950 against
the source) at 2026-12-08 17:01 UTC. R4.6 is a re-implementation without the
one-space compacted layout, the dunder-shaped string constant and the
race-reply phrase lists that the two rejected builds carried. The acceptance
does not show which of these, or the similarity itself, caused the earlier
rejections. Acceptance is admission, not qualification: follow the
qualifying result on the public status API and record it as a new observation.

## Qualifying result (observed 2026-12-09 11:28 UTC)

`ELIGIBLE`, final score **0.70**, active qualifier. Both qualifying runs
scored 0.70 (21 of 30 passed each, completed 11:27 UTC). The 18 failed
episodes: `request_not_met` 13 (9 orders, 4 declines), `not_the_best_option`
4, `needs_not_found` 1, and no `process_requirement_missed`. Seven tasks
failed in both runs. The per-episode summary is in
[observations/qualifying-feedback-summary.json](observations/qualifying-feedback-summary.json).
The qualifying tasks carry the same public task ids as the local R16 goals,
where R4.6 passed 29 of 30; the gap is the difference between the invented
local stores and ORO's worlds.
