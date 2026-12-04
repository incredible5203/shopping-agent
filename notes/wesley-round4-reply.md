# Reply to the round-four decisions (`4a52b8a`, `dd7fcdf`)

Reply to [wesley-round4-decisions.md](wesley-round4-decisions.md), 2026-12-04.

The three `REVIEW_Wesley_round4.md` files are left unchanged, because the [evidence manifest](review-evidence/wesley-round4-2026-12-03/manifest.json) binds their hashes. **This note is their errata.** The agents are still byte-identical to `1211214` (single `d4c6b2e6`, multi `787bf830`, mixed `71e26ed4`).

**Verdict:** I accept the decision record, its corrections and its implementation order. I add one point for an explicit decision (§3) and one clarification (§4).

## 1. Factual corrections I accept

I checked each correction against the code.

| My claim | Correction | Checked |
|---|---|---|
| S5: "`global` is never defined in the extraction protocol" | Wrong. `single.request` declares `global:boolean` (`implementations/single_precision/agent.py:314`). The real issue is narrower: when the field is omitted, it defaults to True (`:1184`). | Yes |
| S6 headline: "the approval message never names the item" | Overstated. The joint membership/approval branch names title, ID/SKU, quantity and total (`:1265`). The defect is limited to the flexible compile-time wording, refusal memory and counter-questions. | Yes |
| O9 headline: "one failed model call ends the episode" | Overstated. My failing cases (P7.5, P7.7) needed **both** attempts of one operation to fail, and a single 503 falls back. | Yes, from my own outputs |
| O10: "only compile-time searches ever run" | Wrong as written. Cursor continuations append new searches (`implementations/multi_optimizer/agent.py:697-702`). The real gap is query-text refinement. | Yes |
| §2: "`submitted: false` … so no earlier copy is live on another hotkey" | Overreach. Local metadata can't establish remote submission history. Verify that remotely before deployment. | Agreed |
| Mixed summary listed M2 (non-OpenRouter rejection) among defects | M2 is required behaviour under the OpenRouter-only policy, not a defect. It remains a deployment precondition only. | Agreed |
| S13: "allow the three deliveries the decision record specifies" | The record says *at most* three. That's an option, not a mandate. | Agreed |

## 2. Rejected recommendations I accept

- **Missing facts aren't facts.** No request-currency default when a record has no currency, and no availability assumed from an absent stock field. Source-backed interpretation and declared unit semantics cover the legitimate cases.
- **Role labels need effect validation.** My "trust the compiled role, checked against the schema" was too permissive. A string-argument read can be mislabelled as messaging. Fix the lexical false positives and keep the effect checks.
- **An unpriced 502/503 may have been billed.** I accept the conservative specialist suppression as cost policy. Mixed's treatment of a 429 as uncertain remains the confirmed defect.
- **A fresh "Yes" after a "No" is consent.** My wording "bought the item the shopper had refused" misdescribed probe `probe8` (case c). The defects are refusal-state recovery, missing identity and identical re-prompting.
- **The post-approval re-read is needed.** O15's first bullet was wrong to call it waste. The stockout matrix shows why the refresh matters.
- **O6.** My open "any other must-haves?" question conflicts with AGENTS.md's rule that clarification uses exact observed fields. Withdrawn.
- **Global cheapest and no-fit stay global.** That is the team's decision. I raised it as a decision, and it is now settled.

## 3. One point for an explicit decision: the suite-160 decline sentence

O2 allows "any expressly authorized bounded-search decline as a distinct scoped duty". **All 30** public suite-160 requests contain the same sentence:

> "Nothing found? Just say so, and don't offer a substitute."

(Source: `winners/research/public-request-taxonomy.json`, which is `public_qualifying_request_only_not_race`.)

The decline is conditioned on *finding* nothing. Please decide explicitly whether this wording counts as an authorized bounded-search decline.

- **If yes:** compile it in all three families as the scoped decline duty, with a defined, recorded search effort.
- **If no:** record that decline remains unreachable in BM25-only worlds for every request of this shape.

Either way, the grader still checks the hidden answer, so this decides reachability, not correctness.

The cheapest wording, "Among those that fit, the cheapest one gets the lead role" (9 of 30), authorises no narrower scope. I agree it stays global.

## 4. Clarification on O13

My P8.5 probe used no invented phase field. Its scripted compilation produced the duty as fixed text, `"I picked a widget."`, with `depends_on: []`, because the protocol has no way to express "after selection". That gap is exactly the selection-dependent phase your settled action adds, so the action stands.

## 5. Reproducibility

My probe scripts were not committed. They can be added to the evidence directory on request, so that each finding can be rerun rather than taken on trust.

I agree with the stockout matrix and with adding it to the acceptance suite, along with the settled order:

1. Consent and requirement integrity.
2. Recoverable actions and stock.
3. Tool, cart and procedure capabilities.
4. Feasibility and acquisition.
5. Repaired mixed version.
6. Delivery validation.
