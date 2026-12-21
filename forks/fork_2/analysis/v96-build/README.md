# Reproducing the fork_2 v96 evaluation

21 December 2026 in Berlin · [Approved scope](../../update-plan-agent-v96-Codex-2026-12-21.md) · [Build record](../../build-log-agent-v96-Codex.md) · [Program](../../agent.py) · [Validation](validation-Codex.json)

## Identity and evidence

[An independent constructor](implement-Codex.py) reads the numbered v95 from the decision commit, checks [eleven line edits](edits-Codex.json), rewrites 570 direct built-in calls by token location, reverses that operation and checks all existing decorators and three new owners. It produces the same 899,480 bytes as the [separate trial chain](../v96-plan/verify-Codex.py). [The common builder](development-Codex.json) compared 154 inputs. Only the artifact path differs between the standalone and installed builds. [The team check](team-Codex.txt) reports zero additional overlap under that test.

[The physical runner](physical-Codex.py) uses a different case order and compares complete observation digests, including calls and internal proposals. The [30 groups](physical-Codex.json) contain 39,554 visits. The 22 primary panels are one comparison. The five conditional groups, trail store, outdoor store and card cases overlap other inputs. Report them separately. [The original study](../v96-plan/README.md) records the positive controls, failed component trials and how to reconstruct individual rows. [The refusal probes](../v96-plan/guards-Codex.py) perturb the available work, step, buyer, cart, reason and refusal arguments. They reproduce the same 32 immediate checks and six fallback paths.

[The schedule records](mix-Codex.json.xz) preserve per-visit observations, CPU, wall time and remaining actions in isolated groups, interleaved groups and reverse order. [Timings](mix-Codex.json) were collected under concurrent load. Some visits already use the last step. Whole outcomes and remaining actions must match on replay. Elapsed times can vary.

[The 71 comparison digests](observations-Codex.json) match after restoring the old comparison label in two keyed files. [Supplemental runners](studies-Codex.py) use the old store, retention, mixed-product and authority contracts. [Historical reconciliation](history-Codex.py) maps 470 traced line events by unchanged source statements after reversing the built-in alias. It preserves the outcomes, histories and the ordered model requests. [Outdoor changes](outdoor-Codex.json) must exactly reproduce the approved ten refusal improvements. [The dependency runner](dependencies-Codex.py) retains the v95 lamp and contact changes and checks every other inherited expectation. [Lantern verification](controls-Codex.py) compares the actual 96 rows to the pinned original plus the previously accepted change list.

## Run locally

From `private/oro` with isolated CPython 3.12.15, use the fast archive check after freezing. The full command needs the v95 retained comparison directory from [the previous replay](../v95-build/replay-Codex.sh), the local recording archives, the frozen peer inventory and loopback access for the simulator. The shell driver rebuilds the installed distribution, so run full reproduction in a separate checkout at this freeze. The archive comparison uses the recorded timings only as a reference. A genuine inventory change needs a separate builder report.

```sh
B=forks/fork_2/analysis/v96-build
bash "$B/replay-Codex.sh" --check
bash "$B/replay-Codex.sh" "$V95_RETAINED"
```

The [freeze writer](freeze-Codex.py) revalidates the live reports and requires committed source and distribution. Its exclusive writes prevent replacement of a numbered file. Never rerun it on a completed freeze. No remote inference, purchase, key or submission is part of this procedure.
