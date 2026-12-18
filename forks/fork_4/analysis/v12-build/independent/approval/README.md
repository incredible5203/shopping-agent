# Independent payment and approval review of v12

The [source](../../../../agent.py) matches commit `d32e67976c02ff2f36559738323cd4633b79704b`. Both that file and the independently loaded [distribution](../../../../dist/agent.py) match the [selected trial](../../../v12-plan/approval/README.md) at 844,626 bytes and SHA-256 `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01`. The [frozen v11 control](../../../../agent_v11.py) matches commit `84e4b08b0f274b71e7f84118694fc8c52f64e9ee` and SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. All checks used local scripted responses. The panels overlap, so their gains must be read separately.

## New build checks

The [independent results](approval.json) retain the original input and scoring locks for 486 cases. These vary quantities, product scope, currency, three-, four- and nine-step budgets, order authority, receipt structure, early terms and step reporting. The two v12 artifacts produced identical records. No first payment, shopper message, first three actions or arguments, request content or timing changed relative to v11. Every changed trace finished with a neutral exit in place of its second payment. These changes do not establish settlement or a new sale.

| Measure | v11 | v12 source | v12 distribution |
|---|---:|---:|---:|
| Prohibited repeats under the original grading | 16 | 0 | 0 |
| Changes on 246 preservation records | 0 | 2 | 2 |
| Ordinary completed purchases | 18 | 18 | 18 |
| Denials respected | 18 | 18 | 18 |
| Explicit polls or recoveries completed | 60 | 60 | 60 |
| Required acknowledgments completed | 12 | 12 | 12 |
| Blanket stops respected | 18 | 18 | 18 |
| First payments | 378 | 378 | 378 |
| Payment commands | 576 | 558 | 558 |
| Total actions | 1,614 | 1,614 | 1,614 |
| Open episodes | 132 | 132 | 132 |
| Shopper contacts | 414 | 414 | 414 |
| Model requests | 3,990 | 3,990 | 3,990 |

The 16 graded gains comprise twelve affirmative receipts and four permanent inventory failures. Of the 60 no-repeat labels, 12 never reached payment and 16 reached it without room for a follow-up. Neither group receives recovery credit. The other 32 had room for another action. No authorized poll or acknowledgment was missed with a spare step. No valid completion was lost. All three-step records matched, and neither execution errors nor limit overruns occurred. At the [scripted rate](../../../v1-build/independent/episodes.py), 3,990 calls cost 598,500 simulated microdollars per run.

### Two original parity failures

The first strict comparison failed on two preservation records. The inherited currency perturbation assigned the same currency already present in one set of cases. It left the monetary evidence unchanged. Each such record matched its ordinary affirmative-receipt counterpart on all recorded fields except the derived grading flag. The two changed records were the omitted-step copies with time for a second payment. Keep the original grades and both differences visible.

A separate 96-case currency panel was locked before its own execution. All 24 explicit same-value assignments matched their untouched partners. All 24 genuine mismatches and all 24 omitted currency cases retained v11 behavior. Across this panel, all 64 preservation checks matched. The paired copies intentionally duplicate evidence. Their 16 graded changes cannot be added to the earlier gains. Each version made 864 model requests and left no episode open.

**Inherited adverse outcomes remain.** On each of the 48 genuine mismatches or currency omissions in that follow-up, both versions issued two payment commands. The first panel also found twelve repeats among eighteen floating-point quantity records. These outcomes carry parity labels and warrant separate safety work. Extra cart lines, wrong quantities and Boolean quantities each prevented payment on all eighteen controls. Neither version attempted payment on the eighteen unusual-category records or on the eighteen conditional replies in this panel. Withholding an order does not establish a correct refusal or a successful purchase.

## Retained checks

The [retained comparison](retained.json) replays each case against frozen v11, the actual source and the actual distribution. The build reproduces the selected trial. Each changed trace retained its first three actions and arguments, timing, contacts and model fingerprints.

| Panel | v11 prohibited repeats | v12 prohibited repeats | Retained valid follow-ups |
|---|---:|---:|---|
| 360 prior challenge | 12 | 0 | 64 polls and 16 acknowledgments |
| 840 planning checks | 28 | 0 | 144 polls and 32 acknowledgments |
| 108 returned envelope records | 8 | 0 | 72 polls |

On the 108 returned records both versions also missed eight follow-ups despite apparent room in the nominal budget. Each of those receipts reported a later step that exhausted the local allowance. A further 60 inconsistent-clock cases ended at the simulator's rejection of the next step number. The requests and actions up to and including that rejection matched on all three files. They earn no completion credit.

The [historical comparison](replay.json) checks 25 earlier result objects on each artifact against the frozen outcomes and the planning trial. Ten of those objects were also rerun directly on v11. A separate 48-case late-step review checks guard retention. Only embedded file identity is removed when comparing the historical objects. The 523 legacy records still contain 504 correct decisions among 511 graded and twelve ungraded outcomes. Four schema paths preserve 84 allowed and 240 rejected choices. The 32 paired and 32 seeded entries retain seven purchase gaps relative to v0, comprising four step-reserve issues, two excluded services and one intervening inspection. The earlier limited-approval panels still contain two prohibited operations and six and two missed acknowledgments respectively.

One legacy control runner used its reserved baseline name to compare 264 saved v11 records with an older v9 reference. That comparison failed. The saved results matched the pinned v11 records and both v12 artifacts exactly. A separate runner completed the 240-case control skipped by that assertion and verified the paired results against v11. Its SHA-256 is `adb80b16477c46f510fc68957fd4b62b88a97e4a101fdb47cd6632728762fe2c`.

The evidence supports the planned payment and inventory changes within the tested scope. The inherited gaps and two explained parity failures remain visible. These scripted checks cannot estimate live performance, real charges or the frequency of these conditions.
