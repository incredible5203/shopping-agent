# Reproduce the fork_2 v101 build

21 December 2026 in Berlin · [Implementation](../../build-log-agent-v101-Codex.md) · [Decision](../../update-plan-agent-v101-Codex-2026-12-21.md) · [Verification](validation-Codex.json)

Run in private/oro using isolated Python 3.12.15 with assertions enabled.

```bash
bash forks/fork_2/analysis/v101-build/replay-Codex.sh --check
```

With a completed retained-reply100 directory from the v100 build as the argument in place of --check, [the full runner](replay-Codex.sh) rebuilds the observations at this release commit. Use a clean checkout, original Git history, matching comparison files and the local v24 and v29 recorded archives. ARCHIVES overrides their root. The simulator tests require local loopback. Run the broad study before the focus study because the latter reads the completed budget observations. A full rerun writes the local distribution. No submission or paid call is used.

* [Construction](implement-Codex.py) pins the decision, v100 and source hashes. It performs three line insertions on the old source independently of the plan generator. Reversing the alias and restoring the old note_reply must recover the entire original abstract syntax tree.
* [Focused replay](contracts-Codex.py) interleaves 1,130 observations and 132 additional revisions, reverses their order and checks all fields on three programs. [CPU and elapsed time](effort-Codex.json) describe a single run on a shared host. The five additional studies must reproduce [these report hashes](contracts-Codex.json) including their original errors.
* [Physical replay](physical-Codex.py) checks all 30 group digests in another order. Only the original 22 primary groups enter the 34,640 denominator. [Timed authority](authority-Codex.py) checks each observation in all eight groups including the separate protected panel. [Mixed schedules](mix-Codex.json) cover 1,097 pairs in three orders and the authority runner covers 1,038 visits in three orders. [The interval check](interval-Codex.json) covers all 216 literal intervals.
* [Historical checks](retained-Codex.sh) retain 13 result sets, including 470 state transitions and a replay of 1,392 recorded requests. An unexpected request ends reuse of the recorded sequence. [The supplemental comparison](retention-Codex.py) independently reconstructs all five changed product and wording panels and checks charges, accepted operations, contacts, errors and effort against original expectations. [The remaining comparisons](observations-Codex.json) cover 71 files.
* [The verification code](verify-Codex.py) checks installed and independent reports, observations and commit provenance. [The version writer](freeze-Codex.py) refuses to replace an archive. Five historical suites remain incomplete, including interview 1/4, approval proof 3/4, purchase validation 5/7, v10 15/25 and v21 38/42 with status 1. The 49 current local checks passed. This is an evaluation archive.
