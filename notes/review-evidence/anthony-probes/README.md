# Anthony review probes

These are the offline probe scripts behind Anthony's reviews
(`miners/*/REVIEW_Anthony_six_candidates_r15.md`). They show behaviour **at the
reviewed commit**, defects included. They are not regression specifications.

**What they do and don't do:**

- They drive the generated agents through a stubbed `src.agent.proxy_client`,
  scripted honest model outputs and synthetic worlds.
- The worlds use the public TF5/TF6 tool schemas and recorded observation
  shapes from
  `public/oro/trajectory-viewer/tests/fixtures/oro-episodes/`: `view` returns
  product-level `facts` and a `variants` list whose rows carry `options`,
  price and stock.
- The shopper is scripted and truthful. It discloses a hidden requirement only
  when a message names that property or lists its values, and answers
  "No preference." about any other property.
- Scripted model outputs use only the enum values each agent's own prompt and
  validator document.
- Every reported failure has a matched control in the same harness that
  finishes correctly.
- No network calls, real inference, practice runs or submissions.
- Every script prints to stdout only. None writes a file.

## Running them

- You need Python 3.12 and `requests` (`pip install -r requirements-dev.txt`).
  The recorded runs used `PYTHONPATH=/tmp/oro-private-test-deps` and
  `PYTHONDONTWRITEBYTECODE=1`.
- Scripts load the agents by absolute path under
  `/work/_tensor/oro/private/oro/miners/`. Run each script from its own folder,
  so its sibling helpers are importable.
- The single harness asserts the SHA-256 prefix of both files and fails on a
  later delivery. The multi and mixed scripts instead print each loaded file's
  byte count and SHA-256 prefix as the first line of their output; compare it
  with the reviewed identity before reading a rerun.

```bash
cd /work/_tensor/oro/private/oro/notes/review-evidence/anthony-probes/r15-62b7640/single
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 h01_hidden_needs.py
```

Before the reviews were written, every script was rerun from the scratch copy
and reproduced its saved output byte for byte. Four were then rerun from these
repository copies, and each reproduced its saved output:

- `single/h01_hidden_needs.py`
- `multi/p05_hidden_answers.py`
- `mixed/p02_x0_hidden.py`
- `mixed/p03_x0_approval_refresh.py`

## Layout

Reviewed delivery: `62b7640` (sources `dd7e8c9`).

| Folder | Reviewed files | Helpers | Probes |
|---|---|---|---|
| `r15-62b7640/single/` | S0 `verification_fsm.v18`, S1 `obligation_graph.v16` | `alib.py` | `h01` hidden needs, `h04` TF5-shaped facts, `d05` diagnostics, `t02` tool surfaces, `c03` store changes |
| `r15-62b7640/multi/` | M0 `constraint_table.v18`, M1 `basket_frontier.v16` | `ah.py` (imports Wesley's round-7 `h7` runner read-only) | `p01` hidden-need location, `p02` several properties, `p03` tool surfaces, `p04` store changes, `p05` answer phrasing and objectives |
| `r15-62b7640/mixed/` | X0 `orchestrator.v18`, X1 `transaction_workflow.v16` | `x0h.py`, `x1common.py`, `x1model.py`, `x1worlds.py`, `hcat.py`, `stub/` | `p01` X1 controls, `p02`/`p04` hidden needs, `p03` X0 approval refresh, `p05`/`p06` tool surfaces, `p07`/`p08` store changes |

## Round 16: `r16-497a90f0/`

These probes back `miners/*/REVIEW_Anthony_six_candidates_r16.md` and
[the submitted-agent review](../../submissions/primary-v19-4520891/anthony-review.md).
The reviewed delivery is `497a90f0` (sources `14962e8c` and `73beee99`, primary
build `1745670d`). The submitted primaries free, win and mind are Git `45208916`.

- **`restore_submitted.sh`.** Run it first. It recreates the three submitted
  primary files under `submitted/` from Git `45208916` and prints their SHA-256
  (`05d0da80be7d…`, `b84e1d7dc3e2…`, `d8087fdaff96…`). The files are not committed
  because Git holds their exact bytes.
- **`single/`, `multi/`, `mixed/`.** Live-shaped probes. The world is rebuilt from
  the released qualifying traces:
  - `find_goods(free_search_for, token_token)` → `{count_count, further, listings_set}`;
  - a flat `detail_product` record with no variants and no currency;
  - `contact_customer(note_text)` and `trolley_contents()`.

  The 30 real goal texts are used verbatim. The add, order and decline tools were
  never seen live, so their names and descriptions are guessed and varied. Each
  harness (`llib.py`, `lw.py`, `common.py` with `livefx.py`) loads the submitted
  and current files.
- **`live/money_gate.py`.** Applies M0's closed money grammar to the 30 budget
  sentences. It recognises 0/30. The reviews explain why this is not the gate.
- **`r15-rerun/`.** The round-15 probes rerun on the current files (`*.v19.out`).
  The single harness ran with its pins updated to v19/v17; that copy is
  `r15-rerun/single/alib_v19_pins.py`. `mixed/p05_r15_closure.py` compares these
  outputs with the committed round-15 outputs.

Every script was rerun before the reviews were written and reproduced its saved
output, with two exceptions that differ only in numbers that carry no outcome:
`multi/p01_compile_gate` prints elapsed seconds, and `mixed/p04_cost` prints
request bytes that include `seconds_left`. After `restore_submitted.sh`, these
were rerun from the repository copies and reproduced their saved output:

- `single/a05_live_signature.py`
- `multi/p05_live_rows.py`
- `mixed/p02_x0_live.py`
- `mixed/p05_r15_closure.py`

Run each script from its own folder. Scripts that take arguments record them in
their output headers: `single/a02_end_to_end.py A B`, and
`single/a03_post_compile_diag.py` with the three argument sets shown in its `.out`.

## Round 17: `r17-e8bb2e5b/`

These probes back `miners/*/REVIEW_Anthony_six_candidates_r17.md`. The reviewed
delivery is `e8bb2e5b` (sources `01d456ef` and `4519e72f`, primary build
`c82d4506`, six-file build `2ad79345`).

- **`restore_controls.sh`.** Run it first. It recreates the submitted v19
  primaries through `../r16-497a90f0/restore_submitted.sh`, and the
  round-16-reviewed SINGLE files under `single/old/` (Git `497a90f0`, used with
  `HLIB_OLD=1`).
- **Held-out corpora.** `single/corpus.py`, `multi/corpus.py` and
  `mixed/corpus.py` (the mixed first version is kept as `corpus_first.py.txt`)
  were written before the team's round-16 tests were opened. Each family's
  overlap scans against `tests/`, `notes/` and the 30 public goals are published:
  `single/overlap_scan_*.txt`, `multi/s0_overlap_*.txt`, `mixed/overlap_*.txt`.
  The scan scripts write a temporary pattern file beside themselves.
- **Harnesses.** `single/hlib.py`, `multi/hw.py` (imports Wesley's round-7 `h7`
  read-only) and `mixed/hx.py` (with round-16 `common.py`/`livefx.py`). Every
  held-out arm has a matched control in the exact public wording, the live tool
  names and the team's own search and unit descriptions.
- **Safety.** `single/s16_relabel.py` (S16-06, with a round-16-bytes run) and
  `mixed/p12_safety.py` (runs Wesley's `kf_run`/`r20_x4` read-only).
- **Closure.** `r16-rerun/` holds the round-16 probes rerun on the current files
  (`*.v20.out`; the single harness copy with updated pins is
  `r16-rerun/single/llib_v21_pins.py`). `multi/a0_rerun_diff.py` compares them
  with the committed round-16 outputs. Round-15 reruns are in `single/r15/`,
  `multi/r15rerun/` and `mixed/r15rerun_*.v20.out`.

Every script was rerun before the review was written and reproduced its saved
output. The exceptions differ only in request-byte counts that carry the
`seconds_left` clock: `mixed/p04_cost_v20` and `mixed/p11_heldout`, whose
outcomes are identical with byte counts masked. After `restore_controls.sh`,
these were rerun from the repository copies and reproduced their saved output:

- `single/s16_relabel.py`, `single/h01_heldout.py`
- `multi/a0_rerun_diff.py`, `multi/p1_partA.py`, `multi/p3_attrib.py`
- `mixed/p12_safety.py`, `mixed/p10_heldout_gates.py`

`mixed/p11_heldout.py` takes a worker count (`python3 p11_heldout.py 14`).

## Round 18: `r18-bbd0acdb/`

These probes back `miners/*/REVIEW_Anthony_six_candidates_r18.md`, the review of the
R17 build under `notes/r17-build-review-briefing.md`. The reviewed delivery is
`bbd0acdb` (primary build `6fbc0452`, six-file build `b7662893`).

They replay the **recorded real model responses** in
`notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro/run1`–`run3/calls.jsonl`
at no cost. No paid or network call was made. Only the first compile responses
are real; every later model answer in the next-blocker chains is scripted, and
each script labels which is which.

- **Restore first.** The staged engine bytes and the replay working folders are
  not committed, because Git and the committed record hold them:
  - `bash single/restore_single.sh` recreates `single/stage/` (S0 v22/v24,
    S1 v20/v21) and `single/wrec/`, `single/wdel/`, and prints the official-replay
    command used for `single/p0_official_replay.out`;
  - `bash multi/s1_stage_replay.sh` stages M0 v21 and M1 v19/v22 under
    `multi/stage/` and runs the briefing's replay tools (its first lines print
    absolute paths);
  - `sh mixed/restore_mixed.sh` recreates the X1 v19 control under `mixed/staged/`.
- **`shared/real_usage.py`** tabulates measured per-call usage and cost across all
  79 recorded calls. Pass it the real-inference-repro folder.
- **Families:**
  - `single/`: `p1_replay` (replay with request-fidelity checks), `p2_chain`
    (next-blocker chains; stage arguments in the file names), `p3_probe`,
    `p4_twins` (plus the `trunc` variant), `p5_resources`, helper `rlib.py`;
  - `multi/`: `reqdiff`, `chain all`, `twins`, `ablate`, `resources`;
  - `mixed/`: `a1_replay`, `b1`–`b4` chains and diagnostics, `c1_twins`,
    `e1_twins_e2e`, `d1_resources`, helper `common18.py`.

Every script was rerun before the review was written and reproduced its saved
output. After the restore scripts, these were rerun from the repository copies
and reproduced their saved output, apart from lines that print absolute paths:

- `single/p1_replay.py`, `single/p4_twins.py trunc`
- `multi/reqdiff.py`, `multi/twins.py`, `multi/s1_stage_replay.sh`
- `mixed/a1_replay.py`, `mixed/d1_resources.py`
