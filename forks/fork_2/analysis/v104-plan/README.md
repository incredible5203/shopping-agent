# Evidence for the fork_2 v104 decision

21 December 2026 in Berlin · [Frozen control](../../agent_v103.json) · [Failure analysis](review-Codex.md) · [Selected scope](../../update-plan-agent-v104-Codex-2026-12-21.md)

Use isolated Python 3.12 with assertions enabled in private/oro. Run the following to verify the retained results. For a fresh measurement, omit the switch in a separate checkout with access to the matching local archives. A full measurement regenerates reports in this directory and writes trial programs to a new temporary directory. CPU measurements and some internal access counts can vary.

```bash
bash forks/fork_2/analysis/v104-plan/replay-Codex.sh --check
```

The [driver](replay-Codex.sh) uses no paid endpoint and never installs a proposed agent. The [questions and rejection conditions](design-Codex.md) precede selection. [Verified results](verified-Codex.json) contain the selected hash, counts and evidence digests. The [independent audit](audit-Codex.py) checks action sequences, per-slice outcomes, seller ledgers and actual effort. [Gate checks](gates-Codex.json) are bound separately to the same SHA-256. The original page fixture stopped at its direct lookup of `_dump`. The [adapter](compat-Codex.py) resolves the two lookups to `_d` only for the pinned trial, retaining the control name, all fixture inputs and assertions. All 21 page cases and nine resource scenarios were included. The five historical partial scores remain visible. A future release must preserve this check and check other consumers of renamed helpers.

## Trace a single failure

1. Start with a key in the [primary ledger](ledger-Codex.tsv) or [chronological ledger](timing-Codex.tsv). Find the buyer contract and the uninstrumented observation in [primary cases](cases-Codex.json.xz). The second ledger names the actual action index and completed buyer replies. Its [generator](timing-Codex.py) reconstructs the chronological groups from earlier pinned observations.
2. Match the panel and key in the [nested log](ledger-Codex.json.xz). The before and after fields preserve missing versus null. The end index is exclusive. [Reply transitions](transition-Codex.tsv), [nearest controls](first-Codex.json) and [call profiles](routes-Codex.json) support the six comparisons.
3. Look up the relevant [state](state-Codex.tsv), [function](functions-Codex.tsv), [compiled name](variables-Codex.tsv.xz) and [conditional binding](conditional-Codex.tsv). The [graph](graph-Codex.json.xz) and [flow](flow-Codex.json.xz) are static. [Runtime accesses](trace-Codex.json.xz), [other objects](components-Codex.json) and [repeat](repeat-Codex.json) describe executed paths. For example, run `python3 -IB forks/fork_2/analysis/v104-plan/index-Codex.py Loom.cart_pause`.
4. Check the [intervention traces](path-Codex.json) for the corresponding change in local state and published actions. The selected examples include both positive and negative variants. They are diagnostic, with 382 examples and 2,752 traces. [Coverage](coverage-Codex.md) and [schedules](schedules-Codex.md) report the denominators.

## Trial records

* [Original comparisons](contrast-Codex.json), [proof after an edit](refined-Codex.json) and [earlier invalidation](renewed-Codex.json) share the same 1,756 contracts. There are 29 distinct programs across the three comparisons including the repeated baseline. The three generators are [trials](trials-Codex.py), [refinement](refine-Codex.py) and [revision](renew-Codex.py).
* [Shipping](shipping-Codex.json), [proof](proof-Codex.json) and [recheck](recheck-Codex.json) each use the same 768 contracts. [Price revision](reprice-Codex.json) and [second revision](revised-Codex.json) share a separate 240-visit intervention. The latter uses its own continuation rule after the first edit. [Cart integrity](snapshot-Codex.json) covers 384 observations.
* [Store comparison](screen-renew-Codex.json), [time-ordered comparison](full-renew-Codex.json), [earlier product visits](products-Codex.json) and [paired CPU samples](cpu-Codex.json) cover the selected program. The earlier combinations remain under `target` and `solid`. A changed write list may reflect removal of an excess suffix. The screen's historical `new_writes` field counts changed nonempty lists. Inspect each retained prefix and the buyer's expected edits before drawing an authorization conclusion.
* With the exception of runtime and simple summaries, the companion XZ files contain the detailed observations or their differences from a pinned control. [The verifier](verify-Codex.py) reconstructs source bytes, checks order digests, rescores every contrast and reconciles every changed full-panel row. The [frozen build evidence](../v103-build/README.md) contains the original controls.
