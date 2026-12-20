# fork_5 v41 · 20 December 2026

[Version](../../agent_v41.py) · [Record](../../agent_v41.json) · [Decision](../../update-plan-agent-v41-Codex-2026-12-20.md) · [Experiments](../v41-plan/README.md) · [Source checks](source.json) · [Build](gates.json) · [Comparison](audit.json)

Decision `f325eb6e500ea00e1e520be3a38ccde1bc702824` selected Y. Implementation `09bfe8bd8902596681fc3c57e70ed066169c5f11` has 899,631 bytes and SHA-256 `8766c26cf3faf6f80488cd298d2eb981a15e5f5073e241d87e8fb2b345588bfd`. The strict 900,000-byte limit leaves 368 bytes, or 279 after the historical 89-byte insertion. The 41 earlier numbered sources and their records remain intact.

## What changes

[Interview._state](../../agent_v41.py#L7784) resets the evidence on every episode. [Interview.send](../../agent_v41.py#L8495) remembers an unambiguous request for separate questions together with the actual dispatched message and reply. It accepts a direct string or a single string in a value, answer or reply field. [Interview.hear_answer](../../agent_v41.py#L8287) can restore the split signal if the interpreter supplies no information. It requires the same delivered pair, one item, two topics, an explicit unresolved first topic in the original request, a free second contact and sufficient reserve. It checks uncovered duties, pending decisions, prior approval and unknown surrounding clauses. A delivery receipt with no covered duty permits this retry. Existing settlement and scheduling choose the next action. No requirement or approval is inferred from the split signal. The other changes only shorten indentation in CartFit, CartCheck and CartFill. That saves 2,516 bytes with all 2,012 compiled units preserved.

[Delivery trace 466](../v41-plan/delivery.json.xz) illustrates a shopper who asks to take one question at a time. The empty reading had previously ended the opportunity to ask about the rug. With the new evidence the agent asks about edge style, receives a tassel requirement and orders the correct 2,200-cent option. [Cases 300 and 301](../v41-plan/reader.json.xz) distinguish asking successfully from actually storing the zipper requirement. A second empty reading can still lose it.

## Matched local evidence

| Scenario and selector | v40 correct | v41 correct |
|---|---:|---:|
| Two-contact tasks with access to the disclosed target | 274/670 | 323/670 |
| Subset selected only from stored requirements | 36/276 | 79/276 |
| Stored requirements with 192 additional alternate needs | 136/468 | 179/468 |
| Step and latency tests with access to the disclosed target | 144/288 | 276/288 |
| Hard carts | 604/1,680 | 604/1,680 |

The 276-case comparison added 49 contacts, 49 model calls and 185 steps in aggregate, with 43 new correct orders, six unchanged wrong choices and no lost correct orders. The 670-case comparison added 49 contacts and 55 calls. The first changed model request on those paths was call nine. The tests regenerate responses after branching. Results overlap and should never be pooled. Forced blank readings on 2,998 archived messages recognize 25 of the 516 labelled split requests, with no other matches. These observations cannot establish the rate of live reader errors. Unresolved issues include 416 incorrect hard purchases, 20 incomplete payment proofs and 69 open endings on the reconstructed interface.

[Source](agent-panels.json) and [distribution](dist-panels.json) each reproduce 32 groups with 9,039 entries counting nested checks. These include the prior 1,733 records, 24 paired traces, 2,560 cart records and the question, wording, delivery, ordering and public-text panels. The two simulators install different proxy adapters. Combined execution initially failed the model-count assertion. Cart jobs now run in fresh interpreters with the same input bytes, expected fields and model-count assertion. No baseline or agent logic changed for this correction.

[Source history](agent-tests.json) and [distribution history](dist-tests.json) each reproduce 243 groups. These include 221 direct matches, 20 comparisons with the existing location normalization, a 32-part history and a static comparison. The strict historical differences in `earlier`, `edges` and `panel` remain recorded. All 144 private tests passed. The three configured models are in the 63-entry [provider response](allowlist.json) captured from the [public list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The hard model spend limit remains 0.048855.

The shared check compared 157 files. Maximum unpublished structural and prompt Jaccards were 0.385871 and 0.829893. The separate comparison covered 553 paths and 530 distinct programs. All 1,138 definitions were reachable in that analysis. No new matching function, paragraph or identity appeared. [Input hashes](gate-inputs.json) and [additional numbered copies](peer-copies.json) distinguish the inventories. Every additional copy must equal the measured distribution and its Git build. No paid evaluation, submission or wallet operation was performed.

## Reproduction

Run at the freeze commit from the private repository with Python 3.12 and assertions enabled. Use a disposable checkout to regenerate records. The live comparison checks current peer bytes and may fail if another line advances. The previous generator checks a private snapshot of v40. No downloaded agent code is executed.

```sh
H=forks/fork_5/analysis/v41
python3 -IB "$H/verify.py"
python3 -IB "$H/verify.py" --source dist/agent.py --live
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
for file in agent.py dist/agent.py
do
    python3 -IB "$H/verify.py" --source "$file" --full || exit 1
    python3 -IB "$H/panels41.py" "$file" "$D" || exit 1
done
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

To withdraw the new behavior use the preserved [v40](../../agent_v40.py). Keep all numbered files unchanged.
