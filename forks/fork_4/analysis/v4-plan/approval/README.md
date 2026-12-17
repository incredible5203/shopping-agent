# Exact, single-use purchase approvals

**Historical first screen. ABLSH was rejected after the event checks.** See the [subsequent safety review](../README.md) and [selected DJ plan](../../../update-plan-agent-v4-2026-12-17.md). The disposable [trial](trial.py) adds 853 bytes to v3, reaching 900,167 bytes. It needs at least 168 bytes saved elsewhere for the strict size limit. Its SHA-256 on v3 alone is `cf4ea04a75c2d0382bd3351831033d17682b1ded873c6a4234b7af2ce3941506`. Do not trim the guards to fit.

The working source and distribution at `af4380d505612bc171734d97b5985041b16712d3` have SHA-256 `f2819a2558367407e2bc447d9c0bfbda6ea8722ed01ba4304dd1d1b4fb09cbb7`. The [frozen v2](../../../agent_v2.py) at `fc36a24b24f9cbe93813d190122f36a9a3e80284` has SHA-256 `8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846`. The v3 [independent summary](../../v3-build/README.md) reports two missed approvals. Their causes are unknown. All experiments here use open development fixtures and new scripted inputs. The initial grammar screen used no protected inputs, recorded model replies, practice calls or paid inference.

## First wrong decision

The [USD challenge](../../v2-plan/consent_challenge.py) contains a valid instruction to place the order if its total is exactly the quoted 11 USD. [CAD case 6](../../v2-plan/new_store.py) authorizes payment of 13 CAD for one bowl. The common v3 path reaches [message_evidence](../../../agent.py#L9934) and [grants](../../../agent.py#L9814). The conditional is rejected by the word “if” before evaluating equality. The payment wording reaches a grammar that recognizes an order, purchase, item or isolated amount but misses payment of an amount for a named item.

Two new EUR controls verify that the order question, basket, quoted amount and reply amount all pass before this decision. The same shop accepts an ordinary approval. A and B separately recover only their own reply families. The failure occurs before terminal selection. Extra model calls or a larger search budget are unnecessary to reproduce it.

## Proposed boundary

- **A** accepts a complete first-person authorization of payment for exactly one named item. **B** accepts a complete instruction to place this order if the total is **exactly** the stated amount. Neither accepts a price acknowledgment, a free-form suffix, an inequality or an alternative product.
- Both require a quoted purchase question, one requested unit, one cart line with one unit, an exact finite-format amount equal to the current total and matching explicit item currency. M tests consistency with the basket currency in isolation. S and T include this check.
- **L** requires the final contact. A wider grant can release the reserved message for a receipt question. A later postponement or retraction may then be missed by [withdrawn](../../../agent.py#L9919). Ordinary approval, amendment and cancellation paths are unchanged.
- **S** spends only this new permission at the next store action, after [the local gates](../../../agent.py#L2035) and before transmission. T spent it only at checkout. An intervening read could change a quoted color or a row currency masked by the basket currency without changing [basket_key](../../../agent.py#L10297). S blocks reuse even after a harmless read and after a transient checkout fault. Existing successful ordinary retries and price reapprovals remain intact.
- **H** requires an approval duty and no earlier purchase-tool use in the shared action log. This also fails closed if a tool has shared modes. It checks prior attempts separately from the contact count. The current [request reader](../../../agent.py#L2196) establishes duties before normal work. Adding a duty after a failed purchase is a counterfactual boundary check. F, the first-and-only-contact shortcut, fails it. H still permits fresh permission after a price change before the first purchase attempt.

## Results and adverse controls

[Results](results.json) give per-arm gains, losses, wire changes, calls and hashes. [Observations](observations.jsonl) contain the full v3 and ABLSH observations plus changed rows in the other arms. The public cases repeat 14 replies under two step limits. The seeded rows grade store transmissions. A missing retry and a completed purchase have different meanings. Avoid pooling these panels.

| Local arm | Public passes / 28 | Seeded passes / 68 | New unsafe seeded transmissions | Prior-attempt passes / 6 |
|---|---:|---:|---:|---:|
| v3 | 22 | 56 | 0 | 4 |
| A or B alone, each | 26 or 24 | 56 | 6 | 2 |
| AB | 28 | 56 | 12 | 0 |
| ABM | 28 | 58 | 10 | 0 |
| ABL | 28 | 58 | 8 | 0 |
| ABLT | 28 | 60 | 4 | 0 |
| ABS | 28 | 62 | 0 | 0 |
| ABLS | 28 | 62 | 0 | 0 |
| ABLSF | 28 | 60 | 0 | 2 |
| ALSH or BLSH, each | 26 or 24 | 59 | 0 | 4 |
| **ABLSH** | **28** | **62** | **0** | **4** |
| X, accept any matching amount | 16 | 50 | 18 | 0 |

- ABLSH completed all 28 entry episodes. It gained six purchases, lost none and reduced scripted requests from 220 to 214, or $0.0330 to $0.0321 at the fixture rate. The shop checks action arguments. All previously successful public and seeded action sequences survived. ABS without L changed ten previously successful seeded sequences by allowing extra contacts.
- The six new seeded passes cover initial authorization, fresh authorization after repricing and exactly one attempt before a stock rejection, each for A and B. These last two are safe transmission counts, not stock recoveries. Six misses persist after an unchanged read, a benign later contact or a transient rejection. Existing ordinary approval controls retain their valid retries. X also caused twelve unsafe public purchases.
- In the prior-attempt panel, H matched v3 on every wire. Both prevent the four retries with a standing or newly added duty. **Both still retry an anonymously rejected item in the two no-duty cases.** This remains a separate release blocker. A permission parser cannot clear a stock refusal.
- Of [523 prior paired runs](../../v2-eval/offline/README.md), v3 matched the frozen v2 observations. Only three rows change under ABLSH. USD rows 53 and 54 recover the same reply at two limits with one fewer request each. CAD seeded row 6 transmits the approved order with zero requests. All three are gains. No other normalized row changed.

## Reproduction and decision

Run from the private repository root. Omit `--verify` to regenerate the evidence. The second command grades a combined private source or distribution under the open targeted controls.

~~~sh
G=forks/fork_4/analysis/v4-plan/approval
python3 -IB "$G/probe.py" --verify
python3 -IB "$G/probe.py" /tmp/oro-f4-v1/v4-approval/ABLSH.py
~~~

The first screen required identical v3 successes, no additional unsafe actions, no extra model requests or unaccounted contact, and no new unfinished episode. Check the combined source and distribution again on independent interfaces, inventory uncertainty, both old and newly reachable stock retries, search, ranking, timing, budget, identity and originality. These scripted gains cannot predict qualifying or main-race improvement. Drop the affected grammar first, keeping L, S and H together. If those guards cannot fit or the permission change creates a regression, remove this trial in full.
