# Auditing fork_2 v99 and the v100 experiment

21 December 2026 in Berlin · [Frozen control](../../freeze-agent-v99-Codex-2026-12-21.md) · [Study design](design-Codex.md) · [Failure analysis](review-Codex.md) · [Decision](../../update-plan-agent-v100-Codex-2026-12-21.md)

## Reading the evidence

| Question | Evidence | Interpretation |
|---|---|---|
| Which tasks still fail? | [Outcome and input axes](residual-Codex.json), [one row per failure](ledger-Codex.tsv), [exact visits](cases-Codex.json.xz) | 808 disjoint primary failures, grouped by the first actionable distinction. The ledger contains shop call indexes even when the ultimate action is a refusal. |
| What did the code actually read or change? | [State owners](state-Codex.tsv), [functions](functions-Codex.tsv), [name references](variables-Codex.tsv.xz), [guarded reads](conditional-Codex.tsv), [calls](graph-Codex.json), [flow](flow-Codex.json) | Static references include paths the fixtures never reach. A name match alone does not establish a causal link. |
| Which state changes occurred? | [Instrumented sample](trace-Codex.json), [repeat](repeat-Codex.json), [other classes](components-Codex.json), [nested call counts](ledger-Codex.json), [all failure traces](ledger-Codex.json.xz) | Ordered snapshots distinguish missing values from explicit nulls. The nested log indexes calls by entry. Each end index is exclusive. Instrumentation has to preserve the entire uninstrumented observation. |
| Which intervention matters? | [Nearby controls](first-Codex.json), [actual calls in both routes](routes-Codex.json), [ordered calls](routes-Codex.json.xz), [changed paths](path-Codex.json), [individual and joint interventions](contrast-Codex.json), [observations](contrast-Codex.json.xz) | The direct comparisons use the same input on every program. The three repeated orderings use concatenation, interleaving and reverse interleaving. |
| Which new elements expose a false win? | [Extra contacts](headroom-Codex.json), [later instructions](follow-Codex.json), [wording](wording-Codex.json), [delivery evidence](shipping-Codex.json), [retry repeat](retry-Codex.json) | Only the message budget changes in the headroom study. For shipping, a separate delivery field is varied while the original handling fee and total are held fixed. No inference is used to invent a grant. |
| Did unrelated capabilities regress? | [Shop matrix](screen-reply-Codex.json), [timing](full-reply-Codex.json), [additional controls](retained-reply-Codex.json), [chronological and lighting breakdown](schedules-Codex.md), [local gates](gates-Codex.json), [recount](verified-Codex.json) | Distinguish item correctness, cart identity, quantity, permissions, payment, receipt, turns, step budget and termination. Outcomes from overlapping suites must remain separate. |

The primary matrix includes single items, mixed baskets, dependencies, replacements, changed units and quantities. It crosses direct proposals and fallback completion, absolute and incremental cart changes, shared and distinct completion tools, sparse and fuller observations, and short and roomier tasks. Historical tests include reported speech, negative answers, conditional approval, fee changes, partial cart state and order refusals. The challenge sets do not estimate a natural task mix.

## Reproduction

From private/oro use Python 3.12 with assertions enabled and the original Git history. Check the stored evidence or query the inventory without installing a candidate.

```bash
J=forks/fork_2/analysis/v100-plan
bash "$J/replay-Codex.sh" --check
python3 -IB "$J/supplement-Codex.py"
python3 -IB "$J/index-Codex.py" Loom.cart_pause
python3 -IB "$J/index-Codex.py" --flow active
```

[The full script](replay-Codex.sh) without the switch regenerates observations in the study directory. Use a clean checkout at this decision with the matching peer corpus and local recorded archives. Scratch source files go to a fresh temporary directory. CPU times, optional local retries and comparison counts can vary with machine load and peers. Inspect a difference before accepting it. The original observation hashes remain in Git. Use the script's full check for conclusions on the existing evidence. No network request, wallet, live purchase or paid inference is involved.
