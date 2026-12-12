# Hotkey check and staging: fork_2 v13 on emerald/hot2 (December 12, 2026, about 14:00 UTC)

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding originality checks. It follows the
[v8 check](../fork2-v8-hotkey-check-2026-12-11/README.md). **No upload was made.**

**The user's instruction** (translated): "Prepare v13 for submission on emerald/hot2." It follows the
[assessment of the v13 reviews](../../review-fork2-v13-2026-12-12/assessment-kevin.md). That assessment recommended v13
narrowly: two of the three reviews favoured v13, Codex favoured v12.

| | |
|---|---|
| Candidate | [`forks/fork_2/agent_v13.py`](../../../forks/fork_2/agent_v13.py) (U14), 790,036 bytes, SHA-256 `e40decee0d44fadcb00ab5f0950e017828760bdecbab67c815e601f4037a2975`. Frozen in `dd3beab29`; source bytes from build `61237d726` |
| Line | fork_2, the fork of `sasu_v8` (public since 2026-12-10 01:31:23 UTC) |
| Proposed | Wallet `emerald`, hotkey **`hot2`** (UID 188), agent `train`: the hotkey that carries fork_2 |
| Recommendation | **Recommended**, on the conditions below |
| Final choice | The user uploads |

**Conditions before upload** (the user's own checks; this session reads no key and no wallet file):
1. **The hotkey.** An authenticated check of `emerald`/`hot2`: registration, cooldown and `can_submit`, and the
   provider state. The v8 receipt allowed the next submission from 2026-12-12 09:38:14 UTC.
2. **The account.** The inference account's balance covers a race cycle: about $6.5 expected, $10 at worst (plan v13,
   section 5). Race 51's outage came from the balance.
3. **No overlap.** No local paid run on that account while the qualifier or race runs. This session plans none.

## 1. Coldkey inventory (emerald), from the team's ledgers

This session did not read the wallet files or the authenticated agent listing.

| Hotkey | Submitted versions | State |
|---|---|---|
| `hot1` | fork_1, agent `cruz`: v0 (R4.6), then v8 (R7.1, `06b1abc7-…`) | `cruz` v2 was eliminated in race 50 |
| `hot2` | fork_2, agent `train`: v0 (`06b1a93e-…`, 2026-12-10), then v8 (`06b1c18e-…`, 2026-12-11 15:38 UTC) | `train` v2 (v8) was eliminated in race 51. Its code becomes public at 2026-12-16 15:38 UTC |

## 2. Submission form

- **Same line, new version.** v13 is fork_2's version 13 under the same agent name, on the hotkey that carries the
  line. It is not a second line on the coldkey. ORO never compares a hotkey's own earlier versions.
- **Why not another hotkey or coldkey.** v13 measures structural Jaccard 0.976 against `train` v2 (v8), with identical
  prompts. Against v12 it measures 0.981, with 1,111 of 1,118 functions identical.
  - Until v8's code is public (2026-12-16 15:38 UTC), v13 on any other hotkey would carry unpublished code that
    `train` holds.
  - v12 and v13 must never be submitted on two hotkeys.
  - AGENTS.md forbids moving a near copy to another coldkey, because ORO compares every miner.
- **Models.** Unchanged from v8 and v12: the source's models (claude-haiku-5.5, claude-sonnet-5.5 and gpt-6-luna), as
  fork rule 7 allows.
- **What changed since v8** (the submitted `train` v2):
  - v12's C1 (P-D removed) and C2 (A' reverted);
  - v13's E2 V1 (the `ruled_out` veto's checkout actions removed);
  - housekeeping.

  v9-v11 are not carried. See the [README](../../../forks/fork_2/README.md) and build logs v12 and v13.

## 3. Measurements

[`team_check.json`](team_check.json) is from `forks/fork_1/analysis/tools/team_check.py` on the candidate (32 team
sources and submitted versions, including fork_1 on `hot1`).

| Against | Structural Jaccard | Identical functions | Shared prompt paragraphs |
|---|---|---|---|
| Team sources and submitted versions, other hotkeys included | at most 0.0124 | 0 | 0 |
| Source `sasu_v8` (public) | 0.811 (reachable 0.833); v12 0.801, v8 0.798, v0 0.890, all accepted or eligible | 953 (normalized, distinct) | prompt Jaccard 0.930 |
| `train` v2 = fork_2 v8 (same hotkey, not compared by ORO) | 0.976 | 1,108 of 1,118 | prompt Jaccard 1.0 |

### Binding checks of the fork track (AGENTS.md, public-winner forks, rule 3)

1. **Source public first.** `sasu_v8`'s code has been public since 2026-12-10 01:31:23 UTC. As for v8, no re-check at
   staging (the user, December 11: public code stays public).
2. **No unpublished code or prompts.** Pass: 0 identical functions and 0 shared long prompt paragraphs against every
   team source and every version on other hotkeys; structural Jaccard at most 0.0124.
3. **Substantive reachable change.** Pass.
   - 166 functions changed in logic or added against the source, all reachable from `agent_main`; none added that
     never runs (`analysis/tools/source_similarity.py`, v13 build log).
   - **The execution trace:** native replay of the smoke runs entered 132 of the 166, and fixtures cover the rest
     ([`function-entries.csv`](../../review-fork2-v13-2026-12-12/function-entries.csv), Codex's v13 review).
4. **Static anti-cheating.** The build gate (`dist/gate-v13.json`) passes: no security fault, identity finding or team
   identity. The agent name `train` does not occur in the artifact as a word (`grep -ciw train`: 0).

## 4. Cost

- **The ceiling.** $0.0377 per episode, with the pre-call check; unchanged since v8.
- **The paid smoke on these bytes.**
  - run66 (replica): $0.0132 per episode on average, at most $0.0218.
  - run67 (baskets): $0.0148 on average, at most $0.0277.
  - None is over the ceiling, and the cap refused no call.
- **D33 projection** (Codex's v13 review, section 5): qualifying about $0.60 of $1.60; a race about $1.94 of $4.00.
  Actual validator costs and the future task mix are unknown.

## 5. Qualifying expectation

- **The replica smoke.** v13 scored 26/30, inside the line's range of 24-30. The threshold has been 0.55, so 17 of 30
  are needed.
- **One expected loss.** The glasses decline task `t-fc0b16b797`, which v8 passed in both real qualifying runs, is
  likely lost: v8 had the veto that v13 removed.
- **One possible gain.** The three tasks v8 lost to unanswered held-back properties (`t-20fcb00ff0`, `t-0040fbe66b`,
  `t-6fd2a792df`) are where v12's and v13's stacked questions can gain, and the capture path can still lose. The
  margin covers either outcome.

## 6. E3 and E2's race measure, pre-registered

They are frozen at commit `6ce9488d1e7d1687c539ac702cce0bb14c00b666`, recorded in the
[v13 plan, section 4](../../../forks/fork_2/update-plan-agent-v13-2026-12-12.md).

## Upload (the user runs it; never record keys)

**Staging facts.** The bytes are checked by hash and size below. The ORO CLI is at `.venv-oro-cli/bin/oro`.

```bash
cd /work/_tensor/oro/private/oro
F=forks/fork_2/agent_v13.py
test "$(sha256sum "$F" | cut -d' ' -f1)" = e40decee0d44fadcb00ab5f0950e017828760bdecbab67c815e601f4037a2975 \
  && test "$(wc -c < "$F")" = 790036 && echo staged-ok
.venv-oro-cli/bin/oro inference status --wallet-name emerald --wallet-hotkey hot2 --base-url https://api.oroagents.com
.venv-oro-cli/bin/oro submit --wallet-name emerald --wallet-hotkey hot2 --agent-name train \
  --agent-file forks/fork_2/agent_v13.py --base-url https://api.oroagents.com
```

**Afterwards.**
- Record the receipt (version id, `next_allowed_at`) and the server status in a new ledger,
  `notes/submissions/fork2-v13-emerald-hot2-2026-12-12/`, as for v8.
- **Pin.** `train` v2 was eliminated in race 51, so auto-pick can only choose the new version. No pin is recorded on
  `hot2`. Pin and unpin are locked during `QUALIFYING_CLOSED` and `RACE_RUNNING`.
- **Qualifying feedback.** Read it after the qualifier, as for v8.
