# fork_5 v18 · 19 December 2026

[Plan](../../update-plan-agent-v18-Codex-2026-12-19.md) · [Source measurements](source.json) · [Builder](gates.json) · [Peer audit](audit.json) · [Recorded results](behavior.json) · [Verifier](verify.py)

The [frozen artifact](../../agent_v18.py) reproduces QPLNESGM from decision `212034012017d38a7f7b20f4fef31de359f7a18e`. It uses 894,177 UTF-8 bytes with SHA-256 `2320605e06ba780c5973c0854fb6ee658b9f10753edcb4106da8449649ee57bc`. The 4,831-byte increase leaves room for 5,822 more bytes below the strict limit.

## What changes

* [Interview.send](../../agent_v18.py#L8197) checks a short first reply against the requested field and any adjacent second observed field. A comma or an unrelated conjunction can still accompany a legitimate one-field question.
* [CartFit.stated_fit](../../agent_v18.py#L12654) and [CartFit.states_needs](../../agent_v18.py#L12698) cover empty and ordinary candidate lists. They recover a narrow polite reply, withhold support for cancellation or conflicting readings and require the complete literal numbered value, including decimals.
* [CartGate.late_match](../../agent_v18.py#L10934) checks supported active later conditions against the item's observed fields. [Loom.reconsider_edit](../../agent_v18.py#L15190) and [CartGate.basket_issue](../../agent_v18.py#L10993) share that rule. A direct edit can bypass the recommendation. The final basket still has to pass.

[Thirteen matched traces](proof.json.xz) include the observed method bodies, actual actions, lines and endings. [The runner](exercise18.py) loads the distribution for every release group and compares the complete outputs with their preselected records. It also executes [new interfaces](hold18.py) on both versions. All responses come from local drivers.

## Outcomes and limitations

Across [935 paired records](../v18-plan/effects.csv), correct endings rise from 647 to 777. Correct purchases rise from 287 to 362 and required refusals from 360 to 415. Wrong payments fall from 72 to one and missed purchases from 216 to 157. Of the 72 wrong payments, 68 now reach the intended endpoint, three stop without an otherwise eligible purchase and one persists under an ambiguous nested-response contract. A further 62 misses succeed. No earlier success is lost. The schedules reuse tasks, inject interpretations and vary store state. They provide no estimate of a live score.

| Schedule | Correct v17 → v18 | Wrong payments | Misses |
|---|---:|---:|---:|
| [Questions, 52](inquiry.json.xz) | 38 → 50 | 5 → 0 | 9 → 2 |
| Numbered facts, 62 | 25 → 59 | 17 → 0 | 20 → 3 |
| [Advice followed, 46](owner.json.xz) | 34 → 46 | 12 → 0 | 0 → 0 |
| Independently proposed edit, 46 | 24 → 46 | 22 → 0 | 0 → 0 |
| [Additional stores, 46](external.json.xz) | 24 → 41 | 10 → 0 | 12 → 5 |
| [First v17 interfaces, 23](independent.json.xz) | 16 → 21 | 3 → 0 | 4 → 2 |
| [Separate confirmation, 16](blind.json.xz) | 6 → 15 | 6 → 0 | 4 → 1 |
| [New release checks, 29](additional.json.xz) | 16 → 24 | 5 → 1 | 8 → 4 |

The last two rows are outside the 935. The first run of the new question driver paired the indigo answer with the reused mauve listing. That fixture could not satisfy its positive targets. The corrected palette is asserted in the driver and both sources were rerun with the original expectations. The one wrong payment uses the inconsistent label `finish` with “Which weight or finish do you want?” A real composer passes its first label. The four misses are a nested reply, an explicitly labelled response to a compound question, a bare exclusion and a polite two-word shade.

The [transition checks](additional.json.xz) separately exercise a new condition, withdrawal and replacement, and quote comparisons with currency, amount, another item and an embedded number. The three entrypoint probes inject a later seller requirement. Both versions retain a valid payment after withdrawal. Both pay without seller evidence when no row has a seller field. With an explicit request to remove additions on failure, v17 buys the wrong seller's two units. V18 stops payment but leaves those units in the cart. The simulated brief does not separately encode that cleanup instruction. This remains an open procedure and mutation issue.

Across the 935 rows steps rise from 4,670 to 4,732, contacts from 1,197 to 1,198 and simulated debit from 1,346,000 to 1,438,000 microdollars. Thirteen previously empty carts now contain unpaid lines. On the 29 extra checks steps rise from 146 to 150, contacts from 39 to 40 and simulated debit from 20,000 to 22,000. The injected reader is outside these charges. No live evaluation, submission or wallet operation was performed.

## Comparison and reproduction

All 24 retained groups match the selected trial. A 25th group exercises additional interfaces. The [stress controls](stress.json.xz) preserve 2,612 histories. The [32 historical groups](history.json.xz) reproduce seven strict matches out of ten. The existing extra-case, terms dependency and higher-price comparison differences in `earlier`, `edges` and `panel` remain recorded. The [27 inventory checks](controls.json.xz), earlier [interfaces](holdout.json.xz), [entrypoint stores](stores.json.xz) and [page controls](paths.json.xz) agree with the selection. Four private suites passed 144 tests. D43 uses paired veto evidence and independent interfaces. D44 keeps previous practice tasks open. Real model performance remains unmeasured.

The common builder passed 101 comparisons. Maximum unpublished structural and prompt Jaccard values were 0.407560 and 0.879246. The first audit covered 497 paths and 474 hashes. During verification another fork froze an additional version file. [The additional path](peer-copies.json) matches its already measured distribution byte for byte. The refreshed independent audit covers 498 paths and 474 hashes. The verifier retains the original common report, requires both paths in the independent audit and checks all live inputs including the copy. All 1,129 definitions are reachable. There are no new normalized function or long-passage collisions. The review parses archived sources as data only. The three configured models occur in the [63-model response](allowlist.json) from the [public provider endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). Settings and the 48,855-microdollar limit are unchanged.

Run from the private repository root. The default checks the frozen artifact, build commit, original controls, measured sources, recorded runs and aggregates. Live verification additionally checks mutable peer paths. Full verification executes all groups again.

```sh
python3 -IBu forks/fork_5/analysis/v18/verify.py
python3 -IBu forks/fork_5/analysis/v18/verify.py --source dist/agent.py --live
python3 -IBu forks/fork_5/analysis/v18/verify.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
