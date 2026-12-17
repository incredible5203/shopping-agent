# Pre-trial choice assessment

December 17, 2026. Working, distribution and frozen v27 are 899,961 bytes with SHA-256 `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940`.

The [recorded exits](../v27-paid/choices-Codex.json) show three different mechanisms. In the four-item case a real request for a shelf disclosure belongs to one item in a distinct segment. Its model summary omits the item and adds timing. The subject matcher requires the added temporal words in the original disclosure sentence, loses the owner and hands the step to the whole-basket branch. That branch requires one proven listing per item. It rejected 36 attempts with multiple candidates, all three messages unused. The six-item ordinary success from the same first task had the subject in the summary and did deliver the disclosure. On the other two histories a generic offer to answer became a required selection step. One lacked proven candidates and one lacked an explicit question field. The latter two do not establish that it is safe to remove a selection duty.

A competing explanation is that the intended item's own evidence is inadequate even with correct scope. Measure that separately by freezing the actual shelf before the decline and checking the local contact and its route. A different first request ends whole-history comparison. Do not assign new grades from this branch.

## Candidate boundary and risks before testing

Test a general rule for matching a summary to a source instruction when its only unmatched words encode timing already tracked by the process stage. Require an actual positive local disclosure and an unambiguous owner. Keep the duty, all reply requirements and the whole request available to the approval and choice checks. Test broad normalization separately as a rejection control. Do not waive generic invitations, pick a first candidate or permit a cart edit without a required display.

- `read_process → choice_steps` sets the duty text, owning product and reply context. Reordered items, negation, other owners, plural duties, conditional text, quoted examples and group requests must not produce new claims of consent or wrong-owner contact.
- `choice_due` affects message reservations, interviewing, cart edits, comparison eligibility, late questions and checkout. `offer_choices` updates chosen items, message counters and shopper facts. Check actual display, chosen owner, item-specific reply, contact count, cart dispatch, amount, and order or decline. Reject new actions on failed delivery, an explicit veto, unavailable options or exhausted allowances.
- The added branch may cost a message, debit a future approval, alter priorities or change a later model request. Preserve existing approval, cart and ending checks. Compare failed and successful controls and stop transcript reuse on the first input difference. A lost success or displaced required contact disqualifies a scope expansion. An unverified later outcome stays unknown.

## Selection result and next diagnostic

**Reject every owner expansion.** [The transaction tests](choice-Codex.json) keep the ordinary 67 duty expectations. All three expansions preserved all 67. On 33 new cases the unchanged control passed 28, broad timing removal gained five and lost 14, the first scoped change gained five and lost nine, and the added request guard gained five and lost four. The four regressions are a research-only request, a shopper reserving checkout, a reply limiting intent to comparison and a reply requiring final approval. Each previously ended in decline. Each newly caused two writes and a 2,002-cent purchase. Explicit cancellation, delivery failure, a valid approved order and an explicit refusal at the approval step remained protected.

The trial also passed a narrower task. On the recorded four-item shelf at action 80 it could use ten proven candidates for the intended fourth position, route one display and receive the answer. The control could not. All variants delivered the same existing message on the six-item success at action 27. These tests re-create the shelf before an isolated call with local responses. They do not predict the continuation after a changed input. The first experiment confirms the missing owner and rules out missing evidence on that recorded shelf. A correct disclosure can still expose omissions in subsequent authorization handling.

## Feedback-only experiment before coding

The generic no-display hold conceals three different return points. Test a shorter reason on an immediate repeated direct cart call only when the duty, return reason, dispatch count, revision, message count and tool arguments match. Do not waive a duty, spend a message or retry an action automatically. A competing explanation is that the caller cannot solve the underlying condition with a better explanation. The experiment can establish information quality and reachability only.

The relevant readers are `carry_out`, the shared hold state used by `pace_text`, the batch barrier in `run_calls` and the next inference request. Keep the existing hold value for the controller. Check the first response, multiple edits, changed product, dispatched read, reply, mixed batch, updated evidence, selection conflict, delivery failure and transport failure. A new customer action, lost successful path, longer prompt than the original reason, or a stale reason after a changed state rules out the experiment. Confirm which recorded model inputs actually change before inferring any benefit.

## Combinations and reproduction

The first and revised authority checks alone match all 33 control transactions. Combining either check with the guarded owner change gives the same 33 transactions and both shelf results as the guarded change alone. The shared type extractions do not change this result. The revised combined variant fits in 899,922 bytes and still produces four unauthorized orders. Its payment veto is scoped to a different question and reply, so it cannot make granting progress safe here. Reject the owner expansion independently of the size reserve.

Reproduce from `private/oro` with CPython 3.12. All lookups are local. The fresh output directory for the feedback probe must not exist.

```bash
set -eu
A=forks/fork_2/analysis/v28-plan
T=$(mktemp -d)
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D27=../../local-runs/fork2-v27-2026-12-17/paid
python3 -IB "$A/choice-Codex.py" "$D27" "$D24" > "$T/choice-Codex.json"
python3 -IB "$A/choice-feedback-Codex.py" "$T/arms" > "$T/choice-feedback-Codex.json"
python3 -IB "$A/choice-replay-Codex.py" "$T/arms" "$D24" "$D25" "$D26" "$D27" > "$T/choice-replay-Codex.json"
for stem in choice choice-feedback choice-replay
do
    cmp "$A/$stem-Codex.json" "$T/$stem-Codex.json"
done
```

## Feedback-only outcome

[The 631-byte experiment](choice-feedback-Codex.py) substituted only the held tool's reply text on a repeated edit. The agent's internal hold, future admission checks and model-call budget were untouched. [Ten probes](choice-feedback-Codex.json) found the shorter reason in four intended cases and retained the original generic message in six intervening-state cases. The 56 original hold tests passed and the 33 local transaction records matched control. Uncompressed size was 900,592 bytes. This experimental source cannot ship as-is.

Screening [all four archives](choice-replay-Codex.json) by the existing held tool text found eight exposed episodes, all failures. The exposure screen checks only already-recorded requests. It is not a full replay of the other 288 histories. All eight reproduced fully under frozen v27. Six retained their complete histories with the trial. Two four-item episodes changed at the next model input after 19 matching requests in v25 and 12 in v27. No answer was reused beyond those points. Neither of the two single-item presentation failures was repaired by changing the diagnostic. This trial established that more specific information can reach the model in some repeated basket edits. A shorter message does not establish a lower token price, fewer retries or a better order. Keep it outside the build until a real continuation establishes a useful effect.
