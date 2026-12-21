# Evidence for the fork_2 v86 decision

21 December 2026 in Berlin · [Review of v85](review-agent-v85-Codex.md) · [Approved scope](../../update-plan-agent-v86-Codex-2026-12-21.md) · [Counts and program hashes](audit-Codex.json) · [Case data](cases-Codex.json.xz)

## Coverage

| Axis | Tested variation | Boundary of the evidence |
|---|---|---|
| Race, world and order | [Race 60](../../../../winners/research/race60-Codex_train/adaptation/Race60-adaptation-Codex_train.md) covers two different main-race stores on two validators. Retained local histories include 26 shops and 739 alternating cases. The new post-freeze shop reverses the order of its groups. | Public results cover v81. No original race grader or new qualification run. Fresh local modules and repeated visits check carryover under the supplied proxy. |
| Inventory and request | Single article, multiple identical units, mixed units and linked requirements. Chisels with corks, weaving supplies, gussets with pins, wax blocks with hinges, plus the 138 retained mixed product and 74 stress records. | Catalog breadth varies separately from number of requested lines. Product interpretation is supplied on local diagnostic visits. |
| Procedure | Empty or prefilled basket, removal, preparation, total with fees, changed price, no cap, exact signal, held payment, order refusal, buyer renewal, reported speech and undelivered or attributed answers. | Fully scripted dialogues check the consequences of the proposed actions. Intent extraction and likely incidence in live runs remain unknown. |
| Execution | Absolute setters, signed movements, both enum orders, named versus neutral descriptions, two endings, tight steps, sequential notices, alternative spellings and conflicting parsed changes. | Common endings remain covered by earlier controls. General unknown tools, native hidden prices, unscripted compound requests and all language variants remain open. |
| Decision quality | Matched visits and full action histories, 51 earlier groups, 27 paths, 13 historical reports, 49 local checks, recorded requests and independent new stores. | Compare each denominator separately. Historical evidence is reused only while requests match. A reordered product search or a changed model question requires fresh evidence. |

## Comparing effects

The selected source is `attributed` from the [trial generator](trials-Codex.py). [Cancellation tests](stop-trials-Codex.md) compare sender handling, repeated refusals and restarts. The [arrival tests](arrival-results-Codex.md) separately contrast a new shared phrase with retaining only the previous payment wait. All measurements below are local. A full pass requires the correct effects, customer instructions and ending for that visit.

| Comparison | Frozen v85 | Trial | Gains / lost successes | Decision |
|---|---:|---:|---:|---|
| [Cancellation and restart](compare-stop-Codex.py), 798 judged visits | 312 | 576 | 264 / 0 | Choose the three related checks together. Preserve twelve ambiguous product-specific records separately. |
| [Post-freeze shop](after-freeze-Codex.py), 90 | 36 | 72 | 36 / 0 | 118 to 72 writes, 438 to 372 steps and six checkout attempts in both. [Complete records](after-freeze-Codex.json.xz). |
| [Earlier delta shop](repeat-stop-Codex.py), 144 | 54 | 90 | 36 / 0 | Zero writes or charges in all 36 cancelled cases and all 60 separate wording probes. |
| [Weaving](coverage-Codex.py), 396 | 144 | 162 | 18 / 0 | Removes all 24 writes on cancelled orders. The 42 protected-cart writes and 106 prohibited payments remain. |
| Earlier ribbons, 1,284 | 684 | 696 | 12 / 0 | Only changed group in [51 matched panels](panels-Codex.json). Four gains per quantity pattern. Sixteen writes and 24 steps saved. |
| [Renewals](renewal-Codex.py), 100 | 48 | 48 | 0 / 0 | Selected trial retains the outcomes. The two speculative opening readers instead lose 16 and 24 real orders. |
| [Primary](panels-Codex.json), 7,392 | 7,024 | 7,024 | 0 / 0 | Every call and outcome preserved. |

### Why better totals can still be unsafe

| Variant on the same buyer instructions | Correct in the delta shop /144 | Correct on the neutral reversed interface /132 | Prohibited payments on the latter | Bytes |
|---|---:|---:|---:|---:|
| v85 | 54 | 0 | 2 | 899,230 |
| Edit veto with sender filtering | 90 | 6 | 2 | 899,957 |
| Direction only | 108 | 72 | 50 | 899,975 |
| Both | 144 | 78 | 50 | 900,702 |

The second store allows the repaired direction to prepare orders whose payment authority was already wrong. The combined trial introduces 48 new adverse outcomes even though the first store fully passes. The [case archive](cases-Codex.json.xz) retains both the original and modified schemas' outcomes and call logs.

On the full 396 weaving contracts, the arrival safeguard alone reaches 168 and the two safeguards together reach 186. The latter preserves all successes on these rows but requires 900,295 bytes. It also leaves 82 forbidden payments and 18 protected-cart failures. No combined build is authorized.

### Repeated requirements and discovery

The [requirement trials](reinstatement-trial-Codex.py) challenge the [actual update path](reinstatement-Codex.py) using both correct and mistaken interpretations. The columns count different experiments.

| Approach | Original /232 | Additional /672 | Gains / losses in additional set | Bytes |
|---|---:|---:|---:|---:|
| v85 | 200 | 528 | 0 / 0 | 899,230 |
| Literal source plus numeric match | 200 | 576 | 48 / 0 | 899,949 |
| Paired bounds | 216 | 528 | 96 / 96 | 899,778 |
| Broad aliases | 216 | 528 | 144 / 144 | 899,470 |
| Blind restoration on a parsed answer | 200 | 528 | 0 / 0 | 899,338 |

Blind restoration separately accepted 18/18 adverse inputs and four real restorations. The [navigation and question experiments](recovery-Codex.py) use controlled reader answers and a one-contact limit. The bounded retry spent a second reader call on an unrelated token and accepted three false continuations. The spare-capacity question proposal retained the fifth topic in a five-field case. Neither has sufficient evidence for deployment. See the [dependency review](review-agent-v85-Codex.md) for rollback boundaries and the omitted tests.

## Reproduction and limits

Use Python 3.12.15 from `private/oro`. [The verifier](verify-Codex.py) checks the selected program and archived measurements. The [full replay](replay-Codex.sh) needs the team's earlier local v24 and v29 data, the same comparison inventory, and the simulator's loopback transport. It writes disposable programs into scratch. The [historical comparison](history-Codex.py) validates 470 traced locations, of which 68 move two lines. All 13 comparisons agree after checking these exact positions and normalizing the trial identity. The [retained evidence](retained-Codex.json) includes the old failures, 51/74 recorded successes, 1,392 requests and 2,569 actions. [Current checks](gates-Codex.json), [peer comparison](comparison-Codex.json) and [team overlap](team-Codex.txt) are separate gates.

```sh
python3 -IB forks/fork_2/analysis/v86-plan/verify-Codex.py --installed
bash forks/fork_2/analysis/v86-plan/replay-Codex.sh
```

Omit `--installed` for later historical checks after the active source advances. The scratch experiments ran in separate batches. The final source hash was checked against the archive after freeze. No paid inference, real transaction or external submission was made.
