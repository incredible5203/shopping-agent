# fork_3 v6: the registered checks (the freeze checklist)

The v6 plan (section 3) makes each check below binding before the freeze. [`freeze_check.py`](freeze_check.py) reads
this table and refuses the freeze unless, for every row with state `required`:
- the output exists;
- it was made on the candidate (the SHA-256 in `out/offline_candidate.txt`, or named in the output);
- it holds the pass text.

A row's state is `required`, `not selected` (O1 rows when O1 is not chosen), or `failed` (an O1 run that failed or
was incomplete; the freeze then goes ahead on v6 without C).

| Check | Output (`out/`) | Pass text | State |
|---|---|---|---|
| v3's 42 checks | guard_fixtures_v3_on_v6.out | `passed 42 of 42` | required |
| v4's 24 fixtures (line 198 corrected in the adapter: its one failure is the intended refusal) | guard_fixtures_v4_on_v6.out | `passed 23 of 24` | required |
| v5's 69 checks, purchased maps asserted | checks_v6.out | `passed 69 of 69` | required |
| Kevin's v6-plan probes (C0 cases) | probes/plan-probes.txt | `Target two cups, held 2 {"actions": ["order"]` | required |
| Kevin's v5-review probes on v6 | probes/receipts.jsonl, retry.jsonl, approval.jsonl, exclusions.jsonl | read in the build log | required |
| Wesley's whole-cart probe | probes/whole_cart_probe.out | `the model checks out itself, attempt 1: tool result '{"accepted":true} [episode finished]'` | required |
| C3 on the independent labels | c3_labels_check.out | read in the build log (bar: 0 excluded accepted, at least 75% allowed) | required |
| C3 on Kevin's Cola listings | c3_cola_check.out | `'multipack': '0 of 41', '6-pack': '0 of 3', 'single (consistent)': '26 of 26'` | required |
| C3 on Wesley's catalogue wordings | exclusion_wordings_v6.out | `has the excluded thing 755 (accepted v3 0, v4 0)` | required |
| C3 on the qualifying labels | exclusion_on_labels_v6.out | `label correct     v3 no    v4 fills: 11` | required |
| C2 on real shopper replies | c2_replies_check.out | `yes replies C2 would not accept: 0` | required |
| C1's race check | receipt_race_check.out | read in the build log (bars of the plan) | required |
| Playback on v5's and v4's recordings | playback_v6.txt | `'identical': 153` (twice) | required |
| Build gate | gate_v6_build.out | `"ok": true` | required |
| Originality against XING v2 | source_similarity_v6.out | `added or changed but never reached: 0` | required |
| Team code, binding check 2 | team_overlap_v6.out | `binding check 2 with public inheritance set apart: PASS`; `binding check 2 against these files: PASS` | required |
| JC3 (O1) | jc3_read_v6.out | `REGISTERED RULE:` | required (O1 approved) |
| J5 | judge5_read_v6.out | `BAR: at least 102 of 153 -> PASS`; `BAR: no group collapse -> PASS`; `orders after a refused cart write (trace by hand if any): none` | required |
| J5's ceiling estimate | ceiling_estimate_j5.txt | read in the build log (excess under the last call's estimate) | required |
| CE1 | ce1_read_v6.out | `B2: PASS`; `B3: PASS` | required |
