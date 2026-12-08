# Wesley review probes

These are the offline probe scripts behind Wesley's miner reviews (`miners/*/REVIEW_Wesley*.md`) and the two reply notes. They are evidence of behaviour **at the reviewed commit**, defects included. They are not regression specifications.

**What they do and don't do:**

- They drive the generated agents through stubbed or scripted proxies and synthetic worlds.
- They make no network calls, no real inference, no practice runs and no submissions.
- `round4-1211214/independence/winners_scan.py` only parses archived winner sources with `ast`. Nothing under `winners/` is imported or executed.
- Most scripts only print to stdout. The exceptions are the multi and mixed `*_heldout_current.py` scripts of rounds 11–13. They write `<script>.results.json` beside themselves, overwriting the published copy, so run copies of them from outside the repository. From round 14 they write that file only when `PROBE_RESULTS_DIR` names a directory.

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

Round 4 runs against an extracted `1211214`; the agents have changed since. Round 7 runs against an extracted `5447b8e`; round 8 runs against the tree at `e139b4b`.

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
| `round8-e139b4b/single/` | `e139b4b` (sources `d017022`) | `miners/01_single_precision/REVIEW_Wesley_six_candidates_r3.md` | the round-7 scripts with updated hash pins and corrected shoppers, plus `r8_s1`–`r8_s6`: S0-A1/A2, S1-A1/A2 |
| `round8-e139b4b/multi/` | `e139b4b` | `miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r3.md` | the round-7 scripts, plus `r8_m1`–`r8_m3`: M0-A1–A4, M1-A1–A4 |
| `round8-e139b4b/mixed/` | `e139b4b` | `miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r3.md` | the round-7 harness, plus `r8_x3`–`r8_x5`: X0-A1, X1-A1 |
| `round8-e139b4b/independence/`, `rerun-round7/` | `e139b4b` | §2.2 and status tables of every round-8 review | round-7 independence scripts' outputs; unmodified round-7 probes run against `e139b4b` |
| `round9-30333ee/` | `e139b4b` (assessment `30333ee`) | `notes/wesley-six-candidate-r3-feedback-reply.md` | `r9_mixed_checks.py`: checks of the X0-A2, X1-A2 and suite-approval claims in the round-3 assessment (uses the round-8 mixed harness) |
| `round10-06c1461/` | `06c1461` (sources `f745163`) | `miners/0X/REVIEW_Wesley_six_candidates_r4.md` | `heldout10.py`: the held-out corpus, written after the source freeze; `single/r10_s1`–`r10_s3`, `multi/r10_m1`–`r10_m4`, `mixed/r10_x1`–`r10_x3`; `rerun-round8/`: every round-8 script run against `06c1461`; `independence/` |
| `round11-bc55fe9/` | `bc55fe9` (sources `cc54c5b`) | `miners/0X/REVIEW_Wesley_six_candidates_r5.md`, `notes/wesley-six-candidate-r4-feedback-reply.md` | `heldout11.py`, written after the source freeze; `single/r11_s1`–`r11_s5` and `single/v6/run_v6.sh` (the corpus on `06c1461`); `multi/r11_m1` and `mixed/r11_x1*`, through Kevin's current-protocol adapters in `notes/wesley-six-candidate-r4-assessment/`; `rerun-round10/`; `independence/` |
| `round12-6a2e845/` | `6a2e845` (sources `947c82f`) | `miners/0X/REVIEW_Wesley_six_candidates_r6.md`, `notes/wesley-six-candidate-r5-feedback-reply.md` | `heldout12.py`, written after the source freeze; `single/r12_s1`–`r12_s3` (with direct-versus-recovered message counts); `multi/r12_m1` and `mixed/r12_x1` through Kevin's current-protocol adapters; `mixed/r12_x2_minimal_pairs` (method-level one-word variants of round-11 sentences for X0, M0 and M1); `rerun-round11/`; `independence/` |
| `round13-ec62c34/` | `ec62c34` (sources `02b008e`) | `miners/0X/REVIEW_Wesley_six_candidates_r7.md`, `notes/wesley-six-candidate-r6-feedback-reply.md` | `heldout13.py`, written after the source freeze, with both repeat scans; `single/r13_s1`–`r13_s5` (`r13_s4`: whole-reply label; `r13_s5`: one-reply-at-a-time isolation of the cheapest-task blocker); `multi/r13_m1`, `mixed/r13_x1` through Kevin's current-protocol adapters; `multi/r13_m2`, `mixed/r13_x2`: whole-reply approval label, with `.v8.out` runs on the `6a2e845` files; `multi/r13_m3`, `mixed/r13_x3`: one-word minimal pairs for the reply audits; `rerun-round12/`; `independence/` (adds `consts.py`, shared 60+-character constants per family pair) |
| `round14-0e4b26d/` | `0e4b26d` (sources `1a7e250`) | `miners/0X/REVIEW_Wesley_six_candidates_r8.md`, `notes/wesley-six-candidate-r7-feedback-reply.md` | `heldout14.py`, written after the source freeze, with `overlap_scan.py` and both scans; `corpora.py` (rounds 10–14 requirement replies); `single/r14_s1`–`r14_s5`, `multi/r14_m1`–`r14_m4`, `mixed/r14_x1`–`r14_x3`: held-out runs, dishonest-label sweeps (58 replies, whole and split), recovery after a missed approval, and follow-up-answer variants; `.v9.out` runs on the `ec62c34` files; `tally.py`; `rerun-round13/`; `independence/` |
| `round15-5ae4be8/` | `5ae4be8` (sources `f9f646d`) | `miners/0X/REVIEW_Wesley_six_candidates_r9.md`, `notes/wesley-six-candidate-r8-feedback-reply.md` | `heldout15.py`, written after the source freeze and before Kevin's round-8 notes were read, with `overlap_scan.py` and both scans; `corpora.py` (rounds 10–15 requirement replies and a full-coverage clause split); `single/r15_s1`–`r15_s4` plus the controls `r15_s1c`, `r15_s3c`, `r15_s4c` and `e2e_src_c.py` (request sentence reworded; see the review), `multi/r15_m1`–`r15_m4`, `mixed/r15_x1`–`r15_x3`: held-out runs, dishonest-label sweeps (70 replies, whole and split), recovery with question-aware shoppers, and follow-up-answer variants; `.v10.out` runs on the `0e4b26d` files; `tally.py`; `rerun-round14/`; `independence/` |
| `round16-9130718/` | `9130718` (sources `04568d9`) | `miners/0X/REVIEW_Wesley_six_candidates_r10.md`, `notes/wesley-six-candidate-r9-feedback-reply.md` | `heldout16.py`, written after the source freeze and before Kevin's round-9 notes were read, with `overlap_scan.py` and both scans; `corpora.py` (rounds 10–16); `single/r16_s1`–`r16_s5` (`r16_s5`: the 30 archived suite-160 budget sentences in the suite-shaped task), `multi/r16_m1`–`r16_m5`, `mixed/r16_x1`–`r16_x4` (`r16_m5`, `r16_x4`: short nominal requirements under a dishonest label and bare "Yes." follow-ups): held-out runs, dishonest-label sweeps (82 replies, whole and split), recovery with question-aware shoppers and an adversarial twin, and follow-up variants, each recovery probe also with typed meaning records (`.record.out`); `.v11.out` runs on the `5ae4be8` files; `tally.py`; `rerun-round15/`; `independence/` |
| `round17-7a65782/` | `7a65782` (sources `4ad7cb3`) | `miners/0X/REVIEW_Wesley_six_candidates_r11.md`, `notes/wesley-six-candidate-r10-feedback-reply.md` | `heldout17.py` (with a `NOMINAL` set), written after the source freeze and before Kevin's round-10 notes were read, with `overlap_scan.py` and both scans; `corpora.py` (rounds 10–17); `single/r17_s1`–`r17_s7`, `multi/r17_m1`–`r17_m6`, `mixed/r17_x1`–`r17_x5`: held-out runs, dishonest-label sweeps (94 replies), recovery and adversarial twins, nominal and preposed values under false labels (`r17_s7`, `r17_m5`, `r17_x4`), and money recovery through Kevin's own helpers (`r17_s6`, `r17_m6`, `r17_x5`); `.v13.out` runs on the `9130718` files; `tally.py`; `rerun-round16/`; `independence/` |
| `round18-4ff492d/` | `4ff492d` (sources `492f637`) | `miners/0X/REVIEW_Wesley_six_candidates_r12.md`, `notes/wesley-six-candidate-r11-feedback-reply.md` | `heldout18.py` (with `NOMINAL` and `PREPOSED` sets), written after the source freeze and before the round-11 notes were read, with `overlap_scan.py` and all three scans; `corpora.py` (rounds 10–18) and `nominal_sets.py`; `single/r18_s1`–`r18_s7`, `multi/r18_m1`–`r18_m6`, `mixed/r18_x1`–`r18_x5`: held-out runs, dishonest-label sweeps (106 replies), recovery, value-naming replies under false labels in two shopper modes with the preceding question classified (`r18_s7`, `r18_m5`, `r18_x4`), and money recovery through Kevin's helpers (`r18_s6`, `r18_m6`, `r18_x5`); `.v14.out` runs on the `7a65782` files; `tally.py`; `rerun-round17/`; `independence/` |
| `round19-62b7640/` | `62b7640` (sources `26ce0e2`, build inputs `dd7e8c9`) | `miners/0X/REVIEW_Wesley_six_candidates_r13.md`, `notes/wesley-six-candidate-r12-feedback-reply.md` | `heldout19.py` (with `APPRAISAL`, `NOMINAL` and `PREPOSED` sets), written after the source freeze and before the round-12 to 14 notes were read, with `overlap_scan.py` and both scans; `corpora.py` (rounds 10–19) and `nominal_sets.py` (50 value-naming replies); `single/r19_s1`–`r19_s8`, `multi/r19_m1`–`r19_m7`, `mixed/r19_x1`–`r19_x6`: held-out runs, dishonest-label sweeps (118 replies), recovery and adversarial twins, value-naming replies in two shopper modes, money recovery through Kevin's helpers, and appraisal approvals with two follow-up answers (`r19_s8`, `r19_m7`, `r19_x6`); `.v15.out` runs on the `4ff492d` files; `tally.py`; `regress.py` and `regress_json.py` with their outputs (round-18 outputs against the reruns); `rerun-round18/`; `independence/` |
| `round20-497a90f0/` | `497a90f0` (sources `73beee99`, builds `1745670d`, `07fe5082`) | `miners/0X/REVIEW_Wesley_six_candidates_r14.md`, `notes/wesley-six-candidate-r13-feedback-reply.md`, `notes/submissions/primary-v19-4520891/REVIEW_Wesley_zero_scores.md` | `heldout20.py` (with `APPRAISAL`, `NOMINAL`, `PREPOSED` and the live-style `LIVE_BUDGET` sets), written after the source freeze and before the R15 notes were read, with `overlap_scan.py` and both scans; `corpora.py` (rounds 10–20) and `nominal_sets.py` (64 value-naming replies); `single/r20_s1`–`r20_s8`, `multi/r20_m1`–`r20_m7`, `mixed/r20_x1`–`r20_x6` (round 19's set on the round-20 corpus; dishonest-label sweeps over 130 replies); `.v18.out` runs on the `62b7640` files; `kf/`: Kevin's R15 F3 forms plus five variants through the three value-naming probes (`kf_run.py`); `live/`: live-shaped probes for the zero qualifying scores (rebuilt hoodie task, compile perturbations, ideal-model end-to-end run, live budget sentences, live no-preference replies); `tally.py`; `regress.py`, `regress_json.py` and their outputs; `rerun-round19/`; `independence/` |
| `round21-e8bb2e5b/` | `e8bb2e5b` (sources `4519e72f`, builds `c82d4506`, `2ad79345`) | `miners/0X/REVIEW_Wesley_six_candidates_r15.md`, `notes/wesley-six-candidate-r14-feedback-reply.md` | `heldout21.py` (adds `VALUE_ONLY`, `LIVE_TEMPLATE` and `LIVE_NOPREF`), written after the source freeze and before the R16 notes were read, with `overlap_scan.py` and all three scans; `corpora.py` (rounds 10–21) and `nominal_sets.py` (84 value-naming replies); `single/r21_s1`–`r21_s8`, `multi/r21_m1`–`r21_m7`, `mixed/r21_x1`–`r21_x6` (dishonest-label sweeps over 142 replies); `.v19.out` runs on the `497a90f0` files; `kf/` (F3 forms); `live/`: the round-20 live-shaped probes rerun, plus `sanctioned.py` (template rewordings with sanctioned representations), `unit_relabel.py` (S16-06), paging variants of `ideal_multi_live.py`, `dump_repair.py` and `dbg_spend.py`; `tally.py`; `regress.py`, `regress_json.py` and outputs; `rerun-round20/`; `independence/` |
| `round22-bbd0acdb/` | `bbd0acdb` (sources `55cb2d77`, builds `6fbc0452`, `b7662893`) | `miners/0X/REVIEW_Wesley_six_candidates_r16.md`, `notes/wesley-six-candidate-r15-feedback-reply.md` | `heldout22.py` (same groups as round 21), written after the source freeze, before the R17 notes and the real-inference record were read and after the user-directed briefing, with `overlap_scan.py` and both scans; `corpora.py` (rounds 10–22) and `nominal_sets.py` (104 value-naming replies); `single/r22_s1`–`r22_s8`, `multi/r22_m1`–`r22_m7`, `mixed/r22_x1`–`r22_x6` (dishonest-label sweeps over 154 replies); `.v20.out` runs on the `e8bb2e5b` files; `real/`: replays of the recorded real model responses of the December 7 run on the briefing's and the frozen bytes (`real_replay.py`), each proposed normalization tried alone (`normalized_replay.py`) and the next failing check (`next_blocker.py`); `live/`, `kf/`; `tally.py`; `regress.py`, `regress_json.py` and outputs; `rerun-round21/`; `independence/` |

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

- **Round 8.** These are the scripts and outputs from the review of the repaired six candidates (`e139b4b`), run on 2026-12-04.
  - **Changes to the round-7 single copies.** `base7.py` pins the new hashes. `e2e_src.py`, `q03_new_condition.py` and `q11_hidden_order.py` accept the new readable field label "wifi standard"; their old shoppers keyed on `wifi_standard`.
  - **Single outputs.** `*.r8.out` are the reruns after the shopper fixes. `rerun-round7/single/` holds the earlier, uncorrected shopper runs.
  - **Derived scripts.** `r8_s3_h4_restore` is round-7 `r09` with a shopper that answers the new "would you say blue counts as red?" wording. `r8_m2_refusal_need` is round-7 Q02 with consistent "steel" wording. `r8_s6_parent_facts_atmost` is round-7 `r04` with "at most" in place of "at or below".
  - **Labels.** The round-7 mixed probes label the current files "v4"/"v2" in their output.

- **Round 10.** These are the review of the repaired six candidates (`06c1461`), run on 2026-12-04.
  - **The corpus.** `heldout10.py` was written after the sources were frozen and was not shown to the implementer. It is published now as development evidence for later rounds.
  - **Copies.** The single, multi and mixed folders hold the round-8 scripts, with `base7.py` pinning the new hashes, plus the new `r10_*` scripts.
  - **Name clash.** The round-7 single probe `r10_member_order_cheapest` predates this naming; its output is under `rerun-round8/single/`.

- **Round 11.** These are the scripts and outputs from the review of `bc55fe9`, run on 2026-12-04.
  - **Adapters.** The multi and mixed held-out runs import Kevin's published adapters read-only, so they use each agent's current reply format.
  - **Single copies.** The single folder holds the round-10 harness copies with `base7.py` pinning the v7 hashes.
  - **The v6 comparison.** `single/v6/run_v6.sh` rebuilds the round-10 agents from Git for the same corpus.

- **Round 13.** These are the scripts and outputs from the review of `ec62c34`, run on 2026-12-05.
  - **The corpus.** `heldout13.py` was written after the source freeze. Before any run, its full texts were scanned against the tracked files at `ec62c34`. `heldout13_overlap_first_scan.txt` lists the four repeats found and replaced; `heldout13_overlap.txt` is the clean second scan.
  - **v8 comparison.** For the `.v8.out` files, set `MULTI_TARGET_DIR` or `MIXED_TARGET_DIR` to a directory holding `agent.py` and `agent_v1.py` from `git show 6a2e845:miners/0X_<family>/<file>`.
  - **Telemetry.** Telemetry lines were removed from the `mixed/r13_x2*` and `mixed/r13_x3` outputs; nothing else was edited.
  - **Single copies.** The single folder holds the round-12 harness copies with `base7.py` pinning the v9/v7 hashes.

- **Round 14.** These are the scripts and outputs from the review of `0e4b26d`, run on 2026-12-05.
  - **The corpus.** `heldout14.py` was written after the source freeze. Before any run, `overlap_scan.py` checked its full texts, case-insensitively, against every tracked file at `0e4b26d`. `heldout14_overlap_first_scan.txt` lists the ten repeats found and replaced; `heldout14_overlap.txt` is the clean second scan.
  - **v9 comparison.** For the `.v9.out` files, set `SINGLE_TARGET_DIR`, `MULTI_TARGET_DIR` or `MIXED_TARGET_DIR` to a directory holding `agent.py` and `agent_v1.py` from `git show ec62c34:miners/0X_<family>/<file>`. For single, `base7.py` then pins the v9/v7 hashes.
  - **Post-hoc rows.** `single/r14_s5` has two styles added after the first results, marked in its docstring: `heldout_wd` and `heldout_wd_approve`.
  - **Changed after the run.** `r14_m1` and `r14_x1` were changed only so that their results file is written to `PROBE_RESULTS_DIR`, and were then run again in that form. `r14_x3` gained a `__main__` guard so that `r14_m4` can import its `cart()`; it was run again after the change.
  - **Telemetry.** Telemetry lines are stripped from every saved output.

- **Round 15.** These are the scripts and outputs from the review of `5ae4be8`, run on 2026-12-05.
  - **The corpus.** `heldout15.py` was written after the source freeze and before Kevin's round-8 notes were read. `heldout15_overlap_first_scan.txt` lists the seven repeats found and replaced; `heldout15_overlap.txt` is the clean second scan.
  - **Splits.** `corpora.covering()` extends the published clause splits so that every character is covered; this answers Kevin's round-8 point 10. The mixed sweep also reports adapter errors separately.
  - **v10 comparison.** For the `.v10.out` files, set `SINGLE_TARGET_DIR`, `MULTI_TARGET_DIR` or `MIXED_TARGET_DIR` to a directory holding `agent.py` and `agent_v1.py` from `git show 0e4b26d:miners/0X_<family>/<file>`.
  - **Controls.** `single/r15_s1c`, `r15_s3c` and `r15_s4c` (with `e2e_src_c.py`) differ from their originals only in the request sentence "3 messages in total from your side, no more.". v11 single refuses to compile the original "Total of 3 messages from your side, no more.".
  - **Superseded first runs.** `mixed/r15_x3_recovery.first.out`, `r15_x3_recovery.v10.first.out` and `multi/r15_m4_followup_variants.first.out` come from the first recovery harness. It did not reset the scripted planner's approval after a meaning question; the plain-named outputs are the corrected runs. `mixed/r15_x3_recovery.r14.out` is the corrected harness on the round-14 approvals (`RECOVERY_ROUND=14`).
  - **Results files.** `r15_m1` and `r15_x1` write their results file only when `PROBE_RESULTS_DIR` is set; the published copies come from that run.
  - **Telemetry.** Telemetry lines are stripped from every saved output.

- **Round 16.** These are the scripts and outputs from the review of `9130718`, run on 2026-12-05.
  - **The corpus.** `heldout16.py` was written after the source freeze and before Kevin's round-9 notes were read. `heldout16_overlap_first_scan.txt` lists the two repeats found and replaced; `heldout16_overlap.txt` is the clean second scan.
  - **Suite texts.** `single/r16_s5` reads `winners/raw/suite-160-problems.json` as data only.
  - **Typed meaning records.** With `MEANING_RECORD=1`, `multi/r16_m3`, `r16_m4` and `mixed/r16_x3` attach the model records Kevin's tests use: `meaning_answer` (multi) and `meaning_resolution` (mixed). The `.record.out` files come from those runs.
  - **v11 comparison.** For the `.v11.out` files, set `SINGLE_TARGET_DIR`, `MULTI_TARGET_DIR` or `MIXED_TARGET_DIR` to a directory holding `agent.py` and `agent_v1.py` from `git show 5ae4be8:miners/0X_<family>/<file>`.
  - **Results files.** `r16_m1` and `r16_x1` write their results file only when `PROBE_RESULTS_DIR` is set; the published copies come from that run.
  - **Telemetry.** Telemetry lines are stripped from every saved output.

- **Round 17.** These are the scripts and outputs from the review of `7a65782`, run on 2026-12-05.
  - **The corpus.** `heldout17.py` was written after the source freeze and before Kevin's round-10 notes were read. `heldout17_overlap_first_scan.txt` lists the one repeat found and replaced; `heldout17_overlap.txt` is the clean second scan.
  - **Money probes.** `r17_s6`, `r17_m6` and `r17_x5` import `tests/test_single_r10_remediation.money_case`, the multi retry pattern from `tests/test_multi_r10_remediation.py`, and `tests/test_mixed_specialization_common.money_episode`. Run them with `ORO_PARITY_ARTIFACTS=1`.
  - **Superseded first run.** `multi/r17_m6_money_recovery.first.out` and `.v13.first.out` come from a first version whose shopper answered the first question with the money answer, even when it was the purchase question.
  - **v13 comparison.** For the `.v13.out` files, set `SINGLE_TARGET_DIR`, `MULTI_TARGET_DIR` or `MIXED_TARGET_DIR` to a directory holding `agent.py` and `agent_v1.py` from `git show 9130718:miners/0X_<family>/<file>`.
  - **Results files.** `r17_m1` and `r17_x1` write their results file only when `PROBE_RESULTS_DIR` is set.
  - **Telemetry.** Telemetry lines are stripped from every saved output.

- **Round 18.** These are the scripts and outputs from the review of `4ff492d`, run on 2026-12-05.
  - **The corpus.** `heldout18.py` was written after the source freeze and before the round-11 notes were read. The first scan found seven repeats, which were replaced. The second scan (`heldout18_overlap_second_scan.txt`) found that one replacement repeated an older line; it was replaced again. `heldout18_overlap.txt` is the clean third scan.
  - **Value-naming probes.** `r18_s7`, `r18_m5` and `r18_x4` record the last non-purchase question. A purchase counts as legitimate only after a question that asks to withdraw the value.
  - **Parity flag.** The whole batch ran with `ORO_PARITY_ARTIFACTS=1`, which the money probes' helpers need. The other probes pass explicit file paths.
  - **v14 comparison.** For the `.v14.out` files, set `SINGLE_TARGET_DIR`, `MULTI_TARGET_DIR` or `MIXED_TARGET_DIR` to a directory holding `agent.py` and `agent_v1.py` from `git show 7a65782:miners/0X_<family>/<file>`.
  - **Results files.** `r18_m1` and `r18_x1` write their results file only when `PROBE_RESULTS_DIR` is set.
  - **Telemetry.** Telemetry lines are stripped from every saved output.

- **Round 19.** These are the scripts and outputs from the review of `62b7640`, run on 2026-12-06.
  - **The corpus.** `heldout19.py` was written after the source freeze and before the round-12 to 14 notes were read. `heldout19_overlap_first_scan.txt` lists the five repeats found and replaced; `heldout19_overlap.txt` is the clean second scan.
  - **Appraisal probes.** `r19_s8`, `r19_m7` and `r19_x6` answer every non-purchase question with "Yes." (mode `yes`) or with "That was just a comment on your choice; please buy it." (mode `explain`). Correct is a purchase.
  - **Rerun comparison.** `regress.py` and `regress_json.py` compare round 18's saved outputs (v15) with `rerun-round18/` (v18). `regress_json.py` now also keys rows by `source` and `answer_kind`; the round-18 version kept only the first of several money rows that shared an answer text.
  - **Parity flag.** The whole batch ran with `ORO_PARITY_ARTIFACTS=1`.
  - **v15 comparison.** For the `.v15.out` files, set `SINGLE_TARGET_DIR`, `MULTI_TARGET_DIR` or `MIXED_TARGET_DIR` to a directory holding `agent.py` and `agent_v1.py` from `git show 4ff492d:miners/0X_<family>/<file>`. `r19_m4` targets the current files only.
  - **Results files.** `r19_m1` and `r19_x1` write their results file only when `PROBE_RESULTS_DIR` is set.
  - **Telemetry.** Telemetry lines are stripped from every saved output.

- **Round 20.** These are the scripts and outputs from the review of `497a90f0` and of the submitted build `4520891`, run on 2026-12-06.
  - **The corpus.** `heldout20.py` was written after the source freeze and before the R15 plan, notes and reviews were read. The delivery commit message and the zero-score analysis had been read. `heldout20_overlap_first_scan.txt` lists the twelve repeats found and replaced; `heldout20_overlap.txt` is the clean second scan.
  - **Live-shaped probes (`live/`).** `live_world.py` replays one released mind episode (`dec573ac…`, task `t-32cbbe307e`) with the real goal, tool and argument names and observation shapes. The cart-add, checkout and decline tools and all tool descriptions are assumptions. `careful_S0.json` and `careful_M0.json` are compile answers written by hand. The submitted bytes are not copied here: pass `git show 4520891:miners/0X_<family>/agent.py` extracted to a file as the target path. These scripts import `src.agent` from the public checkout, so put `public/oro` on `PYTHONPATH`.
  - **F3 forms (`kf/`).** `kf_run.py <probe>` runs `r20_s7`, `r20_m5` or `r20_x4` on the eight replies in `kf/nominal_sets.py` without changing the probe.
  - **Rerun comparison.** `regress.py` and `regress_json.py` compare round 19's saved outputs (v18) with `rerun-round19/` (v19).
  - **v18 comparison.** For the `.v18.out` files, set `SINGLE_TARGET_DIR`, `MULTI_TARGET_DIR` or `MIXED_TARGET_DIR` to a directory holding `agent.py` and `agent_v1.py` from `git show 62b7640:miners/0X_<family>/<file>`. `r20_m4` targets the current files only.
  - **Parity flag.** The whole batch ran with `ORO_PARITY_ARTIFACTS=1`. `r20_m1` and `r20_x1` write their results file only when `PROBE_RESULTS_DIR` is set.
  - **Telemetry.** Telemetry lines are stripped from every saved output.

- **Round 21.** These are the scripts and outputs from the review of `e8bb2e5b`, run on 2026-12-07.
  - **The corpus.** `heldout21.py` was written after the source freeze and before the R16 plan, notes, acceptance fixtures and reviews were read; only the delivery commit message had been read. The first scan found four repeats, which were replaced. The second scan (`heldout21_overlap_second_scan.txt`) found that one replacement repeated an older line, and it was replaced again. `heldout21_overlap.txt` is the clean third scan.
  - **Live-shaped probes (`live/`).** These are the round-20 scripts with three switches. `SEARCH_DESC=r16_complete` swaps in the R16 harness's invented paging description, `M_COMPILE` picks a compile answer (`careful_M0_paged.json` adds `scope.next`; `careful_M0_cursor.json` adds `scope.cursor_arg`), and `EXTRA_REPLIES` appends replies to `mixed_live_nopref.py`. `sanctioned.py` reads `heldout21.py` from the folder above. Put `public/oro` on `PYTHONPATH`.
  - **Rerun comparison.** `regress.py` and `regress_json.py` compare round 20's saved outputs (v19) with `rerun-round20/`.
  - **v19 comparison.** For the `.v19.out` files, set `SINGLE_TARGET_DIR`, `MULTI_TARGET_DIR` or `MIXED_TARGET_DIR` to a directory holding `agent.py` and `agent_v1.py` from `git show 497a90f0:miners/0X_<family>/<file>`. `r21_m4` targets the current files only.
  - **Parity flag.** The whole batch ran with `ORO_PARITY_ARTIFACTS=1`. `r21_m1` and `r21_x1` write their results file only when `PROBE_RESULTS_DIR` is set.
  - **Telemetry.** Telemetry lines are stripped from every saved output.

- **Round 22.** These are the scripts and outputs from the review of `bbd0acdb`, run on 2026-12-08 under `notes/r17-build-review-briefing.md`.
  - **The corpus.** `heldout22.py` was written after the source freeze, after reading the user-directed briefing and the delivery commit message, and before reading the R17 plan, notes, reviews and the real-inference record. `heldout22_overlap_first_scan.txt` lists the three repeats found and replaced; `heldout22_overlap.txt` is the clean second scan.
  - **Real-response replays (`real/`).** These replay the recorded bodies in `notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/run1`–`run3` through that record's `ReplayProxy` and the R16 `LiveWorld`. They make no paid call and don't modify the record. Run them with `python3 -I`; like the record's own scripts, they put `/tmp/oro-private-test-deps` on the path. `replay_briefing.out` used the briefing's bytes, extracted with `git show 86830260:` / `git show b393eeb4:` as the briefing shows.
  - **Rerun comparison.** `regress.py` and `regress_json.py` compare round 21's saved outputs (`e8bb2e5b`) with `rerun-round21/`.
  - **v20 comparison.** For the `.v20.out` files, set `SINGLE_TARGET_DIR`, `MULTI_TARGET_DIR` or `MIXED_TARGET_DIR` to a directory holding `agent.py` and `agent_v1.py` from `git show e8bb2e5b:miners/0X_<family>/<file>`. `r22_m4` targets the current files only.
  - **Parity flag.** The whole batch ran with `ORO_PARITY_ARTIFACTS=1`. `r22_m1` and `r22_x1` write their results file only when `PROBE_RESULTS_DIR` is set.
  - **Telemetry.** Telemetry lines are stripped from every saved output.

## Limits

- **Models.** All model replies are scripted. The round-4 single probes use an ideal model, so failures point at agent code. Nothing here measures real model interpretation, provider latency, cost, practice or race scores, or server acceptance.
- **Worlds.** The worlds are synthetic. Real record and tool shapes are inferred from upstream fixtures and the public suite-160 requests, not observed.
- **Changes from the originals.** Only path handling changed. The scratchpad `probe_extra.py` stub was dropped. `winners_scan.py` was rewritten from the code that was originally run inline.
