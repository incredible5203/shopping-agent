# Hotkey check: fork_1 v2 on ridge/hot1 (December 9, 2026, 14:45 UTC)

Check and recommendation under
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026).
No upload was made.

| | |
|---|---|
| Candidate | [`forks/fork_1/agent_v2.py`](../../../forks/fork_1/agent_v2.py) (R5.1), 134,154 bytes, SHA-256 `34b5e97f28672f605d1f2617c0604972d753460eb784d592cc172c598a241e65`, build commit `aa9ca40bc` |
| Line | fork_1, the fork of VENUS v10 |
| Proposed | wallet `ridge`, hotkey `hot1` (`5DyK2Je5or1kAKiVbhGeZEHGy2mQqNEhtChZiGPADz2niyPS`), proposed by the user |
| Recommendation | **Not recommended.** Submit v2 as the next version on emerald `hot1`, which carries the line. |
| Final choice | Open (the user decides) |

## 1. Coldkey inventory (ridge), from the team's ledgers and the public status API

Wallet files and the authenticated agent listing were not read by this
session; registration, cooldown, `can_submit` and the provider state need the
user's authenticated check.

| Hotkey | Submitted versions (line, agent name, state) | Rejected attempts | Notes |
|---|---|---|---|
| `hot0` | none recorded | none recorded | Registration not recorded |
| `hot1` | S0 v19 `free`, version `06b15a8d-a3e6-7b9b-8000-30a38726712f`, submitted 2026-12-06 18:26 UTC; public status at 14:45 UTC: ELIGIBLE, final score 0.0, not an active qualifier, code available 2026-12-11 18:26 UTC ([ledger](../primary-v19-4520891/ledger.json)) | empty upload, 2026-12-07 ([record](../hot1-empty-upload-2026-12-07/README.md)); fork R1 `kai`, 2026-12-08, anti-cheating ([ledger](../fork-venus-hot1-2026-12-08/ledger.json)); neither created a version | The kai ledger estimated the next attempt at about 2026-12-09 16:03 UTC; not verified |
| `hot2` | M0 v19 `win` (2026-12-06); M0 v21 (2026-12-07, [record](../r17-m0-hot2-2026-12-07/README.md)) | none recorded | |
| `hot3` | X0 v19 `mind` (2026-12-06); X0 v33 `find_goods` (2026-12-09, [ledger](../x0-v33-hot3-2026-12-09/ledger.json)) | none recorded | |

Outside the coldkey, the same line is active on emerald `hot1`: fork_1 v0,
`cruz`, version `06b193ab-a24d-7710-8000-63ad31080bf3`; public status at 14:45
UTC: ELIGIBLE, final score 0.70, active qualifier, code hidden until
2026-12-14 11:25 UTC.

## 2. Submission form

- **ridge hotkeys:** S0, M0 and X0 lines from the team's own engines; none is
  fork_1 or VENUS-derived. Agent names `free`, `win`, `mind`, `find_goods`.
- **emerald `hot1`:** fork_1 itself (`cruz`), the same source (VENUS v10),
  the same line, the same model configuration (haiku 5.5, sonnet 5.5,
  gpt-6-luna), and v2 keeps v0's infrastructure classes.

## 3. Measurements (candidate against each version)

`measurements.json` holds the values; computed with `build_fork.features`
(structural 12-gram Jaccard, identical normalised functions) and
`team_check.paragraphs` (long prompt paragraphs) on whole files.

| Against | Structural Jaccard | Containment of candidate / of other | Identical functions | Prompt Jaccard | Shared prompt paragraphs |
|---|---|---|---|---|---|
| emerald/hot1 `cruz` (fork_1 v0, same line) | **0.327** | 0.382 / **0.694** | **66** | **0.303** | **16** |
| ridge/hot1 S0 v19 `free` (own history) | 0.006 | 0.021 / 0.009 | 0 | 0.0 | 0 |
| ridge/hot2 M0 v19 `win` | 0.007 | 0.026 / 0.010 | 0 | 0.0 | 0 |
| ridge/hot2 M0 v21 | 0.007 | 0.027 / 0.009 | 0 | 0.0 | 0 |
| ridge/hot3 X0 v19 `mind` | 0.007 | 0.032 / 0.009 | 0 | 0.0 | 0 |
| ridge/hot3 X0 v33 `find_goods` | 0.007 | 0.041 / 0.009 | 0 | 0.0 | 0 |
| VENUS v10 (public source) | 0.006 | 0.054 / 0.007 | 0 | 0.006 | 0 |

## 4. The proposed hotkey's own history

ridge `hot1` carries the S0 line (v19 `free`). ORO never compares a hotkey's
own earlier versions, and S0 is a different line, so v2 would replace S0 v19
as hot1's agent without a comparison against it.

## 5. Outside the coldkey

The fork track's binding originality checks pass for v2 against public
agents and the team's other lines
([check-r5.json](../../../forks/fork_1/check-r5.json)). They do not cover v0 of
the same line, which this check measured above.

## Recommendation: not recommended

- **Within ridge** the candidate is clean: no other ridge hotkey carries
  fork_1, and no identical function or prompt paragraph is shared.
- **But the line is active on emerald `hot1`.** v2 shares 66 identical
  functions and 16 long prompt paragraphs with `cruz`, and contains 69% of
  `cruz`'s structure. ORO flags the same agent submitted from several
  hotkeys, `cruz` is unpublished until 2026-12-14, and ORO compares every
  miner whatever the coldkey. A rejection would cost ridge `hot1` the full
  18-hour cooldown and could also bear on `cruz`.
- **Remedy:** submit v2 as the next version of the line on emerald `hot1`,
  where its own earlier version is never compared; emerald `hot1` can submit
  from 2026-12-10 05:25:47 UTC. Under the rule's boundary, a different hotkey
  or coldkey is not a way around the duplicate check; a second hotkey would
  need a genuinely different agent (on the fork track, a different public
  source, as fork_2).
