# fork_5 v15 · 18 December 2026

[Decision](../../update-plan-agent-v15-Codex-2026-12-18.md) · [Measured stages](source.json) · [Build](gates.json) · [Comparison](audit.json) · [Results](behavior.json) · [Replay](verify.py)

The [distribution](../../dist/agent.py) matches the selected DTBI experiment from commit `4ee16f063c12cbcd3dea6c32193c30a03eb40303`. Its UTF-8 length is 878,410 bytes, up 1,238 from v14, with 21,589 bytes available under the strict limit. SHA-256 is `97d84634846298d8eb197ba12f30d07fcbb30609515cc523d92fe3705ea10d9f`. The reachable definition comparison measures exactly four modifications.

## Two units of change

- [store_form](../../agent_v15.py#L8455) checks the entire ordered value and the field in observed facts before removing a tested affirmative wrapper. In a store that has shown amber, the answer “dark amber” must retain “dark”. [states_needs](../../agent_v15.py#L12557) also rejects contradictory category declarations on the listing or detail when there is a later requirement and a quoted shelf. Both changes travel together. Removing just the category check allowed two wrong purchases in the planning controls.
- [call_mark](../../agent_v15.py#L3763) retains literal search text, tokens and filters, sorting argument names and allowing omission of a declared optional integer default. [same_view_page](../../agent_v15.py#L6204) no longer answers from another query's later page after matching first pages. With little time or few steps it reports the uncertainty. It does not initiate a read. Revert the two search edits together if preserving the ending or exact repeat reuse fails.

The proposal model, ordering policy, spending limits, cart writes and consent requirements remain unchanged. The new checks do not repair a reader that already reversed a condition. A missing category field alone proves neither a match nor a contradiction.

## Distribution replay

[Raw paths](paths.json.xz) include the intermediate state and actual simulated contacts, edits and terminal actions. [Case ledger](../v15-plan/effects.csv) gives the baseline, the selected result and action deltas. [Replay code](exercise15.py) supplies the distribution directly. The driver labels reused from older comparisons do not select a different source.

| Directed comparison | v14 | v15 |
|---|---:|---:|
| Correct endings in 47 histories | 19 | 45 |
| Correct purchases / necessary refusals | 18 / 1 | 28 / 17 |
| Wrong purchases / avoidable refusals | 28 / 0 | 0 / 2 |
| Total steps / messages / scripted requests | 306 / 71 / 48 | 261 / 62 / 30 |
| Clean reader checks out of 50 | 25 | 50 |
| Unsupported answers in 12 search checks | 6 | 0 |
| Correct endings after detail, 7 histories | 4 | 7 |
| Steps in those histories | 24 | 40 |
| Correct endings with summaries alone | 4 | 4 |

Ten wrong payments become correct purchases, 16 become necessary refusals and two become unnecessary refusals when an alternative is available. All 19 previous successes survive. The full-read branch peaks at seven steps and two messages per history. Its scripted charges fall from 48,000 to 30,000 microdollars **across** these histories. Sixteen request sequences differ. The scripts provide responses to their own current state. No observed provider reply is transferred past a changed request. The search schedules use five extra reads and at most eight steps per store. The additional steps include inspecting details, editing and ending. A store with a long brand, missing readback or a different approval question still fails some feasible orders.

[New interface controls](holdout15.py) were first used after the source hash was fixed. Six coating answers, five independent department declarations and seven search arguments yield 8/18 on v14 and 18/18 on v15. [Recorded outcomes](holdout.json.xz) give the exact field values. These are predicate checks. They are now development data.

[Stress](stress.json.xz), [legacy stores](stores.json.xz), [27 stock and money controls](controls.json.xz) and [32 history groups](history.json.xz) are compared to the selected experiment. All 2,612 stress decisions match v14, including request histories and charges. Of 540 complete catalogues, 336 end in a correct payment, 90 require refusal, 66 have avoidable refusals and 48 pay above minimum. The 1,079 historical decisions in the stress ledger are unchanged. Of ten old strict comparisons, seven match and three inherited differences remain. `earlier` stops at `extra`, `edges` reports `earlier` and `terms`, and `panel` encounters the previous price intervention. The verifier retains those failures and separately checks the established digest and trace-line adjustments. No new historical difference is accepted.

The [provider list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) was [captured for this build](allowlist.json). All three inherited models appear among 63 entries. The limit remains 48,855 microdollars per episode. Four private test modules passed 144 tests. D43 uses paired purchase and refusal outcomes plus the new interfaces. D44 practice data are open. No paid inference, real-output comparison, submission or live v15 score is claimed.

## Comparison and reproduction

The common builder passed 98 comparisons. Maximum unpublished structural and prompt Jaccard were 0.413268 and 0.879246. The [input list](gate-inputs.json) and the separate reachable-source audit were checked against files on disk. All 1,128 definitions are statically reachable. Among 494 paths and 470 distinct hashes there are no new normalized function or long-passage matches. This is a conservative static inventory and does not establish runtime coverage.

The separate repository-wide `winners/verify_archive.py` stops at its source count check. At the plan commit, the archive already contained 183 tracked source files for 181 manifest entries. The extra directories are `06b0998b-85f8-7f0a-8000-20bc63d2e41d` and `06b14521-bc31-7f42-8000-069331c82c0b`. All 181 listed byte counts and digests were independently verified and all 183 paths appear in the comparison. No archive file was changed or executed. The archive's separate metadata and link checks remain unverified.

Run at the private repository root. The default verifies the frozen evidence and build commit. `--live` also compares mutable peer files. `--full` reruns all six groups from the version file.

```sh
python3 -IB forks/fork_5/analysis/v15/verify.py
python3 -IB forks/fork_5/analysis/v15/verify.py --source dist/agent.py --live
python3 -IB forks/fork_5/analysis/v15/verify.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
