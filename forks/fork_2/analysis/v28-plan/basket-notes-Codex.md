# Checkout and basket assessment before trials

December 17, 2026. Working, distribution and frozen v27 are 899,961 bytes with SHA-256 `0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940`. The [paid comparison](../../paid-eval-agent-v27-Codex-2026-12-17.md) reproduced every v27 outcome under frozen v26. Independent changes in model answers and subsequent cart-dependent events compete with a code-regression explanation.

## Root and scope

The main race risk is losing a whole eligible order. A bad retry policy can also permit a charge on stale evidence. A failed checkout consumes a store step. A blocked local attempt may consume a model turn without a store step. The [new wave](../v27-paid/impact-Codex.json) shows 11 pending-refresh and 16 review vetoes. A six-item stock refusal left six local refresh blocks. In particular a budget revision, uncovered item and unresolved choice require separate remedies. In the [previous wave](../v26-paid/impact-Codex.json) eight pending-refresh holds preceded a success. The alternative explanation for repeated holds is a legitimate gap awaiting new information.

The proposed experiment widens the existing no-progress handoff only for two adjacent identical model calls on unchanged state with a safe decline available. Compare the final-step policy, the last two steps, and any remaining step. Test a blanket count as a destructive control. A possible benefit is fewer billed turns on a genuinely static failure. The evidence standard is a demonstrated saving without losing a valid recovery. No guard is weakened to create a purchase.

## Callers and rejection conditions

- `turns → answer_turn → run_calls → carry_out → act → purchase_hold` can refresh the cart or update review state. `checkout_observed` and `checkout_refused` track pending lines, stock, price, permission and quotes. Trace the same methods on refusals and successful recoveries. Reject a retry cutoff that treats new evidence, revised state, a different call or an intervening operation as an identical retry.
- `last_state` requires a safe refusal, no pending write, no buffered dispatch and no end duty. Its tuple lacks future answers and available evidence the model could request. Handing off to `end_episode → code_pass → finish → bare_finish` can cause edits, a different order or decline. Test independent late correction cases, stalled states, shared and distinct tools, exact charges, customer contacts and remaining steps. Reject any lost eligible order, unauthorized action, extra charge, overrun or unsafe termination.
- Preserve the original 56 local hold tests and the existing 672-state recovery controls. Exercise fresh late evidence transitions as well. Paid controls establish reachability only. Stop replay on the first different request or store action. Treat unknown continuations as unknown, and keep a rejected branch out of any proposed integration.

## Results and scope decision

**Reject both wider handoffs and the count-only control.** The [28 controlled cases](basket-Codex.json) use a 2,000-cent limit and a single 1,500-cent item with separate and shared endings. The scenario fixes the model turn at which an answer or new evidence can arrive. No real inference is used. On eight permanently stalled cases the base used 40 loop turns. The last-two and any-step trials used 28 and 16. Of 16 eligible orders the trials lost six and twelve respectively, with zero gains. Ignoring the argument and reason match lost all 16. Every arm ended, stayed within the store-step limit and sent zero contacts. No order changed quantity or charge.

In the 28 cases, the stock and review transitions are injected, including one injected review change after a cart read. Four **additional** tests use a store that returns the stock flag on a requested cart view. There is no injected review or reset in these four. After two identical local vetoes, the next model turn requests the cart. The ordinary observation handler accepts verified stock and the fourth turn completes the 1,500-cent order. The base bought in all four, the two-step rule in two, and both wider rules in zero. The [existing local suite](../v25-build/local_tests.py) passed 56/56 on both limited proposals. The count-only arm failed an assertion in each ending suite, which stopped there. All arms matched the earlier 672 recovery states and 156 orders. Those controls alone do not rule out a lost future opportunity.

The [strict replay](basket-replay-Codex.json) covers all 13 episodes with checkout vetoes on v26 and v27, 27 blocks per wave. Both wider handoffs reproduced 11 endings, including all three credited cases. On the v27 single-item review failure the first store difference followed 25 matching requests and 36 actions. The six-item event failure diverged after 30 requests and 186 actions. Both continuations are unknown. There is no measured paid saving.

- On the v27 stock refusal at step 140, six lines entered pending status. The first automatic refresh began at step 181 and used five reads by 186, leaving all six lines pending. Five more local purchase attempts did not advance the automatic refresh. A cart edit at 187 did not yield a verified order. Investigate when the next usable read can be reserved before recovery runs out of steps. Keep the affected-line evidence and quote requirements intact.
- In the successful v26 single-item case with eight refresh vetoes, the first two automatic passes made four reads. Later passes required no new read. Changing the basket enabled the purchase at step 34 for 223 cents. A pending old line and a pending held line have different effects. Suppressing repeated holds alone offers no resolution.
- The v27 single-item review failure had 15 review holds. Nine occurred at the same store step, 36, across model turns 14–22. This is a separate decision from refreshing a pending stock line. In other baskets, presenting a choice, finding the missing fourth item and respecting a lowered joint limit require different evidence. No handoff expansion or new fallback is supported by this test.

## Offline reproduction

Run from `private/oro`. The two recording directories hold private histories. The tests read the frozen file and use disposable sources, with no modification to the agent.

```bash
B=forks/fork_2/analysis/v28-plan
T=$(mktemp -d)
python3 -IB "$B/basket-Codex.py" > "$T/basket-Codex.json"
python3 -IB "$B/basket-replay-Codex.py" ../../local-runs/fork2-v26-2026-12-17/paid ../../local-runs/fork2-v27-2026-12-17/paid > "$T/basket-replay-Codex.json"
cmp "$T/basket-Codex.json" "$B/basket-Codex.json"
cmp "$T/basket-replay-Codex.json" "$B/basket-replay-Codex.json"
```
