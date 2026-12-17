# v31 receipt checks for amount conditions and product choices

December 17, 2026 · [Protocol](amount-protocol-Codex.md) · [Local store and assertions](amount-Codex.py) · [Cases and traces](amount-Codex.json)

**The installed development pair matched the approved DPT source.** Frozen v30 has 896,335 bytes and SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. The working file and distribution both have 897,625 bytes and SHA-256 `95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30`. The tests loaded the distribution directly. They exercise the real order and finish paths with a scripted shopper, an in-memory store and no model or external requests.

## Results

The new store sells maple and pine bookcases. It charges 1,283 cents for maple plus a fee of 16, 17 or 18 cents. The 1,300-cent boundary therefore separates “less than” from “up to”. The store can change its fee after a write. Each of 52 shopper scripts runs through explicit checkout and automatic completion. The initial 88 paths improved from 40 to 76 correct. Sixteen additional controls verified that existing refusals survived, including limits with a recognized material choice.

| Source | Correct / 104 | Authorized orders completed / 40 | Prohibited purchases / 64 | Lost v30 successes |
|---|---:|---:|---:|---:|
| v30 | 56 | 40 | 48 | 0 |
| v31 distribution | 92 | 40 | 12 | 0 |
| Treat every limit as inclusive | 84 | 40 | 20 | 0 |
| Keep every established condition | 96 | 36 | 4 | 4 |

In all 36 improvements the current order ended in a decline before any checkout. The correct cart remained intact. Twenty-eight gains concern amounts and eight concern a payment hold through a selection. The distribution preserved every prior successful receipt and refusal. Every arm used 514 shop actions and 294 contacts in aggregate, at most six actions and four contacts per path. Every path issued exactly one correct cart write, with zero inference attempts or cost. Charged totals across the synthetic paths fell from 114,424 to 67,604 cents. These figures are local test outcomes and have no monetary or race-score interpretation.

The inclusive mutant failed eight additional strict equality paths. The persistent-condition mutant had a higher total but blocked four valid purchases after an explicit waiver. Both controls disqualify superficially simpler changes.

## First cause and remaining failures

The [amount reader](../../agent.py#L2587) and [reply gate](../../agent.py#L8634) affect different parts of a conditional payment. In the changed-fee paths the first quote of 1,297 cents could rise to 1,300 or 1,301. A 1,308-cent quote could fall to 1,299. At checkout the agent saw the correct amount on all paths. The [terminal comparison](../../agent.py#L13802) enforced the right boundary whenever the condition survived.

Twelve v31 paths still paid 1,301 cents, four in each category below. Each category crosses two terminal routes with strict and inclusive language.

- **Earlier selection.** After “I prefer maple.” and an unchanged instruction, a new amount did not enter the payment state. The earlier product answer prevents the all-unchanged history test from passing.
- **Later selection.** After a valid term was parsed, “Maple, please.” cleared it. The [selection branch](../../agent.py#L8010) retains the choice, while the separate numeric term is lost. In the otherwise related “I prefer maple.” case the existing spending reader recognizes the preference and retains the term.
- **Unrelated answer.** “The smooth surface.” to a question about orientation cleared the term. The response has no authority to waive the condition.

An independent state intervention after the last quote restored exactly one missing field on each of 48 baseline and 12 installed violations. The original amount or payment hold changed the last action to a decline without altering preceding calls. On all 36 naturally repaired v31 paths the public outcomes matched the restored v30 controls. The intervention uses test-only expected values. It cannot provide an implementation rule for deciding whether a novel message is a waiver.

These results meet the stated preservation checks on this panel. The remaining unsafe receipts still block release. Recheck the property and amount changes independently if a valid waiver, recognized choice or late approval changes.

## Reproduction

Run from the `private/oro` Git root on the v31 development checkout with assertions enabled. The JSON maps case names to records under `legend`. Each state gives the payment mandate, conditional term and step count. The term stores cents and a strictness flag. `restored` contains the separate one-field interventions.

```bash
set -euo pipefail
B=forks/fork_2/analysis/v31-build
python3 -IB "$B/amount-Codex.py" | cmp - "$B/amount-Codex.json"
```
