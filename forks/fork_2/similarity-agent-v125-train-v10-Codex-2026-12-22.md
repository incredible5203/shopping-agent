# Why the v125 rejection cannot be attributed to train v10

22 December 2026 in Berlin · [Measured data](analysis/v126-build/similarity-Codex.json) · [Local methodology](analysis/tools/source_similarity.py) · [Race 61 attribution](analysis/v111-plan/race61/review-Codex.md)

The [receipt for v97](../../notes/submissions/fork2-v97-emerald-hot2-2026-12-21/README.md) and the race record identify train v10 as fork_2 v97, backend version `06b296af-f6b6-7591-8000-8d46ad1f48d2`. The operator's v125 screenshot shows a successful local hash check, the same `emerald/hot2` and `train`, connected OpenRouter, then a static anti-cheating rejection. No new version, specific rule, similarity score or next submission time appears. The attempt does not establish a new train version.

| Archived source | Bytes | SHA-256 |
|---|---:|---|
| [v97](agent_v97.py) | 899,879 | `3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288` |
| [v125](agent_v125.py) | 899,989 | `b4ff9c7e3417fbc7cc66d1013094260904c4f965b5474e4798ae9e003c41953d` |

## What overlaps

| Local measure | Whole program | Conservative reachability from agent_main |
|---|---:|---:|
| Structural Jaccard | 75.33% | 75.74% |
| v97 structural patterns found in v125 | 86.89% | 87.18% |
| v125 structural patterns found in v97 | 84.99% | 85.23% |
| Long string word Jaccard | 94.54% | 95.14% |
| Identical normalized v125 functions of sufficient size | 789/1,214 | 789/1,214 |
| Long strings shared verbatim | 90/99 | 90/99 |

The structural index uses sets of 12 adjacent AST node types after normalization. The string index uses sets of seven adjacent words in literals of at least 200 characters. These can include non-prompt strings. Jaccard divides intersection by union. Containment uses only the named side as denominator. The function test admits at least 25 nodes and ignores identifier and literal changes. A separate name-matched census covers 1,253 old and 1,272 new functions and methods. It finds 346 unchanged trees, 471 with only normalized differences, 424 changed structures, 31 additions and 12 removals. Normalization can discard a meaningful constant change. Static name reachability can include unexecuted paths. Neither measure establishes equal behavior, an official threshold or a probability of rejection.

## Policy and corrective work

[ORO code requirements](https://oroagents.com/docs/miners/code-requirements) exclude earlier versions submitted on the same hotkey from the unpublished-work comparison. High overlap is consistent with the lineage. A different hotkey would be a different miner. The visible message does not identify any comparison with another miner. Local comparison sets do not include all other unpublished work.

The strongest specific concern is the separate rule against fixed unit and attribute lookup tables. Compare [v125 request recovery](agent_v125.py#L2876) and [numeric comparison](agent_v125.py#L11545) with v97. The former enumerates measurement symbols. The latter classifies and scales those symbols by fixed branches. The v111 and v112 work added quantity handling after the submitted baseline. The same risks remain at [v126 line 2899](agent_v126.py#L2899) and [line 11568](agent_v126.py#L11568). The issue is the fixed knowledge, independent of how it is encoded. The published rules also address identifier readability, copied material, task-specific content and phase-dependent behavior. These require their own review. No access to the backend rule hit is available.

Keep both archives unchanged. Hold deployment. Replace fixed knowledge with runtime facts scoped to the current product and buyer wording, verify any proposed equivalence and preserve uncertainty when proof is absent. Audit other decision shortcuts and identifier readability independently. Avoid mechanical edits for similarity and avoid uploading variants to diagnose the detector. Ask the operator for rule-level clarification through the official support channel if needed. No submission or paid call was made in this review.

Reproduce from the private repository with `python3 -IB forks/fork_2/analysis/tools/source_similarity.py forks/fork_2/agent_v97.py v125=forks/fork_2/agent_v125.py --json /tmp/train-v125-v97.json`. Compare the output with the linked data.
