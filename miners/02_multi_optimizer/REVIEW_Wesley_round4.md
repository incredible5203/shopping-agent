# Fourth review of `multi_optimizer` (independent rewrite `constraint_table.v2`): Wesley

| | |
|---|---|
| Reviewed artifact | [`agent.py`](agent.py): 116,147 bytes, SHA-256 `787bf830…`, byte-identical to [`implementations/multi_optimizer/agent.py`](../../implementations/multi_optimizer/agent.py) |
| Commit reviewed | `1211214` "Rebuild specialist miners with independent execution engines" |
| Documents reviewed | [implementation README](../../implementations/multi_optimizer/README.md), [independent-family-remediation.md](../../notes/independent-family-remediation.md), [wesley-round3-decisions.md](../../notes/wesley-round3-decisions.md), AGENTS.md |
| Date | 2026-12-03 |
| Method | Suite re-run (1,070 passed). A structural-independence analysis (§2). Offline probes that drive this file's `run_episode`/`agent_main` through a scripted proxy and a plain test world (BM25 top-10 search with no total, view, message returning `{"reply": text}`, buy, decline), with scripted model outputs. Key probes re-run to confirm. No network, no inference, no archived code execution. Nothing in the repository was changed except adding this file. |

---

## 1. Summary

- **Compliance:** this is a genuine rewrite (§2). Its structure overlaps about 3% with mixed and with single.
- **MO2 is fixed.** Rivals that are worse or tied are pruned without membership questions. A better rival, a better tie-breaker or an unknown competitive cost still blocks. A lower final total beats a lower unit price.
- **Also working:** plain purchases with free-text "Yes." replies, the free-text budget cut to 80, joint same-seller baskets with a lines-based buy tool, and the 4,096 bound.
- **This family's purpose still can't finish with ordinary tools** (O1, O2). Cheapest and best requests stop with most steps unused, even after viewing the cheapest product. Declines are unreachable. In the public **suite-160** set, 9 of 30 requests ask for the cheapest, and all 30 carry a decline rule.
- **New brittleness, with wrong-purchase and abort risks:**
  - The shopper-message tool is recognised by a description regex, which **rejects upstream's own fixture wording** "Message the shopper; the reply is the result." (O3).
  - A "No" to approval re-sends the same approval until the steps run out (O4).
  - A conditional reply wrapped in a JSON object **bypasses the "but/if" guard and buys** (O12).
  - One failed model call ends the episode, and compilation has one chance (O9).
  - Only compile-time searches ever run (O10).
- **Recommended order:** O3, O9 and O8 first (abort paths), then O4, O12, O5 and O7. Then O10 and O6. Then the O1/O2 decision.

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
## 3. Weak points of `multi_optimizer`, ranked

Line numbers refer to this `agent.py`. "Probe" means verified offline with scripted model outputs. "Code" means found by reading only.

### O1. Cheapest and best requests never finish with ordinary search
**Critical in effect · probe**

`best_basket` returns "complete relevant inventory is not established" unless all of these hold (`:655-664`, `:695`, `:1186`):

- the search tool's description contains an enumeration promise such as "returns all" or "entire catalog";
- it contains none of `bm25`, `top`, `ranked`, `relevant` or `at most`;
- the response has an integer total, a boolean `has_more` and matching IDs.

When that fails, `choose_acquisition` returns False and the run stops (`:1840-1842`).

| Probe | Situation | Result |
|---|---|---|
| P1.1–P1.3 | a=20, b=10, c=30; "Buy the cheapest red widget"; the cheapest (`b`) was viewed | Stopped after 4–6 steps, **24+ steps unused**, no purchase |
| P4.2 | Two-item cheapest total | All 20 hits viewed in 22 steps, then stopped |
| P1.4 | A hypothetical full-catalogue tool | Buys `b` in 6 steps |

The upstream search backend is BM25 top-k with no total (`public/oro/src/search_engine/worlds.py:213-237`), so an ordinary world never supplies that promise.

**Fix:** this is a policy decision (see the single review's S5). After a bounded search effort with query variants (O10), either buy the best verified candidate among the observed scope and record it as an observed-scope optimum, or keep refusing. Refusing makes every suite-160 "cheapest" task a certain 0 in ordinary worlds.

### O2. Decline is unreachable with ordinary tools
**Critical in effect · probe**

Decline requires `infeasible`, and that requires complete inventory (`:1177-1179`, `:1817`). These probes all end "no verified feasible basket" with no decline:

- P6.1: every item is over budget.
- P6.2: only carrying cases exist.
- P6.3: no hits match.
- P5.b: the budget was lowered to 80, and only a 90-credit item exists.

**Fix:** same decision as O1. If observed-scope decisions are accepted, decline once the bounded searches are exhausted, nothing is pending, and every member fails a hard condition.

### O3. Whether a tool can message the shopper is decided by a description regex
**High · probe and upstream fixture**

A tool counts as a shopper-message tool only if its description matches `send|ask|tell|contact|reply … shopper|customer|user` (`:425-426`, validated at `:398` and `:1362`). Upstream's own test world describes its tool as "Message the shopper; the reply is the result." (`public/oro/subnet/tests/world_pack_fixture.py:81`), which doesn't match. "Chat with the shopper." and "Talk to the customer…" don't match either.

Probe P9.5:

- With an approval duty: the compiled request is rejected, and **0 steps** run.
- Without one: the episode aborts with `ValueError` at the first question.

**Fix:** trust the compiled `message` role, checked against the schema (one string argument). Reject it only when the tool is terminal or changes the cart.

### O4. Approval replies loop or stop the episode
**High · probe**

`ask()` returns `answer is not None or request_revision > 0` (`:1537`). A "No" therefore counts as handled, and the caller simply asks the same approval again (`:1793-1803`).

| Probe | Reply | Result |
|---|---|---|
| P9.1 | "No, do not buy it." | The identical approval was sent **23 times** until the steps ran out (29 steps) |
| P11.2 | After a budget revision, "Hmm, which colour is that one?" | Looped 25 times |
| P9.2 | Before any revision, a counter-question ("Which widget is that…?") | The run ends with 23 steps unused |

**Fix:**

- Count attempts per proposal.
- On "no", exclude that candidate (or ask what to change) and choose again.
- Answer a counter-question once, with the product title and price, then stop re-asking.

### O5. A requirement the shopper adds, when it isn't already represented, blocks forever
**High · probe**

`revise` accepts only budget, an existing predicate or quantity (`:1205-1224`). Anything else stays pending, and pending blocks every purchase (`:1158`). The confirm-then-revise step swallows the failure (`:1499-1503`).

- P8.2: the agent then sent "Please confirm the change to new requirement: material: null" and stopped.
- P8.3: a `predicate:material` revision confirmed with "Yes." is still stuck.

**Fix:** allow adding a new predicate on a field observed on the item's listings, with the shopper's quote as provenance. Invalidate dependent approval and ranking.

### O6. Hidden-need questions are weak
**High · probe**

- At most **one** automatic question, about the alphabetically first field that differs across viewed products (`:1678-1694`).
- With 2 questions allowed and an approval required, it asks **none**, because of the `allowance > reserved + 1` check (`:1681`).
- P8.1 (hidden need: steel): it asked about brand, then bought the plastic widget, a wrong finish. With a limit of 2 it asked nothing.

The upstream scoring counts a missed hidden need as a failure.

**Fix:**

- Ask one open "Any other must-haves for this?" question first.
- Rank fields by how well they separate the remaining candidates.
- Change the check to `allowance > reserved`.

### O7. Cart-based worlds break
**High · probe**

| Probe | Situation | Result |
|---|---|---|
| P4b.3 | Two items, a checkout tool that takes no arguments | Cart built correctly, then stopped: "purchase schema cannot represent exact basket" (`:464-470`) |
| P4b.4 | Cart rows without a `quantity` field | `view_cart` called repeatedly until the step limit (`:621-623`, `:1627-1631`) |
| P4b.5 | Approval required `before_cart` | Deadlock at step 5: "required actual cart cannot be established" (`:1624`, `:1774-1778`) |

**Fix:**

- When an argument-less checkout follows a verified cart, purchase the verified cart.
- Default a missing quantity to 1 only when the tool contract says one row equals one unit; otherwise ask the model once.
- Order the approval before or after the cart according to the procedure, not a fixed rule.

### O8. Environment errors are not recovered
**High · probe**

- P9.4: a buy that returns `{"error": …}` with `finished=false` makes the run return, leaving the task unfinished (`:1815-1816`; decline is the same at `:1838`).
- P9.8: a single view error resets the whole store (`:632-646`) and re-runs the searches. Search plus view(a) repeated 14 times, using 28 steps, with no finish.

**Fix:** record the error against that action. Retry the identical envelope only for transport failures. Continue with the other candidates.

### O9. One failed model call ends the episode, and compilation gets one chance
**High · probe**

- **Compilation has no retry.** Compiled output that fails validation is not retried, and each of these gave **0 steps** (P9.6; `:332-339`, `:349`):
  - `complete:false` for a soft preference;
  - a double space in the budget quote;
  - "Widget" vs "widget".
- **Malformed model replies abort.** A reply object of `{"reply":"yes"}` raises `AttributeError`, and `revisions:null` raises `TypeError` (P9.7; `:1455`, `:1463`).
- **A failed product read aborts.** A 503, or a 400, on both attempts of one product read aborts at step 2 (P7.5, P7.7; `:1548` has no handling).

**Fix:**

- Give compilation one repair retry that includes the validation error.
- Type-check every model field.
- Treat a failed product read or reply interpretation as "unknown" and continue.

### O10. No new search queries after compilation
**High · probe**

Only the searches produced at compile time ever run (`:1752-1760`). P10.2: twelve accessories outrank the real widget at k=10, so the agent viewed 10 accessories and stopped with 19 steps left.

**Fix:** allow a bounded number of follow-up queries built from the request and observed vocabulary (for example, the kind phrase without qualifiers, or a qualifier-only query). They also feed O1 if observed-scope decisions are adopted.

### O11. Specialist suppression and request-shape scope
**Medium · probe**

- One 503 counts as "transport unknown" and disables Sonnet for the rest of the episode (`:187`, `:1322-1323`). In P7.3 the later approval interpretation went to Haiku. A 429 behaves correctly (P7.4).
- The request "shape" is just the purpose (`:1285`), so one content-specific 400 sends every later product read to Luna (P7.6).

**Fix:** same as the single review's S12.

### O12. The "but/if" guard on approval replies only checks bare strings
**Medium, but it can cause a wrong purchase · probe**

The guard at `:1489` runs only when the reply is a plain string.

- P8.4a: the reply `{"reply":"Yes, but only if it costs under 50 credits."}`, a 60-credit item, and a model that answers "yes" → **bought**.
- P8.4b: the same text as a bare string → blocked.

**Fix:** unwrap the reply text before applying any guard. Better, rely on the interpreter's structured conditions (see the single review's S8).

### O13. Product-dependent required messages are sent too early
**Medium · probe**

A required message that depends on the chosen product is sent at step 1 with its fixed text. P8.5: "I picked a widget." was sent before the first search (`:1722-1742`).

**Fix:** schedule such duties after selection, according to their declared dependency.

### O14. The approval question is raw JSON
**Medium · probe**

The approval reads `May I buy [{"id":"a","item":"1","quantity":1,"sku":""}] for 30 credits?` (`:1800`), with no title. That invites the counter-questions that trigger O4.

**Fix:** write the title, quantity and total in words.

### O15. Wasted steps and calls
**Low · probe**

- The selected product is re-viewed before **and** after approval (product `a` viewed 3 times in P3).
- An unresolved preference question is repeated word for word.
- A membership question is asked about a rival whose price is unknown, which can't unblock anything (P2.e).
- The two Sonnet attempts are spent on optional preference questions instead of approval.
- Rejecting a wrongly extracted revision is left to the model alone. In P5.d, a model that read "lower my budget to 80" from "Do not lower my budget to 80" had it applied.

---

## 4. Verified working (probe)

- **MO2 pruning**, in a full-catalogue world:
  - worse or tied rivals are pruned without questions;
  - a better rival or a better tie-breaker triggers a membership question;
  - an unknown rival price blocks the purchase;
  - with a lowest-final-total objective, the lower total wins over the lower unit price (P2.a–f).
- **Plain purchases.** Approval replies "Yes.", "Yes, that's the one I want.", "Not a problem, go ahead" and "Sure, go for it." all lead to a purchase. With question limit 1 plus approval: 8 steps, 1 question, 7 model calls (P3).
- **Budget revision.** Lowering to 80 refuses the 90-credit item and buys the 78-credit one after fresh approval (P5.a). A correct model reading of "Do not lower my budget to 80" changes nothing (P5.c).
- **Baskets.** Same-seller coupling and the joint cheapest total work with a lines-based buy tool (P11.1). The 4,096 bound returns "unknown" rather than a false proof (P4.5).
- **Other shapes.** The single-item cart flow, product-plus-SKU variants, and `max_steps` 6–12 with or without approval all complete (P4b.2, P10.1, P9.3).
- **Routing.** `SANDBOX_MODEL` is ignored; a first-call 503 falls back to Luna; a 400 on product reads leaves compilation and reply interpretation alone (P7.1, P7.3, P7.6). No exception escaped `agent_main` in any probe.

## 5. Order of fixes for this agent

1. Abort paths: O3, O9 and O8.
2. Approval and reply handling: O4, O12 and O14.
3. Revisions: O5.
4. Cart shapes: O7.
5. Retrieval and hidden needs: O10 and O6.
6. Routing: O11, plus the O13 and O15 clean-ups.
7. The O1/O2 observed-scope decision, then a practice run with telemetry.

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
