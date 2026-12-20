# Evidence for the fork_5 v37 decision · 20 December 2026

[Decision](../../update-plan-agent-v37-Codex-2026-12-20.md) · [Frozen control](../../agent_v36.json) · [Coverage design](protocol.md) · [Checks and input hashes](summary.json)

The frozen release is v36. Trials transform its bytes in memory. All catalogues, customer responses, model replies, reviewer objections and costs are scripted. After a change the model driver uses the new history. Private targets are used only for scoring. The groups deliberately repeat and overlap observations. Counts do not predict a production success rate, model cost, race result or a response from the backend. No paid calls, submissions, practice-world runs or execution of downloaded agents were involved.

## Reproduction

Run at the decision commit inside the private repository with Python 3.12 and assertions enabled. Use the same frozen, source and distribution files. The final command alone verifies the stored comparisons and reconstructs the summary in memory. The other commands replay the original drivers without overwriting expectations.

```sh
P=forks/fork_5/analysis/v36
Q=forks/fork_5/analysis/v37-plan
python3 -IBu "$P/verify.py"
python3 -IBu "$Q/trial37.py" v36 scoped
python3 -IBu "$Q/trial37.py" XPSF XPSO
python3 -IBu "$Q/contrast37.py"
python3 -IBu "$Q/extra37.py"
python3 -IBu "$Q/evidence37.py"
python3 -IBu "$Q/verify37.py"
```

| Evidence | Contents |
| --- | --- |
| [Control and layout](core37.py) · [Alternatives](variants37.py) · [Schedule](trial37.py) | X checks an equivalent spelling of literals. P recognizes a sole acceptable seller, S validates a consistent merchant-name suffix, O excludes integer zero stock under the existing conditions. [XPSO](data/XPSO/) is selected. [XPSF](data/XPSF/) is the rejected first pilot. Each has 225 records including 219 inherited groups. |
| [Store drivers](stores37.py) · [v36](data/v36/) · [1,336 focused comparisons](decisions.csv) | Move the uncertainty between roles and rows, change seller wording, introduce partial and stale evidence and vary correction delay. There are 1,224 distinct evidence keys across the two observed histories and target. A key need not identify a unique world. |
| [16,682 paired records](coverage.csv) · [102 groups](residuals.csv) · [25,746 alternative comparisons](arms.csv) | Compare actual orders, contacts, actions, first request difference and ending. A first change index of zero means no detected difference. Other indices start at one. Use the drivers' own outcome labels without summing across overlapping groups. |
| [Prior 1,312](previous.csv) · [Earlier 1,312](middle.csv) · [796](earlier.csv) · [1,298 buyer answers](answers.csv) · [1,344 discovery records](discovery.csv) | Only the earlier multiword seller cases change behavior among the inherited groups. Eight wrong orders become correct and eight become missed. Trace line changes are checked separately. |
| [Other products and reviews](contrast37.py) · [Hidden facts and stock](extra37.py) · [6,664 comparisons](contrast.csv) · [Full responses](cross/) | Separately compare 320 single-page, 320 two-page, 240 review, 256 hidden and stock, and 100 delayed review cases. [Checks](supplement37.py) count changes between different wrong items and missed same-basket reviews. Rejected controls must demonstrate the expected losses. |
| [Trace collector](evidence37.py) · [126 instrumented episodes](evidence.json.xz) · [Selected entrypoint paths](data/XPSO/paths37.json.xz) | 42 instrumented cases each on v36, XPSF and XPSO. Entry tracing uses `turn_open` as a control to retain the partial search that never reaches the changed function. The other 15 paths exercise all four observed callers. The [sequence record](data/XPSO/order37.json.xz) compares 73 shared-module visits against isolated episodes. |
| [All dependencies](dependencies.json.xz) · [116 related entries](related.csv) · [Changed method](methods.csv) | Static v36 lines, callers, shared fields, mutations and observed entrypoint calls. [Verifier](verify37.py) checks the freeze, physical replay hashes, layout, declared observations and extra peer snapshot alongside actual outcomes. |

The summary pins 554 inputs. It omits its own digest and this guide. Peer comparisons preserve the release inventory and add a separate snapshot of the changed distribution. The build will need fresh live inventories. The earlier historical mismatches in `earlier`, `edges` and `panel` remain documented.
