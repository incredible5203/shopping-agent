# fork_5 v21 · 19 December 2026

[Decision](../../update-plan-agent-v21-Codex-2026-12-19.md) · [Frozen source](../../agent_v21.py) · [Record](../../agent_v21.json) · [Source checks](source.json) · [Shared builder](gates.json) · [Independent inventory](audit.json) · [Working replay](agent-tests.json) · [Distribution replay](dist-tests.json)

The release implements the [five reviewed changes](../v21-plan/summary.json) from decision `ba0eec9987d04a9d7e9e00323944596eecc09a1c`. The working input was committed as `ee58be86122e4b08ed548856470295ea7b1c81b3`. All three copies contain 899,847 bytes, SHA-256 `cce563984e24474ffb70432008d2a7559874547ede425a1512b1a1cd03d14a16`. The exclusive size limit leaves 152 bytes. The earlier releases and plans are preserved. No paid evaluation or submission was performed.

## Implemented and exercised

- [Cart checks](../../agent_v21.py#L11116) reject a narrowly supported property conflict across distinct shelves and a corroborated conflict in a sparse single-line catalogue. The latter improves the prepared profile from 304 to 312 correct decisions out of 352. In 146 cross-shelf challenges wrong attempts fall from 68 to 22 while 64 valid purchases remain. Correct refusals do not establish replacement success. Model requests increase from 1,028 to 2,652.
- [Receiver of a cart revision](../../agent_v21.py#L12334), [earlier observation](../../agent_v21.py#L13396), [verification and final refresh](../../agent_v21.py#L2039) keep price and stock protection separate, subject to receipt validity. In 528 comparisons 189 wrong payments become 27 with all 207 correct purchases retained. The remaining adverse histories cannot be distinguished from 27 healthy ones under the available observations.
- [Before transport](../../agent_v21.py#L2142), positive lookup charges in the supported grammar are vetoed. The 234 prior histories retain nine hidden charges. The 171 additional histories retain 18 stress labels and nine hidden charges. Charges and order correctness are checked separately in [the combined study](../v21-plan/contact21.py).
- [Answer matching](../../agent_v21.py#L12846) preserves an explicit “if free” condition on a positive-priced line. The original 1,298 customer histories retain 1,123 correct, five wrong and 170 missed. The 46-case supplemental comparison is reproduced under its original labels. Its “under 1 USD” expectation conflicts with the actual six-cent item and twenty-cent budget in [the source fixture](../v15-plan/orders15.py#L38). Keep those rows unchanged for reproducibility and evaluate the four affected observations separately.

## Release checks

[build21.py](build21.py) verifies the v20 control, five stage hashes, [allowlist from ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) captured in [allowlist.json](allowlist.json), unchanged models and spend, and 1,132 reachable functions. Ten functions were changed or added. All have observed calls in [eight paired traces](../v21-plan/data/MTFAO/events.json.xz), six from the entrypoint and two prepared downstream. The shared builder compares 107 inputs. Its maximum unpublished structural and prompt Jaccards are 0.400857 and 0.879246. The independent audit covers 503 paths with 479 distinct hashes and no new normalized function or long paragraph matches. One concurrent freeze added a byte-identical path for fork_2 v52. The shared builder refreshed its inventory. The independent path list was expanded only after matching the complete hash set and prior path mappings, then compared with the live files.

[exercise21.py](exercise21.py) executes the selected physical file through the [62 trial groups](../v21-plan/trial21.py) plus the combined contact study, action limits, order schedules and traced execution. It compares all 66 results to the [original decision records](../v21-plan/data/MTFAO). Historical expectations include three inherited strict disagreements, with seven strict matches. The four private suites passed 144 tests. Nothing in this record predicts a race score.

Run from the private repository at this release. The live option also checks current peers, which may have changed. Full mode recomputes all 66 groups on the specified source.

```sh
P=forks/fork_5/analysis/v21
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
