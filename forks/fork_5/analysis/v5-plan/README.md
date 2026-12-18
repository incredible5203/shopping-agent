# Frozen v4 review and v5 decision

Read the [decision and limits](../../update-plan-agent-v5-Codex-2026-12-18.md), [protocol](protocol.md) and [callers, lines and shared state](dependencies.json) together. The working agent, distribution and version file must match [v4](../../agent_v4.json). No successor agent is written. In-memory changes exist only for controlled comparisons.

| Question | Inputs and generator | Records |
| --- | --- | --- |
| What executes and what changed? | [Pins and static map](observe5.py), [trial source transformations](trials5.py), [static comparison](compare5.py) | [Frozen inventory comparison](comparison.json) |
| What happens after a conflicting response, missing limit, approval or stock change? | [Scripted stores](sim5.py) and [first comparison](matrix5.py) | [144 simulations and branch tests](matrix.json) |
| Can past credit return, or can a reservation overrule later evidence? | [Follow-up](follow5.py) | [40 more simulations, 15 revision paths and eight grant paths](follow.json) |
| Which old behaviors survive? | [Cohort comparison](preserve5.py), [historical indicators](archive5.py) | [Per-group digests](preserve.json), [public replay and repeated terminal responses](public.json) |
| Which tasks changed? | [Checks and tabulation](verify.py) | [Every paired action and resource count](paired.csv), [capability totals](summary.json) |

The JSON groups identical records under `variants`. Select the entry containing `v4`, `RNUBJCQWADESL` for the first integrated comparison or `RNUBJCQWADESLIYZ` for the final one. The final candidate reproduces all 144 main records in full, recorded in `follow.json` under `matched`. The paired CSV uses that equivalence. The request comparison counts from one, sorts the first concurrent pair and reports the first mismatch or missing request. Blank means no request differed. Every simulated response is generated fresh. Matching requests can still lead to different store actions. Charge numbers are simulated microdollars. A repeated terminal means a second deliberate environment step. HTTP transport replay is tested separately.

Run from `private/oro` with assertions enabled.

```sh
python3 -IB forks/fork_5/analysis/v5-plan/verify.py
python3 -IB forks/fork_5/analysis/v5-plan/verify.py --full --raw --comparison
```

Quick mode checks Git pins, source transformations, whole-program dependencies, key controls, links and both tables. Full mode regenerates both trial sets and previous cohorts. Raw mode needs the public client checkout and feedback caches. Comparison mode uses the v4 inventory and the fingerprint cache, rebuilding missing entries from matching local sources where available. New builds must use the current inventory. Replay this snapshot at its planning commit once the working source moves on.
