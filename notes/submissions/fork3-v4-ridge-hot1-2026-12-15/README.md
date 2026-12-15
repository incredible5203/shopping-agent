# fork_3 v4 on ridge/hot1: check and staging for race 55 (December 15, 2026)

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding checks and the staging. **No upload was made.**

**The user's instruction** (translated): "Freeze as agent_v4.py and proceed with the race 55 submission preparation."
The instruction covers the preparation. Whether and when to upload is decided apart (AGENTS.md, "Submission
decision"; the author after the handover is Kevin unless the user decides otherwise).

| | |
|---|---|
| Candidate | [`forks/fork_3/agent_v4.py`](../../../forks/fork_3/agent_v4.py): 898,325 bytes, SHA-256 `cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed`. Frozen in `36be20bae` from the build of `6e4c3b738` |
| Line | fork_3, the fork of XING v2 (`06b1adc2-…`, public since 2026-12-14 01:18:06 UTC). Its second submission, after v0 |
| Proposed | wallet `ridge`, hotkey **`hot1`** (`5DyK2Je5or1kAKiVbhGeZEHGy2mQqNEhtChZiGPADz2niyPS`), the hotkey that carries the line; agent name **`me`** (its version 2) |
| Race | Race 55. Its qualifying closes on December 15 at 19:00 UTC |
| Readout | Registered before any upload in [`preregistration-race55-v4.md`](../../../forks/fork_3/analysis/race55/preregistration-race55-v4.md) (`36be20bae`) |
| Recommendation | **Recommended with cautions** (section 6) |

This session read no wallet file, no key and no authenticated listing.

## 1. Coldkey inventory (ridge), from the team's ledgers and the public status API (read 08:00 UTC)

| Hotkey | Submitted versions (line, agent, state) | Rejected attempts |
|---|---|---|
| `hot1` (`5DyK2Je5…`) | S0 v19 `free` (`06b15a8d-…`, December 6; `ELIGIBLE`, final score 0.0, code released 2026-12-11). **fork_3 v0, `me` version 1** (`06b1fd44-…`, December 14): `ELIGIBLE`, qualifying 0.8833, raced in race 54 (raw 0.1723, rank 82, weighted 0.1775), **eliminated in race 54**, not an active qualifier; code hidden until 2026-12-19 11:34 UTC | the empty upload of 2026-12-07 ([record](../hot1-empty-upload-2026-12-07/README.md)); no version, counts for nothing |
| `hot2` (`5GCZtgPa…`) | M0 v19 `win` and M0 v21 (unchanged since the v0 ledger) | none recorded |
| `hot3` (`5Gj7z9uo…`) | X0 v19 `mind` and X0 v33 `find_goods` (unchanged since the v0 ledger) | none recorded |

- **No version of the coldkey is in race 55** (125 qualifiers at 08:00 UTC; none on ridge's three hotkeys).
- **No new ridge submission since the v0 ledger** (`notes/submissions/`, read 08:00 UTC).
- **Cooldown.** v0's receipt allowed the next submission from 2026-12-15 05:34:32 UTC: passed.
- **The user's authenticated check supplies the rest** (section 7): registration, `can_submit` and the provider
  state.

## 2. Submission form

- **The same line on its own hotkey.** v4 is the next version of fork_3 on `hot1`, after `me` version 1. ORO never
  compares a hotkey's own earlier versions.
- **The agent name `me`**, as v0: the new version becomes `me` version 2. The word occurs on 3 lines of the artifact,
  each in a regex list of pronouns (`me|i|we|us`), as in v0; it names nothing.
- **The coldkey's other hotkeys** carry M0 and X0, the team's own engines; none is XING-derived or `Cairn`-derived.
- **Models:** the source's own (claude-haiku-5.5, claude-sonnet-5.5, gpt-6-luna), unchanged from v0, which ORO
  accepted on December 14.

## 3. Measurements

[`team_check.py`](../../../forks/fork_1/analysis/tools/team_check.py) on the candidate's bytes
([out](../../../forks/fork_3/analysis/v4-build/out/team_check_v4.json)), with public inheritance set apart by
[`team_overlap_public.py`](../../../forks/fork_3/analysis/v0-build/team_overlap_public.py)
([out](../../../forks/fork_3/analysis/v4-build/out/team_overlap_public.out)) and
[`team_overlap_extra.py`](../../../forks/fork_3/analysis/v4-build/team_overlap_extra.py)
([fork_2's v20 build](../../../forks/fork_3/analysis/v4-build/out/team_overlap_fork2_v20_build.out)):

| Against | Structural Jaccard | Identical functions | Shared long prompt paragraphs |
|---|---|---|---|
| ridge/hot1 S0 v19 `free` (own history, not compared by ORO) | 0.008 | 0 | 0 |
| ridge/hot2 M0 v19, M0 v21 | 0.009 | 0 | 0 |
| ridge/hot3 X0 v19 `mind`, X0 v33 `find_goods` | 0.011, 0.012 | 0 | 0 |
| The team's other unpublished sources (S/M/X at HEAD) | at most 0.012 | 0 | 0 |
| emerald/hot1 fork_1 (all versions) | at most 0.007 | 0 | 0 |
| emerald/hot2 fork_2 (every version and build, its working source = the v20 build `5bd97c54`, not frozen) | at most 0.083 | up to 143 (`team_check`); 85-87 by `team_overlap` | up to 89 |
| | | **of them not in any public agent: 0** | **of them not in any public agent: 0** |
| The source XING v2 (public) | 0.925 | — | prompt Jaccard 0.987 |

- `team_check.py` reports `ok: false` because it counts every shared function, public inheritance included; the
  binding test sets public code apart, and **nothing shared with fork_2 is outside public agents** (both descend from
  the public `Cairn`). The same reading passed v0.
- **fork_2 v20 adds checkout repairs of its own**; v4's `cart_took` and `_shuns_ok` share nothing with it. If fork_2
  v20 changes before its own submission, its check covers this pair again.

## 4. The fork track's binding checks (AGENTS.md, public-winner forks, rule 3)

1. **The source is public first.** XING v2's `code_available_at` is 2026-12-14 01:18:06 UTC.
2. **No unpublished code or prompts.** Pass, with public inheritance set apart (section 3).
3. **Substantive reachable change.** 38 functions changed in logic or added against XING v2, all reachable from
   `agent_main`, none unreached; each change of v4 has an execution trace in its fixtures (24 of 24) and in the paid
   judges ([build log](../../../forks/fork_3/build-log-agent-v4.md)).
4. **Static anti-cheating.** The freeze's gate ([`dist/gate-v4.json`](../../../forks/fork_3/dist/gate-v4.json))
   passes: no security fault, no task, race or validator identity, no team identity added, no explanatory text.

## 5. Cost

- **The ceiling** is v0's: $0.0489 an episode, checked before every model call. The worst case of a race is the cap
  itself ($5.00), as accepted for v0.
- **Measured on these bytes** (J3 + J4, 153 episodes): $3.56 for the eight cells; one episode $0.0018 above the
  ceiling, within its last call's $0.0215.
- **v0 in race 54:** no run stopped by the validator: 180 of 180 episodes `finished` (race 54's bodies, Wesley's
  harvest, read December 15), against XING v2's 49 stopped for a spent run key.

## 6. Recommendation

**Recommended with cautions.** The line is not active on another hotkey of the coldkey; v4 goes on the hotkey that
carries it; nothing is shared beyond public code.

**Cautions:**
1. **The worst case equals the cap**, as for v0: if every task of a race spent its full ceiling, the run would reach
   $5.00. v0 ran race 54 with no run stopped by the validator.
2. **The fork_2 overlap is public inheritance** (structural Jaccard 0.08). ORO does not count public code but publishes
   no detector.
3. **Registration, `can_submit` and the provider** are not readable by this session; the user's check comes first.
4. **Time.** v0's qualifier took four minutes (upload 11:34, `ELIGIBLE` 11:38). An upload well before 19:00 UTC leaves
   room for a retry if the qualifier fails.
5. **The reviews' defects** (added December 15, after the assessment of Kevin's and Wesley's reviews): B can accept
   an excluded listing on wordings other than the plain ones, A1 can still order after a refusal on a retry, and A2
   can add a line twice in one answer shape. None occurred in v4's 153 recorded episodes; B's wordings were not
   written in 1,145 readings of fork_3 and its source; A2's shape was not seen in 40,814 race writes; A1's paths
   order on v3 too. They are fixed in v5.
6. **One account.** The run keys draw on the account behind this session's evaluation key, which also pays fork_2
   v18's race 55 runs. No local paid run is planned while v4's qualifier or race 55 runs.

## 7. Upload (the user runs it; never record keys)

**Before the upload, the user's own checks.**
1. `ridge`/`hot1` is registered on subnet 15, its cooldown has ended, and the hotkey can submit.
2. OpenRouter is connected and set as the default (`inference status` below). If not, reconnect it with
   `oro inference connect openrouter --api-key <management key>` and `oro inference set-default openrouter`, both with
   `--wallet-name ridge --wallet-hotkey hot1`; the key is typed by the user, never pasted into a chat or recorded.
3. **The account's balance** covers qualifying (at most $1.67) and a race (expected about $3.5, at most $5). The
   account behind this session's evaluation key showed $158.39 left at 07:17 UTC, before the $7.56 wave.
4. **No local paid run on that account** while v4's qualifier or race 55 runs. This session plans none.

```bash
cd /work/_tensor/oro/private/oro
F=forks/fork_3/agent_v4.py
test "$(sha256sum "$F" | cut -d' ' -f1)" = cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed \
  && test "$(wc -c < "$F")" = 898325 && echo staged-ok
.venv-oro-cli/bin/oro inference status --wallet-name ridge --wallet-hotkey hot1 --base-url https://api.oroagents.com
.venv-oro-cli/bin/oro submit --wallet-name ridge --wallet-hotkey hot1 --agent-name me \
  --agent-file forks/fork_3/agent_v4.py --base-url https://api.oroagents.com
```

**Afterwards.**
- **Record the receipt here:** the version id and `next_allowed_at`.
- **Record the qualifying status and score.**
- **Check the race.** The new version shows as a qualifier of race 55 before `QUALIFYING_CLOSED`.
- **After the race:** the registered readout.
