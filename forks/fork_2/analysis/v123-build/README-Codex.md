# Reproduce the train v123 evaluation build

22 December 2026 in Berlin · [Decision](../../update-plan-agent-v123-Codex-2026-12-22.md) · [Build review](../../build-log-agent-v123-Codex.md) · [Version](../../agent_v123.json) · [Validation](validation-Codex.json)

Use Python 3.12 from the private repository with assertions enabled. These commands read the immutable source, rebuild the reference from the pinned v122 file and validate the stored evidence.

```bash
f=forks/fork_2
a=$f/analysis
j=$a/v123-build
k=$a/v123-plan
p=$a/v122-plan
python3 -IB "$k/evidence-Codex.py" --source
python3 -IB "$j/verify-Codex.py" --source
python3 -IB "$j/index-Codex.py" "$f/agent_v123.py" --check
```

The [generator](implement-Codex.py) binds the decision, archive, sources and scripts to the plan commit. Its output contains only the working reference and two controls in scratch. The [common version writer](freeze-Codex.py) is a one-time operation. It verifies the committed build, rejects existing files and checks the exact build commit after writing. Do not run that operation to reproduce an existing version.

## Recompute observations

Use a disposable checkout of the build commit for the working copy checks. The archived records identify the peer set used at the time. A later checkout may have additional peers. The independent adapter reads existing local historical data. No model key or live connection is required.

```bash
root=$(mktemp -d)
q=$root/verified
h=$root/history
out=$root/final
mkdir -p "$out" "$root/last" "$root/again" "$root/owners"
python3 -IB "$j/implement-Codex.py" "$q"
cmp "$q/arms/combined.py" "$f/agent.py"
python3 -IB - "$j" "$h" <<'PY'
from pathlib import Path
import runpy,sys
runpy.run_path(sys.argv[1]+'/implement-Codex.py')['history'](Path(sys.argv[2]))
PY
python3 -IB "$a/v59-build/builder-Codex.py" "$root/features" --prepare
python3 -IB "$j/build-Codex.py" "$root/features" > "$h/development.json"
python3 -IB "$a/v59-build/team-Codex.py" "$f/agent.py" "$root/private" > "$h/team.txt"
python3 -IB "$a/v112-plan/replay-Codex.py" "$h" compat ../../local-runs/fork2-v24-2026-12-17/paid selected
for name in wording holdout unseen challenge ceiling fresh negation extra
do
    python3 -IB "$k/replies-Codex.py" "$q" "$out" "$name" share combined
done
python3 -IB "$k/unseen-Codex.py" "$q" "$root/last" share combined
python3 -IB "$k/entry-Codex.py" "$q" "$out"
python3 -IB "$k/order-Codex.py" "$q" "$out" combined
python3 -IB "$k/validation-Codex.py" "$q" "$out" combined
python3 -IB "$k/tariffs-Codex.py" "$q" "$out" share combined
for name in entry timing expiry
do
    python3 -IB "$k/controls-Codex.py" "$q" "$out" "$name"
done
for name in air conditions transition joint omission
do
    python3 -IB "$p/panels-Codex.py" "$q" "$out" "$name" share combined
done
python3 -IB "$p/cross-Codex.py" "$q" "$out" share combined
python3 -IB "$p/merchants-Codex.py" "$q" "$out" share combined
python3 -IB "$p/retry-Codex.py" "$q" "$out"
python3 -IB "$p/mixed-Codex.py" "$q" "$out" combined share
python3 -IB "$k/isolated-Codex.py" "$q" "$out"
python3 -IB "$k/relations-Codex.py" "$q" "$out" combined share
for name in full dialogue approval constraints products screen
do
    python3 -IB "$a/v120-plan/history-Codex.py" "$h" "$out" "$name"
done
python3 -IB "$a/v120-plan/trials-Codex.py" "$h" "$out" revisions selected
python3 -IB "$j/profile-Codex.py" --repeat "$root/again" "$f/agent.py"
for seed in 0 11
do
    PYTHONHASHSEED=$seed python3 -B -P -s "$j/owners-Codex.py" "$root/owners"
done
python3 -IB "$j/owners-Codex.py" "$root/owners" --compare
python3 -IB "$j/verify-Codex.py" "$root"
```

The first capture ran the [profile](profile-Codex.py) on the installed source before the static inventory, followed by an independent repeat. The [verifier](verify-Codex.py) allows only the identified short-circuit owner read counts to vary between profiles. The final reproducibility check compares pinned peer and profile metadata too. For a new environment inspect those metadata separately before comparing results. The original build used `--capture` to persist the records.

## Follow state across the build

[Functions](functions-Codex.tsv), [bindings](variables-Codex.tsv.xz), [fields](state-Codex.tsv), [conditional reads](conditional-Codex.tsv), [graph](graph-Codex.json.xz), [origins](flow-Codex.json.xz), [scope changes](map-Codex.json.xz), [profile](trace-Codex.json), [owner variations](owners-Codex.json) and [residuals](residual-Codex.json) refer to the same source. The [history](history-Codex.json) stores fresh observation digests and the corresponding reference digests. The 31 `choice` and one `last` series are in [the v123 plan archive](../v123-plan/observations-Codex.zip). The seven `bounded` historical series are in [the earlier archive](../v121-plan/observations-Codex.zip). Historical metadata changes with the pinned sources. Actual case rows and scores are compared separately. The factored control's intermediate mapping has a compact archive record and a digest of its complete original graph.

The [screen](ceiling-audit-Codex.json), [chronology](chronology-audit-Codex.json) and [dialogue](dialogue-audit-Codex.json) audits enumerate the changed cases. Chronology uses the [full historical control](chronology-base-Codex.json.xz), verified group by group against the [v110 digests](../v110-build/authority-Codex.json). Regenerate it with the original v111 replay module's setup function, its pack function and LZMA preset 2. A sparse record inherits the verified group control. The verifier checks the complete seller result and separates the 24 shorter refusals from undispatched changes in the internal reason.
