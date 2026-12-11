# Hotkey check: fork_2 v3 (December 11, 2026, 07:10 UTC)

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding originality checks. **No upload was made.**

| | |
|---|---|
| Candidate | [`forks/fork_2/agent_v3.py`](../../../forks/fork_2/agent_v3.py) (U3), 765,785 bytes, SHA-256 `d16586b82345581c5a0528edf6c5b6b66a826b17a47a9573ff429c5dbd2dc604`, frozen in `a303b76d5` from build `1aaac159a` |
| Line | fork_2, the fork of `sasu_v8` (public since 2026-12-10 01:31:23 UTC) |
| Proposed | Wallet `emerald`, hotkey **`hot2`** (UID 188), agent `train`: the hotkey that carries fork_2 |
| Recommendation | **Recommended**, on the conditions below |
| Final choice | Open: the author decides and the user uploads |

**Conditions before upload:**
- Wesley's short review of the v2-to-v3 change;
- the user's authenticated check of `emerald`/`hot2`: registration, cooldown and `can_submit`, and the provider
  state.

## 1. Coldkey inventory (emerald), from the team's ledgers

This session did not read the wallet files or the authenticated agent listing.

| Hotkey | Submitted versions | State |
|---|---|---|
| `hot1` | fork_1, agent `cruz`: v0 (R4.6), then v8 (R7.1, version `06b1abc7-5543-7253-8000-081956469e1a`) | `cruz` v2 was eliminated in race 50 (raw 0.1389). Under D41, fork_1 gets at most one more cycle. |
| `hot2` | fork_2, agent `train`: v0 (P-O2, version `06b1a93e-1129-7e5d-8000-8f587de472cd`, accepted 2026-12-10 11:58 UTC) | `train` v1 (= `agent_v0.py`) was eliminated in race 50 (raw 0.3389, rank 108 of 171). ORO's lifecycle page: "Submit a new version to re-qualify". The receipt allowed the next submission from 2026-12-11 05:58:27 UTC. |

## 2. Submission form

- **Same line, new version.** v3 is fork_2's version 3 under the same agent name. It is not a second line on the
  coldkey.
- **Models.** v3 keeps the source's models (claude-haiku-5.5, claude-sonnet-5.5 and gpt-6-luna), as fork rule 7
  allows.
- **The changes since v0.** Packages 1-7 (v1), then A' and E (v2), then E', A'', H, P-cost and P-gate (v3), from the
  plans [agent_v2](../../../forks/fork_2/update-plan-agent-v2-2026-12-11.md) and
  [agent_v3](../../../forks/fork_2/update-plan-agent-v3-2026-12-11.md).

## 3. Measurements

[`team_check.json`](team_check.json) holds the values. They come from `forks/fork_1/analysis/tools/team_check.py` on
the candidate, and from the build gate of `1aaac159a`.

| Against | Structural Jaccard | Identical functions | Shared prompt paragraphs |
|---|---|---|---|
| 32 team sources and submitted versions (S/M/X lines, fork_1, all submitted team versions) | at most 0.012 | 0 | 0 |
| Source `sasu_v8` (public) | 0.846 (v0 was accepted at 0.890) | 986 | |

### Binding checks of the fork track (AGENTS.md, public-winner forks, rule 3)

1. **Source public first.** `sasu_v8`'s code has been public since 2026-12-10 01:31:23 UTC. Re-check it on the public
   status API at staging.
2. **No unpublished code or prompts.** Pass: 0 identical functions and 0 shared long prompt paragraphs against 32
   team sources, structural Jaccard at most 0.012.
3. **Substantive reachable change.** Pass. Each v1-v3 package is decision logic reachable from `agent_main`, and
   each has its own offline check (fork_2 README, build logs).

## 4. Cost

- **The ceiling.** $0.0377 per episode, with the pre-call check rebuilt in v3 (P-cost). Its replay over runs 25-34
  had no ceiling overshoot.
- **The paid guards.** Episodes cost $0.0129 on average in run37, at most $0.0220; and $0.0204 on average in
  baskets (run38), at most $0.0313.

No key, management key or wallet secret is recorded here.
