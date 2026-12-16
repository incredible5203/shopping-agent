# fork_3 v5 on ridge/hot1 · Eliminated in race 55

**December 16, 2026.** [me v2 scored 0.2389 in race 55](../../../forks/fork_3/analysis/race55/results-race55.md)
and was eliminated. The [race 55 readout](../../../forks/fork_3/analysis/race55/readout-race55-v5.md)
records 43/180 passes, two below the substitute control. No validator budget stop, order after a
refused write or standing refusal was observed. R13a had no multi-line opportunity. V5 declined 14
of 28 inferred long tasks and passed 4 of 14 runs with a checkout refusal. No race stop rule fired.

The submission and qualifying history follows.

## The submission (recorded at 11:52 UTC)

| | |
|---|---|
| Receipt | version **`06b21289-8008-77b2-8000-49da91954453`**, agent **`me`** (its version 2), submitted **2026-12-15 11:46:32 UTC** by the user; next submission allowed about **2026-12-16 05:46 UTC** (18 hours) |
| A second submit | the user's paste of 11:48 UTC shows the same command refused with "Cooldown active. Please wait 64659 seconds": 141 seconds after the accepted upload, so the cooldown is this version's. It shows the CLI saw `forks/fork_3/agent_v5.py (890,562 bytes)` and `connected=openrouter, default=openrouter`. **The accepted upload's own output was not pasted**; that it carried the same file is inferred from the timing and the paste, and is to be confirmed from the user's terminal |
| Server status, 11:52 UTC | **`ELIGIBLE`**, final score **0.85** (2 of 2 qualifying successes), **active qualifier**. Code hidden until 2026-12-20 11:46:32 UTC |
| Race | **Race 55**: `me` v2 is among its qualifiers (`SCORED`, 0.85), beside XING v2 (incumbent) and fork_2 v18 (`train` v5). Qualifying closes at 19:00 UTC |

**Qualifying** (`/v1/public/agent-versions/{id}/problems`): 51 of 60 passed (0.8333 and 0.8667 on the two validators).
Failed: `t-20fcb00ff0` (dining set) twice, `t-3254025544` (cola, pack type) twice, `t-fc0b16b797` (glasses,
decline-correct) twice, `t-a9bf915ffc` (sweatshirt, sleeves "not short"), `t-fa3dff6e42`, `t-3553587b35` once each. The
known weaknesses (the interview's reach and the cart judge), not v5's changes.

**Race 55 plan at submission.** No local paid run on the account behind the run keys while race 55 runs. After the race: the registered
readout ([`preregistration-race55-v5.md`](../../../forks/fork_3/analysis/race55/preregistration-race55-v5.md)).

## The check before the upload

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding checks and the staging, as written before the upload. **This session made no upload.**

**The user's decision** (translated): "When v5 is complete, submit v5 to race 55." The upload needs the wallet's
signature, so the user runs it (section 7).

| | |
|---|---|
| Candidate | [`forks/fork_3/agent_v5.py`](../../../forks/fork_3/agent_v5.py): 890,562 bytes, SHA-256 `e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5`. Built in `841ffd633`; frozen by `build_fork.py --freeze` (gate ok; its record names `cae16e060`, the HEAD then, with the same source bytes) |
| Line | fork_3, the fork of XING v2 (`06b1adc2-…`, public since 2026-12-14 01:18:06 UTC). Its second submission, after v0; v4 was frozen and never uploaded |
| Proposed | wallet `ridge`, hotkey **`hot1`** (`5DyK2Je5or1kAKiVbhGeZEHGy2mQqNEhtChZiGPADz2niyPS`), the hotkey that carries the line; agent name **`me`** (its version 2) |
| Race | Race 55. Its qualifying closes on December 15 at 19:00 UTC |
| Readout | Registered before any upload in [`preregistration-race55-v5.md`](../../../forks/fork_3/analysis/race55/preregistration-race55-v5.md) (`f7901670c`) |
| Recommendation | **Recommended with cautions** (section 6) |

This session read no wallet file, no key and no authenticated listing.

## 1. Coldkey inventory (ridge), from the team's ledgers and the public status API (read 11:30 UTC)

| Hotkey | Submitted versions (line, agent, state) | Rejected attempts |
|---|---|---|
| `hot1` (`5DyK2Je5…`) | S0 v19 `free` (December 6; `ELIGIBLE`, final score 0.0, code released 2026-12-11). fork_3 v0, `me` version 1 (`06b1fd44-…`): raced in race 54, **eliminated**, not an active qualifier; code hidden until 2026-12-19 11:34 UTC | the empty upload of 2026-12-07; no version, counts for nothing |
| `hot2` (`5GCZtgPa…`) | M0 v19 `win`, M0 v21 (unchanged) | none recorded |
| `hot3` (`5Gj7z9uo…`) | X0 v19 `mind`, X0 v33 `find_goods` (unchanged) | none recorded |

- **No version of the coldkey is in race 55** (133 qualifiers at 11:30 UTC).
- **fork_3 v4 was not uploaded** ([its ledger](../fork3-v4-ridge-hot1-2026-12-15/README.md)); v5 takes its place.
- **Cooldown.** v0's receipt allowed the next submission from 2026-12-15 05:34:32 UTC: passed.
- **The user's authenticated check supplies the rest** (section 7): registration, `can_submit` and the provider.

## 2. Submission form

- **The same line on its own hotkey**, the next version of `me`. ORO never compares a hotkey's own earlier versions.
- **The agent name `me`**, as v0. It occurs in the artifact only inside regex lists of pronouns.
- **Models:** the source's own (claude-haiku-5.5, claude-sonnet-5.5, gpt-6-luna), unchanged since v0.

## 3. Measurements

[`team_check.py`](../../../forks/fork_1/analysis/tools/team_check.py) on the candidate's bytes
([out](../../../forks/fork_3/analysis/v5-build/out/team_check_v5.json)), with public inheritance set apart by
`team_overlap_public.py` and `team_overlap_extra.py` (section 4):

| Against | Structural Jaccard | Identical functions | Shared long prompt paragraphs |
|---|---|---|---|
| ridge/hot1 S0 v19 `free` (own history, not compared by ORO) | 0.008 | 0 | 0 |
| ridge/hot2 M0 v19, M0 v21 | 0.009, 0.010 | 0 | 0 |
| ridge/hot3 X0 v19 `mind`, X0 v33 `find_goods` | 0.011, 0.012 | 0 | 0 |
| The team's other unpublished sources (S/M/X at HEAD) | at most 0.012 | 0 | 0 |
| emerald/hot1 fork_1 (all versions) | at most 0.007 | 0 | 0 |
| emerald/hot2 fork_2 (every version and build, its current source included) | at most 0.081 | up to 143 (`team_check`) | up to 89 |
| | | **of them not in any public agent: 0** | **of them not in any public agent: 0** |
| The source XING v2 (public) | — | — | prompt Jaccard as v4 (0.987) |

`team_check.py` counts every shared function, public inheritance included; the binding test sets public code apart,
and nothing shared with fork_2 is outside public agents (both descend from the public `Cairn`).

## 4. The fork track's binding checks (AGENTS.md, public-winner forks, rule 3)

1. **The source is public first.** XING v2's `code_available_at` is 2026-12-14 01:18:06 UTC.
2. **No unpublished code or prompts.** Pass with public inheritance set apart, fork_2's current source (its v20 build)
   included ([out](../../../forks/fork_3/analysis/v5-build/out/team_overlap_public.out),
   [out](../../../forks/fork_3/analysis/v5-build/out/team_overlap_extra.out)).
3. **Substantive reachable change.** 46 functions changed in logic or added against XING v2, all reachable from
   `agent_main`, none unreached ([out](../../../forks/fork_3/analysis/v5-build/out/source_similarity.out)); v5's own
   changes each have an execution trace in its checks (69 of 69) and its playback.
4. **Static anti-cheating.** The gate passes: no security fault, no task, race or validator identity, no team
   identity, no explanatory text ([`dist/gate-v5-build.json`](../../../forks/fork_3/dist/gate-v5-build.json)).

## 5. Cost

- **The ceiling** is v0's: $0.0489 an episode, checked before every model call; the worst case of a race is the cap.
- **Measured on these bytes** (J3 + J4, 153 episodes): about $3.6 for the eight cells; one episode $0.0031 above the
  ceiling, within its last call's estimate.
- **The guard in a race:** v0 had no run stopped by the validator in race 54 (180 of 180 `finished`), against XING
  v2's 49.

## 6. Recommendation

**Recommended with cautions.** The line is not active on another hotkey of the coldkey; v5 goes on the hotkey that
carries it; nothing is shared beyond public code.

**Cautions:**
1. **The worst case equals the cap**, as for v0 and v4.
2. **The fork_2 overlap is public inheritance** (structural Jaccard 0.08); ORO publishes no detector.
3. **Registration, `can_submit` and the provider** are not readable by this session; the user's check comes first.
4. **Time.** v0's qualifier took four minutes. An upload well before 19:00 UTC leaves room for a retry.
5. **One account.** The run keys draw on the account behind this session's evaluation key, which also pays fork_2
   v18's race 55 runs. No local paid run is planned while v5's qualifier or race 55 runs.
6. **What v5 fixes and what it does not.** v5 removes the three defects the v4 reviews confirmed (B, A1, A2). Its
   level on the replica is v4's (107 against 108 of 153, within the noise); the interview's reach, the line's main
   gap, is unchanged (C stayed out by JC2).
   - *Dated note, December 15, about 13:45 UTC, after both v5 reviews
     ([assessment](../../fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v5-reviews.md)).* This caution
     overstated the fixes.
     - A2′ adds a defect: v5 refuses a correct several-line cart write when a later line's count is below the first's.
       That is 1,542 of 40,814 store-taken race additions (V1). In the other order, it takes a short cart.
       *Corrected December 15, about 15:30 UTC: of the 40,805 store-taken additions; 40,814 includes the 9 failures.*
     - A1′ still clears a refusal after any gate step followed by "no call".
     - B′ still accepts excluded listings on hyphenated or compound wordings.
     - None of these occurred in v5's 153 judged episodes, which had no such opportunity.
     - Race 55's exposure depends on its worlds. R13 (with its addendum) reads it.

## 7. Upload (the user runs it; never record keys)

**Before the upload, the user's own checks.**
1. `ridge`/`hot1` is registered on subnet 15, its cooldown has ended, and the hotkey can submit.
2. OpenRouter is connected and set as the default (`inference status` below). If not, reconnect it with
   `oro inference connect openrouter --api-key <management key>` and `oro inference set-default openrouter`, both with
   `--wallet-name ridge --wallet-hotkey hot1`; the key is typed by the user, never pasted into a chat or recorded.
3. **The account's balance** covers qualifying (at most $1.67) and a race (expected about $3.5, at most $5). The
   account behind this session's evaluation key showed $148.67 left at 10:58 UTC, before the $7.68 wave.
4. **No local paid run on that account** while v5's qualifier or race 55 runs. This session plans none.

**The full sequence, with OpenRouter reconnected** (asked by the user; the commands follow
`notes/cli-registration-and-submission.md`, sections 2-5). The key is typed at a hidden prompt, never pasted into a
chat, a file or the shell history.

```bash
cd /work/_tensor/oro/private/oro
O=.venv-oro-cli/bin/oro

# 1. The bytes to upload
F=forks/fork_3/agent_v5.py
test "$(sha256sum "$F" | cut -d' ' -f1)" = e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5 \
  && test "$(wc -c < "$F")" = 890562 && echo staged-ok

# 2. ridge/hot1 is registered on subnet 15
btcli --network finney --wallet ridge wallet registrations

# 3. The provider now
$O inference status --wallet-name ridge --wallet-hotkey hot1 --base-url https://api.oroagents.com

# 4. Reconnect OpenRouter (a management key, not an inference key)
read -rsp "OpenRouter management key: " ORO_MANAGEMENT_KEY; printf '\n'
$O inference connect openrouter --wallet-name ridge --wallet-hotkey hot1 \
  --api-key "$ORO_MANAGEMENT_KEY" --base-url https://api.oroagents.com
unset ORO_MANAGEMENT_KEY
$O inference set-default openrouter --wallet-name ridge --wallet-hotkey hot1 --base-url https://api.oroagents.com
$O inference status --wallet-name ridge --wallet-hotkey hot1 --base-url https://api.oroagents.com
#    expect: openrouter  yes  yes  <updated just now>

# 5. Upload
$O submit --wallet-name ridge --wallet-hotkey hot1 --agent-name me \
  --agent-file forks/fork_3/agent_v5.py --base-url https://api.oroagents.com
#    save the returned version UUID and "Next allowed at"

# 6. Qualifying status (public; repeat until ELIGIBLE, about four minutes)
ORO_AGENT_VERSION_ID="PASTE_RETURNED_UUID"
curl --fail-with-body --compressed "https://api.oroagents.com/v1/public/agent-versions/$ORO_AGENT_VERSION_ID/status"

# 7. Only if the new version is ELIGIBLE but not among race 55's qualifiers before 19:00 UTC
$O pin --agent-version-id "$ORO_AGENT_VERSION_ID" --wallet-name ridge --wallet-hotkey hot1
```

- **Before step 4,** on OpenRouter: the management key's account has credit for qualifying (at most $1.67) and the
  race (at most $5); in Default Workspace → Observability, **Input & Output Logging** and **Broadcast** are off.
- **Step 5** is refused by the CLI if the hotkey's cooldown has not ended or no provider is connected; one submit
  request per minute per hotkey. After an uncertain answer, check step 6's listing before retrying.
- **Step 7:** an existing pin survives new uploads; without one, the selector takes the hotkey's highest-scoring
  eligible version. Pin and unpin are locked once qualifying closes.

**Afterwards.**
- **Record the receipt here:** the version id and `next_allowed_at`.
- **Record the qualifying status and score.**
- **Check the race:** the new version shows as a qualifier of race 55 before `QUALIFYING_CLOSED`.
- **After the race:** the registered readout.
