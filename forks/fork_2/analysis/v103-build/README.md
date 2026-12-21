# Verifying fork_2 v103

21 December 2026 in Berlin · [Approved changes](../../update-plan-agent-v103-Codex-2026-12-21.md) · [Build record](../../build-log-agent-v103-Codex.md) · [Program](../../agent_v103.py) · [Manifest](../../agent_v103.json)

Use isolated Python 3.12 with assertions enabled in private/oro. This check compares the numbered file with both source copies at the recorded commit, rebuilds it from the pinned parent and reconciles the captured measurements.

```bash
bash forks/fork_2/analysis/v103-build/replay-Codex.sh --check
```

For a full replay use the path to the v102 retained-scope102 directory as the argument. Use the same comparison corpus, local recorded responses and loopback simulator as the build. The driver creates a new scratch directory. The [archive writer](freeze-Codex.py) is separate and refuses to replace an existing numbered release.

* [Construction](implement-Codex.py) checks the source, manifest and approved files against ae18eddb1. It applies line edits independently of the proposal generator, reverses token substitutions and checks whole syntax trees after restoring the old reply method. [Installed checks](development-Codex.json) and [team comparison](team-Codex.txt) identify the exact bytes.
* [Store tests](physical-Codex.py) cover 30 groups and compare 1,097 visits under three schedules. [Chronology](authority-Codex.py) covers 10,704 visits and a separate protected set of 568, with 1,038 mixed visits in three orders. [Interval checks](interval-Codex.json) retain 216 observations.
* [Contracts](contracts-Codex.py) interleave 2,024 focused and 192 later-answer visits for each of the baseline, rename control and candidate. They also repeat the follow-up and four retained studies. [CPU and elapsed times](effort-Codex.json) and [mixed measurements](mix-Codex.json) reflect a shared host.
* [Historical adapter](matrix-Codex.py) resolves one v27 private helper lookup against the shortened identifier on the exact candidate. Keep the fixture, arguments, expected results and old sources unchanged. The retained replay installs the adapter in scratch through [preparation](prepare-Codex.py).
* [Product and basket results](retention-Codex.json) distinguish changed outcomes from intermediate state changes. [Weaving](weaving-Codex.json) uses the older v97 reference. [Ribbons](panels-Codex.py) reconcile all 1,284 rows. The primary count inside the inherited [panel table](panels-Codex.json) refers to an older baseline. Use [physical](physical-Codex.json) for v103.
* [Verification](verify-Codex.py) checks 71 report files, thirteen historical comparisons, 470 traced transitions and 1,392 recorded requests. The recorded stream yielded 51 wins in 74 cases. Five older incomplete suites remain visible in [validation](validation-Codex.json). All evidence is local.
