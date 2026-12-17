# Reproducing the fork 2 v25 development checks

December 17, 2026 · [Build record](../../build-log-agent-v25-Codex.md) · [Plan](../../update-plan-agent-v25-Codex-2026-12-17.md) · [Planning probes](../v25-plan/README.md)

Run from `private/oro` with Bash and CPython 3.12.15. No provider key is needed. The local builder refreshes the working distribution. Use the working build at the recorded hash or an isolated checkout of that revision. The following commands do not freeze or submit a version.

## Build and isolate the changes

```bash
set -euo pipefail
F=forks/fork_2
G=$F/analysis/v25-build
P=$F/analysis/v23-build
H=$F/analysis/v24-build
C=$F/checks
V=$F/agent.py
T=$(mktemp -d)
pin=3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3
echo "$pin  $V" | sha256sum -c -
test "$(wc -c < "$V")" -lt 900000
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$T/build.json"
cmp "$F/dist/agent.py" "$V"
python3 -IB "$P/team.py" "$V" > "$T/team.txt"
python3 -IB "$G/stages.py" "$T" "$V" > "$T/stages.json"
cmp "$T/stages.json" "$G/stages-Codex.json"
```

[Stages](stages.py) checks the v24 pin, applies the [planning cleanup](../v25-plan/space-Codex.py) and [additional syntax cleanup](cleanup.py), checks equivalent nested code and function signatures, and separates the choice methods from the local action changes. It reconstructs the combined source in both directions. The handoff control restores the original model feedback to isolate the final-step decision. It is an experiment only. The [build](build-Codex.json) and [team comparison](team-Codex.txt) depend on the public and other team sources present at the time.

## Deterministic and recorded cases

The two archive sections below require the existing local recordings. The remaining scripted checks work without them. To run only synthetic duties, omit `--records` from [duties.py](duties.py). This reduces its case count to 62 and excludes the full archive summary.

```bash
paid=../../local-runs/fork2-v24-2026-12-17/paid
for t in base clean p1only localonly combo
do
    python3 -IB "$H/verify.py" "$T/$t.py" "$T/$t" --workers 4 > "$T/$t.json"
    python3 -IB "$G/duties.py" "$T/$t.py" --records "$paid" > "$T/$t-duty.json"
    python3 -IB "$F/analysis/v25-plan/choice-Codex.py" "$T/$t.py" > "$T/$t-choice.json"
done
for t in localonly combo
do
    python3 -IB "$G/local_tests.py" "$T/$t.py" > "$T/$t-local.json"
    python3 -IB "$G/transport.py" "$T/$t.py" > "$T/$t-transport.txt"
done
for t in clean combo
do
    python3 -IB "$G/independent.py" "$T/$t.py" > "$T/ind-$t.json"
done
python3 -IB "$G/parity.py" "$T" > "$T/parity.json"
python3 -IB "$G/replay.py" "$T" "$T/stages.json" "$paid" > "$T/replay.json"
cmp "$T/combo-duty.json" "$G/duties-Codex.json"
cmp "$T/combo-choice.json" "$G/choice-Codex.json"
cmp "$T/combo-local.json" "$G/local-holds-Codex.json"
cmp "$T/parity.json" "$G/parity-Codex.json"
cmp "$T/replay.json" "$G/replay-Codex.json"
```

[Independent runner](independent.py) stages the v24 tests in a scratch directory with explicit replacement input paths and SHA-256 checks. In its [report](independent-Codex.json) the legacy field `frozen` identifies the tested arm, and `control` identifies v24. The preflight approval experiment and reduced-contact arms are negative controls. The 672 recovery states compare whole histories, and resource elapsed times vary by machine load. [Parity](parity.py) runs the two source-seeded checks on a common seed, verifies their own-seed results and normalizes timestamps, elapsed times and input hashes. The five historical diagnostics are compared against the original failures.

[The replay](replay.py) uses the matched v24 clock per recording from the [planning study](../v25-plan/retries-Codex.json). It stops at a different model input. The [customer tests](duties-Codex.json) separately call the interview or choice path from five reconstructed shop states. Their first edits and disclosures are independent observations. Neither method continues a changed request with an old reply.

## Earlier v22 archives

Use the original P2 and corrected checkout directories. No raw customer conversation archive is copied to this directory.

```bash
P2=../../local-runs/anthony-2026-12-16/v22-paid-P2
CHECKOUT=../../local-runs/anthony-2026-12-16/v22-correction-paid.xIiUez/checkout
git show 5d2577ce5:forks/fork_2/agent.py > "$T/failed.py"
git show dd58245f9:forks/fork_2/agent.py > "$T/corrected.py"
python3 -IB "$P/replay.py" "$P2" "$CHECKOUT" "$T/failed.py" "$T/corrected.py" "$V" "$pin" --workers 4 > "$T/older.jsonl"
python3 -IB "$C/v23_choice.py" "$V" --checkout-results "$CHECKOUT" > "$T/old-choice.log"
python3 -IB "$C/v23_review.py" "$V" --checkout-results "$CHECKOUT" > "$T/old-review.log"
python3 -IB "$C/v22_spending_correction.py" "$V" --paid-evidence "$P2" > "$T/old-spending.log"
python3 -IB "$C/v22_review_correction.py" "$V" "$P2" --checkout-results "$CHECKOUT" > "$T/old-correction.log"
python3 -IB "$H/lead_choice.py" "$V" --checkout "$CHECKOUT" --check > "$T/old-lead.log"
python3 -IB "$H/price_v24.py" "$V" "$CHECKOUT/AE-v22-corrected-s0" > "$T/old-price.log"
python3 -IB "$G/review.py" "$T" > "$T/review.json"
```

[Review](review.py) checks the frozen archive digest, records every differing episode summary and rejects a new difference on any earlier credited outcome. The [saved report](review-Codex.json) also contains the comparison across the five main arms and the six archive extensions. Counts of team comparisons can change as new versions appear.
