# fork_5 v11 · Implementation and verification · 18 December 2026

[Plan](../../update-plan-agent-v11-Codex-2026-12-18.md) · [Frozen control](../../agent_v10.py) · [Working source](../../agent.py) · [Distribution](../../dist/agent.py) · [Builder](build11.py) · [Verifier](verify.py)

The reference is v10 at `d20db094296cec16b0109424dd8697887fd7b742`. The plan and its observations are pinned to `100e7b151c69b9952b239cf9c69c9d6ba51e7794`. The v11 source and distribution are identical at 858,816 UTF-8 bytes with SHA-256 `3dbcb459399a711f731e736d8b5aca4a39d209f490002487d5a825bd45fa627a`. Growth is 5,918 bytes. Another 41,183 bytes would fit under the exclusive 900,000-byte limit.

## Execution

The paid v10 analysis found a mismatch between the outgoing permission request and the evidence required by the receipt checker. The model's original duty label and actual internal stop remain unknown. This build changes three methods.

1. [CartGate.approval_context](../../agent.py#L11405) supplies the common check for a direct approval duty. It requires a matching shopper instruction, a single one-message obligation, an eligible current basket, a permitted contact, no conflicting state and time for the contact, live checks and ending. It rejects unidentified extra clauses and unattached field questions. Quoted labels must belong to a requested shelf and their values must be supported. The check never creates a duty, a product preference or a receipt.
2. [CartGate.gate_prompt](../../agent.py#L11547) adds guidance to the existing order-stage request when that check passes. The proposer still has to choose to ask. Guidance ceases after the first gate message. A refusal, an ordinary interview or an extra disclosure does not acquire the new instruction.
3. [CartGate.simple_permission](../../agent.py#L11479) checks the same context before simplifying a new direct-label proposal. The request must be a complete approval question with a bounded amount and the verified unit and total. The existing dispatch path sends the shorter question. Only its actual reply can cover the obligation. The pre-existing generic duty path, receipt grammar, proof of completion and payment controls remain intact.

The trial repeated the eligibility logic across the two callers. The implementation uses one method and checks resources before parsing a proposed price. It also checks that the current view and tracked cart agree. The additional tests exposed seven cases where the trial simplified despite contradictory or unresolved language. These include two short purchase prohibitions, an unattached property question, an unrelated quoted phrase, an extra-item instruction, a seller constraint and a conditional instruction. The build leaves all seven on the prior path. Disabling simplification can still leave an original message on the wire. This is not a general contact-policy repair.

## Verification evidence

[Exercise runner](exercise11.py) · [Test drivers and interpretation](../v11-plan/README.md) · [Expected histories](../v11-plan/summary.json) · [Additional controls](extra11.py) · [Execution traces](independent.json)

The runner loads the requested file by exact SHA-256. It generates each scripted reply for the current model request and compares the complete history with the selected trial. Earlier tests keep their original expectations, with metadata derived from the new source hash. The seller-specific negative control is assessed independently of the shop's built-in grader.

| Check | Result and limit |
|---|---|
| [80 alternate stores](checkout.json) | Eleven completed payments, including the two earlier wins and nine recoveries. Sixty-seven refusals, one single unresolved payment attempt and one deliberately expired deadline. All input, action, contact, observation, request and spend records match the selected trial. The earlier reserve check skips exactly one local price-validation call in each of `two-left`, `two-sold` and `late`. The runner asserts and records all three differences. |
| [Prompt and revision controls](contrasts.json) | 42 prompt histories, ten evidence revisions and two advice probes reproduce. Changed quantity, active price, budget, obligation or revision cannot authorize a purchase from the old grant. Pending payment still blocks dispatch. |
| [Decision panel](literal.json) | The twelve schedules contain 2,786 histories, including all 540 assignments in the literal-duty run. The script supplies product choices. It produces 450 correct orders and 90 necessary refusals on that schedule. [Following guidance](guided.json) succeeds in 180 controlled cases. [Ignoring it](ignore-guide.json) leaves all 180 verbose proposals unresolved. [Unrelated questions](misleading.json) cannot substitute for approval. [Generic-label histories](standard.json) retain the original behavior. |
| [Observed questions](observations.json) | The 137 original v10 strings are evaluated as fixed predicates on a reconstructed literal-duty brief. Each row gives the guidance predicate, rewrite predicate, optional price check and mandatory price check. Counts are 137, 5, 47 and 42. The original messages are never submitted as new model responses. |
| [Independent tests](independent.json) | 25 additional cases run on v10, the selected disposable trial and v11. Three new clear GBP or EUR cases complete, with one live check each. All other cases hold, including a reduced budget, cancellation, wrong amount and wrong currency. All three sources use 200 simulated requests and 200,000 scripted microdollars each. The new build takes 76 environment steps against 73 for v10. Method traces show both acceptance and rejection of the new path. |
| Historical suites | All eleven reproduce. These include [8,091 earlier records](restored.json), [2,612 decision records](panel.json), [chains](chains.json), [prior stores](stores.json), [105 reader](read.json), [57 stock](stock.json), [216 property](terms.json) and [69 boundary](edges.json) histories, along with [earlier](earlier.json), [extra](extras.json) and [v10 additions](additional.json). Counts overlap. |

The [shared builder](gates.json) compared 91 peers using [pinned input digests](gate-inputs.json). The [reachable-code audit](audit.json) covers 487 paths and 464 distinct source hashes. All 1,125 functions are reachable. There are no new normalized function or long paragraph matches beyond public inheritance. Against MAGIC v3, structural Jaccard is 0.834245, candidate containment 0.866568, parent containment 0.957202 and prompt Jaccard 0.968592. There are 1,002 identical normalized functions.

The [provider list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) was [captured during the build](allowlist.json). The three configured models are present among 63 entries. The fixed spending ceiling remains 48,855 microdollars per task. The four repository suites below passed 144 tests.

## Release limits and reproduction

Release stays on hold. The scripts determine how often a model obeys guidance. An extra prompt can change the actual model response, latency and cost. The bounded English request filter intentionally leaves other wording on the prior path. Earlier generic-label weaknesses, cart recovery, unsupported properties, price coverage, unverified reader aliases and unresolved payment responses remain outside this build. No new paid evaluation, qualification, staging or submission occurred.

Run from the private checkout. The default frozen check replays the checkout, contrast, original-question and additional controls. Full mode also replays each historical and decision schedule. Use `--live` only against the same peer inventory. Recheck current peers before any release.

```sh
python3 -IB forks/fork_5/analysis/v11/verify.py --source dist/agent.py --live
python3 -IB forks/fork_5/analysis/v11/verify.py --full --workers 4
python3 -IB forks/fork_5/analysis/v11/build11.py audit
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
