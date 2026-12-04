# Wesley review probes

These are the offline probe scripts behind Wesley's miner reviews (`miners/*/REVIEW_Wesley*.md`) and the two reply notes. They are evidence of behaviour **at the reviewed commit**, defects included. They are not regression specifications.

**What they do and don't do:**

- They drive the generated agents through stubbed or scripted proxies and synthetic worlds.
- They make no network calls, no real inference, no practice runs and no submissions.
- `round4-1211214/independence/winners_scan.py` only parses archived winner sources with `ast`. Nothing under `winners/` is imported or executed.
- Scripts print to stdout and never write into the repository.

## Running them

You need Python 3.12 and the development dependencies:

```bash
pip install -r requirements-dev.txt   # pytest, requests
```

- **Repo root.** Each script finds the repository root from its own location, so it can be run from any directory.
- **`ORO_PRIVATE_ROOT`.** Points the scripts at another copy of `private/oro`, normally an extracted historical commit.
- **`ORO_PUBLIC_ROOT`.** Overrides the location of `public/oro`, which supplies `src.agent.proxy_client`.

Rounds 1–3 test agent code that has since been replaced, so run them against the commit they reviewed. The repository is root-owned, so pass `safe.directory`:

```bash
cd /work/_tensor/oro/private/oro
mkdir -p /tmp/oro-6280bf1
git -c safe.directory=$PWD archive 6280bf1 | tar -x -C /tmp/oro-6280bf1
ORO_PRIVATE_ROOT=/tmp/oro-6280bf1 python3 notes/review-evidence/wesley-probes/round2-6280bf1/probe_new.py
```

Round 4 runs against an extracted `1211214`; the agents have changed since. Round 7 runs against the tree at `5447b8e`, whose six agents are the ones it reviewed.

## Layout

| Folder | Reviewed commit | Review | Scripts and findings |
|---|---|---|---|
| `round1-b7d8c6c/` | `b7d8c6c` | `REVIEW_Wesley.md`, `notes/wesley-review-decisions-reply.md` (C1) | `harness.py`; `probe_state.py <family>`: W2–W7, W13–W15, S8; `probe_run.py`, `probe_run2.py`: W1, W8–W11; `probe_p12.py`: W14; `probe_scope.py`: C1 carrying case |
| `round2-6280bf1/` | `6280bf1` | `REVIEW_Wesley_round2.md` | `probe_new.py`: V1–V7; `probe_extra2.py`: V6 with exact quotes, V8; `probe_competitors.py`: MO2; `probe_approval.py`: approval vs membership |
| `round3-8fc9fca/` | `8fc9fca` | `REVIEW_Wesley_round3.md` | `probe_routing.py`: R1–R4; `probe_specialist.py`: M3; `*_mixed.py`: the same checks for mixed only (its bytes are unchanged through `1211214`) |
| `round4-1211214/single/` | `1211214` | `miners/01_single_precision/REVIEW_Wesley_round4.md` | `harness.py` plus `probe1`–`probe14`: S1–S13 |
| `round4-1211214/multi/` | `1211214` | `miners/02_multi_optimizer/REVIEW_Wesley_round4.md` | `harness.py`, `summarize.py` plus `p01`–`p11`: O1–O15 |
| `round4-1211214/independence/` | `1211214` | §2 of every round-4 review | `structure.py` (normalised-AST comparison, takes `label=path` arguments) and `winners_scan.py` |
| `round7-5447b8e/single/` | `5447b8e` (sources `85eba17`) | `miners/01_single_precision/REVIEW_Wesley_six_candidates_r2.md` | `base7.py`, `e2e_src.py`; `q02`–`q12` (round-6 checks carried over), `r01`–`r10`, `e2e7`: S0-N1 to S0-N5, S1-N1 to S1-N5 |
| `round7-5447b8e/multi/` | `5447b8e` (sources `85eba17`) | `miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r2.md` | `h7.py`; `q01`–`q13`: M0-N1 to M0-N6, M1-N1 to M1-N5 |
| `round7-5447b8e/mixed/` | `5447b8e` (sources `85eba17`) | `miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r2.md` | `common7.py`, `x0world.py`, `x1world.py`, `tf6world.py`; `p7_*`: X0-N1 to X0-N5, X1-N1 to X1-N5; `dbg_x0_price.py`: X0-N3 |
| `round7-5447b8e/independence/` | `5447b8e` | §2.2 of every round-7 review | `fast.py` (round 4's `structure.py` without its quadratic step), `prompts.py` (7-word-shingle Jaccard), `winners_alt.py` (archive containment, `ast` only) |

To recreate the pre-rebuild calibration file for `structure.py`:

```bash
git -c safe.directory=$PWD show 9fff25e:miners/01_single_precision/agent.py > /tmp/old_single.py
python3 notes/review-evidence/wesley-probes/round4-1211214/independence/structure.py \
  new_single=implementations/single_precision/agent.py new_multi=implementations/multi_optimizer/agent.py \
  mixed=miners/03_mixed_adaptive/agent.py old_single=/tmp/old_single.py \
  reference=../../public/oro/src/agent/environment_agent.py
```

## Saved outputs

- **Rounds 1–3.** Each `<script>.out` was generated on 2026-12-04 by running that exact script against the extracted reviewed commit. `probe_state.<family>.out` holds one file per family. The outputs reproduce the results quoted in the reviews.
- **Round 4.** The `.out` files are the original outputs captured on 2026-12-03. Their names are shortened: `probe1.out` belongs to `probe1_plain_purchase.py`, `p01.out` to `p01_optimum_plain.py`, and so on. `probe7_seeds.out` records `probe7` under several `PYTHONHASHSEED` values.
- **Round 4 rerun.** On 2026-12-04 the 29 single and multi probes were rerun against the current tree, after removing timing values and memory addresses:
  - 26 reproduce the saved outputs exactly.
  - `probe4b` and `probe5b` match apart from an extra leading block, printed by the sibling probe module each one imports.
  - `probe7`'s flat-record case changes outcome with `PYTHONHASHSEED`. This is the nondeterministic field order reported as finding S9.
- **Round 7.** Scripts and outputs from the review of the repaired six candidates, run on 2026-12-04 against the current tree. The `.out` files are the original outputs, and multi's are shortened (`q01.out` belongs to `q01_condition_backstop.py`). `.rerun` files are independent re-runs of the key probes, and each reproduced its outcome lines. Specifically:
  - **Reviewed versions.** The single and mixed probes also run the reviewed versions (S0 v3, S1 v1, X0 v3, X1 v1), which they read with `git show f85f1bc:…` into a temporary directory, so the repository must be a git checkout.
  - **Multi pre-repair outputs.** The `pre_*.out` files come from `git show 8b3d444:implementations/multi_optimizer/{agent,alternate}.py`, run with `PROBE_AGENT=<path>`.
  - **Dev dependencies.** The mixed probes `p7_x0_revision_replies`, `p7_x0_yes_value` and `p7_supersede` import `tests/test_mining_runtime.py`, so they need pytest (`requirements-dev.txt`).
  - **Changed since the run.** Only path handling changed, and `fast.py` now sorts its list of shared function names, which was printed in hash order.
  - **Not included.** The round-6 scripts that round 7 re-ran were never committed, and their reruns aren't included.

## Limits

- **Models.** All model replies are scripted. The round-4 single probes use an ideal model, so failures point at agent code. Nothing here measures real model interpretation, provider latency, cost, practice or race scores, or server acceptance.
- **Worlds.** The worlds are synthetic. Real record and tool shapes are inferred from upstream fixtures and the public suite-160 requests, not observed.
- **Changes from the originals.** Only path handling changed. The scratchpad `probe_extra.py` stub was dropped. `winners_scan.py` was rewritten from the code that was originally run inline.
