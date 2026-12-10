# Hotkey check: fork_2 v0 (December 10, 2026, 11:40 UTC)

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding originality checks. No upload was made.

| | |
|---|---|
| Candidate | [`forks/fork_2/agent_v0.py`](../../../forks/fork_2/agent_v0.py) (P-O2), 747,005 bytes, SHA-256 `7c605e8d4027bafa6c90eef80ef7cd4469eb07f479439704c55aac6a6febfdb6`. Frozen in `233149d56` from the source of `34f9184b4`. |
| Line | fork_2, the fork of `sasu_v8` (public since 2026-12-10 01:31:23 UTC) |
| Proposed | Wallet `emerald`, a hotkey that carries no other line: **`hot2`** (or `hot3`). Agent name: the author's choice. |
| Not proposed | `emerald/hot1` carries fork_1 (`cruz`); a second line there would compete with it in that hotkey's selection. The `ridge` hotkeys carry the team's S0, M0 and X0 lines. |
| Recommendation | **Recommended with cautions** (below) |
| Final choice | `emerald`/`hot2` (UID 188), agent `train`: the recommendation was followed. Accepted 2026-12-10 11:58 UTC ([ledger](../fork2-v0-emerald-hot2-2026-12-10/README.md)). |

## 1. Coldkey inventory (emerald), from the team's ledgers

This session did not read the wallet files or the authenticated agent listing; the wallets are root-only. The
user's authenticated check must supply, for the chosen hotkey: registration, cooldown and `can_submit`, and the
provider state.

| Hotkey | Submitted versions | Notes |
|---|---|---|
| `hot1` | fork_1 v0 (R4.6), `cruz`, version `06b193ab-a24d-7710-8000-63ad31080bf3`, 2026-12-09 11:25:46 UTC ([ledger](../fork-venus-r4-emerald-hot1-2026-12-09/ledger.json)). Code hidden until 2026-12-14 11:25 UTC. | fork_1 v5 is its frozen next version |
| `hot2`, `hot3` | none recorded | Registration not recorded in the ledgers |

## 2. Submission form

fork_2 is a different line from everything on `emerald`:
- **Source.** fork_1 is a VENUS v10 fork; fork_2 is a `sasu_v8` fork.
- **Code and prompts.** They share no code or prompt (section 3).
- **Models.** fork_2 keeps its source's models (claude-haiku-5.5, claude-sonnet-5.5 and gpt-6-luna), as fork rule 7
  allows.

## 3. Measurements

[`measurements.json`](measurements.json) holds the values. They are computed on whole files with
`build_fork.features` and `team_check.paragraphs`.

| Against | Structural Jaccard | Containment of candidate / of other | Identical functions | Prompt Jaccard | Shared prompt paragraphs |
|---|---|---|---|---|---|
| emerald/hot1 `cruz` (fork_1 v0) | 0.005 | 0.005 / 0.054 | 0 | 0.009 | 0 |
| ridge/hot1 S0 v19 `free` | 0.009 | 0.013 / 0.029 | 0 | 0.0 | 0 |
| ridge/hot2 M0 v19 `win`, M0 v21 | 0.010 | 0.015 / 0.029 | 0 | 0.0 | 0 |
| ridge/hot3 X0 v19 `mind`, X0 v33 `find_goods` | 0.012 | 0.022 / 0.026 | 0 | 0.0 | 0 |
| Source `sasu_v8` (public) | 0.890 | 0.919 / 0.966 | 1,004 | 0.946 | 177 |

### Binding checks of the fork track (AGENTS.md, public-winner forks, rule 3)

1. **Source public first.** `sasu_v8`'s `code_available_at` is 2026-12-10 01:31:23 UTC, before any upload today.
   Re-check it on the public status API at staging.
2. **No unpublished code or prompts.** Pass. The extended
   [`team_check.py`](../../../forks/fork_1/analysis/tools/team_check.py) compared the candidate with 29 team
   sources:
   - every submitted team version;
   - the S/M/X sources, the X-family version files and the release artifacts;
   - every fork_1 version file and build.

   The result: 0 identical functions, 0 shared long prompt paragraphs, structural Jaccard at most 0.012.
3. **Substantive reachable change.** Every change from P-A to R-O2 is new or changed decision logic reachable from
   `agent_main`, with offline execution cases under `forks/fork_2/checks/`. In 138 recent paid episodes (runs 16-22)
   their trace points ran:
   - per-item question settling in 120;
   - the targeted final check in 129;
   - the price-key reading in 130;
   - scaled call caps in 18;
   - light planning in 12;
   - the pre-call spend check in 6;
   - the checkout swap and forced-finish rules in 5;
   - the re-cart hold in 2;
   - the code-only pass in 1.

   Paths not hit in these runs (twin merging, cart rebuilding) have offline execution cases.
4. **Static anti-cheating.** Pass. The gate (`build_fork.py --line fork_2`) found no security fault, identity finding
   or explanatory text. The accepted collisions are the common words "free" and "single".

**Measured and recorded (not binding).** Against all 355 archived public agents, the highest are the source line:
- `sasu_v8`: 0.890;
- `sasu_v1`: 0.866;
- a public `claims-suite160-race46`: 0.820.

Everything else is at most 0.186.

## 4. The proposed hotkey's own history

`emerald/hot2` and `hot3` carry no recorded version, so nothing on them is compared or replaced.

## 5. Outside the coldkey

All binding checks pass (section 3). ORO compares every miner, so this holds whatever wallet is chosen.

## Evidence on the candidate

| Evidence | Result |
|---|---|
| R20 qualifying replica, these exact bytes (run22) | 28/30 plus 1 unjudged; $0.0142 per episode (max $0.0307). The replica scored fork_1 R4.6 22/30 against its real 0.70, so v0 is expected to pass the 0.55 gate comfortably. |
| Four-goal replica baskets (run20, the P-N source; R-O1 and R-O2 do not touch basket paths) | 15/24 goals, 2 of 6 complete |
| Run cost (AGENTS.md rules 1, 3, 4) | Projection with the validator's share: qualifying $0.63 of $1.60; race about $2.29 of $4.00. Ceiling $0.0377 per episode with a pre-call check. Key refusals read as the validator reads them. |

## Recommendation: recommended with cautions

The line is new to the coldkey, and the candidate shares nothing with any team version or unpublished source.

**Cautions:**
1. **Similarity to the public source.**
   - Against `sasu_v8` the candidate is at structural Jaccard 0.890, prompt Jaccard 0.946, with 1,004 identical
     functions and 177 shared long prompt paragraphs.
   - ORO does not count public code against a miner. Public cross-miner forks passed at 0.912-0.962, one with
     identical prompts ([calibration](../../fork-similarity-calibration/README.md)).
   - But the team's VENUS fork R3 was rejected (`param`) at 0.969 / 0.947 for a cause never resolved.
   - A rejection takes the 18-hour cooldown on the chosen hotkey and creates no version.
2. **Incomplete inventory.** Before the upload, the user's authenticated check confirms:
   - that `emerald/hot2` (or `hot3`) is registered and carries no version;
   - its cooldown and `can_submit`;
   - the provider state.
3. **Source public at staging.** Re-check `sasu_v8`'s `code_available_at` on the public status API.
4. **Cost record.** Record the cost projection above in the submission ledger, as AGENTS.md requires for forks.

## Upload, when decided (the user runs it; never record keys)

```bash
cd /work/_tensor/oro/private/oro
F=forks/fork_2/agent_v0.py
test "$(sha256sum "$F" | cut -d' ' -f1)" = 7c605e8d4027bafa6c90eef80ef7cd4469eb07f479439704c55aac6a6febfdb6 \
  && test "$(wc -c < "$F")" = 747005 && echo staged-ok
oro inference status --wallet-name emerald --wallet-hotkey hot2 --base-url https://api.oroagents.com
oro submit --wallet-name emerald --wallet-hotkey hot2 --agent-name <name> \
  --agent-file forks/fork_2/agent_v0.py --base-url https://api.oroagents.com
```

Record the receipt (version id, `next_allowed_at`) in a new ledger under `notes/submissions/`, with the cost
projection, and whether this recommendation was followed.
