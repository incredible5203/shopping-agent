# Why v10 loses working checkouts

December 16, 2026 · [Build record](../../build-log-agent-v10.md) · [Repair design and preservation checks](solution.md) · [Paired results](retention.json)

**Keep v10 isolated.** The receipt change accounts for 24 of the 25 lost correct outcomes on the search script. The other loss starts in terminal dispatch. Rolling back receipt handling would also reintroduce 15 wrong purchases and six process misses in that comparison. These measures can overlap. Keep [v8 recovery](../../candidates/v8-recovery/record.json) as the designated candidate with its existing holds. This review changes no agent, submission or spending decision.

## What changed first

The independent operator compared recorded v10 build stages against the same v9 checkout. Each script covers 360 pairs and 720 worlds per version. The [stage report](interfaces/interfaces.json) covers the separate branches. The [prefix report](interfaces/prefixes.json) isolates the actual order of edits on the combined path. [Verification](compare.py) checks the original endpoints, adapter hashes, stage hashes, paired totals and transition sums against the [previous report](../v10-build/interfaces/interfaces.json) and [original build log](../v10-build/out/build.txt). Only aggregate counts and paired transitions were used for D43.

| Script and version | Correct | Correct orders within correct | Wrong orders | Wrong declines | Stops | Process misses |
|---|---:|---:|---:|---:|---:|---:|
| No action, v9 | 299 | 0 | 0 | 370 | 51 | 0 |
| No action, v10 | 298 | 0 | 0 | 367 | 55 | 0 |
| Read-only search, v9 | 438 | 139 | 61 | 173 | 48 | 31 |
| Read-only search, v10 | 413 | 115 | 46 | 210 | 51 | 25 |

| First change on the build path | No action | Read-only search |
|---|---|---|
| v9 to N2, space recovery | No verdict changes | No verdict changes |
| N2 to A, terminal handling | One correct decline and three wrong declines became stops | One correct decline and one wrong decline became stops |
| A to limits | No verdict changes | No verdict changes |
| limits to receipt | No verdict changes | 23 correct orders became wrong declines, one correct order stopped, 15 wrong orders became wrong declines |
| receipt to AB, consent | No verdict changes | No verdict changes |
| AB through recovery and final checkout | No further verdict changes | No further verdict changes |

The two intermediate prefixes are **A plus limits** (`73d7ff64…`) and **A plus limits and receipt** (`181e78cb…`). Both reproduce recorded bytes and [passed the source checks](interfaces/boundaries.txt). The separate B1 and B2 branches start at N2 without A. B1 to B2 shows the same 39 search verdict changes, and B2 to AB shows the terminal losses again. The split between receipt and consent comes from the two additional prefixes. In search, 38 new wrong declines less one becoming a stop leaves a net increase of 37. The reduction in wrong orders produced zero new correct decisions.

**Attribution limit.** This establishes the responsible edit on the recorded build path, including interactions with its predecessors. The [receipt patch](../v10-build/receipt.py) changes several functions, including preflight and price selection. The protected aggregates cannot identify a private input, field, branch or specific line behind an individual loss. The source explanations below are demonstrated separately on public contracts. Zero aggregate changes at a boundary do not prove that boundary is safe.

## Why old behavior broke

### 1. A receipt can become mandatory before the store has supplied evidence of a charge

In v9, `fresh_evidence` skipped the first bill before a refusal. V10 checks the first order too. That is needed for real fees. The failure starts where a field name or a second table can trigger a billing requirement without establishing what it describes. At checkout lines 9338–9376, `read_bill` writes an incomplete invoice before finishing validation. Early returns leave that invoice visible. At 9585 the resulting missing receipt blocks the order. The fallback can turn the block into a decline even when the cart is valid.

The opposite error shares the same cause. The top-level trigger can return at 9353 before the nested billing reader at 9387. A real charge can then be invisible. At 9433–9475 the calculation also accepts a numeric rate as money. A five percent discount on $12 becomes $5 off. A purchase at an $11 limit is sent even though $11.40 is due. A genuine $5 discount must still permit purchase at $7.

[Thirteen public contracts](amount/README.md) cross two budgets with four routes. The routes cover flat and array writes with native finish, a flat write plus a read, and a flat write with an explicit order proposal. The [public prefix comparison](comparison.json) locates 56 action changes at the receipt edit and four further changes between AB and final checkout. The latter four recover correct declines on a count field. These counts come from a different population than D43.

| Expected effect on the public store | V9 passes | V10 passes | Kept | Lost | Gained | Both fail |
|---|---:|---:|---:|---:|---:|---:|
| Buy at the exact cap, 52 routes | 44 | 20 | 12 | 32 | 8 | 0 |
| Decline below payable, 52 routes | 40 | 44 | 36 | 4 | 8 | 4 |
| Withhold on a conflicting, stale, inconsistent or pending quote, 4 controls | 0 | 4 | 0 | 0 | 4 | 0 |

All four new overages involve the percentage contract. All four inherited overages involve nested charges without a repeated line price. An at-cap purchase can pass even when the computed payable is wrong. A future check must compare the payable as well as the sent action.

### 2. Scope and units disappear before the budget check

[Forty-two paired requests](limits.json) use a 10-cent bowl and an 11-cent cup. Each case takes three routes through `act`, `run_calls` and `finish`. All three show the same changes. V9 orders on 24 of 24 valid requests and withholds on 9 of 18 invalid requests. V10 orders on 18 of 24 and withholds on 16 of 18. The six losses and seven new protections first appear in the independent B1 limits branch. Two unsafe orders persist. A withholding here means the order was never sent. The final decline or other ending needs a separate check.

- At lines 4171–4201, the owner inferred from a longer segment can tie on both items. A 21-cent limit “combined” is recognized as global. The same limit “for both together” becomes owner −1. At 9488–9516 an unresolved owner vetoes the whole basket even with the correct scalar budget. A global per-unit cap of 11 cents can fail the same way.
- The parser takes the first matching amount in a part and applies scope words across it. A 30-cent total with the cup strictly under 11 cents lets the 11-cent cup through. Splitting the requirements into two sentences restores the veto. An inclusive 11-cent limit should still allow the cup.
- Conversion handles a dollar cap with cent prices. With dollar prices, no prepared scalar cap and a 20-cent instruction, the test compares 0.21 to 20. Both agents order. A cap of 21 cents legitimately permits that purchase.

The [script](limits.py) supplies the catalog, held lines and plan explicitly. These are downstream decision tests. They cannot establish how often planning produces these states.

### 3. Meaning is inferred separately by dispatch, recovery and consent

[Intent and terminal tests](intent/README.md) demonstrate why equal totals can hide damage. Both versions pass **23 of 39**. Fourteen pass both, nine lose an earlier success, nine gain a success and seven fail both. [The ledger](retention.json) names each case. The controls evaluate the intended effect and selected required arguments or call sequences, including legitimate stops.

- A description on a mandatory reason can suppress a valid decline. A partly supplied merchant reference can disappear while constructing missing fields. Broad role fallback would also allow an opaque terminal tool or a search tool that actually orders.
- A proposed decline plus an approval duty or conditional decline phrase can end a valid basket before approval. An explicit cancellation can still permit a purchase through native finish, direct act or a proposed buy. The effect depends on which path runs first.
- A matching “42 cents” approval can invalidate the proof. A yes to a property question or a message quoting USD 0.41 for a 42-cent proposal can authorize it instead. The internal basket signature alone does not establish what the shopper approved.
- A final step with a mandatory notification outstanding is a **protective stop**. Removing that guard would reintroduce an unannounced ending. Reserve the notification earlier.

### 4. Why earlier checks let these coexist

The [v10 build](../../build-log-agent-v10.md) already failed its selection criteria. Historical replay retained 441 ordinary and 40 earlier checkout successes. It did not cover all store contracts. In the 280 public cases, buy versus withhold agreed on every route, yet 18 exact wire outcomes differed. A stop, a required decline and a successful recovery can all avoid a purchase. Two older 202-case routes each reproduce 38 lost purchases and 13 missing endings along with the successes. Reproducing those endings does not repair them. The [D20 audit](../v10-build/audit.md) could compare only 60 of 87 accepted orders and had no real approval exposure. An isolated unresolved-price veto would have blocked seven successes and five failures.

The [D30 follow-up](../v10-build/d30/followup.md) shows the same problem during development. Excluding count words fixed one mistaken total. A mass field could still be read as money, while a container that held real cart rows could disappear. The later checkout fixed those controls. The new date, tax and discount counterexamples show why success on a list of names cannot establish the meaning of an unfamiliar field.

The recurring development error is to expand the coverage of a shared veto using a local cue, then verify the target symptom without separately proving what must remain possible. A required extra field, a failed parse, a duty and a confirmed refusal represent different states. One generic block or fallback loses that distinction. The [repair design](solution.md) makes these decisions independently observable.

## Controlled intervention

[The experiment](projection.py) changes only the in-memory input to `read_bill` on a synthetic USD store. All other readers and the outbound requests see the original data. The reference interpretation has an explicit, store-specific field contract. It receives no budget, expected answer or case identifier. It separates documented display data, flattens binding charges, checks conflicting duplicates, converts percentages with a known base and uses the existing hold on unsupported arithmetic. The deliberately destructive control retains only lines, dropping fees, discounts, currency and freshness evidence.

Five charge schedules cross two response layouts, four display variants, two caps and four routes. The lower cap is one cent below the payable. [Wire records](projection.json) are checked individually.

| Reader input | Valid buys / 160 | Correct over-cap declines / 160 | Over-cap orders | Unresolved cases withheld / 29 |
|---|---:|---:|---:|---:|
| Original v10 | 32 | 152 | 8 | 29 |
| Keep lines alone | 96 | 96 | 64 | 0 |
| Interpret by the declared mock contract | 160 | 160 | 0 | 29 |

- The main matrix adds a grand total along with nesting and repeats every unit price. [A second experiment](nesting.json) holds the $3 fee and $15 total fixed and independently toggles nesting and repeated price. Of 32 trials, raw v10 fails only the four nested, unpriced, $14.99-cap routes. The reference passes all 32.
- Three partial writes cannot meet the first fixture's confirmed-cart precondition. [A separate test](amount/partial.json) leaves the cart pending. Every policy withholds on all three routes and buys on all three complete counterparts. This is existing protection from cart confirmation. The 29 other guards evaluate withholding only.
- These are repeated routes under a known schema. They establish that both sides can be preserved on these contracts. They do not establish automatic recognition on a new store, general checkout correctness, improvement on D43, or a race score. No diagnostic adapter belongs in a submission.

## Reproduce

Run from `private/oro` with assertions enabled. [retention.py](retention.py) checks the saved observations, including paired case identities and all intervention wires. Its success means that the evidence agrees, including the regressions.

```bash
D=forks/fork_3/analysis/v10-review
python3 -I -B "$D/retention.py"
```

For offline replay use the original local v9 and v10 builds and public fixtures. The first three scripts refresh their own JSON files deterministically. Use a fresh sibling of `f3v10` for the two historical prefix builds. The comparison reads the permitted reports already in this directory.

```bash
set -eu
D=forks/fork_3/analysis/v10-review
W=../../local-runs/anthony-2026-12-16
T=$(mktemp -d "$W/review.XXXXXXXX")
python3 -I -B "$D/amount/probe.py"
python3 -I -B "$D/amount/partial.py"
python3 -I -B "$D/intent/probes.py"
python3 -I -B "$D/boundaries.py" "$T" "$W/f3v10/variants/A/agent.py"
python3 -I -B "$D/compare.py" "$T" "$T/comparison.json"
python3 -I -B "$D/limits.py" "$W/f3v10" "$T/limits.json"
python3 -I -B "$D/projection.py" "$T/projection.json"
python3 -I -B "$D/nesting.py" "$T/nesting.json"
for f in comparison limits projection nesting
do
  cmp "$D/$f.json" "$T/$f.json"
done
python3 -I -B "$D/retention.py"
```
