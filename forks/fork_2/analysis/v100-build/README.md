# Reproducing fork_2 v100

21 December 2026 in Berlin · [Approved scope](../../update-plan-agent-v100-Codex-2026-12-21.md) · [Implementation](../../build-log-agent-v100-Codex.md) · [Result](validation-Codex.json)

Use isolated Python 3.12 with assertions enabled in private/oro at the release commit. Check the stored evidence with the command below.

```bash
bash forks/fork_2/analysis/v100-build/replay-Codex.sh --check
```

[Full reproduction](replay-Codex.sh) takes the absolute path of a completed v99 retained-carry99 directory instead of the switch. Use a clean checkout, the original Git history, the matching local peer corpus and the local v24 and v29 recorded archives. ARCHIVES overrides their root. Full reproduction prepares disposable source copies, writes a local distribution and does not submit or make a paid request.

## Checks and boundaries

* [Construction](implement-Codex.py) reads v99 and the approved decision at the pinned commit. It changes name tokens reversibly and performs three line edits independently of the trial generator. The final hash, compilation and the entire syntax tree outside Interview.note_reply must agree after reversing the aliases.
* [The independent contrast](contracts-Codex.py) replays 1,434 complete observations on each of v99, the reversible name changes alone and the new artifact. It interleaves cases in reverse and checks arguments, state, contacts, receipt and effort. [Observed times](effort-Codex.json) give CPU and elapsed seconds in that order. The same runner reproduces [the inscription, wording, spare contact, delivery and timing reports](contracts-Codex.json) under a scratch output directory. Original fixtures and assertions are retained.
* [The shop runner](physical-Codex.py) reverses the order within half of each panel, compares full digests for 30 groups and independently scores 22 of them. See [the complete shop results](physical-Codex.json). One paper refusal had two observed legal retry counts during planning. Only those two complete digests are permitted. An additional check on the single changed observation requires equality outside attempts. The installed version reproduced the original control including the second local refusal. The [v99 retry study](../v100-plan/retry-Codex.json) explains this difference.
* [The authority runner](authority-Codex.py) compares every dispatch to the permissions available at that time. The [10,704 chronological visits](authority-Codex.json), 568 protected visits, 304 inventory configurations and [216 literal intervals](interval-Codex.json) have different purposes. Keep their denominators separate. Repeat 1,038 chronological and [1,097 shop pairs](mix-Codex.json) in three orders. A final receipt alone can overlook an earlier prohibited change.
* [Wide comparisons](observations-Codex.json) use 71 output files. [The historical runs](retained-Codex.sh) and [independent capture](verify-Codex.py) compare 13 result sets, 470 ordered state changes, the simulator and recorded inference requests, including their counters. An unexpected request ends reuse of the recorded sequence. [The common development gate](development-Codex.json) must equal the independent builder except for the artifact path. The [writer](freeze-Codex.py) checks the source commit and refuses to replace an archive.
* Five inherited partial suites stay visible. Interview passes 1/4, approval proof 3/4, purchase validation 5/7, v10 15/25 and v21 38/42 with the latter exiting 1. This is a local evaluation artifact. The tests cannot establish the rate of errors in a live race.
