# fork_5 v33 · 19 December 2026

[Decision](../../update-plan-agent-v33-Codex-2026-12-19.md) · [Frozen source](../../agent_v33.py) · [Record](../../agent_v33.json) · [Stage hashes](source.json) · [Gate inputs](gate-inputs.json) · [Shared checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `c222fe1b36feb35c04d8d26d4dfd6f03daad0c8c` and implementation `d2380ec8a01dda8838939c8f8914b774a5de5aa0` pin the [XABCR trial](../v33-plan/summary.json) at 899,872 bytes with SHA-256 `dfae9df35329a6f8933ba6f58ca770657239b3b94cbc7fd25f274435d73ca7a1`. A further 127 bytes fit the strict limit. X removes redundant parentheses and saves 1,354 bytes. The parsed tree and all 2,013 compiled units on v32 agree. The earlier 89-byte injected comparator also fits. All releases through [v32](../../agent_v32.json) remain intact.

| Physical path | Decision and boundary |
| --- | --- |
| [property_conflict](../../agent_v33.py#L11256) | A checks a single literal exact requirement against one directly observed string on the identified product. C rejects competing contexts including prior, conditional and ignored instructions. Ambiguous owners, reported revisions and ordinary synonyms stay on existing paths. |
| [reconsider_edit](../../agent_v33.py#L15658) | A issues a private correction before the first incompatible two-argument addition. It does not silently substitute another product. A planner can ignore the warning and repeat the edit. |
| [basket_issue](../../agent_v33.py#L11284) | B withholds verification on a demonstrated conflict even after a favorable model vote. That can protect the quoted amount and payment. A late hold does not repair the basket. Both uses require C. |
| [act](../../agent_v33.py#L2176) | R reports the incomplete price comparison on two known supplemental-price refusals. The existing empty-cart exit can then stop a repeated request. There is no general early exit. |

## Results and limitations

Across [664 scripted rows](../v33-plan/decisions.csv) with 528 distinct paired evidence keys, correct orders rise from 319 to 339, wrong orders fall from 127 to 95 and justified holds rise from 16 to 24. Misses increase from 202 to 206. Model requests fall from 9,950 to 8,862 and store actions from 3,770 to 3,754. Cases with an incompatible edit fall from 192 to 156, incorrect contacts from 90 to 78, and unpaid carts rise from 118 to 130. The agents have no unapproved debit in these 664 rows. Earlier cost and contract failures remain. These counts overlap.

On [448 extra cases](../v33-plan/contrast.csv), correct orders rise from 144 to 156, wrong orders fall from 80 to 32 and justified holds increase from 144 to 156. Misses increase from 80 to 104 and model requests from 3,136 to 4,255. Late review can lead to repeated attempts when the planner ignores feedback. The previous [1,056 cases](../v33-plan/previous.csv) retain all outcomes with 1,512 fewer requests. These simulations do not estimate a live score. There was no paid inference or submission.

Each physical file is compared with 179 main groups and three supplements for 182 groups per file. The supplements cover [32 instrumented episodes](../v33-plan/evidence.json.xz), [224 cases with a rigid planner](../v33-plan/cross/rigid-XABCR.json.xz) and [224 with a responsive planner](../v33-plan/cross/revise-XABCR.json.xz). The original predicates yield seven strict historical matches and the three documented deviations (`earlier`, `edges` and `panel`). All 144 repository tests pass.

The [four changed methods](../v33-plan/methods.csv) execute from the public entrypoint. All 1,134 functions are reachable. The [public provider snapshot](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) contains 63 entries including all three models. The hard limit remains 0.048855. The fork retains inherited low reasoning effort on applicable calls.

The shared comparison covers 137 peers. The independent audit covers 533 paths and 510 distinct peers. We verified both inventories against their live files before freezing. No new normalized function or long paragraph matches appeared.

Run these checks from the private repository at the release. Live peer inventories can change independently of the freeze.

```sh
P=forks/fork_5/analysis/v33
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
