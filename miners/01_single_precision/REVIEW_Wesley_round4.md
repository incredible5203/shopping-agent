# Fourth review of `single_precision` (independent rewrite `verification_fsm.v2`): Wesley

| | |
|---|---|
| Reviewed artifact | [`agent.py`](agent.py): 119,033 bytes, SHA-256 `d4c6b2e6…`, byte-identical to [`implementations/single_precision/agent.py`](../../implementations/single_precision/agent.py) |
| Commit reviewed | `1211214` "Rebuild specialist miners with independent execution engines" |
| Documents reviewed | [implementation README](../../implementations/single_precision/README.md), [independent-family-remediation.md](../../notes/independent-family-remediation.md), [wesley-round3-decisions.md](../../notes/wesley-round3-decisions.md), AGENTS.md |
| Date | 2026-12-03 |
| Method | Suite re-run (1,070 passed). A structural-independence analysis (§2). Offline probes that drive this file's `run_episode`/`agent_main` through a scripted proxy and a plain BM25 test world (search, view, ask, order, decline), with an **ideal** scripted model that always returns correct extractions, so every failure below is in the agent's own code. Key probes re-run to confirm. No network, no inference, no archived code execution. Nothing in the repository was changed except adding this file. |

---

## 1. Summary

- **Compliance:** this is a genuine rewrite (§2). Its structure overlaps about 3% with mixed and with multi.
- **Fixed since round 3:** model routing ignores the reference agent's `SANDBOX_MODEL` (round-3 M1); a 429 no longer drops the specialist; a 400 stays scoped to its task.
- **Plain flows work:** a named-kind purchase with "Yes.", "Yes, that's the one I want." or "Not a problem, go ahead" takes 7–8 steps. A free-text budget cut to 80 is applied, and an 80-credit item is bought after fresh approval.
- **New brittleness the old engine didn't have.** The agent now ends the episode, or never finishes, on ordinary variations of the world:
  - stock given as text, or a currency label that differs from the request (S1);
  - a purchase tool without a quantity parameter, or no detail tool (S2);
  - a message tool that says "buyer" or "client", or a read tool whose description mentions "buy" (S3);
  - any error observation (S4).
- **Cheapest and decline tasks still can't finish with ordinary search** (S5). In the public **suite-160** qualifying set (the current ORO-Bench 6 suite, recorded in `winners/research/public-request-taxonomy.json`), **all 30** requests carry a decline / "nothing found" rule and **9 of 30** ask for the cheapest.
- **Interaction defects:** the approval message never names the item, and a refusal isn't remembered. In one probe the agent bought an item the shopper had refused (S6). One unresolved answer blocks every finish (S7).
- **Recommended order:** S2–S4 first (crash paths), then S1, S6, S7, then the S5 decisions.

---

## 2. Compliance with ORO's code requirements

The governing rules, from ORO's public code-requirements page (oroagents.com/docs/miners/code-requirements, read 2026-12-03):

- Submissions are checked for **structural** similarity against other miners' agents.
- Each hotkey counts as a separate miner, **including hotkeys on the same coldkey**, and "submitting the same agent from multiple hotkeys" is flagged.
- An agent "must contain meaningfully different logic". Renaming, reordering, model or configuration changes and unreachable padding don't count.
- Code and prompts are checked separately.
- Unpublished work from another hotkey may not be reused.

[wesley-round3-decisions.md](../../notes/wesley-round3-decisions.md) set the right goal: genuinely independent implementations, not cosmetic edits tuned to a detector. I checked whether `1211214` meets that goal. I did not try to estimate or reduce any detector score.

| Check (read-only, nothing executed) | Result |
|---|---|
| Structural overlap. AST with every identifier, attribute name and literal normalised away, compared as 12-node shingles. | New single vs new multi: about **3%** containment each way. Each new agent vs the old shared engine (still in mixed): about **3–4%**. Calibration: the pre-rebuild single bundle vs mixed scores **100%**. |
| Whole functions with identical normalised structure (≥ 25 nodes) | Single ↔ mixed: 1 (`_decimal`-style parser). Multi ↔ mixed: 1 (token counter). Single ↔ multi: 0. The near-identical ones are a path helper, the approved-model fallback chain (the same policy, implemented twice) and the telemetry writer. |
| Prompts (string literals ≥ 200 characters) | Single ↔ multi: one shared run of 65 characters (a JSON-shape fragment). The 0.24 sequence ratio comes from common English, not copied passages. Single or multi ↔ mixed: about 0.09. |
| Archived winners and raw leaders (333 sources) | Highest structural containment of either new agent in any one of them: about **5%** (generic Python patterns). |
| Banned constructs | No `base64`/`binascii`/`codecs`/`zlib` imports, no `exec`/`eval`/`__import__`, no non-ASCII or bulk-renamed identifiers. The short names are ordinary loop and comparator variables. |
| Submission history | `miners/registry.json` records `submitted: false` for all three, so no earlier copy of the shared engine is live on another hotkey. |

**Conclusion:** the two replacements are independent rewrites, not disguised copies. Mixed is now the only file carrying the old engine, and it no longer overlaps structurally with the other two. My shingle metric is not ORO's detector, and ORO publishes no threshold, so this is evidence, not clearance. Keep the decision record's rule: don't iterate submissions against the detector.

---
## 3. Weak points of `single_precision`, ranked

Line numbers refer to this `agent.py`. "Probe" means verified offline with the ideal scripted model. "Code" means found by reading only.

### S1. Ordinary record shapes make every product unbuyable
**Critical · probe**

- Stock passes only as a bool or a number (`:957-963`). Anything else is "unknown" forever.
- Price needs a currency string that literally equals the compiled `money_unit`. There is no default and no equivalence (`total` `:1008-1019`, `convert` `:737-751`).

Probe `probe1b`: one red widget at 45 against a 100-credit budget. The baseline is bought. Each of these variants ends unfinished after 2 steps:

- stock as the text `"in stock"`;
- the stock field absent;
- `availability: "in_stock"`;
- no currency field;
- `"credit"` vs `"credits"`;
- `"US cents"` vs `"cents"`.

All 30 suite-160 requests state budgets in "US cents" and talk about stock in words ("on the shelf", "backorder"). That makes text stock and unit-label variants likely in real worlds. This is an inference: no real catalog was available.

**Fix:**

- Let the observe extraction return a quoted, typed `in_stock` boolean read from availability text.
- When a record has no currency field, use the request's money unit.
- Accept a unit equivalence only when it is quoted from the request or the record. Never use a fixed table.

### S2. Common purchase-tool shapes crash at the moment of purchase
**Critical · probe**

- **An `order(id)` tool with no quantity parameter.** `arguments()` raises at `:1780` (through `:487-494`) after approval was already obtained (probe `probe11a`, `ValueError`). The upstream validator test world has exactly this shape: `buy` takes only `id`, "Order one listing and finish." (`public/oro/subnet/tests/world_pack_fixture.py:79-82`).
- **`add_to_cart` plus an argument-less `checkout()`.** A single cart line always takes the id/quantity branch (`:1778-1781`) and raises after the item is already in the cart (probe `probe12`).
- **No detail tool.** Finishing needs one (`:1743`), and search rows are stored only as summaries (`:603-605`). The episode stops after 1 step (probe `probe11b`). The upstream fixture world has no detail tool either.

**Fix:**

- Omit unbound slots when the quantity is 1.
- Use `arguments(tool)` once the cart is known.
- When no detail tool exists, treat full search records as the listing (or re-validate through search).

### S3. Keyword classification of tool effects aborts or blocks episodes
**Critical · probe**

`effect()` (`:516-535`) and `send()` (`:542-547`) re-classify tools from name and description words:

- A message tool whose text lacks "shopper", "customer" or "user" raises on its first message. Examples: "Send a message to the buyer…", "Ask a clarifying question.", "Talk to the client." (probe `probe11c`).
- A read tool whose text mentions buy, purchase or checkout is treated as terminal. "Search for products you can buy." runs **0 steps**; a detail tool "…before you purchase it" crashes (probe `probe11d`).

**Fix:** trust the compiled role, checked against the schema. Treat only the compiled buy and decline tools as terminal. Never raise here: refuse that one action and re-plan.

### S4. Any error observation ends the episode
**Critical · probe**

`send()` raises on `observation.error` (`:574-578`), and the exception is only caught at the top (`:1926`).

- Probe `probe8a`: one stale search hit returns an error on view, and the episode stops unfinished.
- Probe `probe8g`: a refused message stops the episode the same way.
- Probe `probe14`: the opening ID collection (`:1841-1851`) takes **any** `id` key. An opening such as `{"store":{"id":"store-7"}}` is inspected as a product, errors, and ends the episode after 1 step.

**Fix:**

- Record the error against that action or listing and continue.
- Collect opening IDs only from product-shaped records (a title or the requested fields present).

### S5. Cheapest and decline tasks can't finish with ordinary search
**Critical in effect · probe**

- **Cheapest.** `global` defaults to True and is never defined in the extraction protocol (`:1182-1186`). Coverage can't be proven with BM25 search (`:759-761`). Coverage also requires the search query to equal the item kind exactly (`:795-798`), so even a guaranteed enumeration tool queried with "red widget" never covers the kind "widget".
  - Probe `probe4`, where the cheapest is `w2` at 30: `global` True or omitted → unfinished. `global: false` → buys `w2`, which is correct.
- **Decline.** The single-item decline path uses `check()`, which ignores the budget (`:1794-1802`). This is a plain bug.
  - Probe `probe4b`, **even with a guaranteed enumeration tool**: infeasible on colour alone → decline. "All red widgets cost more than the 30-credit budget" → unfinished.
- In ordinary BM25 worlds, neither path is reachable.

**Fix:**

1. Add the budget and total check to the single-item decline path (bug fix).
2. Define `global` in the protocol, defaulting to item scope unless the request says "cheapest in the store". Compare kind and query as membership, not string equality.
3. Make a team decision about an observed-scope finish for cheapest and decline after bounded search effort. Under the scoring rule, a non-finish is a certain 0 on those 9 + 30 suite-160 task shapes. Kevin's records reject best-evidence finishing as a deadline fallback, so this needs an explicit choice.

### S6. The approval message never names the item, and a refusal is forgotten
**High · probe**

Unless membership is unknown, the agent sends the compile-time text, for example "May I place the order for this item?" (`:1256-1273`).

- After "No, not that one.", it re-proposes the same item with identical text. In probe `probe8` (case c, `max_steps=12`), the next scripted "Yes." **bought the refused item `w1`**.
- If the shopper asks "Which item?", the same message is sent 25 times until the steps run out (probe `probe9`).

**Fix:**

- When the wording isn't fixed by the request, always generate it with title, ID, quantity and total.
- On a "no", mark that line as rejected and choose another candidate, or ask what to change.
- Cap identical re-asks at one.

### S7. One unresolved answer blocks every finish for the rest of the episode
**High · probe**

Any entry in `self.pending` blocks both buy (`:1764`) and decline (`:1791`). `ask` never re-asks (`:1416`), and `recover_pending` clears an entry only on a yes (`:1498-1506`).

| Probe | Situation | Result |
|---|---|---|
| `probe13` | An ambiguous membership answer about `w1` | Unfinished, although a valid `w2` exists |
| `probe2` (2C) | The shopper rejects a proposed budget change: "No, keep it at 100." | The agent never buys |
| `probe2` (2D) | A budget change without a unit, confirmed by the shopper | Still rejected (`:1366`) |

**Fix:**

- Scope pending entries to the listing or requirement they concern.
- Drop a change the shopper rejects.
- Default a missing revision unit to the request's money unit.

### S8. A conditional-word regex overrides the interpreter
**High · probe**

`:1343` applies a keyword guard after the model's interpretation. With an ideal model and question limit 3, each of these ends unfinished (probe `probe10`):

- "Yes, go ahead and order it. Let me know if anything comes up!"
- "Sounds good, but…"
- "I'd be happy if it arrives this week"

**Fix:** use the interpreter's structured `conditions`. Keep the regex only as a trigger to ask the interpreter again, never as a veto.

### S9. Hidden needs are lost, or asked about in a random order
**High · probe**

- **Hedged answers are dropped.** The keyword filter (`:1361`) rejects them, and the clarify step records no pending entry (`:1586-1594`). "I'd prefer blue if possible." and "Blue please, but keep it under budget." both lead to buying **red** (probe `probe3`, a wrong finish).
- **"Yes, I do."** in reply to "do you have a requirement for X?" gets no follow-up question; the wrong router was bought (probe `probe7`).
- **"5 V" vs "5V"** is a hard string failure and is never re-interpreted (probe `probe7`). Suite-160's first public request asks for an input voltage of exactly "5V".
- **Field choice depends on the hash seed.** With flat records, the question targets `id`/`title`/`price` in an order set by `PYTHONHASHSEED` (`:1554`, `:1574`). Seeds 1, 4 and 5 bought the wrong item (`probe7_seeds`).

**Fix:**

- Ask "What X do you need?" and list the observed values.
- Re-interpret existing listings when a condition is added.
- Exclude identity, price and stock fields from hidden-need questions.
- Order candidate fields deterministically, by how well they separate the candidates.

### S10. Re-reading a product erases answers the shopper already gave
**Medium · probe**

The default bindings (for example `in_stock`) and the model's bindings disagree, so each re-read bumps the revision twice (`:630-633`). Membership and value answers are keyed by revision (`:950`, `:953`). Probe `probe5b`, stock key "stock", question limit 1: the membership answer is erased and the task ends unfinished.

**Fix:** key answers to the listing and the fields that matter, not to a global revision counter. Unify the binding sources.

### S11. Message length and raw JSON in questions
**Medium · probe**

- A 137-character title plus a UUID makes the joint approval 238 characters and the membership question 216. Against a 200-character limit, the approval path stops **silently**, and the membership path emits a diagnostic and stops (probe `probe5`).
- Recovery questions send raw condition JSON to the shopper (`:1486-1489`).

**Fix:** fall back to a truncated title or an ID-only wording. Never send JSON to the shopper.

### S12. Specialist suppression and request-shape scope
**Medium · probe**

- A single 503 or 502 on **any** call, even a Haiku observe, permanently disables Sonnet (`:184-188`, `:263-264`; probe `probe6`). Round-3 M3 is fixed for 429s only.
- The request "shape" is the task name (`:209`), so two 400s on one observe request disable all later observe extraction.

**Fix:** count only billed successful responses without a cost as unknown cost. Scope a 400 to the payload shape, not the task name.

### S13. Low-severity items
- **Environment retries.** An environment step that fails twice ends the episode (`:555-582`), although the upstream session replays an identical step safely. Allow the three deliveries the decision record specifies.
- **Uncaught exception.** `decimal.Overflow` escapes `agent_main`: the except tuple at `:1926` lacks `ArithmeticError` (probe `probe8d`, with an extreme price).
- **Unguarded constructor.** The state machine is constructed outside the `try` (`:1923`, code reading).

---

## 4. Verified working (probe)

- **Plain purchases.** A named-kind purchase completes with "Yes.", "Yes, that's the one I want." and "Not a problem, go ahead":
  - with approval: 8 steps, 2 questions, 11–12 model calls;
  - with one question and a required approval: 7 steps, 1 question; the optional question is correctly skipped.
- **Budget revision.** "Actually my budget is now 80 credits." is applied, the 90-credit item is refused, and the 80-credit item is bought after fresh approval. With an ideal model, "Do not lower my budget to 80" changes nothing, and "Blue, please." buys blue.
- **Routing.** `SANDBOX_MODEL` is ignored. " openrouter " and "OpenRouter" are accepted. A 429 is harmless, and a 400 stays scoped.
- **Budgets.** `max_steps` 6, 8 and 12 finish. With a simulated 20 s per model call, a task finishes at 220 s with 11 calls.

## 5. Order of fixes for this agent

1. Crash and abort paths: S2, S3, S4, and S13's uncaught exception.
2. Record shapes (S1).
3. Approval identity and refusal memory (S6); pending scope (S7); the conditional regex (S8).
4. Decline budget bug (S5 item 1), the `global` definition and kind-query matching (S5 item 2).
5. Hidden needs (S9) and revision churn (S10).
6. Question length and JSON (S11); routing (S12).
7. The S5 observed-scope decision, then a practice run with telemetry.

---
## Appendix: evidence and method

- **Suite.** `pytest -q tests` → **1,070 passed**. `implementations/*/agent.py` are byte-identical to `miners/01_*` and `miners/02_*`. `miners/03_mixed_adaptive/agent.py` is byte-identical to `9fff25e`. All three `baselines/v1/agent.py` keep their recorded SHA-256 values.
- **Independence analysis.**
  - Python `ast`, with every identifier, attribute name and literal normalised.
  - 12-node shingle containment and Jaccard.
  - Whole-function matches of at least 25 nodes (exact, and ≥ 0.85 sequence ratio).
  - Prompt comparison of string literals of at least 200 characters.
  - Calibrated with the pre-rebuild single bundle, which scores 1.0 against mixed.
  - Scanned against 333 archived winner and raw-leader sources.
  - Read-only throughout; no source was executed.
- **Single and multi probes.** Run through scripted proxies against the actual files.
  - The plain world has BM25 top-10 search with no total, a view tool, a message tool, buy and decline.
  - The scripted model returns ideal, grounded extractions unless a probe says otherwise, so the failures are in agent code, not model quality.
  - The probes do not measure real model interpretation, latency or live scores.
- **Upstream evidence cited.**
  - `public/oro/src/search_engine/worlds.py:213-237`: BM25 top-k search, with no total or continuation.
  - `public/oro/subnet/tests/world_pack_fixture.py:79-82`: the test world's tools `find(query)`, `ask(text)` "Message the shopper; the reply is the result." and `buy(id)` "Order one listing and finish.", with no detail tool and no quantity parameter.
  - `private/oro/winners/research/public-request-taxonomy.json` (from `raw/suite-160-problems.json`): all 30 public suite-160 requests state budgets in "US cents", mention stock wording and carry a decline / "nothing found" rule; 9 of 30 have a cheapest objective.
- **Probe scripts.** The scripts are not committed. Each finding states the inputs and the observed result, which is enough to turn it into a regression test.
