# Approval failures and closure in v13

[Builder](../endings.py) · [Probe](check.py) · [V12 observations](v12.json) · [V12 property review](../../v12-review/property/README.md)

The new decision distinguishes a purchase veto from an instruction permitting a decline. The order gate records the attributed reply and cart. The final automatic path, the end procedure and typed dispatch check a decline against that decision. An explicit wait blocks both actions. A direct cancellation applies to the current transaction. An applicable fallback can still permit closing. A matching approval can succeed even when a dormant alternative would have directed a decline. A store refusal, a sold item and the separate no-approval paths retain their existing handling in C.

The new public comparisons reuse the one-vase mock and its scripted planner. They check the wire at the store boundary. The 64 combinations use four scripted replies, one to four available steps and zero to three messages. If the shopper cannot be contacted, the reply cannot authorize any action. The 15 duty cases cross three step limits with a separate required notice, then compare three fallback instructions with zero messages. The six route cases include an attempted batched decline after an instruction to wait. Before the final gate check the batch could send a notice saying the request would be declined while withholding the decline itself.

| Panel | V12 matched | Cases |
|---|---:|---:|
| Original property contrasts and extensions | 26 | 56 |
| Additional cancellation and condition pairs | 6 | 25 |
| Step and message combinations | 27 | 64 |
| End notice and explicit fallback checks | 9 | 15 |
| Batch notice and read checks | 5 | 6 |
| Earlier ending checks | 36 | 36 |

These are overlapping public contrasts. The earlier ending reader checks withholding on some negatives. The newer expectations also judge whether the visit may be closed. Preserve the 12 old pending proposals that expect an immediate decline in the historical report. Those proposals contain a held cart and an approval obligation. The shopper permits an ending for unavailability. No unavailability is demonstrated. The prospective expectation is to withhold the premature decline.

In the older 36 consent checks, 19 cases ask for a decline that conflicts with the prospective interpretation. The two-condition disagreement is an unproved finish and an authorized choice between two colors. The remaining cases consist of twelve mismatched product or quantity descriptions in questions and replies, a denial tied to the purchase, an inconsistent amount and three unattributable responses. Only the valid color choice should buy. Preserve the original reader's results and inspect each action separately.

C recognizes a limited set of direct commands and scoped English fallbacks. It does not infer general semantic equivalence, prove that all unavailable stock has been found or predict performance outside the supplied store mocks. The standalone C comparison uses the same property vocabulary as B and the old condition reader. Compare the combined candidate separately.

Run from private/oro with assertions enabled and a pinned source. The V12 output should match the recorded file. For a changed candidate set the source and hash to its own values and save a separate report.

    K=../../local-runs/fork3-v12-2026-12-16/checkout/agent.py
    C=forks/fork_3/analysis/v13-build/endings
    python3 -IB "$C/check.py" "$K" 9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3 | cmp - "$C/v12.json"
