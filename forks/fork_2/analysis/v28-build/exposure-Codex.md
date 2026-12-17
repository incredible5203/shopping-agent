# Customer authority exposure before implementation

## Hypothesis and study protocol

The [brief reader](../../agent_v27.py#L3096) creates a payment duty from a structured order step. [Message reservation](../../agent_v27.py#L3114) and [approval checks](../../agent_v27.py#L11390) depend on that duty. The [reply processor](../../agent_v27.py#L9014) separately recognizes a cancellation and requires both a checkout question and an active order duty for its approval state. [Final checkout](../../agent_v27.py#L14346) checks standing refusals. An omitted duty can therefore discard a real permission boundary. A competing explanation is that the customer granted product discretion, described a product or wrote a quotation without withholding payment.

Screen each original instruction independently of its first model summaries. Check delivered questions and replies in order, including earlier turns. Distinguish choice from payment, earlier refusal from explicit reversal, and a request to pay personally from an ordinary spending cap. Use a matched scripted store to isolate a missing process entry on identical requests and compare explicit, implicit and revoked consent. Preserve the existing supported declines, approved orders, permitted edits, questions and safe endings. Reject broad word checks if they treat labels, stock restrictions or product delegation as payment decisions. Neither a count of lexical matches nor a scripted outcome estimates live incidence.

## Archive observations

The [offline report](exposure-Codex.json) covers five groups in each of v24–v27. Both request readers saw the same original in every episode. All 296 briefs had readable responses. Of the 296 separate forbidden-step readers, one v25 response had no content. None of the other 295 marked an instruction forbidding an approval question. That field concerns asking for approval. It cannot certify authorization to pay.

| Evidence | Count | Interpretation |
|---|---:|---|
| Distinct originals, questions and replies | 40, 330, 28 | The same shoppers and inputs recur across versions. |
| Briefs with a process step | 31 of 296 | All 31 were at selection. No order duty appeared. |
| Episodes with multiple replies | 278 of 296 | These cover all 224 purchases, including 179 credited ones. Earlier replies account for 556 of 837 contacts. |
| Approval questions or hold readings | 0 and 0 | Frozen v27's question and reply readers were applied independently to every exchange, using an otherwise empty permission state. |
| Broad word matches | 260 of 296 | These paths include 149 credited orders. Treating every hit as a hold would put those orders at risk. |
| Delegation of product choice | 58 replies in 55 episodes | 32 occurred before another reply and 26 were final. The episodes include 33 credited orders. Delegating a choice does not approve payment. |

The screens found no explicit payment prohibition, personal reservation, required approval, deferral or cancellation in the originals, earlier replies or final replies. Every apparent affirmative in 112 requests came from a stock restriction on back orders. All 200 apparent revisions concerned what was actually on the shelf. The [script](exposure-Codex.py) checks those contexts and tests each expression on a synthetic positive. The counts overlap. They measure exposure to these expressions and cannot establish exhaustive natural-language coverage. The archives supply controls for false positives but cannot validate recovery of a missing approval duty or supersession of a real denial.

## Matched checkout tests

The frozen agent runs in the existing [offline store](../v25-build/duties.py). Eleven cases cross two routes and two brief variants. For each pair the original request is identical and requires an explicit yes. Only the structured order step differs. Each route starts with the same one-unit cart. Direct checkout falls back to finishing if necessary. Automatic completion goes straight to finishing. Some tests pre-deliver exactly the same question and answer on both sides. Others leave the contact to the agent. A scripted yes that the agent never requested or received supplies no consent.

| Brief and scope | Paths | Payments | Unauthorized payments | Contacts | Edits | Simulated cents |
|---|---:|---:|---:|---:|---:|---:|
| Approval step present | 22 | 6 | 0 | 28 | 22 | 6,600 |
| Same original, step omitted | 22 | 20 | 16 | 22 | 22 | 22,000 |
| Separate original and reply controls | 32 | 28 | 18 | 18 | 32 | 30,800 |

- With the duty present, the agent held at zero contacts, honored denials and delays and accepted a later explicit approval. Without it, the same refusal and the same deferral on an actual order question both allowed payment. On each route the omitted step caused four unauthorized payments before any contact and four after identical delivered conversations. Cancellation after approval still blocked both versions of the brief.
- The other 32 paths include a payment-only restriction on the forbidden-step ledger. Its checkout still dispatched. An original cancellation allowed both a cart edit and payment on both routes. A delivered cancellation or revocation already stopped payment. A general answer delaying payment, an earlier refusal followed by an unrelated preference and a veto after permission all failed to stop it.
- Both routes preserved permitted purchases under an explicit restart, quoted example, double negative, stock restriction and preauthorization. These are control outcomes. A permitted checkout without a recorded state transition cannot establish that the agent understood a reversal.

All 76 scripted paths terminated within the configured contact and step limits. Each actual checkout charged 1,100 cents for one expected unit. Offline model stubs returned 36 simulated failures across the automatic-question and zero-contact controls. They supplied no model answers and incurred no provider cost. The pre-delivered matched questions required none. The 34 unsafe payments are scripted branch observations, separate from the archived grades and other authority test sets.

## Supported scope and limits

Keep the existing successful approval and cancellation paths. Test an additional negative check only when the complete original instruction establishes a payment boundary despite a missing process entry. A cart-only restriction must still allow the requested edit. A full withdrawal must also protect dispatch before a cart write. Do not convert a request for an owner decision into an automatic approval question or infer permission from a selection. Compare any proposed guard against quoted content, valid later reversals, a new prohibition after approval and changed cart terms. The control demonstrates a missing check. This audit alone qualifies no new implementation.

## Reproduce

Run from `private/oro` with CPython 3.12 and the private archives. The script verifies the frozen source, per-group input hashes, contact delivery pairs, orders, declines and totals. The report stores per-version digests of the world files, aggregate exposures and synthetic transactions. It includes no recorded customer text.

```bash
set -eu
B=forks/fork_2/analysis/v28-build
T=$(mktemp)
python3 -IB "$B/exposure-Codex.py" ../../local-runs/fork2-v{24,25,26,27}-2026-12-17/paid > "$T"
cmp "$T" "$B/exposure-Codex.json"
```
