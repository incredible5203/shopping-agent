# Cross-review decisions and evidence boundaries

This assessment joins Kevin R16, Anthony R16 and Wesley R14 on delivery
`497a90f0`, their three submitted-zero reviews, and the team's earlier
`3ef20eb4` investigation. Exact inputs are bound in
[review-inputs.json](review-inputs.json). Submitted primary bytes at `4520891`
and the latest six reviewed candidates are separate controls.

The decisions below qualify conclusions and proposed remedies independently
from accepting a reproduced code defect. Agreement between reviewers does
not recover an unavailable live model response.

| ID | Claim or proposal | Decision | Reason and retained action |
|---|---|---|---|
| C01 | The three submitted primaries never completed a scoring terminal outcome. | Confirmed | All 180 released observations have reward zero and `did_not_finish`; no cart addition, purchase or decline is visible. This is 30 tasks, two validators, three primaries, not 180 distinct tasks. The team's aggregate remains valid. |
| C02 | All 58 zero-step episodes per SINGLE/MULTI were two rejected initial compiles; the four search-only episodes' exact internal causes are now known. | Qualified; exact live cause unresolved | Scripted responses reproduce these shapes, but aggregate calls cannot be allocated to each episode. Other reachable setup, response-acceptance, unresolved-duty and no-progress exits exist. Replaying a chosen list-level binding proves sufficiency, not that the live model emitted it. Keep compiler, capability and observation repairs as confirmed mechanisms; retain individual live attribution as unresolved. |
| C03 | Runtime-limit and conditional-decline sentences have no legal representation at all. | Qualified | S0 already reserves `steps`; M1 already offers `max_steps` and `decline_scope`. Anthony's before-decline sourced procedure control compiles, and careful contracts pass. The real defect is inconsistent/incomplete sanctioned representation and repair instructions, especially M0 step ownership and distinction between notification and no-fit proof. Add explicit representations; do not delete the clauses or call them harmless context wholesale. |
| C04 | All 30 ordinary budget sentences fail the actual initial money gate. | Rejected as a universal claim | A standalone helper can return unknown for 30/30 while the reachable compile budget check accepts 28/30 under correctly bound message-limit evidence. SINGLE directly handles the 30 original sentences; MULTI has two real source-debt cases. Missing message ownership can also make `Total of 3 messages` contaminate monetary scope. Repair these actual routes, not an irrelevant helper alone. |
| C05 | Bare prices caused every live zero. | Qualified; actual description-dependent attribution unresolved | Released rows lack currency, but original tool descriptions were not released. An actual declaration may bind their literal unit. Missing-unit refusal is appropriate when no authority exists. Preserve it; add declared-default propagation across listing/cart/payable observations and diagnostics. Do not copy the shopper's budget unit onto unknown store prices. |
| C06 | Raise score by buying the cheapest sampled product or declining after bounded top-k search. | Rejected as an unconditional remedy | Search continuation and observation adaptation need repair. Exhausting returned top-k pages does not prove complete inventory, global cheapest or global no-fit. Preserve the request's actual objective and all hard conditions. Bounded/local scope requires actual source authorization or a declared interface guarantee. Correctly say what remains unknown rather than inventing a scoring terminal result. |
| C07 | Scripted costs of $2.7–5.0, or live average cost multiplied by scripted calls, are measured lower bounds for every future run. | Rejected as a measured-dollar conclusion; cost pressure confirmed | Request sizes and synthetic dispatch counts are real measurements, but tokens, cache behavior, route mix and marginal provider prices are not recovered from them. Report estimates with assumptions and sensitivity. Key exhaustion is observed; its exact provider cap/funding error is absent. The public $2 qualifying cap is a contract, not proof of the particular rejected response. |
| C08 | Every zero-step MIXED episode was still awaiting its first planner response and could not have hit a local gate. | Unresolved | The run-wide stop can interrupt initial work, but task-level timing/model/guard logs are absent. Different outcomes between validators do not rule out model-dependent local gates. Treat all 60 budget-exhausted endings as observed; do not assign an unobserved interruption stage to each. |
| C09 | X0 indifference handling is either 0/7 or 5/7, so one reviewer must be wrong. | Qualified; both adapter results may be valid | The typed-record and legacy/narrow-label adapters deliver different semantic inputs. New isolated typed controls reproduce Wesley's 5/7 genuine live forms; other controls reproduce additional stops. These are finite decoder/label-contract results, not measured live recall. Keep correct-source positive controls, omitted/false labels and mixed real conditions in one matrix. |
| C10 | No earlier test covered pagination, unusual observation shapes or nonstandard tools. | Rejected as a blanket statement; combined coverage gap confirmed | `test_independent_family_contracts.py:1245` already checks complete/missing/repeated cursor, total and scope variants. `test_agent.py:371` checks released and renamed observations in the historical engine. These do not establish end-to-end handling of the actual combined goal/schema/flat-record/bare-price/opaque-cursor shape or real model output. Add that missing integration gate without erasing existing tests. |
| C11 | Guessed trolley/add/order/decline descriptions prove the exact live terminal tools failed. | Qualified | These tools were never used in the released traces; their actual schemas/descriptions are unknown. The synthetic lexical/cardinality failures are genuine supported-contract defects with matched controls, but remain conditional as an explanation of the submitted run. Derive roles/effects/cardinality from actual source and schema, not a cart-word exception list. |
| C12 | Log an excerpt of every rejected contract, or use a shared file to enforce one run budget. | Rejected for submitted agent code | Current official rules prohibit agent file writes and deliberate recovery of hidden race inputs through feedback. Emit bounded stage/reason enums, counts, timing and permitted usage metadata; keep raw source repair context inside the current inference operation. A public/practice capture belongs in an explicitly authorized external harness. No shared writable ledger or reading evaluator files. |
| C13 | Choose X1, M0 or S0 permanently from reviewer preferences. | Rejected as automatic promotion | Preferences are corpus-dependent and disputed, particularly X0 dialogue coverage versus X1 compact transaction behavior. Both MIXED candidates have confirmed unsafe-order witnesses. Repair and test all six designated niches; no alternative has measured live performance from the three primary submissions. Deployment and baseline promotion are separate operator decisions. |
| C14 | Two different generated byte sets use the same v19 identity. | Confirmed | `4520891` and `497a90f0` primary hashes differ. Keep their history unchanged and always identify a result by UUID/hash/build. Use fresh candidate revisions for the next accepted byte set and advance again if accepted source bytes subsequently change. |
| C15 | Literal source-unit ownership can be trusted merely because the model compiled a unit. | Rejected; new SINGLE defect confirmed | Fresh isolated SINGLE controls change only the model's compiled unit: an actual US-cents source budget is relabelled USD and a USD order is accepted without conversion. Correct-source-unit twins stop. MULTI controls reject the analogous false unit, and MIXED has source-unit guards; do not extrapolate unsafe behavior to all six without a witness. Add the exact source amount/operator/unit tuple as a mandatory invariant and retain cross-family negative controls. |

## Operational constraints verified for the proposed plan

The current [agent interface](https://oroagents.com/docs/miners/agent-interface)
supplies one episode's query, opening, tools, step limit and opaque binding.
It does not promise a run roster, remaining run dollars, coordinator or
shared writable budget service. Every call retains the complete opaque binding;
its values do not become strategy-selection features.

The [code requirements](https://oroagents.com/docs/miners/code-requirements)
disallow agent file creation/modification and deliberate hidden-input recovery
from output. Therefore a global in-agent file ledger is not an available
budget implementation. Diagnostics must not dump private query text, tool
descriptions, compiled clauses, model answers, source quotes or credentials.
Protocol field names and generic rejection enums can provide useful local
stage visibility without exporting the current hidden task.

The [provider contract](https://oroagents.com/docs/miners/inference-providers)
documents a shared per-run cap, currently $2 qualifying/$5 race, with in-flight
overrun possible. The three source agents did not receive a verified remaining
run allocation. Resource tests can model a declared cap and actual concurrent
roster externally; miners must not invent a guaranteed equal allocation, infer
phase from private identifiers, replace the run key or retry confirmed global
key exhaustion through another model. Preserve shape-scoped failures and
temporary in-flight reservations separately from actual exhausted funding.

The [scoring contract](https://oroagents.com/docs/miners/scoring) grades correct
orders/declines, procedure compliance and the requested optimum. Finishing an
episode is necessary but does not authorize an incorrect terminal outcome.
The observed 0.55 entry threshold is not a permission to alter shopper scope.

No live practice, paid inference, wallet action, submission, pin, provider
configuration change or miner implementation is performed by this planning
assessment. The user finalizes the plan; Anthony implements/builds/validates it.
