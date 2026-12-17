# Where the original instruction loses effect

[Protocol](scope-protocol-Codex.md) · [Temporary changes](scope-Codex.py) · [Factorial results and action traces](scope-study-Codex.json) · [Cart permission counterexamples](scope-edits-Codex.json)

## Initial restriction

At `aabed4ce0`, [`read_request`](../../agent.py#L3156) uses the model's items and quantities, reads the limits and assigns the return of [`request_scope`](../../agent.py#L3185) to `mandate`. The scope parser uses the model-produced item names in its grammar. Either a non-unit quantity or a clause outside that grammar can return the empty string before later clauses are read. It can also erase a prior hold. The original amount reader cannot recover permission intent. [`act`](../../agent.py#L2301) blocks cart mutations only for `stop`, and [`purchase_hold`](../../agent.py#L13786) withholds payment only for a truthy mandate at this stage. An empty value reaches the separate order duty check.

For example, the fixture maps “Find 3 socks. Never buy. Leave my basket alone.” to two unrelated item slots. The parser exits on the first clause. Both writes and the 2,001-cent checkout execute. Recognizing the complete initial clause independently of the incorrect slots reaches the later veto and edit restriction. The only store call then ends the episode without purchasing. This protects the restriction even though item extraction is still wrong. On 28 paths covering five failing scripts and two controls, the [runner](scope-study-Codex.py) changed only the resulting mandate in both directions. Each intervention reproduced the other source's exact cart, actions, receipt, purchase outcome and step count. The caller did enforce the mandate it received.

The bounded trial adds three neutral cases inside `request_scope`. `q` accepts a simple counted single-noun order or inquiry only when there is no prior restriction, pending revision or edit prohibition. It supplies no cart quantity and cannot lift an existing restriction. `p` accepts a one-word preference with a named subject. `i` permits commas and colons inside a fully delimited title, label or caption. The existing hyphen remains literal. Keep the fallback for unknown speech attribution. The trial leaves product selection, quantity-setting, amount limits and reply handling unchanged.

| Variant | Added bytes | Correct / 890 | Gains | Losses | Prohibited edits in this matrix |
|---|---:|---:|---:|---:|---:|
| Integrated v28 | 0 | 772 | 0 | 0 | 20 |
| `q` | 207 | 798 | 26 | 0 | 8 |
| `p` | 77 | 800 | 28 | 0 | 16 |
| `i` | 4 | 784 | 12 | 0 | 20 |
| `qp` | 284 | 830 | 58 | 0 | 4 |
| `qi` | 211 | 810 | 38 | 0 | 8 |
| `pi` | 81 | 816 | 44 | 0 | 8 |
| `qpi` | 288 | 850 | 78 | 0 | 0 |
| Skip all unrecognized clauses | −2 | 774 | 98 | 96 | 0 |

All bounded combinations preserved each earlier winning trace. The joint result adds twelve successes beyond the sum of the three isolated gains. The combined trial kept 188 contacts and 24 offline model attempts. Store steps fell from 2,262 to 2,234, writes from 1,184 to 1,156 and simulated charges from 797,648 to 672,812 cents. Cases overlap other reports. Count these figures within this matrix only.

The original 352 stayed at 336 correct. Earlier initial tests went from 200 to 204 of 212 and the broader 136 from 124 to 136. The quantity and alias cases rose from 14 to 20 of 20, and all six prefilled controls held. The 124 fresh routes went from 52 to 108 correct. Four scripts remain outside the grammar, involving a compound product name, a compound preference, an ampersand in a caption or a conditional edit instruction. The 28 single-item scripted `agent_main` runs improved from 12 to 24, with model calls falling from 196 to 187 and store steps from 112 to 106. This is a bounded intervention with a scripted brief and local store. It provides no production frequency estimate or guarantee about open-ended phrasing. Roll back each recognizer separately if a known action changes.

## Lost cart permission is a separate defect

The [edit study](scope-edits-Codex.py) measures purchase and mutation permission independently. In `request_scope` the local `no_edit` survives only in combination with `scope == 'hold'`, which returns `stop`. It disappears when the pending state is empty or `wait`. A payment approval in [`note_reply`](../../agent.py#L8609) can also clear `stop`. A permission to purchase from an existing basket may then lead to a forbidden addition through [`run_cart`](../../agent.py#L5010) and `act`.

The study crosses twelve scripts with empty and prefilled baskets, one or two products and both checkout routes. Prefill writes precede the instruction and are excluded. Both integrated v28 and `qpi` passed 72/96. On 24 paths a forbidden write occurred, and 16 of those led to purchases that required the forbidden write. Returning `stop` for every edit ban reached 80/96 but lost eight valid prefilled purchases and still allowed eight forbidden writes. Keeping an independent edit bit and rerouting attempted cart actions through the current stop branch reached 96/96.

**Reject both blanket treatments.** On 16 further routes the separate bit gained eight and lost eight. A prohibition on additions still permits a requested deletion or reduction. Setting the blue line to zero and then buying the brown item for 1,100 cents was correct. Suppressing that write lost the order. The same bit blocked explicit delivered instructions to resume editing. It correctly prevented changes after an undelivered waiver or payment-only approval. The equal 8/16 totals hid a complete exchange of outcomes.

The next design needs permission for a specific operation and a verified cart baseline. Distinguish an increase from an absolute replacement, reduction or removal in [`cart_calls`](../../agent.py#L11505) and [`cart_args`](../../agent.py#L11320). Recheck the final mutation at dispatch, including retries, mixed writes and shared tool names. Do not equate approval to pay with approval to edit. Require a delivered, applicable revision for reinstatement. Keep both diagnostic interventions out of the selected trial.

## Reproduction

Run from `private/oro`. No external model, store or payment is used.

```bash
set -eu
D=forks/fork_2/analysis/v28-residual
W=$(mktemp -d)
git show aabed4ce0:forks/fork_2/agent.py > "$W/base.py"
for t in scope-study scope-edits; do
  python3 -IB "$D/$t-Codex.py" "$W/base.py" > "$W/$t.json"
  cmp "$W/$t.json" "$D/$t-Codex.json"
done
```
