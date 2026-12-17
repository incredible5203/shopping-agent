# Which reply can lift a checkout restriction?

## Before the experiment

The working v28 is `1573798d7`, SHA-256 `d60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47`. Frozen v27 is `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940`. The earlier proposal `scr`, SHA-256 `424e7d6112e17855e20699834b5112818928a390556d3a8a21900787360e0a33`, is the immediate control. It has only 12 usable bytes.

In `scr`, 60 of 220 revision paths still pay without authorization. The 15 dialogue scripts each cross two cart sizes and two endings. They comprise four unmet amount conditions, five time restrictions, two printing instructions, three product preferences and one reversal of a response-only instruction. In the first four groups a nonempty reply reaches a default release. In the fifth, asking for final instructions does not qualify as a checkout question, so hearing back overrides an explicit refusal. The rival explanation is valid permission. Hearing back can be enough, printable words can be the requested answer and a genuine later order can lift a restriction.

Examine the branch in `Interview.note_reply` between `record_spending` and cancellation processing. Isolate time, explicit refusal, print-only replies and observed property values. Compare each with broader alternatives. Keep amount checking separate because the current order, final amount and currency can change between the reply and checkout. Preserve failed delivery, ordinary hearing-only responses, instructions about other actions, a later affirmative, prior assignment to a literal role, valid payment language and the current approval process. Check explicit and missing duties. A preference must not become a veto after a valid release. Probe whether a catalog value could suppress a legitimate authorization. Test whole supported questions and cases containing their text in another question.

`mandate` also guards edits when it is `stop`. Inspect the cart and receipts after an initial cancellation, as well as both endings. Reject any new payment, lost valid order, changed successful actions, extra contacts, edits, store steps, model requests or spending in the selected arm. Retain the prior suites and fresh adversarial controls. These are local, scripted checkout branches. They do not measure production frequency.

## Trace of the two decisions

Line links point to the working v28. The [earlier proposal](../v28-followup/reply-Codex.py) extends the reply block with a marker for a simple first release. Its line numbers differ from v28. The [experiment](dialogue-study-Codex.py) records each actual reply transition and checks both checkout endings. In the [report](dialogue-study-Codex.json), the single-item direct examples identify the transition and store-record indices for each script. Every changed path has both store-record indices.

1. [The request reader](../../agent.py#L3315) creates a payment hold, a complete stop, a requirement to hear back, or no restriction. [Dispatch](../../agent.py#L2437) forbids a cart edit only for a complete stop. An erroneous release of that state can permit a write before any final payment check.
2. [The message sender](../../agent.py#L8965) obtains the store response. [The reply reader](../../agent.py#L8991) checks delivery, obtains the shopper's words with [spoken](../../agent.py#L9182), tests the question and records spending. A failed delivery skips the release branch. In the earlier proposal a complete recognized question and a supported single response field also establish the narrower context called `q`. This includes a request for final instructions. [order_question](../../agent.py#L11214) instead looks for a proposal to order. The two predicates can disagree in either direction.
3. Two independent decisions then run. A successful response may release `mandate`. Separately, a recognized order question with an [active approval step](../../agent.py#L11351) can create a checkout permission or a refused basket. Only that second path calls [reply_holds](../../agent.py#L11628) here. A missing duty leaves no such backup. An unrelated later message can also leave an earlier positive permission intact.
4. [The final purchase check](../../agent.py#L14282) tests the basket and price first. A nonempty restriction still withholds payment [before the procedure check](../../agent.py#L14335). If it has been released, [approval_hold](../../agent.py#L11369) evaluates only an existing approval duty. An empty set of duties offers no protection.

| Paired case | Observed condition | Consequence |
|---|---|---|
| `present_amount` and `omitted_amount` | Same 1,100-cent cart and conditional approval below 500 cents. Both clear the ordinary hold. | Only the present duty records a refused basket. The omitted duty pays. Amounts require a current fee-inclusive quote and independent revision tracking. |
| `present_timed` and `omitted_timed` | A checkout answer starts with “Yes, but only after tomorrow.” | With an explicit duty the permission has a false affirmative flag. Without the duty the 1,100-cent checkout succeeds. |
| `present_late` and `omitted_late` | “Yes.” is followed by “Please wait until Friday.” in response to a request for final instructions. | Both pay. In the first case the original affirmative permission remains true because the second question is outside the order classifier. The larger time trial reinstates a hold in both. |
| `cancellater` and `cartlater` | “Only after tomorrow.” follows cancellation or cart-only instructions. | Clearing a stop allows a write and payment. Clearing a payment hold leaves a prepared cart and allows payment. Retaining each original state prevents its own forbidden action. |
| `waitreject` and `waitunrelated` | A requirement to hear back receives either “No. Do not buy.” or “Brown is fine.” after the same question. | Both currently release. The first is a purchase decision and the second satisfies the response requirement. A global negative or preference filter loses genuine orders. |

The probe supplies the questions. This establishes reachable behavior after sending each question. It does not estimate how often the unscripted agent asks it. The two interpretations of “Not yet.” in an approval question and a question about further instructions are distinct scripted assumptions. A real ambiguous exchange requires further evidence.

## The smallest useful change

Use the [compact transition](dialogue-trial-Codex.py) together with the [immediate-payment modifier](trial-Codex.py). The study calls this `compact_now`. It is 899,999 bytes, SHA-256 `f18730dd4fe62baa45f28a0464668c6091ad36d3862a5f8baee620b95a68cf5a`, with no spare bytes. This is a tested development candidate. Remaining unauthorized payments block release.

- Recognize an explicit payment refusal after a whole final-instructions question when the customer only required a response. Keep “No.” to a question about further instructions distinct from “No.” to a checkout proposal.
- After a recognized refusal change the response-only state to a payment hold. A complete stop stays in force. A prior simple release can still become a hold and a later affirmative can reopen the order. The short transition assumes the known state set of the pinned source. Recheck the invariant before adding other states.
- Accept an optional final “now” on the existing whole negative imperative. Keep exceptions about a payment method, embedded text and failed delivery on their prior paths. Neither change adds messages, overwrites the spending ledger or creates an affirmative permission.

The equal-size `nw` comparison admits the new question but leaves the state at `wait` after a refusal. In `restart_holdPreference`, “Do not pay.” is followed by “The texture is fine.” The state goes from `wait` to `wait` and then to an empty string. The one-item direct trace ends with a 1,100-cent checkout. The compact transition goes from `wait` to `hold` and stays there. The same issue appears with an explicit “now” in `wait_property`. Retaining the meaning of the refusal prevents eight additional charges across the two studies.

| Scripted family | Earlier proposal | Compact alone | “Now” alone | Equal-size nw | Compact with “now” | Larger diagnostic |
|---|---:|---:|---:|---:|---:|---:|
| Initial restrictions, 352 | 306 | 306 | 310 | 310 | 310 | 310 |
| Additional replies, 40 | 36 | 36 | 36 | 36 | 36 | 40 |
| Literal and preference cases, 61 | 55 | 55 | 55 | 55 | 55 | 55 |
| Later instructions, 200 | 160 | 160 | 160 | 160 | 160 | 164 |
| Revision, 220 | 160 | 164 | 160 | 164 | 164 | 192 |
| Fresh dialogue, 268 | 168 | 184 | 168 | 180 | 184 | 240 |
| Immediate-payment language, 120 | 68 | 68 | 100 | 108 | 112 | 68 |

The compact combination retained every successful action trace and increased no measured store, contact or model count. In the 120 immediate-payment paths, valid units stayed at 96, contacts at 212 and model attempts at zero. Store steps fell from 512 to 500, edits from 180 to 168 and simulated charges from 179,858 to 111,636 cents. The 268 fresh paths preserved all 210 valid units and 400 contacts. Four inherited initial failures still used 24 local model attempts. All inference costs were zero. The test families repeat related scripts. The 120 immediate-payment cases were added after identifying the narrow timing change. None of these results predicts a live score.

The 120 paths retain eight unauthorized payments. A second sentence after the prohibition and an extra delivery field in the response each prevent a full match. Other unresolved cases include a preference or “No.” after a prior veto, a deferred order followed by a product answer, omitted approval duties and unrecognized questions. Neither a generic negative check nor a generic “is fine” rule is safe. Roll back the “now” modifier and the compact state change separately. The question change and the new state assignment belong together.

## Larger and rejected experiments

The report labels the three-component diagnostic `selected` for the separate question of which additional mechanisms prevent charges. It is 900,553 bytes and ineligible for packaging. Its denial, time and print-only components individually gained four, 20 and eight revision paths. Their union equals the combined gains on every tested family. No prior successful action changed. Revision checks retained all 144 correct units and 260 contacts, with steps falling from 806 to 800 and edits from 318 to 312. The 28 residual revision paths comprise 16 involving amounts and twelve involving product preferences. This diagnostic omits the separate “now” extension. Evidence for dates covers a small set of explicit future formulas. The guard does not infer a date from the host clock.

A broad search for words denoting postponement, printing, negation or acceptance gained 44 revision paths and lost four. It also lost 23 existing literal cases, 36 later dialogue paths, 68 fresh paths and 40 immediate-payment paths. A catalog-dependent interpretation gained twelve revision paths but lost eight valid fresh purchases. The test placed “Payment” or “Checkout” in the observed material field of an unselected item. The same shopper answer, “Payment is fine.” or “Checkout is fine.”, now caused a decline. Exclude both alternatives. A future design needs evidence that the actual question and the response refer to a particular property. A word seen anywhere in an unrelated listing cannot supply that evidence.

## Reproduction

Run in `private/oro` with assertions enabled. Keep the prior control unchanged. Each trial runs on a temporary agent file.

```bash
A=forks/fork_2/analysis/v28-authority
T=$(mktemp -d)
python3 -IB "$A/trial-Codex.py" "$T/arms" n,w,nw,f,nf,d > "$T/manifest.json"
python3 -IB "$A/dialogue-study-Codex.py" "$T/arms/scr.py" > "$T/dialogue.json"
cmp "$T/dialogue.json" "$A/dialogue-study-Codex.json"
```
