# Evidence for the fork_5 v31 decision · 19 December 2026

[Decision](../../update-plan-agent-v31-Codex-2026-12-19.md) · [Frozen control](../../agent_v30.json) · [Study design](protocol.md) · [Results and hashes](summary.json)

Only the v30 release is frozen. All proposed agents are constructed in memory from its bytes. No live calls, submission, practice-world execution or winner code execution are part of these experiments.

## Reproduction

From the private repository at the decision commit, use Python 3.12 with assertions enabled. Use these commands without `--record` to compare with the stored results. The comparative audit uses the v30 snapshot. Recheck the live inputs before a later release.

```sh
P=forks/fork_5/analysis/v30
Q=forks/fork_5/analysis/v31-plan
python3 -IBu "$P/verify.py"
python3 -IBu "$Q/trial31.py" v30 scoped
python3 -IBu "$Q/trial31.py" DOCV DOGV DOGVK
python3 -IBu "$Q/cross31.py" v30 d f V G C K GK DOCV DOGV DOGVK
python3 -IBu "$Q/zero31.py"
python3 -IBu "$Q/evidence31.py"
python3 -IBu "$Q/verify31.py"
```

| Evidence | What it measures |
| --- | --- |
| [Control and layout](core31.py) · [Disposable changes](variants31.py) · [Schedule](trial31.py) | Pinned control, parsed and compiled equivalence for layout alone, identical inputs for isolated operations, combinations and adverse alternatives. Compare 154 inherited groups, four additional panels, reused-module order and path traces per full trial. |
| [Store drivers](stores31.py) · [New paired decisions](decisions.csv) | 288 action-limit cases, 384 response variations, 128 authorized quote cases and 128 paid-read prohibitions. The store controls the inventory, visible responses, required contact, reply and actual debit. Model replies are generated from each arm's visible state. |
| [All comparisons](coverage.csv) · [Results by panel](residuals.csv) · [Alternatives](arms.csv) | Compare final actions and resources. The first different model request is one-based. Zero means identical request sequences. A changed request is a branch point. The paired evidence key also counts histories that give no independent information. |
| [896 prior cases](previous.csv) · [752 prior cases](middle.csv) · [608 prior cases](earlier.csv) · [Buyer answers](answers.csv) · [Product coverage](discovery.csv) | Preserve older requirements, review and payment controls. Older panels may overlap with one another or the new cases. Do not combine them into a race score. |
| [Price and scope contrasts](cross31.py) · [Zero-price contrasts](zero31.py) · [Per-case comparison](contrast.csv) · [Raw records](cross/) | Repeat 128 price pairs, including previously more expensive hidden stock, a separate service before or after a real read charge and contradictory free text. Cross a literal zero with 336 continuation cases. Each pair has identical inputs and first observations. Hidden catalogue prices differ. |
| [Graph](dependencies.json.xz) · [57 related functions](related.csv) · [Changed functions](methods.csv) · [Entrypoint paths](data/DOGVK/paths31.json.xz) | Separate static possibilities from observed calls, fields, callers, mutations and returns. Each changed method must execute through the entrypoint. |
| [Instrumentation](evidence31.py) · [64 recorded traces](evidence.json.xz) · [Repeated execution](data/DOGVK/order31.json.xz) · [Verifier](verify31.py) | Each instrumented run must match its uninstrumented actions and result. Compare 16 isolated episodes with 73 episodes on reused modules in grouped, reversed, interleaved and uneven orders. |

The result field distinguishes an actual correct purchase, a wrong purchase, a justified hold, an unauthorized debit and an incomplete opportunity. A charge takes priority in the fee experiments even if the agent later refuses. A correct purchase can be coincidental when the hidden catalogue happens to be more expensive. The completion indicator on the opening panels measures unique, non-stale, consistent product coverage before the first edit. It is not a proof of every subsequent price, terminal receipt or buyer intent. The contact flag compares a sent amount with the full-catalogue optimum. The visible cart subtotal can be arithmetically correct while its choice is wrong.
