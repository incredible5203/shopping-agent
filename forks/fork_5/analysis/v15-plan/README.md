# fork_5 · Investigation of submitted v14 · 18 December 2026

[Decision and rollback](../../update-plan-agent-v15-Codex-2026-12-18.md) · [Protocol and refinements](protocol.md) · [Episode ledger](episodes.csv) · [Experimental ledger](effects.csv) · [Checks and digests](summary.json) · [Verifier](verify15.py)

This directory is an offline review. The only miner programs executed were copies of this fork and its local test variants. No deployable source was changed. A combined variant is identified by its letters, with DTBI selected. Every compressed file is UTF-8 JSON with XZ compression.

## Public observations

[feedback15.py](feedback15.py) reads [63 original public response bodies](public.json.xz) from the `https://api.oroagents.com/v1/public/` endpoint. The object keys are exact relative endpoint paths. Status, runs and generated qualifying results were captured around 19:15 UTC and all 60 episode responses around 19:17 UTC. The [index](observations.json) contains individual SHA-256 digests of the decoded bodies and the two run IDs. The verifier works from this dated snapshot. A later API response can differ.

- [Derived observations](observations.json.xz) group the runs by the same task ID. The ledger contains 60 rows. `peer_seen` and `peer_detail` give first appearance and first observed facts in this run for the item added in the other successful purchase. `None` means unseen. An empty field means there is no such successful purchase to compare.
- `lines` is the set remaining after the visible add and discard arguments. It cannot certify billing or the store's internal state. `returns` counts additions of a previously removed product. `unlinked` counts continuations for which the exact search phrase has no earlier observed matching continuation in the same execution. `repeated` counts repeated labels under the observed English question pattern. These diagnostics do not infer an undisclosed user instruction.
- The [public projection](boundaries15.py) tests equality rules on the executed searches using their actual phrases, tokens, product IDs, counts and order. The minimal synthetic observations use a placeholder next value, simulated version boundaries and an assigned schema. This projection does not recreate a hidden planner, unissued reads or the actual time pressure.

## Experiments

[core15.py](core15.py) pins v14, the receipt, the v10 paid evidence and previous instruments. [The static map](dependencies.json.xz) identifies 1,128 functions and 518 state names. Syntax-based links can include unrelated calls with the same method name and miss indirect dispatch. [trial15.py](trial15.py) generates interventions in memory and binds them to the frozen drivers. All switches preserve the original baseline when absent.

| Switch | Intervention | Decision |
|---|---|---|
| A, N | Preserve every parsed need, or only protect selected negative forms | Lose valid purchases |
| S | Limit reductions to exact positive phrases backed by a same-field value | Loses four purchase histories |
| J | Preserve more single phrases while retaining wider handling of comma clauses | Three residual reader mismatches |
| B, I | Refine the positive forms and reject contradictory quoted shelf evidence | Require both |
| F | Fill the last question with fresh labels first | Loses repeat coverage |
| C, D | Literal search identity, then retain omission equivalence for declared optional integer defaults | Select D |
| T | Stop claiming a later page from a different query is known | Select with D |
| W, M, K | Remove amount screening, or exempt declared models and compatibility codes | Unsafe W, no full-schedule improvement for M or K |

1. [Reader, questions and paging](probes15.py) contains 50 fixed parsed needs, 12 search-cache controls and a last-question tradeoff. [First results](probes.json.xz) and [boundary results](boundaries.json.xz) distinguish positive claims, withheld claims and actual payments. [contacts15.py](contacts15.py) supplies fixed inference outputs to `hear_answer` and tests a separate injected later-only seller instruction through the full miner. [The traces](contacts.json.xz) retain both the reader omission and downstream seller failure.
2. [orders15.py](orders15.py) drives the fork from a fixed brief, a real simulated shopper contact and an explicit parsed answer. It opens one listing before the reply and one after it. It then invokes `stated_basket`, `fill_empty_cart`, the selected read, `gate` and the real terminal dispatcher. The fixture specifies acceptable items, the minimum, quantity, stock, price and denial independently. [First](orders.json.xz), [refined](refined.json.xz) and [combined](joint.json.xz) trials retain every action, request digest, simulated cost and decision. The request counts cover the scripted approval path. The earlier reading and initial proposal have no inference charge in this fixture.
3. [Three interfaces](contexts.json.xz) vary an amount-bearing approval phrase, brand length or a missing cart read. During fixture development [a long brand with no read](long-brand.json.xz), [no read](no-read.json.xz) and [a raw tool read](raw-read.json.xz) produced no checkouts. They remain as controls. The main comparison uses `view_change` so the agent observes its own cart. A drop in wrong purchases can hide an avoidable refusal. [effects.csv](effects.csv) records both, including all six store schedules. Its price columns for the purchase cases are simulated microdollars.
4. [moves15.py](moves15.py) drives actual argument validation, search state, basket construction and settlement in seven new continuation cases with the simulated store transport. It compares [summary only](moves.json.xz) with [detail inspection](inspected.json.xz). The queried page is supplied by the test. No user request or product ID from ORO selects a program path.
5. [Boundary cases](boundaries15.py) include 15 owner checks, 15 pricing traps, direct search and reader decisions, and the public search projection. [Price pilot](pilot.json.xz) and [individual checks](individual.json.xz) run the 540 complete-catalogue decisions with the preserved independent shop. The schedules intentionally repeat tasks and are not independent samples of race performance.
6. Each of CT, S, DTS and DTBI has files ending in `-stress`, `-history`, `-stores`, `-controls` and `-compare`. The [original driver](../v14/exercise14.py) retains 2,612 full per-decision records, 32 historical groups, 63 live-reader and 63 stable-price stores, 29 combined cases, 12 boundary cases per arm and 27 stock and currency cases. The controls retain the original dated expectations. The verifier allows changed code digests and line numbers in otherwise identical results. [Peer checking](DTBI-compare.json.xz) uses normalized fingerprints from the v14 audit and never executes archived peer code.

## Reproduce from the private repository root

The first two commands check the distribution and the complete saved comparison. The third replays all experiments with the previous instruments, fresh scripted decisions and the archived inputs. It can take considerable time. It does not query ORO. Keep assertions enabled.

```sh
python3 -IB forks/fork_5/analysis/v14/verify.py
python3 -IB forks/fork_5/analysis/v15-plan/verify15.py
python3 -IB forks/fork_5/analysis/v15-plan/verify15.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

The v14 verifier, the recorded checks and the four private suites passed during review. All experimental groups were run during collection. The optional all-in-one replay is for independent repetition. A paid or live score for a proposed v15 remains unmeasured.
