# fork_2 v51 implementation

December 19, 2026 in Berlin · [Decision](update-plan-agent-v51-Codex-2026-12-19.md) · [Installed verification](analysis/v51-build/README.md) · [Original trials](analysis/v51-plan/README.md) · [Race 58 review](analysis/v51-race58/review-race58-Codex.md)

**U52 keeps an applicable maximum price after a scheduled checkout approval and stops an exhausted over-limit retry.** The installed source matches the selected combination at `9860670f939b884bcdfcc86f03e80087be40eceb`. Its SHA-256 is `6dfcc3a1f077599c52de5c507dc943d00d4fae856b317bc1d18c7c940a2bffa4`. The distribution contains 899,761 bytes, leaving 238 usable bytes below the exclusive 900,000-byte limit.

| Stage | Bytes | Change |
|---|---:|---|
| Frozen v50 | 899,769 | Immutable rollback source at `08360530b1987221ca0d4d7cb428fb4650429d56` |
| Layout | 897,969 | Remove 1,800 spaces around 900 comparison operators. Invert every position and compare tokens, syntax and compiled behavior. |
| A alone | 898,567 | Retain a recognized conditional ceiling at request parsing. Mark the newly covered scheduled case. |
| B alone | 899,163 | Check for a terminal price veto after a blocked action. Without A there is no marker, so the baseline decision is unchanged. |
| A and B | 899,761 | Retain both changes in one decision. Reversing their construction order yields identical bytes. |

## Payment boundary

[`Request.read_budget`](agent.py#L2483) runs before the process has been installed. It checks the supplied brief for a single unconditional approval step requiring one reply and the customer's only contact. Existing restrictions on the held request, item list, quantities, clauses, currency and lowest ceiling still apply. The customer can approve an order without lifting its maximum price.

[`Loom.turns`](agent.py#L15749) can use `decline_now` after the conditional price veto of a single attempted action. It requires the recovered term still to apply, the only contact to have been used, an unchanged approval context and clear instruction, no unresolved mandate or approval, and a known payable amount matching the quote strictly above the limit. There must be a valid decline action and no pending write, read, quote or inventory check. The positive instruction is used only for ending without payment. It cannot grant consent. There is no new dispatch path.

The price-only trial stopped charges but caused avoidable model and store work. Keeping the two changes together removes that extra work on the tested histories. Restore the exact v50 source and distribution together if a comparison fails. Retain the immutable version records. The rejected receipt aliases, contact retries, inferred consent and broad payment wording rules remain outside the agent.

## Observations

| Separate study | Correct v50 → v51 | Prohibited payments v50 → v51 |
|---|---:|---:|
| [Scheduled approval](analysis/v51-plan/duty-Codex.json), 48 histories | 27 → 31 | 6 → 2 |
| [Earlier public shop](analysis/v51-plan/frozen-Codex.json), 24 histories | 18 → 24 | 6 → 0 |
| [Prices and fees](analysis/v51-plan/limits-Codex.json), 192 histories | 160 → 180 | 24 → 4 |
| [Reply variations](analysis/v51-plan/answers-Codex.json), 120 histories | 64 → 78 | 28 → 14 |
| [New lantern shop](analysis/v51-build/independent-Codex.json), 96 histories | 76 → 88 | 12 → 0 |
| [Other baskets](analysis/v51-plan/frozen-Codex.json), 672 histories | 480 → 480 | 156 → 156 |

Each study has its own instructions and expected outcomes. Do not pool these counts. No correct history changed in these comparisons. In the new shop both versions missed eight valid purchases under an explicit consent requirement. The price was within the cap. The buyer's direct checkout instruction did not set the affirmative flag. A price notice followed by a payment veto remains a separate known failure in the Race 58 controls.

The [audit](analysis/v51-build/audit-Codex.json) verifies the approved scope and previous regression evidence. The 672-history panel also retains 24 unauthorized edits and 24 missed restarts. Twelve histories have both edit and payment errors. The 288 mixed-reply panel retains 168 prohibited payments. No release recommendation, live submission, new paid evaluation or official race score follows from these local checks.
