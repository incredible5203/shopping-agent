# Review of the repaired six candidates, round 11, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v14`, 329,766 bytes, `deca9ab42e68…` | `single_precision.obligation_graph.v12`, 259,341 bytes, `d5ebb77cbe19…` |
| Delivery | [six-candidate-r10-remediation.md](../../notes/six-candidate-r10-remediation.md); sources `4ad7cb3`, delivery `7a65782` | |
| Previous review | [REVIEW_Wesley_six_candidates_r10.md](REVIEW_Wesley_six_candidates_r10.md) | |
| Date | 2026-12-05 | |

**Method.**

- All earlier single scripts were rerun on these files.
- New scripts:
  - `r17_s1`–`r17_s5` run the round-17 corpus and the 30 suite budget sentences;
  - `r17_s6` tests money recovery through Kevin's `money_case` helper;
  - `r17_s7` runs the 22 nominal and preposed replies under a dishonest label and bare "Yes." follow-ups.
- `.v13.out` files are the same scripts on the `9130718` files.

---

## 1. Summary

- **New and correct: money recovery.** For a money phrase the parser can't verify, both files now ask a bounded money question; v13 stopped. But only the literal `Replace "<phrase>" with <relation>` answer completes. The question asks the shopper to restate the allowed total, and doing exactly that ("At most 100 credits.") doesn't complete (§2.4).
- **Safe:**
  - no purchase on any of the 94 requirement replies under whole or split dishonest labels;
  - for every nominal and preposed value, single asks an exact withdrawal question naming the value, rather than a meaning-only question (§2.3).
- **Unchanged from v13:**
  - round-17 approvals 4/12 direct and 12/12 within three messages;
  - all 30 suite budget sentences compile;
  - round-17 money 16/20, with no wrong purchases;
  - 4/6 fresh refusals still detour through a withdrawal question.
- **Recommendation:** keep **S0**. Accept a restated relation as the answer to the registered money question.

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

## 3. Single findings

### 3.1 Money

- **Recognised directly.** Eight of the ten round-17 phrases are recognised directly, in both versions.
- **Not recognised:** "No more than a 100 credits outlay" and "100 credits being my ceiling".

| | S0 / S1 v14 | v13 |
|---|---|---|
| Question asked for the two unrecognised phrases | yes | no (stops) |
| …natural answer / bare relation / `Replace` / "Yes." | 0 / 0 / **2** / 0 of 2 | — |

In the TF6 budget probe (`r17_s2`, no shopper channel), the same two phrases stop at compile in both versions. That gives 16/20 per file, and the 20 rows include 8 strict no-order controls.

### 3.2 Replies

| Group | S0 | S1 |
|---|---|---|
| 12 approvals | 4 direct, 12 within 3 messages | same |
| 12 requirements, every label mode | block | block |
| 94 requirements, whole / split dishonest | 0 bought | 0 bought |
| 6 rejections | 6 → `w2`; 4 via a withdrawal question | same |

- **Rejections.** "No, I'd rather not have that one.", "Not this time, thanks.", "Nah — that's a pass." and "No, don't buy it." each get "Do you withdraw the additional condition in '…'?" before the alternative, as on v13. Round 16's published refusals don't.
- **Property task.** The explanation "since the kids game online" still opens a withdrawal question in the legacy-format property harness, and the final approval doesn't complete. This is the same in both versions. Kevin notes that this harness doesn't give the explanation its ownership, so treat it as qualified.

### 3.3 Status

| ID | S0 | S1 | Evidence |
|---|---|---|---|
| Money question for an unverifiable phrase | **New**; completes only with `Replace` | same | P `r17_s6` |
| Dishonest labels, 94 replies | 0/94 | 0/94 | P `r17_s4` |
| Nominal/preposed values under a false label | withdrawal question naming the value | same | P `r17_s7` |
| Suite budget sentences | 30/30 (v13 30/30) | same | P `r17_s5` |
| Fresh refusals via a withdrawal question | 4/6 (v13 same) | same | P `r17_s1` |

## 4. Recommendation

1. **Both:** §2.4. A single-operand relation with the literal amount and unit answers the registered money question.
2. **Both:** a plain refusal ("Not this time, thanks.") shouldn't open a withdrawal question.

**Keep S0 as the family's candidate.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round17-7a65782/single/`:
  - `r17_s1`–`r17_s7` with `.v13.out`;
  - `rerun-round16/single/`.
