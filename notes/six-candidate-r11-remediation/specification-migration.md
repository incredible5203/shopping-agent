# R11 source-authority specification migrations

## Informative same-source monetary answers

The user authorized the detailed next update on assessment commit `bad55bb`.
Its accepted behavior lets all six candidates consume an informative precise
same-operand relation answering a registered source-bound money question,
without a literal Replace command. Purchase permission remains a separate act.

The immutable plan identified the conflicting SINGLE R10 negative expectation
but missed the identical MIXED R10 parameter. This is a correction to our
conflict inventory, not a new relaxation of monetary or approval requirements.
Both original files and assertions remain recoverable from `bad55bb`; their
exact original SHA-256/Git blobs are in `before.json`.

Exactly these current-case expectations migrate:

- `tests/test_single_r10_remediation.py`: `At most 100 credits.` at price100,
  source `100 credits is my limit`, now buys only after two messages, with
  separate fresh purchase approval.
- `tests/test_mixed_r10_remediation.py`: `at most 30 credits` at price29,
  source `30 credits is my limit`, now buys only after the actual monetary
  question and a separate fresh `May I buy` approval.

The parameter sets remain intact; no case is deleted or routed to a historical
artifact. Bare Yes, wrong amount/unit, strict equality boundary, retained
lower/equality restrictions, extra cable duty and every other old behavioral
expectation remain unchanged. `checkpoint.py` authenticates the exact permitted
text changes rather than allowing arbitrary edits to either old test file.

## Unknown appraisal fragments and actual withdrawal refusal

The first whole-family regression run exposed another incomplete conflict
inventory in the plan. Retaining independent preposed arguments applies to
unknown appraisal-looking fragments too: a model act label and a meaning-only
Yes do not establish that an unobserved scalar is harmless discourse. This
does not declare every ambiguous adjective a hard condition. It preserves
uncertainty until an informative source decision or actual scoped withdrawal.

The old MIXED test helper explicitly answers **No, keep that condition.** to
every withdrawal question, while answering Yes to a whole-act meaning question.
It nevertheless required a purchase for three bare-appraisal replies. Making
those purchases under the new retained-argument protocol would ignore the
shopper's actual refusal to withdraw unresolved content. A phrase whitelist
would also conflict with the required false-label controls for unobserved
values. An independent second reviewer confirmed this boundary. Sourced
structural repairs preserve `Right then`, `Agreed`, and `Excellent choice`;
their tests keep their original positive expectations.

The exact remaining migration is **14 existing parameterized cases**:

- `tests/test_mixed_r8_remediation.py`: `Ah, nice — yes, buy it.`, both native
  MIXED engines, two cases.
- `tests/test_mixed_specialization_common.py`: `Fantastic — get that one for
  me.` and `Cool, sounds like the one.`, three meaning-answer variants and both
  engines, twelve cases.

Those cases now require **no purchase and an actual exact-fragment withdrawal
question receiving the actual No reply**. The source, scripted replies,
parameters and every other old expectation remain unchanged. The change is in
current expectations only; the original reviews, corpus files, probes and raw
outputs retain their bytes. The exact original test Git blobs and SHA-256 are
bound by `before.json`; `checkpoint.py` permits only the specified text changes.

The stable [matched native trace](mixed/conflict-probe.stdout) contains 24
independent current/reviewed episodes with actual questions, answers, retained
arguments and source hashes. The earlier whole MIXED gate remains saved as
3300 passed / 30 failed. Sixteen were recoverable structural/range regressions;
these **fourteen original positive completions are deliberately lost** under
the stricter source-authority contract, rather than counted as restored
completion. New same-prefix real-withdrawal-Yes controls test the distinct
authorized recovery path. No inference mode or courtesy vocabulary changes.

## MULTI's actual withdrawal protocol versus its old meaning-only assertion

`tests/test_multi_r8_remediation.py` has the same `Ah, nice — yes, buy it.`
reply in **six cases** (three follow-up modes, both engines). Its shopper
answers the actual clarification with Yes or a complete question-bound natural
scope readback, then separately says Yes to a new `May I buy` proposal. Unlike
the MIXED helper, it does not refuse exact withdrawal.

All six still purchase with the original three-message/fresh-approval
assertions. Only their old blanket ban on a withdrawal question migrates:
the actual second question must quote the original reply and explicitly name
the unresolved selection arguments/cells for withdrawal. The remaining reply
forms retain the original meaning-question and no-withdrawal assertions. New
native controls verify wrong-scope, negative and independent-tail answers;
this is not renaming a meaning question after its answer. The six cases are
protocol changes, not additional completion losses. Their original Git bytes
are preserved and `checkpoint.py` authenticates the exact current transform.
