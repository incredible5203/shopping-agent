# Briefing for Wesley: version directories for forks and X agents

For: Wesley's fork session and builder session. Prepared December 9, 2026 from
Kevin's session, at the user's request.

The rule is in
[AGENTS.md, "Version directories for forks and X agents"](../AGENTS.md#version-directories-for-forks-and-x-agents-user-december-9-2026).
This briefing gives three things:
- the order of the reorganisation;
- the version mapping;
- the steps for each line.

**Update, later on December 9:** the user confirmed what this briefing
proposed:
- the `xfamily/` parent directory;
- the version-0 rule;
- the X working sources staying in place;
- the version mapping in section 3;
- the submission path through the version file.

Release-gate decision 5 is therefore settled.

## 1. Target layout

```
forks/
  fork_1/                  the VENUS fork (now forks/venus/)
    README.md              which miner it forks; version table; history
    agent_v0.py            version 0, exact deliverable bytes
    agent_v0.json          its record
    agent_v1.py
    agent_v1.json
    ...
    agent.py, build_fork.py, analysis/, eval/, ...   working source and tools
  fork_2/                  the next fork, when there is one
xfamily/
  X0/
    README.md              which X agent; working source location; versions
    agent_v0.py
    agent_v0.json
    agent_v1.py
    ...
  X2/
    README.md
    agent_v0.py
    agent_v0.json
```

- **Version files.** Each version file holds the deliverable of one completed
  version:
  - the exact bytes that were submitted; or
  - for a version not yet submitted, the artifact that passed its gates. For
    an X agent that is the release artifact.
- **Records.** Each `agent_vN.json` gives:
  - the build commit;
  - the source path and SHA-256 where the source differs;
  - the artifact's bytes and SHA-256;
  - the gate results;
  - submissions and paid evaluations, by path.
- **No edits.** A version file and its record are never edited. A fix makes
  the next version.
- **X working sources stay put.** The X agents' working sources and build
  pipeline do not move: `implementations/`, `miners/`, `release_x.py` and the
  R19 checkpoint.

## 2. Order: each line moves when its current version completes

A version is complete when its build has passed its gates and its bytes are
frozen as a candidate, for submission or for a paid evaluation. Nothing moves
under a running build.

1. **fork_1 (VENUS).** Moves when the R5.x version you are building
   completes.
   - At the time of writing, R5.1 is committed (`aa9ca40bc`) and the working
     tree has further uncommitted changes.
   - If R5.1 is the candidate, it is complete now. Otherwise the line moves
     with the next R5.x.
2. **X0.** Moves when the X0 version of the
   [R20 X0 plan](r20-x0-update-plan.md) completes. Its release artifact must
   pass the release gate under the current rules, including no family or
   version names in prompt text (D17's ordinary-meaning condition).
3. **X2.** No build is running (D15). Its last completed version can be
   organised at any time, for example together with step 1 or step 2.
4. **X1.** Gets its directory when it resumes (D9).

## 3. Version mapping (confirmed by the user)

Rule from AGENTS.md: version 0 is the line's latest submitted version when
the directory is created. A line never submitted starts from its latest
completed version. Earlier builds go in the README's history section.

The user confirmed this mapping. Fork_1's v2 is the R5.x that completes. If a
later fact changes a row, record the reason in the README.

| Line | Version | Build | Commit | Bytes | SHA-256 | Status |
|---|---|---|---|---|---|---|
| fork_1 | v0 | R4.6, `cruz` v1 | `2688d8cd` | 85,138 | `0b255e63…` | Submitted and accepted; public from 2026-12-14. Carries its design header and docstrings, as submitted. |
| fork_1 | v1 | R5 | `724365c03` | 130,170 | `f8247ff8…` | Frozen and paid-evaluated (run 19: 28/30, one wrong order); not submitted. |
| fork_1 | v2 | R5.1, or the R5.x that completes | `aa9ca40bc` for R5.1 | 134,154 for R5.1 | `34b5e97f…` for R5.1 | Current candidate; R5.1 paid run 20: 30/30, no wrong order (`8cac09510`). |
| X0 | v0 | v33 as submitted, `find_goods` (version `06b19439…`) | `50aeef122`, `miners/03_mixed_adaptive/agent.py` | 808,894 | `92cf3241…` | Submitted and accepted; public from 2026-12-14. Carries its header, docstrings, comments and identity constants, as submitted. |
| X0 | v1 | The next completed X0 release artifact | | | | Pending. |
| X2 | v0 | v5, release artifact (`release/x2/agent.py`; source `x2.py` `5f7fcf70…` at `4c8adc33`) | `d92fb60b9` | 238,850 | `c2301f05…` | Completed, never submitted; stopped by D15. |

Not versions:
- **`release/x0/agent.py` (`841b1c48…`).** It is a release build of v33 that
  was never submitted. It also fails the prompt identity rule.
- **Fork R1 `kai` and R3 `param`.** Rejected attempts; they go in fork_1's
  history.
- **X0's earlier internal versions, including v19 `mind`, submitted earlier.**
  They go in X0's history.

## 4. Steps for each line

### fork_1

1. **Move the directory.** `git mv forks/venus forks/fork_1`, so that history
   follows the files.
2. **Write the version files.** Write each `agent_vN.py` from its commit's
   `forks/venus/dist/agent.py`, and check its SHA-256 against the table. Write
   each `agent_vN.json`.
3. **Write the README.**
   - **Top:** "Fork of VENUS v10". Give the version UUID
     `06b14521-bc31-7f42-8000-069331c82c0b`, the source's bytes and SHA-256,
     the release observation, and the path of the unmodified original under
     `winners/`.
   - **Working source:** `forks/fork_1/agent.py`.
   - **Former path:** `forks/venus/`.
   - **Version table and history.**
4. **Update the tools.**
   - `build_fork.py`, `replay.py`, `scripted_trim.py`, `fork_eval.py` and
     `smoke.py` use the new paths.
   - A completed build writes the next `agent_vN.py` and its record. If
     `dist/` stays as a working output, say so in the README.
5. **Update references.**
   - Live tools, tests and working notes use the new paths.
   - Historical records keep their old paths, such as submission ledgers and
     earlier analyses. The README's former-path line resolves them.
6. **Check and commit.** Run the fork gate on the new paths, confirm byte
   identity, then commit, staging only the fork's files.

### X0

1. **Create the directory.** Create `xfamily/X0/` with:
   - `README.md`: X0, the dialogue and evidence orchestrator. Name the working
     source (`implementations/mixed_adaptive/agent.py`), the build artifact
     (`miners/03_mixed_adaptive/agent.py`) and the release step
     (`release_x.py`).
   - `agent_v0.py` and its record (v33 as submitted).
   - `agent_v1.py` and its record (the completed release artifact).
2. **The release step.** `release_x.py` writes the next version file, or its
   output is copied there when the version completes. `release.json` feeds
   `agent_vN.json`. Record in the README whether `release/x0/` stays as
   working output or is retired.
3. **Submission path.** Submission staging reads `xfamily/X0/agent_vN.py`.
   The user confirmed this, which settles your release-gate decision 5.
4. **What does not move.** `implementations/`, `miners/` and the R19
   checkpoint files stay where they are.

### X2

The same as X0, with `agent_v0.py` only. X2 stays stopped.

## 5. Checks after each move

- Every version file's SHA-256 matches its record and the table.
- The README names the forked miner or the X agent at the top.
- Version numbers run from 0 with no gaps.
- No file under a running build was moved. The gates and tests that read
  moved paths pass.
- No artifact contains a directory name or a version number. Directory names
  are repository names only.
- Submissions, paid evaluations, similarity checks and the wallet and hotkey
  checks name the version file they measured.
