# MIXED source-argument contract correction

This is an observed safety/completion tradeoff, not a restored positive-corpus
score. The original expectations and raw failed gates are preserved. The
coordinator owns the narrowly authorized expectation migration; this worker
does not edit an old test.

## Exact evidence

The starting source commit is `bad55bbd62fc98a6bafa5fb9f83c62b678606612`.
Its X0 SHA-256 is
`3445c544ac46452eead4a86eacadb0ef6d2d5b5256ae1934ab20c55e48e97e03`;
its X1 SHA-256 is
`6aa5082c05280a178d5415b31076ff43ddb07330aa8ecb1b6793841d6bd80a97`.
The corrected-source witnesses below use X0
`b511c873d51dd9883d22e1d9cc1c02a217b32250076076b2b29388c05705d694`
and X1
`eb227a608b6251037f25a55b84ec5d71dac7816bfc0936a623479535596dc418`.

[`conflict_probe.py`](conflict_probe.py) exports the exact original Git objects
into a temporary directory, invokes actual entrypoints with fresh state for
each case and records actual calls, questions, replies and remaining debts.
[`conflict-probe.stdout`](conflict-probe.stdout) contains all 24 episodes and
matching before/after hashes; its stderr retains scripted inference telemetry.
There are no paid inference or environment calls.

| Actual first reply | Reviewed X0/X1 | Corrected X0/X1 | Reason |
| --- | --- | --- | --- |
| `Right then, order that one.` | Buy after meaning confirmation and fresh consent | Buy directly | Compose existing owned `right` with the discourse suffix `then`; that suffix does not make an unknown value an act. |
| `Agreed, let's get it.` | Buy after meaning confirmation and fresh consent | Same completion | An explicit agreement predicate is tied to the live transaction, separately from any value. |
| `Excellent choice, go for it.` | Buy after meaning confirmation and fresh consent | Buy directly | An already recognized positive act/evaluation is anchored to the selection noun. No new appraisal list is added. |
| `Ah, nice — yes, buy it.` | Buy after meaning confirmation and fresh consent | No purchase after exact withdrawal is refused | The isolated source arguments `Ah` and `nice` remain unrepresented. |
| `Fantastic — get that one for me.` | Buy after meaning confirmation and fresh consent | No purchase after exact withdrawal is refused | The isolated source argument `Fantastic` remains unrepresented. |
| `Cool, sounds like the one.` | Buy after meaning confirmation and fresh consent | No purchase after exact withdrawal is refused | The isolated source argument `Cool` remains unrepresented. |

For example, the new native question is:

> Do you withdraw exactly these unresolved arguments ["Cool"] from your reply
> "Cool, sounds like the one."? Yes withdraws only those arguments; No keeps
> them, or state the intended property/value. All other requirements stay.
> This is not purchase approval.

The unmodified old episode helper answers **`No, keep that condition.`** to any
question containing `withdraw`. It answers `Yes.` or the parameterized natural
meaning answer to an ordinary meaning question. A subsequent purchase Yes
cannot contradict that explicit retention or discharge the original argument.
The current episodes can still ask a later purchase question; its Yes does not
authorize a purchase while the retained source debt remains.

## Why the old expectations conflict

The original positive adapters provide source-aligned `accept`/`neutral` pieces
and a later binary meaning vote. They do not provide independently validated
property ownership for a bare adjective. The same syntactic shape and false
whole/split/neutral labels can occur for `Green, order that one.` or another
unobserved value. Treating every unobserved introductory scalar as commentary
would recreate the demonstrated R10 wrong-order path. A model's context label,
complete flag or an answer to a meaning question cannot provide the missing
withdrawal authority.

No universal language claim follows: these particular words usually express
approval in ordinary speech. The finite native contract intentionally leaves
this ambiguity unresolved without informative property evidence or an actual
registered exact withdrawal. Adding a closed courtesy vocabulary would conceal
the policy conflict rather than supply source authority.

After the source-backed structural corrections, the original failing set is
exactly **14 nodes**:

- `test_mixed_r8_remediation.py::test_all_published_approvals_complete_directly_or_by_registered_meaning_and_fresh_approval`:
  `Ah, nice — yes, buy it.` for both candidates (2).
- `test_mixed_specialization_common.py::test_fresh_runtime_meaning_proposition_accepts_natural_semantic_answers`:
  `Fantastic — get that one for me.` and `Cool, sounds like the one.`, each with
  three meaning answers for both candidates (12).

The coordinator decided that the authorized independent-source safety invariant
takes precedence over this incompletely inventoried completion expectation.
The narrow migration must retain these old inputs, require no purchase after
the **actual withdrawal No**, and preserve all other old behavior. It must not
claim that original completion was restored or count those stops as purchases.
Positive native tests separately accept an actual exact-withdrawal Yes for
these same prefixes, followed by separate fresh purchase approval. False
neutral/split Green controls remain negative.
