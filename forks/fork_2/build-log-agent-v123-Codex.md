# Train v123 implementation and verification

22 December 2026 in Berlin · [Approved plan](update-plan-agent-v123-Codex-2026-12-22.md) · [Reconstruction](analysis/v123-build/implement-Codex.py) · [Reproduction](analysis/v123-build/README-Codex.md) · [Validation](analysis/v123-build/validation-Codex.json)

The checked working and distribution files contain 899,931 bytes. SHA-256 is `5a3a12d65b8e8a58ebb575f98ee79b50284d1b417c48fd4b861281e909730e42`. They reproduce the selected trial from commit `4fcda604e0a337c2f0b403056c1927dd74af112c`. The strict byte limit permits 68 more bytes. The v122 archive is unchanged.

## Changes and their limits

1. The factor-only control reduces 899,890 bytes to 899,478. `Ending.has_quote` evaluates the live quote marker including step zero. `CartGate.log_refusal` keeps the existing log shape, truncation and lookup timing. Six offer lookups use `CartCheck.offer_tool`. Local hesitation matching is shared in the original scope. Reverse expansion and a separate control check the savings.
2. `Interview.note_reply` snapshots the pre-reply ceiling before the spending parser can clear it. `Interview.apply_instruction` uses the eligible channel, prompt, event and turn guards to keep that amount and its strictness on additional grants, questions, reports and shipping instructions. It also retains the wait on supported decisions, denials and replacement turns. A replacement term, current cancellation and later authorization still have their own checks.
3. `CartGate.reply_holds` recognizes an affirmative attribute clause followed by a separate refusal to pay. It passes the original text to the refusal and checkout checks. This protects the formal gate when it was actually reached. The early preference interview can still consume an omitted approval duty.

## Direct observations

| Reused local fixture | v122 correct | v123 correct |
|---|---:|---:|
| Compound replies | 76/108 | 108/108 |
| Independent wording | 256/288 | 288/288 |
| Changed order of clauses, corrections and limits | 184/384 | 384/384 |
| Further wording | 84/288 | 164/288 |
| Actual agent entry | 128/192 | 140/192 |
| Four price conditions | 200/384 | 220/384 |
| Two simulated tariffs | 256/384 | 268/384 |
| Other products and message budgets | 144/240 | 144/240 |
| Original entry and high tariff | 206/232 and 172/232 | Same |
| Mixed and isolated seller imports | 3,880/3,880 | Same |

These rows overlap. The 12 corrected vetoes each required 21 additional requests with the direct proposer. In the accounted replay they used 132 additional model calls in total and raised simulated cost by $0.0198 to $2.7162. The seller saw no additional customer contact. The remaining 52 failures in the 192-case panel include 48 improper payments and four missed purchases. Further wording still has 124 improper payments. The original entry panel retains 26 unsuitable edits.

## Investigation of historical differences

Each of the 31 selected reports and the separate wording report reproduced the plan. Seven older reports were reconciled against the v122-equivalent observations. The checks compare per-case data as well as scores.

* [Mixed imports](analysis/v123-plan/observations-Codex.zip) include 252 restored price snapshots across 64 visits. Fresh imports of all eleven stores agree with the interleaved run.
* [Screen](analysis/v123-build/ceiling-audit-Codex.json) covers 39,554 visits. The 256 differing visits have 864 restored ceiling frames. In 134 undispatched attempts the reason changed from a general payment hold to an unverified condition.
* [Dialogue](analysis/v123-build/dialogue-audit-Codex.json) records 189 further differences across 504 frames. All are restorations of an earlier amount.
* [Chronology](analysis/v123-build/chronology-audit-Codex.json) compares all 10,704 chronological and 568 protected visits using the original control digest for every group. The 2,664 changed records retain identical final seller results. In 24 later refusals the agent skipped two product reads and one blocked attempt per case. Steps fell by 48 and attempts by 72. All contacts, writes and receipts remain unchanged. The panel still contains 24 unfinished visits, 336 missed purchases and 960 false-success observations.

## Independent checks

The common builder passed against 181 files. The independent comparison used 354 public artifacts and 199 peer or historical comparisons with zero additional function or prompt matches. The initial compatibility job started before the comparison file was available. Its successful replacement ran with the complete comparison. The interrupted historical and peer jobs were rerun to completion. The independent checks cover 49 current cases, 67 duties, 56 holds, 21 page cases, nine resource scenarios and transport equality. Earlier historical suites retain failures, recorded in [the history](analysis/v123-build/history-Codex.json).

The compiler inventory covers 38 classes, 1,299 functions, 2,156 scopes, 20,135 bindings and 58,464 sites. The map records 20,055 unchanged, 51 changed, seven moved and 22 shared bindings. All 621 fields were linked, including 272 with multiple writers. The repeated 1,222-visit profile exercised 315 of 325 Loom fields. Only the short-circuit owner lookup counts may vary. Fixed hash seeds localize the variation to label adoption. Static coverage does not demonstrate all possible runtime paths.

This is a local evaluation build. No live model call, submission or remote evaluation was made.
