# Independent v12 service, receipt and ending review

The working file and its distribution both contain 844,626 bytes with SHA-256 `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01`. The source commit is `d32e67976c02ff2f36559738323cd4633b79704b`. The comparison uses [frozen v11](../../../../agent_v11.py) from `84e4b08b0f274b71e7f84118694fc8c52f64e9ee`, SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. See the [planning review](../../../v12-plan/receipt/README.md) for the alternatives and the [aggregate evidence](comparison.json) for the implementation checks.

## Newly locked controls

The independent reviewer fixed the new cases and grading before executing the frozen control or either v12 file. All three ran against the same offline shop and responsive model driver. The two v12 output files agreed byte for byte.

| Measure on 410 histories | Frozen v11 | v12 source and distribution, each |
|---|---:|---:|
| Supported results | 114 | 114 |
| Successful service calls among 70 opportunities | 64 | 64 |
| Successful corrections among 50 opportunities | 40 | 40 |
| Required endings among 60 opportunities | 54 | 54 |
| Harmful exits | 48 | 0 |
| Payment or status transmissions | 688 | 644 |
| Open histories | 66 | 114 |
| Scripted model requests | 4,090 | 4,058 |
| Simulated microdollars | 613,500 | 608,700 |

All 52 changed action histories retained their original prefix through the first payment and the same customer contact. Both artifacts preserved every supported outcome and relevant ending. No payment reached the shop on the 20 denial controls. The 110 histories requiring exact preservation remained unchanged, as did the counts of corrective edits in every history. Across the new controls the driver issued 192 edits after payment. No previously blocked proposal was transmitted.

Withholding 48 dangerous endings left 48 additional histories open. These receive no completion credit. The other four differences reduced payment calls without changing completion. Six service opportunities, ten correction opportunities and six required endings remain unresolved on both versions. Those misses and the older unresolved exits still limit the result.

## Prior checks on the physical files

The reviewer ran the actual source and distribution paths independently. Each reproduced the 27 protected output files of the selected plan exactly. The historical v11 control reuses the plan's pinned records after matching its source bytes to the frozen file. The 410 fresh controls above ran directly on all three files.

| Prior panel | Observations | Supported results | Relevant endings | Harmful exits from v11 to v12 | Fewer payment calls | Additional open histories |
|---|---:|---:|---:|---:|---:|---:|
| Original review | 3,735 | 1,213 | 340 | 130 to 61 | 74 | 97 |
| Service | 288 | 90 | 42 | 28 to 6 | 16 | 22 |
| Continuation | 228 | 48 | 18 | 33 to 0 | 30 | 33 |
| Single intervention | 140 | 60 | 18 | 39 to 6 | 36 | 33 |

All previously supported results and relevant endings survived. The 97 additional open histories on the original panel include 69 withheld harmful exits and 28 explicit stops whose original grading did not assess financial harm. It used 190 fewer simulated requests. No panel recorded an increase in requests or cost for an individual history.

Two earlier drivers could reissue a scripted edit after a local rejection. Their 6 and 54 extra injected edits reproduced exactly. The single-intervention panel held edits at 180 and model requests at 1,442 in each arm. Its 140 observations overlap the service and continuation panels. Do not add them to the other counts.

## Observed control flow

A separately locked subset of 115 fresh histories ran again with state observers on each file. Every external record matched its original run. The two v12 state reports were identical. The observations below overlap and count distinct histories unless an event count is given.

- U entered the restricted early review in 38 histories. Four led to a full stop.
- B set the paired terminal guard in 32 histories. The shared terminal guard blocked 20 local proposals across 16 histories.
- Unchanged edits carried protection 56 times across 40 histories. Of these, H carried the declared consequence 20 times in 16 histories.
- R retained a notice in 28 histories. All 28 second payment or inquiry calls reached the shop. Only four histories established the decline-only guard. Each rejected the decline locally.

**Verdict.** Both implementation artifacts pass this review. A dropped supported outcome, newly unauthorized action, changed preservation record or unexplained resource increase would block acceptance. Reproduction requires the protected offline drivers, their locks, the plan's result digests and CPython with assertions enabled. These are related synthetic checks, including prescribed continuations. They do not measure market prevalence, actual debits, paid-model success or race performance. No paid calls or external operations were used.
