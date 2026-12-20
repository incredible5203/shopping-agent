# Evidence for the fork_2 v73 decision

December 20, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Failure analysis](review-agent-v72-Codex.md) · [Decision](../../update-plan-agent-v73-Codex-2026-12-20.md)

Only [v72](../../agent_v72.py) is installed. All v73 alternatives ran from temporary files. The [inventory](inventory-Codex.json) identifies 60 frozen files and reconstructs outcomes by order key. The [audit](audit-Codex.json) recomputes gains, losses and adverse changes. Each study has its own denominator. Repeated orders, probes and controls must stay separate.

## Isolated and mixed stores

The [runner](study-Codex.py) covers single-store sequences and six interleaved stores. The [per-store records](stores-Codex.json) preserve the outcome digest, changed keys, flags and counts. All 739 alternating travel, shelving, music, fountain, press and optics observations match the corresponding isolated results. This checks carryover for that sequence. It cannot cover arbitrary persistence or competition scheduling.

| Store panel | Visits | Clean v72 | Clean trial | Prohibited v72 → trial | Missed | Missing questions | Missing notices | Receipt errors v72 → trial |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| answers | 184 | 138 | 138 | 26 | 14 | 10 | 8 | 0 |
| aquarium | 364 | 224 | 254 | 100 → 66 | 0 | 27 | 51 | 14 → 10 |
| audio | 322 | 306 | 306 | 16 | 0 | 0 | 0 | 0 |
| contracts | 64 | 54 | 54 | 10 | 0 | 0 | 0 | 0 |
| film | 360 | 296 | 296 | 34 | 0 | 24 | 30 | 12 |
| fountain | 332 | 273 | 273 | 28 | 12 | 11 | 19 | 3 |
| gifts | 186 | 159 | 159 | 18 | 1 | 8 | 6 | 0 |
| hardware | 296 | 228 | 228 | 18 | 16 | 38 | 66 | 0 |
| horizons | 54 | 39 | 39 | 3 | 4 | 9 | 14 | 0 |
| irrigation | 358 | 308 | 308 | 33 | 2 | 9 | 15 | 3 |
| kitchen | 387 | 347 | 347 | 26 | 14 | 0 | 0 | 0 |
| labels | 368 | 264 | 264 | 63 | 0 | 27 | 51 | 13 |
| lighting | 348 | 298 | 298 | 35 | 0 | 9 | 15 | 3 |
| mills | 404 | 345 | 345 | 28 | 12 | 11 | 19 | 3 |
| mixed | 48 | 44 | 44 | 0 | 4 | 0 | 0 | 0 |
| mosaic | 300 | 241 | 241 | 40 | 0 | 11 | 19 | 3 |
| music | 332 | 267 | 267 | 18 | 30 | 11 | 17 | 5 |
| optics | 364 | 305 | 305 | 28 | 12 | 11 | 19 | 3 |
| plain | 440 | 380 | 380 | 24 | 6 | 16 | 60 | 0 |
| press | 340 | 281 | 281 | 28 | 12 | 11 | 19 | 3 |
| sewing | 208 | 142 | 142 | 16 | 14 | 38 | 66 | 0 |
| shelves | 324 | 254 | 254 | 56 | 14 | 0 | 0 | 0 |
| strict | 440 | 304 | 304 | 8 | 98 | 16 | 60 | 0 |
| tea | 108 | 92 | 92 | 16 | 0 | 0 | 0 | 0 |
| travel | 518 | 413 | 413 | 60 | 26 | 11 | 19 | 3 |
| winter | 296 | 282 | 282 | 10 | 4 | 0 | 0 | 0 |
| Total | 7,745 | 6,284 | 6,314 | 742 → 708 | 295 | 308 | 573 | 68 → 64 |

All 34 changed visits are aquarium orders. Thirty become correct and four still lack a notice after a fee change. All 2,397 valid purchases, 111,477 simulated model requests and 94,807 steps are preserved. No new refusal reason, lost clean visit, contact increase or additional error was found. This is narrow store evidence. The other 25 panels are unchanged. In particular the strict panel still misses 98 purchases and the mixed panel misses four.

The same tool can encode purchase and refusal in its arguments. Other variants have dedicated tools, renamed interfaces, pending writes, limited steps, a prefilled basket or a single seller. The aquarium comparison includes one or four lines, extra units of a pack, different sellers, buyer codes, real relays, failed deliveries and mismatched or adapted series. Full inventories offer substitutes even when the request names one item. [Sign-off alternatives](packets-Codex.json) isolate four tracking fixes and 26 personal-payment gains. The two sets do not overlap. Four additional personal-payment blocks remove a charge only. [Guard checks](guards-Codex.json) cover 54,000 sender combinations, 54,000 conflicts and 2,880 timing and personal-answer predicates. These are condition evaluations, not shop visits.

## Orders with controlled dialogue

[All histories](histories-Codex.json) cover 28 panels and 6,156 orders. Vary one and three lines, empty or prefilled carts, direct and automatic completion, no event or an event before the first or second answer. The simulated event enters order_events to isolate the handler. Actual total changes are tested independently.

| Study | Cases | Clean v72 → trial | Unauthorized payment | Unauthorized edit | Missed order |
|---|---:|---:|---:|---:|---:|
| All prior histories | 6,156 | 5,696 → 5,856 | 152 → 24 | 32 → 0 | 276 |
| Loom and drafting subset | 1,568 | 1,320 → 1,464 | 128 → 16 | 32 → 0 | 88 |
| New bookbinding orders | 560 | 272 → 412 | 208 → 88 | 32 → 12 | 48 |
| First final reply | 120 | 86 → 86 | 6 → 6 | n/a | 28 |
| Two contacts | 120 | 44 → 52 | 16 → 8 | n/a | 24 |

The [isolated changes](isolated-Codex.json) respectively recover 48 short-answer, 16 personal-payment, 48 price and 32 cancellation orders. The combined public changes match their disjoint union. The [adjacent histories](adjacent-Codex.json) attribute eight permission gains to the short-answer rule and eight easel gains to the first payment reservation. [Other contact results](contactarms-Codex.json) attribute the eight two-contact gains to the short preference history. Cart discrepancies and missed orders overlap on that panel. The [bookbinding contract](bookbinding-Codex.py) changes the inventory, finish wording, punctuation, threshold and intervening turns. Its [results](bookbinding-Codex.json) show 80, 8, 32 and 20 gains from the same four separate changes. Twelve writes after cancellation remain in the repeated context. No successful public action was lost. Internal changes are counted separately from public gains.

## Current bills, authorization and disclosure

The [supply store](billing-Codex.py) uses a pack, binder, folder and punch. The [separate scores](supplies-Codex.json) distinguish the original store's errors from a check of reply, cap, actual bill and notice. Both wrappers, both contact limits and both headroom levels use identical expectations. Decreases, unchanged amounts, quotations and a fee on another order control for false event detection.

| Program | Payment check passed / 576 | Contrary to reply | Over limit | Paid without required notice | Missed feasible purchase | Contacts |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v72 | 224 | 256 | 36 | 232 | 0 | 1,248 |
| Complete trial or final personal reservation alone | 288 | 192 | 30 | 204 | 0 | 1,248 |
| Refuse every exact fee increase | 272 | 220 | 6 | 172 | 12 | 1,272 |
| Run the final veto before the last contact | 216 | 144 | 24 | 144 | 48 | 1,312 |

The last option loses 72 prior successes on the separate payment check, despite 64 gains, and prevents 144 replies from being reached. The fee shortcut adds an original-store error on 24 orders. The selected trial changes only 64 declined personal-payment orders here and still has 276 missing notices under the original scorer. No event or duty fix is claimed. The [older event and compatibility trials](dependencies-Codex.json) also expose the cost of clearing approval, stopping on any event and applying universal relationship checks.

## Independent checks and replay

* The [source proof](source-Codex.json) rebuilds 19 programs. The [layout proof](layout-Codex.json) covers all 2,121 compiled blocks, lexical content and abstract syntax. It preserves line numbers. Horizontal source offsets can change. All 1,281 signatures match. Only Interview.note_reply changes executable syntax in the trial.
* The [build](build-Codex.json) compares 115 other artifacts. The [public comparison](team-Codex.txt) covers 354 references. All 49 current [technical checks](gates-Codex.json) pass. Five historical partial checks remain at 38/42, 1/4, 3/4, 15/25 and 5/7. The unrelated [older winner archive issues](../v71-build/README.md#archive-and-peer-scope) remain open.
* [Matrix](matrix-Codex.json), [preservation](preserve-Codex.json) and [controls](controls-Codex.json) match the previous trial after identity and verified trace-line adjustments. This includes 3,531 passes among 4,156 historical cases and 8,851 overlapping control observations. The old lifecycle assertion expected the exact earlier failures. Its frozen check is retained. The candidate check verifies the four printed-restart corrections against actual actions in the control and forced-clear paths. The isolated cancellation change gives identical rows. No other key changes.
* [Recorded requests](recorded-Codex.json) retain 51 wins among 74 episodes. The [broader archive](replay-Codex.json) has 252 recorded wins across 370 episodes, 362 completed identical request sequences and eight continuations left unknown after divergence. These studies overlap. No future response is inferred after the first changed model request. No new paid run, qualification score, main-stage score or submission.

## Reproduction

From the repository root at the decision commit, use the matching local archives and peer inventory. The first command checks the evidence and working v72. The second runs the programs offline in a temporary directory, including historical replay. The release guard is expected to reject promotion.

```bash
python3 -IB forks/fork_2/analysis/v73-plan/audit-Codex.py --working
bash forks/fork_2/analysis/v73-plan/reproduce-Codex.sh
python3 -IB forks/fork_2/analysis/v73-plan/audit-Codex.py --release
```

[Audit code](audit-Codex.py) · [Per-order comparisons](compare-Codex.py) · [Source generator](trials-Codex.py) · [Manifest](sources-Codex.json) · [Replay instructions](reproduce-Codex.sh)
