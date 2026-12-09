# Briefing for Wesley: version directories for forks and X agents

For: Wesley's fork session and builder session. Prepared December 9, 2026 from
Kevin's session, at the user's request. The user confirmed every point below.

The rule is in
[AGENTS.md, "Version directories for forks and X agents"](../AGENTS.md#version-directories-for-forks-and-x-agents-user-december-9-2026).
The companion briefing on the other December 9 rule revisions is
[wesley-rule-revisions-briefing-2026-12-09.md](wesley-rule-revisions-briefing-2026-12-09.md).

This version replaces the one committed in `f3b61baca` and amended in
`f057bac85`. It folds the user's confirmation in and adds the state of the
fork_1 move.

## 1. The rule in brief

- **One directory per line.** A line is one agent and its successive
  versions.
  - **Forks:** `forks/fork_1/` is the VENUS fork, until now `forks/venus/`.
    The next fork is `forks/fork_2/`, and so on. A fork directory also holds
    its working source, build tool, analysis and evaluations.
  - **X agents:** `xfamily/X0/` and `xfamily/X2/`. X1 gets its directory when
    it resumes, and a later child gets its own.
- **README.md at the top of each directory.**
  - **For a fork:** which miner it forks: the source name and version UUID,
    its bytes and SHA-256, the release observation, and the path of the
    unmodified original under `winners/`.
  - **For an X agent:** which X agent it is, its role, and its parent where it
    is a child.
  - **In both:** the working-source location, any former path, a version
    table, and a history section for earlier builds that have no version
    file.
- **Version files.** `agent_v0.py`, `agent_v1.py`, ..., each with a record
  `agent_vN.json`.
  - **Content:** the exact submitted bytes. For a version not yet submitted,
    the artifact that passed its gates; for an X agent that is the release
    artifact.
  - **Complete:** a version is complete when its build has passed its gates
    and its bytes are frozen as a candidate, for submission or for a paid
    evaluation.
  - **Numbering:** each completed version takes the next number, never skipped
    or reused.
  - **Version 0:** the line's latest submitted version when the directory is
    created. A line never submitted starts from its latest completed version.
  - **Immutability:** a version file and its record are never edited. A fix
    makes the next version.
- **Use.**
  - A submission stages a version file by hash. An X submission stages
    `xfamily/<agent>/agent_vN.py`, not `release/<slot>/agent.py` and not the
    `miners/` file. This settles your release-gate decision 5.
  - Paid evaluations, similarity checks and the wallet and hotkey checks all
    measure version files.
- **What stays.** The X working sources and build pipeline stay where the
  gates and tests read them: `implementations/`, `miners/`, `release_x.py`
  and the R19 checkpoint.
- **No identity strings.** Directory names and version numbers are
  repository names. They never enter an artifact.

## 2. Target layout

```
forks/
  fork_1/                  the VENUS fork (formerly forks/venus/)
    README.md              which miner it forks; version table; history
    agent_v0.py            version 0, exact deliverable bytes
    agent_v0.json          its record
    agent_v1.py
    agent_v1.json
    agent_v2.py
    agent_v2.json
    agent.py, build_fork.py, analysis/, eval/, ...   working source and tools
  fork_2/                  the next fork, when there is one
xfamily/
  X0/
    README.md              which X agent; working-source location; versions
    agent_v0.py
    agent_v0.json
    agent_v1.py
    agent_v1.json
  X2/
    README.md
    agent_v0.py
    agent_v0.json
```

## 3. Order: each line moves when its current version completes

Nothing moves under a running build.

| Order | Line | When | State at the time of writing (14:35 UTC) |
|---|---|---|---|
| 1 | fork_1 | R5.1 completed: paid run 20, 30/30, no wrong order (`8cac09510`) | **In progress, uncommitted.** See section 5. |
| 2 | X0 | When the X0 version of the [R20 X0 plan](r20-x0-update-plan.md) completes | Not started. That version's release artifact must pass the release gate under the current rules, with no family or version names in prompt text. |
| 3 | X2 | Any time: no build is running (D15) | Not started. |
| 4 | X1 | When it resumes (D9) | Not applicable. |

## 4. Version mapping (confirmed by the user)

| Line | Version | Build | Commit | Bytes | SHA-256 | Status |
|---|---|---|---|---|---|---|
| fork_1 | v0 | R4.6, `cruz` v1 | `2688d8cd` | 85,138 | `0b255e63…` | Submitted and accepted; public from 2026-12-14. Carries its design header and docstrings, as submitted. |
| fork_1 | v1 | R5 | `724365c03` | 130,170 | `f8247ff8…` | Frozen and paid-evaluated (run 19: 28/30, one wrong order); not submitted. |
| fork_1 | v2 | R5.1 | `aa9ca40bc` | 134,154 | `34b5e97f…` | Paid run 20: 30/30, no wrong order (`8cac09510`); not submitted. |
| X0 | v0 | v33 as submitted, `find_goods` (version `06b19439…`) | `50aeef122`, `miners/03_mixed_adaptive/agent.py` | 808,894 | `92cf3241…` | Submitted and accepted; public from 2026-12-14. Carries its header, docstrings, comments and identity constants, as submitted. |
| X0 | v1 | The next completed X0 release artifact | | | | Pending. |
| X2 | v0 | v5, release artifact `release/x2/agent.py` (source `x2.py` `5f7fcf70…` at `4c8adc33`) | `d92fb60b9` | 238,850 | `c2301f05…` | Completed, never submitted; stopped by D15. |

If a later fact changes a row, record the reason in the README.

Not versions:
- **`release/x0/agent.py` (`841b1c48…`).** A release build of v33 that was
  never submitted. It also fails the prompt identity rule.
- **Fork R1 `kai` and R3 `param`.** Rejected attempts; they go in fork_1's
  history.
- **X0's earlier internal versions, including v19 `mind`, submitted earlier.**
  They go in X0's history.

## 5. Steps for each line

### fork_1 (in progress)

State observed in the working tree at 14:35 UTC:

| Step | State |
|---|---|
| `git mv forks/venus forks/fork_1` | Staged, 1,427 paths |
| `agent_v0.py`, `agent_v1.py` and `agent_v2.py` | Present. Their SHA-256 values match the mapping (`0b255e63…`, `f8247ff8…`, `34b5e97f…`). |
| `agent_v0.json` to `agent_v2.json` | Present |
| Tools on new paths | `replay.py`, `scripted_trim.py`, `fork_eval.py` and `smoke.py` have no old path left; `build_fork.py` still has one `forks/venus` mention |
| README top | Not yet rewritten: it still opens with "VENUS fork" and the December 8 `kai` rejection |
| Commit | Not yet |

What remains:
1. **Rewrite the README's top.**
   - Open with "Fork of VENUS v10", the version UUID
     `06b14521-bc31-7f42-8000-069331c82c0b`, the source's bytes and SHA-256,
     the release observation, and the path of the original under `winners/`.
   - Then the working source (`forks/fork_1/agent.py`) and the former path
     (`forks/venus/`).
   - Then the version table (v0-v2) and the history (R1 `kai`, R3 `param`,
     the R4.x builds before R4.6).
2. **Resolve the last old path.** Fix the `forks/venus` mention in
   `build_fork.py`, unless it is a deliberate former-path note.
3. **Next versions.** A completed build writes the next `agent_vN.py` and its
   record. If `dist/` stays as a working output, say so in the README.
4. **References.** Live tools, tests and working notes use the new paths.
   Historical records keep their old paths, such as submission ledgers and
   earlier analyses; the README's former-path line resolves them.
5. **Check and commit.** Run the fork gate on the new paths and confirm byte
   identity. Then commit, staging only the fork's files.

### X0 (when its R20 version completes)

1. **Create the directory.** Create `xfamily/X0/` with:
   - `README.md`: X0, the dialogue and evidence orchestrator. Name the working
     source (`implementations/mixed_adaptive/agent.py`), the build artifact
     (`miners/03_mixed_adaptive/agent.py`) and the release step
     (`release_x.py`).
   - `agent_v0.py` and its record: v33 as submitted.
   - `agent_v1.py` and its record: the completed release artifact.
2. **The release step.** `release_x.py` writes the next version file, or its
   output is copied there when the version completes. `release.json` feeds
   `agent_vN.json`. Record in the README whether `release/x0/` stays as
   working output or is retired.
3. **Submission path.** Submission staging reads `xfamily/X0/agent_vN.py`.
4. **What does not move.** `implementations/`, `miners/` and the R19
   checkpoint files stay where they are.

### X2 (any time)

The same as X0, with `agent_v0.py` only. X2 stays stopped.

## 6. Checks after each move

- Every version file's SHA-256 matches its record and the mapping.
- The README names the forked miner or the X agent at the top.
- Version numbers run from 0 with no gaps.
- No file under a running build was moved. The gates and tests that read
  moved paths pass.
- No artifact contains a directory name or a version number.
- Submissions, paid evaluations, similarity checks and the wallet and hotkey
  checks name the version file they measured.
