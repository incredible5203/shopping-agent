# Hotkey check: fork_1 v4 on emerald/hot1 (December 9, 2026, 23:10 UTC)

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026).
No upload was made.

| | |
|---|---|
| Candidate | [`forks/fork_1/agent_v4.py`](../../../forks/fork_1/agent_v4.py) (R6.1), 156,775 bytes, SHA-256 `7af59090766f22cbde1d4e5c8c77d4e0ba191f2c357bca439a4c70e3490c980e`, frozen in `0ff206721` (source bytes of `4223addc2`) |
| Line | fork_1, the fork of VENUS v10 |
| Proposed | wallet `emerald`, hotkey `hot1` (`5FhYk5vJh4EcSC725B4W19rnhmB4Yst38woLorko2ygVNyu4`), agent name `cruz`, as the line's next version. This was the remedy of the [v2 check](../fork1-v2-hotkey-check-2026-12-09/README.md). |
| Recommendation | **Recommended with cautions** (below) |
| Final choice | Open (the user decides) |
| Earliest upload | 2026-12-10 05:25:47 UTC (the cooldown from `cruz`'s receipt) |

## 1. Coldkey inventory (emerald), from the team's ledgers and the public status API

This session did not read the wallet files or the authenticated agent listing; the wallets are root-only. The
user's authenticated check must supply:
- the registration of each emerald hotkey;
- the cooldown and `can_submit`;
- the provider state.

| Hotkey | Submitted versions | Rejected attempts | Notes |
|---|---|---|---|
| `hot1` | fork_1 v0 (R4.6), `cruz`, version 1 `06b193ab-a24d-7710-8000-63ad31080bf3`, submitted 2026-12-09 11:25:46 UTC ([ledger](../fork-venus-r4-emerald-hot1-2026-12-09/ledger.json)). Public status at 23:10 UTC: `ELIGIBLE`, qualifying 0.70, code hidden until 2026-12-14 11:25 UTC; entered in race 49 (`SCORED` qualifier, race score not yet published). | R3 `param`, 2026-12-08 17:01 UTC, anti-cheating; no version created ([record](../fork-venus-emerald-hot1-2026-12-08/README.md)) | `is_active_qualifier` is false since race 49 started (19:00 UTC) |
| `hot2`, `hot3` | none recorded | none recorded | Named in the [CLI notes](../../cli-registration-and-submission.md) as planned keys; registration not recorded. A new emerald hotkey was discussed on December 9 and deferred. |

Race 49 is `RACE_RUNNING` (started 19:00:03 UTC; projected completion 2026-12-10 01:44 UTC). Pin and unpin are
locked while it runs.

## 2. Submission form

- **emerald `hot1`** carries the same line: v0 `cruz`, the same source (VENUS v10) and the same models (haiku 5.5,
  sonnet 5.5, gpt-6-luna).
- **Other emerald hotkeys** carry no recorded version.
- **Outside the coldkey,** the ridge hotkeys carry S0, M0 and X0 versions. Those are the team's own engines, not
  fork_1.

## 3. Measurements

[`measurements.json`](measurements.json) holds the values, computed on whole files with `build_fork.features` and
`team_check.paragraphs`.

| Against | Structural Jaccard | Containment of candidate / of other | Identical functions | Prompt Jaccard | Shared prompt paragraphs |
|---|---|---|---|---|---|
| emerald/hot1 `cruz` (fork_1 v0, same line, same hotkey) | 0.226 | 0.270 / 0.579 | 57 | 0.271 | 14 |
| ridge/hot1 S0 v19 `free` | 0.007 | 0.021 / 0.010 | 0 | 0.0 | 0 |
| ridge/hot2 M0 v19 `win` | 0.008 | 0.026 / 0.011 | 0 | 0.0 | 0 |
| ridge/hot2 M0 v21 | 0.008 | 0.027 / 0.010 | 0 | 0.0 | 0 |
| ridge/hot3 X0 v19 `mind` | 0.008 | 0.032 / 0.011 | 0 | 0.0 | 0 |
| ridge/hot3 X0 v33 `find_goods` | 0.008 | 0.039 / 0.010 | 0 | 0.0 | 0 |
| Team, unpublished at HEAD: `release/x0`, `release/x2`, `xfamily/X0` v0, `xfamily/X2` v0 | at most 0.009 | at most 0.041 / 0.016 | 0 | 0.0 | 0 |
| fork_2 working source (Sasu v1, public) | 0.008 | 0.042 / 0.009 | 0 | 0.008 | 0 |
| VENUS v10 (public source) | 0.007 | 0.052 / 0.008 | 0 | 0.006 | 0 |

**Binding fork-track checks:**
- **Gate against all archived public agents** (`build_fork.py --line fork_1 --all-public`): 349 agents compared;
  structural Jaccard at most 0.010, prompt Jaccard at most 0.012.
  - One identical normalised function: the small helper `strong_first`, identical to `checker` in the public agent
    `06ae7117`.
  - No team identity string, no explanatory text, no security fault.
  - Accepted collision: the word `free` in a negation word list ("sugar-free"), the same as in v3.
- **Team check** (`team_check.py`): structural Jaccard at most 0.008, no identical function, no shared prompt
  paragraph.

## 4. The proposed hotkey's own history

emerald `hot1` carries version 1 of this line. ORO never compares a hotkey's own earlier versions, so the values
against `cruz` above do not apply to this upload.

## 5. Outside the coldkey

Every binding check passes (section 3). The candidate shares no function and no prompt paragraph with any team
version or unpublished team source.

## Evidence on the candidate

| Evidence | Result |
|---|---|
| Local qualifying form (R16 `LiveWorld`), run25 | 30/30, $0.0113 per episode. Does not predict real qualifying: R4.6 passed 29/30 here and scored 0.70 in ORO |
| Race-48 form baskets, run22 and run24 | 2 goals 15/15 (v3); 3 goals 10/10 (v4) |
| Race-48 text records (replay) | 88,581 of 88,581 listings and 924 of 924 carts read. v2 read none of the text listings; v0, like v2, has no parser for text records |
| R20 qualifying replica | Not run on v4. The replica scored R4.6's bytes 22/30 (0.73) against a real 0.70, and has rank correlation 0.99 over 74 versions. A dry run on v4 (no network) completed without errors. |

## Recommendation: recommended with cautions

The line is not active on another emerald hotkey. The candidate is the next version on the line's own hotkey and
shares nothing with any other hotkey's version.

**Cautions:**
1. **Incomplete inventory.** Before the upload, the user's authenticated check confirms that no other emerald hotkey
   carries a version, and checks the cooldown, `can_submit` and the provider state of `hot1`.
2. **Which version races.** Without a pin, the selector races the highest-scoring eligible version on the hotkey
   ([CLI notes](../../cli-registration-and-submission.md), section 5).
   - `cruz` v1 holds 0.70.
   - If v4 qualifies below 0.70, `cruz` v1 stays selected. v1 has no parser for race-48 text listings.
   - To race v4, pin it once it is `ELIGIBLE`, outside `QUALIFYING_CLOSED` and `RACE_RUNNING`.
3. **The real qualifying score is unmeasured.** Local runs over-predicted R4.6 by 0.27. The R20 replica predicts real
   qualifying for this line.
   - A paid replica run of v4 before the upload (30 goals, about $0.5 at R4.6's $0.0157 per episode; cap $1.5;
     ledger `notes/qualifying-replica/paid-ledger.json`, $2.26 of $6.00 used) tests the 0.55 gate.
   - It also shows whether v4 is likely to exceed `cruz`'s 0.70.
   - The run needs the user's instruction.
4. **Race 49 result.** `cruz`'s race-49 score (projected by 01:44 UTC) comes before the upload window. It shows how
   v0 fared on the new race form. It does not change this check.

## Upload, when decided (the user runs it; never record keys)

```bash
cd /work/_tensor/oro/private/oro
F=forks/fork_1/agent_v4.py
test "$(sha256sum "$F" | cut -d' ' -f1)" = 7af59090766f22cbde1d4e5c8c77d4e0ba191f2c357bca439a4c70e3490c980e \
  && test "$(wc -c < "$F")" = 156775 && echo staged-ok
oro inference status --wallet-name emerald --wallet-hotkey hot1 --base-url https://api.oroagents.com
oro submit --wallet-name emerald --wallet-hotkey hot1 --agent-name cruz \
  --agent-file forks/fork_1/agent_v4.py --base-url https://api.oroagents.com
```

Record the receipt (version id, `next_allowed_at`) in a new ledger under `notes/submissions/`, and whether this
recommendation was followed.
