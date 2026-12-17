# Offline tests for the fork 2 v26 plan

December 17, 2026 · [Decisions and constraints](../../update-plan-agent-v26-Codex-2026-12-17.md) · [v25 paid report](../../paid-eval-agent-v25-Codex-2026-12-17.md) · [Standing instructions](../../../../AGENTS.md#test-for-regressions-before-finalizing-every-update-plan-user-december-17-2026)

Use Bash and CPython 3.12 from `private/oro`. No inference key or network is needed. The two private recording directories must already exist. Every generated agent below lives in a new temporary directory. The datasets include changed prompts and unsafe experiments. None of those agents is a release candidate.

## Customer intent, item scope and negative controls

```bash
set -euo pipefail
F=forks/fork_2
P=$F/analysis/v26-plan
G=$F/analysis/v25-build
A=../../local-runs/fork2-v24-2026-12-17/paid
B=../../local-runs/fork2-v25-2026-12-17/paid
T=$(mktemp -d)
for label in invitation owner baskets
do
    python3 -IB "$P/$label-Codex.py" "$A" "$B" > "$T/$label.json"
    cmp "$T/$label.json" "$P/$label-Codex.json"
done
python3 -IB "$P/matrix-Codex.py" "$T/choices" "$A" "$B" > "$T/matrix.json"
cmp "$T/matrix.json" "$P/matrix-Codex.json"
python3 -IB "$P/challenge-Codex.py" "$T/choices/"{frozen,invitation,owner,both}.py > "$T/challenge.json"
cmp "$T/challenge.json" "$P/challenge-Codex.json"
python3 -IB "$P/replay-Codex.py" "$T/choices" "$T/matrix.json" "$A" "$B" > "$T/replay.json"
cmp "$T/replay.json" "$P/replay-Codex.json"
```

[Invitation](invitation-Codex.json) and [ownership](owner-Codex.json) isolate changes against the original bytes. Oversized variants measure behavior only. [Matrix](matrix-Codex.json) preserves all original signatures, checks the inverse of the logging change and tests both application orders. [Independent cases](challenge-Codex.json) were written after the exploratory cases passed. They expose losses hidden by the initial tests.

[Strict replay](replay-Codex.json) reproduces the original clock and action stream first. It feeds an archived reply only to an identical request. A mismatch ends the comparison at that point. Full matches require the same tool arguments, ordered lines, declines and labels. The comparisons between arms also include the normalized trace, first unconsumed request, contact history and reserve. Repeated checkouts use canonical tool names, including the renamed six-item interface.

## Basket comparison, safety and timing

```bash
python3 -IB "$P/selection-Codex.py" "$T/select.py" "$A" "$B" > "$T/selection.json"
python3 -IB "$P/selection-Codex.py" "$T/revised.py" "$A" "$B" --recheck > "$T/recheck.json"
python3 -IB "$P/guards-Codex.py" "$T/select.py" "$B" > "$T/guards.json"
python3 -IB "$P/guards-Codex.py" "$T/revised.py" "$B" --extra > "$T/guards-recheck.json"
python3 -IB "$P/earlier-Codex.py" "$A" "$B" > "$T/earlier.json"
for file in selection recheck guards guards-recheck earlier
do
    cmp "$T/$file.json" "$P/$file-Codex.json"
done
```

[Baskets](baskets-Codex.json) checks both ways to decline, the remaining resources and the actual cart at the boundary. The incomplete-cart trial evaluates the replica's behavior in isolation. The field-label experiment uses a reconstructed shelf and deliberately varied briefs. [Initial](selection-Codex.json) and [revised](recheck-Codex.json) comparisons use all 148 recordings. [Guard tests](guards-Codex.json) and [additional controls](guards-recheck-Codex.json) inject state changes at the pre-decline boundary or after a comparison. The raw instruction tests deliberately leave the parsed plan empty. They test disagreement between two representations and do not estimate how frequently the real model omits an instruction. [Earlier reads](earlier-Codex.json) stop immediately after a new observation, before consuming a reply to a changed input.

## Existing checks on both basket trials

```bash
for variant in select revised
do
    if test "$variant" = select
    then
        suffix=
    else
        suffix=-recheck
    fi
    src="$T/$variant.py"
    python3 -IB "$F/analysis/v23-build/team.py" "$src" > "$T/$variant.team"
    python3 -IB "$F/analysis/v24-build/verify.py" "$src" "$T/$variant-suite" --workers 4 > "$T/$variant-checks.json"
    python3 -IB "$G/duties.py" "$src" --records "$A" --require > "$T/$variant-duties.json"
    python3 -IB "$G/local_tests.py" "$src" > "$T/$variant-holds.json"
    python3 -IB "$G/transport.py" "$src"
    python3 -IB "$G/independent.py" "$src" > "$T/$variant-ind.json"
    python3 -IB "$P/verification-Codex.py" "$src" "$T/$variant" > "$T/$variant-verified.json"
    cmp "$T/$variant-verified.json" "$P/verification$suffix-Codex.json"
done
```

[Initial verification](verification-Codex.json) and [recheck](verification-recheck-Codex.json) require 49 current checks, unchanged historical outcomes and matching customer, hold and independent results. Only the source identifier, machine-dependent runtimes and peak allocations are normalized in the independent comparison. No timing improvement is inferred. The [first](team-Codex.txt) and [second](team-recheck-Codex.txt) source comparisons depend on which team and public files exist at execution. The checks do not establish service acceptance or a new paid score.
