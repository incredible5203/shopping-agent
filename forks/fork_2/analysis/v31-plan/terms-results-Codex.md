# v31 payment amount review

**Decision.** Advance R and L together to the joint checks. They close two distinct routes to an unauthorized charge after unchanged instructions. They leave five other classes of payment risk open. Neither change authorizes release or submission. [Protocol](terms-protocol-Codex.md) · [Disposable source](terms-Codex.py) · [Cart evidence](terms-check-Codex.json) · [Whole-agent evidence](terms-loops-Codex.json)

The frozen, working and distribution files matched at 896,335 bytes and SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. Applying RL to the freeze in memory produced 896,614 bytes (+279), SHA-256 `921b80c0e9791f2142bf8b4cf3fcd6cf83fa339d27169b1515eeb05d456eec65`. The stand-alone byte counts exclude the other v31 trials.

## Why v30 loses the limit

1. [Intake](../../agent_v30.py#L2486) can set an inclusive limit on a simple order. A [delivered reply](../../agent_v30.py#L8623) can set a strict or inclusive limit when the question, envelope, words, units and operation state qualify. `pay_term` stores US cents and a strictness flag separately from the ordinary spending ledger and the permission to pay.
2. **R repairs deletion.** Under a strict limit of 1,100 cents, an answer such as “My instructions remain unchanged.” reaches [record_spending](../../agent_v30.py#L2584) first. Its short list of replies that preserve a price term excludes these words. The reader deletes the amount. The later [continuity rule](../../agent_v30.py#L8635) concerns only the mandate and cannot restore it. R shares that existing full-message matcher with the reader only for `shopper reply`. The [store note](../../agent_v30.py#L4468) and [checkout refusal](../../agent_v30.py#L14154) channels retain their old behavior. Explicit waivers still clear the term.
3. **L repairs omission.** Reverse the messages. “Keep my instructions unchanged.” preserves a hold and enters [shopper_words](../../agent_v30.py#L8690). A valid conditional approval now fails [the first-reply check](../../agent_v30.py#L8627). The later fallback releases the hold without recording an amount. L admits this parse when the current state is `hold` and **every** earlier recorded shopper string is an existing exact continuity phrase. This check is on the recorded strings, including any failed exchange that reached the history. The current grant must still pass delivery and the existing narrow question, envelope, unit and full-text rules. No change to the permission transitions.
4. [Direct purchase](../../agent_v30.py#L2323) and [automatic completion](../../agent_v30.py#L13975) converge on [purchase_hold](../../agent_v30.py#L13786). The ordinary ledger runs first. With a term present, the converted current payable amount is compared to it before the [remaining mandate](../../agent_v30.py#L13813). At 1,100 cents, “under 1100” must veto and “at most 1100” must allow when all other checks pass. Both errors occur before the comparison. Changing the comparison or the receipt would leave the missing state uncorrected.

## What changed in controlled stores

The [runner](terms-check-Codex.py) retains the original 23 inputs × two completion routes and independently crosses 72 scripts with one or two products and both routes. The two thresholds in the fresh scripts are 1,100 and 2,001 cents, crossed with both baskets. Counts are paths through scripted stores. They do not estimate a live success rate.

| Source | Original /46 | Fresh /288 | Correct unit states /12 | Bytes from v30 |
|---|---:|---:|---:|---:|
| v30 | 28 | 182 | 4 | 0 |
| R | 36 | 232 | 8 | +171 |
| L | 36 | 210 | 8 | +183 |
| RL | 44 | 268 | 12 | +279 |

The frozen baseline reproduced all 46 earlier outcome references. RL gained 16 and 86 paths respectively. Eight fresh gains require both changes when a condition falls between unchanged replies. Application order produced identical source. The prices and fees came from actual local carts, including price changes followed by a cart read. Every observed fresh quote, edit count, logged mandate, ledger and approval-step count was preserved. No new charge, added contact, extra step or model attempt, or altered previously correct public outcome appeared in either panel for R, L or RL.

The separate unit checks inject eight payable amounts per state into the guard without dispatching checkout. With a recognized strict US term, 1,099 US cents and USD 10.99 pass, equality, missing prices and incompatible units fail. A EUR ledger independently rejects the US quote. A bare “cents” outside a recognized US context has no parser expectation beyond **no US term**. A null eligibility field means the harness makes no authorization claim for that state.

Three deliberately faulty variants illustrate why aggregate pass counts are insufficient.

- Retaining every amount lost 2 original and 28 fresh successes, including explicit waivers.
- Dropping strictness introduced 4 new charges in each panel and failed both strict-equality whole-agent grants.
- Treating unqualified cents as US cents matched RL in both cart panels but failed 4 of the 12 unit states.

## Work after a correct veto

The [whole-agent runner](terms-loops-Codex.py) uses the real local dispatch loop with controlled model choices and store replies. Its late-grant panel schedules a second shopper exchange through `Loom.send` immediately after a blocked purchase or one refusal later. Counts measure the resulting work, including recovery. They do not predict whether a live model will request another exchange.

| Scripted panel | Correct outcomes | Store actions | Simulated model requests | Simulated cents paid |
|---|---:|---:|---:|---:|
| Recovery, v30 | 9/15 | 121 | 202 | 14,400 |
| Recovery, RL | 15/15 | 167 | 254 | 12,300 |
| Later grants, v30 | 10/14 | 133 | 189 | 11,000 |
| Later grants, RL | 14/14 | 143 | 211 | 6,600 |

Only the repaired cases required more work. In recovery, six 1,100-cent violations became one clean decline and five 900-cent replacements with exact receipts. All six action, model, search and receipt traces matched the existing v30 control “Keep my checkout condition.”, even when the replacement appeared late. The four later over-limit purchases became declines. Restoring only the intended numeric state in v30 after those four shopper replies reproduced **all 14** RL grant traces. No previously successful trace changed. The simulated increase at the fixture rate of $0.0004 per model request was $0.0208 for recovery and $0.0088 for late grants. No funds were spent.

For these scripts require no new work on preserved successes, the same corrected traces as the two controls, at most 15 store actions and 22 simulated requests per recovery, and 12 and 19 respectively per grant. These are regression ceilings for the scripted continuations. A shortcut that terminates every expensive cart would lose five valid replacements.

## Combined check

The [independent comparison](terms-joint-Codex.py) reproduced the 897,625-byte denial, property and amount trial from the three transformations and checked it byte for byte against the supplied scratch file. Its SHA-256 was `95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30`. The [comparison report](terms-joint-Codex.json) found zero differences from RL in all 46 earlier and 288 fresh paths, 12 unit states, 3 channels and 29 whole-agent traces. This checks interference on the amount fixtures. Real property offers require the separate property interaction tests.

## Exclusions and rollback

Both original misses follow an earlier property answer. The 20 fresh misses are four paths each for a positive `delivered=True` envelope outside the current amount gate, an earlier property answer, a conditional answer to an unrelated color question, a later tighter numeric revision and an unrelated store note. In each, a prohibited payment remains possible. An explicit label-text question is a separate literal control. Expanding recognition without distinguishing a label, a waiver, an actual instruction and a product preference would create fresh ambiguity. Keep these cases as separate requirements for future testing, including cases with explicit release. Do not count property recognition alone as a fix for amount continuity.

Roll back R to the original message-clearing predicate if a revision, waiver or channel changes incorrectly. Roll back L to the original first-reply gate if an unrelated history acquires a limit. Keep the shared matcher only while either consumer needs it. Rerun both panels, the whole-agent controls and the combined review after either rollback. The two fixes require each other on the eight mixed paths.

## Reproduction

Run from the `private/oro` Git root. The scripts use frozen source, local fixtures and assertions. The evidence maps per-case trace IDs to deduplicated objects under `legend`.

```sh
set -eo pipefail
Q=forks/fork_2/analysis/v31-plan
python3 -IB "$Q/terms-Codex.py"
python3 -IB "$Q/terms-check-Codex.py" | cmp - "$Q/terms-check-Codex.json"
python3 -IB "$Q/terms-loops-Codex.py" | cmp - "$Q/terms-loops-Codex.json"
python3 -IB "$Q/terms-joint-Codex.py" | cmp - "$Q/terms-joint-Codex.json"
```
