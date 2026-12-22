# Reproduce the Race 61 reassessment

22 December 2026 in Berlin · [Findings](review-Codex.md) · [Decision](../../../update-plan-agent-v111-Codex-2026-12-22.md) · [Original protocol](design-Codex.md)

Work from the private repository with Python 3.12 and assertions enabled. These commands create disposable miners in scratch storage. No network connection, credentials, official grader or paid model is needed. The public feedback archive is pinned by digest. The separately supplied workbook is used only for the tool timeline and ranking reconstruction. Its original path is outside the private repository. The archive check works without it.

## Read and check the recorded results

```bash
set -eu
a=forks/fork_2/analysis
d=$a/v111-plan
n=$d/race61
python3 -IB "$n/verify-Codex.py"
```

The verifier reconstructs the trial in memory and checks the frozen source, current snapshot, distribution, public data digests, prior guard scores, trial outcomes and [manifest](manifest-Codex.json). After a future implementation, run this historical check from a checkout containing the v110 working files. The [checks record](checks-Codex.json) contains aggregate replay evidence and hashes. The local historical raw replays can be recreated with the commands below.

## Repeat the new measurements in scratch storage

```bash
q=$(mktemp -d)
o="$q/reports"
mkdir "$o"
python3 -IB "$d/trials-Codex.py" "$q"
python3 -IB "$n/arms-Codex.py" "$q"
python3 -IB "$n/field-Codex.py" "$o"
python3 -IB "$n/paths-Codex.py" "$o"
python3 -IB "$n/measure-Codex.py" "$q" "$o"
python3 -IB "$n/adapt-Codex.py" "$q" "$o"
python3 -IB "$n/transfer-Codex.py" "$q" "$o"
python3 -IB "$n/entry-Codex.py" "$q" "$o"
book=../../Race61-train-v10-kite-v2.xlsx
if test -f "$book"
then
    python3 -IB "$n/ranking-Codex.py" "$q" "$book" "$o"
fi
for report in "$o"/*
do
    cmp "$report" "$n/$(basename "$report")"
done
```

The 27 non-value response types are manually labeled in [coding](coding-Codex.tsv). The field program checks the source projections against all results. The ranking program invokes the workbook check. A name match measures access to a spelling. A seller comparison measures a single claimed property. A correct final purchase does not excuse a preceding wrong edit. None of these measures is a race replay.

The isolated brief reader receives scripted incomplete entries. The entry-point tests use a fresh, deterministic action policy for every program. No prior generated answer is reused across a changed prompt. Each primary case key records product, omission flag, eligibility flag, alternate field wrapper and step budget. Adverse case keys record product, omission flag and eligibility. The `early` row adds a fixture-only dispatch intervention. It is not a standalone miner. The `pre_` controls isolate effects without the compact guard and exceed the source limit. The `wide` trial is the discarded general numeric recovery. The `pilot` comparison rejected every unrecognized numeric suffix.

## Repeat the inherited comparisons

```bash
for panel in revisions screen approval constraints
do
    python3 -IB "$n/replay-Codex.py" "$q" "$panel"
done
python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/joint.py" "$q/public" > "$q/team.txt"
python3 -IB "$a/v71-plan/peer-Codex.py" "$q/features" "$q/arms/joint.py" > "$q/build.json"
python3 -IB "$n/replay-Codex.py" "$q" compat ../../local-runs/fork2-v24-2026-12-17/paid
```

The compatibility check consumes previously recorded local responses. Its adapter resolves the old serializer name for this digest. The harness redirects outputs into the new scratch directory, leaving earlier evidence intact. Run `python3 -IB "$n/verify-Codex.py" --capture "$q"` only in a disposable checkout to regenerate the two local summary files. It checks per-visit guard equality before recording. Source and team counts depend on the locally available comparison set. The longer historical dialogue and chronology panels were not rerun here. They are required before a future freeze.
