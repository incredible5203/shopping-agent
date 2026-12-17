# Released procedure failures · Hero v1

The strongest observable difference is **which product requirements the shopper actually stated in response to questions**. In the 100 failures with a passing order on the same task, 92 received fewer replies with concrete requirements than every passing order in the comparison set. For eight, counts were the same. In 200 more, the sample contained no passing order for that task. The [300-row ledger](misses.csv) records these disjoint outcomes, the pass counts and one example comparator per matched row. [Summary](summary.json) · [input digests](inputs.sha256)

## Sampling and measurements

We used the same 720 evaluations of Hero as the v0 baseline plus 12,060 other evaluations already released for races 52–55. The 12,780 distinct records cover 360 race-task pairs and 71 race-version combinations. The sample contained 24, 20, 23 and four versions respectively, including Hero. Race 55 has the thinnest coverage. A task missing a passing control in this sample may have a pass elsewhere.

The reader checks the version, release status, validator, task, episode, phase and official pass flag. All 720 Hero queries were null and all observable issue lists were empty. The query's exact terms and per-duty verdict are unavailable. A process miss can contain other faults. The analysis can isolate code paths and observed differences, but cannot recover the private reason for each grade.

- We reviewed 679 distinct shopper replies across Hero's 549 orders and the 591 distinct passing orders on tasks with a Hero procedure miss. [206 existing reply codes](../interview/reply-labels.json) were used here. The other [473 codes](additional-labels.json) cover the remaining wording. Each code maps a SHA-256 digest of the literal reply to a manually reviewed label. The original classification of 219 replies was done without outcomes. The extension used sorted unique text, after some matched examples had been inspected. This was an exploratory analysis.
- `specified` requires a concrete product attribute, value, limit or relation to a reference listing. A request to restate is `unclear`. One-question-at-a-time replies are `crowded`. Free choice and acknowledgments (`indifferent` or `other`) add no constraint. The metric counts **replies**, so repeated statements can count twice. It cannot determine the total number of hidden requirements. For the 92 differences, 84 had zero such replies in Hero and at least one in every pass. The other eight had one in Hero and two in every pass, including a different property in a reviewed control.
- Each failure is compared with **all** sampled passing orders on the same race and task. One passing order can serve both Hero evaluations. There are 821 comparisons for 100 misses on 66 tasks. Example IDs prefer identical receipts and validator, then identical receipts, then the same validator, then the second Hero run, breaking remaining ties by episode ID. Aggregate results use every match.
- A receipt match requires matching product identifiers, summed quantities per identifier and the displayed total from a complete cart observation at or after the last edit. Any new edit clears previous evidence. Missing or truncated records do not match. These are the last **visible** receipts. A subsequent shop notice can change the purchase circumstances. A separate comparison excludes both runs if either showed an intervening notice. Equal receipts alone do not control for every action or hidden event.

| Race | Procedure misses | All passing orders had more constraint replies | Equal counts | No passing order in sample |
| --- | ---: | ---: | ---: | ---: |
| 52 | 63 | 37 | 1 | 25 |
| 53 | 83 | 22 | 4 | 57 |
| 54 | 65 | 17 | 1 | 47 |
| 55 | 89 | 16 | 2 | 71 |
| **Total** | **300** | **92** | **8** | **200** |

| Overlapping restriction | Misses with a comparison | All matches had more | Equal |
| --- | ---: | ---: | ---: |
| Same task and validator | 52 | 46 | 6 |
| Same task and receipt | 14 | 12 | 2 |
| Same task and receipt, no shop notices | 11 | 10 | 1 |
| Same task, receipt and validator | 3 | 2 | 1 |
| Other Hero run on same task | 20 | 16 | 4 |

### Three strongest comparisons

The rows below all have matching validators, product identifiers, quantities and totals, with no shop notices.

| Task | Passing controls | Difference |
| --- | ---: | --- |
| `t-e8751c64eb`, race 52 | 11 | Hero asked about size and material, then size. The replies asked for one question and a restatement. Passing controls elicited the plain pattern requirement. The receipt contained the same two lines, three units each, total 3,345. |
| `t-1cf656dc77`, race 53 | 2 | Hero asked about tablet color and display size, received a clarification request, then asked about eight battery attributes. The passing runs heard the Qualcomm processor requirement. All had two lines of two units and a total of 10,686. |
| `t-1b91eb7c25`, race 53 | 1 | Both elicited the same powder requirement and had a total of 876. Hero reported dollars and cents together. The pass used cents alone. This is unresolved. A different task also passed with two units of currency in a message, so a universal formatting explanation is unsupported. |

### Why the questioning path merits priority

[Manual topic annotations](topics.json) record the additional property in a passing answer for each of the 58 tasks with a difference. Across the 92 misses, **49 mentioned at least one of these properties only in a combined question on the relevant product**. The other **43 did not explicitly name it for that product**. A generic question on a different item does not count. We accepted common wording variants, including “decoration” on shoes and “display size mobile” on a phone. An independent check found that four passing single-property CPU questions elicited the DDR variant through “memory type”. Counting this observed alias moves one case from unnamed to bundled (48/44 to 49/43). These counts depend on manual semantic judgment.

Examples include asking about the CPU socket and DDR variant together, then following up on socket alone after a pacing reply, or using the final question for battery attributes after a tablet clarification request. These are two different mechanisms. Reducing the number of labels cannot select a missing topic on its own.

Of the 300 failures, 247 received no specific product constraint. Of those, 226 had at least one clarification or pacing reply. Among 192 successful orders, 73 received no specific constraint, including 48 with clarification or pacing. Some shoppers may have no additional requirement. These counts cover shopper messages. Separate store notices appeared in 27 of 300 misses and 33 of 192 passing orders. A blanket rule requiring one positive constraint would put successful orders at risk.

The [separate interview study](../interview/README.md) found 116 procedure failures with an unclear reply to a two-property question followed by four or more labels. Of those, 30 are among the 92 differences above, split 15/15 by topic classification. The remaining 86 have no passing comparator. The counts overlap.

### Alternative explanations

Among 41 procedure failures with a recognizable numeric total statement, 38 had a visible comparable last receipt and all 38 amounts agreed. Three could not be verified. Five of 43 comparable passing orders had differing amounts, including cases with price notices. A numeric mismatch with the visible basket does not explain the 38 observed failures. Currency presentation, timing, a new price and the exact duty can still matter. The [authorization review](../consent/README.md) also found four process misses among five direct permission requests. The public data cannot establish that approval was a mandatory duty for any of those five.

## Reproduction

Run from `private/oro` with the public archives available. The `peer55` input requires read access to the prior session's public race 55 directory. The working extracts stay outside Git. Each line in `inputs.sha256` contains the race, version UUID and SHA-256 over the sorted concatenation of the compressed index and feedback file digests for that version. The four Hero digests match the original [v0 record](../../v0/races.json).

```sh
set -eu
d=forks/fork_4/analysis/v0-audit/public
work=$(mktemp -d)
python3 -IB "$d/extract.py" primary "$work/main.gz" > "$work/primary"
python3 -IB "$d/extract.py" peer55 "$work/55.gz" > "$work/peer55"
LC_ALL=C sort "$work/primary" "$work/peer55" | diff -u "$d/inputs.sha256" -
python3 -IB "$d/compare.py" "$work/main.gz" "$work/55.gz" "$work"
cmp "$work/summary.json" "$d/summary.json"
cmp "$work/misses.csv" "$d/misses.csv"
python3 -IB "$d/../consent/review.py" "$work/main.gz" | diff -u "$d/../consent/summary.json" -
```
