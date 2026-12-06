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
