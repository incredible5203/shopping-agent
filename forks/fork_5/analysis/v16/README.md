# fork_5 v16 · 19 December 2026

[Approved decision](../../update-plan-agent-v16-Codex-2026-12-18.md) · [Measured stages](source.json) · [Release checks](gates.json) · [Reachable source](audit.json) · [Recorded results](behavior.json) · [Reproduction](verify.py)

The [frozen source](../../agent_v16.py) implements the six function changes selected at `893551e057ee1e689297a25f03a4c38dc95119b0`. Its 883,132 UTF-8 bytes match the in-memory YVPT proposal exactly. SHA-256 is `3226de57fcfb47bd871d93b21b5a0cbe333df6eb33336beb6483057fb62f1d76`. The increase is 4,722 bytes over v15. The strict limit permits 16,867 further bytes.

## What changes during a purchase

1. [Interview.keep_negation](../../agent_v16.py#L8277) binds a short explicit prohibition to the actual question, single item, parsed property and known field. [CartFit.states_needs](../../agent_v16.py#L12604) stops “avoid” before splitting alternatives. A correct reading of “avoid coral or violet” previously allowed violet.
2. [Interview._state](../../agent_v16.py#L7514) and [send](../../agent_v16.py#L8196) keep the first short response and question for a single item. [CartFit.stated_fit](../../agent_v16.py#L12574) can recover an empty candidate list when the raw answer, active term, quoted shelf, unique owner field and a scalar detail agree. The normal category scorer, populated candidate lists and payment procedure are unchanged.
3. [Loom.reconsider_edit](../../agent_v16.py#L15046) screens alternative rows against still-active later conditions in the branch without initial terms. Direct conflicts on the row or fact block withhold a suggestion. The check cannot establish a missing seller and does not prevent an independent edit.

[Nine execution traces](activation.json.xz) include the executed source lines and final store actions. Each group in [exercise16.py](exercise16.py) receives the exact distribution bytes. The paired results use the same targets as the [decision ledger](../v16-plan/effects.csv). Each schedule changes specific inputs. They overlap and do not estimate a live score.

| Store schedule | Correct v15 → v16 | Wrong payments v15 → v16 | Feasible refusals v15 → v16 |
|---|---:|---:|---:|
| [Original 47](contexts.json.xz) | 45 → 45 | 0 → 0 | 2 → 2 |
| Long brand, 47 | 17 → 25 | 0 → 0 | 30 → 22 |
| Long brand and total, 47 | 17 → 21 | 0 → 0 | 30 → 26 |
| Long brand with no cart read, 47 | 17 → 17 | 0 → 0 | 30 → 30 |
| [Reader and brand, 32](panel.json.xz) | 18 → 24 | 6 → 0 | 8 → 8 |
| [Reader and permission, 52](hard.json.xz) | 16 → 21 | 8 → 1 | 28 → 30 |
| [Additional choices, 20](extra.json.xz) | 6 → 11 | 7 → 1 | 7 → 8 |
| [Schema variants, 49](shapes.json.xz) | 31 → 33 | 0 → 0 | 18 → 16 |
| Direct consent, 18 | 16 → 16 | 0 → 0 | 2 → 2 |

No correct ending is lost and no new wrong order appears in these 359 paired records. The remaining wrong order is the same dropped positive qualifier in two schedules. Of the 52 crossed histories, four wrong payments become necessary refusals, three become avoidable refusals and one earlier refusal becomes a correct purchase. The [edit checks](more.json.xz) withhold three earlier suggestions with unverified or contradictory sellers, preserving the other 12 histories including the withdrawal. These are state-injection experiments.

In the 52-case schedule the aggregate step, message and simulated debit totals change from 280, 76 and 48,000 microdollars to 244, 64 and 24,000. Sixteen request sequences differ. Long-brand recovery adds 20 steps, four contacts and 8,000 simulated microdollars across 47 scenarios. The no-read variant adds eight edits without recovering a payment. Each schedule peaks at seven steps and two messages per store. The reader is injected separately. No live model charge or latency is inferred.

## Fresh interfaces

After fixing the source digest, [hold16.py](hold16.py) crossed a new palette, a longer brand, bare and singleton answers, reversed offer order, out-of-stock, over-budget, opposing shelf, refusal, ties with equal attributes and independent origin evidence. The [14 store and three edit histories](fresh.json.xz) improve from 7 to 12 correct purchases or refusals and from two to three correct edit outcomes. No v15 success is lost. No wrong payment survives this small group.

Two feasible cases still decline. A single word inside a one-key response is classified as a possible tool error, while a bare string succeeds. In the other case, prohibiting satin violet also stops a possible coral selection. These cases are now open development data. They are retained for the next diagnosis.

## Stability

All [2,612 stress histories](stress.json.xz) are identical to v15. In 540 complete catalogues the outcomes remain 336 correct orders, 90 necessary refusals, 66 avoidable refusals and 48 above minimum. The [32 historical groups](history.json.xz) retain the established results, including seven of ten strict matches and three older differences in `earlier`, `edges` and `panel`. Source-dependent digests and line numbers are checked separately. No previously open mismatch was silently changed. The [27 inventory checks](controls.json.xz), [entrypoint stores](stores.json.xz), [18 earlier interface checks](holdout.json.xz) and [v15 paths](paths.json.xz) reproduce the decision files.

The [provider list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) was [captured during this build](allowlist.json). All three inherited models appear among the 63 listed. Limits and inference settings remain unchanged. The four private test suites passed 144 tests. D43 uses paired payment and refusal evidence plus the new interfaces. D44 practice data remain open. No paid inference, real-output test or submission was performed.

## Comparison and reproduction

The common builder passed all 98 comparisons. Maximum unpublished structural and prompt Jaccard were 0.411246 and 0.879246. The [builder inputs](gate-inputs.json) and independent reachable audit cover the same bytes wherever paths overlap. An initial audit observed concurrent changes in other fork directories. [sync16.py](sync16.py) remeasured previously unseen hashes through the original audit, retaining only unchanged measurements by digest. The final inventory covers 494 paths and 472 distinct hashes. All 1,128 definitions are statically reachable, with no new normalized function or long-passage collisions. Archived agents were read as source only.

At the private repository root, the default command checks the build commit, bytes, recorded behavior and prior controls. `--live` also compares mutable peer paths. `--full` runs all 15 groups from the target source.

```sh
python3 -IB forks/fork_5/analysis/v16/verify.py
python3 -IB forks/fork_5/analysis/v16/verify.py --source dist/agent.py --live
python3 -IB forks/fork_5/analysis/v16/verify.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
