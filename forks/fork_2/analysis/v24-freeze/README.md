# v24 independent checks

December 17, 2026 · [Follow-up plan](../../update-plan-agent-v24-followup-Codex-2026-12-17.md) · [Development checks](../v24-build/README.md)

Run in Bash from `private/oro` using CPython 3.12.15. All responses are scripted or read from existing local records. The planning probes and the previous build refer to the development snapshot at `2c76c52818e160c0598fcd3d023a6b9f127d6d50`. The source and distribution paths are mutable. Use the two pinned copies below for comparisons.

## Candidate and independent controls

```bash
set -euo pipefail
F=forks/fork_2
J=$F/analysis/v24-plan
H=$F/analysis/v24-build
K=$F/analysis/v24-freeze
P=$F/analysis/v23-build
T=$(mktemp -d)
git show 2c76c52818:forks/fork_2/agent.py > "$T/start.py"
cp "$F/agent_v24.py" "$T/pin.py"
PIN=21f30e2bfe00ee56b644112d3dd88d03ec3267c2adc7ec1bf97122f6436fcd51
echo "$PIN  $T/pin.py" | sha256sum -c -
python3 -IB "$K/independent.py" "$T/start.py" "$T/pin.py" > "$T/independent.json"
cmp "$K/independent-Codex.json" "$T/independent.json"
```

The [independent summary](independent-Codex.json) records the cases tested against both source hashes. The scripts can also run individually to inspect specific calls and orders.

- [Scope matrix](scope_matrix.py) uses the planning fixture and its independent basket oracle. Only the original aggregate and split inputs are exercised. Neither the grouping nor the allocator is replaced. Each valid basket is repeated with stock failure, a cap violation and absent approval.
- [Additional baskets](scope_independent.py) check direct checkout and forced finish with unseen product families, identical titles, mixed owners and reordered demands. [Language controls](language_scope.py) include preferences, conditions, retractions, references and unequal counts. Its checks preserve the control's correct outcomes. The report lists any existing misses separately.
- [Overlapping requests](final_owners.py) check shared eligibility, a required third item, prices and references. [Order permutations](order_matrix.py) switch clause order, cart order, quantity representation, and whether the supplied brief goes through the normal item reader.
- [Empty-cart paths](brief_paths.py) supply an item brief, then call the agent's real item reader and finish path. The full-detail and sparse-detail conditions have separate results. An incomplete listing for the second family produces the same 20 missed orders on both sources. These tests do not evaluate live model parsing.
- [Approval controls](approval_regression.py) test mixed instructions, quoted amounts, changes, fees and refusals. The optional preflight comparison uses the separate planning intervention. It loses seven legitimate purchases when a reply raises the limit. The frozen candidate retains the original dialogue.
- [Held-cart controls](held_check.py) verify order, zero and unknown quantities, duplicate IDs and single reads at 781 inputs.

## Isolating code changes

```bash
python3 -IB "$J/space_trial.py" "$T/start.py" "$T/space" > "$T/space.json"
python3 -IB "$K/prepare.py" "$T"
python3 -IB "$K/freeze_space.py" "$T/retained.py" "$T/reduced.py" > "$T/locals.json"
python3 -IB "$K/compact.py" "$T/reduced.py" "$T/plain.py" > "$T/compact.json"
cmp "$T/locals.json" "$K/locals-Codex.json"
cmp "$T/compact.json" "$K/compact-Codex.json"
for arm in start reduced plain pin; do
    python3 -IB "$H/verify.py" "$T/$arm.py" "$T/$arm" --workers 3 > "$T/$arm.json"
done
python3 -IB "$K/compare.py" "$T" > "$T/parity.json"
python3 -IB "$K/pages.py" "$T/start.py" "$T/pin.py"
python3 -IB "$K/resources.py" "$T/pin.py" "$T/start.py" > "$T/resources.json"
python3 -IB "$P/team.py" "$T/pin.py" > "$T/team.txt"
```

The first reduced copy combines six common cart reads and removes only function-local annotations. The next removes annotations on empty collections initialized inside methods. [Local](locals-Codex.json) and [instance](compact-Codex.json) comparisons preserve nested compiled code, including constants, arguments, flags and exception tables, excluding source coordinates. Class definitions, runtime assignments and function signatures retain their roles. All three diagnostic counters remain present. The old `over_stated_limit` helper was removed in the final source. Its historical probe uses frozen v21.

The [54 comparisons](parity-Codex.json) check the same source-seeded suites on their own and common inputs. [The runner](compare.py) records event timestamps before stripping those values in temporary copies of two logs. It retains all other fields and uses the existing planning comparison for digest and timing normalization. The [check results](checks-Codex.json) include 49 current invocations and five historical diagnostics. Inspect the latter's printed failures even when their exit code is zero. The [paging](pages-Codex.jsonl) and [paired resource](resources-Codex.json) checks use the development source as control. Elapsed time and peak allocations may vary across runs.

## Local archives

With `P2` and `CHECKOUT` set to the external archives used for the development build, run the commands below. These are offline checks.

```bash
git show 5d2577ce5:forks/fork_2/agent.py > "$T/failed.py"
git show dd58245f9:forks/fork_2/agent.py > "$T/corrected.py"
python3 -IB "$P/replay.py" "$P2" "$CHECKOUT" "$T/failed.py" "$T/corrected.py" "$T/pin.py" "$PIN" --workers 5 > "$T/replay.jsonl"
tail -n +2 "$H/replay-Codex.jsonl" | cmp - <(tail -n +2 "$T/replay.jsonl")
python3 -IB "$F/checks/v23_choice.py" "$T/pin.py" --checkout-results "$CHECKOUT"
python3 -IB "$F/checks/v23_review.py" "$T/pin.py" --checkout-results "$CHECKOUT"
python3 -IB "$F/checks/v22_spending_correction.py" "$T/pin.py" --paid-evidence "$P2"
python3 -IB "$F/checks/v22_review_correction.py" "$T/pin.py" "$P2" --checkout-results "$CHECKOUT"
python3 -IB "$H/lead_choice.py" "$T/pin.py" --checkout "$CHECKOUT" --check
python3 -IB "$H/price_v24.py" "$T/pin.py" "$CHECKOUT/AE-v22-corrected-s0"
```

Compare the 176 episode summaries and four aggregates after the source manifest. A replay stops on a changed request. Equal records can include the same early stop, prior native mismatch or changed ending. The live completion rate and service acceptance remain unknown.
