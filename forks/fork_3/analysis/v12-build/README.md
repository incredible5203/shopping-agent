# Reproduce the isolated fork_3 v12 experiment

[Decision record](../../build-log-agent-v12.md) · [Approved work plan](../../update-plan-agent-v12-2026-12-16.md) · [Stage comparisons](out/paired.json) · [Independent public review](independent/README.md) · [Summary](out/summary.json)

Run from `private/oro` with Python 3.12 and assertions enabled. Use a new directory. The checked-in scripts rebuild the experiment from the pinned isolated v11 source. If that local copy is missing, follow the [v11 instructions](../v11-build/README.md) to reproduce it. The model, tools, working artifact, designated submission candidate and frozen versions are unchanged.

## Build and compare sources

```bash
set -eu
H=forks/fork_3/analysis/v12-build
B=forks/fork_3/analysis/v11-build
J=../../local-runs/fork3-v11-2026-12-16/checkout/agent.py
P=../../local-runs/anthony-2026-12-16/f3v10/checkout/agent.py
X=$(mktemp -d)
N="$X/neutral/agent.py"
S="$X/reviewed/agent.py"
python3 -IB "$H/build.py" "$J" "$N" --stage neutral
python3 -IB "$H/build.py" "$J" "$X/current/agent.py" > "$X/current.log"
python3 -IB "$H/build.py" "$J" "$X/current2/agent.py" > "$X/current2.log"
cmp "$X/current.log" "$H/out/build.txt"
cmp "$X/current.log" "$X/current2.log"
cmp "$X/current/agent.py" "$X/current2/agent.py"
mkdir "$X/reviewed"
cp "$X/current/agent.py" "$S"
python3 -IB "$B/compare.py" "$N" "$S"
python3 -IB "$H/extra.py" "$S" > "$X/reviewed/extra.json"
```

Each emitted stage is UTF-8 below 900,000 bytes. [Space recovery](space.py) checks equality of the syntax trees after removing internal annotations. Decorated functions, data fields, protocol methods and `agent_main` retain their annotations. Code or library consumers that introspect internal annotations can see the difference. The neutral replay and the shared-controller checks cover execution.

[Source comparison](../v11-build/compare.py) runs the existing public, team, inherited-overlap, identity and reachability checks in a temporary directory. The temporary source and distribution must be identical. Their report paths are ephemeral. The extra comparison checks other forks' untracked version files against actual public sources using the same normalized functions and paragraph definitions. The number of sources and the team inputs depend on the checkout. The previous untracked fork_2 v22 is identified in [extra.json](out/extra.json).

## Public cases and rollback tests

```bash
python3 -IB "$B/public_checks.py" "$N" "$X/neutral/public"
python3 -IB "$H/local.py" "$P" "$J" "$N" "$S"
python3 -IB "$H/interactions.py" "$S" > "$X/reviewed/cross.json"
python3 -IB "$H/variants.py" "$J" "$X/matrix" > "$X/matrix.log"
cmp "$S" "$X/matrix/ABCTRFE/agent.py"
python3 -IB "$H/paired.py" "$X" > "$X/paired.json"
cmp "$X/paired.json" "$H/out/paired.json"
python3 -IB "$H/experiments.py" "$X/matrix" "$X/trials" > "$X/alternatives.txt"
cmp "$X/alternatives.txt" "$H/out/alternatives.txt"
```

[Checks](checks.py) use the pinned public v11 review suite. They measure first checkout, stock, price and message combinations, automatic and forced reads, and seven plan previews. [Interactions](interactions.py) additionally crosses repeated product categories, first and subsequent bills, a strict or inclusive condition and a single available message. The review preview is a side-effect check. The recovery test explicitly substitutes a known line. Neither demonstrates end-to-end search quality. [Paired comparisons](paired.py) bind every intermediate build to its digest and preserve each changed case. The intermediate branches are diagnostic. Only the neutral checkpoint and final delivery are used for acceptance here.

[Local verification](local.py) preserves the historical runner's nonzero review exit. The old runner demands exact agreement with every archived action. The final [reconciliation](report.py) reads the underlying results and rejects a new exact-action failure, an unexpected changed transmission or an omitted comparison. It keeps both unresolved cancellations. The [entry observer](entries.py) replays three full reports with Python function entry monitoring enabled. Those reports must agree with the uninstrumented reports. The independent panel and the property contrasts have [separate instructions](independent/README.md).

The optional experiments reproduce the rejected broad stock invalidation and refusal edits. Run `public_checks.py` on each independent trial with a new output directory to inspect raw failures. [Alternatives](out/alternatives.json) lists earlier reader failures and the retained build. The branch that tried to neutralize undesired options also changed payloads required by the old fixtures. Its rejection leaves a real [side-effect risk](independent/legacy.md).

## Archived histories

The historical steps require the existing local archive and permission to use its scratch directories. All model and store responses are recorded locally. Do not supply a previous response to a different request.

```bash
python3 -IB "$H/history.py" "$N" archived replay suite
python3 -IB "$H/history.py" "$S" archived audit trace replay suite
python3 -IB "$H/report.py" "$X" "$H/out/interfaces.json" > "$X/summary.json"
cmp "$X/summary.json" "$H/out/summary.json"
```

The trace adapter changes only the instrumented `order_check` calls to carry the ownership projection or output dictionary. The native `buy_faults` observer and historical assertions are preserved. The audit comparison keeps the full recorded event sequence, decision fields and monetary evidence. It removes the change in proposal fingerprint caused by including variant details and reconstructs the corresponding state references before comparing.

To reproduce the seven divergent histories, run `compare.py` on `$X/trials/original/agent.py`, then `history.py` on that file with `archived`. Pass the original's directory followed by the desired stage directories to [prefixes.py](prefixes.py). The selected subset comes from the difference between the two raw unscored sets. The original archive's input and request matching checks still apply. The selected delivery must pass the full archive independently of this subset. See [initial comparisons](out/prefix.jsonl) and [correction](out/revised-prefix.jsonl).

The [interface results](out/interfaces.json) were produced separately under D34. The reconciliation reads only the approved aggregates and checks the delivery digest. A new build requires a new independent measurement. No practice-world run, paid inference, freeze or submission is part of this recipe.
