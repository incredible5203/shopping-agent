# Reproduce the isolated v10 checkout experiment

[Decision record](../../build-log-agent-v10.md) · [Plan](../../update-plan-agent-v10-2026-12-16.md) · [Registration](register.md) · [Final checks](out/summary.json)

The deliverable is the `checkout` target in [build.py](build.py). Other labels are experiments. In particular, `integrated`, `reviewed` and `validated` are earlier revisions with known defects. The `final` directory in the independent review refers to the earlier integration at `7e987962`. The current checkout SHA-256 starts with `08e45cd7`. Keep the working repair and retained candidate intact.

## Build and verify

Run from the private repository root with the archived local recordings available. The historical regression scripts create their own isolated mirrors and print their result locations. The source builder refuses to replace a file or write inside the fork. Use a new output directory for each run.

```bash
set -e
B=forks/fork_3/analysis/v10-build
M=forks/fork_3/analysis/v8-recovery
E=forks/fork_3/analysis/v8-build
W=$(mktemp -d)
P="$W/checkout"
mkdir -p "$P"
S="$P/agent.py"
H=08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb
python3 -I -B "$B/build.py" --stage checkout "$S" > "$P/build.txt"
printf '%s  %s\n' "$H" "$S" | sha256sum --check
python3 -I -B "$M/compare.py" "$S" "$H" "$P/gate" --jobs 8
python3 -I -B "$B/controls.py" "$S" "$H" "$P/full"
python3 -I -B "$B/terminal_tests.py" "$S" "$H" "$P/terminal"
for name in joint_tests limit_tests evidence_tests audit
do
    python3 -I -B "$B/$name.py" "$S" "$H" "$P/$name.json"
done
python3 -I -B "$M/archived.py" "$S" "$H" "$P/archived.json"
python3 -I -B "$B/histories.py" "$W" checkout
python3 -I -B "$B/trace.py" "$S" "$H" > "$P/trace.log"
python3 -I -B "$B/d30/checkout.py" "$S" > "$P/d30.json"
```

[Independent public checks](independent/README.md) include expected actions and complete mock exchanges. Run each of `probe.py`, `verify.py`, `recheck.py`, `final_probe.py` and `sanity.py` in `independent` with the source and hash, redirecting stdout to the corresponding `$P/NAME.log`. Two readers exit 1 for the recorded decline versus silence differences. Check the headers, dispositions and verdicts in the [review](independent/findings.md).

Run the two historical families separately. Each completed with a review status of 1 in this build. Inspect the complete reports and every changed row. An incomplete result or unexpected exit status requires investigation.

```bash
python3 -I -B "$E/regression.py" "$S" "$H" --only replay --jobs 7 > "$P/replay.log"
python3 -I -B "$E/regression.py" "$S" "$H" --only suite --jobs 7 > "$P/suite.log"
```

The [snapshot reader](trace.py) pins the old trace source, supplies absent empty recovery and billing fields on disconnected v7 snapshots and allows only verified free-text differences on single-action declines. It verifies the original action name, non-note arguments, step and outcome. The historical source stays unchanged. The retained suite difference and the historical signature replacements are recorded in the [decision](../../build-log-agent-v10.md).

## Stages and audit trail

- The builder reconstructs the v9 checkout source from pinned earlier builders and checks its SHA-256. N uses the registered method and static-read measurements. N2 shares four more methods and binds the original per-controller shape functions. Both kept the 634 ordinary outcomes, 48 suite checks, all 104 checkout histories including unmatched prefixes and the 22 older basket histories. The two [neutral stage records](out/summary.json) include sizes and digests.
- A changes terminal direction, dispatch and recognition. B1 handles item and basket constraints, B2 adds billing and approval. The optional branches in [evidence.md](evidence.md) are measured on AB independently and together. The final D30 revision is a later step after the combined experiment. The [build log](out/build.txt) reports the actual intermediate sizes on the checkout path.
- To reproduce the isolated variants, generate N and N2 into `$W/N/agent.py` and `$W/N2/agent.py`, then make `$W/variants`. Run `python3 -I -B "$B/stages.py" "$W/variants" integrated AB A B1 B2 evidence schedule`. This calls the existing comparison code for each stage and reuses only input fingerprints indexed by content. For diagnostics the recovery reader intentionally returns failures on the branches without both optional changes.
- [collect.py](collect.py) takes the full experiment root and an output path. It requires the complete historical run tree, including N, N2, the variants, integration under `final`, both subsequent review revisions, a second checkout build under `rerun` and the final checkout results. It checks the original artifacts, stage gates, historical registrations and per-episode differences before exporting the compact [record](out/summary.json). The original run tree is `local-runs/anthony-2026-12-16/f3v10` relative to the workspace root.
- [D20](audit.md) describes the detached preflight observer and the limits of real-order evidence. [D30](d30/README.md) and its [final independent verification](d30/checkout.md) use public contracts. Only the independent operator ran D43. The [aggregate report](interfaces/interfaces.json) preserves the driver, adapters, hashes and paired verdict transitions. No protected example, driver or world is part of the build.
- The [initial](interfaces/interfaces-initial.json), [pre-review](interfaces/interfaces-pre-review.json), [rejected](interfaces/interfaces-rejected.json) and [intermediate](interfaces/interfaces-validated.json) reports preserve unsuccessful comparisons. D43 did not improve after the public fixes. No paid inference, sealed practice evaluation, qualification or release is included.
