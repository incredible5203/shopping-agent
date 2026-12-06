# Pin attempts and qualifying observations

On December 6, 2026 the user requested pinning the three submitted primary
versions. The installed CLI was used with the exact UUID/hotkey mapping in the
[original submission ledger](../ledger.json). No candidate was resubmitted,
unpinned, changed or promoted.

## Directly observed outcome

All three network-enabled pin calls returned exit 1 and HTTP 400:
`Cannot pin: below_threshold`. No pin succeeded. The first sandboxed hot1
attempt failed at DNS resolution before any HTTP response; the network-enabled
calls subsequently reached the server. [CLI attempt record](pin-attempts.json)
preserves these outcomes without inventing exact attempt timestamps.

The public race snapshot at **2026-12-06 18:56:33 UTC** identified suite 160,
race 46, status `QUALIFYING_OPEN`, threshold **0.55**, and
`qualifying_closes_at = 2026-12-06T19:00:00` as returned by the API.
The [full race snapshot](pin-followup-current-race.json) preserves its original
field values and timestamp formatting.

| Agent/hotkey | Public state | Qualifying final_score | Saved pin | Effective race candidate | Pin-disabled reason |
|---|---|---:|---|---|---|
| free/hot1 | ELIGIBLE | 0.0 | null | null | below_threshold |
| win/hot2 | ELIGIBLE | 0.0 | null | null | below_threshold |
| mind/hot3 | ELIGIBLE | 0.0 | null | null | below_threshold |

Public version statuses were observed at approximately **18:56:03 UTC**;
authenticated `GET /v1/miner/agents` responses at **18:56:33 UTC** confirmed
`is_pinnable=false`, `is_selected_for_race=false`,
`selected_agent_version_id=null` and `racing_agent_version_id=null` for each
hotkey. The state label `ELIGIBLE` alone does not establish a score above the
race threshold. Each public response had `success_count=required_successes=2`,
`active_count=0`, `is_closed=true`, and `race_score=null`; evaluation success
counts are not task success rates or qualifying scores. No final race score
has been observed.

Authenticated responses also reported `can_submit=false` for all three hotkeys.
Their then-current `next_allowed_at` fields are preserved in those observations;
the earlier user-provided receipt times remain unchanged in the original ledger.

## Evidence files

- free: [public version status](pin-followup-status-06b15a8d-a3e6-7b9b-8000-30a38726712f.json), [authenticated selection](pin-followup-selection-hot1.json).
- win: [public version status](pin-followup-status-06b15a8f-5d86-7c97-8000-1191fc298807.json), [authenticated selection](pin-followup-selection-hot2.json).
- mind: [public version status](pin-followup-status-06b15a90-6e9f-76a1-8000-a4a644aeddb0.json), [authenticated selection](pin-followup-selection-hot3.json).

These are later observations; they do not overwrite the initial failed public
lookup or user receipts. Public statuses identify backend version number 1 for
each agent; that API counter is distinct from the local primary v19 identity.
The server upload hashes remain unverified.

## Selection semantics and next assessment

[Official ORO documentation](https://oroagents.com/docs/miners/dashboard)
and the installed SDK agree that pin explicitly selects a particular version.
Without a pin, the picker automatically selects the highest-scoring eligible
version on the hotkey that meets the qualifying threshold. Pin is therefore
not a universal prerequisite for entry. It cannot bypass the threshold, and
neither pinning nor auto-pick currently selects any of these three versions.
An explicit saved pin must be checked together with the effective race candidate;
a saved pin can later become ineffective. Selection changes also lock during
`QUALIFYING_CLOSED` and `RACE_RUNNING`.

The immediate blocker is the demonstrated below-threshold qualifying result,
not an omitted successful pin operation. The cause of the three zero scores
remains **unresolved**. These responses alone do not prove a model, billing,
runtime, interface or strategy defect. Inspect the released evaluation/action
and inference/error evidence for each exact UUID before assigning a cause.
Under the [user-owned update workflow](../../../submission-review-workflow.md),
compare any confirmed cause with the then-latest three reviews, code and plan,
retain already completed fixes as such, and submit the remaining proposed
changes for the user's consolidated plan. Anthony remains the designated
implementation/build/validation owner. No code change, provider-key change,
paid inference, repeated polling or new submission was performed here.
