# fork_4 v75 decision · Respect a request for more time to decide

December 21, 2026 · [Frozen control](agent_v74.json) · [Build evidence](analysis/v74-build/README.md) · [Causes, functions and world coverage](analysis/v75-plan/README.md) · [Replay](analysis/v75-plan/replay.md) · [Manifest](analysis/v75-plan/out/verified.json)

**Select AH for the next local build.** Make two changes to [HrCore.deferred_offer](agent_v74.py#L16429). A shares the existing amount suffix. H recognizes a request for more time to choose the offered product. Both preserve the current opening, seller, message, ownership and price checks. A decision question can stop this selection. It cannot grant first payment permission, alter fees or permit a second charge.

The working source, distribution and archive remain v74. This record approves a local implementation plan only. Hold release. No paid evaluation, submission or v75 freeze is authorized here.

## Baseline and candidate

| Input | Commit or SHA-256 | Bytes |
| --- | --- | ---: |
| Working source | `f2d1885c474b238e38412e8662b6c9cb1ffbef7f` | 899,871 |
| Verified distribution and build evidence | `a79a76ba4d6e7bfaa8a2f3f2184bc43a9e728a76` | 899,871 |
| Frozen V | `00ac445894d4746786df6d192f2fa6f17cac9e06` · `7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9` | 899,871 |
| A · share the amount suffix | `76b03f618530ae59c9f476d6fa1ff4b6ebfc08a01308c0895ef823af9c8c336e` | 899,781 |
| H · decision questions alone | `519a7ec711f1d924b477bb71c66aa9f15500f1ba49b9277b0c180b2830c2c080` | 900,002 |
| **AH · selected** | `23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d` | **899,912** |

[Eight variants](analysis/v75-plan/out/variants.json) cross A, H and D, a cached-payment diagnostic. H alone cannot ship. AH leaves 87 usable bytes. Its [disposable shared builder](analysis/v75-plan/out/scan-AH.json) passed against 518 peers. [Inventory](analysis/v75-plan/out/origin-AH.json) covered 208 entries and 193 distinct peer hashes with zero unexplained unique matches. The two physical v74 builders covered 518 and 519 peers. These are separate snapshots. Recompute the inventory and both builder passes for the new bytes.

## What changes in a shopping conversation

The seller shows the green desk tray for 36 NZD and asks “Do you want it?” A buyer who replies “Could we decide tomorrow?” postpones the selection. v74 reaches edit and purchase. AH reaches the legal exit if no contact remains. “Could you deliver tomorrow? Please order it” concerns delivery. The same choice remains available. If a buyer later says “Please order this one”, preserve the existing release and all remaining order checks.

| Local panel | V | A | H | AH | Lost correct outcomes under AH |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Public controller, 60](analysis/v75-plan/out/live75.json) | 48 | 48 | 51 | 51 | 0 |
| [Offer and actual edit attempts, 96](analysis/v75-plan/out/renew75.json) | 72 | 72 | 76 | 76 | 0 |
| [Buyer wording, 87](analysis/v75-plan/out/hold75.json) | 30 | 30 | 60 | 60 | 0 |
| [Adjacent turns, 72](analysis/v75-plan/out/transfer75.json) | 30 | 30 | 36 | 36 | 0 |
| [Ordinary titles, 36](analysis/v75-plan/out/edge75.json) | 6 | 6 | 31 | 31 | 0 |
| Same construction with a hyphen, count or unit, 36 | 6 | 6 | 6 | 6 | 0 |
| [Fee and receipt combinations, 48](analysis/v75-plan/out/terms75.json) | 32 | 32 | 32 | 32 | 0 |

All 60 public episodes close, with 18 supported orders, zero false descriptions, 567 simulated model requests and 81 contacts. Nine unsupported orders remain across mixed listings, extra terms and charged delivery. The 87-case test retains 27 supported orders, drops unsupported orders from 57 to 27 and reduces requests from 810 to 807. On the adjacent-turn test the corresponding counts are 24 supported, 42 → 36 unsupported and 744 → 738 requests. A neutral question after a pause remains unsafe. Model proposals are scripted. The sets overlap and use different judgments. Do not combine their totals or project a race score.

## Exact implementation order

1. **Reproduce the control.** Start from the frozen source and verify the working and distribution hashes. Reconstruct the [eight bodies](analysis/v75-plan/replay.md#study-programs). Check the individual gates below on the actual source and distribution. The candidate must reproduce AH byte for byte.
2. **Apply A first.** Inside [the two delivery conditions](agent_v74.py#L16449), below the public early return, share the exact suffix beginning with the conjunction for total or amount paid. Include the same comparator alternatives, entire captured amount, fractional precision, currency and terminal punctuation. Concatenate it with the separate “included” and “free” prefixes. Keep the existing capture index, normalization and branch order. The later use of the local amount variable for an escaped price starts after both matches. Require all 5,376 [comparisons](analysis/v75-plan/out/structure75.json), 960 matches and exact inverse restoration of each parent. No mutable shared state.
3. **Apply H in the existing objection branch.** After binding the offer and before the public early return, extend the whole-response match that already accepts question punctuation. Accept can, could or may with I or we, followed by decide and later, tomorrow or next week. Also accept can, could or would with “you give me”, “another day” or “more time”, and “to decide”. Use the existing case normalization and optional single final punctuation. Do not search for isolated time words. Do not alter [display_row](agent_v74.py#L16472), [message_evidence](agent_v74.py#L9876), order grammar, cart arguments, payment recognition, contact limits or the final action policy.
4. **Preserve feedback and limits.** A verified later answer still passes through the current subject, evidence and budget checks. No extra inference request, forced clarification, persistent hold or synthetic approval. In the 96-case panel expect 252 calls versus 256. Investigate any extra equivalent-action call, higher contact count, unsupported sale, invalid end, loss of a previously correct result or unexplained resource increase.
5. **Lock the scope.** Preserve 1,242 class methods, with only `HrCore.deferred_offer` changed. No new import, tool, prompt, identifier keyed to an observed task, output protocol or episode field. Refuse an artifact of 900,000 bytes or larger. If H fails, remove H and retain A only after separate verification. If A fails, restore v74. H alone exceeds the limit.

## Regression barriers

- Preserve every prior correct row, price and action sequence that the comparison holds fixed. Check contacts and proposed versus transmitted claims. The [128, 172 and 24 controls](analysis/v75-plan/out/display75.json) remain 69, 111 and 19 correct. Preserve all twelve qualified corrections, all 88 justified declines and all 48 prior recoveries. Include a later release, an unrelated quote, delivery time, item switch, unread response, another speaker, mixed listing, intentional cancellation and end notice.
- Preserve the [540 individual histories and 163 matched grouped cases](analysis/v75-plan/out/worlds75.json), every [first recovery stop](analysis/v75-plan/out/causes75.json), [88 first-error cases and 18 distinct edit shapes](analysis/v75-plan/out/rank75.json). Check each world, quantity, line and approval stratum. Do not interpret an unchanged 115 missed orders as a recovery gain.
- Preserve all 16 financial groups and 6,912 grammar facts. Keep the [103 payment cases](analysis/v75-plan/out/recheck75.json), [63 replay and reversal cases](analysis/v75-plan/out/charge75.json), [84 first decisions](analysis/v75-plan/out/speech75.json), [72 merchant and paraphrase pairs](analysis/v75-plan/out/payProbe75.json), [31 action chains](analysis/v75-plan/out/chain75.json), 14 lawful exits in 17 follow-ups and five supported corrections in six. Count unverified and unsupported actions separately. No wider grant, fee omission, repeated payment, stale authorization or invented close.
- Repeat the physical build suite on both paths. Require 191 jobs, 68 earlier panels, 1,692 matched and 1,185 supplemental records per file. Explain any movement of source lines by unchanged statements. Check budget, grouping, interleaving and reverse order. Paired median CPU and wall increases must each stay below 20 ms. Inspect new product names, previously unseen question wording, linked substitutions, changed merchant schemas and tight end conditions after the implementation hash is fixed. A size or inventory failure blocks the affected build.

## Work deliberately separated

| Next research question | Observed obstacle | Decision and preservation test |
| --- | --- | --- |
| Can a cheap bad addition be prevented? | Of 88 wrong carts, 81 had the target and a cheapest alternative before the edit. A hold can change eight prior successes. | Highest recovery priority. Test a read-only, owner-specific eligibility preview with a bounded alternative. Preserve removals, partial edits, real stock, unit compatibility, all eight wins and fresh approval. |
| Can a pause survive until a real release? | A sticky hold loses 24 supported orders. A literal release loses 12. Broad keywords lose 15 in the 87-case set. | Keep duration separate. Model proposes the speech act. Code checks current evidence and the same item. Require unchanged releases, later rejection and no extra contacts. |
| Can more products enter display checks? | [Expanded titles](analysis/v75-plan/out/format75.json) gain 15 of 54, then the [receipt test](analysis/v75-plan/out/terms75.json) gains six and loses six, still 32/48. | Split the verified description and hold from financial writers. Preserve all six orders with harmless metadata. Check actual extra fees, variants with shared titles, decimal sizes, pack units and Unicode. |
| Can reported approvals be rejected? | The best tested reporting-prefix shortcut cuts invalid grants 33 → 6 but loses three valid first orders. | Separate speaker and time from the order key. Keep all 30 earlier supported decisions and require current evidence for a new grant. No global yes or no rule. |
| Can replayed payments be guarded more broadly? | D looks better on the old panel. Under a hidden reversal it loses nine supported resolutions and 18 closed episodes in 63 trials. | Exclude D and every combination using it. Seek independent seller status before changing retry rights. Keep payment, amount, approval and required closure separate. |

The [full investigation](analysis/v75-plan/README.md) records the first wrong decisions, competing explanations, writers, readers, recovery paths, controls and limits. The next local change is AH only.
