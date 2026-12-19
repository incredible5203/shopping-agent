# Evidence for the fork_5 v32 decision · 19 December 2026

[Decision](../../update-plan-agent-v32-Codex-2026-12-19.md) · [Frozen control](../../agent_v31.json) · [Test design](protocol.md) · [Verification and input hashes](summary.json)

The frozen release is v31. Experimental source is constructed in memory from the pinned control. All comparisons use local simulations and fixed clocks. There was no live inference, submission, practice-world run or execution of downloaded agents.

## Reproduction

Run from the private repository at the decision commit with Python 3.12 and assertions enabled. These commands check existing files without replacing any recorded outcomes. The optional negative replay checks that the original untrimmed candidate encounters its recorded size failure under the old comparison. Use the same input inventory as the frozen release for comparison. Check new live inputs before a later release.

```sh
P=forks/fork_5/analysis/v31
Q=forks/fork_5/analysis/v32-plan
python3 -IBu "$P/verify.py"
python3 -IBu "$Q/trial32.py" v31 scoped second later pressure layout
python3 -IBu "$Q/trial32.py" HPQLRW PQLRFO TPQLRSD TPQLRSDN
python3 -IBu "$Q/rejected32.py"
python3 -IBu "$Q/contrast32.py"
python3 -IBu "$Q/evidence32.py"
python3 -IBu "$Q/verify32.py"
```

| Evidence | What it establishes |
| --- | --- |
| [Control](core32.py) · [Operations](variants32.py) · [Trial schedule](trial32.py) | The release digest, control data and individual stages. H, W and w concern page capacity. P, Q, L and R distinguish charge conditions. B is a broad veto. F and O change all free-search sites. S and D require an observed result. T is a layout-only change. N and n test different exits after an incomplete comparison. |
| [Inventories and charging](stores32.py) · [1,056 paired cases](decisions.csv) | Test 576 catalogue openings, 192 exclusions, 160 approval cases and 128 prohibitions. Each row tracks the first changed model request, pages, approvals, fees, first proposed choice where available, cart and actual order. Zero for first request means no divergence. Paid and refused outcomes are distinct. |
| [Coverage](coverage.csv) · [Residuals](residuals.csv) · [Alternatives](arms.csv) | All 82 outcome panels, with 11,262 paired records and 29,858 separate comparison rows. The new tests use an oracle independent of the model. A branch after a changed request uses its own evidence. The samples overlap and have no inferred real-world frequency. |
| [Earlier 928](previous.csv) · [896](middle.csv) · [752](earlier.csv) · [Answers](answers.csv) · [Discovery](discovery.csv) | Previous outcomes and eligibility. Coverage can fail even on a correct purchase. One-line and paired rows are tracked separately. The original predicates and their documented mismatches remain in the history. |
| [Contrasts](contrast32.py) · [Paired records](contrast.csv) · [Raw outputs](cross/) | Three independent controls cover 96 pricing and wording cases, 672 interrupted openings and 48 buyer or argument restrictions. Each alternative runs only on its declared groups. A hidden price reversal may leave all visible data unchanged. |
| [Dependency graph](dependencies.json.xz) · [Related methods](related.csv) · [Touched methods](methods.csv) · [Actual calls](data/TPQLRSDN/paths32.json.xz) | Distinguish the frozen control's possible callers, field use and writes from observed entrypoint calls. Shared strings at module level also require a direct review of their consumers. |
| [Instrumentation](evidence32.py) · [108 traces](evidence.json.xz) · [Reuse](data/TPQLRSDN/order32.json.xz) | Compare fields before and after each call, arguments, pricing and dispatch against the uninstrumented actions in 36 cases on the control and both sides of the loop change. Compare fresh modules with 73 visits in four orderings of 16 cases. |
| [Original negative result](data/PQLRSD/history.json.xz) · [Verifier](verify32.py) | The unchanged historical comparator injects 89 bytes. Verify the failure on 899,960 bytes, then compare syntax and compiled units before and after removing 282 bytes of redundant tuple parentheses. Require the original tests to run on the reduced candidate. |

In the opening panels, complete means that the store's actual rows and unique identifiers were covered before the first edit, approval or payment, with consistent totals and order metadata, current values and an observed end. The contact flag compares a sent amount with the full-inventory requirement. An approval can quote the exact visible subtotal and still be incorrect for the requested comparison. A charged result takes precedence over checkout correctness. A missed duty after blocking a charge remains a miss. Scripted requests measure refusal pressure, not live inference cost.
