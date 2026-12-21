# fork_2 v94 build evidence

21 December 2026 in Berlin · [Decision](../../update-plan-agent-v94-Codex-2026-12-21.md) · [Build record](../../build-log-agent-v94-Codex.md) · [Previous review](../v94-dependencies/review-Codex.md)

## Construction and independent checks

[Reconstruction](implement-Codex.py) pins the decision at `658d16440ed1269f4c34561ae140e49cf8d1fe38`, verifies all 65 decision inputs and both working files at that commit, checks the v93 manifest and assembles the reply handler directly. Expanding both shared library names, restoring the original admission check and removing the continuation must recover the v93 bytes. The [trial generator](../v94-dependencies/trials-Codex.py) must reproduce the result exactly. The new source is 899,872 bytes with SHA-256 `a4d6f9f76ed1ce111e801fd548cf30d5f03f83bec8e4e0fbf44269afbd4e57cc`.

[Execution checks](execution-Codex.py) cover 114 nursery paths. The trace must hit every line of the new decision and the failed delivery continuation, reproduce the unobserved visits exactly, withhold on live waits, and still allow a new grant. [Branch probes](edges-Codex.py) exercise the 13 Loom keys missing from the original 704-visit sample. Their [observed values](edges-Codex.json) match v93. These are isolated branches with supplied state or controlled helper returns. They do not establish end-to-end coverage of all combinations.

## Independent nursery

The [shop and buyer contracts](nursery-Codex.py) supply new products, names, tool descriptions and a receipt using reversed rows, `qty`, `unit_price` and `delivery_fee`. A shared offline transport and scripted planning harness isolate behavior after interpretation. The physical seller owns the cart, notional cents paid and receipt. After a successful or uncertain edit the seller confirms the actual lines before further buyer replies. Supplied movement proposals test the dispatch guard. No real inference, network sale or live score is represented.

| Program | Correct / 1,824 | Fully correct sales | Prohibited payments | Forbidden edit visits | Physical steps |
|---|---:|---:|---:|---:|---:|
| v93 | 848 | 560 | 944 | 48 | 10,884 |
| Earlier proposal | 1,280 | 560 | 512 | 0 | 10,812 |
| v94 | 1,600 | 560 | 192 | 0 | 10,812 |

[Scored evidence](nursery-Codex.json) and [complete records](nursery-Codex.json.xz) include an empty single item, a partial mixed cart, an incomplete controller and hose kit and an already complete kit. Both absolute and movement writes, split and shared endings, direct and automatic completion, sparse and full details, uncertainty, fee increases, missing totals, duplicate rows, failed and third-party messages, cancellation, waiver, literal text and restart are covered. Sparse detail, route and mode jointly determine the pending and tight conditions. They are not independent samples of each factor.

No previously correct row was lost at either transition. The remaining 192 prohibited payments are split evenly across paid delivery subject to a free-delivery requirement, requests for the total first and an alternate explicit wait. An external substitution or decrease leaves the agent's previous ledger visible on 32 additional rows. Each of those rows correctly ends without paying or writing. The full scorer includes tracking consistency, which explains the difference between physical errors and whole-visit failures.

## Scheduled approval

The [additional experiment](scheduled-Codex.py) followed a difference in the branch probes. Each of 2,304 visits prepares the cart, reads the real total, then asks a scheduled approval question. The schedule, wording variant, explicit preparation, amount difference, answer, shop interface and product shape are recorded in [the results](scheduled-Codex.json). Both programs achieve 2,240 correct outcomes, including 512 valid charges. Each makes 64 prohibited payments. All involve an explicit preparation sentence, the verb `pay`, an approval and a total one cent above the cap. The paired `check out` cases preserve the cap. These rows remain a shared defect. The customer did not withdraw the cap.

## Reconciliation

* The [original order comparison](../v94-dependencies/orders-Codex.json), [post-edit replies](../v94-dependencies/between-Codex.json), [conditional controls](../v94-dependencies/conditions-Codex.json), [readback](../v94-dependencies/read-Codex.json), [external changes](../v94-dependencies/shift-Codex.json), [mixed schedules](../v94-dependencies/mix-Codex.json), [component observations](../v94-dependencies/components-Codex.json) and [checked locals](../v94-dependencies/locals-Codex.json) were regenerated. The counts, failures, budgets, confounders and live-data limits in the [coverage tables](../v94-dependencies/README.md) apply.
* [Execution evidence](trace-Codex.json) retained all 704 inputs per program, initial keys, transitions and original results in both orders. The recorded read counters differed by 482, 656 and 755 respectively on three accesses per warm lookup in `owner_of`. [Two](lookup-1.json) [fresh runs](lookup-2.json) attribute the difference to cached category ownership tests in [adopt_labels](../../agent_v94.py#L7696). Iteration of a set can find the first matching owner at a different position. [Reconciliation](ordering-Codex.py) rejects any other change of site, any cold-path change or any unequal delta between the three counters. The [raw counts](trace-Codex.json.xz) remain available.
* [History comparison](history-Codex.py) restores only the approved import spellings and verifies each moved trace line by source content. The [validation](validation-Codex.json) covers the common [builder](development-Codex.json), independent [team report](team-Codex.txt), 13 historical outputs, recorded model requests and all 71 broad comparisons. The 49 current local checks and five inherited incomplete groups are separate. A historical check still exits with 38/42. The label of a local freeze conveys no release decision.

## Reproduce

Run from `private/oro` with isolated CPython 3.12.15. Use the same checkout, peer inventory, loopback and local recordings for the full scratch replay. The live validation scheduled independent jobs concurrently. The final command is the ordered reproduction in a disposable checkout. A verified retained v93 control directory can be supplied as `GUARD93_CONTROL`.

```sh
H=forks/fork_2/analysis/v94-build
python3 -IB "$H/implement-Codex.py"
python3 -IB "$H/verify-Codex.py" --frozen
python3 -IB "$H/execution-Codex.py" forks/fork_2/agent_v94.py
python3 -IB "$H/edges-Codex.py" forks/fork_2/agent_v94.py "$H/edges-Codex.json"
bash "$H/replay-Codex.sh"
```
