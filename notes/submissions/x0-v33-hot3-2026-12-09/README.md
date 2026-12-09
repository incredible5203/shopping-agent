# X0 v33 submitted on hot3 (December 9, 2026)

**Status: submitted and ACCEPTED** at 12:03:37 UTC as `find_goods`, version `06b19439-9274-763b-8000-f3946ec62b13`
(suite 160, version number 1). The next submission on hot3 is allowed from 2026-12-10 06:03:42 UTC. The CLI reported
808,894 bytes and `connected=openrouter, default=openrouter`. The exact attempt is in [ledger.json](ledger.json).
At 12:04 UTC the public status was `RUNNING`, with 2 required successes, 0 successes and 2 runs active. No key, wallet
secret or authentication session is recorded here.

`ACCEPTED` means the submission was admitted, not that it qualified. The qualifying outcome is added below when
known.

## Artifact

| Field | Value |
|---|---|
| Artifact | `miners/03_mixed_adaptive/agent.py` at build commit `50aeef122` (byte-equal to `implementations/mixed_adaptive/agent.py`) |
| Identity | `mixed_adaptive.orchestrator.v33` |
| Bytes / SHA-256 | 808894 / `92cf324104b0f1596b990071444f425b9553c1ce33c38d96564565586b305d07` |
| Wallet / hotkey | `ridge` / `hot3` (the X family's hotkey; its earlier version X0 v19 was submitted as `mind` on December 7, 2026) |
| Agent name | The user's choice at submission |
| Models | OpenRouter; Haiku 5.5 (light), Sonnet 5 (specialist), GPT-6 Luna (fallback); reasoning disabled or effort none |

## Why this program

The R19 paid judgement measured X0 v32 (`f34ea531…`, build `4e87117cd`) as one batch (decision D10):

| Run | Goals | Correct | Wrong orders / declines | Errors / hung | Projected run cost |
|---|---:|---:|---:|---:|---:|
| [run7-x0v32-30](../r19-paid-eval-2026-12-08/run7-x0v32-30/) (R16 LiveWorld, the 30 public goals) | 30 | 22 (0.733) | 0 / 0 | 0 / 0 | $0.93 |
| [run8-x0v32-mixed](../r19-paid-eval-2026-12-08/run8-x0v32-mixed/) (three world styles) | 10 | 6 (0.60) | 0 / 0 | 0 / 0 | $0.94 |

v33 is v32 with submission hygiene only. ORO bans a hotkey for a hard-coded task identifier and rejects code it
reads as tuned to the task suite. The VENUS fork was rejected twice on December 8 under the anti-cheating policy.
R19 comments and docstrings in v32 carried 16 task-identifier prefixes ("t-" plus four hex digits) and verbatim
public goal sentences. v33 removes them.

- The AST, with docstrings and the identity literal blanked, equals run 7's paid artifact
  (`run7-x0v32-30/artifacts/X0-f34ea531.py`). No code statement changed.
- `tests/test_six_candidate_r19_x0_package9.py` pins this equality. It also checks that no task-identifier pattern
  appears anywhere in the source, and that no six-word sequence of a public goal request appears in a comment or a
  docstring.
- ORO accepted the earlier hot3 version (X0 v19), which contained neither.

## Checks

| Check | Result |
|---|---|
| R19 checkpoint (source stage) | Passes. X0 artifact equals source; frozen S and M sources and artifacts are byte-identical; the miner registry's S and M rows are unchanged |
| Builder preflight | UTF-8, single entry point, 808,894 bytes (under the 900,000 builder limit and the 1 MB rule) |
| Model contract | Approved roles only, non-thinking controls, model override restricted to approved roles |
| Similarity to other hotkeys' submitted agents ([similarity.json](similarity.json)) | S0 v19 (hot1) 0.0126 structural, 0 identical functions; M0 v19 (hot2) 0.0140, 1; M0 R17 (hot2) 0.0144, 1; prompt Jaccard at most 0.0006 |
| Similarity to public winners | 336 files (`winners/agents`, `winners/research/raw-leaders`) and VENUS v10: at most 0.0122 structural, 0 identical functions, prompt 0 |
| Similarity to this hotkey's own earlier version (X0 v19) | 0.579 structural, 217 identical functions, prompt 0.63. This is an update of the same miner, not another miner's code |
| Task identifiers / quoted goal text | None (package-9 tests) |
| `verify_strategy_delivery.py` (all three families) | Fails on `single_precision` only: the frozen S0 source is v27 (R18) while its built artifact and manifest are v25. This predates R19 and does not involve X0; the `mixed_adaptive` manifest equals the v33 source |
| Full precheck on build commit `50aeef122` (07:50-08:09 UTC) | **Clean.** 29,173 tests, 0 failures; matrix loses no completion (X0 88); structure X0-X1 0.0269, X0-X2 0.0095, X0-fork 0.0048, no identical function or new shared long text |

The X1 (`agent_v1.py`) and X2 artifacts are not built, because X1 and X2 stopped for this cycle (decision D9). The
checkpoint's `final` stage requires every X artifact, so the source stage is the applicable release check for this
X0-only submission.

**Build note.** `prepare_miners.py` refuses a partial build while an unselected family's source differs from its
artifact. S0's source is v27 from R18, while its frozen artifact is v25. The X0 build therefore presented the frozen
S and M families to the builder as their existing registry rows and artifact bytes. The build script is recorded in
the R19 remediation record, section 19. It asserts that only the mixed family's files and the registry's mixed rows
change.

## Staging (stops on any mismatch before `oro submit` runs)

```bash
set -euo pipefail
cd /work/_tensor/oro/private/oro
COMMIT=50aeef122
ARTIFACT=miners/03_mixed_adaptive/agent.py
SHA256=92cf324104b0f1596b990071444f425b9553c1ce33c38d96564565586b305d07
BYTES=808894
IDENTITY=mixed_adaptive.orchestrator.v33
STAGE=/tmp/oro-stage-x0-v33
mkdir -p "$STAGE"
git -c safe.directory="$PWD" show "$COMMIT:$ARTIFACT" > "$STAGE/agent.py"
echo "$SHA256  $STAGE/agent.py" | sha256sum -c -
test "$(wc -c < "$STAGE/agent.py")" -eq "$BYTES"
grep -q "^IMPLEMENTATION_ID = .$IDENTITY.$" "$STAGE/agent.py"
```

Then submit `$STAGE/agent.py` with the ORO CLI, using wallet `ridge` and hotkey `hot3`. Check that the CLI reports
808,894 bytes. Before submitting, confirm the current race state and qualifying deadline; earlier rounds closed
qualifying at 19:00 UTC.

## Risks still open

- The score comes from the public goals on the local R16 LiveWorld and from the frozen mixed set. ORO's live proxy
  and worlds may behave differently. An earlier zero-step live failure (R17 M0) was never reproduced offline.
- ORO's static-analysis rules are not published. The checks above follow what the fork rejections taught. They
  cannot prove acceptance.

## Qualifying outcome (observed 12:07 UTC): final score 0.0

Raw public responses are in [raw/](raw/): status, runs, problems with the 30 qualifying goal texts, and the 60
episode feedback files.

| Run | Validator score | Inference calls / failures | Episodes |
|---|---:|---:|---|
| `06b19439-f2e7…` | 0.0 | 963 / 0 | 30 completed, all `did_not_finish` |
| `06b1943a-0a5f…` | 0.0 | 933 / 0 | 30 completed, all `did_not_finish` |

- The agent ran. It made about 31 model calls and 18-32 world steps per episode, and asked the shopper questions.
- Every one of the 60 episodes ended `agent_stopped` with `termination_code=no_final_order`. None put an item in the
  trolley or checked out. None ended near its step limit: X0 stopped itself.
- **Cause: the qualifying world is not the world our paid evaluation used.** The qualifying runtime is ORO-Bench
  (`oro.world.contract.8`, runtime 4.0.0, catalogue epoch `w-2385fe7c5e6d`).
  - **Catalogue size.** It searches a large real catalogue. Searches returned a median of 52 listings and up to 750
    ("router": 750; "prescription glasses": 653), and 39% returned 100 or more.
  - **Listing quality.** Listings are real, noisy product records: near-duplicate titles, facts such as
    `power_lenses: 0.1-0.4` and `options: yellow / -400°`, and accessories filed under the product's own aisle (the
    "Routers" aisle holds wall mounts, antennas and restart cables).
  - **The shopper.** It reveals hidden needs ("I've ruled out everything but 100-499 mbps under maximum download
    speed").
  - **Our local world.** The R16 `LiveWorld`, used by every R19 paid run, builds about 7 clean synthetic listings per
    goal (7 for t-0040) with labelled trap roles. It used real model output but not the real environment, so 22/30
    there did not predict qualifying.
- **Why X0 stops there.** X0 buys only what it can prove: membership, every attribute, and a cheapest-choice
  certificate over the search's full scope. On hundreds of noisy listings, with aisles that mix accessories, those
  proofs do not close within the step budget, so every episode ends in a stop.
- **Contrast.** The VENUS fork (model judgement plus code backstops) was recorded as eligible at 0.70 in this
  environment on the same day.

