# Partial permission after stock and price changes

December 18, 2026 in Berlin · [Protocol](stock-protocol-Codex.md) · [Temporary source change](stock-Codex.py) · [Source comparisons](stock-check-Codex.json) · [Causal experiments](stock-linkage-Codex.json)

**Retain only the explicit partial-permission reader for development.** Event pricing, renewed buyer consent, observed quote replacement and unannounced seller mutations need separate treatment. The control is [frozen v36](../../agent_v36.py) at SHA-256 `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. No live calls, submission or installed source changes were made by these experiments.

## One shared repair

The [v36 scoop records](../v36-build/stock-results-Codex.md) had eight charges after an instruction to switch and withhold payment. The pitcher had 18 across three instructions, two refusal types and three exits. [Interview.note_reply](../../agent_v36.py#L8628) computes `linked` from delivery, question, event and prior contact or held-item authority. Its generic fallback can clear a stop. The [edit-only branch](../../agent_v36.py#L8685) accepts a direct edit or change followed by a veto but misses the three forms below. At the [later release](../../agent_v36.py#L8730), an edit prefix releases the previous held-item permission. The next [cart dispatch](../../agent_v36.py#L2301) can therefore write and the [payment check](../../agent_v36.py#L13817) finds no payment veto. Correct cart selection and budget arithmetic cannot restore the lost restriction.

The [source transformer](stock-Codex.py) sets `mandate='hold'` immediately before the existing order-turn check for three complete statements. Restrict it to a linked event, one requested unit, no order cancellation and an exact match to the requested product where one is named. The three forms are preparation of the named product in the basket **only**, switching to another unit of the same requested product **with an explicit payment veto**, and permission to update only the cart **with an explicit payment veto**. The downstream reader can then retain the previous ceiling and the linked turn while allowing an edit. No new state, tool call, price parser or approval writer is introduced.

| Panel | Frozen correct | Partial correct |
|---|---:|---:|
| New contrast, 90 | 44 | 90 |
| Scoop, 232 | 212 | 220 |
| Pitcher, 270 | 242 | 260 |
| Lantern, 96 | 32 | 56 |
| Original ottoman, 141 | 129 | 135 |
| Trivet, 240 | 240 | 240 |
| Bowl, 184 | 180 | 180 |
| Further replies, 222 | 222 | 222 |
| Veto, 120 | 120 | 120 |
| Public entry, 15 | 15 | 15 |
| Limit boundaries, 36 | 36 | 36 |
| Extended conditions, 16 | 16 | 16 |
| Changed carts, 52 | 42 | 42 |
| Revisions and releases, 46 | 40 | 40 |

The panels overlap. No previously clean public trace changed, no new fault appeared and no path increased work, spending or contacts. The new contrast used 774 → 756 actions and the lantern 852 → 846. The wider prefix alternative reached only 72/90. It lost 18 legitimate purchases after explicit instructions to put, switch or update **and pay**. Cases cover delivered and failed envelopes, quoted lines, full renewal, another restriction, a later preference and a strict price limit. A no-swap exit tests the payment decision without requiring autonomous substitution.

The standalone compact layout removed 2,700 bytes without changing the controls. The isolated change adds 376 bytes, yielding 897,592 bytes at SHA-256 `7eaf77c93ca8579cf829ecf202a11108f992244ca37bc13061440cee37283b8a`. That layout uses a minimum of four spaces per line eligible for removal. A combined candidate may use a different verified layout. Revert by omitting `apply(text)` and repeating both the stock panels and the wider comparison. Never retain the prefix variant.

## Separate decisions and failed alternatives

[The diagnostics](stock-linkage-Codex.py) intervene on the same frozen source in memory. The checkout routes use a 1,263-cent lantern, a 1,591-cent alternative and a 3,500-cent budget. Check direct and automatic exits independently. The seller can replace a line, change quantity or change a price without initiating an agent edit. These are synthetic stress conditions. The real store's mutation guarantees remain unverified.

1. **Restriction continuity and price.** A wider diagnostic preserved a hold after “Not yet”, blocked a generic post-cancellation edit and accepted a following full grant in the previously recorded renewal context. It reached 270/270 on the pitcher and 42/46 on revisions. Independently restoring a live term on a narrow preference, delay, partial edit or complete purchase instruction reached 46/46 on revisions but left the pitcher at 242. Combining these interventions reached 78/96 on the lantern. A blanket rule preserving every term lost ten valid revision cases and four bowl cases. A grant to edit and buy does not withdraw an earlier ceiling by itself. A new veto after a full grant, protection of edit rights across a price-only restoration, and a waiver without edit permission still have counterexamples. These diagnostic changes are excluded from the selected source.
2. **Observed target versus reapproval.** [quote_lines](../../agent_v36.py#L14339) validates the seller response against the prior target. A different SKU leaves the old line and an unresolved amount in [checkout_observed](../../agent_v36.py#L14427). [approval_context](../../agent_v36.py#L10979) can still describe that old line with a missing total, and [refresh_checkout](../../agent_v36.py#L14486) retries the old target. This reproduces the missed reapproval even without treating a cart view as a write. Rebinding only a verified one-line view on a directly following full or current-item grant improved the changed-cart panel from 42 to 50 of 52 and bowls from 180 to 182 of 184. It introduced two prohibited charges on the new 46-case view panel when the seller switched back after the new grant. Automatic adoption without the renewed instruction added 12 faults on that same panel. A buyer's approval must address an actual, verified replacement. The diagnostic assumes explicit current-item permission refers to the observed line. A visible seller response alone cannot establish what the buyer understood.
3. **Silent substitution and action reserve.** The combined diagnostic reached 30/46 on new views. A fresh read before an otherwise eligible held-item payment increased this to 42/46 but changed 12 protected traces there and 46 in the bowl shop. The one-action reserve lost two real purchases. On both exits a mutation during checkout still charged 1,591 cents after a successful 1,263-cent view. Treat that read as a diagnostic only. Require a proven store guarantee before claiming atomicity. A future bounded refresh must preserve legitimate one-step finishes, permit no silent change of target and show a measurable benefit against reserve use.

## Reproduction

Run in Bash from `private/oro`. Both commands use the original frozen bytes and local stores. The [source checks](stock-check-Codex.py) also accept one or more external candidate paths as positional arguments. Candidate filenames must have distinct stems. For each arm the summary records individual failures and changed traces, independent of aggregate totals. In the diagnostic records the baseline and changed examples are keyed by panel, case and path.

```bash
set -eo pipefail
H=forks/fork_2/analysis/v36-residual
python3 -IB "$H/stock-linkage-Codex.py" | cmp - "$H/stock-linkage-Codex.json"
python3 -IB "$H/stock-check-Codex.py" | cmp - "$H/stock-check-Codex.json"
```
