# fork_5 v17 · 19 December 2026

[Decision](../../update-plan-agent-v17-Codex-2026-12-19.md) · [Stages](source.json) · [Common builder](gates.json) · [Peer audit](audit.json) · [Results](behavior.json) · [Reproduction](verify.py)

The [frozen artifact](../../agent_v17.py) matches the measured JKDXNF source selected at `f9fecef2c791328c68049abf601bfe75c9d39b50`. It uses 889,346 UTF-8 bytes, 6,214 more than v16. The strict limit permits 10,653 additional bytes. SHA-256 is `ff38db878c13901dacbebf9e331b0a41c18db37cb1a0540673a670ece3dc7456`.

## What changes

* [Interview._state](../../agent_v17.py#L7514) initializes a failed-answer flag. [Interview.send](../../agent_v17.py#L8197) distinguishes direct one-word replies to an observed property from a failed response. Approval messages still use the procedure path.
* [Interview.keep_negation](../../agent_v17.py#L8294) can restore a descriptive word omitted from an active short answer. [CartFit.states_needs](../../agent_v17.py#L12637) requires the full ordered value in the covered cases, including a literal integer and a word when the reading retained only the word. A single failed property exchange cannot establish the match.
* [CartFit.stated_fit](../../agent_v17.py#L12603) and [states_needs](../../agent_v17.py#L12637) agree on a supported, explicitly named replacement. Both keep the existing field and shelf checks. A bare exclusion is still insufficient to select an alternative.

[Ten traces](proof.json.xz) include the actual method calls, observations, chosen lines and terminal actions. [exercise17.py](exercise17.py) supplies the distribution bytes to each driver. All 19 retained groups match the recorded proposed behavior. A twentieth group exercises additional interfaces.

## Results and limitations

Across [660 paired records](../v17-plan/effects.csv) the v16 and v17 counts are 379 and 486 correct endings, 48 and three wrong payments, and 233 and 171 missed purchases. Of 45 prevented wrong payments, 44 reach the intended outcome and one becomes a missed purchase. Another 63 missed purchases succeed. Every previously correct ending is preserved. These repeated scenarios measure different failure mechanisms under scripted readings. They cannot estimate an independent race score.

| Schedule | Correct v16 → v17 | Wrong payments | Misses |
|---|---:|---:|---:|
| [Reading and consent, 52](hard.json.xz) | 21 → 26 | 1 → 0 | 30 → 26 |
| [Modifiers, 72](new.json.xz) | 26 → 56 | 16 → 0 | 30 → 16 |
| One-word responses, 39 | 33 → 39 | 0 → 0 | 6 → 0 |
| [Literal boundaries, 44](bounds.json.xz) | 12 → 34 | 13 → 0 | 19 → 10 |
| [Provenance, 42](isolate.json.xz) | 20 → 34 | 12 → 3 | 10 → 5 |
| [Positive counterexamples, 8](contract.json.xz) | 5 → 5 | 0 → 0 | 3 → 3 |
| [New interfaces, 23](independent.json.xz) | 5 → 16 | 11 → 3 | 7 → 4 |

The last row is separate from the 660. [hold17.py](hold17.py) changes the palette, model numbers, stock, price, readback, envelope and wording after the candidate hash was fixed. No previously correct case becomes wrong. A decimal model designation, two properties in one question and an injected off-topic question still lead to wrong payments. A wrapped answer, punctuation, courtesy and a bare exclusion still yield avoidable refusals. The nested response is treated as valid here. The earlier provenance and positive counterexamples intentionally use opposing contracts.

In 52 histories messages rise from 64 to 72, steps from 244 to 268 and simulated debit from 24,000 to 40,000 microdollars. The no-read variant adds three steps without a new purchase. In the 23 additional stores messages fall from 36 to 34, steps from 132 to 126 and simulated debit from 26,000 to 22,000. The injected reader is outside these charges.

The [stress result](stress.json.xz) preserves 2,612 histories. The [32 historical groups](history.json.xz) reproduce the established differences in `earlier`, `edges` and `panel` with seven of ten strict comparisons matching. The [27 inventory checks](controls.json.xz), earlier [18 interfaces](holdout.json.xz), [entrypoint stores](stores.json.xz), [seller and withdrawal histories](more.json.xz) and [page controls](paths.json.xz) agree with the planned records. The four private suites passed 144 tests. D43 uses paired veto evidence, independent interfaces and the existing stores. The D44 practice data remain open. No live inference, paid evaluation or submission was performed.

## Comparison and reproduction

All three configured models occur in the [63-model response](allowlist.json) from the [public provider endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The inference settings and 48,855-microdollar limit stay unchanged. The common builder passed all 100 comparisons. The maximum unpublished Jaccard values were 0.409242 for structure and 0.879246 for prompts. The independent audit covered 496 paths and 474 distinct hashes. The [input hashes](gate-inputs.json) and independent audit agree on overlapping paths. [sync17.py](sync17.py) uses the original audit to measure any newly observed hashes during concurrent work. The five changes are reachable among 1,128 definitions. No new normalized function or long-passage collisions were found. Archived code was parsed as data only.

Run at the private repository root. The default verification checks the immutable build, prior controls, results and common output. Live verification additionally checks mutable peer paths. Full verification reruns all 20 groups.

```sh
python3 -IB forks/fork_5/analysis/v17/verify.py
python3 -IB forks/fork_5/analysis/v17/verify.py --source dist/agent.py --live
python3 -IBu forks/fork_5/analysis/v17/verify.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
