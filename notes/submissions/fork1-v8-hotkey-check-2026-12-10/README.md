# Hotkey check: fork_1 v8 on emerald/hot1 (December 10, 2026, 14:35 UTC)

The check required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding originality checks. Kevin's session ran
it after the handover. The user asked only whether `emerald`/`hot1` can take
the upload. No upload was made.

| | |
|---|---|
| Candidate | [`forks/fork_1/agent_v8.py`](../../../forks/fork_1/agent_v8.py) (R7.1), 164,407 bytes, SHA-256 `165c112e7f58ab96d94122a522be3ee312ade9e15494df0ccb86352eb36a27a5` |
| Proposed | `emerald`/`hot1`, as the next version of the line that holds `cruz` (fork_1 v0) |
| Verdict | **Submittable on `emerald`/`hot1`.** The user's authenticated check of registration, `can_submit` and provider state comes at upload. |
| Final choice | `emerald`/`hot1`, agent `cruz`: accepted 2026-12-10 14:51 UTC as version `06b1abc7…` ([ledger](../fork1-v8-emerald-hot1-2026-12-10/README.md)) |

## 1. Coldkey inventory (`emerald`)

The inventory comes from the team's ledgers and the public status API at 14:30
UTC. Wallet files were not read.

| Hotkey | Versions | Public status |
|---|---|---|
| `hot1` | fork_1 v0, `cruz` v1, version `06b193ab…`, submitted 2026-12-09 11:25:46 UTC. One rejected attempt, R3 `param` on December 8, created no version and counts for nothing. | ELIGIBLE (0.70), not an active qualifier for race 50, code hidden until 2026-12-14 |
| `hot2` | fork_2, `train` v1, version `06b1a93e…`, submitted 2026-12-10 11:58:25 UTC | ELIGIBLE (0.9333), active qualifier for race 50 |

## 2. Submission form and measurements

- **Same hotkey (`hot1`), same line.** v8 continues fork_1, the VENUS v10 fork.
  A hotkey's own earlier versions are never compared.
- **Other hotkey (`hot2`), other line.** fork_2 is the `sasu_v8` fork. Against
  `train` v1 (`forks/fork_2/agent_v0.py`), v8 measures structural Jaccard
  0.0078, 0 identical normalised functions and 0 shared long prompt
  paragraphs. There is no duplicate inside the coldkey.

## 3. Binding checks of the fork track

| Check | Result |
|---|---|
| 1. Source public first | Pass. VENUS v10 has been `RELEASED` since 2026-12-08 01:20 UTC. |
| 2. No unpublished code or prompts | Pass. `team_check.py` made 25 comparisons: every submitted team version, the S/M/X sources and version files, and fork_2's files. The maximum structural Jaccard is 0.0093, with 0 identical functions and 0 shared prompt paragraphs. |
| 3. Substantive reachable change | Pass. fork_1 is a re-implementation: structural Jaccard 0.0072 against VENUS. |
| 4. Static anti-cheating | Pass. The gate found no security fault, identity finding, team identity string or explanatory text. The size is below 900,000 bytes. |

**Recorded, not binding.** The highest similarity against the archived public
agents is 0.0102, with 1 identical function against public
`06ae7117…`. Public code is not counted against a miner.

## 4. Proposed hotkey's state

- **Cooldown.** It ended at 05:25:47 UTC, the receipt's `next_allowed_at`
  after `cruz`. No later submission on `hot1` is recorded.
- **Run-cost rules.** They hold: a ceiling of $0.0377 with a cache-aware
  pre-call check, refusals read as the validator reads them, and a
  projection of about $0.62 of $1.60 for qualifying.

## Upload, when decided (the user runs it; never record keys)

```bash
cd /work/_tensor/oro/private/oro
F=forks/fork_1/agent_v8.py
test "$(sha256sum "$F" | cut -d' ' -f1)" = 165c112e7f58ab96d94122a522be3ee312ade9e15494df0ccb86352eb36a27a5 \
  && test "$(wc -c < "$F")" = 164407 && echo staged-ok
oro inference status --wallet-name emerald --wallet-hotkey hot1 --base-url https://api.oroagents.com
oro submit --wallet-name emerald --wallet-hotkey hot1 --agent-name <name> \
  --agent-file forks/fork_1/agent_v8.py --base-url https://api.oroagents.com
```

Record the receipt in a new ledger under `notes/submissions/`, with the cost
projection.
