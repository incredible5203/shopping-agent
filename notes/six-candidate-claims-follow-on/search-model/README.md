# Synthetic search-strategy model

Decision support for the search item of the
[Claims-informed follow-on plan](../../six-candidate-claims-follow-on-plan.md#a4-search-semantics-and-query-authoring).
This is a **synthetic cost model**. It does not measure any miner, live store
or Claims itself, and its rates are not race-score estimates. Read the outputs
as a comparison between query strategies under identical assumptions.

## What it models

- **Catalogue.** 1,500 listings over eight product nouns and three attributes.
  A title shows each attribute value with probability 0.55. Every attribute
  value is indexed for search. A value is indexed under a different spelling
  with probability 0.12, and such a listing still fits.
- **Store search engines.**
  - `AND/id`: rows that hold every query word, in id order.
  - `OR-union/id`: rows that hold any query word, in id order.
  - `ranked`: OR retrieval ranked by matched-word weight (BM25-like), ties in
    id order.

  All three use five rows per page and reach only the first 50 rows. Each
  returns a total count.
- **Requests.**
  - T1: one value.
  - T2: two values.
  - T3: a same-field OR plus one value.
  - T4: one value plus one excluded (NOT) value.
  - T5: cheapest with one value.
  - T6: grouped OR, `(a AND b) OR (c AND d)`.

  One to three fits are planted so every task is satisfiable.
- **Agent.**
  - Every search page and every product opening costs one step, within a
    budget of 16 or 10 steps.
  - Rows are screened by title only. Fully visible candidates are opened at
    once and the rest are opened later.
  - The screening and opening policy is the same for every strategy.
- **Strategies.**
  - `N`: our current code fallback. It searches the item noun alone, then one
    request value as the whole query.
  - `F0`: a flat query of all values, including the NOT words.
  - `F1`: the same flat query with the NOT words removed.
  - `S`: query rules only.
  - `P`: query rules plus one conditional probe. **This is the selected
    option.**
  - `C`: query rules plus an unconditional probe, as Claims does.
  - `R1`/`R2`: a build-time prior from the previous race (AND or OR),
    verified during the episode.
  - `D`: the semantics are declared by the tool, which is the upper bound.

  Mode inference uses count pairs, page id order and a position-wise comparison
  of first-page ids, so a ranked store is not mistaken for an id-ordered union.

## Reproduce

```
python3 -I search_model.py 150 16 > results-budget16.txt
python3 -I search_model.py 150 10 > results-budget10.txt
```

The seed is fixed. Two runs under different `PYTHONHASHSEED` values gave
identical output. Each budget takes about two and a half minutes.

| File | SHA-256 |
|---|---|
| `search_model.py` | `58f1999f64e4aef2999cc0b70ac26315b5d26462fe4ca905a796fe3065ca05bc` |
| `results-budget16.txt` | `b7886aec21c709d5a7f636a00f66e3b828f98cee4f9c56f752acfbca6acc2ea2` |
| `results-budget10.txt` | `17ead7e31ab200c26c844201437fa1f798a2672a0c47379f482032f1b6ef02e6` |

## Known limits

- The mix of live search engines and the real page, reach and title
  parameters are unknown.
- Multi-value tasks in an `OR-union/id` store stay hard for every strategy,
  because the 50-row reach truncates any single-word result.
- `R2` reaches 63% on T2 in that store (budget 16). Treat this as an artefact
  of how the model rereads pages, not as an advantage of the prior.
- The `R1` losses in the `ranked` store partly come from verifying the prior
  after the ladder has finished reading. A real implementation can check
  earlier. That would narrow the loss but cannot remove the cost of acting on
  a wrong prior.
