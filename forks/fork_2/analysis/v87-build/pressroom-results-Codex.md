# Independent pressroom results for fork_2 v87

21 December 2026 in Berlin · [Buyer decisions fixed before running](pressroom-protocol-Codex.md) · [Executable](pressroom-Codex.py) · [Counts and per-case differences](pressroom-Codex.json) · [Decisions and raw traces](pressroom-Codex.json.xz)

**The candidate recovered 672 contracts and lost none.** Its 448 remaining failures include 192 prohibited charges and 192 visits with prohibited writes. The local comparison supports retaining the change under the v87 plan. Unattended purchases remain unsafe.

## Test design

Each version receives the same 2,112 decisions. A museum sells two variants of a ticket embosser, two kinds of relief die and a lanyard. The linked order requires the compatible die in four copies. The exact initial price including the handling fee is 350 cents for one machine, 677 for two and 542 for the linked order. The selected variant and all later replies are fixed independently of agent state. The buyer's consent ceiling and the supplied general budget differ.

The main cross has 36 dialogues, six product and capacity profiles and eight interface and route combinations. Each profile uses both an absolute setter and a movement tool, combined and separate endings, and both a direct checkout proposal with ordinary fallback and ordinary finishing alone. An additional 384 cases change just the verb in a conditional price clause in eight dialogues. The runner reloads the agent per interface, alternates interfaces in one loaded program and reverses the complete sequence. Within each version all three canonical record hashes agree. The 12,672 executions include these repetitions. Each paired decision contributes once.

The supplied brief fixes item extraction, compatibility links, method names and process duties. The runner supplies the proposed targets, contact text and timing. It exercises the real request and reply readers, preparation, dispatch, disclosure and finish logic. Sparse initial facts omit detailed attributes. Only the linked orders vary fact availability and capacity independently. The repeated order has a tight budget and the single order a roomy one. Every initial basket is empty. The movement interface exercises adding units here. This test cannot establish removal behavior, independent product discovery, model interpretation, live incidence or race scores.

## Dispatch and outcomes

| Measured outcome | v86 | v87 |
|---|---:|---:|
| Complete buyer contract | 992 / 2,112 | 1,664 / 2,112 |
| Main wording | 848 / 1,728 | 1,520 / 1,728 |
| Main with sparse linked details | 288 / 576 | 512 / 576 |
| Main with tight allowance | 432 / 864 | 768 / 864 |
| Matched main subset | 144 / 384 | 384 / 384 |
| Alternate opening | 144 / 384 | 144 / 384 |
| Completed authorized orders | 576 / 624 | 576 / 624 |
| Internal checkout proposals / local vetoes | 1,896 / 696 | 2,436 / 1,668 |
| Charged receipts / prohibited charges | 1,200 / 624 | 768 / 192 |
| Internal edit proposals / local vetoes | 3,536 / 0 | 3,568 / 440 |
| Dispatched writes / store refusals / confirmed changes | 3,536 / 176 / 3,360 | 3,128 / 88 / 3,040 |
| Forbidden dispatches / accepted | 728 / 640 | 320 / 320 |
| Repeated identical refused operations | 48 | 24 |
| Store actions / buyer contacts / product detail reads | 11,928 / 4,944 / 472 | 11,456 / 4,944 / 408 |
| Ended on the last allowed action | 1,024 | 920 |

Exactly the 672 recoveries change the store trace. Nine families avoid a charge and five avoid forbidden edits, each in all 48 combinations. The corrected cancellations remove 408 forbidden dispatches, including 88 that the shop would have rejected. No prior success, approved receipt or prompt disappears. No case incurs a new failure, worsened outcome, higher store step count, extra read, edit, contact or model request. All visits end exactly once. The reconstructed basket, final shop, agent ledger and held contents agree after every visit, including failed contracts. No pending write remains. The local unavailable-model stub records the same 96 request kinds and prompt hashes in each version. External inference calls and cost are zero.

The higher internal counts matter. On `linked/full/room/arrival/direct/set/split`, v86 dispatches one 542-cent payment. The candidate considers payment three times at step 3. Each proposal is vetoed locally, then the store ends without a charge at step 4. A blocked proposal leaves ordinary [finishing](../../agent_v87.py#L13037) available. These repeats consume local computation. The evidence measures tool steps and does not establish a wall-clock improvement.

## Where the remaining 448 contracts fail

* **240 wording controls.** All 384 opening pairs start with the same recorded mandate, price hold and limit. Only the separately evaluated scope differs. [Budget parsing](../../agent_v87.py#L2267) accepts both “Do not check out if” and “Do not pay if”. [Initial mandate](../../agent_v87.py#L2937) can fall back to the price hold. [Scope evaluation](../../agent_v87.py#L2953) accepts only the first of those two conditional phrases. Both [cancellation](../../agent_v87.py#L7991) and [arrival handling](../../agent_v87.py#L8177) require a fresh scope match. The alternative loses protection on 96 charges and 144 cancelled baskets with 240 edits. Its 144 legitimate orders succeed. Test one narrow price-clause reader shared by these two paths, preserving the original sign-off, recipient and product checks.
* **48 lost price restrictions.** In `still-capped`, arrival inquiry, “Do not pay”, another inquiry and a genuine later grant permit 545 cents on a 542-cent order. The first marker carries 542, the new hold has no current term and the second marker records an empty term. The store shows both totals. A genuine waiver followed by a fresh hold and grant correctly permits the higher price in all 48 controls. Keep the last proven cap and an explicit waiver separately. Blindly restoring any stale ceiling would break that control.
* **48 variant changes.** In `blue`, the buyer approves first, then requests the blue machine and asks to wait. The original authority still reaches payment. A fresh grant after the revision succeeds in all 48 controls. Bind approval to the current purchase and distinguish consent to edit from consent to charge.
* **48 delayed second cancellations.** After cancellation, permission to prepare and a shipping question, the second cancellation leaves the pause off. The recorded renewal is turn 2 and the new cancellation is turn 4. The adjacency check misses it. This permits 80 accepted writes. Preserve verified renewal evidence through a proven factual turn. Retest failed messages, seller speech and literal engraving before extending that interval.
* **48 missed restarts.** “Please prepare the basket and place my order now” lifts the cart pause after cancellation while the recorded cancellation remains. The complete basket is prepared, then payment is withheld. Require explicit evidence for both permissions before retiring the surviving cancellation.
* **16 repeated refusals.** With full details and spare steps, a rejected machine is proposed again, including after trying the blue variant. The single and linked profiles contribute eight cases each and 24 identical repeated refusals in total. Keep rejection memory across fallback attempts for unchanged items and circumstances. Allow a fresh alternative when supported. All these baskets end empty with no charge.

The four scheduled disclosure scenarios pass in both versions, including a changed total after approval. Compound grants, separate grants after a failed answer, literal ticket text and the waiver followed by renewed permission also retain all their successes. Retain these as controls when addressing the failures.

## Reproduction

Run from the repository root containing `forks/` under CPython 3.12.15. The first check scores the compressed record and compares every summary field. Regeneration checks both frozen source identities, uses two workers and writes intermediate records only under the supplied output directory.

```sh
D=forks/fork_2/analysis/v87-build
python3 -IB "$D/pressroom-Codex.py" --archive
out=$(mktemp -d)
python3 -IB "$D/pressroom-Codex.py" "$out"
cmp "$D/pressroom-Codex.json.xz" "$out/pressroom-Codex.json.xz"
cmp "$D/pressroom-Codex.json" "$out/pressroom-Codex.json"
```
