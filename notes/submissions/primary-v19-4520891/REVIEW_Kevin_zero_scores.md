# Why free, win and mind scored zero in qualifying (Kevin)

| Agent | Slot | Submitted version UUID | Bytes | SHA-256 | Git |
|---|---|---|---:|---|---|
| free | single S0 "v19" | `06b15a8d-a3e6-7b9b-8000-30a38726712f` | 402,632 | `05d0da80be7d…` | `4520891` |
| win | multi M0 "v19" | `06b15a8f-5d86-7c97-8000-1191fc298807` | 418,296 | `b84e1d7dc3e2…` | `4520891` |
| mind | mixed X0 "v19" | `06b15a90-6e9f-76a1-8000-a4a644aeddb0` | 562,631 | `d8087fdaff96…` | `4520891` |

- **Inputs.** The team's [zero-score analysis](zero-score-analysis/README.md) and every raw platform record under `zero-score-analysis/raw/`: 6 QUALIFYING runs, 180 episode feedback records and 30 goal texts.
- **Independent work.** Offline probes against the exact submitted bytes and today's delivery `497a90f0`: [`kevin-probes/r16-497a90f0/forensics/`](../../review-evidence/kevin-probes/r16-497a90f0/forensics/), plus the family reviews' `live/` parts.
- **Limits.**
  - No network calls, paid inference or submissions were made.
  - The add, checkout and decline tools never appear in any trace, so their names and descriptions in our worlds are invented.
  - No model outputs or logs exist (`EVAL_LOGS_BUNDLE` returned 404).
- **Naming.** Today's delivery also calls its primaries "v19", but they are different bytes: today's S0 is `13ac3680…`. Two builds should never share one identity string.

---

## 1. Summary

- **The 0 is a failure to finish, not wrong purchases.** None of the 180 episodes contains a cart addition, purchase or decline. free and win made **no world call** in 58 of 60 episodes each; mind made 200 calls, then the run key ran out.
- **free and win were rejected at their first compile, twice, then returned quietly.** win made exactly 2 inference calls per episode, totalling 60 per run in 16 seconds with exit 0. free made 2.1. We reproduced that exact signature (2 calls, 0 steps) offline on real goals:
  - in multi, a checkout tool described with **"trolley"** instead of **"cart"**. The live cart tool really is `trolley_contents`;
  - a careful model emitting `complete:false`;
  - the three template sentences in every live goal (message limit, step limit, "Nothing found? Just say so") having no valid target in the prompt;
  - in single, omitting `questions_limit`, which fails 30 of 30 goals.

  Which of these fired live is unknown without logs.
- **A perfect compile would still have scored about zero.** These blockers sit after compile:
  - **"US cents" budgets against unitless prices:** every goal states a budget in "US cents", and listing prices are bare numbers. All six agents refuse to treat a bare number as "US cents", so no payable is ever proven. Single stops silently.
  - **"Cheapest" can't be proven:** search returns 4 rows plus a `further` cursor. No agent pages with it, and the top-k coverage rule forfeits all 9 of 30 cheapest tasks.
  - **Live indifference replies trigger withdrawal questions:** "Pick whichever you like, I won't be fussed." becomes a condition followed by a withdrawal question. Single and X0 reject all 7 live forms.
  - **"not a cent over"** (in essentially every goal) breaks multi's natural money answers.
  - **"Nothing found? Just say so" never declines.**
- **mind ran out of money.** The run key is shared by 30 concurrent episodes; the public validator defaults to `SANDBOX_MAX_WORKERS=30` and marks unfinished episodes `budget_exhausted` when the key is spent. X0 needs about $0.09 even for a successful episode, against a share of about $0.067. Nothing in any agent bounds run-level spend.
- **Today's delivery `497a90f0` changes none of these.** Every blocking function is syntactically unchanged, and on every live-shaped grid the current files behave exactly like the submitted bytes. Its own commit message defers the zero-score findings to the next plan.

## 2. The team's claims, checked against the raw data

| Claim | Verdict |
|---|---|
| Counts: zero-step episodes 58/58/34; world calls 3/6/200; inference calls 127/120/363; failures 0/0/20; cost $1.776/$0.100/$4.199; end reasons | **Verified exactly** |
| No cart, buy or decline in any of the 180 traces; `search_call_count` unreliable | **Verified** (it is 0 even in the 30 episodes that searched) |
| single: ~2 calls/episode, consistent with early compile trouble | **Verified, and understated.** An honest verbatim compile passes on the first call, so 2 calls with 0 steps means both the compile and its repair were rejected. Many rejections carry no reason, so the repair is blind. |
| single: `listings_set` decoding dependency | **Verified and strengthened.** A model path pointing at the list itself (`["listings_set"]`) finds 0 products. That reproduces both live search-only sequences. |
| multi: `complete=false` gives zero actions; omitted detail tools give search-only stops | **Verified on real goals.** An undecoded `listings_set` gives identical traces. |
| mind: the per-run cap, the no-preference withdrawal loop, a 35 KB planner, per-episode-only limits | **Verified.** The cap mechanism is confirmed in the public validator; the $2 figure is cited, not found locally. Of 15 live shopper replies, 12 were indifference, and 4 withdrawal questions followed. Even a correct no-preference label costs an extra confirmation message. |
| Not identified by the team | Unitless-price gates in all three; the trolley wording gate; no paging; "not a cent over"; the decline sentence; message-limit exhaustion by optional questions |

## 3. Root causes by agent

### free (single S0)

1. **Inferred: compile and repair both rejected, then `return []`** (submitted agent.py:5336–5341). These candidates are reproduced as fatal on real goals:
   - an omitted `questions_limit` leads to `unowned_financial_unit` (703, 2465–2525) on 30/30 goals;
   - the "Nothing found? Just say so" clause marked unresolved or given no target (858);
   - one narrative sentence left out of the clause list (862);
   - one changed apostrophe in a quote (851–856);
   - `complete:false` (627);
   - a paraphrased quote (645).

   The prompt itself steers toward several of these ("complete:false if unresolved", "never label an obligation context").
2. **Reproduced: the two search-only episodes,** from the `listings_set` fallback list (1512).
3. **Reproduced, deterministic even with perfect answers:**
   - a bare price under `money_unit "US cents"` gives no payable (1528–1533, 1981–1992), and a bare trolley total voids it again (1755, 2041–2043);
   - no paging, because the `further` cursor isn't a boolean (1646–1666), so "cheapest" never proves (2186);
   - the live indifference replies are rejected (0/7).

### win (multi M0)

1. **Reproduced: the compile gate** requires `complete` and no unresolved items (1968). The money gate passes only with the literal unit and a verbatim message-limit quote, and still fails 2 "I've got N US cents to spend" goals.
   - Two attempts end in a caught `ValueError` and `return []` (4037, 5427–5434), giving exactly 2 calls per episode.
   - A trolley-worded checkout tool fails both attempts with "variant cart membership needs matching quantity-less add and order contracts". It reproduces the live signature in the current files and in the submitted bytes.
2. **Reproduced: search-only traces,** from an undecoded `listings_set` (2528) or an omitted detail tool, then up to 3 refined searches (5032). M0 never sends the `token_token` continuation; Wesley finds the matching in-stock cotton sweatshirts on page 2.
3. **Latent after compile:**
   - the unitless price total (3056, 2590–2592);
   - cheapest and decline need an exhaustive-inventory statement (3380, 3341);
   - indifference replies stall it (3575, 3316);
   - "not a cent over" rejects natural money answers.

### mind (mixed X0)

1. **Confirmed: the run key was exhausted** at about $2.1, around 66 s in. 30 episodes plan concurrently, at about 6 calls each with ~55 KB requests (the planner system prompt alone is about 36 KB). The reported cost is summed but never used to stop (2548). The only limits are 80 calls per episode (6910) and a 270 s deadline (6809); the 60-s finish-up trigger (6840) never fires before key exhaustion.
2. **Reproduced: it cannot finish even when funded.**
   - Its own optional questions about randomised field names burn the 3 messages (4534–4620).
   - `aisle_name` is not recognised as a category (2117), so membership is never confirmed and add-to-cart is blocked (6652–6656).
   - Bare-number prices (6173–6176) and the cheapest coverage requirement also block it.
   - Only the literal "No preference." clears an indifferent reply (4113, 4340).

## 4. Cost against the shared run key

Observed cost per call comes from the live runs. Calls per episode come from offline scripted runs on live-shaped tasks; these are lower bounds, because the scripted model never retries.

| Agent | $/call (live) | Live calls/episode | Normal calls/episode | $/episode | Projected $/run (30) vs ~$2 |
|---|---:|---:|---|---|---|
| single (submitted S0) | 0.0140 | 2.1 | 10–11; 14–22 when it asks or stalls | 0.05–0.15 (≤0.31 stalled) | 1.6–4.6; 2.8–9.2 stalled |
| multi (submitted M0) | 0.0008 | 2.0 | ~8 | ~0.007 | ~0.20 |
| mixed (submitted/today X0) | 0.0116 | ~6 before exhaustion | 8 when it succeeds; 20–24 blocked or no-fit | 0.09 success; 0.23–0.29 blocked | 2.8 success; 6.9–8.7 blocked |
| mixed X1 (today) | — | — | 9 success; 16–18 blocked | 0.067–0.104; 0.13–0.21 | 2.0–3.1; 3.9–6.3 |

The share per episode is about $0.067 for a $2 cap, minus whatever the validator's shopper simulator spends on the same key. No agent has any run-level or dollar limit.

## 5. What this says about our earlier reviews

My round-11 review warned about three things:

- the all-or-nothing first compile;
- the public search shape being absent from tests;
- top-k forfeiting ranking tasks.

The live result confirms all three. But every round from 11 to 15, including mine, tested worlds shaped like the TF5/TF6 recordings. None tested:

- randomised tool and field names;
- unitless prices against a stated money unit;
- 650-character narrative goals with template sentences;
- a paging cursor;
- run-level cost.

Those are what zeroed this submission. Fifteen rounds of reply-semantics and money-wording work were real, but they did not touch the live entry path.

## 6. Recommendations before any resubmission

1. **Make a live-shaped acceptance gate part of every delivery.**
   - Use the released traces: randomised names, `listings_set`/`further`/`token_token`, unitless prices, the 30 real goals, and the 7 live indifference replies.
   - Run all six agents end to end on it, requiring finished episodes, not just safe stops.
   - Then run the official local test, which uses the practice world through the real validator and runtime (`docker compose run test`, after `git lfs pull` of `data/local-test/env-pack.tar.gz`). It needs an OpenRouter key and paid inference, so it is your decision.
2. **Make the first compile non-fatal and diagnosable.**
   - Never return before at least a safe search.
   - Handle the message limit, step limit and "Nothing found? Just say so" sentences natively.
   - Accept non-"cart" cart vocabulary.
   - Give the repair a concrete reason, and log the first failing stage for each episode.
3. **Decide two policies that currently cap the score.** Both are your decisions, because they relax standing AGENTS.md rules:
   - **Money unit:** when the world gives no unit field and the request states exactly one, treat bare prices as that unit.
   - **Top-k ranking:** with 9 of 30 tasks asking for the cheapest, and qualifying reportedly needing about 17 of 30 (Anthony), the current coverage rule nearly rules out qualifying. Paging with `further` within a bounded budget, then choosing the cheapest observed option, is the alternative.
4. **Budget spend per run.** Plan around $0.06 per episode using `usage.cost`, shrink X0's planner, stop asking optional questions the shopper never raised, accept natural indifference replies, and always send an explicit order or decline before the budget or deadline.
5. **Identity hygiene.** Give every build a unique identity, so a live result maps to exactly one set of bytes.

## 7. Concurrent reviews

[Wesley's zero-score review](REVIEW_Wesley_zero_scores.md) and [Anthony's](anthony-review.md) reach the same diagnosis independently:

- compile rejection before any action;
- post-compile blockers that hit all three agents;
- the spending cap for mind.

**Wesley adds:**

- the template-sentence prompt analysis;
- M0's missing `token_token` continuation, with the matching items on page 2.

**Anthony adds:**

- the qualifying threshold of about 0.55;
- matched one-change controls for each blocker.
