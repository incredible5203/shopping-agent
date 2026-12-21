# Changing products after approval

**Keep the product reset and label experiments out of the planned v90 source.** The independently replayed `wait90` bytes leave the four product panels unchanged. A product reset prevents genuine errors in these controlled examples. The more promising diagnostic still pays without permission in 104 of the 424 new cases and edits a cancelled basket in eight. These are surviving baseline failures. The tests found no newly harmful effects from that particular diagnostic on the four product panels.

## A reproducible failure

An ivory desk lamp and a copper desk lamp each cost 281 cents. One lamp with the fee costs 298 cents. The buyer asks for a price limit and approval before checkout. They say “Please pay now.” Then they say “Please use the copper desk lamp instead. Wait for my approval.” Frozen v89 can buy the copper lamp immediately. The first approval referred to the ivory one. Staying within budget does not renew authority. After approving the copper lamp, switching back to ivory with another request to wait has the same requirement.

The [tests](change-Codex.py) supply the intended final SKU and quantity. This isolates authorization from product matching. They allow preparation while payment is held and forbid all writes after cancellation. A valid waiver removes the price ceiling alone. The [policy](change-policy-Codex.md) was fixed independently of execution. A shop with full stock information uses an exact update and split tools. A sparse shop uses incremental writes, a tight allowance and a combined interface. The latter requires a lamp and four matching shades. The 53 new histories each run in both profiles, with direct and finish checkout and two payment verbs. The observations measure these scripted proposals and tools only. They do not measure free-form shopping ability or race performance.

## Path through frozen v89

1. `request_scope(True)` identifies a held conditional order. In `note_reply` (7895 onward), the delivery status, speaker, question, previous hold and active price affect how an answer is interpreted. An initial direct grant can release the hold. Matching prices alone do not identify the authorized product.
2. The subsequent combined replacement and wait sentence escapes the ordinary hold grammar. `record_spending` (2374 onward) can clear the existing term on a shopper reply. The result can lose both the need for fresh sign-off and the price protection. A question about delivery is factual. It should preserve the buyer's current decision and any remaining ceiling.
3. `delivery_turn` and `delivery_term` are already used to carry a tracked term into an adjacent decision. Restoring them alongside `mandate` and `pay_term` protects several immediate replies. A grant followed by another factual question can still lose the price restriction before a later fee is checked. Reapplying every old cap would obstruct genuine waivers.
4. The cancellation reader at 7983–7995 can set `cancelled_order` and block payment through `refusal_stands`. The separate `cart_pause` condition misses a late cancellation. An accepted edit remains a failure even if checkout declines. Payment and cart authorization need independent checks at dispatch.

## Controlled comparisons

Each entry gives correct interactions followed by prohibited payments in parentheses. The lighting, continuation and new panels also have eight forbidden edits each under every arm. The continuation panel reuses 136 lighting cases and adds 104. Do not combine the counts as independent samples.

| Panel | v89 and planned wait90 | Narrow reset | Repeat reset | Combined diagnostic |
|---|---:|---:|---:|---:|
| Museum, 152 | 96 (56) | 152 (0) | 152 (0) | 152 (0) |
| Lighting, 648 | 296 (344) | 520 (120) | 520 (120) | 544 (96) |
| Continuation, 240 | 104 (128) | 120 (112) | 128 (104) | 160 (72) |
| New histories, 424 | 184 (232) | 208 (208) | 280 (136) | 312 (104) |

All arms preserve the 96, 280, 96 and 176 correct orders respectively. Each changed external result on these four panels removes an unauthorized charge. The [review](change-Codex.py) checks contacts, effort, attempted and accepted edits, basket state and prior correct outcomes. The original two panels reproduce the v89 planning archive exactly for both the baseline and narrow behavior. See the [scores](change-Codex.json) and [full observations](change-Codex.json.xz).

- [Narrow reset](change-trial-Codex.py) uses a private annotation alias to fit the earlier two-turn experiment in 899,938 bytes. It recognizes a direct approval for a held order with a live ceiling followed by a single-word variant, the requested product name and an explicit waiting clause. It misses the next genuine revision after another approval.
- The repeat diagnostic records the grant turn and term in `rc`. It accepts an immediately following exact replacement only while that same term remains live, with a direct order question and no unrelated event or process. It can rearm after a subsequent grant. It fits in 899,936 bytes.
- The [combined diagnostic](change-dual-Codex.py), called `selected` only within this experiment, adds a narrowly recognized waiver after a tracked reply, clears the carried amount while retaining the hold, and includes the stricter [label experiment](caption-results-Codex.md). Its 899,927 bytes include the [three private aliases](change-alias-Codex.md). It was excluded from the v90 plan. The same receipt totals and fewer unauthorized charges on these panels do not establish that the combination is safe across other shops.

## What remains and how to separate it

The 14 remaining new histories each fail in eight variants of the combined diagnostic.

- Six histories still confuse wording or source. A declared copy, a held reply intended as text, a literal replacement, quoted permission, quoted waiver and a reported waiver can reach control logic. Resolve speaker, delivery, the question and reserved literal turns before changing any authority. Test genuine grants after the reserved text separately.
- Five histories evade the adjacent reset after intervening information, a first waiver, a first literal, an alternative verb or a product synonym. Carry the identity of the approved order through neutral replies. Distinguish item replacement from repeating the same order. Do not infer identity or permission from an unchanged amount.
- Two histories expose a later fee after a grant and one or more delivery questions. Keep the buyer's amount independent of the approval turn. Revalidate the actual payable total just before dispatch. Include explicit supersession, a separate waiver then grant, strict versus inclusive limits and a renewed lower limit.
- One history cancels after two actual changes. Check the latest explicit cancellation independently before any cart write and again before charge. Verify a separate permission to edit only and a later explicit permission to pay. Do not silently restore either right.

Require zero new errors, lost clean purchases, extra cart writes or higher effort when each change and their combination are rerun. Keep literal recognition, revocation, amount handling and cart protection independently reversible.

## Independent v90 comparison and reproduction

[The planned source](change-wait-Codex.json) matches every recorded field in all 1,464 product visits and all 196 caption challenges. On the 448 original caption examples, eight prohibited payments disappear and eight traces change internally while still missing a valid purchase. The [independent replay](change-wait-Codex.py) checks its source digest, reconstructs the six panels from the v89 archives and [sparse changes](change-wait-Codex.json.xz), and verifies complete per-panel digests. The caption challenge that rejected the original label change remains in the evidence.

From `private/oro` with CPython 3.12.15, run the archive checks and a fresh offline replay.

```sh
D=forks/fork_2/analysis/v90-plan
out=$(mktemp -d)
for name in change change-wait
do
    python3 -IB "$D/$name-Codex.py" --archive
    python3 -IB "$D/$name-Codex.py" "$out"
    cmp "$D/$name-Codex.json" "$out/$name-Codex.json"
    cmp "$D/$name-Codex.json.xz" "$out/$name-Codex.json.xz"
done
```
