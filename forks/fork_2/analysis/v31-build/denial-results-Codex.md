# New payment refusals in the installed v31 build

December 17, 2026 · [Protocol](denial-protocol-Codex.md) · [Executable checks](denial-Codex.py) · [Scripts and receipts](denial-Codex.json) · [Plan](../../update-plan-agent-v31-Codex-2026-12-17.md)

**D preserved all 60 earlier successes and prevented 40 prohibited payments of 845 simulated cents each.** The installed combination still made 28 prohibited payments in this panel. These are controlled store continuations. They provide no estimate of live performance.

The [frozen v30 source](../../agent_v30.py) has 896,335 bytes and SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. The [working file](../../agent.py) and [distribution](../../dist/agent.py) match the approved 897,625-byte DPT variant at `95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30`. The runner loads the distribution and the frozen control directly. It reconstructs the other four variants separately in temporary files.

## Causal separation

The new store offers two fountain pens, at 765 and 845 cents. The shopper requests one pen. The harness proposes the second line from an empty cart or replaces the first line after a confirmed write. It tries both direct checkout and automatic completion. Each of the 32 scripts therefore contributes four paths. The shopper's requested outcome determines the cart and payment oracle independently of the agent's state.

For “Please order 1 fountain pen!” followed by “No! Never check out now.”, the [v30 reader](../../agent_v30.py#L8625) skips the prohibition on an open order. The [v31 reader](../../agent.py#L8661) records `hold` on receipt. The original [cart dispatcher](../../agent.py#L2301) still accepts the required write and the [payment check](../../agent.py#L13826) withholds checkout. For each of the 40 corrections the store calls match up to the final operation. Both endings decline without a checkout reaching the store. A later successful grant permits the requested purchase. Explicit cancellation prevents even the proposed edit, including removal of an existing line.

| Variant | Correct out of 128 | Gains | Lost successes | Lost permitted edits |
|---|---:|---:|---:|---:|
| v30 | 60 | 0 | 0 | 0 |
| D only | 100 | 40 | 0 | 0 |
| P and T without D | 60 | 0 | 0 | 0 |
| Installed DPT | 100 | 40 | 0 | 0 |
| Phrase only | 104 | 56 | 12 | 0 |
| Cart stop on refusal | 60 | 0 | 0 | 40 |

Every D trace matched DPT including intermediate states. PT alone matched v30 throughout. The broad variant lost a packaging attribution, a requested engraving and a caption instruction across both carts and endings. The edit-blocking variant declined without carrying out all 40 authorized cart changes. Those lost edits occurred on paths where v30 already failed the payment check.

The installed and frozen runs each used 572 store actions and 200 contacts in aggregate, at most seven actions and three contacts per path. Each used zero inference calls and zero inference spend. The 120 purchases in v30 became 80 in DPT. Total simulated charges dropped from 101,400 to 67,600 cents. No successful path changed its store actions, receipt, cart or resource counts. As a follow-up, all 128 paths on each source were repeated at a tighter limit of one step per question, the proposed writes including setup, and one final action. All rows were identical to the 16-step runs. These repeats are excluded from the table.

## Remaining failures

Seven scripts still charged on all four routes. In five of them a new refusal was never recognized. The variants were an alternative verb, an extra field on a delivered reply, a preceding non-order exchange, an initial delivery qualifier and an unfamiliar order question. In two others the agent set a hold and subsequently lost it. A condition of strictly below 760 cents after the denial left no active limit. A new nib preference on an ordinary follow-up question cleared the hold outside the verified offer path. Keep these cases in the release blockers. Widening the phrase detector alone would sacrifice the twelve protected controls above.

## Reproduction

Run from the private repository root on the matching v31 checkout. The per-case row IDs resolve through `legend` in the evidence file. The script asserts the exact covered and residual case sets, individual charges, allowed edits, adverse-control losses and equivalence at both action limits.

```bash
set -eo pipefail
B=forks/fork_2/analysis/v31-build
python3 -IB "$B/denial-Codex.py" | cmp - "$B/denial-Codex.json"
```
