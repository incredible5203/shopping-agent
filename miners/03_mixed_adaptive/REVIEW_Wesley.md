# Review of the remediated `mixed_adaptive` candidate: Wesley

| | |
|---|---|
| Reviewed artifact | [`agent.py`](agent.py): 172,789 bytes, SHA-256 `1fead359…ea79` (matches `registry.json` and `notes/offline-validation.json`) |
| Change under review | commit `b7d8c6c` "Fix reviewed miner state, ranking, and recovery defects", on top of the audited `5e7da36` |
| Documents reviewed | [REVIEW.md](REVIEW.md) (Kevin's audit, his corrections and the final-status appendix) and [review-remediation-ko.md](../../notes/review-remediation-ko.md) |
| Baseline | [`baselines/v1/agent.py`](baselines/v1/agent.py), unchanged (SHA matches `baselines.json`) |
| Date | 2026-12-03 |
| Method | I read the whole generated bundle and checked each finding's origin against `5e7da36` with `git show`. I ran offline probes with a stub `ProxyClient` and a scripted proxy: no network, no inference, no practice run, no winner code. The state-level probes ran on **each of the three bundles** and gave identical results. The run-level probes (W1, W8-W11) drove each bundle's `run_episode`. W8 was run on all three bundles. The bundles are byte-identical except `BUILD_FAMILY` (L3). Nothing in the repository was changed except adding this file. |

`L####` means a line in this folder's `agent.py`. The three bundles differ only at L3, so the numbers are the same in all of them. `mr:`, `se:` and `ps:` point to `mining_runtime.py`, `strategy_engine.py` and `profile_support.py`, where any fix belongs, followed by `prepare_miners.py`.

---

## 1. Summary

- **The bookkeeping checks out.** Byte counts and SHA-256 hashes, the 17 recorded source and test hashes, and the frozen v1 files all match their records. The offline suite re-runs to **344 passed**.
- **Several fixes are real.** The fixes listed below hold:
  - S1: a malformed planner reply no longer crashes the episode.
  - S5: the guard has no side effects.
  - S11: store changes are scoped, and a shopper-only change no longer makes store facts stale.
  - S12: quotes are kept per scope.
  - S18: display labels and one rephrased retry are in place.
- **This family's own job, handling customer revisions, is where the remediation hurts most (W4).** A plain revision in an approval reply ("Actually make it blue instead") is refused unless the shopper happens to type the store's internal field key. The refusal then makes the requirement plan incomplete, which blocks every buy and decline. Approval flows, which this family uses most, also silently drop a valid approval when the same patch re-sends a requirement with a different quote (W5).
- **Other shared defects:**
  - W1: a first plan with one badly shaped field ends the task at 0 steps.
  - W2: a decline is allowed after one empty search while unopened hits exist.
  - W3: a requirement field guessed at step 0 can never be corrected.
  - W8: all three families now re-plan about once per step.
  - W9: the finish phase, about the last third of each task, runs the planner with a 15 s timeout.
- Nothing here is measured live. Severities are my estimates from offline reproduction, and timing items are marked "needs measurement".

---

## 2. Status of each remediation item

Legend: ✅ holds · ◐ holds, but with a gap (see the W-item) · ✗ the change made this item worse or added a new risk

| ID | Claim in the remediation note | My check | Status |
|---|---|---|---|
| S1 | The patch is checked first and applied atomically | A malformed plan no longer crashes the episode (verified). But one bad optional field throws away the whole patch, and a first plan that fails twice still gives 0 steps (W1). | ◐ |
| S2 | Only inference is retried, and only a bounded number of times | Planner: 2 attempts. Actor: one failed pair ends the episode (W11). | ◐ |
| S3 | Bounded context; the finish phase gets the time budget | Context is capped at 420 KB of JSON, and the finish phase uses a 15 s planner timeout. Neither limit has been measured (W9). | ◐ |
| S4 | Message re-planning and cart confirmation are tracked separately | Holds (code and tests). A cosmetic re-send still drops the approval completion without any signal (W5, present before the fix). | ◐ |
| S5 | The purchase check is a side-effect-free preview | Holds. The guard uses `preview_cart` and never calls `observe_cart`. | ✅ |
| S6 | Rule corrections must be grounded | Explicit corrections work. Restating a rule in an equal but different form (100 vs 100.0) still blocks (W6). | ◐ |
| S7 | Prefixed amounts are parsed; number formats must be explicit | Holds, by code reading (`parse_amount`). | ✅ |
| S8 | Exact `eq`/`ne` is kept | The "leave it unresolved" safeguard the correction promises doesn't exist (W15). | ◐ |
| S9 | Remaining alternatives are re-planned after an observation | Holds, but it fires after almost every step, so the family intervals no longer apply (W8). | ◐ |
| S10 | `opening` reaches the planner | Holds. Treating it as environment text is an open design question (W16). | ◐ |
| S11 | Store changes are scoped to SKU and field; shopper changes don't make store facts stale | Holds (code). `changes.fields` isn't type-checked (W14). | ◐ |
| S12 | Several quotes are kept, each in its own scope | Holds (code). | ✅ |
| S13 | Decline uses per-outcome procedures and proven empty searches | The new empty-search path can decline while unopened hits exist. Before the fix, this case was refused (W2). | ✗ |
| S14 | A "checkout" mention no longer makes a cart tool terminal | The terminal check is fixed. The catalog still marks any tool that mentions checkout as mutating, so a read-only quote tool can't be used (W12). | ◐ |
| S15 | Eligibility is applied before ranking; ties and variant parent rows are handled | Ties and parent rows: fixed. The rule that every candidate must be resolved remains, and it is now stricter: a competitor that is clearly worse but has unknown stock blocks the purchase (W7). | ✗ (new part) |
| S16 | Recovery is bounded | No crash. After 8 withheld actions the episode stops without finishing, as the note says. | ✅ |
| S17 | Profile labels are re-checked against their evidence | Holds. Labels based on the title can't come from the planner (W13). | ◐ |
| S18 | Display labels and one rephrased retry | Holds (code). | ✅ |
| S19 | Revisions must name the field or procedure they change | It blocks unrelated substrings, but also ordinary revisions, and then it blocks every finish (W4). | ✗ (liveness) |
| — | A field guessed in the first plan can be corrected | No path exists (W3). This was present before the fix and isn't in the original audit. | ✗ |

---

## 3. Findings in the shared engine

These apply to all three bundles. Line numbers are the same in each bundle.

### W1. A failed first plan still ends the episode with no action, and the repair retry is blind
**High · introduced in `b7d8c6c` · verified**

- `validate_patch` (L1439 / mr:156) rejects the **whole** patch when any optional field has an unexpected shape. These inputs were each rejected:
  - `ValueError`: `money_unit: null`, `expected_quantities: null`, `budget: "100"`, a requirement with `op: "contains"`, `criteria[].direction: "asc"`.
  - `TypeError`: `voucher: {}`, and a voucher carrying an extra key such as `source_id`.

  The planner can easily emit `money_unit: null` for a task without a budget.
- `refresh()` tries once more, but the only feedback is `type(error).__name__` (L2390 / mr:1128). In the probe, the repair call's `guard_feedback` was exactly `['Plan refresh retained the last valid plan: ValueError']`. At `temperature: 0` with nearly the same context, the second answer will very likely repeat the first.
- If the first refresh fails, `if not refresh(): return dialogue` (L2394 / mr:1133) ends the task with **zero environment steps**. Probe: `plan(money_unit=None)` gives 0 steps after 2 planner calls. Before the fix, an S1-type malformed plan crashed the episode; now it returns quietly. Under the upstream scoring the result is the same "did not finish". The difference is that the validator now rejects more shapes than the ones that used to crash.
- Later in the episode, an invalid field that keeps recurring freezes the plan without notice. Requirements, roles, approvals and cart projections in those patches are all thrown away.
- **Direction:** normalise invalid optional fields, or drop them with a named diagnostic, instead of rejecting the patch. Keep all-or-nothing behaviour only for the requirement and procedure ledgers. Put the validation message (field and reason) into the repair feedback.

### W2. Decline is now allowed after one empty search, even when unopened search hits exist
**High · introduced in `b7d8c6c` (S13) · verified**

- Before the fix (`5e7da36` mining_runtime.py:695-703), the guard refused a decline when no candidates had been assessed. Its comment said evidence is "never inferred from a failed lookup or an empty initial sample". The fix added `(not assessments and total != 0)` (L2223 / mr:956). With no opened candidates and a cited search whose total is 0, the decline now passes.
- `engine.candidates` only holds **opened** products, so search rows that were never opened don't count.
- Probe: search `red widget` returned 5 rows (`total 5`, `has_more false`), none of them opened. Search `crimson widget with gold trim` returned `total 0`. With `decline_evidence` citing the second search, the guard returned `(True, 'decline procedure is ready')`.
- Impact: declining when a purchase was correct scores 0. The remediation note says "기존 적격 후보가 있으면 새 빈 검색만으로 거절하지 않는다", but that only holds for candidates that were opened.
- **Direction:** treat unopened search rows for the item as pending candidates, so they block a decline until they're opened or excluded. Or require that no other search for the item returned rows. Otherwise, restore the earlier rule.

### W3. A requirement field guessed in the first plan can never be corrected
**High · present before the fix, not addressed · verified**

The first plan is compiled at step 0, before any product is opened (L2394). The prompt still asks for the "exact observed property name". If the planner guesses `colour` and the store's key is `color` (or `size` vs `shoe size`, or a nested `specs color`), there is no way to correct it:

- **Same id, corrected field.** `revision_allowed` refuses it: the source is the query (L1494), and the field-identity check fails (L1506 / mr:225). That adds a diagnostic, which makes `requirements_complete` false (L1573 / mr:292). Probe result: `['requirement revision lacks evidence for its original field']` and `requirements_known False`.
- **New id with the correct field.** The old requirement stays and is unknown for every candidate. Probe result: `Assessment('unknown', unknown=('colour',))`.
- **Dropping the old requirement by citing the query.** Refused (L1539). Probe result: both ids remain.

Impact: every buy and every decline is blocked for the rest of the episode.

**Direction:** let a requirement's `field` be re-bound to a key actually observed on an opened product for that item, if the id, item, op, value, unit and the original quote are unchanged and no approval depends on it yet. Alternatively, tell the planner to leave field-bound requirements out (with `requirements_complete:false`) until the first products are opened. Value, op and `hard` stay protected either way.

### W4. The S19 permission refuses ordinary revisions, then blocks every finish
**High for mixed_adaptive, Medium for the others · new mechanism · verified**

- A `requirement_updates` permission needs the internal field key to appear, case-insensitively, as a substring of the shopper's quote (L1499 / mr:218).
  - Too strict: shoppers don't say store keys such as `specs material body`.
  - Too loose: the match has no word boundary, so `size` matches inside "oversized" and `age` inside "message".
- A revision made in reply to the approval message doesn't count as a field question (L1503) or as a scoped question. Only this permission path is left.
- Probe: the approval reply is "Actually make it blue instead". The planner sends the requirement with value `blue` plus a `requirement_updates` entry with that quote. The value stays `red`, a diagnostic is added, and `requirements_known` becomes False.
- Any diagnostic makes the requirement plan incomplete (L1573). It also blocks the buy/decline guard (L2207) and approval completion (L1715). So the note's "불확실할 때 기존 조건을 보존한다" in practice means **no finish at all** while the planner keeps proposing the revision. If the planner gives in and keeps `red`, the agent buys exactly what the shopper just revoked.
- **Direction:** accept a value change for a named requirement id when the new value is grounded in a fresh shopper message that replies to the current state. The id already scopes it to one field. Keep the stricter permission for `hard`→soft changes and withdrawals. If a lexical check stays, match on word boundaries. Also consider letting a revision diagnostic block only finishes that depend on that requirement, instead of the whole plan.

### W5. Approval completion is silently dropped when the same patch re-sends a requirement or procedure with a different quote
**Medium-High · present before the fix, not fixed by S4 · verified**

- `old_requirements != self.requirements` (L1575 / mr:294) and `old_procedure_specs != self.procedure_specs` (L1605 / mr:326) compare whole dicts, including `quote` and `source_id`.
- When a requirement or procedure is re-sent with the same meaning but a different quote, `approval_floor` rises to the current step before `completed_procedures` is processed. The approval reply comes from that same step, so it then fails `int(source_id) > approval_floor` (L1712).
- Probes (the control case completes the approval):

  | Re-sent in the completion patch | Result |
  |---|---|
  | Requirement with quote `"one red item"` | `completed {}`. `requirement_revision` didn't change, but `approval_floor` became 4. |
  | Approval procedure with a different quote | `completed {}` |
  | Requirement re-sourced to the reply "Yes, the red one is fine" | `completed {}`, with **no diagnostic**, so the planner gets no signal |

- Impact: the agent has to ask for approval again, which costs a question and steps. This can repeat until `questions_limit` runs out.
- **Direction:** raise the floor only on changes in meaning. For requirements that means field, op, value, unit, item and `hard`. For procedures it means flags, dependencies, steps, questions and `applies_to`.

### W6. Protected rules are compared as text
**Medium · present before the fix (rest of S6) · verified**

- `_stable(old) != _stable(new)` (L1616 / mr:337) treats each of these as a rewrite: `100` vs `100.0`, `"credits"` vs `"Credits"`, and criteria with or without `"order": []`. A rewrite without permission or correction adds a diagnostic. Until the planner stops restating the value, the buy guard refuses and approval completions in those patches are dropped.
- Probe: budget `100`, then `100.0`, gives `'request rule cannot be silently rewritten: budget'`. The approval completion in that patch is dropped, and a buy returns `(False, 'the requirement/procedure plan is unresolved')`. A later plan that leaves out `budget` recovers.
- **Direction:** normalise before comparing: numbers through `Decimal`, `money_unit` through `_label`, and criteria with their defaults filled in.

### W7. The best/cheapest gate is blocked by competitors that can't win
**High, Critical for multi_optimizer · partly introduced in `b7d8c6c` · verified**

- The guard (L2243-2253 / mr:980-982) refuses unless `ranking.unresolved` is empty. Since `b7d8c6c`, each competitor's purchase eligibility (stock, price and unit, cost, budget) also decides whether it is resolved (`rank(eligibility=…)`, se:462-509). Before the fix, only hard constraints did.
- **Probe A (already in S15a):** an opened, unrelated product with no `color` attribute is unknown. The cheapest buy of `a` is refused.
- **Probe B (new):** competitor `b` is red but costs 95, more than `a` at 90, and has no stock field. `b` is unresolved, so the cheapest buy of `a` is refused even though `b` can't beat it.
- In worlds that require quotes, every unquoted competitor is pending (`current_cost` returns incomplete evidence, L1864). So every opened candidate for the item needs its own valid quote.
- **Direction:** a candidate whose ranking values are known and strictly worse than the chosen line's can't change the optimum. Only unresolved candidates with unknown or no-worse ranking values should block. For quotes: a final total can only raise the computed cost (L1081), so a competitor whose computed cost already exceeds the chosen line's verified total needs no quote. Separately, decide and document how unrelated opened products are taken out of an item's scope.

### W8. The S9 fix re-plans after almost every step, so the family refresh intervals no longer matter
**Medium-High · introduced in `b7d8c6c` · verified**

- After each action, `changed` is true whenever state changed or the action is new (L2485). Any optional work still queued then triggers `queue_needs_refresh` (L2487-2491 / mr:1226).
- Probe, with a planner that offers 4 optional reads each time:
  - All three families made **8 steps with 9 planner calls**.
  - At 12 s per planner call, single_precision and mixed_adaptive both reached 17 steps within the 270 s deadline.
- Impact: the refresh intervals of 5, 3 and 2 steps no longer do anything, which removes one of the three family differences. Planner calls now roughly equal steps, which puts pressure on the 80-call cap and the deadline in every family. The audit's original F2/S3 concern about call volume now applies to all three.
- **Direction:** re-plan only when an observation invalidates queued items, for example when it changes a candidate, requirement or cart those items depend on. Otherwise keep the family interval.

### W9. The finish-phase time limits are unmeasured and may starve the planner
**Medium · introduced in `b7d8c6c` · needs measurement**

- `finishing()` is true for the last `reserve = max(3, (max_steps+2)//3)` steps, or the last 60 s (L2286, L2308). That is roughly the last third of every task. In that phase:
  - the planner gets a 15 s timeout and `max_tokens` 2500 (L2356, L2377). The probe confirmed the switch from 45 s to 15 s.
  - environment calls get a 10 s timeout (L2470).
- A buy or decline needs a refresh in the same step (L2449-2451), and an approval reply sets `must_refresh`. A timed-out refresh in this phase therefore blocks the finish.
- `context_limit` is 420 KB of JSON (L2299). By rough estimate that is about 100K tokens or more, which may come close to the model's context window once 5000 output tokens are added, and it is slow to prefill. This was not measured.
- **Direction:** on the practice world, measure planner latency against context and plan size. Bound the context in tokens, with a margin below the model window. Set the finish-phase timeout from measured p95 latency.

### W10. One failed environment call still crashes the episode, though retrying the same step is safe
**Medium · present before the fix; finish-phase timeout shortened to 10 s in `b7d8c6c` · verified**

- A `None` result raises `RuntimeError` (L2472-2473 / mr:1212). `ProxyClient(max_retries=1)` makes one HTTP attempt and returns `None` on a timeout or non-200 (`public/oro/src/agent/proxy_client.py:430-490`). Probe: one `None` result made `agent_main` raise.
- The validator caches each step's response. An identical `(step, action)` gets the cached result with `replayed: true`; a different action for the same step is refused (`public/oro/subnet/validator/session_registry.py:360-363`). Re-sending the identical envelope therefore doesn't run the action again.
- **Direction:** retry the identical envelope (same step, same action) a bounded number of times within the deadline. Confirm with the team that this isn't a "replay" under AGENTS.md, and record the decision.

### W11. One actor inference failure ends the episode
**Medium · present before the fix (rest of S2) · verified**

- On the actor path, `PlanningFailure` leads to `break` (L2432-2434 / mr:1171). `inference()` makes 2 attempts with a 0.25 s backoff. Probe: with the actor endpoint down, the episode took 0 steps after 2 HTTP attempts.
- **Direction:** after an actor failure, keep looping (re-plan, or retry after a backoff scaled to the remaining time) until the deadline check stops it.

### W12. A read-only tool whose description says "checkout" still can't be used as a read
**Medium · present before the fix (rest of S14) · verified**

- `ToolCatalog` marks any description matching `\bcheckout\b` as a mutating `other` tool (L348 / ps:348). The guard refuses to relabel `other` as offer, detail or search (L2154). The S14 fix only anchored the terminal check.
- Probe: `GetQuote`, described as "Returns the final checkout total including shipping…" and labelled `offer`, got `(False, 'a mutating tool cannot be relabeled as an unguarded read')`. `cost_quotes` only accepts offer, detail, compare or cart_view sources (L1812). In a world that requires quotes, this means nothing can be bought.
- **Direction:** anchor the catalog regex the same way as the terminal check. Or let a planner read role stand when the tool name has no mutating verb and the description's verb is a read ("returns", "shows", "gets").

### W13. The planner can't install a profile label based on the title
**Low · verified**

`set_label` supports `@title` and `@description` (L172). `LivePlan` only accepts evidence fields that are attribute keys (L1669 / mr:390). Probe: a label with `['@title']` stays `unknown`, while calling `set_label` directly returns True. The planner prompt says to use "titles and attributes". **Direction:** allow `@title` and `@description` in the `LivePlan` filter.

### W14. `changes.fields` is not type-checked
**Low · verified**

- With an environment source, `fields: null` raises `TypeError`. The whole patch is then thrown away, including a valid approval completion.
- `fields: "@price"` is split into characters, so the stale marks become `{'@','c','e','i','p','r'}` (L1649-1651 / mr:370).

**Direction:** check in `validate_patch` that `fields` is a list of strings.

### W15. S8: the correction promises "unresolved", but the code still passes a partly overlapping exclusion
**Medium · present before the fix · verified**

- Agreed: substring or synonym equality must not be added. But the REVIEW appendix says unconfirmed meaning relations should be "명시적으로 unresolved로" (left explicitly unresolved). `_compare` (L831-861 / se:391-414) doesn't do that: `ne 'black'` passes "Jet Black" (True), and `eq 'black'` fails it (False). Nothing marks the relation as unresolved.
- Returning **unknown** when one normalised label's tokens are a subset of the other's doesn't merge anything. It costs a question or a re-read, never a false pass or a false exclusion.
- **Direction:** for string `eq`, `ne` and `one_of`, return `None` when the labels differ but one token set contains the other. Tell the planner how to resolve such cases: with a question, or with `one_of` over the observed values.

### W16. `opening` is treated as environment text
**Design question · not verified**

- The S10 fix gives `sources['opening']` the environment role (L2290 / mr:1024). Requirements that only appear in the opening therefore can't be grounded, because `grounded()` defaults to shopper sources only.
- The public reference agent appends the opening to the shopper's request (`public/oro/src/agent/environment_agent.py:46-47`). The validator test uses `{"greeting": "hello"}`. What race worlds put there isn't published.
- If shopper requirements appear only in the opening, `requirements_complete` can't become true and the agent can't finish. Make this an explicit decision and back it with a test.

---

## 4. Findings specific to `mixed_adaptive`

**MA1. W4 is High for this family: legitimate revisions are refused, and the refusal blocks every finish.**

- The audit's F7 asked that unrelated later messages must not relax a requirement. The fix does block that.
- But it also blocks ordinary, field-specific revisions unless the shopper's own words contain the internal key as a substring (L1499).
- Replies to the approval message can't use the field-question path (L1503).
- The resulting diagnostic marks requirements incomplete (L1573), so the agent can neither buy nor decline while the planner keeps proposing the revision. If the planner instead keeps the old value, the agent buys what the shopper just revoked.

Suggested rule: a value replacement for a named requirement id, grounded in a fresh shopper reply that contains the new value, is in scope. Keep the explicit-permission path for `hard`→soft changes and withdrawals.

**MA2. W5 matters most here.** This family runs the most approval and re-approval cycles. Any requirement or procedure that is re-sent in the completion patch with a different quote or source raises `approval_floor` and drops the approval without a diagnostic. Re-citing a requirement to the newest shopper reply ("Yes, the red one is fine") is a natural thing for a planner to do, and the probe shows it drops the approval. Each lost approval costs a question from `questions_limit`.

**MA3. Planner call volume is no longer this family's alone, and it is still unmeasured (W8, W9).** The audit's F2 called the 2-step interval the riskiest. Since `b7d8c6c`, every family re-plans after nearly every step (9 planner calls per 8 steps in the probe), so the interval no longer separates this family from the others. The 270 s deadline and the 15 s finish-phase planner timeout now limit all three.

Measure on the practice world before relying on any of these:

- planner seconds per call
- context bytes
- calls per task
- the share of finish-phase refreshes that time out

**MA4. Change handling (original F3/S11) holds, with one gap.**

- Fixed:
  - Store changes with `keys` and `fields` are scoped to SKU and field and timed by step (`fact_floors` and `offer_floors`).
  - Shopper-only changes no longer touch store facts (L1647).
  - A change event without a scope still invalidates everything, which is conservative and intended.
- Remaining gap: a malformed `fields` value discards the whole patch or splits into characters (W14).

**MA5. References (original F4) are partly wired.** Requirements can now carry `reference` to an opened product, and `unit_relations` can install conversions read from an actual observation. References that point to a product not yet opened add a diagnostic, which blocks finishing until it is opened. That is acceptable, but it should be documented as intended.

**MA6. Opening text (W16).** This family is the most likely to meet conversational openings. Decide whether shopper requirements stated only in `opening` can be grounded.

---

## 5. Notes on `notes/review-remediation-ko.md` and the REVIEW.md appendices

**Verified as stated:**

- The offline suite passes: **344 passed** (re-run with pytest 9.2.0 on Python 3.12.3).
- Candidate byte counts and SHA-256 hashes match `registry.json` and `offline-validation.json`.
- All 17 recorded source and test hashes match.
- The three frozen v1 files still match `baselines.json`.

**Corrections in the REVIEW.md appendix that I agree with:**

- S3: a 270 s and 8 s margin existed.
- S6: diagnostics reset on every `apply()`.
- S12: quotes were not permanently limited to one.
- S17: labels survive an identical re-read.
- Pareto: accepting any frontier member is correct.
- The cache point: the review cache isn't read, but ranking still happens.
- S15: the coverage proof must not be removed.

Where the note says more than the code does:

| # | Statement in the note | What the code does |
|---|---|---|
| D1 | S2·S3·S16: "계획 오류는 제한 복구한다" | The repair attempt only sees the exception's class name. A failed first plan still ends the task with no action (W1). |
| D2 | S13·S14: "기존 적격 후보가 있으면 새 빈 검색만으로 거절하지 않는다" | This only covers opened candidates. The note doesn't say that the change loosened the earlier "never from a failed lookup" rule (W2). |
| D3 | S15: "구매 적격성을 순위 계산에 적용" | This makes every competitor's stock and cost a precondition for buying, which is stricter, not looser. It blocks even competitors that are clearly worse (W7). |
| D4 | S19 and the paragraph after the table: "불확실할 때 기존 조건을 보존한다" | A refused revision makes the whole requirement plan incomplete, which blocks every buy and decline (W4). |
| D5 | S9: "관찰 변경 뒤 남은 선택 대안을 재계획한다" | The trigger fires after almost every step. Family refresh intervals no longer apply, and planner calls rise to about one per step (W8). The note doesn't mention this. |
| D6 | REVIEW appendix, S8: "미확인 의미 관계는 명시적으로 unresolved로" | No code path does this. `ne` passes partial overlaps (W15). |
| D7 | "기존 270초/8초 여유를 유지" | The fix also added new constants: 15 s and 10 s finish-phase timeouts, 2500 output tokens, a 420 KB context bound, 8 withheld actions and 2 repairs. None of them is listed as an unmeasured assumption (W9). |
| D8 | "이전 226개에 리뷰 회귀 118개를 추가" | 344 is confirmed. 226 can't be checked, because `offline-validation.json` only keeps the latest run. Keep the previous run's record too. |
| D9 | REVIEW.md, "이번 후속 작업의 구현·검증 구분" | This interim section still says that live wiring is pending and the final numbers aren't confirmed. The "최종 반영 결과" section below it replaces it. Merge the two, or label the interim one as history, so the file doesn't give two different statuses. |
| D10 | Fix commit | The note names the reviewed commit `5e7da36` but not the fix commit `b7d8c6c`. Add it so readers can diff. |

## 6. Suggested order for the next round

1. **W1, W3, W2.** These are small changes, and each one decides whether a whole class of tasks can finish at all.
2. **The family's main finding** (section 4), then **W5, W6, W14, W13**, which are cheap ledger fixes.
3. **W8, W9, W10, W11**, decided on measurements. Run the practice world with `v1`, `5e7da36` and the current candidate, and record for each task: finish rate, failure category, planner calls, planner seconds and context size.
4. Add a regression test for each W-item. The probe inputs listed in each finding fit as-is into the helpers of `tests/test_mining_runtime.py` and `tests/test_review_runner.py`.

## Appendix: how the probes were run

- The bundle was loaded with `importlib`, with a stub `src.agent.proxy_client` in place.
- Fixtures followed `tests/test_mining_runtime.py`: `QUERY`, `TOOLS`, `plan()`, `requirement()` and `record()`. They also included an approval procedure with `applies_to: buy`, a cart role with `id_path` and `quantity_path`, and the cart at step 3. An approval was asked at step 4 and its reply completed at step 4.
- Run-level probes drove `run_episode` with a scripted proxy and a fake clock, in the style of `tests/test_review_runner.py`.
- Nothing contacted the network, used paid inference, or ran archived winner code.
- The probe scripts are not part of this commit. Each finding above gives the exact inputs and results.
