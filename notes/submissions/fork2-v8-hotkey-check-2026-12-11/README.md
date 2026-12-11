# Hotkey check: fork_2 v8 (December 11, 2026, about 15:40 UTC)

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding originality checks. It repeats the
[v6 check](../fork2-v6-hotkey-check-2026-12-11/README.md) for the v8 bytes. **No upload was made.**

| | |
|---|---|
| Candidate | [`forks/fork_2/agent_v8.py`](../../../forks/fork_2/agent_v8.py) (U9), 799,695 bytes, SHA-256 `1dab23efda5ac369ae9c0045b50c0ef3b59fd5c3e0b88b7b5454d1c705adf5cd`, frozen in `c1a74c231` from build `a50e257d4` |
| Line | fork_2, the fork of `sasu_v8` (public since 2026-12-10 01:31:23 UTC) |
| Proposed | Wallet `emerald`, hotkey **`hot2`** (UID 188), agent `train`: the hotkey that carries fork_2 |
| Recommendation | **Recommended**, on the condition below. The user made v8 the submission candidate (December 11, about 15:30 UTC), after Wesley's review of the v7-to-v8 change ([review](../../review-fork2-v8-2026-12-11/README.md): fit to replace v6) |
| Final choice | The user uploads |

**Condition before upload:** the user's authenticated check of `emerald`/`hot2`: registration, cooldown and
`can_submit`, and the provider state.

## 1. Coldkey inventory (emerald)

Unchanged since the v3 check: no fork_2 version has been uploaded since. This session did not read the wallet files
or the authenticated agent listing.

## 2. Submission form

- **Same line, new version.** v8 is fork_2's version 8 under the same agent name. It is not a second line on the
  coldkey.
- **Models.** v8 keeps the source's models (claude-haiku-5.5, claude-sonnet-5.5 and gpt-6-luna), as fork rule 7
  allows.
- **The changes since v3.** D1-D5 and D8 (v4), F1-F5 and V1-V3 (v5), the v5 review's fixes (v6), R1 and R2 (v7), and
  the v7 review's fixes (v8). See the [fork_2 README](../../../forks/fork_2/README.md) and the build logs v4-v8.

## 3. Measurements

[`team_check.json`](team_check.json) holds the values. They come from `forks/fork_1/analysis/tools/team_check.py` on
the candidate, and from the build gate at the freeze.

| Against | Structural Jaccard | Identical functions | Shared prompt paragraphs |
|---|---|---|---|
| Team sources and submitted versions | at most 0.0124 | 0 | 0 |
| Source `sasu_v8` (public) | 0.798 (v3 0.846; v0 was accepted at 0.890) | 979 | |

### Binding checks of the fork track (AGENTS.md, public-winner forks, rule 3)

1. **Source public first.** `sasu_v8`'s code has been public since 2026-12-10 01:31:23 UTC. The user decided that no
   re-check is needed at staging, because public code stays public (December 11, about 15:35 UTC: "sasu_v8 was made
   public once, so there is no need to check whether it is still public.", translated).
2. **No unpublished code or prompts.** Pass: 0 identical functions and 0 shared long prompt paragraphs against the
   team sources, structural Jaccard at most 0.0124.
3. **Substantive reachable change.** Pass. Each change from v4 to v8 is decision logic reachable from `agent_main`,
   with its own offline check (fork_2 README, build logs).

## 4. Cost

- **The ceiling.** $0.0377 per episode, with v3's pre-call check (P-cost). Its replay over run37, run38, run48 and
  run49 on the v8 source had no overshoot.
- **The paid smoke on these bytes.**
  - run50 (replica): $0.0137 per episode on average, at most $0.0244.
  - run51 (baskets): $0.0177 on average, at most $0.0307.

## Upload (the user runs it; never record keys)

**Staging facts.**
- The bytes are checked by hash and size below.
- The agent name `train` occurs nowhere in the artifact as a word (`grep -cw train`: 0).
- The ORO CLI is at `.venv-oro-cli/bin/oro`; `oro` is not on the PATH of this session's shell.

```bash
cd /work/_tensor/oro/private/oro
F=forks/fork_2/agent_v8.py
test "$(sha256sum "$F" | cut -d' ' -f1)" = 1dab23efda5ac369ae9c0045b50c0ef3b59fd5c3e0b88b7b5454d1c705adf5cd \
  && test "$(wc -c < "$F")" = 799695 && echo staged-ok
.venv-oro-cli/bin/oro inference status --wallet-name emerald --wallet-hotkey hot2 --base-url https://api.oroagents.com
.venv-oro-cli/bin/oro submit --wallet-name emerald --wallet-hotkey hot2 --agent-name train \
  --agent-file forks/fork_2/agent_v8.py --base-url https://api.oroagents.com
```

**Afterwards.**
- Record the receipt (version id, `next_allowed_at`) in a new ledger under `notes/submissions/`, as for v0
  (`fork2-v0-emerald-hot2-2026-12-10`).
- Follow the qualifying result on the public status API.

No key, management key or wallet secret is recorded here.
