# Hotkey check: fork_2 v5 (December 11, 2026, about 10:30 UTC)

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding originality checks. It repeats the
[v3 check](../fork2-v3-hotkey-check-2026-12-11/README.md) for the v5 bytes. **No upload was made.**

| | |
|---|---|
| Candidate | [`forks/fork_2/agent_v5.py`](../../../forks/fork_2/agent_v5.py) (U5), 795,366 bytes, SHA-256 `b5fd377ce3738ced0cd0b88e815105da956e34260809a7709f48b617fdde36a3`, frozen in `2edd64a89` from build `7a95eff29` |
| Line | fork_2, the fork of `sasu_v8` (public since 2026-12-10 01:31:23 UTC) |
| Proposed | Wallet `emerald`, hotkey **`hot2`** (UID 188), agent `train`: the hotkey that carries fork_2 |
| Recommendation | **Recommended**, on the conditions below. The same hotkey and agent as the v3 check, which stays valid for v3 |
| Final choice | Open: the user chooses between v3 and v5 for race 51, and uploads |

**Conditions before upload:**
- Wesley's review of the v4-to-v5 change (v5's plan and build log);
- the user's authenticated check of `emerald`/`hot2`: registration, cooldown and `can_submit`, and the provider
  state.

## 1. Coldkey inventory (emerald)

Unchanged since the v3 check: no fork_2 version has been uploaded since. This session did not read the wallet files
or the authenticated agent listing.

## 2. Submission form

- **Same line, new version.** v5 is fork_2's version 5 under the same agent name. It is not a second line on the
  coldkey.
- **Models.** v5 keeps the source's models (claude-haiku-5.5, claude-sonnet-5.5 and gpt-6-luna), as fork rule 7
  allows.
- **The changes since v3.** D1-D5 and D8 (v4), then F1-F5 and V1-V3 (v5), from the plans
  [agent_v4](../../../forks/fork_2/update-plan-agent-v4-2026-12-11.md) and
  [agent_v5](../../../forks/fork_2/update-plan-agent-v5-2026-12-11.md).

## 3. Measurements

[`team_check.json`](team_check.json) holds the values. They come from `forks/fork_1/analysis/tools/team_check.py` on
the candidate, and from the build gate at the freeze.

| Against | Structural Jaccard | Identical functions | Shared prompt paragraphs |
|---|---|---|---|
| Team sources and submitted versions | at most 0.0124 | 0 | 0 |
| Source `sasu_v8` (public) | 0.808 (v3 0.846; v0 was accepted at 0.890) | 981 | |

### Binding checks of the fork track (AGENTS.md, public-winner forks, rule 3)

1. **Source public first.** `sasu_v8`'s code has been public since 2026-12-10 01:31:23 UTC. Re-check it on the public
   status API at staging.
2. **No unpublished code or prompts.** Pass: 0 identical functions and 0 shared long prompt paragraphs against the
   team sources, structural Jaccard at most 0.0124.
3. **Substantive reachable change.** Pass. Each v4 and v5 package is decision logic reachable from `agent_main`, with
   its own offline check (fork_2 README, build logs).

## 4. Cost

- **The ceiling.** $0.0377 per episode, with v3's pre-call check (P-cost). Its replay over 667 recorded calls of
  run37, run38 and run41 on the v5 source had no overshoot.
- **The paid smoke on these bytes.** Episodes cost $0.0144 on average in run42, at most $0.0251; and $0.0196 on
  average in baskets (run43), at most $0.0286.

No key, management key or wallet secret is recorded here.
