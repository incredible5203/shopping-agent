# Second review of `single_precision` after `6280bf1`: Wesley

| | |
|---|---|
| Reviewed artifact | [`agent.py`](agent.py): 261,660 bytes, SHA-256 `6e6aa65a…7399` (matches [registry.json](registry.json) and `notes/offline-validation.json`) |
| Commits reviewed | `7235cee` (assessment of my reply) and `6280bf1` (implementation) |
| Limits documents | [README.md](README.md), [wesley-remediation.md](../../notes/wesley-remediation.md), [wesley-reply-assessment.md](../../notes/wesley-reply-assessment.md) |
| Date | 2026-12-03 |
| Method | I read `decision_support.py` and the changed guard, revision and authority code in `mining_runtime.py`. I re-ran the suite (657 passed). I ran offline probes on **all three shipped bundles** under plain-world conditions: a named product kind, no tool `evidence_contract`, and free-text shopper replies. No network, no inference, no archived code execution. Nothing in the repository was changed except adding this file. |

Section numbers 4–6 and the appendix are shared by the three family reviews. Sections 1–3 are specific to this family.

---

## 1. Summary

- **The remediation is careful and mostly correct in the world it was designed for.** Where tools declare certificates and the shopper answers with structured records, the guards prevent the false declines, false optima and unauthorised revisions found in the last round.
- **In a plain world (ordinary tools, free-text shopper) this agent can't finish large classes of tasks** (§4). Every named-kind purchase needs a membership question that only an exact `yes` satisfies. Every decline is unreachable. A hidden need on a field the store names differently blocks the whole plan. Under all-or-nothing scoring, not finishing is a guaranteed 0.
- **Weak points for this family:**
  - **SP1:** shopper wording that only partly matches a listing value can never be resolved.
  - **SP2:** decline-shaped tasks (exclusions or ranges that nothing satisfies) can't finish.
  - **SP3:** the verification-first purchase path now costs an extra question, and becomes impossible when the question budget only covers the approval.
  - **SP4:** exact field binding is the part most exposed to X3 and X5.
- **The main proposal** (§4) is an evidence-tier policy with plain-world capability detection. It never relaxes a hard constraint. It lets observed, cited evidence and free-text confirmations finish a task when certificates can't exist.

---

## 2. Where the limits documentation understates the effect for this family

| Stated limit | What it means for single-attribute precision tasks |
|---|---|
| "Unknown membership … remain[s] pending until supported evidence resolves them" | Every purchase of a named kind costs a membership question that needs an exact `yes` reply (V1). With one question and a required approval, nothing can be bought (V2b). |
| "Count/continuation fields alone cannot prove relevant inventory exhaustion" | No decline is possible in any plain world, even after every hit has been opened and has failed (V3). Exclusion and range tasks whose correct answer is a decline always score 0. |
| "Missing semantic overlap remains unknown" (W15) | "black" vs "Jet Black" stays unknown permanently. Value resolution needs structured authority, and there is no question path for it (V7). |
| "Initially unobserved fields remain unbound" (W3) | One hidden need on a key the store names differently blocks buy and decline for the whole plan (V8). |

---

## 3. Weak points specific to `single_precision`

### SP1. Partially overlapping values never resolve
**High · verified (V7)**

This family's core operations are exact match and exclusion. The W15 layer correctly refuses to *pass* "Jet Black" for "black". But the only way to resolve it is `value_resolutions` with structured authority (`mining_runtime.py:766-782`). No runtime question exists for it the way one does for membership and binding.

When the only matching listings are "Jet Black", or the cheapest one is, the agent can neither buy nor decline them. An `ne black` exclusion leaves those listings unknown, which also blocks a decline.

**Solution:**

1. Add a runtime-authored value-resolution question, for example "Would a Jet Black one count as black for you?", answered through X3 and recorded as a `value_resolution` with T2 provenance.
2. In the finish phase, without allowance, allow T3: planner judgement citing the listing value and the request quote, recorded per comparison. This is never a global synonym, which respects Kevin's C5 rule.

**Acceptance:**

- `eq black` with only "Jet Black" listings and a "Yes, that's fine" reply → buy.
- `ne black` with a "No, avoid any black" reply → excluded.
- With no question left, outside the finish phase → unresolved.

### SP2. Decline-shaped tasks can't finish
**High · verified (V3)**

Single-precision requests often end in "nothing meets the exact constraint". In a plain world, `coverage()` can't succeed (`decision_support.py:354-372`), so the agent can't decline even after inspecting the whole reported result set. Before `b7d8c6c`, a decline over all opened failing candidates was possible. Today such a task always scores 0.

**Solution:** observed-exhaustion decline (§4), requiring all of the following:

1. a query for the requested kind with no added constraint terms;
2. pagination exhausted (`has_more:false`, or the reported total reached);
3. every discovered hit for the item either opened and hard-failing on current detail, or excluded by a T2/T3 membership decision;
4. no pending revision;
5. any decline procedure completed.

Keep Kevin's negative case: an empty *narrow* query alone never qualifies.

**Acceptance:**

- One broad search of two hits, both opened and both failing `eq red`, then decline → allowed.
- Five unopened hits plus an empty narrow search → refused, as now.

### SP3. The verification-first purchase path costs an extra question, or becomes impossible
**High · verified (V1, V2b, approval probe)**

The shortest purchase is now search → open → membership question → approval question → buy. With "Ask for approval before buying. Use at most one question.", the membership question is refused and the task can't finish. With three questions, the membership question takes one of the two left for hidden needs, and hidden needs are the score's main failure category.

**Solution:** X2. Count the approval of the exact listing as membership confirmation, and ask a membership question only on recorded doubt. That restores the 4-action purchase and keeps the question budget for hidden needs.

**Acceptance:** "red widget", approval required, one question allowed → search, open, approval "Yes, go ahead", buy.

### SP4. Exact field binding is the most exposed to X3 and X5
**Medium · verified (V8)**

Precision tasks depend on binding the requested property to the store's exact key. A binding correction needs certificate authority or an exact `yes` to the binding question (`mining_runtime.py:587`). Until then, the whole plan is incomplete.

The 3-product sample opens fewer products than the other families, so `field_is_observed` stays false longer when the first samples lack the field.

**Solution:**

- Scope unbound requirements per requirement (X5).
- Accept free-text binding confirmation (X3).
- When a needed field is missing from the first samples, let the planner use the description text as T3 binding evidence, instead of opening more products blindly.

### Order for this family

1. X2 and X3 (approval as membership, reply classifier).
2. SP2 observed-exhaustion decline.
3. SP1 value-resolution question.
4. X5 requirement-scoped binding.
5. X4 free-text revisions.
6. X8 realistic fixtures, delivered alongside each of the above.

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
