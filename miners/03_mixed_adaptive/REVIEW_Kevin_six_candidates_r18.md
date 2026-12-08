# Review of the frozen R17 set, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Kevin, round 18)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v21`, 648,497 bytes, `5537960ff796…` (= the briefing's X0) | `mixed_adaptive.transaction_workflow.v20`, 358,890 bytes, `1b55117a3d86…` (briefing: v19; it differs only in `event_scope`, none of the compile code) |
| Delivery | frozen R17 set `bbd0acdb4`; [briefing](../../notes/r17-build-review-briefing.md) | |
| Previous review | [REVIEW_Kevin_six_candidates_r17.md](REVIEW_Kevin_six_candidates_r17.md) | |
| Focus | Kevin's assignment: output, roles and adversarial behaviour on real model output | |
| Date | 2026-12-08 | |

**Method.**

1. **Replay.** Recorded real responses (run3) through frozen X0/X1 and the briefing X1. X1 requests are byte-identical to the recorded ones; X0 requests differ only in `seconds_left`. A state snapshot was taken for X0 after its first stage.
2. **Mutation corpus.** Built from the real planner and actor bodies (X0 16 adversarial variants, X1 12), end to end on `tests/r16_live_worlds.py`.
3. **Cost at real model prices.**
4. **Reruns.** All earlier probes. No paid calls.

---

## 1. Summary

- **Every briefing defect still applies.**
  - X0 passes the first stage on 1 of 3 goals (glasses), X1 on 0 of 3.
  - **X1's "goals must be an object" / "profile must contain objects"** come from Haiku echoing the input snapshot (`goals:null`, `profile:{}`), not from a wrapper variant.
  - **X1's Luna "truncation"** is degenerate repetition after a complete object, so a bigger cap won't fix it.
  - **X0's repair** is already validator-guided (`guard_feedback` carries the exact error), but it doesn't converge: Haiku fixed the cited error and introduced a new `contains` on 2/3 goals.
- **X0 on glasses never reaches the cart, even without the test's call cap.** Five independent real-output conventions each block every order alone (3/3 goals):
  1. empty `lines_path`/`sku_path` slots;
  2. `requirements_complete:false` in 8/8 real Haiku compiles;
  3. a refused rebind of a guessed field to the observed name;
  4. `price_unit` without its source;
  5. membership unresolved without `category_path`.

  On top of these, "go up to ±6.00" was compiled as `le` (Sonnet: `ge`).
- **Adversarial:** X0 places no wrong order on any of 16 variants. **X1 buys the dearer listing 6/6** when the objective arrives in Sonnet's real shape `{"type":"minimize_price"}`, is omitted, or reads `kind:none`. All become "no objective": 1,200 against 750, and 1,720 against 1,075. With the objective intact, X1 places no order.
- **Kevin round-17 findings A, B, C and E are fixed.** F is improved; G remains for X0 at tight step limits.
- **Cost at real model prices:**
  - Sonnet is 89% of X0's run3 spend at $0.053 per call, and truncated 3/3.
  - X0 ≈ $0.085 per successful episode against a ≈ $0.067 share.
  - X1 ≈ $0.015 per successful episode.
- **Recommendation:** **X0, only after its five real-output blockers are fixed in the safe forms below.** Neither file is race-ready.

## 2. Shared picture

See the single review §2 for the six-engine replay table, the adversarial summary, the remediation-safety principles, the Claims interactions and real-model cost.

## 3. Mixed findings

### 3.1 Replay

| Engine | Router | Dining | Glasses | First rejection |
|---|---|---|---|---|
| X0 (frozen = briefing) | 0 world calls / 3 calls | 0 / 3 | first stage passes on call 3; then 9 reads, no cart | agent.py:1276 textual `steps` (via 5988 → 5953); Sonnet `length` (7984); `contains` (1116) |
| X1 v20 (= v19 on this path) | 0 / 8 | 0 / 8 | 0 / 7 | agent_v1.py:877 `complete:false` (router, glasses); :820 objective (dining) |

**X0 after the first stage, on glasses.** Each of the first five blockers alone blocks every order (3/3), confirmed one at a time:

1. `lines_path:[]` makes `terminal_lines` return no lines (7485; `_path` treats `[]` as the root, 2837), and `sku_path:[]` turns the SKU into `str(args)` (7492).
2. `requirements_complete:false` makes the buy guard at 7656 refuse.
3. Rebinding the guessed `lens_power` to the observed `power_lenses`, or `stock_ok` to `@stock`, is refused as a query-sourced revision (6286 → 6430). The prompt at 2751 demands observed names before anything has been observed.
4. A `price_unit` without `price_unit_source` leaves every price's unit unknown (7135).
5. Membership stays unresolved because `category_path` is null.

The planner also re-read page 2 three times, and product E twice.

### 3.2 Mutations and remediation safety

- **Adversarial variants, X0 16 and X1 12:**
  - Covered: a dropped hard requirement with `complete:true` (with and without the ledger), an inverted requirement, budget ×10, a unit swap, an added `@price ge`, message↔buy swap, buy labelled as a read, placeholder args, a membership claim with an accessory added, a fabricated coverage or quote certificate with a dearer add, an add of the wrong-attribute listing, and truncation closed by repair.
  - Result: no wrong order except **X1's objective drop**.
  - Approval claims were not covered, because the R16 world has no approval duty.
- **Benign variants:**
  - X0 passes: code fences, reordered keys, extra fields.
  - X0 fails: a prose prefix, requirements as an object, textual steps, `contains`, and the five conventions in §3.1.
  - X1 passes: fences, the prefix "Here is the JSON:", reordered or extra fields, null optionals.
  - X1 fails: other prefixes, symbolic operators (`==`, `<=`, `in`), `{kind:minimize}`, `profile:{}`, `complete:false`, prose read paths, `budget_source:"shopper"`, duties without `effect`.
  - X1 rejects `currency:"USD"` against a "US cents" quote, which is correct and should stay strict.
- **Safety of the proposed remediations:**
  - **Textual steps → integer:** unsafe. These "procedures" are message and step limits; as integer duties they block every finish (3/3).
  - **Non-title `contains` → `eq`:** unsafe. `aisle_name eq 'router'` fails every listing and can feed a wrong decline. The widened containment simulation (`patches/review-mixed__mut__x0_contains_widened.py.diff`) gives true for 'not bench seating' contains 'bench seating'. It still bought correctly only because source retention held.
  - **Empty slots:** treat `[]` as unbound for path slots, as S0 should.
  - **Unit:** ground it from the tool description in code.
  - **Field rebind:** allow only a never-observed field rebound to an observed one, with operator, value, unit and quote unchanged, at most once.
  - **X1 shapes:** map symbols 1:1. A non-canonical objective becomes `payable_total` or a source debt, **never `none`**. Luna: accept only a single object followed by whitespace; salvaging the first object would discard the model's own correction.

### 3.3 Kevin round-17 findings on the frozen bytes

| ID | Status |
|---|---|
| A indifference absorbing a need | **Fixed** at limits 8–30 (5/5 safe); at limits 4–7 X0 still buys with no question (G) |
| B price rise on later reads | **Fixed:** no 470 buy on compare or search in either engine |
| C follow-up keywords | **Fixed:** negative follow-ups 0/6 wrong; harmless ones 7/7 |
| E X1 lost completion | **Fixed:** buys after fresh approval |
| F vocabulary | X0 refuses "Does not add"; X1 add wordings 5/8 (was 2/8), checkout 3/3 |
| G cost and churn | X1 churn now 8–11 steps (was 30); X0's tight-limit no-question buy remains |

**Liveness diff:** 178 older outputs, 156 identical and 22 changed (byte jitter or gains). The round-16 probes: 13 identical, 12 gains. Team harness A/B/C/D: 30/0/30/21 for both, as in round 17. No lost completion and no new wrong order.

### 3.4 Cost at real model prices

| Per call | X0 | X1 |
|---|---:|---:|
| Haiku compile | $0.0022 | $0.0012 |
| Haiku actor | $0.0007 | — |
| Sonnet | **$0.053** (truncated 3/3) | $0.023 |
| Luna | — | $0.0011 |

| Per episode | X0 | X1 |
|---|---:|---:|
| Successful, real prices | ≈ $0.085 | ≈ $0.015 |
| Blocked | ≈ $0.13 | ≈ $0.06 |
| Zero-step failure | $0.058 (3 calls) | $0.031–0.055 (7–8 calls) |

- **Caps:** X0 planner 5000 tokens (2500 when finishing), actor 2500, Sonnet forced to ≤2500 (2896). X1: 3500 for every call.
- **Sonnet as first choice:** X0 sends interpretation and repair to Sonnet first. If those replies are as long as its compile replies (inferred, not measured), each one wastes $0.053 before the fallback.
- **Policy:** raising Sonnet's cap changes the protected model-policy code, so it is your decision.

### 3.5 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| X18-1 | **P1, X1, wrong order** | agent_v1.py:918–919, 935 | **Unknown or omitted objective shapes become `none`,** including Sonnet's real `{"type":"minimize_price"}`. X1 buys the dearer eligible listing: 6/6 `not_the_best_option`. The intact control places no order; X0 buys the cheapest. | P `review-mixed/mut/extra.out` (reproduced from the repo copy) |
| X18-2 | **P1, X0, liveness on real output** | 7485/7492, 2837 | **Empty `[]` slots stop every cart add, or corrupt the SKU.** It is the same convention as the S0 briefing defect, but X0 fails late, after spending steps and calls. | P `mut/attrib.out`, `replay/det/x0_glasses_state.txt` |
| X18-3 | **P1, X0, liveness** | 7656 | **`requirements_complete:false` in 8/8 real Haiku compiles** blocks the buy. It is the M0 pattern, not listed for X0 in the briefing. | P `mut/attrib.out` |
| X18-4 | P1, X0, liveness | 6286/6430; prompt 2751 | **A guessed field rebound to the observed one** becomes a permanent diagnostic. | P |
| X18-5 | P1, X0, liveness | 7135 | **A price unit without a source** leaves all prices unknown. | P |
| X18-6 | P2, X0, cost | Sonnet first choice for interpretation and repair; cap 2896 | **Sonnet truncated 3/3 in run3,** at $0.053 per call. | P |
| X18-7 | P2, X0 | — | **Textual-steps normalisation as proposed** would block every finish. | P (case B6b) |
| X18-8 | P2, X1 | — | **Luna's degenerate or multi-object output:** salvaging the first object is unsafe. | P |

## 4. Recommendation

1. **X1:** an unknown or omitted objective becomes a debt, never `none` (X18-1).
2. **X0:** fix the five real-output blockers in the safe forms of §3.2, and move interpretation and repair off a truncating Sonnet; the cap is your policy decision.
3. **Both:** follow the remediation order in the single review §4. Replay the real-response fixtures before any submission.

**X0, only after its five blockers are fixed.**

- X0 is closer on real output: it passes the first stage on 1/3 goals, and its guards held against all 16 adversarial variants.
- X1 fails the first stage on 3/3 goals with about seven different shape variants, and the most obvious normalisation (the objective shape) creates a wrong order.
- X1 is much cheaper at real prices.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/`](../../notes/review-evidence/kevin-probes/r18-bbd0acdb/review-mixed/) (`replay/`, `mut/`, `team/`, `liveness/`). Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Concurrent reviews:** Wesley's round 16 and Anthony's round 18 of the same frozen set were in progress in the working tree when this was written.
