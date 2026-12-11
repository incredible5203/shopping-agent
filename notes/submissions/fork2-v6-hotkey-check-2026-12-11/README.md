# Hotkey check: fork_2 v6 (December 11, 2026, about 12:10 UTC)

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding originality checks. It repeats the
[v3 check](../fork2-v3-hotkey-check-2026-12-11/README.md) for the v6 bytes. **No upload was made.**

| | |
|---|---|
| Candidate | [`forks/fork_2/agent_v6.py`](../../../forks/fork_2/agent_v6.py) (U6), 796,696 bytes, SHA-256 `2b0bde153b6d70559a88d5a16272420bb067f0f85d098b3aaef7d190e240bb14`, frozen from build `c65c124ef` (the freeze commit follows this note's) |
| Line | fork_2, the fork of `sasu_v8` (public since 2026-12-10 01:31:23 UTC) |
| Proposed | Wallet `emerald`, hotkey **`hot2`** (UID 188), agent `train`: the hotkey that carries fork_2 |
| Recommendation | **Recommended**, on the conditions below. The same hotkey and agent as the v3 check, which stays valid for v3 |
| Final choice | Open: the user chooses between v3 and v6 for race 51, and uploads |

**Conditions before upload:**
- Wesley's review of the v5-to-v6 change (v6's build log and the assessment of his v5 review);
- the user's authenticated check of `emerald`/`hot2`: registration, cooldown and `can_submit`, and the provider
  state.

## 1. Coldkey inventory (emerald)

Unchanged since the v3 check: no fork_2 version has been uploaded since. This session did not read the wallet files
or the authenticated agent listing.

## 2. Submission form

- **Same line, new version.** v6 is fork_2's version 6 under the same agent name. It is not a second line on the
  coldkey.
- **Models.** v6 keeps the source's models (claude-haiku-5.5, claude-sonnet-5.5 and gpt-6-luna), as fork rule 7
  allows.
- **The changes since v3.** D1-D5 and D8 (v4), then F1-F5 and V1-V3 (v5), then the v5 review's fixes (v6), from the
  plans [agent_v4](../../../forks/fork_2/update-plan-agent-v4-2026-12-11.md) and
  [agent_v5](../../../forks/fork_2/update-plan-agent-v5-2026-12-11.md) and the
  [v6 build log](../../../forks/fork_2/build-log-agent-v6.md).

## 3. Measurements

[`team_check.json`](team_check.json) holds the values. They come from `forks/fork_1/analysis/tools/team_check.py` on
the candidate, and from the build gate at the freeze.

| Against | Structural Jaccard | Identical functions | Shared prompt paragraphs |
|---|---|---|---|
| Team sources and submitted versions | at most 0.0124 | 0 | 0 |
| Source `sasu_v8` (public) | 0.805 (v3 0.846; v0 was accepted at 0.890) | 980 | |

### Binding checks of the fork track (AGENTS.md, public-winner forks, rule 3)

1. **Source public first.** `sasu_v8`'s code has been public since 2026-12-10 01:31:23 UTC. Re-check it on the public
   status API at staging.
2. **No unpublished code or prompts.** Pass: 0 identical functions and 0 shared long prompt paragraphs against the
   team sources, structural Jaccard at most 0.0124.
3. **Substantive reachable change.** Pass. Each v4, v5 and v6 change is decision logic reachable from `agent_main`, with
   its own offline check (fork_2 README, build logs).

## 4. Cost

- **The ceiling.** $0.0377 per episode, with v3's pre-call check (P-cost). Its replay over run37, run38, run42 and
  run43 on the v6 source had no overshoot.
- **The paid smoke on these bytes.** Episodes cost $0.0142 on average in run44, at most $0.0245; and $0.0175 on
  average in baskets (run45), at most $0.0303.

No key, management key or wallet secret is recorded here.
