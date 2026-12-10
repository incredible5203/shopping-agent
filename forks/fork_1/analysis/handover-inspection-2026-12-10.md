# fork_1 handover inspection (December 10, 2026)

By Kevin's session, which takes over fork_1 under AGENTS.md (fork roles, as
changed in `5f73a3505`: the handover happens on the user's signal after a
Wesley commit).

## 1. The handover point

- **The commit.** `ddebc7998`, at 14:11 UTC, holds Wesley's
  [handover briefing](../../kevin-fork1-handover-briefing-2026-12-10.md). The
  user signalled the handover at about 14:12 UTC. fork_1's last build commit
  is `f83130cf2`.
- **The working tree** was clean at 14:12 UTC: no uncommitted or untracked
  file under `forks/`.
- **One correction to the briefing.** Its section 1 says the handover is not
  yet in force, because "it takes effect once fork_1's completed version is
  submitted". That was the rule of `7f3200e2a`. `5f73a3505` replaced it, so
  the handover is in force from the user's signal. The rest of the briefing
  stands.

## 2. What was verified

| Check | Result |
|---|---|
| Version file | `agent_v8.py`: 164,407 bytes, SHA-256 `165c112e…`, equal to `agent_v8.json` |
| Working source | `agent.py` and `dist/agent.py` are byte-identical to v8 |
| Gate (`build_fork.py`), rerun at handover | `ok: true`. Size, `agent_main`, no security fault, no identity finding, no team identity string, no explanatory text, similarity checks pass. Structural Jaccard is about 0.006-0.008 against VENUS, fork_2 and the team sources, with no identical function. |
| Offline checks | `budget` 7/7, `v7` 16/16, `costs` 12/12. `compat`, `interview`, `interview_deferred`, `values` and `interview_multi` exit 0 with no failure line. |
| No-cost smoke (scripted models, R16 worlds) | default 27/27; pacing shopper 27/27; text records with a confused shopper 30/30; 2-goal baskets 15/15; 3-goal baskets 10/10. No wrong order and no error. |
| Run-cost rules | Rule 3: one ceiling of $0.0377 with a cache-aware pre-call projection (R7.1); max episode $0.0360 in the replayed run29. Rule 4: refusals read as the validator reads them (since v5). |
| D33 projection | 30 qualifying tasks: $0.0139 × 30 + $0.20 (validator's share) = about $0.62 of $1.60. The race is bounded by the ceiling: 90 × $0.0377 + $0.60 is at most $4.00. |
| Partial orders | The code finish never orders a partial basket (V6-4) |

All of this is offline. It says nothing about real-model quality or race
worlds.

## 3. New evidence: the line's only race result

`cruz` (fork_1 v0, R4.6, version `06b193ab…`) raced in race 49. It finished
**rank 168 of 170, with a race score of 0.0333**, after qualifying at 0.70.
The episodes were harvested from the public feedback API at 14:18 UTC; raw
data are outside the repository, and the profile is in
[`race49_cruz_profile.json`](race49_cruz_profile.json).

| | Single item | Several items | All |
|---|---|---|---|
| `cruz` passed | **6/50 (12%)** | **0/124** | 6/180 |
| Field (12 agents) passed | 56% | 10.3% | 22.6% |
| `cruz` declined | 11 | **72** | 89 |

By world, `cruz` passed 0, 2 and 4 of 60 (`w-0e00…`, `w-823b…`, `w-9f10…`).
In `w-823b…`, 17 episodes show no parsed list row in any observation.

**Consequences.**
- **The qualifying world predicts nothing about the race for this line.** v0
  scored 22/30 on the replica, 0.70 in real qualifying and 0.033 in the race.
  v8's replica figures (23/30; baskets 14/24) are therefore no evidence of race
  performance either.
- **The root-cause rule points at these 174 failed race episodes first.**
  Before the next version is designed, establish why `cruz` declined 72 of
  124 multi-item episodes and passed 12% of single items. Possible reasons
  include race-world tool contracts, observation shapes, decline paths and
  process requirements. Then check whether v8's code still has each cause.

## 4. Open items for the author (Kevin)

1. **Submission of v8.**
   - **Timing.** Race 50 qualifying closes at 19:00 UTC today. `cruz` is not a
     race-50 qualifier, and emerald `hot1`'s cooldown has passed (next allowed
     05:25 UTC).
   - **The check.** The wallet and hotkey check (check, then recommend) is
     required before any upload. The coldkey `emerald` holds `cruz` (this
     line) on `hot1` and `train` (fork_2) on `hot2`.
   - **Who decides.** Submitting is the author's decision, and the upload is
     the user's.
2. **Root-cause analysis of `cruz`'s race-49 episodes**, at no cost, as
   above. It also feeds fork_2's H1 analysis, because process requirements
   were 71 of `cruz`'s 174 failures.
3. **Paid budget for fork_1.** None is set. Wesley's runs 26-30 cost $1.661.
4. **Wesley's open causes** (briefing section 3) stay in scope:
   - questions going to the wrong item or property;
   - requirements written under a property the store does not use;
   - shelf silence;
   - the reading's share of the budget.

   They are replica-derived. The race evidence above ranks them, and may
   outrank them.
5. **The raw race-47/48 feedback** used by `analysis/race48/pacing_forms.py`
   lives in another session's `/tmp` folder and can disappear. Race 49 raw
   data are kept durably under `/work/_tensor/oro/harvest/race49-2026-12-10/`.
