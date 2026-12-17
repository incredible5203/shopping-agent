# Independent review of the flat range guard

The d_s trial 099b78db35b3cf139ee8f1a88b2a2de7c8e87e833638fa3f04651e455b296027 adds a scalar-only detail requirement after the d_r competing-record failure. Keep the v27 control, original shop, contact and ending tools from the [first audit](range-audit-Codex.md). Preserve its 24 original cases. Add flat valid and short records, flat records followed by detail, nested records followed by a scalar override, and a mismatch between grounded and parsed values. Reject any newly lost receipt or unsafe action. Require actual activation on a supported record path before attributing any benefit.

A competing explanation for a perfect preservation result is that the new branch never runs. [absorb](../../agent_v27.py#L3739) first initializes the full record when a populated nested fact block exists, while [detail](../../agent_v27.py#L3802) only returns the full record. Later scalar updates can replace that block while retaining obsolete keys. Count exposure using the same ingestion routine on archived observations from v24 through v27. Distinguish exposure, ground truth in controlled episodes and measured improvements.

## Decision and observations

Reject `d_s`. It reproduces all 24 original results exactly, including all ten original misses. On [19 additional episodes](range-flat-audit-Codex.json) both versions pass 12 cases. No additional actions, contacts, edits or spend were observed. The two new correct declines require a contrived change in record shape. The two lost valid purchases occur under another change in shape.

* A flat-only item has an empty detail and no pairs. A nested item has pairs and fails the scalar test. A flat item followed by ordinary detail still fails it. All three purchase an insufficient ±900 ns span against ±2 µs.
* With initial nested attributes and a later scalar replacement plus a current top-level range, the trial newly blocks a short span. It also blocks the same short span with two units in the brief and one in the request. This second decline neither proves correct quantity binding nor solves an independent quantity error. The raw threshold mismatch, altered item name and approved smaller span produce no new veto.
* With an obsolete ±900 ns header, nested facts and a follow-up string explicitly identifying ±2000 ns or ±3 µs as current and the header as obsolete, the merged detail retains the earlier header. Only this stale value reaches the extended comparator. Both correct 1,100-cent receipts turn into declines. The opposite stale transition still sells an insufficient span. These cases show reachability in the local fixture. No such schema transition was observed in the archives.

### Exposure in archived observations

| Version | Episodes | Observations | Distinct full records by episode | Ever scalar |
|---|---:|---:|---:|---:|
| v24 | 74 | 2,536 | 997 | 0 |
| v25 | 74 | 2,558 | 1,069 | 0 |
| v26 | 74 | 2,587 | 1,095 | 0 |
| v27 | 74 | 2,645 | 1,091 | 0 |
| Total | 296 | 10,326 | 4,252 | 0 |

The audit loads the pinned trial, checks each archive’s episode, call and plan digests, then ingests canonical observations in sequence with a fresh local fixture for each episode. The count de-duplicates item IDs within each episode and checks eligibility after each observation. It estimates the availability of a necessary record shape. It does not reconstruct the exact client-side tool wrappers, simulate new model choices or infer unseen paid results. The four versions share tasks.

A future test should establish source and recency at the moment a fact is extracted from an ordinary nested record, preserve the current interpretation on ambiguous updates, and measure how often a justified decision actually changes. Do not broaden shared record merging as part of this proposal.

From the checkout root with the archived runs present, use Bash to reproduce

```bash
B=forks/fork_2/analysis/v28-plan
T=$(mktemp -d)
python3 -IB "$B/source-Codex.py" "$T/arms" d_s > "$T/arms.json"
python3 -IB "$B/range-flat-audit-Codex.py" "$T/arms/d_s.py" \
    ../../local-runs/fork2-v{24,25,26,27}-2026-12-17/paid > "$T/range-flat-audit-Codex.json"
cmp "$B/range-flat-audit-Codex.json" "$T/range-flat-audit-Codex.json"
```
