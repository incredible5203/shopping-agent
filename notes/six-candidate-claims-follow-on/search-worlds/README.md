# Draft paired search-mode worlds (Claims follow-on A.4)

Harness-only draft for the acceptance cases in
[A.4](../../six-candidate-claims-follow-on-plan.md#a4-search-semantics-and-query-authoring).
It was prepared during the R17 review under the user's decision 6 of December 7
and changes no miner source and no frozen R17 file. Anthony reviews it and
adopts it when the follow-on starts.

## Why it is outside `tests/`

The R16/R17 source gates collect the entire tests directory. Keeping the draft
here leaves those gates and their inventories unchanged. To adopt it, move
`search_mode_worlds.py` into `tests/`; it then finds `r16_live_worlds.py` next to
itself. Turn the checks in `check_search_mode_worlds.py` into a pytest module.

## What it provides

`SearchModeWorld(task_id, engine=..., index=..., declare=..., reach=..., unread=..., every_word_arg=..., distractors=..., **LiveWorld kwargs)`
subclasses the shared R16 `LiveWorld`. It keeps the goal, catalogue, shopper,
terminal tools and oracle (`judge`), and changes only `find_goods`:

| Option | Values |
|---|---|
| `engine` | `all_words`: the R16 control. `all_words_id`: Claims' measured "ladder". `any_word_id`: Claims' measured "single". `ranked`: BM25-like, ties in catalogue order, as in the upstream default. |
| `index` | `titles`: name, aisle and brand, as in R16. `facts`: additionally the listing's fact values, so condition values are searchable. |
| `declare` | `engine`: an honest description of the configured semantics. `plain` or `opaque`: undeclared. |
| `reach` | Only the first N matches can be paged; `count_count` still counts every match. |
| `unread` | A regex of words the engine ignores, such as model codes. |
| `every_word_arg` | Adds a declared boolean `every_word` that requires every word. |
| `distractors` | Listings from other public goals' aisles. Every third one carries the target's first constrained value. They are never eligible. |

Helpers:

- `paired_worlds(task_id, ...)` builds one world per engine and asserts that the
  catalogue fingerprints are identical.
- `query_audit(world)` reports first-page searches, continuation pages, words
  per query, single-word queries, queries holding an excluded (`ne`) literal,
  and queries merging `one_of` alternatives.
- Each world records `search_log` with the step, query, words read, the
  `every_word` flag, token, total, rows and error.

Labels: engines, reach and unread words are `ASSUMED`; descriptions and
distractors are `INVENTED`. None of these are observed race contracts.

## Self-check

```
python3 -I check_search_mode_worlds.py
```

On December 7 all 20 checks passed against the then-current
`tests/r16_live_worlds.py`. The checks cover:

- parity with the frozen R16 world (tools, observations, oracle offers);
- engine semantics on one shared catalogue;
- reach;
- unread words;
- the declared `every_word` argument;
- the audit helper;
- determinism.

The script runs no miner and no model.

## Known limits

- A continuation token is bound to the query text only. A token from an
  `every_word=false` search is accepted with `every_word=true`; the R16 token
  scheme is unchanged on purpose.
- Catalogues are the small R16 goal catalogues plus distractors. Large or
  changing counts, and a cheapest fit beyond the reach, need dedicated
  catalogues when the acceptance tests are written.
