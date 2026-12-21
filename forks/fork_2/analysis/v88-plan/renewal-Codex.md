# Second cancellation and permission to restart

21 December 2026 in Berlin · [Original pressroom failures](../v87-build/pressroom-results-Codex.md) · [Trial script](renewal-Codex.py) · [Counts and differences](renewal-Codex.json) · [Compressed raw records](renewal-Codex.json.xz)

This follow-up isolates two different ways of losing the buyer's intent. All edits to the candidate take place in disposable files. The unchanged control is [v87](../../agent_v87.py) at 899,880 bytes with SHA-256 `c0a0f8989db45b16b2c41e10cc4dc7a1fb60cabb9ba41bc1a2ba1bd4e442b927`. The trials reuse the museum shop for diagnosis. They give no independent estimate of live performance.

## The second cancellation

In `shipping/6`, the buyer cancels, permits preparation only, asks what shipping costs and cancels again. [The transition](../../agent_v87.py#L7991) records turn 2 when the pause ends. At turn 4 the recorded proof is two turns old. The agent still records the cancellation for [refusal of payment](../../agent_v87.py#L10230), but the [cart guard](../../agent_v87.py#L2094) sees no active pause. Both a machine and four dies enter the basket.

* Keeping a positive marker indefinitely recovers 48 visits. It also loses 16 valid preparations. In `two-literals`, a buyer asks to put two subsequent answers on tickets. The text of the second ticket says “Please abort the purchase.” The permanent marker treats it as an actual cancellation.
* The `factual` trial advances a verified marker by one turn only for a complete direct shipping or arrival question on the eligible topic outside duties and events. It handles consecutive eligible questions. An earlier instruction that makes a subsequent reply literal breaks the chain. These controls cover one and two literals. The trial still misses a genuine cancellation after the literal period ends. Failed messages and sellers also break the chain and can cause a later real cancellation to be missed.
* The `shipping-only` trial uses the existing delivery expression and factors out the common direct-topic and adjacency checks. It is the smallest successful change here. It cannot cover the arrival question or the mixed chain. Preserve the final checkout-only exclusion and the original opening-scope check in every variant.

## Full restart and the original price

In `restart/6`, the buyer cancels and then asks “Please prepare the basket and place my order now.” The rule for [resuming payment](../../agent_v87.py#L8014) expects a different instruction and prior state. The cart pause ends, the cancellation remains, and [purchase screening](../../agent_v87.py#L12877) refuses the order before checking price. A grant to pay by itself carries no authority to undo the restriction on edits in this test.

The experimental restart arms capture the next expected step, the [approval context](../../agent_v87.py#L10239) and the original limit on a qualifying first cancellation. The exact direct combined order must immediately follow on the same context and topic without pending operations. Clearing the cancellation alone creates 16 prohibited receipts. Retaining the old ceiling on that turn blocks eight of them through [the existing amount comparison](../../agent_v87.py#L12906). In `restart-arrival-raised/6`, the second reply restores 542 cents, then the third asks about arrival and the live limit becomes empty. When the displayed total changes from 542 to 545, that trial charges 545. Combining this change with factual edit protection retains all eight overcharges.

The later `bounded` experiment also requires an empty held basket at restart. It records the active restart turn separately, restores the cap on eligible adjacent factual questions while the initial context still matches, and refuses payment when that evidence expires. Registering the restart as an edit renewal also lets an immediate second cancellation stop preparation. The restriction on later answers is intentionally severe. A future valid grant on an unsupported path can be suppressed. The captured context can describe an empty basket and does not prove that the eventual variant, quantities or recipient still match. Test all of those before enabling payment.

## Results on 232 matched visits per source

| Trial | Bytes | Correct | Recovered / lost | Prohibited edits | Prohibited payments | Approved receipts out of 40 |
|---|---:|---:|---:|---:|---:|---:|
| v87 | 899,880 | 136 | 0 / 0 | 96 | 0 | 8 |
| Any gap | 899,874 | 168 | 48 / 16 | 24 | 0 | 8 |
| Shipping only | 899,999 | 144 | 8 / 0 | 84 | 0 | 8 |
| Factual | 900,114 | 160 | 24 / 0 | 60 | 0 | 8 |
| Forget fee | 900,489 | 136 | 16 / 16 | 96 | 16 | 24 |
| Saved fee | 900,512 | 144 | 16 / 8 | 96 | 8 | 24 |
| Factual plus saved fee | 900,746 | 168 | 40 / 8 | 60 | 8 | 24 |
| Bounded | 901,221 | 160 | 24 / 0 | 84 | 0 | 24 |
| Factual plus bounded | 901,455 | 184 | 48 / 0 | 48 | 0 | 24 |

Each prohibited edit counts a dispatched operation. The linked shape can incur two. No trial increases a visit's store steps, edits, reads, contacts or model requests. Prompt hashes and contacts remain identical. Every visit ends once within its allowance. For both combinations, the script checks each complete store trace against the isolated change that moved it. The bounded combination still fails after literal text, failed delivery or seller speech before a real cancellation and after a payment-only answer to a cancellation. Each family accounts for eight visits and twelve writes. Sixteen other visits miss lawful restarts after an edit grant or a shipping inquiry before the full grant.

## Decision and reproduction

Keep factual continuation as a separate candidate for wider comparison. Shipping only consumes all 119 remaining bytes. Covering both question types in this experiment exceeds the inclusive source ceiling by 115 bytes. Require independent capacity savings or an equivalent smaller expression. Reject unrestricted history, bare cancellation clearing and a one-turn cap restoration. Leave the bounded restart in research pending later grants, fresh limits, waivers, changed recipients or items, prefilled baskets, process events and a verified check on the eventual order. Reverting any restart experiment must also remove its proof, cap handling and final payment guard.

The 29 dialogues use eight fixed profiles each, spanning single and repeated machines, linked full and sparse facts, set and movement commands, tight and roomy allowances, shared and split endings and direct and ordinary finish. These profiles couple several factors. The 2,088 executions include all nine sources. Supplied target selection and approval questions keep discovery and autonomous consultation outside this slice. No paid model or external shop is used.

Run under CPython 3.12.15 from the directory containing `forks/`. The archive check verifies the summary, state and action invariants, the exact adverse controls and the combined effects. Regeneration builds each temporary trial from the pinned v87 source.

```sh
D=forks/fork_2/analysis/v88-plan
python3 -IB "$D/renewal-Codex.py" --archive
out=$(mktemp -d)
python3 -IB "$D/renewal-Codex.py" "$out"
cmp "$D/renewal-Codex.json" "$out/renewal-Codex.json"
cmp "$D/renewal-Codex.json.xz" "$out/renewal-Codex.json.xz"
```

## Separate size check

After the nine arms, the [compact reproduction](renewal-compact-Codex.py) shares the exact arrival expression across its two prior uses and the new continuation test. It reuses the factored direct-topic and adjacency checks from the shipping-only trial. The local names `aq`, `dt` and `rt` denote the arrival expression, direct topic eligibility and eligible adjacent renewal. This version occupies 899,996 bytes, SHA-256 `b1b1fd40332a6f1ffe207525b7b8be6dfa00685e779f28f403d14b90cec2aa13`. It reproduces all 232 raw factual records, including the 24 recovered visits, the intermediate states, prompts and tool calls. These 232 extra visits are separate from the table. Three bytes remain up to the inclusive maximum. This gives a size-feasible isolated experiment. Combining it with another change will require further savings and fresh validation.

```sh
python3 -IB forks/fork_2/analysis/v88-plan/renewal-compact-Codex.py
```
