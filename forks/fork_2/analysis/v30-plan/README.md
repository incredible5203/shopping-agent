# Offline evidence for the fork_2 v30 plan

December 17, 2026 · [Decision and analysis](../../update-plan-agent-v30-Codex-2026-12-17.md) · [Frozen control](../../agent_v29.py) · [Results of the assertions](audit-Codex.json)

The [pretrial protocol](protocol-Codex.md) separates original observations, interventions on the original code, scripted store outcomes and open questions. None of these programs sends an inference request to a provider. The JSON files contain derived measurements and local fixture cases. Raw private run directories are external inputs. Counts from different panels overlap.

| Question | Method and evidence |
|---|---|
| Where did each attempt stop? | [74 histories](history-Codex.json) give the caller, return line, cart revision, remaining actions, holds and actual outcomes. [Fallback candidates and review](pools-Codex.json) give each listing's first failing test aggregated by item, and verdicts actually reached at checkout. Align by cell and full task ID. A missing review row means this boundary was not reached. |
| Was authority lost before dispatch? | [Authority](authority-results-Codex.md) includes all eight source combinations, unsafe controls, simulated inference charges, prior successes, later grants, waivers and strict limits. [Joint protocol](joint-protocol-Codex.md), [choice plus authority](joint-Codex.json) and [property interventions](property-Codex.json) isolate further failures. |
| Why do blocked edits recur? | [Choice](choice-results-Codex.md) covers the evidence chain, counterfactual property labels, timing relaxations and the two local computation changes. |
| Why did the baskets lose credit? | [Basket](basket-results-Codex.md) separates missing assignments, display and read effects, with direct counterexamples. |
| Does changing the last retry or refresh help? | [Protocol](recovery-protocol-Codex.md) and [12 interventions](recovery-Codex.json). In a row name the first part selects v29 or AC, the second is the cutoff and the last bit enables cart-first inspection. [Earlier reserve tests](reserve-Codex.json) include unsafe controls. |
| What did the combined candidate change? | [Source hashes](sources-Codex.json), [current replay](grid-Codex.json), [older replay](past-Codex.json), [historical matrix](matrix-Codex.json), [edits](compare-Codex.json), [endpoints](endpoints-Codex.json), [retention](retention-Codex.json), [paired baskets](paired-Codex.json), [regression gates](gates-Codex.json) and [isolated builder](build-check-Codex.json). |

The letters are A for operation authority, C for choice preparation and B for the rejected comparison display. The source generator checks the original Git objects and both application orders. Generated source files stay outside Git. Case IDs in row dictionaries point to full observations under `legend`. The audit checks the underlying observations and rebuilds all eight inputs. Its hashes cover canonicalized JSON, including negative results. Identical results can include inherited failures.

## Fast verification without raw paid archives

Run in `private/oro` with CPython 3.12, Git history and assertions enabled. Use `--current` only while the working source and distribution are expected to equal v29. The default still verifies the frozen source against the original build and freeze commits.

```bash
set -euo pipefail
Y=forks/fork_2/analysis/v30-plan
python3 -IB "$Y/audit-Codex.py" --current | cmp - "$Y/audit-Codex.json"
```

## Reconstruct the supporting measurements

Run the following in a fresh shell from the same directory on the planning checkout. The paid archives are local prerequisites. For the specialist panels also use the exact commands in [authority](authority-results-Codex.md#reproduction), [choice](choice-results-Codex.md#reproduction) and [basket](basket-results-Codex.md#reproduction). The choice and basket controls check the working source. Team and similarity scans depend on the comparison corpus at run time.

```bash
set -euo pipefail
A=forks/fork_2/analysis
Y=$A/v30-plan
T=$(mktemp -d)
paid() { printf '%s' "../../local-runs/fork2-v$1-2026-12-17/paid"; }
N=$(paid 29)
M=$T/sources.json
R=$T/arms
all=base,a,c,b,ac,ab,cb,acb
python3 -IB "$Y/sources-Codex.py" "$R" > "$M"
cmp "$M" "$Y/sources-Codex.json"
for n in history pools
do
    python3 -IB "$Y/$n-Codex.py" "$N" | cmp - "$Y/$n-Codex.json"
done
for n in joint property retention
do
    python3 -IB "$Y/$n-Codex.py" "$R" "$M" | cmp - "$Y/$n-Codex.json"
done
python3 -IB "$Y/recovery-Codex.py" "$R" "$M" base,ac | cmp - "$Y/recovery-Codex.json"
python3 -IB "$Y/matrix-Codex.py" "$R" "$(paid 26)" "$M" | cmp - "$Y/matrix-Codex.json"
python3 -IB "$A/v29-review/compare-Codex.py" "$R" "$M" | cmp - "$Y/compare-Codex.json"
python3 -IB "$A/v29-plan/endpoints-Codex.py" "$R" "$M" "$all" | cmp - "$Y/endpoints-Codex.json"
python3 -IB "$A/v29-plan/reserve-check-Codex.py" "$R" "$M" "$all" | cmp - "$Y/reserve-Codex.json"
python3 -IB "$Y/replay-Codex.py" "$R" "$M" a,c,b,ac,ab,cb,acb 4 "$N" | cmp - "$Y/grid-Codex.json"
python3 -IB "$Y/replay-Codex.py" "$R" "$M" ac 3 "$(paid 27)" "$(paid 26)" "$(paid 25)" "$(paid 24)" | cmp - "$Y/past-Codex.json"
python3 -IB "$Y/paired-Codex.py" "$R/ac.py" "$T/paired" "$(paid 25)" "$M" | cmp - "$Y/paired-Codex.json"
python3 -IB "$A/v28-plan/gates-Codex.py" "$R/ac.py" "$T/gates" "$(paid 24)" | cmp - "$Y/gates-Codex.json"
python3 -IB "$Y/build-check-Codex.py" "$R/ac.py" | cmp - "$Y/build-check-Codex.json"
```

## Reproduction boundaries

- The older matrix reserves the literal name `base` for v28 and initially rejected a relabeled v29. The wrapper supplies the real v28 reference, reproduces the prior v29 comparison and then measures each arm against v29. The v29 review runner selects two groups by name. The explicit retention runner covers both on v29 and AC. Its initial equality check detected the two intended 1,100-cent corrections. The final assertion requires exactly those two differences and retains all original correctness labels.
- An early history probe assumed every task entered a purchase helper. The six-product event path with no matched owner had no purchase or fallback basket decision. The profiler checks the independent transcript and helper counts, allowing an empty decision list. Two v25 and six v24 inputs stop at the same prefix as the v29 control. Only fully reproduced trajectories supply outcomes.
- The builder wrapper redirects just the source and artifact paths into scratch space. It runs the existing fork_2 builder without a freeze and normalizes its temporary output path in the report. Originality, artifact and safety checks must run again on any installed build.
