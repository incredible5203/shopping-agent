# Evidence for the fork_5 v29 decision · 19 December 2026

[Decision and rollback rules](../../update-plan-agent-v29-Codex-2026-12-19.md) · [Frozen control](../../agent_v28.json) · [Protocol](protocol.md) · [Results and hashes](summary.json)

The study compares the frozen agent against disposable source variants. The full agent is called through its public entrypoint for the five additional panels. The catalogue, allowed charges, required approvals, correct ordered quantities and assignment truth are held by the local drivers. A synthetic reviewer can make realistic mistakes on purpose. The tests can isolate consequences of those mistakes. They do not measure their probability.

## Reproduction

From the private repository at the decision commit, use Python 3.12 with assertions enabled. These commands check the existing evidence without writing replacement expectations.

```sh
Q=forks/fork_5/analysis/v29-plan
python3 -IBu "$Q/trial29.py" v28 scoped
python3 -IBu "$Q/trial29.py" ABUQFGRS
python3 -IBu "$Q/evidence29.py"
python3 -IBu "$Q/twins29.py"
python3 -IBu "$Q/limits29.py"
python3 -IBu "$Q/verify29.py"
```

| Evidence | How to read it |
| --- | --- |
| [Layout](core29.py) · [Operations](variants29.py) · [Test schedule](trial29.py) | Compare parsed trees and compiled units before changing behavior. Each full arm checks the inherited groups, new panels and reuse schedule. The candidate also records execution paths for every changed function. |
| [Initial search and interruptions](stores29.py) | Two new product pairs, two assignments and one or two lines per condition. Short openings, ordinary continuations and interrupted openings have distinct denominators. The oracle compares real purchases with the whole inventory. A separate flag identifies purchases made without a complete set of observations. An eligible product appearing on the first page by coincidence can produce a correct order with incomplete evidence. |
| [Page billing](billing29.py) | Manual requests for a continuation, including an independently debited cost and contradictory or neutral wording around a recognized quote. A denied request has no debit. Unauthorized charges are classified before checking the order. |
| [Budget conflicts](units29.py) | Change the shopper wording, interpreted budget, currency, scope and offer evidence separately. Reproduce the actual stockout edit and removal, reverse the shortlist and check the final cart and order. The expected hold in a cap conflict requires no purchase. |
| [All paired cases](coverage.csv) · [New cases](decisions.csv) · [v28 cases](previous.csv) · [v27 cases](earlier.csv) · [Alternatives](arms.csv) | The first changed model request is one-based. Zero means identical requests. Future replies are generated on the arm's own state. The paired evidence key includes both request histories and store observations. Identical pairs count once in the sensitivity calculation. Cases still share underlying stores. |
| [Static dependency graph](dependencies.json.xz) · [Methods](methods.csv) · [Entrypoint paths](data/ABUQFGRS/paths29.json.xz) · [Reuse](data/ABUQFGRS/order29.json.xz) | Separate possible calls and state references from observed calls. Compare 16 isolated episodes with 73 reused-module episodes in four orders. |
| [Instrumentation](evidence29.py) · [Paired traces](evidence.json.xz) | Each of 25 episodes per arm must match the uninstrumented result. The before and after snapshots show step, reserve, remaining actions, approval use, cart touch, gaps, currency, paid page and dispatch veto. A submitted proposal, an accepted candidate and a dispatched tool are distinct. |
| [Hidden price twins](twins29.py) · [Outcomes](twins.json.xz) | 32 paired worlds per arm differ only beyond the visible page. Check for identical observation, request and payment histories until an actual continuing page distinguishes the two worlds. |
| [Approval boundary](limits29.py) · [Outcomes](limits.json.xz) | Separate follow-up on 48 approval cases per arm after observing eight inherited pricing errors. Cross acceptance, refusal and changed instruction with blank pages, new quotes, changed counts and both positions of the best price. |
| [Answers](answers.csv) · [Item discovery](discovery.csv) · [Checks](verify29.py) | Track grounded properties, eligible and retained products, approval, terminal state, actions, resource limits and pending purchases. Reject the first unexplained regression. |

A correct order, justified hold, wrong order, unauthorized debit and missed opportunity are separate outcomes. Refusing under inadequate evidence can be safe while still losing a possible purchase. Constant clocks and simulated charges cannot determine live latency, provider availability or main-event scores.
