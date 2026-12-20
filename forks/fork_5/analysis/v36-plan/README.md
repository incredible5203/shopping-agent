# Evidence for the fork_5 v36 decision · 20 December 2026

[Decision](../../update-plan-agent-v36-Codex-2026-12-20.md) · [Frozen control](../../agent_v35.json) · [Design](protocol.md) · [Verified inputs and summaries](summary.json)

The frozen release is v35. The v36 candidates exist in memory only. Store drivers compare the reference order, actual payment, edits, questions and terminal action separately. Each diverging model request receives a scripted reply on its own history. These are deliberately concentrated tests with repeated and overlapping cases. They cannot estimate live points, latency, buyer responses or inference costs. No paid inference, submission, practice world or execution of downloaded agents was involved.

## Reproduction

Run in the private repository at the decision commit with Python 3.12 and assertions enabled. Use the same frozen, source and distribution files. The checks use the peer hashes from the release. The last command also works on its own to verify the recorded comparisons and regenerate the summary in memory.

```sh
P=forks/fork_5/analysis/v35
Q=forks/fork_5/analysis/v36-plan
python3 -IBu "$P/verify.py"
python3 -IBu "$Q/trial36.py" v35 scoped
python3 -IBu "$Q/trial36.py" HGNFWSA
python3 -IBu "$Q/contrast36.py" v35 HGNFWSA HGNFWS HGNI HGNB HGNSA HGNFW
python3 -IBu "$Q/influence36.py" v35 HGNFWSA HGND F
python3 -IBu "$Q/evidence36.py"
python3 -IBu "$Q/verify36.py"
```

| Evidence | What to check |
| --- | --- |
| [Control](core36.py) · [Alternatives](variants36.py) · [Schedule](trial36.py) | H reuses the limit expression, G shares a refusal branch, N shares tool description matching, F binds the original text to the merged value, W admits additional price words, S checks a required seller and A recognizes competing merchant labels. [HGNFWSA](data/HGNFWSA/) is selected. |
| [Store driver](stores36.py) · [Frozen answers](data/v35/) · [1,312 comparisons](decisions.csv) | The four panels separate seller evidence, wording, ambiguous data and planner reaction. There are 1,296 distinct evidence keys. The key hashes both observed histories and the recorded target. It is not a count of independent worlds. |
| [15,346 paired records](coverage.csv) · [98 groups](residuals.csv) · [29,034 comparisons](arms.csv) | Charges, state, questions, receipts and cart actions use the earlier drivers' own outcome definitions. A zero first-request index denotes no detected difference. Other indices start at one. Rows are matched by panel and case. |
| [1,312 previous](previous.csv) · [796](middle.csv) · [664](earlier.csv) · [1,298 buyer answers](answers.csv) · [1,344 discovery records](discovery.csv) | The immediately preceding three focused sets and the separate buyer interpretation and discovery schedules preserve their results. The 360 explicit and two 240-case declarative v35 supplements appear in the alternatives table. |
| [Additional stores and votes](contrast36.py) · [5,280 comparisons](contrast.csv) · [Full histories](cross/) | Six alternatives across 320 one-page, 320 two-page and 240 reviewer cases. Count changes from a wrong order to another wrong order even though both status labels say wrong. A hold can be an explicit refusal or a complete no-match result. |
| [Field collisions](spelling36.py) · [Cross-store replay](influence36.py) · [Original diagnostic](../v35-plan/carry.json) | Recreate the old spelling loss without changing its expectation. Compare a true join, an unrelated literal, a copy and a JSON round trip. Three actual question histories isolate the change to the third model request. The final actions stay the same. |
| [Branch observations](evidence36.py) · [68 traces](evidence.json.xz) · [18 entrypoint traces](data/HGNFWSA/paths36.json.xz) | Trace ranking, vetoes and actual choices. Cross-check against uninstrumented actions. Each side also runs 16 isolated episodes and 73 visits in four orderings through the same module. |
| [Functions and fields](dependencies.json.xz) · [115 related entries](related.csv) · [Seven changed methods](methods.csv) | The frozen static graph covers 1,137 functions and 529 fields. The new helper and six other changed functions were reached through `agent_main`. A potential edge alone does not demonstrate a decision. |
| [Checks](verify36.py) · [Supplementary checks](supplement36.py) · [Function map](related36.py) · [Observed callers](ledger36.py) | Match all 207 inherited reference digests before comparison. Check new and inherited outcomes, earlier trace changes, source identity, order dependence, hidden truth, costs, power to reject unsafe alternatives and peer equivalence. The [summary](summary.json) hashes the machine inputs, scripts, protocol and generated tables. |

The old `carry35` diagnostic deliberately expects a difference. The new replay records the same raw observations for both implementations. The verifier first checks the original difference against the frozen digest and then requires equal tables in the selected variant. `paths29` through `paths34` differ only in observed source positions. `paths35` and `evidence35` also observe two extra calls to the shared description helper. The verifier checks the caller and all remaining event sequences. These internal calls are independent of the model request totals.
