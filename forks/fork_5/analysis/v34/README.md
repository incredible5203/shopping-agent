# fork_5 v34 · 19 December 2026

[Decision](../../update-plan-agent-v34-Codex-2026-12-19.md) · [Frozen source](../../agent_v34.py) · [Record](../../agent_v34.json) · [Stage hashes](source.json) · [Gate inputs](gate-inputs.json) · [Shared checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `89ab701a9c98020d124f042ea50fa41b1d455d93` and implementation `64f77dcc28673da5657c2de218d32b5317d38579` pin the [HFUMTDJ study](../v34-plan/summary.json) at 899,906 bytes with SHA-256 `7c1101aaefa51775a5742aa537ca60ad45e1906e543d6c2b23e85e1d70d348d5`. The strict limit permits 93 additional bytes, four after the historical 89-byte injected comparator. Preserve the earlier releases through [v33](../../agent_v33.json).

| Method | Behavior and limits |
| --- | --- |
| [opening_search](../../agent_v34.py#L15294), [tools_kept](../../agent_v34.py#L15304), [carry_out](../../agent_v34.py#L15842) | H shares the opening condition and saves 642 bytes. Each caller retains its reserve. T checks one or two pages for coverage, totals, distinct IDs, sort, price, stock, reliability and a known literal decision for each listing before allowing the new comparison. |
| [CartGate._state](../../agent_v34.py#L10830), [act](../../agent_v34.py#L2176) | T initializes `ranked` per episode and clears it on a dispatch outside cart edits and cart views. Existing short-window and fee gaps remain separate. |
| [property_conflict](../../agent_v34.py#L11258) | U distinguishes a known conflict, direct match and unresolved value. M accepts the explicit shared scope for two single-unit items only with the opening proof or while testing that proof. Preserve existing context, message, binding and quote checks. |
| [stated_fit](../../agent_v34.py#L13086), [value_fit](../../agent_v34.py#L13129), [eligible_price](../../agent_v34.py#L13133) | F removes proven conflicts before taking either price minimum. The existing candidate filters and final basket review remain in force. |
| [reconsider_edit](../../agent_v34.py#L15668) | D repeats a private warning on a supported conflict. J checks a new ID on the second line. Retain the separate field-bound process. No automatic rewriting of a proposed identifier. |

## Results and limitations

Across [796 local cases](../v34-plan/decisions.csv) with 788 distinct pairs, correct orders rise from 284 to 458, wrong orders fall from 60 to 12, misses fall from 288 to 66 and justified holds rise from 164 to 260. Model requests fall from 10,512 to 7,780. Peak simulated spend increases from 0.040 to 0.042. Contacts rise from 356 to 472 while inaccurate questions fall from 76 to four. Twelve payments on incomplete comparisons remain, all correct against private truth in this panel. That truth is unavailable at purchase time.

The [extra cases](../v34-plan/contrast.csv) cover immediate and late corrections, invalid page observations, unknown values and a one-page catalogue. In [the 664 earlier cases](../v34-plan/previous.csv), 20 misses become correct purchases with the same fee outcomes. Tests are offline and do not estimate the main event score. No paid inference or submission was performed in this build.

Each physical file has 188 main groups and five supplemental checks covering [33 instrumented episodes](../v34-plan/evidence.json.xz), 320 late and 320 immediate responses, 416 response variations and 128 one-page cases. The original expectations retain seven strict matches and the three documented discrepancies in `earlier`, `edges` and `panel`. All 144 repository tests passed.

The [ten affected methods](../v34-plan/methods.csv) execute from the public entrypoint. All 1,136 functions are reachable. The [public provider snapshot](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) contains 63 entries including the three selected models. The hard limit remains 0.048855. The fork retains inherited low reasoning effort on applicable calls.

The shared comparison covers 139 peers. The independent audit covers 535 paths and 512 distinct peers. We verified both inventories against their live files before freezing. No new normalized function or long paragraph matches appeared.

Run these checks from the private repository at the release. Live peer inventories can change independently of the freeze.

```sh
P=forks/fork_5/analysis/v34
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
