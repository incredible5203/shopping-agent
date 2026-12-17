# Concurrent shopper answers · v5 planning

**Select `guarded` for combined testing. Reject `change` on its own.** Start with [v4](../../v4-build/README.md) at `be67e48d5`. The unshared [guarded trial](trial.py) adds 483 UTF-8 bytes and exceeds the ceiling alone. The parent plan must recheck the combined hash, byte savings and interactions. These trials use only local scripted stores.

## First decision and competing explanations

[Message evidence](../../../agent.py#L9970) selects the first top-level string whose key contains reply, answer or response. With an affirmative reply and a second answer cancelling the order, it records only the affirmative answer. The ordinary grant path accepts it even though the stricter single-use payment path rejects a multi-field observation. In the seeded `direct/cancel_second` observation, the 9 USD basket was already valid, the order permission was marked satisfied, and checkout was transmitted without another model request. Swapping the field order stopped checkout. This reproduces a field-selection problem independently of price, stock, model inference and contact limits.

A separate cancellation signal is needed because the same observation can arrive after approval, during a question about a receipt. A broad stop on “do not proceed” incorrectly cancels both a mug order and a two-line order when the shopper only declines the receipt. Applying the existing withdrawal parser to every string can also mutate the order based on unrelated fields. An unconditional check on matching SKU price or zero stock loses genuine reservations and locked prices.

The first focused branch (`scoped`, also called `change`) set the existing global cancellation flag. [Contact restrictions](../../../agent.py#L9779) then disallowed a required final notice. Two previously correct endings failed. Skipping the correction while an end duty remained allowed a cancelled order to go through when the first reply was affirmative.

## Selected boundary

Look only at additional top-level strings in exact reply, answer or response fields, ignoring case. Require a complete explicit cancellation of the order or purchase, or an instruction against placing the order. The existing failed-delivery, error and truncation checks run first. Preserve the existing primary reply, its evidence and its withdrawal processing. Set a separate persistent order stop and clear permission. The [existing stop predicate](../../../agent.py#L9762) now also covers that signal. [Common dispatch](../../../agent.py#L2073) checks it on purchases even through fallback or retry. A later cart key does not reset this signal. The correction never grants authority. An ordinary receipt refusal leaves the order alone.

The order stop permits required end notices. The global cancellation path for a primary cancellation remains unchanged. The new state does not independently forbid every optional message or cart edit. Further tests should cover those effects, conflicting time stamps, multiple permitted end duties, explicit reinstatement, and store-specific meanings of answer fields. The assumed contract here treats concurrent shopper answers as current. It does not interpret history fields, arbitrary nested data or quoted examples as live instructions.

## Comparisons

[Matrix](matrix.json) · [Baseline and changed rows](rows.jsonl) · [Fixed cases and scripts](probe.py)

| Variant | Entry / 62 | Seeded / 45 | Required closing notice / 5 | Rejection evidence |
| --- | ---: | ---: | ---: | --- |
| v4 | 44 | 31 | 4 | A second cancellation can be ignored |
| Blanket multi-field block | 28 | 19 | 1 | Loses 34 entry successes including benign metadata |
| Apply withdrawal to all strings | 40 | 32 | 1 | Loses 14 entry successes |
| Cancel on broad expressions | 52 | 38 | 2 | Loses two valid receipt answers |
| Price and stock fields | 44 | 31 | 4 | Four entry gains and four lost successes |
| Focused cancellation and fields | 54 | 41 | 2 | Retains price, stock and notice regressions |
| Focused global cancellation | 54 | 41 | 2 | Blocks two required notices |
| Skip pending end duties | 54 | 41 | 4 | One cancelled checkout still transmitted |
| **Separate order stop** | **54** | **41** | **5** | Zero changed prior successes |

The 31 entry scenarios each run with three and seven steps. All 62 finish after one store question, with 436 simulated model requests on both v4 and the selected arm ($0.0654 at the fixture rate). Ten outcomes improve across five wordings and field arrangements. The seeded cases include a second cart line, fallback, a read and a transient rejection. They grade actual purchase transmissions, with zero inference credit. A correct block may leave the probe unfinished. Seeded terminal counts drop from 41 to 32 because nine formerly transmitted purchases are now withheld. These are bounded decisions. The separate closing checks require a notice, a decline and termination. The one recovered case spends its remaining permitted contact and two scripted requests ($0.00030) to satisfy that duty, raising total requests from eight to ten. All previous valid actions, messages and costs remain identical in these panels.

Four challenge types remain unsafe in both main panels, including stock and price changes alongside a positive answer, a secondary revocation of permission and a request to wait. The eight failing entry runs repeat those four cases at two limits. This correction does not establish safety for all compound observations. Hold release. Revert the new state, stop check and permission handling together on a lost valid outcome, new unsafe transmission, blocked notice or unexplained resource increase.

Run from the private repository root. Omit the optional candidate to verify the stored matrix. Passing an actual file from the fork or the dedicated offline build directory adds that file to the comparison. The script checks exact v4 bytes from Git and uses the existing in-memory proxy.

~~~sh
A=forks/fork_4/analysis/v5-plan/approval
python3 -IB "$A/probe.py"
~~~
