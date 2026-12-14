# fork_3 v0 on ridge/hot1: accepted and eligible; it races in race 54 (December 14, 2026)

## The submission (recorded at 11:40 UTC)

| | |
|---|---|
| Receipt | `ACCEPTED`, version **`06b1fd44-3a9a-706c-8000-6b115b672865`**, agent **`me`** (its version 1), "Agent submitted successfully"; next submission allowed **2026-12-15 05:34:32 UTC** |
| Upload | by the user, at 11:34:27 UTC: wallet `ridge` (`5DyK2Je5…`), `forks/fork_3/agent_v0.py` (894,830 bytes, `staged-ok` by hash and size) |
| The API key | **Replaced by the user before the upload.** A new OpenRouter management key was connected to `ridge`/`hot1` and set as default ("Updated 2026-12-14T11:32:07"). The headroom script, run by the user on it (numbers only), read the account's credit as $980.41 used of $1,163.00, **$182.59 left**: the same figures as this session's evaluation key, so it is the same OpenRouter account. The key has no limit of its own. No key is recorded here |
| The agent name | `me`. The name check (`grep -ciw`) did not print `name-ok`: the word occurs on 3 lines of the artifact, each in a regex list of pronouns (`me|i|we|us`). It names nothing and is no identity string. The upload went ahead in the same paste |
| Server status, 11:38 UTC ([observation](observations/)) | **`ELIGIBLE`**, final score **0.8833** (2 of 2 qualifying successes), active qualifier. Code public from 2026-12-19 11:34 UTC |
| Race | **Race 54, not 55.** The upload came while race 54's qualifying was open (it closes 2026-12-14 19:00 UTC). At 11:39 UTC `me` was among race 54's 131 qualifiers (`SCORED`, 0.8833). `free` stays on the hotkey; no pin is needed |

**Qualifying** ([problems](observations/), [failed episodes' feedback](observations/failed-episodes/), [summary](observations/qualifying-feedback-summary.txt)): 53 of 60 passed, against XING v2's own 0.8667.

| Task | Runs failed | Category | Reading |
|---|---|---|---|
| `t-fc0b16b797` (glasses, decline-correct) | 2 of 2 | `request_not_met` (ordered) | As XING v2's design orders: it orders unless something contradicts the cart |
| `t-20fcb00ff0` (dining set, held-back table base) | 2 of 2 | `needs_not_found` | Three single-property questions, none on the table base |
| `t-0040fbe66b` (router) | 1 of 2 | `needs_not_found` | The held-back download speed was heard; a further need was not |
| `t-3254025544` (cola, `pack_type eq single`) | 1 of 2 | `request_not_met` | "cans" was heard; it bought `p-49ac068a9d5b`, which names no pack type |
| `t-a9bf915ffc` (sweatshirt, sleeves "not short") | 1 of 2 | `request_not_met` | It bought `p-eb4d46dfb609`, which states no sleeve length |

No failed run was stopped by the validator; each ended with its own order.

**Now.**
- **No local paid run on that OpenRouter account** while race 54 runs. That account is also this session's evaluation
  account. Race 54 starts after its qualifying closes at 19:00 UTC; race 53 completed at 01:18 UTC the next day.
- **The readout** applies to race 54 ([addendum](../../../forks/fork_3/analysis/race55/preregistration-race55.md),
  section "Addendum").

## The check before the upload

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding checks and the staging. **No upload was made.**

**The user's instruction** (translated): "Submit to race 55 on ridge/hot1. Register the readout and run the hotkey
checks."

| | |
|---|---|
| Candidate | [`forks/fork_3/agent_v0.py`](../../../forks/fork_3/agent_v0.py): 894,830 bytes, SHA-256 `45b23a83a874f0d857e669942f9a92734bf5cb456f11dd6dad8e5ac3aeb737b5`. Frozen at `950028c8d`; source bytes from `599b9c70a` |
| Line | fork_3, the fork of XING v2 (`06b1adc2-…`, public since 2026-12-14 01:18:06 UTC). This is its first submission |
| Proposed | wallet `ridge`, hotkey **`hot1`** (`5DyK2Je5or1kAKiVbhGeZEHGy2mQqNEhtChZiGPADz2niyPS`, user-reported UID 99), by the user |
| Race | Race 55. Its qualifying closes on December 15 at 19:00 UTC |
| Readout | Registered before the upload in [`preregistration-race55.md`](../../../forks/fork_3/analysis/race55/preregistration-race55.md) (`647e07211`) |
| Recommendation | **Recommended with cautions** (section 6) |
| Final choice | The user uploads |

This session read no wallet file, no key and no authenticated listing.

## 1. Coldkey inventory (ridge), from the team's ledgers and the public status API (read 11:20 UTC)

| Hotkey | Submitted versions (line, agent, state) | Rejected attempts |
|---|---|---|
| `hot1` (`5DyK2Je5…`, UID 99) | S0 v19, agent `free`, version `06b15a8d-…`, submitted 2026-12-06. `ELIGIBLE`, final score 0.0, not an active qualifier; code released 2026-12-11 18:26 UTC | An upload of an empty file, 2026-12-07 ([record](../hot1-empty-upload-2026-12-07/README.md)). It created no version and counts for nothing; its 18-hour cooldown ended long ago |
| `hot2` (`5GCZtgPa…`) | M0 v19 `win` (`06b15a8f-…`) and M0 v21. `win`: `ELIGIBLE`, final score 0.0, released 2026-12-11 | none recorded |
| `hot3` (`5Gj7z9uo…`) | X0 v19 `mind` (`06b15a90-…`, released 2026-12-11) and X0 v33 `find_goods` (`06b19439-…`, `ELIGIBLE`, final score 0.0, hidden until 2026-12-14 12:03 UTC) | none recorded |

- **No line of the coldkey races now.** None of ridge's three hotkeys, nor emerald's two, is among race 54's 130
  qualifiers (read 11:20 UTC).
- **The user's authenticated check supplies the rest** (section 7):
  - registration;
  - cooldown and `can_submit`;
  - the provider state.

## 2. Submission form

- **A new line on `hot1`.** The hotkey's earlier version is S0 (the team's own single engine, agent `free`), a
  different line. ORO never compares a hotkey's own earlier versions, and `free`'s code is public anyway.
- **The coldkey's other hotkeys** carry M0 and X0, the team's own engines. None is XING-derived or `Cairn`-derived.
- **The agent name** is the user's choice. It must not be XING's, nor any team agent's, and it must not occur in
  the artifact as a word. For example, `lark`, `quill`, `hearth`, `vale` and `tarn` each occur 0 times
  (`grep -ciw`). `cairn` occurs 88 times, as the source's own persona name.
- **Models:** the source's own (claude-haiku-5.5, claude-sonnet-5.5, gpt-6-luna), as fork rule 7 allows. All
  three are on ORO's allowlist (read 09:45 UTC).

## 3. Measurements

[`team_check.py`](../../../forks/fork_1/analysis/tools/team_check.py) on the candidate's bytes, with public
inheritance set apart by
[`team_overlap_public.py`](../../../forks/fork_3/analysis/v0-build/team_overlap_public.py):

| Against | Structural Jaccard | Identical functions | Shared long prompt paragraphs |
|---|---|---|---|
| ridge/hot1 S0 v19 `free` (own history, not compared by ORO) | 0.008 | 0 | 0 |
| ridge/hot2 M0 v19, M0 v21 | 0.009 | 0 | 0 |
| ridge/hot3 X0 v19 `mind`, X0 v33 `find_goods` | 0.011, 0.012 | 0 | 0 |
| emerald/hot1 fork_1 (all versions) | at most 0.007 | 0 | 0 |
| emerald/hot2 fork_2 (all versions; v17 is `train` v4, hidden until 2026-12-18) | at most 0.083 | 86-88 | 85-89 |
| | | **of them not in any public agent: 0** | **of them not in any public agent: 0** |
| The source XING v2 (public) | 0.937 | 1,020 | prompt Jaccard 0.987 |

The fork_2 overlap is inherited public code. fork_2's source (`sasu_v8`) and XING v2 both descend from the public
agent `Cairn`, and every shared function and paragraph also occurs in a public agent.

## 4. The fork track's binding checks (AGENTS.md, public-winner forks, rule 3)

1. **The source is public first.** XING v2's `code_available_at` is 2026-12-14 01:18:06 UTC, before any upload.
   Public code stays public (the user, December 11).
2. **No unpublished code or prompts.** Pass, with public inheritance set apart (section 3).
3. **Substantive reachable change.** 32 functions changed in logic or added, all reachable from `agent_main`, none
   unreached. Each change has an execution trace: 35 of 35 fixtures, and the paid runs of judges 3 and 4
   ([build log](../../../forks/fork_3/build-log-agent-v0.md)).
4. **Static anti-cheating.** The build gate ([`dist/gate-v0.json`](../../../forks/fork_3/dist/gate-v0.json)) passes.
   It finds:
   - no security fault;
   - no task, race or validator identity;
   - no team identity added;
   - no explanatory text.

## 5. Cost

- **The ceiling.** $0.0489 an episode, checked before every model call (F1). It is the run-cost rules' formula with
  the whole cap, by the user's decision of December 14.
  - **The worst case.** Qualifying, every task at its ceiling with the validator's $0.0067: $1.67 of $2. A race:
    $5.00 of $5, the cap itself.
  - AGENTS.md's rules 1 and 3 still state 80% and $0.0377. Their rewording for the user's decision is open.
- **Measured on these bytes** (judges 3 and 4, 153 episodes):
  - **mean per episode:** $0.019-0.020 on one-item cells, $0.033-0.038 on baskets of two and three goals, and
    $0.036 and $0.045 on baskets of four and five goals;
  - **dearest:** $0.0490, one episode $0.0001 above the ceiling, within one call's estimate.
- **A race at race 53's mix of items** comes to about $0.032 an episode for the agent: about $3.5 with the
  validator's share, of $5.

## 6. Recommendation: recommended with cautions

**The line is not active on another hotkey of the coldkey, and nothing is shared beyond public code.**

**Cautions:**
1. **The worst case equals the cap.** If every task of a race spent its full ceiling, the run would reach $5.00, and
   any estimate error would trip the validator's cutoff. The expected spend is about $3.5. The user accepted this
   with the ceiling decision.
2. **The fork_2 overlap is public inheritance.** ORO does not count public code, but it publishes no detector. The
   structural Jaccard against fork_2 is 0.08.
3. **`ridge/hot1`'s registration is not recorded since December 6.** The CLI refuses an unregistered hotkey. The
   user's check comes first.
4. **The agent name.** Choose one that is not XING's and does not occur in the artifact.

## 7. Upload (the user runs it; never record keys)

**The API key: what is connected and what it can pay** (asked by the user, December 14, about 11:30 UTC).
- **What ORO holds for the hotkey.** An OpenRouter **management key**, connected with `oro inference connect`. ORO
  mints from it a scoped run key for each evaluation, with the $2 or $5 cap.
- **What `oro inference status` shows.** It shows only "connected", "default" and when the credential was last
  updated. It does not show which OpenRouter account the key belongs to, its limit or the account's credit. It needs
  the wallet's signature, so the user runs it.
- **Checks:**
  1. `inference status` (below) shows `openrouter  yes  yes  <updated>`. With no provider, with "no", or if the
     management key was rotated or revoked on OpenRouter after the updated time, reconnect it:
     `oro inference connect openrouter --api-key <management key>`, then
     `oro inference set-default openrouter`, both with `--wallet-name ridge --wallet-hotkey hot1`. The key is typed
     by the user, never pasted into a chat or recorded.
  2. **The account behind that key.** On OpenRouter (Settings, Management keys and Credits), confirm which account
     it is and that its credit covers qualifying (at most $1.67) and the race (expected about $3.5, at most $5).
     Also confirm that any limit set on the management key leaves room for those run keys.
  3. **If the key is on the same OpenRouter account as this session's evaluation key,** that account's credit was
     $182.59 at 11:28 UTC (read by [`key_headroom.py`](../../../forks/fork_3/analysis/v0-build/key_headroom.py), numbers
     only). That is enough.
     - With a key file at hand, `python3 -I -B forks/fork_3/analysis/v0-build/key_headroom.py <key file> 7` prints the
       same numbers.
     - With a management key, the key's own usage may not be readable.
  4. No local paid run draws on that account while the qualifier or race 55 runs. This session plans none.

**Before the upload, the user's own checks.**
1. `ridge`/`hot1` is registered on subnet 15. The cooldown has ended, and the hotkey can submit.
2. OpenRouter is connected and set as the default (`inference status` below).
3. **The account's balance** covers qualifying (at most $1.67) and a race (expected about $3.5, at most $5).
4. **No local paid run on that account** while the qualifier or race 55 runs. This session plans none.

```bash
cd /work/_tensor/oro/private/oro
F=forks/fork_3/agent_v0.py
test "$(sha256sum "$F" | cut -d' ' -f1)" = 45b23a83a874f0d857e669942f9a92734bf5cb456f11dd6dad8e5ac3aeb737b5 \
  && test "$(wc -c < "$F")" = 894830 && echo staged-ok
N=<agent name>; test "$(grep -ciw "$N" "$F")" = 0 && echo name-ok
.venv-oro-cli/bin/oro inference status --wallet-name ridge --wallet-hotkey hot1 --base-url https://api.oroagents.com
.venv-oro-cli/bin/oro submit --wallet-name ridge --wallet-hotkey hot1 --agent-name "$N" \
  --agent-file forks/fork_3/agent_v0.py --base-url https://api.oroagents.com
```

**Afterwards.**
- **Record the receipt here:** the version id and `next_allowed_at`.
- **Record the qualifying status and score,** as for fork_2.
- **Pin.** `free` on `hot1` is `ELIGIBLE` with a final score of 0.0. Check after qualifying that auto-pick takes the
  new version, which shows as a qualifier of race 55. If it does not, `oro pin` the new version before
  `QUALIFYING_CLOSED`.
- **After race 55:** the registered readout.
