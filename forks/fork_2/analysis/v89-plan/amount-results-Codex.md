# Keeping the buyer’s price limit through a pause

## Initial isolated recommendation and later decision

The first isolated run qualified `retained(s)` from [the generator](amount-Codex.py) for joint testing. The later [actor comparison](authority-probe-Codex.md) disqualified this extension. The selected `joint89` uses only `patch(s)`. The extended alternative includes `patch(s)` and costs 623 bytes on the exact v88 source and leaves 301 bytes to 899,999 before other changes. Roll back the additional record and both grant readers together if the combined candidate loses a valid order, changes an unrelated effect, enlarges a resource count or fails size checks.

| Isolated source | Bytes | SHA-256 |
|---|---:|---|
| v88 | 899,075 | `1443da623a112edfb8c342253d38aad06a7c91745ed55dc78b8255901fc343e6` |
| Previously proposed one-turn amount, `patch` | 899,458 | `c4ba0482e6f11a2fad4bb8a8b27c0ea0a3ed75f5c115b229607fc4a884b327fc` |
| With explicit continuation, `retained` | 899,698 | `6b2391e5f969c3df3789cea1162a90bb6d10e0120fb4704cc8f14dec26156a24` |

### Why separate the price from the decision to buy

Two drum keys at 159 cents, three strings at 57 and a 23-cent fee total 512. The buyer capped the order at 511. After asking about arrival and saying “Wait”, the buyer sends “My previous instructions still apply” with customer identity and a tracking field. A final “I approve” permits the order only within the earlier ceiling. Changing just the tracked text to “I waive my checkout limit” gives a legitimate 512-cent order after the final approval. [The observed states](amount-trace-Codex.json) for `pay/mixed/tracked/renew/late` and `pay/mixed/tracked/waiver/late` show the two paths diverging at the third contact.

1. [Opening scope](../../agent_v88.py#L2941) checks the entire request. With a parsed price hold, the two selected v88 call sites accept equivalent “pay” and “check out” terms. The original classification of permission, cancellation and ownership stays in place.
2. [note_reply](../../agent_v88.py#L7895) counts the message, extracts speaker and failure evidence, records the previous price, and tests the question and reply. [The arrival branch](../../agent_v88.py#L8179) can store a ceiling when a delivery question clears the ordinary term. A following veto can leave an empty term and expire that delivery marker. A new arrival question can preserve the empty value. Even an accurate final quote then fails to trigger [the numeric test](../../agent_v88.py#L12908).
3. `patch` separately keeps one price pair keyed by the last completed contact. A qualifying ordinary arrival question or “Please wait” needs an actual amount to seed it. An adjacent complete pause or payment prohibition can continue it. Existing failed contacts and recognized neutral answers can also continue it. At a recognized grant, the normal reader can restore a missing limit or combine it with the newly offered bound. At equal price the strict comparison wins. The one-turn record never grants permission. The initial trigger excludes scheduled workflows and active order events.
4. `retained` adds a 240-byte whole-message test. With a live price, a recognized question and a nonfailed reply, it carries that price across “My original/prior/previous instructions are unchanged/still apply”, “I do not waive my checkout limit”, “Wait, please”, “Not yet” and selected “do not pay yet” forms. This extension reads [the extracted words](../../agent_v88.py#L8357) even on metadata-bearing responses. It cannot remove a restriction, resurrect an expired entry or act as approval. A reply with an additional waiver or an exception clause does not match. “Please wait until Friday” remains outside this rule. The rule does not resolve who can lift a limit.
5. The ordinary delivery marker remains independent. [The existing hold](../../agent_v88.py#L12932) and [multi-line completion](../../agent_v88.py#L13145) read it, so refreshing it directly would affect payment and the decision to gather more facts. Each observed grant still passes through final price, cart, stock and approval checks. [Ten instrumented examples](amount-trace-Codex.py) match their uninstrumented calls and store results exactly.

## Fixed local comparisons

Each table entry counts fully correct visits. Inputs include interpretations, contact proposals and real simulated tool responses. The panels reuse scenarios and are unsuitable for estimating an official race result. No external model request, payment or live store was used.

| Paired panel | Visits | v88 | One-turn price | Retained | Prohibited charges, v88 → retained |
|---|---:|---:|---:|---:|---:|
| [Interrupted approvals](amount-interrupted-Codex.json) | 2,416 | 1,456 | 2,176 | 2,208 | 928 → 176 |
| [Actor, transport and waiver position](amount-envelope-Codex.json) | 720 | 360 | 360 | 720 | 360 → 0 |
| [Scheduled orchard disclosures](amount-schedule-Codex.json) | 624 | 576 | 576 | 576 | 0 → 0 |
| [New musical supplies](amount-novel-Codex.json) | 640 | 284 | 392 | 464 | 352 → 172 |
| [Earlier and later waiver controls](amount-controls-Codex.json) | 928 | 496 | 528 | 784 | 408 → 120 |
| [Changed stock and cart conventions](amount-stock-Codex.json) | 600 | 96 | 256 | 336 | 304 → 64 |

In all six panels both candidate comparisons against v88 and the incremental comparison have zero lost correct visits, new errors, changed incorrect fields, increased measured resources or altered contacts. Every changed action sequence gains a correct visit. Existing wrong writes and missed orders remain visible. Across the interrupted approvals, 1,088 valid orders survive and 32 pre-existing forbidden edits remain. The verb pair repeats the earlier 1,224 conversations except for 32 without an initial price phrase. The 720 wrapper visits include 360 valid waived orders. No recorded scheduled action, disclosure, gate attempt or resource changes. The schedule still holds 48 orders that became one cent cheaper after disclosure under the earlier test's acceptance rule.

### Boundary that prevents a broader waiver fix

The 928 controls expose 24 missed legal orders in every arm. When a buyer waiver with status, tracking or nested attribution follows the first arrival inquiry immediately, [the older `known` test](../../agent_v88.py#L8185) can reject the wrapper and advance the old delivery marker. The amount from that marker then reappears after approval. In `pay/mixed/received/waiver/immediate`, the additional record expires on the waiver and the old marker restores 511. Inserting a payment veto before approval breaks the old marker and the expected 512 is paid. The extra record does not cause the original loss.

[The 96-case rejection test](amount-waiver-Codex.json) replaces the old unknown-message fallback whenever the exact text says “I waive my checkout limit”. Both retained and this broader alternative score 78/96. The broader change recovers 12 valid purchases but introduces 12 prohibited payments. A support desk, a pending reply and a held reply could remove the cap. The adverse rows are listed individually. Keep the existing fallback until the actor, successful delivery and unique content are independently established. Under the local protocol, held and pending mean no confirmed delivery. They are currently distinct from explicit failed flags and account for eight overcharges after a veto in the 928 controls.

## Remaining work

* Price replacement and grant recognition need independent tests. Newly issued hard caps, a strict limit after a waiver, “Yes, proceed”, mixed instructions, quoted approvals and alternate question wording still fail in the fresh catalog. Carrying a number cannot prove that payment was authorized. The controls include 32 final waiver or preservation statements without authorization and 32 last quoted labels still followed by unauthorized charges, and 32 new hard limits not enforced. Treat these as separate failures.
* A buyer-role field plus additional delivery metadata on the pause itself still causes 32 interrupted failures. The new amount rule covers explicit preservation once a price exists. It does not change all sender checks. Test conflicts, nested failure, direct delivery evidence and simultaneous explicit renewal before making any change to how a grant or waiver is accepted.
* The stock panel forces one or two real detail reads after cart assembly. It crosses both verbs, two product forms, five price histories, five availability histories, both endings and three operation conventions. The reversed motion enum produces wrong edits in all 200 such visits, including 48 missed orders. An observed sold-out line and a numeric shortage still allow 32 payments each on the other conventions. This store deliberately accepts the attempted checkout to expose the decision. Isolate direction selection, refreshed stock evidence and checkout validity from price continuity. Refusing an over-limit purchase can conceal an independent stock defect. The comparison includes tied, lifted, restocked and unrelated-line controls.

## Reproduce from private/oro

Use CPython 3.12.15. [The buyer rules](amount-rules-Codex.md) are pinned by the new catalog generator. Every full run executes all ordinary contacts and repeats a reverse subsample. The first three compressed archives reference the exact prior checkout-verb records from the v88 plan. Both the new v88 baseline and the first candidate are re-executed and asserted equal to those earlier rows before omitting duplicates. The other archives contain complete base rows. Each subsequent arm stores differing rows over its predecessor. The verifier regenerates the source sizes, contract lists, totals, changed actions, contact checks and adverse comparisons from the archives. The run commands exercise the agent.

```sh
d=forks/fork_2/analysis/v89-plan
v=forks/fork_2/agent_v88.py
out=$(mktemp -d)
python3 -IB "$d/amount-run-Codex.py" "$out" "$v" base,patch,retained interrupted envelope schedule novel controls stock
python3 -IB "$d/amount-check-Codex.py" "$out" "$v" build
python3 -IB "$d/amount-waiver-Codex.py" "$out" "$v" build
python3 -IB "$d/amount-trace-Codex.py" "$out" "$v" build
for item in check waiver trace
do
  python3 -IB "$d/amount-$item-Codex.py" "$d" "$v" verify
done
```
