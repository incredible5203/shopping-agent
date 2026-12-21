# Repeated attempts to call an unresolved checkout in v51

**Defer the retry change.** The most restrictive tested stop reduces 1,672 proposals to 840, yet loses 16 separate lookups that reveal a new shelf. Retaining those lookups while lowering the simulated spend did not lower proposal counts. Keep the existing protection against sending the ambiguous operation. None of these temporary policies should ship with the next update.

[Summary and SHA-256 values](retry_summary.json) · [Packed observations](retry_evidence.json.xz) · [Verifier](retry_check.py) · [Frozen program](../../agent_v51.py) · [Earlier dispatch evidence](../v51-plan/dispatch.csv)

## Locate the loop

1. A supplied operation can order the cart or leave without payment. When the scripted reader drops both roles, [split_ends](../../agent_v51.py#L2871) marks the name in `unassigned_end`. The role assignment is made during request processing. Repeating the same action cannot assign the missing roles.
2. [listed](../../agent_v51.py#L15529) normally includes this name. [context](../../agent_v51.py#L15569) can pass the full list even though [offered](../../agent_v51.py#L15562) applies restrictions later. The structured proposal reaches [call_reply](../../agent_v51.py#L15625) through [answer_turn](../../agent_v51.py#L16423) and [run_calls](../../agent_v51.py#L15609). With no recognized terminal role the model can propose it as an ordinary tool.
3. [Runtime.act](../../agent_v51.py#L2199) sets `dispatch_hold` and returns before a store send. [carry_out](../../agent_v51.py#L16082) reports that no step was consumed. [turns](../../agent_v51.py#L16359) resets the idle counter on any tool proposal. The next request can therefore spend model budget on the same operation at the same store step. Store calls, model calls, failed proposals and paid actions are different quantities.
4. A shortened loop can transfer control to [end_episode](../../agent_v51.py#L16307), [finish](../../agent_v51.py#L14679) or, on an exception, [bare_finish](../../agent_v51.py#L14661). A final hit can conceal a changed interaction history. Inspect the sent actions and messages separately from the grade. A stop that looks harmless on an unfinishable contract can discard useful evidence.

## Controlled alternatives

All alternatives start from the same 898,792-byte MEF source, SHA-256 `1b421fc45aa15f6e573baecb15a74a84614dc8f204d5203ad82919f9bda417b3`. Each compiles below 900,000 bytes including the additional 89-byte instrumentation allowance. [The generator](retry52.py) changes only the denied-operation observation and subsequent model turns. No candidate opens a checkout route.

- **B** is the unchanged control. **H** hides the denied name from the next model request when another tool remains. It does not change the dispatcher. The scripted reader can still propose the hidden name. This is a test of a reader ignoring the list, with no estimate of how often a live model will do so.
- **R** ends the current work loop after three consecutive sole proposals rejected by the alias check. The comparison includes name, serialized arguments, store step, requirement version, message count and latest cart edit. The driver turn numbers must be adjacent. A read, different action or change in that state interrupts the count.
- **G** adds restrictions to R. Both ending aliases must be absent. There must be a recent cart observation, no recorded cart uncertainty, no free contact, no active procedure, no page gap, every visible listing opened and no other unidentified tool. A recent observation is not a verified payable. Full detail on the visible rows says nothing about an unseen search term.
- **C** keeps the loop open. For consecutive identical single-call denials it compares model content, function and matched tool reply ID, drops the older redundant pair and requests an updated status. Shorter histories can leave room for more repeats. **HR**, **HG** and **HC** combine H with each separate alternative.

| Arm | Denied proposals in 64 visits | Model calls | Simulated expense | Delayed lookups found / 84 | Additional requested lookups / 16 | Changed histories / 88 |
|---|---:|---:|---:|---:|---:|---:|
| B | 1,672 | 2,400 | 2.557380 | 84 | 16 | 0 |
| H | 1,680 | 2,408 | 2.549890 | 84 | 16 | 0 |
| R | 320 | 1,048 | 0.864630 | 36 | 0 | 26 |
| HR | 320 | 1,048 | 0.861450 | 36 | 0 | 26 |
| G | 840 | 1,568 | 1.519640 | 68 | 16 | 0 |
| HG | 848 | 1,576 | 1.522350 | 68 | 16 | 0 |
| C | 2,312 | 3,040 | 2.521880 | 84 | 16 | 0 |
| HC | 2,312 | 3,040 | 2.494240 | 84 | 16 | 0 |

## What ruled out each family

**The original omissions.** [The replay](retry_omissions.csv) crosses the 64 forced v51 omissions with all eight programs. It also contains 128 existing shared and separate interface controls for each of B and G. The initial schedules vary four products, two price ranks, a missing or conflicting answer interpretation and short and long visits. Each omitted-role program sends zero calls to the blocked operation, retains all store action digests, uses 600 store steps and 104 messages, charges no purchase and leaves all 64 visits open. G reduces retries on 40, leaving 24 unchanged. Its peak expense is 0.039690 against B's 0.040500. The proposal count is checked independently at the driver's answer and the dispatcher. No grade increases. H and C alone or together fail the requirement that both proposal count and expense must fall.

**A real alternative ending.** [The delayed program](retry_late.py) adds a declared but inactive extra checkout name to eleven underlying task designs under an executable shared or separate interface. The live scripted driver then proposes the blocked name in place of its first 0, 2, 3 or 6 terminal proposals. After each intervention the next response is generated from the current input. The [88 paired outcomes](retry_late.csv) retain 64 hits in every arm. R and HR alter 26 action digests. Eighteen retained successes have no ordinary terminal proposal released by the delayed reader, so independent finalization matters. Four histories use one fewer message, covering both current and stale approval under both interfaces. A stable total number of hits does not prove that the original interaction was preserved.

**A new search after apparent completion.** [Independent lookups](retry_reads.py) add a product on a second shelf that the initial search cannot see. Four cases issue the new search after 2, 3, 4, 5, 6, 9 or 14 checkout proposals. The optional lookup has no extra request. The other schedules place the same explicit lookup instruction at the beginning or end of the request. The store must actually return the new ID. [All 84 results per arm](retry_reads.csv) separate the proposed and observed lookup. With the explicit clause these fixtures spend one contact, leaving another available. G stays inactive there. The optional group spends both contacts. G and HG each then lose all four later lookups at delays 5, 6, 9 and 14, exactly 16 of 28. R and HR lose those 16 at each of the three placements. The [16 additional requests](retry_extra.csv) explicitly ask for a lookup or a price check. R and HR lose every one. These are measurements of obtained information, independent of merchandise credit. Raising the threshold to fit the observed delays would leave the uncontrolled boundary one turn later.

**Faults and transfer controls.** All eight arms reproduce 72 emergency results, 12 first-send or last-send faults and two fee controls. Across 100 alias probes per arm the same 12 ordinary sends remain. The three-dollar cursor charge requires the explicit grant. [Control collector](retry_controls.py). The B and G [transfer checks](retry_transfer.py) also match all 774 approved rows exactly and each compares 12 isolated visits with 48 reversed, repeated or mixed visits. Those tests pass despite the late-read loss. The archived records identify simulated costs in millionths and include the actual pre-dispatch state timeline for omissions. No live model or wallet was used.

## Next experiment and rollback

Keep the checkout barrier at the dispatcher. Test whether a model can distinguish an unavailable name from a verified checkout before proposing it. Compare a precise one-time reason plus the permitted alternatives, hiding the name alone, and both. Use newly generated decisions from the first changed request. Include an uncooperative reader, a delayed cooperative reader, a still-useful search after all visible details, late notices and a fresh approval. Repeated absence of progress cannot establish that the current shelf represents the whole store. A future stop needs a contract-based proof that no lawful distinct task remains. Preserve all late reads, existing purchases and refusals, message duties and receipt checks. Require zero blocked sends, fewer than 1,672 proposals and total estimated expense below 2.557380 on these 64 visits without a new contact or fee. Reject the retry intervention alone if any protected outcome changes. Never reverse the v51 alias protection as part of this rollback.

## Reproduction

Use Python 3.12 from `private/oro` at the planning revision. The first command checks the numbered v51 program and packed data. To independently regenerate all evidence, use a scratch checkout for the remaining commands. The record step writes only the retry evidence in that checkout.

```sh
set -e
P=forks/fork_5/analysis/v52-plan
python3 -IB "$P/retry_check.py"
W="$(mktemp -d)"
LAB="$W/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$LAB"
python3 -IB "$P/retry52.py" "$LAB" "$W/v1" B+ H R HR G+ HG C HC
python3 -IB "$P/retry_late.py" "$LAB" "$W/late"
python3 -IB "$P/retry_reads.py" "$LAB" "$W/reads2"
python3 -IB "$P/retry_reads.py" "$LAB" "$W/supp" --supplement
python3 -IB "$P/retry_controls.py" "$LAB" "$W/guard"
python3 -IB "$P/retry_transfer.py" "$LAB" "$W/verified"
python3 -IB "$P/retry_check.py" --record "$W"
python3 -IB "$P/retry_check.py"
```
