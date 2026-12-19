# Offline tests for the fork_5 v24 decision · 19 December 2026

[Plan and trade-offs](../../update-plan-agent-v24-Codex-2026-12-19.md) · [Frozen control](../../agent_v23.json) · [Release checks](../v23/README.md) · [Protocol](protocol.md) · [Verification](verify24.py) · [Results and hashes](summary.json)

All inputs are private offline fixtures. The agents see a shopper request, tools and observations. Driver labels, intended outcomes, hidden charges and remote basket state stay outside the miner. The model scripts adapt to the current messages and actions. No response after a changed request is attributed to a provider. Unknown outcomes, adverse counterfactuals, withheld checkouts and terminal calls are distinct. A prepared call is evidence about that branch only.

## Where to look

| File | What it establishes |
| --- | --- |
| [Source and layout](core24.py) · [patches](variants24.py) | The three v23 paths must hash to the release. The token pass checks the AST and compiled code before applying a change. The faster generation path must reproduce the same bytes. Historical trace and negative-control drivers require three verbatim read-block assignments and one ambiguity assignment. Exploratory layouts lost those anchors. The final pass preserves all four without changing the historical tests. |
| [Original function graph](dependencies.json.xz) · [changes](methods.csv) · [run traces](data/BOSR/paths24.json.xz) | Static calls, callers, field access and mutation for the v23 control. The ledger lists the original span and observed callers for each changed method. Every new trace starts at `agent_main`. A call alone does not establish that every branch ran. |
| [Paired cases](coverage.csv) · [customer cases](answers.csv) · [candidate discovery](discovery.csv) | The 5,782 rows include the earlier 5,060 cases, 480 time-pressure cases, 40 independent wording cases and 202 new scripted runs. The 1,298 customer records and 1,344 discovery records overlap earlier tests. The ledgers must not be added as independent race samples. The first differing request index uses 1-based positions. Zero means no difference was recorded. |
| [Individual and joint trials](arms.csv) · [driver](trial24.py) | Compare final, isolated and interacting changes against the same frozen inputs. The 2,766 rows include negative controls. Check the fee and actual order columns even if the outcome label is unchanged. Calls, contacts and charged inference units are separate. |
| [Store scripts](cases24.py) · [responses](data/v23) · [trial](data/BOSR) | Two new pairs of categories, one and two lines, varied category order, fee permission, cursors, stock, exact and absent attribute evidence, linked edits and descriptions of replacement. The 48 receipt cells include repetitions of known receipt behavior under an alternative tool description and reversed display order. Delay tests separate action proposals from accepted writes. |
| [Detail and delayed evidence](challenge24.py) | Thirteen prepared property checks use a state captured from an actual question run and then vary evidence before `unspelled` and `field_issue`. Eight end-to-end sessions retain the old cart, expire its competitors after the initial comparison and offer an independent current query after 1, 3, 7 or 13 repeated proposals. The unchanging alternatives are in `delay`. |
| [Reused module](data/BOSR/order24.json.xz) · [control](data/v23/order24.json.xz) | Each of twelve isolated launches is compared with grouped, reversed, interleaved and uneven orders totaling 57. Reuse must reproduce the complete output. The previous sequences remain separate. This does not measure live concurrency. |
| [Historical gate](data/BOSR/history.json.xz) · [comparison](data/BOSR/compare.json.xz) | The earlier comparator retains the same seven strict matches, the differences on `earlier`, `edges` and `panel`, 1,079 downstream decisions and 64 changed predicates. The comparison pins 483 distinct peers. Refresh the actual repository gates during implementation. |

## Reproduce

Run from the root of the private repository at this decision commit. Use the existing offline data and earlier drivers. No service token is needed. The default commands compare against recorded evidence. `--record` regenerates the outputs in the analysis directory and belongs only in a deliberate new study.

```sh
Q=forks/fork_5/analysis/v24-plan
python3 -IBu forks/fork_5/analysis/v23/verify.py
python3 -IBu "$Q/variants24.py" B BO BOS BOSR
python3 -IBu "$Q/trial24.py" v23 scoped
python3 -IBu "$Q/trial24.py" BOSR
python3 -IBu "$Q/challenge24.py"
python3 -IBu "$Q/verify24.py"
```

`B` covers a billed continuation and final payment, `O` scopes a reply to search evidence, `S` handles a single result and `R` checks a declared whole-basket receipt. `BS`, `OS`, `BO` and `BOS` isolate interactions. The complete `BOSR` proposal repeats all 90 historical groups. `d` blocks every fee, `r` blocks only the read, `w` accepts the word “approve”, `b` ignores the numeric fee during dispatch, `a` collects every search result, `f` keeps the first result, `s` accepts any one-row list, `u` treats every single-line write as a replacement and `K` stops on the first repeated checkout obstacle. `K` is tested against v23. The outcome of a joint `K` build is unmeasured.

[Verification](verify24.py) checks full equality of earlier groups after the recorded metadata and line mapping, compares each changed case, and pins the historical release and trial bytes. The [manifest](summary.json) includes script, protocol, data and generated table hashes. Future changes to another fork can affect a fresh live inventory. There is no v24 release, paid evaluation or submission.
