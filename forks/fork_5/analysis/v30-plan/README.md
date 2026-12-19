# Evidence for the fork_5 v30 decision · 19 December 2026

[Decision](../../update-plan-agent-v30-Codex-2026-12-19.md) · [Frozen control](../../agent_v29.json) · [Study design](protocol.md) · [Results and hashes](summary.json)

The study changes one part of the frozen release at a time, then combines compatible operations. All additional store cases start at the public entrypoint. A separate driver owns the catalogue, legal action, private answer, charge and order oracle. The scripted model follows its current observations, which can differ between arms. These comparisons measure consequences of particular outputs. They cannot establish how common the outputs are in a live race.

## Reproduction

From the private repository at the decision commit, use Python 3.12 with assertions enabled. These commands compare with recorded results. They do not update any expectations.

```sh
Q=forks/fork_5/analysis/v30-plan
python3 -IBu "$Q/trial30.py" v29 scoped
python3 -IBu "$Q/trial30.py" ABRNUFGZS ABRNUFGZSH
python3 -IBu "$Q/stress30.py"
python3 -IBu "$Q/evidence30.py"
python3 -IBu "$Q/verify30.py"
```

| Evidence | Contents |
| --- | --- |
| [Layout](core30.py) · [Operations](variants30.py) · [Schedule](trial30.py) | Check bytes, parsed tree and compiled behavior, then run isolated trials and combinations. Each full arm checks the inherited groups, new panels and reuse schedule. |
| [Store drivers](stores30.py) | Vary minimum remaining actions, approval, shopper reply, cursor availability, unknown and conflicting charges, delayed paid reads and a lost offer under a disputed budget. The driver tracks both the best purchasable order and the actual observations before the first write. |
| [All paired cases](coverage.csv) · [New cases](decisions.csv) · [v29 cases](previous.csv) · [v28 cases](earlier.csv) · [Alternatives](arms.csv) | The first changed model request is one-based. Zero means identical requests. The paired key includes both request histories and store observations. Count identical evidence once in the sensitivity calculation. Cases still share underlying stores. |
| [Static dependency graph](dependencies.json.xz) · [Methods](methods.csv) · [Entrypoint paths](data/ABRNUFGZSH/paths30.json.xz) · [Reuse](data/ABRNUFGZSH/order30.json.xz) | Separate possible calls and state references from observed calls. Compare 16 isolated episodes with 73 reused-module episodes in four orders. |
| [Instrumentation](evidence30.py) · [Paired traces](evidence.json.xz) | Each of 25 episodes per arm must match the uninstrumented result. The before and after snapshots show step, reserve, remaining actions, approval use, cart touch, gaps, currency, paid page and dispatch veto. |
| [Separate scope tests](stress30.py) · [Raw records](stress.json.xz) | 48 optional-service cases, 80 interrupted approvals and the 48 existing approval limits isolate a real loss on a broader variant. The original delay fixture took the automatic reading path. The corrected delay panel uses an increasing first sample and verifies the manual origin, one debit and the request delay. |
| [Buyer answers](answers.csv) · [Discovery](discovery.csv) · [Verification](verify30.py) | Check eligibility and attribution, proposal and contact, actual debit, order and terminal state. Include the older mixed, linked, stockout, deadline and settlement controls. |

A correct order, justified hold, wrong order, unauthorized debit and missed opportunity are separate outcomes. Refusing under inadequate evidence can be safe while still losing a possible purchase. Constant clocks and simulated charges cannot determine live latency, provider availability or main-event scores.
