# Evidence for the fork_5 v27 decision · 19 December 2026

[Decision, risks and rollback](../../update-plan-agent-v27-Codex-2026-12-19.md) · [Frozen control](../../agent_v26.json) · [Protocol](protocol.md) · [Results and input hashes](summary.json)

The study uses the released v26 entrypoint and disposable candidates. It does not submit an agent or call a paid provider. The practice world and archived competitors are never executed. The baseline v26 studies and [earlier recorded replies](../v25-plan/recorded.csv) have different purposes and populations.

## Reproduction

Run at the decision commit in the private repository under Python 3.12 with assertions enabled. These commands compare fresh results with the stored evidence. The optional recording flag is for new studies only.

```sh
Q=forks/fork_5/analysis/v27-plan
python3 -IBu "$Q/trial27.py" v26 scoped
python3 -IBu "$Q/trial27.py" OVDSP
python3 -IBu "$Q/trial27.py" OVDSPH
python3 -IBu "$Q/trial27.py" OVDSPHZY
python3 -IBu "$Q/sensitivity27.py"
python3 -IBu "$Q/ending27.py"
python3 -IBu "$Q/cart27.py"
python3 -IBu "$Q/verify27.py"
```

| Evidence | Meaning |
| --- | --- |
| [Core](core27.py), [transformations](variants27.py) and [runner](trial27.py) | Verify all three copies of v26. Remove operator spacing only at token boundaries and prove equality of parsed trees and compiled units before changing behavior. Each candidate is built in memory. The old 115 groups, four short or contractual panels, a stockout panel, order and path checks make up 122 groups per full candidate. The pricing challenge and stopping controls run independently. |
| [Short stores](cases27.py) | Each condition crosses two product families, two ownership orders and one or two lines. A mixed catalogue can have a single requested category. The persistent script proposes a search while the visible set is empty. The menu script checks the actual declared list and can propose the refusal tool. Text and schema can disagree. A blocked proposal is counted before any store action. |
| [Stockout](swap27.py) and [effective quotes](quotes27.py) | Two families and reversed model candidate order. The store reports the first chosen product as unavailable after insertion. A scripted reviewer supplies fits. A driver reads the first recommendation from the actual stockout message, removes the failed line, requests the suggested alternative if one exists, and attempts to finish. Rejection, failed removal and approval are distinct. The independent catalogue specifies the eligibility, visible terms and effective amount. An implicit default and an explicit currency requirement differ. |
| [Price sensitivity](sensitivity27.py), [prices](quotes.json) and [full actions](quotes) | Extra price fields and omitted currency challenge the first candidate. The same apparent sticker prices can imply different effective prices. The recorded values are the independent price fixtures, simulated model requests, recommendations, cart quotes and terminal outcome. |
| [Stopping experiment](ending27.py) and [raw trials](ending) | Compare a stop after a known search restriction with a blanket stop after two classes of veto. Cross stopping with deferring the first edit. Count delayed recoveries, cart changes, terminal outcomes and request use separately. [Write traces](cart.json) from [the instrumented experiment](cart27.py) must agree with the uninstrumented actions and replies in all 72 runs. |
| [All paired outcomes](coverage.csv), [six focused panels](decisions.csv) and [individual alternatives](arms.csv) | A changed request is one-based, with zero meaning no divergence. Responses are recomputed from each script's visible state. The same condition can recur in several panels or variants. The exact repetition key includes inputs, inventory, goal, observations, actions and model requests for both arms. Distinct hashes do not imply statistically independent samples. |
| [Method table](methods.csv) and [static graph](dependencies.json.xz) | Frozen line spans, callers, callees, reads, writes and mutations. Compare with [16 entrypoint traces](data/OVDSPHZY/paths27.json.xz). The tracing driver also runs uninstrumented and checks the same result. [Repeated modules](data/OVDSPHZY/order27.json.xz) use grouped, reversed, interleaved and uneven orders with 73 launches per arm. |
| [Answer ledger](answers.csv), [discovery](discovery.csv), [verifier](verify27.py) | Independent units. The verifier retains prior predicates on historical discrepancies, checks per-case losses and closed cohorts, verifies actual quantities, order contacts and edits, then measures new gains, errors and missed opportunities. The candidate sources are pinned by digest. |

## Interpretation

`correct` means an independently compliant purchase. `held` means justified nonpayment under the specified reference. `wrong` means a completed purchase that violates a required condition or the catalogue target. `miss` includes a safe refusal when evidence was incomplete. A fee, an edit and an accepted order are distinct effects. An incomplete result can still accidentally yield the target SKU. The uncertain panel scores the actual basket against the complete catalogue and separately records the observed gap. It never assumes that reading a page proves all cheaper options were exhausted.

The new observations are stress cases with simulated time, fixed request charges and controlled agent replies. They establish local decision behavior and resource trade-offs. They cannot establish production latency, availability, model accuracy, qualification, current race mix or score. Review group boundaries before comparing counts.
