# fork_2 v92 implementation evidence

21 December 2026 in Berlin · [Decision](../../update-plan-agent-v92-Codex-2026-12-21.md) · [Build record](../../build-log-agent-v92-Codex.md) · [Lighting counter](lamps-results-Codex.md)

## Identity and reachability

[The generator](implement-Codex.py) pins decision `1b96b79aa46120c79b42855ce605328226906935`. The 78 inputs cover both historical copies of the v91 agent, its approved successor plan, the 73 evidence files and two shared transformations. It verifies the [v91 archive](../../agent_v91.json), reconstructs both transformation orders, independently reverses the edited lines and checks expanded syntax outside `Interview.note_reply`. The [type checks](../v92-plan/types-Codex.json) verify the five private annotation aliases. The [execution observer](execution-Codex.py) exercises the affected statements across [36 complete reply histories](execution-Codex.json) while requiring the original ordered actions and state to remain reproducible.

The [installed build](development-Codex.json) and scratch build must agree apart from their artifact paths. The [team assessment](team-Codex.txt) checks additional function and long prompt overlap beyond shared public inheritance. The [full verifier](verify-Codex.py) compares both source copies, the [71 report digests](observations-Codex.json), [historical comparisons](history-Codex.py), [complete contract runs](contracts-Codex.json) and the [validation record](validation-Codex.json). Two historical files differ in the program name used as a result key. After restoring that label the files match. Every other digest agrees. The trace check maps each shifted source location back to the same statement. Older deviations remain visible in the historical record.

## Independent measurements

* The [contract checker](contracts-Codex.py) replays both programs on the seven panels from the decision. It compares all observed fields and independently verifies the studio and stationery ledgers. Two linked orders with an explicit instruction to stop skip two product reads each and terminate with the same unpaid basket.
* The [lighting counter](lamps-results-Codex.md) uses additional stock, buyer histories and fee changes. Its 2,400 paired visits retain 832 authorized sales. The 496 remaining failures require separate analysis of edit scope, price changes, conditional waivers and successive product revisions.
* The [timing sample](timing-Codex.json) uses every seventeenth sorted key in four panels, 450 visits in forward and reverse order for each source. Each visit uses its original action budget and a shared one-second local check. The result and remaining reserve must match or improve. With other validation jobs running, median elapsed time was 33.33 ms on v91 and 34.78 ms on v92. The 95th percentiles were 57.70 and 57.56 ms. Median process CPU was 8.77 and 9.18 ms. The timing includes the fixture and excludes external inference and network delay. Its one-second guard is a local check. It is not a competition deadline. Raw [timings](timing-Codex.json.xz) include both passes and remaining actions.
* [The recording replay](../v92-plan/checks-Codex.json) is restricted to matched model requests. The validation preserves the known outcomes, including unsuccessful ones. No new paid evaluation, public race, submission or remote shop action is included.

## Reproduction

Run in `private/oro` with CPython 3.12.15. The first three commands verify the archived build after a later installation. The complete replay needs a separate checkout with v92 installed, matching team inputs, the original local recordings and loopback access. It regenerates the distribution via the common builder. It checks a fresh timing sample separately because raw clock readings vary.

```sh
H=forks/fork_2/analysis/v92-build
python3 -IB "$H/implement-Codex.py"
python3 -IB "$H/execution-Codex.py" forks/fork_2/agent_v92.py
python3 -IB "$H/verify-Codex.py" --frozen
bash "$H/replay-Codex.sh"
```
