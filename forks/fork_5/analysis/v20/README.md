# fork_5 v20 · 19 December 2026

[Decision](../../update-plan-agent-v20-Codex-2026-12-19.md) · [Source checks](source.json) · [Build gate](gates.json) · [Peer inventory](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json) · [Frozen source](../../agent_v20.py) · [Record](../../agent_v20.json)

The working source, distribution and freeze contain 899,676 bytes each. SHA-256 is `7c1d03563733da412fee6e7d46b5b5556751b982de35bcd2534dbeaeaae7bf5e`. The strict limit permits 323 more bytes. The release matches the complete proposal in decision `3d97a69656af8bdd1c75a1b279f96a3c81c41dce` byte for byte. The working input was committed as `46d70e255e3aed6527427a487b6cb59a17e4b63f` before running the shared builder. No provider evaluation or submission was made.

## Implemented behavior

* [Category evidence](../../agent_v20.py#L3351) separates a single-line checkout check from provisional grouping across shelves. It preserves the previous path under conflicting or incomplete evidence. The prepared profile improves from 272 to 304 correct decisions in 352 attempts. On 576 successive observations 300 candidate sets are exact, up from 264.
* [Question handling](../../agent_v20.py#L8304) accounts for property order and short replies. [Answer matching](../../agent_v20.py#L12823) compares explicit phrases, named fields and alternatives with the actual detail, during both recovery and validation. The [1,298 paired outcomes](../v20-plan/answers.csv) give 1,123 correct, five wrong and 170 missed, with 93 gains and no prior success lost. There are 19 additional nonempty unpaid carts.
* [Line preservation](../../agent_v20.py#L2474) and [basket checks](../../agent_v20.py#L11106) operate together. Two distinct explicitly requested products can survive merging. They still need matching evidence, quantities and payable totals. On the 108 product exercises the result is 37 correct purchases, 55 holds, five misses, three wrong, six unverified and two pending. The 54 cross-shelf exercises did not improve.
* [Offer checks](../../agent_v20.py#L2022), [dispatch](../../agent_v20.py#L2135), [contact expiry](../../agent_v20.py#L2212) and [field projection](../../agent_v20.py#L2316) respect narrowly supported offer shapes and prevent recognized paid reads. The [store comparisons](../v20-plan/endings.csv) retain ten wrong attempts and 12 misses on 334 offer and retry histories. In 234 additional fee histories 36 disclosed paid reads and nine hidden charges remain.

## Build and independent checks

[build20.py](build20.py) checks the selected code, the earlier freeze, intermediate sizes, the unchanged model configuration against the [captured allowlist](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter), the 0.048855 simulated spend ceiling, the 13 changed or added functions and all 1,131 reachable definitions. Layout-only edits get no behavioral credit. The shared gate compared 105 inputs. Unpublished structural and prompt Jaccard maxima were 0.401998 and 0.879246. The [live audit](audit.json) covers 501 paths and 479 distinct hashes, with zero new normalized function or long paragraph matches. It was refreshed after concurrent updates to fork_4 and fork_2. The older `compare` result deliberately repeats the pinned decision inventory.

[exercise20.py](exercise20.py) feeds the requested file into the existing offline drivers. The 51 original groups plus the mixed-product controls, line decomposition and 14 traced pairs are compared in full with the committed expectations. The two small ledgers retain the digest of each complete result and its top-level record count. The [underlying data](../v20-plan/data/short-local-single-QPSLVE-safe-verified-cashREF-bound-fee) and [other three groups](../v20-plan/README.md) stay in the decision directory. No previous release is imported for its miner behavior. Legacy comparison drivers retain their original reference arms.

The [96 store histories](../v19/README.md) still give 25 purchases, 61 refusals and ten open cases including four pending. The 79 earlier quote histories, 78 price cases and 2,612 stress decisions are preserved. The 32 historical groups keep seven strict matches out of ten and the three inherited disagreements in `earlier`, `edges` and `panel`. A response at a controlled gate is weaker evidence than a completed order. Synthetic replies, injected briefs and simulated time do not measure main-race performance.

Run from the private repository root. The default checks the committed freeze, both result ledgers, predecessor, decision and gates. The live option also checks current peers, which may change after the freeze. Full mode replays each group on the specified file. The four private suites passed 144 tests.

```sh
python3 -IBu forks/fork_5/analysis/v20/verify.py
python3 -IBu forks/fork_5/analysis/v20/verify.py --source dist/agent.py --live
python3 -IBu forks/fork_5/analysis/v20/verify.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
