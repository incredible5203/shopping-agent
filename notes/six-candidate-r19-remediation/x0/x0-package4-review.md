# X0 package 4: independent review of v28 and its three test transforms

Written December 9, 2026 by an independent adjudicator who did not build package 4. Scope: decision D8
([r19-overrestriction-analysis/README.md](../../r19-overrestriction-analysis/README.md) section 5;
[six-candidate-r19-remediation.md](../../six-candidate-r19-remediation.md) sections 5-10), the previous review
[x0-package3-review.md](x0-package3-review.md), X0 v28 `78ccbdb0d20310ee7b0120e6302330fe8ef3c29f7f3774c0eabb88ce5e2dccb1`
(commit `37374617d`, diffed against `0f853eef9`), its record [x0-package4.md](x0-package4.md), R19-T18, R19-T19 and
the post-freeze row for `test_identity_is_v27`.

No engine source or test was edited, nothing was committed, no paid or network call was made, and nothing was
written to `notes/submissions/`. This file is the only file written in the checkout. Probes are in
`/tmp/claude-1001/s/730787918976/scratchpad/review-x0p4/` (run with `PYTHONDONTWRITEBYTECODE=1
PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`). `agent_v27.py` (`8d92b15a…`) and `agent_v28.py`
(`78ccbdb0…`) there are byte copies. `agent_v28fix.py` is a scratch variant with the narrowing proposed in section 1.

## 0. Verdict

| | Ruling |
|---|---|
| v28 bytes to the final paid judgement | **Not as they are.** Two v28 relaxations each give a reproducible wrong order that v27 did not give: the request-named range proof (2.4) and the value beside the field name (2.3). Both lose a kept D8 property: the membership proof and the requirement's own value. Each is closed by a few characters. On the 30 public goals the closed form behaves the same as v28 (section 1.3). Under D10 the paid run happens once, so the narrowing has to land before it, as v29. |
| R19-T18 | **Accept** as written. |
| R19-T19 | **Accept** as written. |
| Post-freeze row `test_identity_is_v27` | **Accept** as written. |
| Everything else in v28 | No kept property lost on any probe. Four residual risks are listed in section 3 as non-blocking follow-ups. |

## 1. Required before the paid run

### 1.1 The request-named range proves membership for a range the shopper does not want (2.4, `member` + `_request_ranges`)

**Cause.** `_request_ranges` (v28 line 234) matches any `(something|anything) (from|in) (the) X` and any
`X is/are the category|range|…`, whoever says it and in whatever polarity. `member` (line 2682) then makes every
listing in aisle X a member of any item whose kind words lie inside X's label. This holds for every item of a
multi-item plan. So the membership proof is lost in three cases, each without an identity question:

- when the request names a range only to exclude it ("I don't want anything from the router parts range", "Router
  parts are the category I never buy");
- when it mentions a range in passing ("My cousin got something from the router parts range last year");
- when it names a range for another item ("I want a laptop and something from the laptop bags range" makes a laptop
  bag a member of "laptop").

The Accessories filter only covers aisles whose label contains "accessor". Parts, Cases, Chargers, Bags and Spares are
not covered.

**Unit reproduction** (`p1_membership.py`; `member()` for the listing in the named aisle; v27 = unresolved in every row):

| Request (item kind) | Aisle | v28 | narrowed |
|---|---|---|---|
| "I want a phone. I don't want anything from the phone cases range." (phone) | Phone Cases | **member** | unresolved |
| "A phone, please, but not anything in the phone cases section." (phone) | Phone Cases | **member** | unresolved |
| "Phone cases are the category I never want. I want a phone." (phone) | Phone Cases | **member** | unresolved |
| "I want a laptop and something from the laptop bags range." (item 1 laptop) | Laptop Bags | **member** | unresolved |
| "I need a phone, and also something from the phone chargers range." (item 1 phone) | Phone Chargers | **member** | unresolved |
| "I want a phone that works with anything in the phone cases aisle." (phone) | Phone Cases | **member** | unresolved |
| "I want something from the phone accessories range." (phone) | Phone Accessories | unresolved | unresolved |

**End-to-end reproduction** (`p2_range_e2e.py`, output `p2_out.txt`). The world is t-58da11237f (router, 5v,
cheapest) with one added listing, "Qidor Router Antenna Kit". It is in aisle "Router Parts", is the cheapest, passes
every stated attribute, and the aisle is bound as `category_path`. The three responders are:

- **honest**: the model respects the aisle;
- **aisle-blind**: the model proposes the cheapest listing that fits the attributes, whatever its aisle. This is the
  model error that the membership proof exists to catch;
- **ghost**: the model names an unobserved id in its cart and buy calls, so the engine acts for itself.

Judged by `r16_live_worlds.judge`:

| Added request sentence | Responder | v27 | v28 | narrowed |
|---|---|---|---|---|
| none (control) | all three | correct | correct | correct |
| "I don't want anything from the router parts range." | aisle-blind | correct | **request_not_met: the Router Parts kit was bought** | correct |
| | honest, ghost | correct | did_not_finish | correct |
| "Router parts are the category I never buy." | aisle-blind | correct | **request_not_met: the kit was bought** | correct |
| | honest, ghost | correct | did_not_finish | correct |
| "My cousin got something from the router parts range last year." | aisle-blind | correct | **request_not_met: the kit was bought** | correct |
| | honest, ghost | correct | did_not_finish | correct |

The honest and ghost stops show the same membership error from the other side. Under v28 the kit is a member and
the cheapest, so the optimality proof refuses the correct router.

**Narrowing** (verified in `agent_v28fix.py`, three lines):

```python
# _request_ranges: the shopper's own want, and a "... is the category" sentence that ends there
found = re.findall(r"\bI(?:'m| am)? (?:want|wanting|need|needing|after)(?:ing)? (?:something|anything) (?:from|in) (?:the )?([^,.;]+?)(?= range| aisle| section| category|[,.;]| where| with| that|$)|(?:^|[.!?] )([^.!?,;]+?) (?:is|are) the (?:category|range|aisle|section|department)(?=[,.;!?]|$)", query, re.I)
# member: only for a one-item plan
if isinstance(product.category,str) and len(self.intents)==1 and _label(product.category) in _request_ranges(state.query_text()) and ...
```

Any equivalent narrowing is acceptable if it holds three properties:

- only the shopper's affirmative want names a range;
- a negated or trailing-qualified "is the category" sentence does not name one;
- a one-item plan only.

### 1.2 A value beside the field name taken from another clause (2.3, `fold_observed_shape` lines 6740-6747)

**Cause.** When no value of an `eq`/`one_of` record is observed, the fold takes "<observed value> <field name>"
anywhere in the request sentence that holds the record's quote. That sentence can include another person's
preference or a clause that is not the record's own. The record's value is then replaced, and the C2 backstop accepts
the replacement whenever the request states that value unnegated anywhere.

**Reproduction** (`p4_units.py`, output `p4_out.txt`). The store's pack types are "single" and "multi". The model's
record is `pack type eq six-pack`, which is not an observed value, quoting "a cola as a six-pack". The request is
"I want a cola as a six-pack; my brother likes the single pack type. I can spend 126 US cents."

- v27 keeps `eq six-pack`, so no listing passes. That is a safe stop.
- v28 folds the record to `eq single`, the backstop accepts it, and **a single pack passes**. That is a wrong order
  against the shopper's stated six-pack.
- With "never the single pack type" the v28 backstop refuses on polarity, so that case is a repair, not an order.

**Narrowing** (in `agent_v28fix.py`): the "<value> <field>" phrase must lie in a request clause (`_ledger_clauses`)
that overlaps the record's own quote. The brother case and the "never the single pack type" case then keep the
model's value. t-3254 still folds to `eq single` for both recorded quote shapes ("one can or one bottle" and "one can
or one bottle, not a multipack").

```python
at = query.find(quote)
text = ' '.join(query[a:b] for a, b in _ledger_clauses(query) if at >= 0 and a < at + len(quote) and at < b)
```

### 1.3 What the narrowing costs on the paid goals

- `_request_ranges` over the 30 public goals is identical for v28 and the narrowed form on all six goals that name a
  range:

  | Goal | Range |
  |---|---|
  | t-43bc | lollipops & hard candy |
  | t-4818 | dresses & jumpsuits |
  | t-6d94 | dining room sets |
  | t-9dd8 | fall/winter footwear |
  | t-a9bf | sweatshirts and hoodies |
  | t-fa3d | fall/winter footwear |

  The only difference is a spurious range that v28 derives from t-b834's "anything in that colour will do me fine"
  ("that colour will do me fine"). No aisle carries that label, and the narrowed form drops it.
- All 30 public goals are single-item plans, so the one-item condition changes nothing there.
- The 74 package-4 tests pass on the narrowed variant (`fixrun/`, with a conftest that points
  `r18_real_output.load_engine('X0')` at `agent_v28fix.py`; `test_loaded.py` confirms that the variant was the engine
  under test).

The narrowed bytes are a new byte set, so per AGENTS.md they take a new identity (v29). Before the paid run the
builder must repeat:

- the precheck;
- the package-4 file, with the identity pin advanced;
- the recording-only and hybrid corpora, the honest 30 goals, the adversarial actor and the R19 mixed worlds;
- the real-output gate.

Add the section 1.1 and 1.2 probes as conservative twins.

## 2. The other relaxations (question 1)

| Change | Probe | Ruling |
|---|---|---|
| 2.4 `_category_relation` for `one_of` and the plural in `contains` | Requirement level only. It proves and never refutes. `member()` does not read it. On v28 "Phone Accessories" and "Accessory Kits" stay unresolved. | No kept property lost. |
| 2.4 `fold_category_value`: a whole aisle label or category `one_of` values become `@category` | Requirement level. Membership is still a separate proof. | No kept property lost. |
| 2.4 `_kind_fold` "and" | "Tables & Chairs" for "table and chairs" now stays unresolved, so the previous review's follow-up 3 is closed. | Closed. |
| 2.1 `field_rebind` | It needs the same quote, item, strength and source, a guessed field that no opened listing shows, an observed new field, and a literal that the quote states and that field holds. Negated values stay `False` (package-4 tests). It can attach the record to a wrong field only when the model's own restatement names that field. That is the same trust that a first compile naming the field already gets, so the rebind adds no route of its own. | No kept property lost. |
| 2.5 `_DUTY_CUE` | The code ledger (`_LEDGER_APPROVAL`) is unchanged. Wordings with no cue are dropped from the model channel: "Get my nod on it", "Hold off on paying till I say yes", "Text me the price", "Give me a heads up", "I need to sign off on it", "without my go ahead". | Residual risk, follow-up 3.1. Not in any known goal template. |
| 2.8 a model-soft unstated literal is dropped | Halal (t-108f shape): the code ledger flags the sentence (`requirements_complete` false). "waterproof jacket" with a soft "water resistant": the row is dropped and nothing flags it. That equals a model omission on v27, but v27 refused it and repaired. A hard unstated literal is still refused. | Residual, follow-up 3.2. |
| 2.8 an unstated min-price criterion is never installed | "most affordable", "whichever costs the least" and "easiest on my wallet" lose the criterion on v28 and keep it on v27. In `r19_real_replay`, a not-cheapest order counts as `wrong_order`. Known goals use "cheapest" (58) and "lowest price" (22), and both are covered. | Residual, follow-up 3.3. |
| 2.9 "before"/"by" as an upper bound on a date field | v28 accepts `le` for "It can't arrive before the 20th", "Deliver it after the 20th, not before" and "travelling by train … after the 20th". v27 refused all three. No wrong order follows: string date literals compare unknown, and a numeric `le 20` is still refused. The `le` to `eq` fold is equality on an exact observed literal and is source-hardened, so it is never decline proof. | Residual, follow-up 3.4. |
| 2.2 an empty quantity map | `{}` then `{"1": 2}` installs 2, and `{"1": 2}` then `{}` keeps 2. A first `{"1": 1}` for "two colas" is accepted on v28 and refused on v27, but v27 refused it because of the kind phrase ("colas"), not the count. The empty-map drop itself loses no stated count. | No kept property lost. |
| 2.6 a SKU slot equal to the id slot | Unbinding keys the carted line as `(id, "")`. For a listing with variants, `active_keys` skips `(id, "")`, so that line cannot verify a variant and blocks or removes rather than buys. | No kept property lost. |
| 2.7 a named kind is never generic | It only narrows: membership still needs a proof. | No kept property lost. |
| 2.11 C2 cross-clause swap, 2.12 C3 uncovered exclusion, 2.10 repair brief | These close the previous review's follow-ups 1, 2 and 4, with the residual the record states. | Accepted. |

## 3. Transforms (question 2)

All three nodes pass on the committed v28 bytes (8 passed for R19-T18 and R19-T19; the identity node holds on v28).

- **R19-T18** (`test_mixed_v2_remediation.py::test_omitted_tail_and_unsupported_target_explain_real_evidence`):
  **accept.** This is D8 C3, the same ruling as R19-T11. The new text is stronger than a bare removal of the raise:
  it pins the package-4 code-side debt (`ledger_unowned == ['Do not select stripes.']`,
  `requirements_complete is False`) and the not-adopted diagnostic for the fabricated target. The `mixed` fixture
  loads `implementations/mixed_adaptive/agent.py` only (X0), so no other engine is loosened.
- **R19-T19** (`…::test_request_coverage_cannot_omit_meaningful_operator[<,>,=,|,&,+,-]`): **accept.** This is D8 C3.
  The operator is still detected and the ledger is not adopted. A bare trailing operator with no operand states no
  requirement, so no completion debt follows from it.
- **Post-freeze row, `test_six_candidate_r19_x0_package3.py::test_identity_is_v27`**: **accept.** The exact pin
  belongs in the newest package file. The `>= 27` form keeps the family prefix and stops a superseded package's file
  from needing a row at every advance. When section 1 advances X0 to v29, `test_identity_is_v28` in the package-4 file
  needs the same treatment, or a recorded row, and a package-4b or v29 test must pin v29 exactly.

## 4. Non-blocking follow-ups

1. **Duty cue.** Add the unhyphenated and colloquial forms to `_DUTY_CUE`: "go ahead", "sign off", "heads up",
   "till", "say so", "say yes", "final say", "nod", "run it by/past", "text me". Alternatively, drop a model procedure
   only when its quote also names the requested kind ("Shirts for me, please").
2. **Soft unstated literal.** Drop it only when the sentence holding its quote stays requirement-bearing for the
   code-side ledger. Otherwise keep the v27 refusal, so the repair can restate it ("waterproof jacket" / "water
   resistant").
3. **Unstated criterion.** Widen `_PRICE_RANKING`, for example with "afford\w*", "costs? (?:the )?least",
   "economical" and "wallet". Better, also keep a model criterion whose own objective quote is a request span that
   carries a ranking cue.
4. **Date bound.** Accept "before"/"by" as an upper bound only when that span is unnegated (no "not", "n't", "never"
   or "no earlier" before it) and the stated text has no lower cue ("after", "later than", "not before").
5. **Range broader than the kind.** Under the narrowed form, "I want something from the tables & chairs range. A
   table, please." still makes a chair listed there a member of "table". This matches the ORO goal semantics
   (category plus constraints) in every known goal, so it is no blocker. Record it as a known boundary twin.
6. `_request_ranges` also captures "stock" from "find something in stock that matches" (corpus phrasing). It is
   harmless unless an aisle is labelled "Stock". The narrowed form drops it too.
