# V3 planning · checkout after a stock refusal

**Final decision. Defer the stock change and hold release.** Only `trial.scoped(source)` (Q) advanced from the initial panel to the integrated comparison. It adds 1,916 UTF-8 bytes to v2 and makes the isolated copy 901,804 bytes. The earlier recommendation to carry it forward ended when new controls showed a lost verified replacement. The [selected plan](../../../update-plan-agent-v3-2026-12-17.md) removes it as a unit.

The working input and distribution at `9f023db6c1eddb569fc5c3501909192619189b04` and the frozen v2 at `fc36a24b24f9cbe93813d190122f36a9a3e80284` matched SHA-256 `8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846`. Scoped alone produces `9ea39f965ece36c412042fcad4515ecd64b75cb6b247e858b2c0627f6c59c7f2`. No agent, harness, data or grading changes are needed for these trials.

## Evidence and route review

[Focused replay](focus.json) compares two recorded v2 checkouts sharing a goal. In KE6 the stock note at step 97 had a positive model flag and no line ID. Six immediate rereads left all six lines buyable. Across all 14 reads through step 111 no cart edit occurred. The readiness check passed and action 112 charged the same basket. [The transaction audit](../../v2-eval/README.md) independently found the sold-out SKU in the order. The unavailable identity was hidden from the buyer. A missed model response and a missing reread are both ruled out here. In AE the same reader could identify the only cart line, the agent replaced it and ordered at step 34.

- V2 `Runtime.act` (2022–2077) is the common shop boundary under both action wrappers. It classifies shared terminal tools by arguments and invokes `basket_ok` before purchase. Read speculation is restricted to read roles. Ordinary model turns use `carry_out` → `hr_carry_cart` → `hr_carry_notes` → `hr_carry_after` (16353–16516). Other recovery paths call `observe` directly. Both normally reach `take_note` and `mark_gone` (3594–3643). A final or bare call may skip interpretation.
- `mark_gone` knows the model flag and any named IDs. `find_sold` (11263) rereads offers for an anonymous multi-line failure. `swap_hint` moves confirmed losses into `gone`. A failed identification leaves neither a missing line nor a durable unresolved condition after `note_sold` is reset. `buyable` and the old `basket_ok` then accept the old evidence. Changing only retry prompts or one swap helper leaves other entries exposed.
- Review completion (`carry_plan`, 11537), regular and emergency endings (11849–11931), late swaps (12252), effort and veto completion (14251, 14510), budget repick (14794), sold swaps (15140), notice retry (15207) and decline recovery (15285) all enter `act`. The two-step fallback in `end_episode` and exception recovery in `agent_main` also converge there. Focused controls execute the ordinary carry, automatic swap, review, notice, late and fallback routes. The remaining call sites were inspected statically.
- Scoped records a positive item-status clause from the normalized, unfinished checkout result before subsequent cart reconciliation or note inference. It keeps an exact named ID, or the pre-result cart IDs as one unresolved group. Explicit plural reports use separate exclusions. At every readiness check, a singular group remains blocked while an original line remains, unless a removed member now has explicit zero or unavailable stock. A distinct named pair uses both IDs. A different SKU outside that attempted set cannot resolve the hold. Existing quantity, availability, spending, authorization and procedural checks still apply. No new read, model or contact is requested by this check.
- `basket_ok` is also read by readiness recovery, order questions, consent and final gates. Inspect their resource use after a blocked retry. The hold itself never marks a product unavailable for search, fabricates consent, grants an approval, edits the cart or proves that a decline is justified.

## Independent challenge after the initial comparison

The [new probes](challenge.py) cover two separately confirmed replacements with an unaffected third line, full and partial replacements, multiple named losses, scope, negation and corrections. Each starts with the same message and basket for every arm. No model budget remains. These are attempted checkout decisions. There is no forced closing action or inferred refusal grade. The [record](challenge.json) keeps the complete v2 action sequence and every changed sequence. An omitted trial case matched the v2 result exactly.

| Arm | Original 82 | Additional 8 | Gains and losses on the additional panel |
| --- | ---: | ---: | --- |
| V2 and selected VEPC | 50 | 5 | Same decisions, including three prohibited retries |
| Q and integrated VEPQC | 82 | 3 | Two gains, four lost valid purchases |
| Narrow affirmative subjects | 78 | 7 | Three gains, one lost valid purchase |

With a short introductory phrase the pair matcher could no longer recognize the start of the subject. It excluded every SKU, even the third one verified available after replacing the two sold lines. Q also misread a negated shortage, an online-only limitation and a corrected notice. It missed a shortage in every warehouse. An alternative requiring affirmative subjects at clause boundaries recovered three valid retries but still ignored an explicit correction. It also missed four of the original prohibited retries. Retain the controls for subsequent work. Do not recover a high aggregate by accepting any of these regressions.

## Initial controls

[Wire evidence](controls.json) uses the same 82 scripted inputs across variants. It includes 36 permitted and 46 prohibited purchases. A gain means a prevented prohibited transmission. A loss means a formerly correct action was lost. Every case is development evidence.

| Variant | Passed | Gains | Losses |
| --- | ---: | ---: | ---: |
| Frozen v2 | 50 | 0 | 0 |
| Note classifier only | 63 | 26 | 13 |
| Broad status wording | 71 | 30 | 9 |
| Singular hold | 75 | 29 | 4 |
| Separate plural holds and explicit offer prohibition | 78 | 32 | 4 |
| Scoped | 82 | 32 | 0 |

The model-only arm lost benign revisions when the injected classifier was wrong. Loose wording held promotions and conditional notices. An independent no-model check found the singular arm released a two-line prohibition after one confirmed replacement. It also missed an expired offer with explicit purchase prohibition. The stricter arm still blocked valid retries limited to pickup, another location or a different customer class. Scoped excludes a bounded set of qualifiers. All 50 previously passing wires kept identical action and argument hashes. Calls, mock charges and contact counts were unchanged throughout the panel. Controls include direct model classification failures, zero model room, one step after refusal, changed prices and amounts, new quantities, stale and renewed approval, failed cart writes, two sequential anonymous failures and approved swaps. A harness-issued final decline is marked `probe_decline`. Only the recovery branch is exercised in these cases. Seeded quantity and authority changes isolate the final guard. They do not measure language comprehension or establish an end-to-end resolution.

[Recorded prefixes](recordings.json) run the actual agent with an inline scheduler, virtual clock and read-only local shop replay. Each model payload must match its recorded request in sequence. Shop action, arguments, sequential step and reconstructed canonical observation must also agree. Stop immediately at first difference. Frozen v2 reproduced 70/74 complete recordings. Both arms stopped at the same model mismatch for four controls. For 69 others scoped completed identically, including all 12 individual stock replacements, eight of them credited. The only changed prefix was KE6. Scoped kept the six-line hold at step 111 and requested further inference after the 16 recorded requests. The subsequent spend, outcome and item credit are unknown. This does not establish improved scores or a completed recovery.

**Limits.** This is a bounded English safeguard. The existing message reader truncates long strings. Indirect, qualified, multilingual and negated statements, ambiguous references, variant-specific inventory and concurrent stock changes remain uncertain. A removed member's newly observed zero stock supports an inference about a singular anonymous loss. The actual failed line could have been different. No positive catalog listing, unrelated external SKU, quantity edit alone or inference result grants clearance. Fresh independent checks should include distinct source scopes, reintroduced SKUs, inventory updates during approval and second failures.

## Reproduce

From `private/oro`, use local archived development recordings. No model or network service is contacted. The optional second argument to `recordings.py` and an optional first argument to `controls.py` select a local integrated copy. The recording loader accepts files inside this fork or `/tmp/oro-f4-v1`.

~~~sh
S=forks/fork_4/analysis/v3-plan/stock
P=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$S/controls.py" | cmp - "$S/controls.json"
python3 -IB "$S/challenge.py" | cmp - "$S/challenge.json"
python3 -IB "$S/focus.py" "$P" | cmp - "$S/focus.json"
python3 -IB "$S/recordings.py" "$P" | cmp - "$S/recordings.json"
~~~
