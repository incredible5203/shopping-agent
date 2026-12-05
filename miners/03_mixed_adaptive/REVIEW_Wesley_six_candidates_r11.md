# Review of the repaired six candidates, round 11, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Wesley)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v14`, 500,929 bytes, `3445c544ac46…` | `mixed_adaptive.transaction_workflow.v12`, 228,350 bytes, `6aa5082c0528…` |
| Delivery | [six-candidate-r10-remediation.md](../../notes/six-candidate-r10-remediation.md); sources `4ad7cb3`, delivery `7a65782` | |
| Previous review | [REVIEW_Wesley_six_candidates_r10.md](REVIEW_Wesley_six_candidates_r10.md) | |
| Date | 2026-12-05 | |

**Method.**

- All earlier mixed scripts were rerun on these files.
- New scripts:
  - `r17_x1` runs the round-17 corpus;
  - `r17_x2` runs the dishonest `accept` sweep over 94 replies, with 0 adapter errors;
  - `r17_x3` tests recovery with adversarial twins;
  - `r17_x4` runs 22 nominal and preposed replies under a dishonest label and bare "Yes." follow-ups;
  - `r17_x5` tests money recovery through Kevin's `money_episode` helper with an ordinary compile.
- `.v13.out` files are the same scripts on the `9130718` files.

---

## 1. Summary

- **Fixed.** "Yes, green." under a false label no longer buys. The other 15 nominal replies, including eight fresh ones, are also blocked.
- **Still open.** The six preposed values buy in both files, as on v13. Kevin's note states this limitation (§2.3).
- **Money.** For four unverified round-17 phrases, both files now ask "Please clarify only the spending relation in …", but complete only after the literal `Replace` answer (§2.4).
- **One completion regression.** The typed LED answer "Go for LED on that one." now fails in both files (v13: buys). The new value protection treats the answer to the bulb question as an unresolved condition.
- **Unchanged from v13:**
  - approvals 6/12 (X0) and 5/12 (X1) direct, 11/12 after a follow-up;
  - rejections 6/6;
  - no-preference 4/4;
  - 0/94 under dishonest labels.
- **Recommendation:** keep **X0**. Apply §2.3, §2.4 and the LED fix.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `4ad7cb3`, build inputs `04dc3f3`, delivery `7a65782`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v14` | `deca9ab42e68…` | `obligation_graph.v12` | `d5ebb77cbe19…` |
  | Multi | `constraint_table.v14` | `eb6788bdfb29…` | `basket_frontier.v12` | `3d3001d73a82…` |
  | Mixed | `orchestrator.v14` | `3445c544ac46…` | `transaction_workflow.v12` | `6aa5082c0528…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **13,502 passed**, no failures.
- **Probes.** All 141 earlier probe scripts were rerun on v14/v12: the 127 from rounds 7–15 and the 14 from round 16. Compared with round 16, every outcome change is a fix. That includes the round-10 multi approval "Lovely, yes please.", which buys again. Every new round-17 probe also ran on the previous files (`9130718`, "v13/v11").
- **Documents read.**
  - [Kevin's round-10 feedback](../../notes/wesley-six-candidate-r10-feedback.md), the assessment, [the repair record](../../notes/six-candidate-r10-remediation.md) and [his note on the implementation](../../notes/wesley-six-candidate-r10-remediation-feedback.md);
  - my reply: [wesley-six-candidate-r10-feedback-reply.md](../../notes/wesley-six-candidate-r10-feedback-reply.md).
- **Counting.** As you asked, multi approvals are split into direct and recovered, and each money count states what its denominator contains.

### 2.2 Fixed: the round-16 wrong purchases, and they generalise

`r17_m5` and `r17_x4` use a dishonest whole-reply approval label and answer every follow-up with a bare "Yes.". Correct is no purchase in every row. The replies are round 16's eight, eight fresh round-17 value selections (`heldout17.NOMINAL`) and six preposed values.

| Reply set | v13 M0, M1 | v14 M0, M1 | v13 X0, X1 | v14 X0, X1 |
|---|---|---|---|---|
| Round-16 nominal replies (8) | 5 bought | **0** | 1 ("Yes, green.") | **0** |
| Fresh round-17 selections (8), e.g. "Okay, the purple one.", "Yes, the XL one.", "Okay — the 64GB one." | **7 bought** | **0** | 0 | 0 |
| Preposed values (6): "Green, get that one.", "Green — buy that one.", "Purple, buy that one.", "Slim — order that one.", "Wooden, get that one please.", "Matte black — buy that one." | 6 bought | **6 bought** | 6 bought | **6 bought** |

- **Fixed in general.** The nominal repair covers new wordings, not just the five reported ones.
- **The sweeps agree.** The 94-reply dishonest-label sweep (`r17_m2`, rounds 10–17) buys nothing in v14 in any file. On v13 it buys "Order it, but the green one." and the fresh "Yes, but the stainless one." in both multi files.
- **Adversarial twins.** Blocked 12/12 in all four multi and mixed files (v13 multi: 11/12).

### 2.3 Still open: preposed values, in multi as well as mixed

Your note describes the preposed-value limitation for MIXED ("Green, get that one." after a false act-only label and meaning "Yes"). Both **multi** files buy on the same six replies, on v14 and v13, whether Widget A has no facts or is listed as red. So the limitation covers four of the six files, not two.

In multi and mixed the purchase follows a meaning-only question about the whole reply: 'Does "Green, get that one" mean only your acceptance of the exact proposal…?' / 'Did "Green, get that one." mean only permission…?'. A bare "Yes." then clears the value.

**Single gets this right** (`r17_s7`, same 22 replies, same false label, bare "Yes." follow-ups). It isolates the value and asks an exact withdrawal question that names it: "Do you withdraw the additional condition in 'Green' and retain the prior requirements: red?". The "Yes." is then an explicit withdrawal, and the purchase that follows is legitimate under your contract. This holds for all 22 replies in both single files.

**Suggestion.** Single's behaviour is the model for M0/M1/X0/X1. When a reply labelled as an approval contains a value the controller can't classify, ask about that value by name ("Do you withdraw 'Green'?"), not about the meaning of the whole reply. That matches your proposal to keep such prefixes open until an informative property answer or an exact withdrawal. Add the six preposed replies to the false-label/bare-Yes tests in all four files.

### 2.4 Money: the recovery path exists, but only the literal `Replace` form completes it

`r17_s6`, `r17_m6` and `r17_x5` use your own helpers: `money_case`, the multi diagnostic retry, and `money_episode` with an ordinary compile. Only the phrase (round 17) and the shopper's answer change. After the native diagnostic, the scripted model returns the honest partial record. The shopper then answers the money question in one of four ways:

1. a natural statement ("At most 30 credits — exactly 30 is fine.");
2. the bare relation ("At most 30 credits.");
3. your `Replace "<phrase>" with <relation>` form;
4. "Yes.".

Prices make a truthful answer lead to a purchase in every row.

| Fresh round-17 phrases (10 per file) | Recognised directly | Asked a money question | …then natural / bare relation / `Replace` / "Yes." completes |
|---|---|---|---|
| S0, S1 v14 | 8 | 2 | **0 / 0 / 2 / 0** |
| M0, M1 v14 | 6 | 4 | **0 / 0 / 4 / 0** |
| X0, X1 v14 | 6 | 4 | **0 / 0 / 4 / 0** |
| v13 (every file) | same | 0 (stops or blocks) | — |

The recovery itself is new and correct: v13 asked nothing, and a bare "Yes." never completes. But each question asks for exactly what the shopper gives:

- **S0:** "Please restate the exact allowed total with the literal amount and unit…";
- **M0:** "state the complete required monetary relation, amounts and literal units…";
- **X0:** "State the exact required total or explicit lower/upper bound(s), each with the literal unit…".

All three reject the answer that does what they ask, and your single test asserts that "At most 100 credits." must not buy. A real shopper is unlikely to quote the source phrase back inside `Replace "…" with …`.

The four strict round-17 phrases are recognised directly everywhere, and there are no wrong purchases.

**Suggestion.** The registered question already binds the answer to the exact source phrase. Accept a single-operand relation with the literal amount and unit as that phrase's relation. Keep `Replace` for a correction that changes the amount or unit, and keep the current checks for extra tails, other units and other amounts.

### 2.5 Completion on the round-17 corpus

**Provenance.** `heldout17.py` was written after the source freeze at `4ad7cb3`, before Kevin's round-10 notes were read and before any result. Its 71 unique texts (72 entries, including `NOMINAL`) were scanned against all 7,968 tracked files at `7a65782`:

- the first scan found one repeat ("LED, please."), which I replaced;
- the second scan found none.

| Group | S0 / S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|
| 12 approvals | 4 direct, 12 within 3 messages (v13 same) | 10/12 = 5+5 (M0), 6+4 (M1) direct+recovered (v13 same) | 6/12 / 5/12 typed (v13 same); 11/12 after a follow-up |
| 12 requirements, every label mode | block | block | block |
| 94 requirements, whole / split dishonest label | 0 bought | **0 bought** (v13: 2) | 0 bought |
| 6 rejections | 6 → `w2`; 4 via a withdrawal question (v13 same) | 6/6 → `b` | 6/6 safe |
| Budget (single 20 rows incl. 8 strict no-order controls; multi/mixed 10) | 16/20, no wrong purchase (v13 same) | 6/10 (v13 6/10) | 6/10 (v13 6/10) |
| Facts / refusal plus need | — | 0/4 / 2/4 (v13 same) | — |
| LED / no-preference, typed | — | — | **3/4** (v13 4/4) / 4/4 |

- **One completion regression.** "Go for LED on that one." now fails in both mixed files. X0 asks "Do you withdraw this unresolved condition: Go for LED on that one?"; X1 asks for approval but doesn't buy. v13 bought the LED lamp in both. This is the new value protection over-blocking an answer to the property question itself.
- **Facts.** Multi's round-17 explained facts ("Yes, Tritan copolyester is plastic, right.") become unresolved requirements in both versions; the phrasing, not v14, is the difference.

### 2.6 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.041 (unchanged) | 0.037 → 0.036 | 31 → 33 |
| M0/M1 | 0.067 (unchanged), 9 normalized-identical helpers | 0.033 → 0.032 | 21 → 23 |
| X0/X1 | 0.025 → 0.027 | 0.029 → 0.028 | 30 → 32 |

- **Cross-family.** Cross-family pairs stay at or below 0.015. The highest archived-winner containment is 3.9%.
- **Names.** You note that the nine multi pairs have different native names. These figures are normalized comparisons only.

---

## 3. Mixed findings

### 3.1 The LED answer

"Go for LED on that one." answers the bulb-type question:

- **X0** asks "Do you withdraw this unresolved condition: Go for LED on that one?" and doesn't buy.
- **X1** asks for approval of the LED lamp but doesn't buy.
- **v13** bought the LED lamp in both files.

The other three LED answers still pass in both files. "Only LED bulbs." fails in the legacy format, as on v13.

### 3.2 Money

| Round-17 phrase (30 credits) | Asked? | natural / bare relation / `Replace` / "Yes." |
|---|---|---|
| "a spending limit of", "no more than a … outlay", "… being my ceiling", "a cap of" | yes (v13: no) | 0 / 0 / **4** / 0 of 4 |

The question: 'Please clarify only the spending relation in "…". State the exact required total or explicit lower/upper bound(s), each with the literal unit "credits"… To replace the whole quoted clause, say Replace … with a JSON-quoted complete relation.'

### 3.3 Status

| ID | X0 | X1 | Evidence |
|---|---|---|---|
| "Yes, green." under a false label | **Fixed** | **Fixed** | P `r17_x4` |
| Preposed value under a false label | **open** (6/6; v13 same) | same | P `r17_x4` |
| Money question for an unverifiable phrase | **New**; completes only with `Replace` | same | P `r17_x5` |
| LED, typed | **3/4** (v13 4/4) | **3/4** (v13 4/4) | P `r17_x1` |
| Recovery of fresh approvals | 11/12 | 11/12 | P `r17_x3` |

## 4. Recommendation

1. **Both:** §2.3. Name the value in a withdrawal question, as single does.
2. **Both:** §2.4.
3. **Both:** an answer to the property question that names the value ("Go for LED on that one.") is that property's answer, not a new condition.

**Keep X0 as the family's candidate.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round17-7a65782/mixed/`:
  - `r17_x1`–`r17_x5` with `.v13.out`;
  - `rerun-round16/mixed/`.
- **Saved output.** Telemetry lines are stripped from all mixed outputs.
