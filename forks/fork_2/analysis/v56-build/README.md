# fork_2 v56 installation and independent checks

December 19, 2026 in Berlin · [Decision](../../update-plan-agent-v56-Codex-2026-12-19.md) · [Installation](../../build-log-agent-v56-Codex.md) · [Audit](audit-Codex.json)

The [audit](audit-Codex.py) pins 42 decision files to commit `8ce2c7d26633d84dd172ea3b304c2d88fbe0912f`. It regenerates the sources, checks the selected bytes, removes only the three approved method bodies for an independent syntax comparison and verifies the original 1,279 definitions. The [builder](builder-Codex.py) runs the existing gate twice, caching only pure features by exact file content. The [version writer](freeze-Codex.py) requires a verified implementation commit and a fresh successful comparison.

## Independent catalog test

The [new store trial](independent-Codex.py) uses the actual catalog, cart and checkout path with a prepared request and selected SKUs. The eligibility labels come from the simulated customer's requirement and current variant. A partial confirmation omits a fact without changing the product. A changed variant can replace the original requirement evidence. These store semantics are explicit assumptions. Each history has fixed selected quantities, including a three-unit line with two crates. The additional seller has a distinct identifier and conflicting evidence. Neither seller selection nor a live model's comprehension is measured here.

| [History group](independent-Codex.json) | Correct v55 | Correct v56 | Valid purchases retained | Ineligible payments v55 → v56 |
|---|---:|---:|---:|---:|
| Single listing | 78/108 | 90/108 | 36 | 30 → 18 |
| Two sellers, one requested listing | 78/108 | 90/108 | 36 | 30 → 18 |
| Two sellers and a second required line | 78/108 | 90/108 | 36 | 30 → 18 |
| Total | 234/324 | 270/324 | 108 | 90 → 54 |

Valve thread, bridge module signal and tile edge each improved by twelve histories. Eighteen fresh negatives and eighteen changes from acceptable to explicitly unsuitable stopped reaching checkout. Eighteen other histories already stopped on a customer refusal. The changed review evidence in those histories did not change the calls. All 108 revoked purchases stayed blocked. Both versions used 972 store calls and 216 customer contacts in total. The confirmed charge and item map were checked on every purchase. There were no additional calls or lost successes in any history. The 54 remaining wrong purchases split equally among a capitalized negation, a different value and a partial observation. They were product failures. The separate customer authority studies still have outstanding violations.

## Build evidence

The development comparison increased from 84 to 85 peers. The only new line in the [team report](team-Codex.txt) is fork_5 v24 with zero uncovered matches. All prior rows were identical. The initial local gate invocation pointed at a directory without the separate team report. The successful run used a verified scratch copy and the pinned team summary. We compared it with the freshly recomputed team output, including every member and the matching first and last lines used in the gate. The [current result](gates-Codex.json) passed 49 checks. It lists five historical suites with earlier failures and 156 legitimate orders in a separate recovery experiment. These orders do not cancel out 156 prohibited charges in another study.

The direct write helper used by this catalog panel calls `act` and `note_cart`. The model tool path through `carry_out` also ingests raw returned cart lines. In a separate diagnostic this erased an observed conflict when the line contained only identifier, quantity and price. The 36 improvements cannot be generalized to that path. This is a material follow-up for the frozen review.

## Reproduction

From `private/oro` at the implementation checkout, use the existing local archives in `../../local-runs` or `ARCHIVES`. The [regression runner](regression-Codex.sh) verifies the approved manifest and runs the prior controls on a fresh copy of the installed distribution. It compares all sixteen decision reports other than the two renewed builder and gate reports. The separate [gates](gates-Codex.json) and [team comparison](team-Codex.txt) are also required. The actual peer set can change on subsequent checkouts. All store and model results here are offline.

```sh
F=forks/fork_2
A=$F/analysis
C=$A/v56-build
N=$(mktemp -d)
bash "$C/regression-Codex.sh" "$N/verify"
python3 -IB "$C/independent-Codex.py" "$F/dist/agent.py" > "$N/independent.json"
cmp "$N/independent.json" "$C/independent-Codex.json"
python3 -IB "$C/team-Codex.py" "$F/dist/agent.py" "$N/public" > "$N/verify/team.txt"
python3 -IB "$A/v54-plan/gates-Codex.py" "$N/verify/arms/c.py" "$N/gates-work" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$N/gates.json"
cmp "$N/gates.json" "$C/gates-Codex.json"
python3 -IB "$C/audit-Codex.py"
```

After freeze, use `--frozen` to check the immutable version, gate metadata and build commit. The release check must stop on the existing unsafe transactions. No part of this verification submits an agent.
