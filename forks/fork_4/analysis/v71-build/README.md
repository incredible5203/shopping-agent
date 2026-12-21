# fork_4 v71 · Keep a recorded payment across identical cart writes

December 21, 2026 · [Decision](../../update-plan-agent-v71-2026-12-21.md) · [Control](../../agent_v70.json) · [Reproduction](replay.md) · [Manifest](out/verified.json) · [Archive](../../agent_v71.json)

**Local freeze. Hold release.** V71 withholds another purchase after an exact positive payment record and a continuous sequence of matching writes. It leaves the episode unresolved. It cannot certify fulfillment, cancel a charge, establish a refund or make a refusal correct.

| Input | Revision | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Frozen v70 | `beef88b809f98a2b539b09f19588ffbed0500750` | 899,829 | `ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc` |
| [v71 decision](../v71-plan/out/verified.json) | `dcdc9538c5f7fd524072d218da4b26df830e8353` | 286 files | All 16 arms reconstructed |
| Working source | `8026823842b2c277b4b0a1b74a1ff14dccedd88c` | 899,883 | `060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12` |
| Distribution | Separate path, equal bytes | 899,883 | `060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12` |

## Change and boundaries

- [A and B](../../agent_v71.py#L14192) save 559 bytes. The two best-effort loops share price, stock, owner, exclusion, cap and rank checks. Four callers share the operations after a purchase reply. Each caller still handles its own empty reply, final message and next action. Receipt counting precedes refusal and observation. No new class method or altered routing. [Selection and accounting probes](../v71-plan/helpers.md) include order-sensitive reads and intermediate state.
- [E](../../agent_v71.py#L2006) costs 613 bytes. Preserve the [original payment step](../../agent_v71.py#L2159). Advance a separate end point only after an exact [cart response](../../agent_v71.py#L2016) on a contiguous step. Match request, cart, currency and total, require a true success and integer unit quantity, and check both clocks. A repeated order in the interval sets the existing exit hold at dispatch. A distinct authorized exit can still be sent before another order is proposed. Different carts, opaque terms, the other buyer permissions and normal receipt readers retain their earlier branches.
- Seven of 1,241 class methods changed. Two module helpers were added. There are 116 usable bytes under the exclusive cap. The [first shared gate](out/gate.json) covered 515 peers. Both [source](out/origin-source.json) and [distribution](out/origin-distribution.json) inventories covered 205 paths and 191 distinct peer hashes with no unexplained unique match. The [final gate](../../dist/gate-v71.json) uses a separate build pass. Local comparison does not imply remote acceptance.

## Repeated measurements

[Physical comparisons](out/paired.json) read each real file separately and match the pinned decision, including the 90 repetitions per arm. [Additional replay](out/more-source.json) also matched on [distribution](out/more-distribution.json). Counts below describe overlapping probes. Do not add them into a race score.

| Per physical input | Result |
| --- | --- |
| 191 jobs, 18,328 counted observations | 146 direct and 34 reconstructed historical digests retained. All 45 controls checked, including repeated groups, offers, and timing. |
| 578 direct, 703 integrated, 68 historical panels | Retained outcomes. The integrated set includes 540 distinct single traces and 163 grouped projections. The singles still have 331 correct orders, 88 correct declines, 115 missed orders and six unfinished. These are imposed histories. |
| 1,692 earlier and 1,185 supplemental records | Exact matches including obligations, search, pricing, decisions and customer replies. 633 line references in 13 traces moved. Every moved call still names the same source statement. |
| 2,232 financial records across 16 panels | Identical to v70, including 104 ledger cases, 112 funds cases, 216 warnings and four policies of 48 ordinal cases. The 6,912 grammar cases retain their facts. |
| 31 teapot scenarios | Fulfilled 10 → 10, unsupported requests 7 → 5, wrong-step requests 10 → 3. Simulated model calls stay at 386. |
| 36 lantern scenarios | Fulfilled 9 → 9, unsupported requests 17 → 14, store requests 172 → 169. Terminal flags decrease from 30 to 27. |
| 17 follow-ups and six correction cases | One repeated purchase withheld. All 14 lawful departures preserved. Five corrective paths fulfill. An uncertain reversal still permits an unsupported request. |
| Timing | Both alternating 12-sample runs stayed under the 20 ms median increase threshold. Largest measured increase was 2.07 ms or less. See [loaded run](out/clock-busy.json) and [repeat](out/clock-repeat.json). |

Some parallel test workers stopped before completing the first run. Finished results were retained and missing jobs or whole affected panels were rerun. The physical replay used the fixture's dedicated scratch tree. The verifier checks the complete expected file inventory, two physical identities and prior digests. The second builder uses its own freshly computed comparison data.

## Fresh challenges after fixing the hash

- [Payment](pay.md) · [raw transitions](out/pay-fresh.json). In 61 cases and seven interleaved repetitions the working copy and distribution agree. V70 → v71 preserves 23 supported completions, 737 simulated model calls and two unmatched exits. Unsupported requests fall 30 → 29 and wrong ordinals 2 → 1. **Two sensitivity completions are lost**. One merchant silently voids a payment on rewrite. Its visible history equals a still-charged merchant's. A second allows a failed exit to consume no step, outside the local registry contract. A disclosed void and ordinary authorized follow-ups still work. With a five-field opening and explicit replay flags throughout, another paid request can still pass. No double debit was simulated.
- [Changing buyer conditions](choice.md) · [records](out/choice-fresh.json). Both prior helper panels and 80 new labeled histories agree across v70 and both physical inputs. Only 39 proposed requests fit the size label, 27 are wrong, two lack evidence and 12 are absent. An attempted repair loses seven fitting requests. Labels measure one attribute and do not certify a purchase.
- [Canceled edits](cancel.md) · [records](out/cancel-fresh.json). Two previously corrected carts are still refused in both observation modes. The bounded experiment recovers both, preserves 40 adverse controls and permits five of 33 new cases. Its 900,900 bytes exceed the limit. Five other wrong carts remain wrong. No change to the recovery logic was installed.

No inference provider, submission or live shop was used. Keep the candidate local pending protocol, buyer authority and fulfillment work.
