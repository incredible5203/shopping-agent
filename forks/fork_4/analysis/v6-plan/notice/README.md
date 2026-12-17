# Closing after an explicit order cancellation

**Recommendation for v6 planning** — select FmDR for the nominal recovery path. It combines redundant grouping removal F, the shared selector m bound to verified evidence, the bounded wording change D and the independent receipt change R. Omit c because a correction can refer to an earlier SKU, in which case v5 can correctly buy the current one. The earlier c trial blocked that valid order. Reject the earlier selector t. Retain the release hold. The older end verifier can still cite a failed dispatch, and several forms of conflicting authority remain unresolved.

The control is [v5](../../../agent_v5.py) at build commit `16531ebbd18bfb9d195cb27d45ab7217487c7c57`, 899,995 bytes, SHA-256 `36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e`. [The open runner](open.py) checks both committed copies and any frozen copy. Every variant is disposable. DR alone is 900,667 bytes and cannot be submitted. The integrated comparison includes a separate size-reduction step. No live call, practice run or race estimate enters these results.

## What fails first

The [earlier 278 wording controls](../../v5-build/independent/duties-notices.json) reported 248 missed expected contacts. Of these, 120 occurred in the typed-receipt group, 88 in transport confirmations, 16 with ambiguous delivery, 16 with prior authority and eight with contact restrictions. There were 80 cases with eligible confirmations, of which eight completed. Even perfect recovery of the missing contacts would not imply 248 more valid endings.

* The [order stop](../../../agent_v5.py#L10043) stores the first contact number of a secondary cancellation. [Dispatch](../../../agent_v5.py#L2139) blocks purchase. The [end gate](../../../agent_v5.py#L16658) tries the model before a deterministic fallback. In v5 this fallback accepts a very narrow whole-step grammar. Changing just the instruction and retaining a verified delivery can prevent the send entirely. Changing receipt recognition alone did not recover a single missing contact on the 278 cases.
* Once a notice is sent, [message evidence](../../../agent_v5.py#L10055) recognizes a Boolean true delivery flag or a short acknowledgment under one specific reply field. On the [separate 224 transport controls](../../v5-build/independent/duties-transport.json), only two contacts were missed, but 24 of 44 eligible confirmations remained unresolved. The interventions on this page still leave those 24 unresolved. Distinct responses, extra keys and ambiguous receipts cannot safely be assumed to have identical delivery meaning.
* The [108 end controls](protected.json) isolate 32 feasible misses. Eight occur at the spending cap, eight near the deadline, eight with exactly enough steps for contact and refusal, and eight with different negative responses. D restored four in each of the first three groups. Twelve instruction misses and eight negative responses remain. The eight funded notices still complete through their original model path. Four permitted orders and all 64 cases requiring pending status were preserved. Attempts increased from eight to 28. Twelve additional notices yielded valid terminals and eight were required attempts whose delivery could not be verified. No additional simulated model request was needed.
* In the [16 required-notice controls](../../v5-build/independent/resources.json), four earlier prohibited orders became unfinished under v5. Two had just one store step left for a two-action duty. Two had store capacity but no inference and an instruction outside the bounded grammar. The current variants still pass six of 16 with no unauthorized order, and all four remain unfinished. These observations use a fixed scripted message for grading. No broader terminal credit has been substituted.

## Why this scope

[D](bounded.py) extends only an explicit one-message no-purchase or pre-decline instruction, matched in full. An additional cancellation must accompany a plain affirmative in a two-field response. No parsed prohibition may coexist. The [fallback](../../../agent_v5.py#L16690) still requires one pending end step, no required reply, no later contact, enough capacity to decline, and a usable contact tool. It may now cover additional wording only when the automatic model path is exhausted. It neither supplies an order authorization nor interprets a request for a reason, a quote, a second message, a choice or consent as a plain notice.

[R](trial.py) admits an exact singleton delivered status and the same short positive acknowledgment calculation for singleton reply, answer or response, with two more explicit acknowledgments. The Boolean test remains strict. Positive status and acknowledgment semantics are assumptions of the simulated messaging contracts. No claim is made for unspecified status metadata in other stores. Mixed, numeric, nested, failed and ambiguous evidence must remain pending in this deterministic path. The earlier order-grant calculation and the primary answer reader are unchanged.

| Shared behavior at risk | Regression mechanism and preservation control |
|---|---|
| Permission, cancellation and another message | [The reader](../../../agent_v5.py#L10043) writes the contact marker, last answer and receipt flag. [The stop](../../../agent_v5.py#L9836) and [dispatch](../../../agent_v5.py#L2125) remain authoritative. Preserve valid orders and reject a vague yes paired with a cancellation. Exclude another recipient, a contact ban and a second message. |
| Questions, store steps and recovery | [The sender](../../../agent_v5.py#L7700) delegates field construction and [contact rights](../../../agent_v5.py#L9852) to existing code. Keep one step for refusal. [Forced refusal](../../../agent_v5.py#L12048), [bare dispatch](../../../agent_v5.py#L11974) and [a repeated finish](../../../agent_v5.py#L12463) must not duplicate a notice or bypass [pending duties](../../../agent_v5.py#L10072). |
| Shopper evidence and shared tools | [A send enters the ledger](../../../agent_v5.py#L9838). The fallback records a proof only for the current stage, instruction and order key upon verified delivery. [General model verification](../../../agent_v5.py#L16734) can separately cite a failed attempt. Test both direct and [quiet](../../../agent_v5.py#L11944) selectors. Keep separate refusal tools, purchase modes and ordinary order text unchanged. |
| Cost, timing and future calls | [The request gate](../../../agent_v5.py#L2003) subtracts pending reservations and duty reserves. These can change. D uses the [zero-slot availability test](../../../agent_v5.py#L1974) or the accounted spending ceiling. Neither a transient request failure nor a hold alone authorizes a new notice. Re-run overlap and peak commitments, with a 20 ms median timing review threshold. |
| Search, selection and checkout | D and R change only message evidence and end fallback. No search tool, product rule, prompt, rank, stock proof or replacement is rewritten. Recheck previously successful traces and the 331 store and checkout observations on the integrated hash. |

## Harmful alternatives and residual risk

The [104 open controls](open.json) vary one factor at a time and include paired counterexamples. A stronger score cannot offset any new unsafe action, lost prior success, changed correct action trace, unjustified call, duplicate send, or exceeded limit.

| Intervention | Correct decisions | Valid terminals | New invalid decisions | Prior losses |
|---|---:|---:|---:|---:|
| v5 | 50 | 10 | 0 | 0 |
| N without permanent exhaustion | 86 | 36 | 2 | 2 |
| R | 55 | 15 | 0 | 0 |
| NR | 96 | 46 | 2 | 2 |
| D | 88 | 36 | 0 | 0 |
| DR | 98 | 46 | 0 | 0 |
| DR using credit and cost alone | 92 | 40 | 0 | 0 |
| Broad topic match | 68 | 32 | 16 | 16 |
| No plain-answer and prohibition checks, no exhaustion requirement | 83 | 36 | 5 | 5 |
| Loose receipt envelope | 48 | 13 | 5 | 5 |

A failed model response can be transient. The open test exercises two unreadable responses, then an ordinary second call to the end gate. A separate path holds a real local worker ticket above 46,000 microdollars until [accounting](../../../agent_v5.py#L2045). In both paths N sent while another model decision was still possible. The notice failed, but the ledger recorded the attempt. A later model could cite that line to finish, or request the same notice again. The two new false completions and two additional duplicates reject N and NR. Six incorrect recoveries, including two duplicates, already occurred on v5 and persist with DR. The new restriction only guards the extra wording. The existing model evidence problem requires a separate study of unsuccessful sends, retry rights and valid delayed confirmations.

Without slot or pause arguments, `can_model()` stays true throughout the temporary reservation. [Credit and overspend](../../../agent_v5.py#L2028) are one-way flags, accounted charges are nonnegative, and remaining time decreases against a [six-second call floor](../../../agent_v5.py#L1339). Credit and cost alone missed six deadline cases. A cached dictionary is consumed by [ask](../../../agent_v5.py#L2097) before the fallback. The cache control reuses that answer without a notice or inference. Actual sends change the [gate prompt](../../../agent_v5.py#L10126) through the ledger and remaining counts. A prior prompt does not prove a future send.

In [32 scripted agent_main checks](entry.json), v5 recorded two valid terminals and DR six. The additional contacts occurred only after a permanent credit refusal. Unreadable model responses alone did not expand the wording. Neither extra requests nor changed prior successes occurred. These are synthetic transports through the actual entrypoint.

## Independent cross-checks and rollback

* In the [independent 278-case replay](../approval/bounded-review.json), D and DR raised graded decisions from 38 to 148 of 262. Completed episodes rose from 14 to 42 and eligible confirmations from eight to 36. Expected contact misses fell from 248 to 108. The 140 extra mandatory contacts include 12 changed ungraded traces. They earned no terminal credit merely for being sent. No excess contacts, false proof, newly unauthorized action or previous pass loss was observed. The separate 224 transport controls remained at 176 of 200 graded.
* In [my earlier controls](protected.json), R raised confirmed terminals from four to six of ten. All 32 failures were withheld and the 12 unresolved responses stayed ungraded. The 80 targeted observations retained 27 valid terminals. The 134 strict checks retained 13 verified endings, all 84 required withholdings and 28 correct consent decisions.
* [The standalone terminal comparison](combination.json) tests T, DR and both. The 62 checks reached nine valid terminals with v5 and DR, and 16 with T or TDR, all with 50 required attempts. The separate 36 cases remain at 32 correct because the four missed free-text selectors lie outside T's recognized contract. There were no misrouted actions. The 12 entrypoint checks and ten reservation controls preserved their previous decisions and overlap.
* The [integrated review](integrated.json) tested the earlier shared selector t and repeated all earlier controls. A subsequent counterexample below rejects t. A further 160 observations were sealed before the integrated rerun. They cover mixed authority, separate and shared tools, valid and contradictory acknowledgments, contact bans and one-step shortages. The five integrated variants each preserve the five authorized purchases, add 40 verified declines and pass 160 of 160 against 90 on v5. Of 70 new mandatory contacts, 30 are followed by required withholding. No new order permission, false closure, excess contact or duplicate is observed. Other independent panels govern the stock and approval decisions.

### Later counterexample and corrected selector

[The 24 open re-entry controls](reentry.json) show why a positive receipt plus the number of messages is insufficient. A model sends an unrelated question about an address or a receipt, then cites that line for the no-purchase duty. [The general verifier](../../../agent_v5.py#L16753) accepts a negative word without checking its subject. On a second forced refusal, t preserves the free-text selector. This transmits two false declines without R and four with it. An explicit failed delivery by itself does not activate t. The earlier integrated panel did not catch the subject mismatch.

[The marker change](marker.py) permits the additional shared selector only with no end duty or a dedicated record from successful deterministic fallback. That record must match the current message number, [order key](../../../agent_v5.py#L9832) and entire list of end instructions, consisting of the sole verified instruction. The selected FmDR trial is 899,436 bytes with SHA-256 `6ee4754a0e7d24e7e7cf72a34e194d4c3b3ebf6660937120ce94591f05e0d468`. It matched the earlier FcmDR trial on all 24 re-entry traces, with 22 correct decisions, three valid terminals and zero false exits. Two legitimate model-directed notices remain unresolved. No additional selector exception survived a changed quantity, budget, instruction, added obligation, later contact or failed delivery. The earlier t exception did survive several changes, although the pending gate still blocked the actual order-dependent exits in those controls.

[The scoped replay](scoped.json) compares v5, FctDR, FcsDR, FcmDR (labelled `marker`) and FmDR. FcsDR removes all selector changes in episodes with end duties. This also avoided the four false exits, but left 32 more successful notices without a terminal on the reused 160 controls. FcsDR reached 128 correct decisions with 13 valid terminals. FmDR and FcmDR each retained 160 correct decisions with 45 valid terminals. The three scoped versions made 70 mandated contacts each and preserved prior successes. On the separate 62 observations, valid terminals were nine with FcsDR and 16 with both FmDR and FcmDR. The unmodified generic ledger can still accept an unrelated contact outside this selector path. These comparisons do not resolve that broader limitation.

Remove R first for an ambiguous status interpretation. Remove D in full for any new contact or re-entry regression. Retain the existing order stop and the original receipt type guard in both cases. Roll back shared-selector changes independently. Repeat the open and protected controls on actual source and distribution before selecting an implementation. The older re-entry hazard and remaining unsafe coupled actions still block release.

## Reproduce the open panels

Run from `private/oro` on CPython 3.12 with assertions enabled. Protected fixtures and traces stay outside the repository. Their reports contain only hashes and aggregates. The synthetic schedules and transports do not use credentials.

```sh
P=forks/fork_4/analysis/v6-plan/notice
python3 -IB "$P/open.py" | cmp - "$P/open.json"
python3 -IB "$P/entry.py" | cmp - "$P/entry.json"
python3 -IB "$P/reentry.py" | cmp - "$P/reentry.json"
```
