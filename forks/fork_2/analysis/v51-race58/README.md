# Race 58 evidence for the fork_2 v51 decision

December 19, 2026 in Berlin · [Investigation](review-race58-Codex.md) · [Decision](../../update-plan-agent-v51-Codex-2026-12-19.md) · [Protocol](protocol-Codex.md) · [Original trials](../v51-plan/README.md)

**Use the original A+B combination for development only.** The new evidence changes the order of the completion research and adds tests that must precede implementation. The 8/180 result belongs to v48. The new probes do not estimate v50 or v51 race scores. No production change, purchase, paid evaluation or submission is part of this review.

## Evidence map

| Inputs and execution | What to inspect |
|---|---|
| [Field reconstruction](field-Codex.py) and [original archive](../../../../winners/research/race58-2026-12-19/README.md) | [World totals](field-Codex.json) and [180 rows](events-Codex.csv). All exposure counts come from the complete scored field. The detailed trace sample includes witnesses chosen for success, so it cannot estimate field behavior. |
| [Boundary setup](boundary-Codex.py) and [receipt experiments](receipts-Codex.py) | [Actions, receipts and pending states](receipts-Codex.json). Tests apply the same 471 observations to each source. Decisions include repeated events and field perturbations. A call intercepted at the transport boundary is a dispatch attempt. |
| [Scripted shops](shops-Codex.py) | [Messages, store actions and charges](shops-Codex.json). A write and checkout use actual agent functions and a local store with a preassigned task. The harness explicitly declines after a veto. The ending measures the checkout decision and does not evaluate autonomous recovery. |
| [Question selection](questions-Codex.py) | [Property acquisition and duty costs](questions-Codex.json). The buyer, prior task and interpreter output are scripted. The next question, contact limit, settlement, total notice and resulting checkout go through the agent. The decision to acquire a particular preference is measured separately from payment. |
| [Narrow source trial](scope-Codex.py) | [Per-source sizes and actions](scope-Codex.json). A direct veto check after disclosure loses a valid title control on all five v50-derived sources. The trial is discarded. |
| [Consistency checks](check-Codex.py) | [Summary](check-Codex.json). Expected residual failures ensure that an invalid shortcut or permissive oracle cannot make the decision look safe. The original [audit](../v51-plan/audit-Codex.json) retains the prior release veto. |

### Reading the event ledger

* Join `episode` to the feedback URL in [episodes.csv](../../../../winners/research/race58-2026-12-19/episodes.csv). `field` is the number of passes out of 284 for the task. `spain` uses the same validator. `match` is agreement with a published success on the same task, regardless of validator. `seen` means at least one nonempty basket. `lines` counts distinct final positive IDs.
* The `chat` column has one character per exchange. `T` records an outgoing order total. Other symbols describe the response. `S` asks to split or serialize the questions, `U` indicates difficulty understanding, `N` states a concrete attribute or condition and `.` covers the rest. The manual index in the script is bound to the digest of all 130 distinct replies and their frequencies. These labels describe visible speech. They do not encode grader labels or the agent's private interpretation.
* `after_list` records the next observable message after an S or U on a recognizable list. `first` means that the next template asks for exactly the first label, `list` repeats the list format and `last` means no next message. The final character on a question describes the next answer. `total` and `other` denote different message forms.
* In `events` the leading number is the public step, followed by `w` for a write, `r` for a bag read or `t` for a total disclosure. The suffix is the visible amount or `-` when absent. A subtotal is a visible number, never automatic proof of payable amount. `prior` uses only the last preceding cart event with matching lines. Any later write takes priority over subsequent reads in `later`.

### Reading the trials

`v48` denotes the raced source. `u50` is the immutable v50 control. `room` changes spaces only, `a` recovers the opening ceiling, `b` guards a terminal stop, and `ab` combines both. The [manifest](../v51-plan/sources-Codex.json) pins the sources. The separate `subtotal`, `due` and `both` interventions alter the common total-field list in memory only. Other rejected trials simulate stale disclosure, inferred permission, keyword vetoes or displaced contacts. The receipt digest is over the ordered episode, step, variant, decision and amount tuples. Identical histories in the shop panels are stored once with comparisons for every source.

## Reproduction

Run from `private/oro` with Python 3.12. The short check reads the committed files. The [reproduction script](reproduce-Codex.sh) uses a new temporary directory and compares regenerated output byte for byte. It reconstructs the original trial and audit, reruns the duty, frozen, limits and answers panels, recomputes the public indexes and executes every new comparison. The earlier full build and archive campaign remains available through the original trials. It was not rerun in full for this review.

```bash
python3 -IB forks/fork_2/analysis/v51-race58/check-Codex.py
bash forks/fork_2/analysis/v51-race58/reproduce-Codex.sh --working
```

Omit `--working` once the working source or distribution has advanced past v50. No provider credentials or live model requests are used.
