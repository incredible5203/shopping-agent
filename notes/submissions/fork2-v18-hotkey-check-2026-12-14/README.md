# Hotkey check and staging: fork_2 v18 on emerald/hot2 for race 54 (December 14, 2026, 14:12 UTC, commit `581b850d0`)

This is the check and recommendation required by
[AGENTS.md, "Submission wallet and hotkey: check, then recommend"](../../../AGENTS.md#submission-wallet-and-hotkey-check-then-recommend-user-december-9-2026),
together with the fork track's binding checks and the staging. **No upload was made.**

**The user's instruction** (translated): "Submit v18 to race 54. Proceed with the pre-registration and the hotkey
check." It follows the [assessment of Wesley's v18 review](../../review-fork2-v18-wesley-2026-12-14/assessment-kevin.md),
which recommends v18 for race 54.

| | |
|---|---|
| Candidate | [`forks/fork_2/agent_v18.py`](../../../forks/fork_2/agent_v18.py) (U19), **788,651 bytes**, SHA-256 `9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7`. Frozen in `66d377692`; source bytes from build `890e06a09` |
| Line | fork_2, the fork of `sasu_v8` (public since 2026-12-10 01:31:23 UTC) |
| Proposed | wallet `emerald`, hotkey **`hot2`** (`5G1ZDXqu…7UfUB`, UID 188), agent `train`: the line's hotkey since v0 |
| Race | Race 54: `QUALIFYING_OPEN`, closes **2026-12-14 19:00 UTC** (14:00 EST); threshold 0.55; 141 qualifiers at 14:01 UTC |
| Race judge | Pre-registered before the upload: [section 7 of the pre-registration](../../../forks/fork_2/analysis/race53/preregistration-race53.md), with Wesley's readout D1-D5 by reference |
| Recommendation | **Recommended with cautions** (section 6) |
| Final choice | The user uploads |

This session read no wallet file, no key and no authenticated listing.

## 1. Coldkey inventory (emerald), from the team's ledgers and the public status API (read 14:01 UTC)

| Hotkey | Submitted versions (line, agent) | State |
|---|---|---|
| `hot1` (`5FhYk5vJ…`) | fork_1, agent `cruz`: v0 (R4.6), then v8 (R7.1, `06b1abc7-…`) | `cruz` v2 was eliminated in race 50 |
| `hot2` (`5G1ZDXqu…`, UID 188) | fork_2, agent `train`: v0 (`06b1a93e-…`), v8 (`06b1c18e-…`), v13, v17 (`06b1ec75-…`, version 4) | `train` v4 (v17): `ELIGIBLE`, final score 0.9167, **eliminated in race 53** (race score 0.1565). Code public from 2026-12-18 16:27 UTC |

- **No emerald line is in race 54.** Neither of emerald's hotkeys is among race 54's 141 qualifiers.
- **Of the team's five hotkeys, only `ridge`/`hot1` is.** It carries `me` (fork_3 v0, `SCORED`, 0.8833).
- **The control is in the race's qualifiers.** `sasu_v8` (`SCORED`, 0.8167) and XING v2 (`INCUMBENT`, 0.8667) are
  both there.
- **The submission window.** v17's receipt allowed the next submission from 2026-12-14 10:27:08 UTC, which has
  passed. Only one submission fits before qualifying closes: the new receipt sets the next allowed time again.

## 2. Submission form

- **Same line, new version.** v18 is fork_2's next version under the same agent name, on the hotkey that carries the
  line. ORO never compares a hotkey's own earlier versions.
- **Why only this hotkey.**
  - v18 differs from v17 in 14 functions, one new function and four constants (build log).
  - v17's code (`train` v4) is unpublished until 2026-12-18 16:27 UTC.
  - So v18 on any other hotkey would carry unpublished code that `train` holds.
- **The agent name `train`** does not occur in the artifact as a word (`grep -ciw train`: 0).
- **Models.** The source's own (claude-haiku-5.5, claude-sonnet-5.5, gpt-6-luna), unchanged since v0, as fork rule 7
  allows.
- **What changed since v17** (`train` v4): B, C and D of Wesley's
  [v18 briefing](../../fork2-phase1-phase2-wesley-2026-12-13/v18-briefing.md). See the
  [build log](../../../forks/fork_2/build-log-agent-v18.md).

## 3. Measurements

**The team check.** [`team_check.py`](../../../forks/fork_1/analysis/tools/team_check.py) ran on the candidate's bytes
([out](team_check.out), [json](team_check.json)): 34 team sources and submitted versions. Public inheritance is set
apart by [`team_overlap_public.py`](../../../forks/fork_3/analysis/v0-build/team_overlap_public.py)
([out](team_overlap_public.out)).

| Against | Structural Jaccard | Identical functions | Shared long prompt paragraphs |
|---|---|---|---|
| Every team source and version except fork_3 (S0, M0, X0 on ridge, fork_1 on emerald/hot1, the S/M/X sources) | at most 0.0124 | 0 | 0 |
| fork_3 v0 (`me` on ridge/hot1, racing in race 54) | 0.077 | 138 (85 distinct, normalised) | 82 |
| | | **of them not in any public agent: 0** | **of them not in any public agent: 0** |
| The source `sasu_v8` (public; the build gate) | 0.811 (v17 0.823) | | prompt Jaccard 0.892 |

**The fork_3 overlap is public inheritance.** `sasu_v8` and XING v2 both descend from the public agent `Cairn`. Every
shared function and paragraph also occurs in a public agent. The same overlap was measured from fork_3's side before
its upload (its [hotkey check](../fork3-v0-ridge-hot1-2026-12-14/README.md), section 3).

## 4. The fork track's binding checks (AGENTS.md, public-winner forks, rule 3)

1. **The source is public first.** `sasu_v8`'s code has been public since 2026-12-10 01:31:23 UTC. Public code stays
   public (the user, December 11).
2. **No unpublished code or prompts.** Pass, with public inheritance set apart (section 3).
3. **Substantive reachable change.**
   - 157 substantive reachable changes against the source (v17: 152), none unreached
     ([source_similarity.out](../../../forks/fork_2/analysis/v18-build/out/source_similarity.out)).
   - **v18's own changes ran in the paid exit judge** (656 episodes). The trace kinds of B (`named_cart_kept`,
     `review_stands`) and C (`plan_unlisted`, `respelt`) occur in its records: 35, 5, 8 and 42 files.
   - D shows in the 5 basket episodes that spent past the old line of $0.0377
     ([ceiling_v18.out](../../../forks/fork_2/analysis/v18-build/out/ceiling_v18.out), part 1).
4. **Static anti-cheating.** The build gate ([`dist/gate-v18.json`](../../../forks/fork_2/dist/gate-v18.json))
   passes. It finds no security fault, no task, race or validator identity, no team identity and no explanatory
   text.

## 5. Cost

- **The ceiling.** $0.0489 an episode for calls of the light model, and $0.0377 for heavy calls, checked before every
  call. AGENTS.md's run-cost rules 1 and 3 state this for forks since `33b3e54a4`.
- **The worst case.**
  - Qualifying, every task at its ceiling with the validator's $0.0067: $1.67 of $2.
  - A race: $5.00 of $5, the cap itself.
- **Measured on these bytes** (exit judge, 656 episodes):
  - **mean per episode:** $0.0136 on one item, $0.016 to $0.019 on baskets of two to five goals;
  - **dearest:** $0.0427;
  - **no episode above $0.0489.**
- **A race at race 53's mix of items:** about $1.45 for the agent, $2.05 with the validator's share, 41% of the cap
  (Wesley's v18 review, F5).

## 6. Recommendation: recommended with cautions

**The line is not active on another hotkey, the hotkey is the line's own, and nothing is shared beyond public code.**

**Cautions:**
1. **The worst case equals the cap.** If every task spent its full ceiling, the run would reach $5.00, and any
   estimate error would trip the validator's cutoff. The expected spend is about $2.05. The user accepted this with
   the ceiling decision. D1 of the readout watches it.
2. **Two of the team's lines in one race.** fork_3 v0 and v18 share 85 distinct functions and 82 paragraphs, all
   inherited from public code. ORO does not count public code, but it publishes no detector. The structural Jaccard
   between them is 0.077.
3. **`emerald`/`hot2`'s registration** was last proved by the v17 upload on December 13. The CLI refuses an
   unregistered hotkey. The user's check comes first.
4. **The account.** See section 7.

## 7. Upload (the user runs it; never record keys)

**Before the upload, the user's own checks.**
1. `emerald`/`hot2` is registered on subnet 15, and the hotkey can submit.
2. OpenRouter is connected and set as the default (`inference status` below shows `openrouter  yes  yes  <updated>`).
3. **The account behind the hotkey's management key** covers qualifying (at most $1.67) and a race (expected about
   $2.05, at most $5). The headroom command is below.
   - **If it is the same account as `ridge`/`hot1`'s,** fork_3's race also draws on it (expected about $3.5, at most
     $5).
   - **If it is the account of this session's evaluation key,** that account had $17.85 left after v18's paid runs.
4. **No local paid run on either account** while the qualifier or race 54 runs. This session plans none.

**The account's balance, read with the management key** (numbers only; the key is typed, never shown or recorded):

```bash
cd /work/_tensor/oro/private/oro
( umask 077; f=$(mktemp /dev/shm/k.XXXXXX); read -rs -p 'key: ' K; echo; printf '%s' "$K" > "$f"; unset K
  python3 -I -B forks/fork_3/analysis/v0-build/key_headroom.py "$f" 7; rm -f "$f" )
```

It prints the account's credit used and left, and `not enough …` if less than $10 is left: v18's worst case of $6.67
plus $3.

**Setting the key again** (asked by the user, December 14, about 14:20 UTC).
- The key ORO stores for the hotkey must be an OpenRouter **management key**
  (https://openrouter.ai/settings/management-keys), on the account that is to pay.
- The block reads the key once, typed and not shown. It checks the account's balance, then connects the key and sets
  OpenRouter as the default.
- **Connect before the upload.** The default applies from the next claimed evaluation, so qualifying uses the key
  connected at that time.
- The key passes to `oro` as an argument. It stays out of the shell's history, but other users of the machine can see
  it in the process list while the command runs.

```bash
cd /work/_tensor/oro/private/oro
W="--wallet-name emerald --wallet-hotkey hot2 --base-url https://api.oroagents.com"
( umask 077; read -rs -p 'management key: ' K; echo
  f=$(mktemp /dev/shm/k.XXXXXX); printf '%s' "$K" > "$f"
  python3 -I -B forks/fork_3/analysis/v0-build/key_headroom.py "$f" 7; ok=$?; rm -f "$f"
  if [ $ok -eq 0 ]; then
    .venv-oro-cli/bin/oro inference connect openrouter --api-key "$K" $W \
      && .venv-oro-cli/bin/oro inference set-default openrouter $W
  else echo 'under $10 left: not connected'; fi
  unset K )
.venv-oro-cli/bin/oro inference status $W
```

- **Read the status line:** `openrouter  yes  yes  <updated>`, with the updated time just now.
- **The old management key** can be deleted on OpenRouter after that. Nothing of `emerald`/`hot2` is evaluating now.
  Do not delete the key of `ridge`/`hot1`: fork_3 races on it in race 54.

**The upload:**

```bash
cd /work/_tensor/oro/private/oro
F=forks/fork_2/agent_v18.py
test "$(sha256sum "$F" | cut -d' ' -f1)" = 9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7 \
  && test "$(wc -c < "$F")" = 788651 && echo staged-ok
test "$(grep -ciw train "$F")" = 0 && echo name-ok
.venv-oro-cli/bin/oro inference status --wallet-name emerald --wallet-hotkey hot2 --base-url https://api.oroagents.com
.venv-oro-cli/bin/oro submit --wallet-name emerald --wallet-hotkey hot2 --agent-name train \
  --agent-file forks/fork_2/agent_v18.py --base-url https://api.oroagents.com
```

**Afterwards.**
- **Record the receipt** (version id, `next_allowed_at`) and the server status in a new ledger,
  `notes/submissions/fork2-v18-emerald-hot2-2026-12-14/`, as for v17.
- **Pin.** `train` v4 (v17) was eliminated in race 53, so auto-pick can only choose the new version. Check after
  qualifying that the new version shows among race 54's qualifiers. Pin and unpin are locked during
  `QUALIFYING_CLOSED` and `RACE_RUNNING`.
- **Qualifying feedback.** Read it after the qualifier.
- **After race 54:**
  - the pre-registered judge (sections 1-7);
  - Wesley's readout D1-D5 and R1-R8;
  - fork_3's readout.

**Fallback.** v17 is eliminated and is not a fallback. If v18 does not qualify, there is no other fork_2 candidate
for race 54.

No key, management key or wallet secret is recorded here.
