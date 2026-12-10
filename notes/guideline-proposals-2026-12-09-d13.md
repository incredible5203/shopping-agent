# Proposed AGENTS.md addition: decisions D13-D15 (user, December 9, 2026)

Prepared for Kevin, who records rule changes in AGENTS.md. The user decided these after the R20 relaxation
analysis. The text below is ready to append.

---

## X0 strength rule narrowed; X2 stopped (user, December 9, 2026)

- **D13, X0 only.** "Keep the current strengths: zero wrong orders" narrows for X0 to zero orders that violate a
  stated or revealed requirement (attribute, membership, budget, stock or procedure) and zero wrong declines. At
  the budget boundary, when complete evidence such as a full cheapest certificate is still missing, X0 buys the
  best code-verified candidate. A "not the best option" outcome is measured, not forbidden. The reason is ORO's
  scoring: a stop and a non-best order both score 0, and live qualifying showed that X0's requirement for complete
  evidence ends every episode in a stop.
- **D14, X0.** Attribute evidence is decided by meaning:
  - a value under a key named for the property counts;
  - a list of properties the product holds at once counts;
  - a list of selectable variants counts only when that variant is chosen;
  - a clause no listing can evidence is asked once if the message budget allows, and otherwise does not block;
  - key spellings of one property merge.
- **D15.** X2 (hot5) stops for this cycle.
- **Withdrawn as world-fitting:** a cheapest certificate based on the observed price order of search pages. The
  tool contract does not declare that order, and race search is unsorted.

## Identity-string rule: declared collisions (user, December 9, 2026, decision D17)

Proposed addition to the "No identity strings" bullet:

- Some identity strings are also ordinary words that the code uses for meaning: `free`, `mind`, `child`, `mixed`
  and `single`. Each such word is declared in the build's identity list (`release/identity-list.json`,
  `collisions`) with its reason and the kind of match it covers. The gate accepts only declared collisions, reports
  every accepted match per build, and fails on any undeclared match. A declared collision is never renamed; that
  would change behaviour, and bulk renaming is forbidden anyway.

## X0 decision rule replaced (user, December 9, 2026, decisions D20-D23 on Kevin's U1-U4)

Proposed replacement for the X0 strength wording (D8 and D13):

- **D20.** X0 decides by the expected-score rule under audited hard vetoes, with a guaranteed finish.
  - **Hard vetoes** are only conditions that make an order score 0 and that the listing itself evidences: out of
    category, a stated requirement contradicted by the listing's own key and value, over budget, wrong quantity or
    out of stock, and a due procedure duty not done.
  - **The veto audit.** A veto stays hard only if, on graded real output, the finishes it blocks are mostly ones
    that would have scored 0. Every other check ranks candidates and blocks none.
  - **The finish.** Never stop while a candidate that no veto excludes exists. Decline only when the vetoes exclude
    every candidate of the category read to its end.
  - **The strength gate.** Zero requirement-violating orders and zero wrong declines.
- **D21.** X0 is rebuilt as a single plan-and-execute controller with a code-only finish for baskets of any size.
- **D22.** A result order the world's contract declares is used only as a search stopping signal, never as a
  purchase condition; no global-optimality claim is made.
- **D23.** Acceptance uses sealed data the team did not write, with a target of at least 0.70: ORO's practice world,
  at about $2 per engine, and released race episodes.

## D14 refinement from the veto audit (for Kevin)

The veto audit (`notes/r20-veto-audit/`, check S3) found that D14's clause "a list of selectable variants counts
only when that variant is chosen" blocked 191 correct orders against 3 wrong ones on real labelled data: the judge
accepted listings whose colour or size list included the requested value. Under D20 that clause is a ranking signal,
not a veto. D14's other clauses stand.

## Decisions D26-D32 (user, December 10, 2026), for Kevin

Recorded in [the R19 remediation record](six-candidate-r19-remediation.md), section 46. Three of them touch rule
wording in AGENTS.md:

- **D27 refines the audited V3.** "A conflicting stated unit makes the price unknown" is completed as follows:
  - a price converts only on a basis stated within one currency;
  - otherwise the listing is not bought;
  - a budget that cannot be verified never supports a decline or the D20 finish, so the episode stops with no order
    and no decline.

  The audit wording alone left over-budget orders possible.
- **D28 scopes D13's zero-violation gate.** It applies to normal operation. Under a total model outage, with every
  model call failing, the expected score governs, and the agent may finish on its code-only reading.
- **D30 fixes the acceptance and submission criterion.** A line is proposed for submission when its sealed
  practice-world score is at least 0.70 and it shows no requirement-violating order from reading or evidence errors.
  The submission itself stays the user's decision.
- **D33 (user, December 10, 2026) extends D30.** The sealed run's key total, counting the agent's and the shopper's
  calls, must be at most 80% of the cap ($1.60 for 30 qualifying tasks) before a line is proposed for submission.
  This follows Kevin's analysis of validator 77916de.
- **D36 (user, December 10, 2026) amends D27.** A price converts between explicitly grounded denominations of one
  currency, such as "USD" and "US cents", by their defined factor, with no stated basis. "$", "dollars" and bare
  "cents" stay ungrounded, as in AGENTS.md's R17 rule.
