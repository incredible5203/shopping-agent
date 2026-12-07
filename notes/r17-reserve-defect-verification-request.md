# R17 verification request: step-reserve and episode-ending defects

To: Anthony (R17 implementer). From: the Claims follow-on review, December 7, 2026.
Decision context: [Claims follow-on plan, decision 4](six-candidate-claims-follow-on-plan.md#user-decisions-of-december-7-2026).

These four items come from static reads of the working tree on December 7, around
12:50-13:20 CET. **They are claims to verify, not established defects.** The
files were being edited during the reads, so some items may already be fixed or
may have moved. Each one could let a candidate lose an already proven purchase
to step exhaustion, or end an episode without any terminal action. That is the
failure the zero-score analysis identified, which is why we raise them during R17.

Please reproduce each item against the current sources, then classify it as
confirmed, partially supported, rejected or unresolved. Route each result as
follows:

- **Confirmed, with a local repair:** it may enter R17. Record the new
  acceptance case as a post-freeze test revision with its reason.
- **Confirmed, but needs a design change:** it moves to package D.1 of the
  follow-on plan.
- **Rejected:** a one-line reason is enough.

## 1. S1: reads and pages bypass the essential reserve for objective goals

`implementations/single_precision/alternate.py`, `plan()`:

```python
if self.action("detail") and unread and (len(opened_ids) < min(3, max(0, self.remaining()-self.essential_reserve()[0])) or not options or self.contract.get("objective", {}).get("mode", "none") != "none"):
...
if not page["invalid"] and page["next"] is not None and (not options or self.contract.get("objective", {}).get("mode", "none") != "none"):
```

Only the first alternative of the inspect condition consults
`essential_reserve()`. With an objective other than `none`, or with no options
yet, unread rows keep generating `inspect:` prerequisites (priority -60). The
next-page prerequisite (-55) has no reserve term at all. The exploration report
also says that neither `do_read` nor `call` checks the reserve; please confirm.

**Failure scenario:** a cheapest goal whose result has more unread rows and pages
than the steps left after the reserve. A verified candidate exists, but reads
continue into the reserve, so the cart, quote, approval or purchase steps no
longer fit and the episode ends unresolved.

**Suggested reproduction:** a cheapest R16/R17 live world with a small page size
and `max_steps` just above `essential_reserve()` plus the reads needed for one
verified candidate. Assert that no read or page is dispatched once the remaining
steps are at or below the reserve while a verified candidate exists.

## 2. M1: `refine()` has no finishing-reserve check

`implementations/multi_optimizer/alternate.py`:

```python
def refine(self):
    if self.refinements>=3 or self.maximum-self.step<=5:return False
```

Search actions elsewhere in M1 require `maximum-step > max(2, finishing_steps())`.
`refine()` only requires more than five steps, but `finishing_steps()` can exceed
five: approvals, cart adds per line and quotes in a multi-item basket.

**Failure scenario:** a two-item basket with approval, where `finishing_steps()`
is about 7-9. A refinement search at six steps left consumes the finish.

**Suggested reproduction:** force `acquire()` to fail, so that `refine()` is
called while `5 < maximum-step <= finishing_steps()`. Assert that no refinement
is dispatched.

## 3. M1: a reply-interpretation error ends the episode

`implementations/multi_optimizer/alternate.py`, `ask()`:

```python
if literal is None or kind in ('approval','preference'):
    parsed=self.interpret_reply(response,kind,text,source)
```

`interpret_reply` raises `ValueError` for a malformed model answer, and the model
call itself can fail. There is no handler in `ask`, `duty` or `run`, so the
exception reaches `run_episode`. That function emits
`blocked(contract_or_evidence_unresolved)` and returns the history: no order,
no decline and no retry within the message reserve.

**Failure scenario:** an approval reply arrives, the reply model returns invalid
JSON once, and the episode stops with a proven basket. A literal "Yes" also goes
through this path, because approval always calls the interpreter.

**Suggested reproduction:** a responder that returns malformed output for the
`reply` role at the first approval. Expected behavior: the duty stays pending, a
bounded re-ask happens within the reserve, and there is no unhandled exit. A
literal yes/no parsed in code is follow-on D.2 scope unless you consider it local.

## 4. M0: the ordered-proof path and finishing rereads can overrun the reserve

`implementations/multi_optimizer/agent.py`, `run()`:

```python
if self.ordered_proof_priority():
    ordered=self.table.best_basket()
    if ordered['status']!='ready' and self.choose_acquisition():
```

(a) Inside `choose_acquisition()`, the only finishing check found is
`if self.table.objective.get('mode')=='none' and self.maximum-self.step<=self.minimum_finish()+1`.
For ordered objectives, the acquisition reached through `ordered_proof_priority()`
appears to have no reserve check. The surrounding comment says "the normal
reserve remains authoritative after that acquisition".

(b) For a direct order, `minimum_finish()` subtracts `len(items)`, assuming the
latest reads are reused. However, the `offer_checks` loop reuses a read only when
the last logged action is that offer's detail read before approval. Otherwise it
refreshes each line not yet checked, so up to n-1 lines can be reread after the
reduced reserve was budgeted.

**Failure scenario:** a multi-item goal with an ordered objective near the step
limit.

**Suggested reproduction:**

- For (a), place an ordered objective at `maximum-step == minimum_finish()+1`
  with an unproven competitor, and assert that no acquisition is dispatched.
- For (b), use a two- or three-item direct order whose selected lines were read
  earlier, then interleave another action. Count the rereads against the steps
  that `minimum_finish()` allowed.

## Not in this request

- The finishing purchase for a proven candidate when global optimality is
  uncertified. That is a policy change, decided for follow-on D.1.
- The live total in notices, literal yes/no parsing and code-built procedure
  messages (D.2), unless you find a local defect that blocks a required
  procedure today.
