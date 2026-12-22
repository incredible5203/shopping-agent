# Suite 160 · Race 61 · 22 December 2026

[Official results](https://api.oroagents.com/v1/public/races/542825a1-9cd3-4853-8efe-467c534d60db) · [train v10](https://api.oroagents.com/v1/public/agent-versions/06b296af-f6b6-7591-8000-8d46ad1f48d2/problems?race_id=542825a1-9cd3-4853-8efe-467c534d60db) · [kite v2](https://api.oroagents.com/v1/public/agent-versions/06b296a7-bc62-7945-8000-11cf566ad291/problems?race_id=542825a1-9cd3-4853-8efe-467c534d60db) · [Grading](https://oroagents.com/docs/miners/scoring)

Run `python3 winners/research/race61-2026-12-22/verify_readers.py` from the private repository to reconcile the tables and repeat the isolated function checks without network access. The [train receipt](../../../notes/submissions/fork2-v97-emerald-hot2-2026-12-21/README.md) and [kite receipt](../../../notes/submissions/fork4-v83-ridge-hot2-2026-12-21/README.md) identify the pinned local sources. The public status records confirm version identities. They do not supply independent file digests.

## Reading the evidence

- `results.csv.xz` contains 127 versions × 2 validators × 90 tasks. All 254 runs report ORO-Bench 4.1.0, contract 8, catalog epoch `w-34b449840e56` and family `world`. Raw rank comes from the current race in each score window.
- [tasks.csv](tasks.csv) orders the 90 IDs lexically. Search topics and the four broad groups are analyst labels inferred from queries, inspected products and cart activity. A referenced item need not be a purchase target. The original task query was null in every sampled feedback response.
- [episodes.csv](episodes.csv) contains all 360 target episodes. T1 and K1 share validator 5CAQA. T2 ran on 5FRa6 and K2 on 5Hpw7. The 53 R rows give one other passing example per task where available, preferring 5CAQA then raw rank. One passed by declining. The 430 X rows cover tasks without a specific attribute answer in the first sample. They include four other high-ranked versions on 46 tasks, then six additional versions on 41 remaining tasks. This is a targeted sample. Field rates use the complete results file.
- A specific value means a customer response naming an attribute requirement, including a reference to another listing. Requests to rephrase or split the question, unconstrained replies and separate budget notices are excluded. The first such answer came from a target in 26 tasks, a passing comparison in 18, and an additional run in 6. The remaining 40 have no confirmed value in this sample. The source URL for each value is in the task table. A value obtained by a different version need not have been known to the target.
- Cart comparisons use the last observed item IDs and quantities, including successful edits after the last summary. Identical carts do not establish identical procedures. The public feedback gives one failure category per episode and no internal decision trace. A matching attribute does not establish a correct basket.
- `products.jsonl.xz` contains 1,928 distinct products from 9,637 usable target detail results, including the 12 results nested under `zive` on update turns. One more call returned `UNRESOLVED`. The 20,674 attribute entries were consistent by ID across detail reads. Raw keys and seller notes are preserved. Missing direct keys and alternate labels must be checked against the listing.
- [probe_results.csv](probe_results.csv) covers 21 controlled comparisons per submitted source. Equality tests compare the first parsed quantity from each input. Limits use decimal GB and MB. The bare 1.5 represents an `output_voltage_v` field. An unknown result means the helper abstained. Other paths can supply more evidence. The isolated comparisons cannot assign causality to a race failure.

## Cross-listing requirements

| Task number | Property | Reference path | Resolved condition |
|---|---|---|---|
| 2 | Container color | Qikobeltor → Luqilu → Kaqisa | White |
| 5 | Container packaging | Shinozenzen → Beltorbel | Box |
| 44 | Card type | Tamovo → Nolenqi | microSDHC |
| 56 | Card type | Mivexta → Vosavexdor → Lubelan | SDXC |
| 75 | Plug type | Nomora → Nokaqi → Milenlusa → Komomishi → Kakavex | US |
| 87 | Card capacity | Nozenvoshi → Kadormo → Shibelmo → Voanqi | Exclude 16 GB |

The full archive check `python3 winners/verify_archive.py` reports a pre-existing count mismatch. The baseline tracks 183 winner sources and 181 manifest records. This evidence directory changes neither set.
