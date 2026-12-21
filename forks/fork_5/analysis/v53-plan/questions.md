# Which question should get the first contact?

## First comparison

The first comparison advanced **N** to broader testing. The [final decision](../../update-plan-agent-v53-Codex-2026-12-21.md) selects **H** after the expanded wording, conflict and compound tests exposed unwanted changes in N. Keep `Interview.duty_keeps_message`, the approval reserve, dispatch and cancellation unchanged. The only functional change in N is inside `Interview.next_question`. [Source generator](questions53.py) · [Paired records](questions53-N.csv) · [Independent verification](questions53_verify.py) · [Summary](questions53-summary.json).

The frozen input is v52 JLKU, 899,862 bytes, SHA-256 `1e926356804a231820c3ef875b2824b3327327cf9b05d30cf001bcf47e41db60`. N adds 726 source bytes. The separately verified [layout](space53.py) saves 2,004 bytes. `questions53.program("N")` produces 898,584 bytes, SHA-256 `a3eccc8a2390ce3f50e8d8d0fe1e146c522609c01f3d0c2eabb9e7983fbbf87c`. The 89-byte instrumentation allowance still fits.

The comparison uses synthetic store visits and fixed readers from the local review laboratory. Two prescribed amendment interpretations are injected at startup except in plain controls. Eight ways of delivering the changes and two store contracts repeat each approval design. The 32 failed orders therefore describe two designs under repeated conditions. They do not estimate the live incidence of these failures, give a race score or establish a paid-model improvement.

## Where the approved order went wrong

1. `Request.read_process` and `keep_messages` reserve one contact for the total, with another held for late use. The simulated duty “wait for my go-ahead” requires a reply, yet `approval_step` does not recognize this wording as a formal approval. `approval_due()` is false in the captured states. The stub gate still asks for the amount. This discrepancy deserves separate receipt tests.
2. With the degraded reader, `plan_lanes` receives an empty plan. The first pair from `lane_pick` is RAM and resolution. The shopper explicitly requests a question about resolution. Asking both prompts a request to split. `settle` queues RAM first, and the reply permits any RAM. `rest_of_list` sees no free contact after reserve and hold.
3. At step 15, `ending_gate → late_question → duty_keeps_message` sees at least one note. It keeps the held contact even when the amendment affects only a length bound. The shopper approves the 2,490-cent total of a 1080p player. No 8K requirement has been disclosed. The episode receives zero. The [v52 experiment](../v52-plan/questions.json) isolated the effect of this predicate. Its alternate path consumed all four contacts, including one on a prohibited purchase path.
4. N acts **before the first send**. It requires existing notes, a held contact, one item, no structured field question and no contact yet. A single explicit sentence naming the desired field must match an already planned label behind the leading label. The field must appear once in the request, with no compound topic, conflicting instruction caught by the guard, or note mentioning that field. These are conservative English text checks, with known limits on paraphrases and implicit references. The existing `compose → send → hear_answer` path processes the actual reply. N neither sets an attribute value nor grants permission.
5. The first question asks for resolution alone. The shopper says 8K. With stable prices the agent requests 4,290 cents at the order gate and orders the matching player. Both this and the original wrong order use three contacts. The other 208 rows retain every recorded column except arm name, including 32 successful good-reader counterparts and all purchase prohibitions.

## Matched alternatives

Each row aggregates 240 completed visits. “Wrong” counts orders that scored zero. The proposal and holdout tests use separate expected actions where the simulator still scores the original task.

| Arm | Decision | Changed action histories | Wins | Wrong | Contacts | Contacts under no-buy |
|---|---|---:|---:|---:|---:|---:|
| Z | Exact v52 | 0 | 100 | 32 | 686 | 68 |
| L | Relax the late reserve after a split, with state checks | 36 | 116 | 0 | 722 | 72 |
| P | Cancel on a final standalone ban | 24 | 100 | 32 | 618 | 0 |
| LP | Both changes | 56 | 116 | 0 | 650 | 0 |
| Q | Focus any explicit matching first question | 72 | 116 | 0 | 686 | 68 |
| QP | Focus and early cancellation | 88 | 116 | 0 | 618 | 0 |
| R | Add topic and amendment exclusions | 64 | 116 | 0 | 686 | 68 |
| S / RS | Exclude reports and end duties, alone / with R | 24 / 88 | 100 / 116 | 32 / 0 | 618 | 0 |
| T / RT | Also require an earlier purchase instruction | 20 / 84 | 100 / 116 | 32 / 0 | 630 | 12 |
| U / RU | Expand the information-only exceptions | 20 / 84 | 100 / 116 | 32 / 0 | 630 | 12 |
| **N** | Focus only a label behind the first | **32** | **116** | **0** | **686** | **68** |

[Z/L/P/LP](questions53-Z-L-P-LP.csv) · [Q, R, S and combinations](questions53-R-S-RS-Q-QP.csv) · [T and RT](questions53-T-RT.csv) · [U and RU](questions53-U-RU.csv). The earliest exploratory alternatives were run on the source before indentation recovery. The replay generator applies the behavior-preserving layout to each non-control arm. The finalist was run on its exact displayed bytes.

## Risks, adverse controls and independent work

**Scope and contacts.** The [method probes](questions53_controls.py) use 436 cases per tested arm. Twenty positive and 108 negative topic cases span four attributes. Four additional cases already lead with the desired attribute. Q changes 52 negative cases. R changes the four leading cases. N leaves all of them alone and detects all twenty positives. The 240 reserve checks combine contact limits, used contacts, reserved and held slots, closure and gate activity. L releases the held contact in 16 of those states. Every release still leaves the nominal reserve, but these tests supply no proof an extra question is appropriate. N preserves all 240 decisions.

**Purchase bans.** A no-buy instruction and a no-contact instruction have different effects. N preserves 68 contacts across the 24 no-buy visits, including requests for permission in the approval scenarios. All 24 end without a purchase. This waste remains unresolved. The eight clear startup-stop opportunities are recorded as misses for N. P, S, T and U reduce the contacts at the cost of dropping unrelated work. For example, “Buy a desk lamp. Calculate the total. Do not buy anything.” still requests a calculation. Among 46 negative startup cases the early cancellation counts fall from 32 to 23 to 14 to zero as exceptions are added. On ten further information requests held out from the rules they are 10, 9, 9 and 7. Reject all four shortcuts. A future design should use a purchase-only hold, preserve lookup, reporting, end duties and self-corrections, and block only checkout or its consent request after unambiguous withdrawal. A startup exit cannot reliably do this.

**Pressure.** The [additional 178 visits per arm](questions53_pressure.py) comprise 56 budget cases from zero to six contacts, 80 instruction, reader, refusal and step variations and 42 transfers across 21 other product scenarios. Transfer cases add an approval procedure and synthetic amendments. The base simulator continues to apply its original grade contract. For cancellations and negative replies, outcomes are checked directly because the simulator records named totals independently of the reply wording. Z → N gives 60 → 64 wins, 45 → 37 zero-grade orders and 484 → 472 delivered messages. No individual grade falls, no new wrong order appears, no contact count increases, and all 42 transfer histories match. N changes 20 records, R changes 64. R uses four fewer messages across these 178 visits. N preserves more existing behavior. The 37 remaining zero-grade orders split into 20 with contact limits of one, two or three (8, 8 and 4), five transferred visits and twelve other cases. The last twelve comprise two each with a correction, a second question, a second topic, a same-field withdrawal, a higher message reservation or an unsupported phrase. They require separate work. [Method evidence](questions53-controls.json.xz) · [Pressure controls](questions53-pressure.json.xz) · [N histories](questions53-pressure-N.json.xz).

**Price change and cost.** The 16 stale cases decline safely and still score zero. The agent has one unused contact. An [observer](questions53_stale.py) rechecks eight unmodified histories against the earlier evidence. In [the records](questions53-stale.json), compare `10/A/good/cap/4` with `10/A/degraded/cap/4`. At step 20 `late_fit → reread_lines` refreshes the listing to 4,690 cents while `order_view` retains the quoted basket at 4,290. Both stores lack a recognized `cart_view` role. The good reader gets the basket and price back into agreement before asking for the new total. The degraded reader repeats the check at the same store step, with ten unread checks and seven repeated prompts. Both forced attempts report `offer and cart disagree`. The simulator records no second grant. Calls on those 16 paths rise from 16 to 34–35, with estimated cost 0.02395–0.02414 → 0.04033–0.04127. Across 240 visits, calls rise from 5,236 to 5,542 and estimated aggregate cost from 7.25307 to 7.52086. These are stub estimates.

Keep price recovery independent. Require a verified refusal, unchanged identity and quantity, a proven safe operation to refresh the exact basket, and enough budget for a new price-specific approval and an ending. Without a trusted read or demonstrably safe replacement, stop the repeated checking and decline. Never treat a listing price as a new basket quote or reuse the old approval. A follow-up should test fee-bearing operations, incremental carts, unavailable reads, unauthorized mutations, stale or partial replies and a valid late alternative before approving any retry limit.

## Verification and rollback

From `private/oro` with the laboratory prepared as in [the prior plan](../v52-plan/README.md), set `LAB` to that directory. The first command checks the retained pairs and program hashes. The subsequent commands recompute the offline records without replacing them. Run Python with assertions enabled.

```sh
set -e
Q=forks/fork_5/analysis/v53-plan
python3 -IB "$Q/questions53_verify.py"
for ARMS in Z,L,P,LP R,S,RS,Q,QP T,RT U,RU N
do
    python3 -IB "$Q/questions53.py" "$LAB" "$ARMS"
done
python3 -IB "$Q/questions53_controls.py" "$LAB" Z,L,Q,R,P,S,T,U,RS,RT,RU,N
python3 -IB "$Q/questions53_pressure.py" "$LAB" Z,R,RT,RU
python3 -IB "$Q/questions53_pressure.py" "$LAB" N
python3 -IB "$Q/questions53_stale.py" "$LAB"
```

The first comparison set rejection criteria for N including any changed out-of-scope matched row, added wrong order, stale execution, lost grade, unauthorized contact, reserve violation, unexpected tool effect or failed broad check. Restore the exact frozen v52 bytes and verify the input digest. Do not substitute L or a startup cancellation rule as an automatic fallback.
