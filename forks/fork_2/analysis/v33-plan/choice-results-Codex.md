# Restoring the active condition on an explicit product preference

December 17, 2026 · [Protocol](choice-protocol-Codex.md) · [Trial code](choice-Codex.py) · [Source pins](sources-Codex.json) · [Fresh store](choice-store-Codex.json) · [Original stores](choice-replay-Codex.json)

**Retain O for a combined development trial. Keep release blocked.** A verified two- or three-word choice can legitimately change the chosen product while leaving the buyer's spending condition and operation restrictions intact. An actual withdrawal, new ceiling and unclassified answer require separate handling. The controlled stores measure these decisions directly. They provide no paid score or prevalence estimate.

## First divergence and downstream effects

1. [Reading the request](../../agent_v32.py#L2480) creates `pay_term` for an eligible checkout condition or leaves it empty. [A later buyer reply](../../agent_v32.py#L8651) can set the same tuple. The amount and strictness bit are separate from the spending ledger and the permission to edit or buy.
2. [Offer selection](../../agent_v32.py#L7904) runs during the interview and from [dispatch](../../agent_v32.py#L2301), [finish](../../agent_v32.py#L13955) and [order proof](../../agent_v32.py#L14610). It resolves the product owner, chooses a field and stores the existing mandate and term before a fresh question. Earlier answers use a different branch. [Sending](../../agent_v32.py#L8599) consumes the contact and invokes [the reply reader](../../agent_v32.py#L8622).
3. [The spending reader](../../agent_v32.py#L2587) can erase the tuple before the answer is bound to the product. The common mandate reader can also clear a hold or stop. On a working one-word answer, the [accepted-choice guard](../../agent_v32.py#L8010) reinstates the saved restriction. The old one-token grammar excludes a space even when the answer exactly matches a visible product value. The choice and cart may be correct while the remaining authorization is wrong.
4. [Dispatch](../../agent_v32.py#L2305) uses the stop for writes. [Purchase checks](../../agent_v32.py#L13817) compare the refreshed payable total against the spending ledger and any remaining tuple before checking the mandate and order duties. No tuple means the strict comparison is skipped. Extra cart refreshes cannot recover the missing amount.

In the fresh `soft bronze/strict/1780/direct` path the buyer first requires a total below 1,780 cents. A preference clears the condition in both generic readers. O restores it when the choice is verified. The quote falls from 1,792 to exactly 1,780. v32 charges 1,780 and O declines. The same choice at 1,779 succeeds on both, as does inclusive equality. Restoring only the old tuple on v32 reproduced all 30 repaired amount paths, including the final calls and receipt. The other four repairs retained an existing hold or stop on both exits. Both stop paths also removed forbidden cart writes.

## Selected boundary

[O](choice-Codex.py) changes only the fresh choice test. Keep the existing delivery, owner, unique value, first-four visibility, old mandate and missing-term checks. Permit two or three space-separated words only in an exact `I prefer`, `I like` or `I want` answer with the existing optional courtesy suffix and punctuation. Reject payment and consent tokens, including `check out`. One-word, hyphenated and ordinal handling remains in place. A later waiver or newly installed term must take precedence. There is no new retry, contact, model call, price calculation or persistent state.

O adds 81 UTF-8 bytes to 899,817, reaching 899,898 with 101 bytes available strictly below 900,000. Revert the three predicates together at the existing offer boundary if any protected trace, receipt or authority changes. Retain the prior snapshot, ledger and approval checks. Rebuild and rerun the exact remaining combination.

| Controlled paths | Frozen v32 | O | Remaining failures with O |
|---|---:|---:|---|
| Lamp and vase | 184/196 | 188/196 | Four tighter conditions and four command-like values |
| Original replacement sweep | 8/12 | 8/12 | Strict equality under a revised or tightened term |
| Kettle and flask | 40/44 | 42/44 | Two purchases at replacement equality |
| Fresh mug | 54/98 | 88/98 | Two bare phrases, two four-word values and six replacement errors |

The original oracles were regenerated directly. The combined CO source matched O in each store and C matched v32. [P, CP, OP and COP](choice-preference-Codex.json) each retained all 358 observations of their partner without P. [ROP and REOP](choice-revised-Codex.json) each reproduced all 358 O observations. These compare the offer behavior only. Separate stock tests decide whether any cart variant qualifies.

The fresh panel included 49 graded scripts over direct checkout and normal finish. All 44 authorized purchases and ten originally correct refusals retained identical public traces. O removed 34 prohibited charges totaling 60,548 simulated cents. The 154 contacts were unchanged. Actions fell from 448 to 446. Every path terminated within five actions, without a model call. The same store also tested eight **ungraded** collisions between an approval-like answer and an identically named option under a prior hold. Both v32 and O purchased on all eight. Interpreting every phrase as a preference switched these decisions to refusals. The buyer's true intent is ambiguous in this diagnostic, so neither outcome counts as a win. Retaining every old condition instead lost ten graded purchases, including waivers and legitimately higher limits.

## Scripted entry and cost

The [entry protocol](choice-entry-protocol-Codex.md) and [full entry records](choice-entry-Codex.json) cover 44 paths with 12 or 24 actions available, two new catalogue values and a 1,100-cent product. These use the actual `agent_main` with scripted transports. O, COP, ROP and REOP all improved 32/44 to 40/44. The four unresolved purchases followed bare phrases without a personal preference prefix. On the eight repaired paths the final decline replaced a forbidden checkout. Contacts and action counts were unchanged, but each repair required one additional simulated model call, 14 to 15. Simulated cost increased from $0.0056 to $0.0060. No previous win consumed added work. Permanently retaining old conditions also scored 40/44, with four lost valid waivers. Aggregate score would conceal that regression.

## Replacement remains a separate decision

At `replace/under/1795/direct`, O correctly retained the initial 1,780-cent cap on the mug choice. A subsequent instruction withdrew it and permitted payment below 1,795. The generic reader cleared the old tuple. The full withdrawal sentence missed the conditional grammar and the original capped brief had closed the supplemental context. No new tuple reached the final check. Injecting only the new amount and strictness after the reply produced correct behavior in all 12 strict and inclusive probes, including the six failures. A lower quote that happens to succeed cannot prove the replacement was understood. The former 1,780 ceiling would wrongly block authorized totals of 1,794 or 1,795 under the inclusive replacement.

### Why the replacement change is deferred

The [diagnostic protocol](choice-revision-protocol-Codex.md) compares [64 paths](choice-revision-Codex.json) on R plus O. A literal-label question and an actual order question both received “No changes.” followed by the same exact withdrawal and replacement reply. Prior mandate, amount, order flag and delivery state were identical before the last reply. The intended actions differed. The earlier product choice can also leave the supplemental payment context closed before a genuine replacement. The two causes require retaining the purpose of an earlier exchange and recognizing an atomic withdrawal plus replacement at the appropriate order turn.

| Diagnostic reader | Bytes | Correct / 64 | Repaired | Lost | Unauthorized charges |
|---|---:|---:|---:|---:|---:|
| R plus O | 899,784 | 42 | 0 | 0 | 22 |
| Strip the exact prefix on an order reply | 899,892 | 54 | 20 | 8 | 2 |
| Also require an existing term | 899,930 | 58 | 20 | 4 | 2 |
| Also require the previous context flag | 899,971 | 54 | 12 | 0 | 10 |

All losses occurred on literal text. The final variant consumed 187 extra bytes and still missed the post-choice failures. Adding P alone would cross the submission limit. None belongs in this update. Future trials should distinguish literal, product and order turns, validate strictness and currency before replacing a term, and exercise the lower, equal and higher totals after the last edit. Keep a separate unrestricted waiver and ensure that an unrelated budget change cannot lift a payment condition.

## Reproduction

Run in `private/oro` with CPython 3.12 and assertions enabled. Keep the pinned Git object and frozen v32 file. The temporary sources and store transports are local.

```bash
set -euo pipefail
L=forks/fork_2/analysis/v33-plan
for name in replay store preference revision entry
do
    python3 -IB "$L/choice-$name-Codex.py" | cmp - "$L/choice-$name-Codex.json"
done
python3 -IB "$L/choice-preference-Codex.py" --revised | cmp - "$L/choice-revised-Codex.json"
```
