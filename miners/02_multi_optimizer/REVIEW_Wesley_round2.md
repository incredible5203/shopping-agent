# Second review of `multi_optimizer` after `6280bf1`: Wesley

| | |
|---|---|
| Reviewed artifact | [`agent.py`](agent.py): 261,659 bytes, SHA-256 `694a83c7…3095` (matches [registry.json](registry.json) and `notes/offline-validation.json`) |
| Commits reviewed | `7235cee` (assessment of my reply) and `6280bf1` (implementation) |
| Limits documents | [README.md](README.md), [wesley-remediation.md](../../notes/wesley-remediation.md), [wesley-reply-assessment.md](../../notes/wesley-reply-assessment.md) |
| Date | 2026-12-03 |
| Method | I read `decision_support.py` and the changed guard, revision and authority code in `mining_runtime.py`. I re-ran the suite (657 passed). I ran offline probes on **all three shipped bundles** under plain-world conditions: a named product kind, no tool `evidence_contract`, and free-text shopper replies. One control (MO2) ran in a certificate world. No network, no inference, no archived code execution. Nothing in the repository was changed except adding this file. |

Section numbers 4–6 and the appendix are shared by the three family reviews. Sections 1–3 are specific to this family.

---

## 1. Summary

- **The objective model is now right.** Unit price vs payable total, item vs basket scope, the bounded joint search (4,096 combinations), real ties and Pareto, and pruning only with supported bounds all hold. The 120-vs-80 basket and the A1 counterexamples are fixed.
- **In a plain world this agent can't finish any cheapest or best request** (§4, V4). An optimum needs a tool-certified coverage record that ordinary tools never provide, even after every hit has been opened and its membership confirmed. That is this family's whole purpose.
- **Weak points for this family:**
  - **MO1:** no plain-world optimum.
  - **MO2 (a logic defect):** in a certificate world too, every opened competitor needs its own membership question, even when its price already loses. The probe needed 4 questions for 3 dominated competitors.
  - **MO3:** the questions and steps per comparison multiply with the 4-product sample.
  - **MO4:** search hits are pending across items.
- **Main proposals:** fix MO2 first (small and deterministic). Then add the observed-exhaustion optimum from §4.

---

## 2. Where the limits documentation understates the effect for this family

| Stated limit | What it means for optimisation tasks |
|---|---|
| "A plain-tool world can … retain … an unresolved global optimum" | **No** cheapest or best purchase is possible in any plain world (V4). |
| "Pending competitors are pruned only by a supported proof that they cannot improve" | Correct for unknown *objective values*. But a competitor whose opened price is known and worse still blocks through unresolved *membership* (MO2). |
| "Named-kind membership uses actual authority or a fresh runtime-authored shopper confirmation" | Each opened competitor costs one question, and the reply must be exactly `yes`. A 4-product sample against a 3-question limit is infeasible (MO2, MO3). |
| "Joint basket optimization … after scoped inventory checks" | Each item needs certified coverage, and hits from any item's search are pending for every item (MO4). |

---

## 3. Weak points specific to `multi_optimizer`

### MO1. No optimum in a plain world
**Critical · verified (V4)**

`optimum()` requires `coverage()`, and `coverage()` requires a tool-declared certificate (`decision_support.py:354-372`, `:400-426`). The probe ran a cheapest request with a complete search (total 2, `has_more:false`), both hits opened, both red and both memberships confirmed. Buying the cheaper one was refused with `an optimum needs scoped observed inventory coverage`.

**Solution:** observed-exhaustion optimum (§4), requiring all of the following:

1. a query for the requested kind with no added constraint terms, paginated until `has_more:false` or the reported total is reached;
2. every discovered hit for the item opened (or, under a supported T1 suffix bound, skipped);
3. the selected line wins on the declared objective, with real ties and Pareto preserved;
4. for payable totals, every competitive line has complete current cost evidence.

Record the decision as tier "observed exhaustion" in telemetry. Keep T1 certificates as the preferred path, and keep the joint-basket 4,096 bound.

**Acceptance:**

- 2 hits, `has_more:false`, both opened, cheapest red → buy the cheaper one.
- An unopened third hit → refused.
- A query that adds constraint terms → refused.

### MO2. Dominated competitors still need membership confirmation
**High · logic defect · verified in a certificate world**

`optimum()` first calls `pending_ids(..., selected=line, proof=proof)`. That function only skips a competitor through a certified suffix `price_bound` (`decision_support.py:340-352`). An opened competitor with a **known, higher** price but unresolved membership is still pending.

Probe: a certified search of four widgets `a`–`d` at 90/95/100/105, with `a` selected. The buy was refused until all four memberships were confirmed, which took 4 questions against a limit of 3. Membership of a candidate that can't improve the objective can't change the optimum. This is the W7 principle, applied to membership.

**Solution:** in `pending_ids`, when a `selected` line is given, skip any opened competitor whose ranking values are current, comparable and **strictly worse** than the selected line's. Use the same check as `rank(selected=…)`, including lexicographic order and a requested tie-breaker. Keep such competitors pending in the eligibility view, as W7 requires.

**Acceptance:** the probe above buys `a` after 1 membership confirmation, or after the approval under X2. A competitor at 85 with unresolved membership still blocks.

### MO3. Questions and steps multiply per comparison
**High · verified (V1, V2b, MO2)**

The sample target is 4 opened products. Under the current rules each passing competitor costs a membership question. In quote-required worlds each also needs a quote step. With the usual 2–3 questions and a required approval, the comparison phase consumes the budget meant for hidden needs, or exceeds it.

**Solution:**

1. Apply MO2, so only competitors that could still win need membership.
2. Apply X2, so the approval of the chosen listing confirms its membership.
3. When several undominated competitors need confirmation, ask one batched question that lists them, and parse each named listing in the reply through X3.
4. Request quotes only for competitors whose unit-price lower bound could still win. That bound must come from a supported bound, never a list price (Kevin's correction).

### MO4. Search hits are pending across items
**Medium · code reading (X9)**

In multi-item tasks, item B's search hits become pending for item A's optimum, and the joint basket needs certified coverage for every item. Scope discovered hits to the item they were searched for (X9) before adding observed exhaustion for baskets.

### Order for this family

1. MO2 (deterministic fix).
2. X2 and X3.
3. MO1 observed-exhaustion optimum, including payable totals.
4. MO3 batching and quote targeting.
5. MO4/X9.
6. X8 realistic fixtures alongside each.

---

## 4. The central design issue: correct in certificate worlds, unable to finish in plain ones

[notes/wesley-remediation.md](../../notes/wesley-remediation.md) states the limit clearly. **"Ordinary live tools may provide none of these extensions … A plain-tool world can therefore retain unknown membership/coverage or an unresolved global optimum."** What it doesn't spell out is how much of the task space that covers.

I call a world "plain" when its tools carry no `evidence_contract` and the shopper replies in free text. As far as we know, that describes every live world. The miner guide shows ordinary OpenAI-format tools, and the archived winner parses free-text shopper replies with regexes. In a plain world, the shipped bundles behave as follows. All rows are verified on all three bundles (Appendix, probes V1–V8).

| Task situation | What the agent can do in a plain world | Probe |
|---|---|---|
| Any purchase of a named kind ("red widget") | Only after a membership question whose whole reply is exactly `yes` (or `{"value":"yes"}`). "Yes." and "Yes, that's the one I want." stay unresolved. | V1 |
| The same, with a question limit that only covers the required approval | **Never**: the membership question is refused, because approval questions are reserved | V2b |
| A message tool whose schema has `maxLength` 200 | **Never**: the membership question is silently not generated | V2 |
| Any decline | **Never**: coverage needs a certificate, even after every hit has been opened and fails | V3 |
| Any cheapest or best request | **Never**: same reason, even with every hit opened and its membership confirmed | V4 |
| The shopper changes the budget ("Actually my budget is now 80 credits.") | **Never finishes** once the planner reports it: the pending rule revision only clears with structured authority | V5 |
| The shopper revises a value in free text ("Blue, please.") | Refused. Only a reply that is exactly `blue` revises it. | V6 |
| Shopper wording and listing value overlap ("black" vs "Jet Black") | Unknown permanently: value resolution needs structured authority, and no question path exists | V7 |
| A hidden need on a field no opened product has ("waterproof") | **Neither buy nor decline**: the whole requirement plan stays unresolved | V8 |

The miner guide scores **1 only for a fully correct finish; anything else is 0, with no partial credit**. "Did not finish" and "finished wrongly" therefore score the same. Holding back a finish is only worth something if a better-supported finish can still happen in the same episode, for example after an affordable question. When no certificate can ever arrive, the current gates turn these task classes into a guaranteed 0. A best-evidence finish there has positive expected score.

### Proposed fix: evidence tiers plus a plain-world mode

This doesn't relax any hard constraint (AGENTS.md). Hard constraints on observed fields, stock, budget, quantity, current cost and procedures stay deterministic and mandatory. What changes is the **standard of evidence** for semantic relations, coverage and optimality when certificates can't exist.

| Tier | Source | Used for |
|---|---|---|
| T1, certified | A tool `evidence_contract` certificate or a structured shopper or contract record (current code) | Everything, as now |
| T2, confirmed | A fresh shopper reply that the reply classifier (X3) reads as affirmative or negative. Approval of an exact listing also confirms that listing's membership (X2). | Membership, value meaning, field binding, revisions |
| T3, observed and judged | Planner judgement that cites current opened evidence (title, category, description, attribute quote), with no contradicting evidence recorded | Membership, value meaning and field binding, only when no T2 question is affordable within the reserves, or in the finish phase |
| Observed exhaustion (coverage without a certificate) | A broad query for the requested kind, paginated until `has_more:false` or the reported total is reached. Every discovered hit for the item is opened, or excluded by opened detail or a T2/T3 membership decision. | Decline and optimum, as soon as it is reached, or in the finish phase |

**Capability detection.** If no tool declares `evidence_contract`, switch to plain-world mode. Drop the certificate protocol text from the planner prompt (see X7) and enable the T2, T3 and observed-exhaustion paths.

**Telemetry.** Record the tier of every terminal decision, so that a practice run measures how accurate each tier is before anyone tunes it.

Whether to adopt T3 is a team decision, because it changes a stance Kevin took deliberately. The argument for it is the scoring rule above.

---

## 5. Weak points shared by all three agents

### X1. Plain-world capability gap
**Critical · new in `6280bf1` · verified (V3–V8)**

Coverage, hard exclusion, price bounds, structured revisions, rule updates, value resolutions and binding authority all read either a tool-declared certificate (`decision_support.py:43-58`) or a shopper or contract source that decodes to a dict (`mining_runtime.py:401-412`). Free-text replies never decode to a dict. So in a plain world every decline, every optimum and every structured revision is unreachable. The README "limits" paragraphs list this as "may remain unresolved", which understates a guaranteed 0 for those task classes.

**Solution:** §4. Add the consequence table to each family README as well, so the limit is stated in terms of task classes.

### X2. Every named-kind purchase needs a separate membership confirmation, and an approval of the same listing doesn't count
**Critical · new · verified (V1, V2b, approval probe)**

- `item_assessments` turns any non-`member` result into fail or unknown (`mining_runtime.py:1077-1079`), and the buy guard refuses (`:1433`).
- For a named kind, `member()` needs a certificate or an exact `yes` (`decision_support.py:227-252`, `:201`). Only `kind: "item"` or `"product"` with no qualifiers is automatically a member.
- That costs a question and a step on every purchase, and it competes with the questions needed for hidden needs, which the score depends on.
- Probe: a free-text approval "Yes, go ahead and buy it." for the exact listing `a` **completes the approval** through the planner's interpreted `passed:true`. Yet `a`'s membership stays `unresolved` and the buy is refused.

**Solutions:**

1. Treat a completed approval whose snapshot names the exact lines as T2 membership confirmation for those lines. The shopper has just agreed to buy that listing as their requested item. Snapshot checks stay as they are.
2. Ask a membership question only when the planner records concrete doubt that cites evidence (for example the title names another product kind, or a bundle). Otherwise use T3 from the opened title or category citation.
3. Don't require membership for competitors whose objective values already lose (MO2).

**Acceptance:**

- Named kind, approval reply "Yes, go ahead": the buy is allowed with no extra question.
- The carrying-case counterexample: the case is still not bought, because the planner's doubt record cites "carrying case" in its title.

### X3. Exact `"yes"` / `"no"` parsing of shopper replies
**High · new · verified (V1)**

- Membership (`decision_support.py:201`) and field-binding confirmation (`mining_runtime.py:587`) accept only a reply whose stripped, case-folded text is exactly `yes` or `no`, or `{"value": …}`.
- Results: `"Yes."` → unresolved. `"Yes, that's the one I want."` → unresolved. `{"reply":"yes"}` → unresolved.
- Approvals, by contrast, already accept a planner-interpreted `passed:true` with a grounded quote.

**Solution:** one shared reply classifier used by every evidence question.

- **Layer (a), deterministic.** Strip punctuation. Accept a leading affirmative or negative clause (`yes`, `yeah`, `yep`, `correct`, `that's right` / `no`, `nope`, `not`) when no contrary clause follows. Accept any single-string-field dict.
- **Layer (b), interpreted.** Otherwise accept the same planner-interpreted typed result with a grounded verbatim quote that approvals use.
- **Fallback.** Anything else is `unclear`, and the question may be re-asked once within reserves.

**Acceptance:** "Yes.", "Yes, that's the one" and `{"reply":"Yes"}` all confirm. "Yes but not in red" is unclear. "No, I need the case" is negative.

### X4. Free-text revisions can't be applied, and pending revisions have no resolution path
**High; Critical for mixed_adaptive · new · verified (V5, V6)**

- A requirement value revision needs either structured authority or `exact_answer()`, which means the whole reply equals the new value (`mining_runtime.py:419-427`, `:524-554`).
- A protected rule (budget, money unit, quantities…) needs structured authority (`:444-457`). Without it, any reported `rule_updates` entry is latched in `pending_rule_revisions` (`:698-722`), and the guard refuses every finish (`:1395`).
- The latch only clears with the same structured authority. Probe: after "Actually my budget is now 80 credits.", the budget stays at 100, `budget` is pending, and the agent can't buy even after the planner reverts or omits the value.
- The archived winner's prompt states that "a budget the shopper lowers later applies to every later choice", so this situation does occur in live tasks.

**Solutions:**

1. Accept a grounded free-text revision when all of these hold:
   - it comes from a fresh shopper message;
   - its verbatim quote contains the new value;
   - it maps to exactly one requirement or rule of the matching type for that item (the decision tuple keeps op, unit and hardness);
   - no negation precedes the new value inside the quote ("keep red, not blue").

   Kevin's "do not change red to blue" and "the seller suggested blue" cases stay negative controls.
2. Give every pending revision (requirement, rule, opening claim) a runtime-authored confirmation question, for example "To confirm: change the budget from 100 to 80 credits?", answered through X3.
3. Apply a *tightening* (lower budget, an added exclusion) provisionally while confirmation is pending, and apply a *loosening* only once it is confirmed. Every revision still invalidates approvals.

**Acceptance:**

- "Actually my budget is now 80 credits." → the budget becomes 80, and later purchases are checked against 80.
- "Blue, please." after a colour question → the value becomes blue.
- A pending revision with no question allowance left → unresolved, as now.

### X5. A hidden need on an unobserved field blocks the whole plan
**High · new · verified (V8)**

`refresh_requirement_state` marks the whole requirement plan incomplete when any requirement's field isn't on an opened product (`mining_runtime.py:429-442`). Probe: a "waterproof" need where the store has no such key gives `requirements_known False`, and both buy and decline are refused. Binding it to the store's actual key (for example `water_resistance`) needs certificate authority or an exact `yes` to a binding question.

**Solutions:**

1. Scope "unbound" to the requirement. It makes candidates unknown *for that field*, without marking the whole plan incomplete.
2. Allow binding through the X3 classifier, or through T3 with a description or attribute quote.
3. If the field stays unbound after its binding question is answered or unaffordable, that requirement keeps candidates pending. Planning, other answers and observed-exhaustion decline logic continue.

### X6. Membership question text and schema limits
**Medium · new · verified (V1, V2)**

- The text dumps internal ids, `qualifiers {}` and a JSON object of attributes (`decision_support.py:142`), which reads poorly to a simulated shopper.
- When the message schema has `maxLength` 200, the question fails `_schema_errors` and is **silently skipped**, so membership can never be confirmed.

**Solution:** write a short natural question from the title and at most the two or three attributes that matter. Fit it to `maxLength` by dropping attributes first. When it still can't fit, emit a diagnostic instead of skipping silently.

### X7. Protocol growth in the planner prompt
**Medium · new · measured on source**

The `_PLANNER` source text grew from about 11.9K to 18.9K characters (+59%) and is sent on every refresh. Most of the growth is certificate and authority protocol that a plain world can't use. More protocol means more chances of a shape error and more latency per call, and neither has been measured yet.

**Solution:** send only the protocol sections the detected capabilities allow (§4). Track the per-field repair rate from the W1 diagnostics in telemetry.

### X8. Positive tests exercise only the synthetic protocol
**Medium · verified by reading the tests**

The positive purchase paths are tested with conditions a live world won't provide:

- The generated-candidate tests (`tests/test_wesley_delivery.py`) use the fixture query "Buy one red **item**", which declares a *generic* intent, so membership is skipped.
- The 5-action budgeted trace injects `evidence_contract` into the search tool and answers approval with `{"approved": true}`.

No test buys a named kind in a plain world with free-text replies.

**Solution:** add realistic plain-world fixtures: a named kind, no `evidence_contract`, and free-text shopper replies. Cover purchase, cheapest, decline and a budget revision, and assert finishing under the tier policy. Keep the synthetic tests as negative and positive controls for T1.

### X9. Search hits from any query are pending for every item
**Medium · new · code reading**

`DecisionEvidence.observe` adds every search hit to `discovered` without any item scope (`decision_support.py:215`). `pending_ids(item)` then treats unopened hits as pending for **every** requested item (`:340-352`). In multi-item tasks, item B's search results block decline and optimum for item A.

**Solution:** attribute each search to the item it was issued for, using the work dependencies or the planner's declared search purpose. Count a hit as pending only for that item, unless the planner records it as a candidate for another item.

---

## 6. Response to the assessment of my reply (`7235cee`)

I accept these corrections to my C-conditions:

- **C3.** My value-occurrence rule is wrong. With `bodyColor=red` and `handleColor=blue`, "red handle" would be re-bound to the body. Thresholds, `ne` values and `one_of` alternatives also need not occur in inventory. Evidence-backed binding is right. X3 and X5 only add realistic ways for the shopper to supply that evidence.
- **C5.** Observed equality doesn't establish literal intent. I accept that rule as stated.
- **C2.** The arithmetic of 27–28 actions for 25 opens is correct, and so is the distinction between exclusion and pruning.
- **C6.** The `1 + floor(7/interval)` counting is correct.

Implemented well and confirmed working by probes or the suite:

- W1 field-specific repair diagnostics
- W5/W6 canonical fingerprints
- W10 identical-envelope recovery
- W11 bounded actor recovery
- W12 quote-read classification (the "checkout total" read is now accepted)
- W13 `@title` labels
- W14 typed change scopes
- The basket and payable-total distinctions

The offline suite re-runs to **657 passed**, and the artifact bytes and SHA-256 hashes match the record.

---

## Appendix: probes (plain-world conditions, all three shipped bundles)

The probes loaded each `miners/*/agent.py` from `6280bf1` and used the fixtures in `tests/test_mining_runtime.py` (`TOOLS`, `plan()`, `requirement()`, `record()`, `approval()`). They used `item_intents` with the named kind `widget` (quote "red widget") and no tool `evidence_contract`, except in MO2's certificate-world control. There was no network, no inference and no archived code execution. All three bundles gave identical results.

| ID | Input | Result |
|---|---|---|
| V1 | Open `a` "Red widget", then buy | `selected item membership or semantic constraints are unresolved` |
| V1 | Membership question, reply `yes` / `YES` / `{"value":"Yes"}` | member, buy allowed |
| V1 | Membership question, reply `Yes.` / `Yes, that's the one I want.` / `{"reply":"yes"}` / `{"message":"Yes, it is."}` | unresolved, buy refused |
| V2 | Message schema `maxLength: 200` | No membership question generated |
| V2b | `questions_limit: 1` and a required approval | Membership question refused: `questions reserved for required process` |
| V3 | Search (total 2, `has_more:false`), open both, both blue against `eq red`, decline | `decline requires observed infeasibility evidence` |
| V4 | Cheapest request, same search, both red, both memberships confirmed | `an optimum needs scoped observed inventory coverage` |
| V5 | Reply "Actually my budget is now 80 credits." with `budget:80` and `rule_updates` | Budget stays 100, `pending: ['budget']`; after a revert and after omission the buy is refused |
| V6 | Colour question; reply `blue` / `Blue, please.` / `I'd like it in blue instead.` | blue / red / red (`requirement revision lacks evidence for its original field`) |
| V7 | `eq black`, listing colour "Jet Black" | `unknown: color` (no question path exists) |
| V8 | Hidden need `waterproof` (no such key on opened products) | `requirements_known False`; buy and decline refused |
| Approval | Free-text approval "Yes, go ahead and buy it." with planner `passed:true` | Approval completed; membership of the same listing unresolved; buy refused |
| MO2 | Certificate world, 4 hits `a`–`d` at 90–105, `a` cheapest | Buying `a` is refused until all four memberships are confirmed (4 questions; the limit was 3) |

The probe scripts are not committed. Each row gives the inputs needed to rebuild it as a regression test.
