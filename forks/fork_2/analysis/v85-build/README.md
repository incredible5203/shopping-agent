# Local v85 verification

21 December 2026 in Berlin · [Build record](../../build-log-agent-v85-Codex.md) · [Decision](../../update-plan-agent-v85-Codex-2026-12-21.md) · [Validation](validation-Codex.json) · [Independent results](blind-results-Codex.md)

The [implementation](implement-Codex.py) checks 56 tracked inputs at the approved revision. It rebuilds from the frozen source, inlines the two groups of extracted expressions back into their syntax trees and checks the selector equivalence before sharing it. It checks every insertion, removal and replacement against 30 specified spans and restores all v84 bytes. The byte pin also rejects any unreviewed substitution within a changed span.

The [panels](../v85-reassessment/panels-Codex.py) compare the complete output of every case with the earlier payment selection. The [historical check](../v85-reassessment/history-Codex.py) uses the already evaluated payment reference and new v85 outputs. It compares all 13 files after normalizing program identities and proving each of 470 moved trace locations against the source. It stops reuse of recorded model answers if a request changes. No such change occurred. The existing payment reference and store preparation were reused by content. The local HTTP fixture was tested again with loopback available. The [independent shop](blind-Codex.py) tests a fresh buyer contract in three orderings. Its [source data](blind-Codex.json.xz) include attempted edits even if the ending repairs the basket.

Run these from `private/oro` with Python 3.12.15. The first two commands only check the committed evidence and version bytes. The full [replay](replay-Codex.sh) needs the archived v24 and v29 data, the same comparison inventory, local loopback and v85 as the working source. It also regenerates the payment reference and runs the normal distribution builder. Use an isolated checkout of this version for it. Never repeat the one-time archive writer.

```sh
python3 -IB forks/fork_2/analysis/v85-reassessment/verify-Codex.py --archive
python3 -IB forks/fork_2/analysis/v85-build/verify-Codex.py --frozen
bash forks/fork_2/analysis/v85-build/replay-Codex.sh "$(mktemp -d)"
```
