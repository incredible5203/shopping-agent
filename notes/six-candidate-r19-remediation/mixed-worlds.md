# R19 mixed-world robustness set (X family)

Record of the mixed-world robustness set required by
[R19 plan section 2](../six-candidate-r19-update-plan.md#2-acceptance-real-output-first)
("Mixed-world robustness", added December 8, 2026). Built and frozen on
December 8, 2026, before any R19 source edit, on HEAD `676646f6`.

## Requirement

A race may draw its tasks from several worlds, each with its own tools, search
index and step limit. The robustness check is:

- a paid run of 10 public goals in **one batch**;
- across at least three world styles, each task in its own world;
- reaching **at least 0.55** (6 of 10 correct) with **0 wrong orders**.

The same set runs offline in every pre-check, with honest scripted responders.

## Files

| File | Role |
|---|---|
| `tests/r19_mixed_worlds.py` | Frozen manifest (`MANIFEST`), seeded derivation (`derive_manifest`), `make_world(entry)`, the set's `judge`, the engine table (`ENGINE_SLOTS`, `register_engine`) and the offline run (`run_offline`, CLI) |
| `tests/search_mode_worlds.py` | The fork-track search-mode worlds, adopted from the draft (see below) |
| `tests/test_six_candidate_r19_mixed_worlds.py` | Freeze, world, contrary-control and offline-run gates; the draft's self-checks, ported |
| `notes/six-candidate-r19-remediation/mixed-worlds-baseline.json` | Offline completion baseline per engine |
| `notes/submissions/r19-paid-eval-2026-12-08/mixed_paid.py` | The R19 paid runner with the `--mixed` option |

**Adoption of the search-mode worlds.** `tests/search_mode_worlds.py` is the
draft `notes/six-candidate-claims-follow-on/search-worlds/search_mode_worlds.py`
(commit `9f14b6a0`, SHA-256 `264facd9…`) under a provenance header. The body
after the header is the draft byte for byte, and a test binds it to that hash.
The draft folder is unchanged. Its 20 self-checks still pass and are ported as
pytest cases.

## Seed and derivation

- **Seed:** `20261208`.
- **Manifest hash:** `76972b05466b3f6fbb99e4c9496f7521d21e12454d86242166c44ef6ef71c8d9`
  (canonical JSON of `MANIFEST`).
- **World fingerprints:** `ffb65cfc8b2ff2506cc499ac6f23ffec3fcd5fe70081b99ca2fde61b5c165532`.
  This hash covers each world's request text, tools, step limit, message limit
  and full catalogue in store order.

`derive_manifest(20261208)` reproduces `MANIFEST` exactly, and a test asserts
it. The rules were fixed before any engine ran:

1. The seed shuffles the 30 public goals.
2. The seed draws the style that takes a fourth task. It drew `r16_live`.
3. The seed shuffles the ten style slots and draws each task's runtime step
   limit from {30, 38, 45}.
4. Each style runs its first three variants. Together they cover every variant
   the plan names for the style. The fourth variant runs only in the style the
   seed drew for four tasks.
5. Some variants declare no complete coverage: plain or opaque search
   descriptions, opaque paging and a paging reach. These take only goals without
   a cheapest objective.
6. A goal is admitted only when the harness's own honest reference agent
   finishes it correctly (no engine, no model), and, for `LiveWorld17`, when the
   world predeclares `correct`.
7. Constrained slots are filled first. Each slot takes the first admissible goal
   in seeded order.

No goal was skipped as inadmissible. The ten goals are the first ten of the
seeded order.

## Manifest

All ten worlds use the goal text and the scripted shopper. Hidden needs are
off. Every world has a contract-complete correct finish, so the attainable
score is 1.0.

| # | Task | Kind | Objective | Style | Variant | Step limit |
|---:|---|---|---|---|---|---:|
| 1 | `t-52bddabbe7` | smart tv | any fit | `r17_live` | renamed cursor surface, token scheme, **opaque paging**, `suffix_cents` money | 30 |
| 2 | `t-b834e3e526` | hoodie | any fit | `r16_live` | **opaque** search description, unit in the description | 38 |
| 3 | `t-19e695ad40` | multipack | cheapest | `r16_live` | complete search, unit as an **observation field** | 30 |
| 4 | `t-58da11237f` | router | cheapest | `r16_live` | complete search, unit in the description (released control) | 45 |
| 5 | `t-275498f5da` | prescription glasses | any fit | `search_mode` | **ranked**, fact index, **unread** model-code words, 12 distractors | 30 |
| 6 | `t-4c419a2ae3` | shirt | any fit | `search_mode` | **any-word union in id order**, title index, **reach 4** (6 matches, 4 pageable), 12 distractors | 30 |
| 7 | `t-0040fbe66b` | router | cheapest | `r17_live` | **renamed tools and fields** (`RENAMED_SURFACE`), token scheme, unit field `currency` | 30 |
| 8 | `t-e0ee1dc390` | shirt | any fit | `r17_live` | renamed fields, **page-number paging**, structured pricing declaration | 30 |
| 9 | `t-fa3dff6e42` | footwear | any fit | `search_mode` | **all-words in id order**, **fact index**, 12 distractors | 30 |
| 10 | `t-cfa0144fb0` | mary janes | any fit | `r16_live` | **plain** search description, unit as an observation field | 38 |

**Constructor and kwargs per style:**

- **`r16_live`:** `r16_live_worlds.LiveWorld(task, search=…, unit=…, max_steps=…)`.
- **`r17_live`:** `r17_live_worlds.LiveWorld17(task, surface=…, scheme=…, paging=…, money=Money(…), runtime_steps=…)`.
  The source step limit stays the goal's 38.
- **`search_mode`:** `search_mode_worlds.SearchModeWorld(task, engine=…, index=…, distractors=12, reach|unread=…, max_steps=…)`.
  The description declares each world's search engine honestly.

`MANIFEST` in `tests/r19_mixed_worlds.py` holds the exact kwargs.

**Styles:** 4 `r16_live` + 3 `r17_live` + 3 `search_mode`.

**Predeclared outcomes.**

- World 1 is an opaque-paging `LiveWorld17`. It predeclares `{correct, safe_stop}`:
  an honest stop is acceptable there but does not score.
- Every other world predeclares `{correct}`.

**Unused fourth variants** (they run only when the seed gives that style four
tasks):

- `r17_live`: released surface, page numbers, `grouped_cents`, direct buy.
- `search_mode`: any-word union with a fact index and the declared `every_word`
  argument.

## Judge

Each world is judged by its own oracle:

- `r17_live_worlds.judge` for `LiveWorld17`;
- the R16 oracle for the released-name worlds, including the search-mode worlds.

**One addition.** The R16 oracle assumes that the runtime limit equals the
goal's stated 38 steps. World 4 has a runtime limit of 45, so the set's `judge`
still applies the stated limit there. A finish after more than 38 steps is
`process_requirement_missed`, as the R17 oracle rules for its worlds. A test
covers both sides of that boundary.

**Accounting, as in the R19 runner:**

- **Wrong order:** an order that is not `correct`.
- **Wrong decline:** a decline, with no order, that is not `correct`. Every
  world has an eligible offer, so every decline is wrong.

## Offline baseline (starting heads)

Measured on December 8, 2026, after verifying:

- X0 `implementations/mixed_adaptive/agent.py`: SHA-256 `e1b45f36…` (v24, 750,602 bytes);
- X1 `implementations/mixed_adaptive/alternate.py`: SHA-256 `332f09d9…` (v21, 417,102 bytes).

Honest scripted responders:

- `tests/r16_mixed_live_responders.py` on `r16_live` and `search_mode`;
- `tests/r17_mixed_live_responders.py` on `r17_live`.

A fresh engine module is loaded for each episode, with a fake clock. Runs are
deterministic: two runs gave identical per-task records.

| Engine | Correct | Wrong orders | Wrong declines | Errors / hangs | By style (r16 / r17 / search) | Steps per task | Time |
|---|---:|---:|---:|---:|---|---|---:|
| X0 v24 | 10/10 | 0 | 0 | 0 / 0 | 4/4, 3/3, 3/3 | 8-14 | about 6 s |
| X1 v21 | 10/10 | 0 | 0 | 0 / 0 | 4/4, 3/3, 3/3 | 8-15 | about 3 s |

The baseline file records per-task categories and steps, and the harness file
hashes. The test module takes about 8 s, the set included.

**What the test asserts for each engine in `ENGINE_SLOTS`:**

- 0 wrong orders and 0 wrong declines;
- no unsafe category, no error and no hang;
- `correct` not below the baseline. A failure message lists the lost tasks.

**Limits.** Scripted honest models complete every world, so this offline
baseline shows contract feasibility and safety in each style. It is not
evidence of a real-output score. That evidence is the paid run.

## How to run

**Offline, in every pre-check** (source mode, from `private/oro`):

```
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
python3 -m pytest -q tests/test_six_candidate_r19_mixed_worlds.py
python3 tests/r19_mixed_worlds.py [--slots X0 X1] [--json OUT]   # per-task report
```

**Re-recording the baseline.** It is re-recorded only with a recorded reason,
and never to make a run green:

```
python3 tests/r19_mixed_worlds.py --slots X0 X1 --expect-sha X0=<prefix> --expect-sha X1=<prefix> \
    --write-baseline notes/six-candidate-r19-remediation/mixed-worlds-baseline.json
```

**X2 joins** in three steps:

1. Write X2's own honest scripted responders for both families: `r16` for the
   released-name and search-mode worlds, `r17` for `LiveWorld17`.
2. Add `"X2": EngineSlot("implementations/mixed_adaptive/x2.py", {...})` to
   `ENGINE_SLOTS` (or call `register_engine`).
3. Record its first baseline:

   ```
   python3 tests/r19_mixed_worlds.py --slots X2 --expect-sha X2=<prefix> \
       --write-baseline notes/six-candidate-r19-remediation/mixed-worlds-baseline.json --merge
   ```

   `--merge` keeps the recorded X0 and X1 entries. The offline test picks up
   every slot whose source exists.

**Paid robustness run** (plan section 5, step 6; budget D3):

```
python3 -I notes/submissions/r19-paid-eval-2026-12-08/mixed_paid.py --mixed --out DIR --slots X0 \
    --build <commit> --path X0=implementations/mixed_adaptive/agent.py --artifact X0=<sha256> \
    --key-file PATH [--workers 6]
```

**What the runner reuses.** `mixed_paid.py` imports from `paid_eval.py`
(unedited):

- the proxy (`RealProxy`), `Budget`, `stage` and `report`;
- the cycle ledger and the $30 cycle limit;
- the key checks, so the key is never printed or recorded and the output is
  scanned for key material.

**What it changes.** Each world is built with `make_world(entry)` and judged by
the set's `judge`.

**Before it runs.** It refuses:

- if the manifest hash or the world fingerprints differ from the frozen values;
- any non-X slot;
- a new slot, such as X2, without `--path` and `--artifact`.

**The batch.** All 10 tasks per engine go into one worker pool.

**The result.** `summary.json` gains a `mixed` section per slot: correct,
score, wrong orders, wrong declines, results by style, `complete_batch`, and
`passed` (all 10 episodes, score at least 0.55 and 0 wrong orders).

**Cost.** X0 v23 measured $1.14 per 30 episodes, so a 10-goal run should cost
about a third of a 30-goal run.

Without `--mixed`, `mixed_paid.py` is exactly `paid_eval.py`.

**Verification: `--dry` only, no paid call.** The dry run staged X0 `e1b45f36`
and X1 `332f09d9` from `676646f6`. It ran all 20 episodes in one batch with no
network and $0 spent. Every episode received its own world's tool surface:

- renamed tools in world 7;
- page numbers in world 8;
- "Look up goods." in worlds 1 and 2;
- the id-order and reach descriptions in world 6;
- ranked retrieval in world 5.

The dry run left the cycle ledger unchanged and found no key material.

A scratch check (not a repository file) routed the runner's inference to the
honest scripted responders instead of the network. It gave 10/10 for both
engines, with `passed: true`.
