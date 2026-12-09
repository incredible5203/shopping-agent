# X-family release gate (December 9, 2026)

This gate implements the release step that the standing development guidelines require before any further X
submission. The rules are in [AGENTS.md](../../AGENTS.md#standing-development-guidelines-user-december-9-2026),
"Submitted source explains nothing" and "No identity strings", with the
[workflow entry](../submission-review-workflow.md#december-9-2026-standing-development-guidelines) of the same day.

The X sources keep their docstrings, comments and identity constants, because the tests and the R19 checkpoint pin
them. A separate release step builds the bytes that are submitted. It does not edit an engine source, an existing
test, `miners/`, `prepare_miners.py`, `prepare_six_miners.py` or an R19 registry.

Built by Wesley's builder session on December 9, 2026. Nothing is committed: the artifacts under `release/` are
written but left uncommitted, for the coordinator.

## Files

| File | Role |
|---|---|
| [`release_x.py`](../../release_x.py) | The builder and its gates, for slot X0, X1 or X2. |
| [`release/identity-list.json`](../../release/identity-list.json) | The team's identity list, version `2026-12-09.1`, with the proposed collision register. |
| `release/x0/agent.py`, `release/x0/release.json` | The X0 v33 artifact and its record. Uncommitted. |
| `release/x2/agent.py`, `release/x2/release.json` | The X2 v5 artifact and its record. Uncommitted; X2 stops for this cycle (D15). |
| [`tests/test_release_x.py`](../../tests/test_release_x.py) | 39 offline tests, about 50 seconds. |

X1 is configured in the builder's slot table but was not built, because X1 is stopped.

**Where the builder lives.** `release_x.py` sits at the repository root, beside `prepare_miners.py` and
`prepare_six_miners.py`. Like them, it turns a committed source into the file that is submitted. It imports
`prepare_miners.preflight_source` and `validate_model_contract` from there, and the tests import it as they import
the other root modules. The release step is a standing step for every later X build, so it does not belong in the
R19 folder, `notes/six-candidate-r19-remediation/`, which holds one round's scripts.

The artifacts sit in `release/<slot>/`, not under `miners/`, for two reasons:

- `verify_strategy_delivery.py` requires `miners/` to hold exactly the three family folders;
- `prepare_miners.py` writes `miners/03_mixed_adaptive/agent.py` as the unstripped source, which the tests pin.

## Usage

From `private/oro`; offline, with no network and no paid call:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 release_x.py X0          # build, gate, write
python3 release_x.py X0 --verify        # rebuild in memory; compare with release/x0 (no write)
python3 release_x.py X2 --no-behaviour  # static gates only (no write)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
    python3 -m pytest -q tests/test_release_x.py
```

The builder writes `release/<slot>/agent.py` and `release.json` only when every gate passes, including the full
behaviour check. A failing or partial run (`--goals`, `--replays`, `--no-mixed`) writes nothing.

## How the transform works

The transform removes text only. It never renames an identifier, reformats, minifies, encodes or packs code.

1. **Bare string statements.** Every expression statement whose value is a string, bytes or f-string is removed,
   wherever it is. That covers module, class and function docstrings. The positions come from the AST.
   - A statement on lines of its own is deleted with those lines.
   - A statement that shares a line with code is cut at its columns, with its `;`.
   - A block left empty gets `pass` in the statement's place. X0 has one: `class KeyExhausted(PlanningFailure)`.
2. **Comments.** Every `tokenize` COMMENT token is removed. A comment-only line is deleted. A trailing comment is
   cut with the whitespace before it. A `#` inside a string is not a comment token, so it is untouched.
3. **Identity strings.** The list is `release/identity-list.json`.
   - An assignment of an identity string to a name that the code never reads is removed like a docstring. This
     applies to `IMPLEMENTATION_ID` in X0 and X2.
   - A used identity value is rewritten inside its own literal, with the same quotes, to the entry's neutral
     value. This covers a whole value, or a delimited token inside a longer string such as a prompt. The rewrite is
     re-evaluated and must give the planned value.
   - A used identity without a neutral value is not rewritten. The identity gate then fails, so a person decides.
     An implementation id or UUID inside a string is never rewritten in part.
4. **Blank lines.** Where removed lines leave a hole, the blank lines around it merge into the longest original
   run. No blank line is left at the start of the file or directly after a block opener. Blank lines inside strings
   are never touched.

**Why this approach.**

- `ast.unparse` would rewrite every line: quotes, parentheses, wrapping. The artifact would be a reformatted
  program rather than the source minus its text.
- Regular expressions cannot tell a `#` or a quote inside a string from code.
- The chosen approach uses each tool where it is exact. The AST finds the statements to remove, `tokenize` finds
  the comments and the string tokens, and the edits are applied by character offset, with the AST's byte columns
  converted per line. Every other byte of the source stays as written, and the diff against the source shows
  removals and the identity rewrites only.

## The gates

Each gate fails the build:

| Gate | Check |
|---|---|
| `explanatory_text` | No comment token and no bare string statement anywhere. Stricter than the fork gate's `explanatory_text`, which checks only the first statement of each body. |
| `identity` | No identity-list entry or pattern in any string value or identifier. Matching is on whole strings, case-insensitive. Token entries also match as delimited tokens inside strings and identifiers. A match passes only if the list declares it as a collision, and every declared match is reported. |
| `ast_equal` | `ast.dump` of the artifact equals that of the source after the same transform, which `expected_tree` computes on the AST alone. |
| `identifiers` | The artifact's identifier multiset equals the source's, minus the identifiers of removed statements (only `IMPLEMENTATION_ID`). Nothing is added. |
| `utf8`, `entry_point`, `size` | Strict UTF-8, one synchronous top-level `agent_main`, below 1,000,000 bytes. |
| `preflight`, `model_contract` | `prepare_miners.preflight_source` (below 900,000 bytes, imports, calls, entry point) and `validate_model_contract` pass on the artifact bytes. |
| `deterministic`, `idempotent` | A second build gives the same bytes. Transforming the artifact again changes nothing. |
| `behaviour` | See [Behaviour equivalence](#behaviour-equivalence). |

**Identity reads.** Neither `preflight_source` nor `validate_model_contract` reads an identity constant. They check
model literals, the policy class, imports, the entry point and size, so they run on the artifact unchanged. The
checks that do read identity read it from the source:

- `prepare_miners.bundle()` requires `BUILD_FAMILY == family`;
- the R19 `checkpoint.py` reads `IMPLEMENTATION_ID`.

For a release artifact, the builder reads both constants from the source at build time. It writes them to
`release.json` under `identity`, bound to the source SHA-256 and the artifact SHA-256. Any check that needs the
identity of a release artifact reads that record, never the artifact.

## Results: X0 v33 and X2 v5

The sources are the current committed files, unchanged since their commits. Their identities are X0
`mixed_adaptive.orchestrator.v33` and X2 `mixed_adaptive.joint_frontier.v5`.

| | X0 v33 | X2 v5 |
|---|---|---|
| Source | `implementations/mixed_adaptive/agent.py`, 808,894 B, `92cf3241…` | `implementations/mixed_adaptive/x2.py`, 267,835 B, `5f7fcf70…` |
| Artifact | `release/x0/agent.py`, 734,946 B, `841b1c486ec10020aecc1a803aebbaa3c50612e4a6a97524288c63c793bdc147` | `release/x2/agent.py`, 238,850 B, `c2301f05dda78f1096c704a608cea252dd7f41044ef24bcd163c99dba97b6159` |
| Lines | 10,394 → 9,514 | 5,414 → 5,028 |
| Comments removed | 407 (354 comment-only lines, 53 trailing) | 91 (73 comment-only lines, 18 trailing) |
| Bare strings removed | 182, all docstrings: 1 module, 11 class, 170 function | 127, all docstrings: 1 module, 44 class, 82 function |
| `pass` inserted | 1 | 0 |
| Labels removed | `IMPLEMENTATION_ID` | `IMPLEMENTATION_ID` |
| Values neutralised | 14 (13 whole values, 1 prompt token) | 1 (`BUILD_FAMILY`) |
| Gates | all pass | all pass |
| Identity matches | 36, all declared collisions; strict (no register): 5 values fail | 6, all declared collisions; strict: 3 values fail |
| Source commit | `50aeef12` (clean) | `4c8adc33` (clean) |
| Record | `release/x0/release.json` | `release/x2/release.json` |
| Builder and list | `release_x.py` `fc9ab074…`, `identity-list.json` `2af5dc1e…` (v `2026-12-09.1`) | same |

The counts equal the AGENTS.md inventory: X0 has 182 docstrings and 407 comments, X2 has 127 and 91.

### Identity strings neutralised

| Source value | Neutral value | Where |
|---|---|---|
| `'mixed_adaptive'` | `'refresh_first'` | `BUILD_FAMILY` (X0, X2); the X0 `POLICIES` and `FAMILY_SETTINGS` keys, the `PolicyConfig` name, and the `StrategyEngine` and `ClarificationLedger` defaults |
| `'single_precision'` | `'verify_first'` | X0 `POLICIES` (key and name), `FAMILY_SETTINGS` |
| `'multi_optimizer'` | `'compare_first'` | X0 `POLICIES` (key and name), `FAMILY_SETTINGS`, the `self.family == 'multi_optimizer'` test, and one token in the planner prompt |
| `IMPLEMENTATION_ID = '…'` | removed | X0, X2: the code never reads it |

Each neutral value names the first step of that policy's own `work_order` in X0's `POLICIES` table. These are
string values, not identifiers, and each is replaced in its own literal; the record lists every site.

**What the model sees changes.** X0 sends `family` in its planner snapshot, so the model now reads
`refresh_first` where it read `mixed_adaptive`. Its first planner prompt reads "...can be prioritized in
compare_first" in place of "...in multi_optimizer". These are 1 to 3 bytes per request. The telemetry `family`
field changes in the same way. X2 sends no identity to the model: its requests are byte-identical.

### Prompts checked for identity

X0's planner prompt (source line 2978, 35,365 characters) had one identity token, `multi_optimizer`. It is
neutralised, as above.

The X0 prompt also keeps three section headings that are not whole-string matches but name the family's display
name, a version or an update:

- "**Mixed v2** runtime protocol takes precedence";
- "**Mixed v2** procedure records";
- "**Mixed semantic update** protocol".

The last two are also exact keys in `_PLANNER_FIRST_SECTIONS`, the tuple that selects prompt sections. Rewording
them means changing the prompt and the tuple together in the X0 source. That is an engine change, which this task
excludes. **Decision 3** below.

The other prompt-like hits are ordinary words: "single-property question", "a multi-item basket", "model claims",
"not a single cent over", "don't mind" in a regular expression. X2's two hits are both "a single JSON object". The
record lists them under `prompt_identity_findings`.

### Collisions (reported, not silently exempted)

A collision is an identity-list value that the code also uses as an ordinary word or name. Identifiers cannot be
renamed, and the strings are functional. The list declares each collision explicitly, with its reason, as
**proposed and pending the coordinator's decision**. The gate passes a match only through such a declaration, and
the record reports every declared match by value, kind and line.

Without the register, the identity gate fails on exactly these values. The test
`test_collisions_are_reported_never_silently_exempted` checks this.

| Value (list category) | Kind | X0 | X2 | Use in code |
|---|---|---|---|---|
| `free` (agent name) | identifier | 6 | 0 | X0 local variable `free`, the free question slots |
| `free` (agent name) | string | 1 | 3 | X0 negation marker set; X2 `LACKING`, `('feel', 'free')` and query-argument name hints |
| `mind` (agent name) | string | 1 | 0 | X0 indifference vocabulary ("don't mind") |
| `child` (source name) | identifier | 27 | 0 | X0 loop variable over child expressions |
| `mixed` (family display name) | string | 1 | 1 | store-catalogue classification value |
| `single` (family display name) | string | 0 | 2 | X2 catalogue classification; "not a single cent over" grammar |

**`find_goods`** is on the list as the X0 v33 agent name. It is also the search tool's name in released ORO
episodes: it occurs 98 times as `tool_name` in `tests/r16_live_data.json`, and the R16 `LiveWorld` uses it. It
does not occur in the X0 or X2 artifact, because the agents read tool names from the runtime schemas.

- **Proposal:** never declare `find_goods` as a collision. A literal tool name in an artifact would also be a
  hard-coded tool name, so the gate should keep failing on it.
- **For later agents:** choose agent names that are neither tool names nor common words. Every name in the
  register is such a common word.

## Behaviour equivalence

For each input, `release_x.behaviour` runs the source and the artifact in one process, each in a fresh world, and
compares the following.

- **Exactly:**
  - every world call (name and arguments) in order;
  - the orders, declines and shopper messages;
  - the verdict;
  - the last stop event (outcome and reason);
  - errors and hangs;
  - for replays, the recorded responses served and any missing recording.
- **After the same neutralisation is applied to the source side:** every model request body and every telemetry
  event.
- **As reported deltas:** telemetry byte counts (`bytes`, `payload_bytes`), because a neutral value is shorter than
  the string it replaces.

| Set | X0 v33 | X2 v5 |
|---|---|---|
| Honest 30 public goals (R16 `LiveWorld`, honest scripted responders) | 30/30 identical; 355 world calls, 30 orders, 355 model requests | 30/30 identical; 254 world calls, 30 orders, 178 model requests |
| R19 recorded replays (`tests/r19_real_replay.py`: every recorded real response of the slot, no scripted repair) | 183/183 identical; 2,492 world calls, 87 orders, 3,187 model requests | 90/90 identical; 488 world calls, 28 orders, 442 model requests |
| Mixed-world set (`tests/r19_mixed_worlds.py`, 10 tasks over 3 world styles) | 10/10 identical; 116 world calls, 10 orders | 10/10 identical; 82 world calls, 10 orders |
| Request bytes, source minus artifact | +1 on 3,329 requests, +3 on 332 (the requests that carry the full planner prompt) | 0 on every request |

Verdicts are unchanged by construction:

- X0: 30 correct on the honest goals, 87 correct and 96 not finished on the replays, 10 correct on the mixed set;
- X2: 30 correct, 28 correct and 62 not finished, 10 correct.

**Negative control.** The test `test_the_behaviour_check_detects_a_changed_artifact` changes one value in the
artifact (the initial sample target, from 5 to 4). The check then reports a divergence, which shows that it can
fail. Source against source, 35 episodes per slot (10 honest goals, 20 replays and 5 mixed worlds) give identical
traces, so the harness is deterministic.

**What this does not show.** All of this is offline evidence. It shows that, given the same model responses, the
artifact acts exactly as the source does. With a real model, X0's 1-3 changed request bytes could change the
model's output, so the paid judgement must run on the release bytes ([next section](#paid-runs-measure-the-release-bytes)).
The R20 replica world (`tests/r20_replica_world.py`, in progress in another session, not touched here) is not yet
in the behaviour sets. It can be added as one more set once it lands.

Full numbers are in each `release.json` under `gates.behaviour`, with the SHA-256 of every harness file used.

## Paid runs measure the release bytes

Both runners stage a slot with
`git show <build>:<path>`, assert its SHA-256, and load the staged copy:

- `notes/submissions/r19-paid-eval-2026-12-08/paid_eval.py`, `stage`;
- `mixed_paid.py`, which reuses `paid_eval.stage`.

They then call `run_episode(world.episode(), telemetry=events)`. The release artifact keeps `run_episode`, its
signature and its default family argument, the neutral `BUILD_FAMILY`. **No change to the runners is needed.**
Once `release/x0/agent.py` is committed at `<commit>`, the following commands (shown, not run) stage it:

```bash
python3 -I notes/submissions/r19-paid-eval-2026-12-08/paid_eval.py --out DIR --slots X0 \
    --build <commit> --path X0=release/x0/agent.py \
    --artifact X0=841b1c486ec10020aecc1a803aebbaa3c50612e4a6a97524288c63c793bdc147 --key-file PATH
python3 -I notes/submissions/r19-paid-eval-2026-12-08/mixed_paid.py --mixed --out DIR --slots X0 \
    --build <commit> --path X0=release/x0/agent.py --artifact X0=841b1c48… --key-file PATH
```

Proposals (not made here):

1. The `--path` help text says "a committed source equals its built artifact". That is no longer true for X slots.
   A later runner should default X slots to `release/<slot>/agent.py`.
2. The `ORO_PARITY_ARTIFACTS=1` column of `tests/r19_real_replay.py` `ENGINE_SLOTS` still points to
   `miners/03_mixed_adaptive/agent.py` and `agent_v2.py`. A paid run of the release bytes records their SHA-256 in
   `plan.json`, and `fidelity` is computed only when the replayed engine has those bytes. To replay such a run with
   fidelity, point the artifact column at `release/x0/agent.py` and `release/x2/agent.py`. That is a one-line edit
   of a test file, which this task excludes.
3. A paid replica run (R20 X0 plan) must stage the release path in the same way.

## Line for `miners/registry.json`

The coordinator should add these entries under a new top-level key `releases`. This task does not edit the
registry. `prepare_miners.prepare_outputs` keeps unknown top-level keys (`{**prior, ...}`), and
`verify_strategy_delivery.py` does not check them.

```json
"releases": [
 {"slot": "X0", "family": "mixed_adaptive", "implementation_id": "mixed_adaptive.orchestrator.v33",
  "source": {"path": "implementations/mixed_adaptive/agent.py", "sha256": "92cf324104b0f1596b990071444f425b9553c1ce33c38d96564565586b305d07"},
  "artifact": {"path": "release/x0/agent.py", "bytes": 734946, "sha256": "841b1c486ec10020aecc1a803aebbaa3c50612e4a6a97524288c63c793bdc147"},
  "release_record": "release/x0/release.json", "identity_list_version": "2026-12-09.1", "builder": "release_x.py"}
]
```

X2 v5 has the matching line in `release/x2/release.json` (`registry_line`). Under D15, X2 stops for this cycle, so
add it only if X2 is resumed. Each record carries its line as `registry_line`.

## Decisions needed

1. **Collision register.** Approve the five proposed collisions (`free`, `mind`, `child`, `mixed`, `single`) or
   change the list. Without the register, the gate fails for X0 and X2.
2. **Neutral values.** Confirm `refresh_first`, `verify_first` and `compare_first`, or choose others. They are
   three fields in the identity list. X0's model input changes with them.
3. **X0 prompt headings.** Decide whether "Mixed v2 ..." and "Mixed semantic update protocol" are reworded in the
   X0 source, in the next X0 package, together with `_PLANNER_FIRST_SECTIONS`.
4. **List scope.** The list includes the family display names (`single`, `multi`, `mixed`), slot labels, wallets,
   hotkeys, team names, version and round tags, and UUIDs. Confirm that scope; the display names cause most of the
   collisions.
5. **Submission path.** From now on, an X submission stages `release/<slot>/agent.py` bound by its
   `release.json`, not `miners/03_mixed_adaptive/agent.py`. The submission procedure and the registry should say
   so.
6. **Precheck similarity.** The R19 precheck compares sources. ORO compares submitted bytes. Stripping leaves the
   AST and the prompts nearly unchanged, so the measured similarity should barely move. Running the structure
   check on the release artifacts would match what ORO sees.
