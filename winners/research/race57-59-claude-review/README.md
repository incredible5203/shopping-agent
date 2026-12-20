# ORO Races 57–59 · Claude review handoff

**December 20, 2026 · Partial review.** Claude completed the problem inventory, checked the scoring calculation and reproduced tests for three development snapshots and one earlier submission. The session stopped before the final comparison and recommendations. The 12 [report sections](sections/) and a separate Markety draft are preserved here as written.

## Why Markety won Race 59

Markety v1 finished one pass ahead of A-PlusPlus v20 in Race 59, 38 to 37 across 180 evaluations. The official Overall score also rewarded performance in the previous two races. Markety won **0.2030 to 0.1957**, with roughly three quarters of its lead coming from Race 57. Claude reproduced all 411 visible Overall scores across the three races to within 0.0001.

| Race | Markety passes | Raw rank | Official rank |
|---|---:|---:|---:|
| 57 | 26/180 | 2 | 27 |
| 58 | 31/180 | 10 | 5 |
| 59 | 38/180 | 1 | 1 |

The same version ID appeared in all three races. The records lacked per-race source hashes, so byte-for-byte continuity remains unconfirmed. The results establish consistent top-ten raw placement. They leave open which design choices contributed to the win. See the [scoring calculation](sections/05_results.md) and [version evidence](sections/02_identity.md).

## What the fork tests showed

Claude inventoried 270 unique tasks in nine stores. Store interfaces varied in how they returned products, paged through results and updated carts. Because the original shopper requests were unavailable, Claude built 23 synthetic scenarios modeled on Races 58 and 59. The table shows unchanged code with scripted correct model answers. Each reviewer used a separate harness, so these counts are diagnostic and cannot predict race rankings.

| Reviewed code | Passed | Main finding |
|---|---:|---|
| [fork_2 v73](sections/06_fork2_v73.md) | 4/23 | An unfamiliar total field could block checkout permanently. Word matching also rejected valid products and accepted some invalid ones. |
| [fork_5 v38](sections/07_fork5_v38.md) and [v14](sections/09_fork5_v14.md) | 0/23 each | Both discarded the correct mapping of finishing arguments. Preserving it alone raised both to 14/23 in the test harness. |
| [fork_4 v58](sections/08_fork4_v58.md) | 16/23 | The agent missed clear approvals and unfamiliar unit fields. When the scripted model ignored shopper needs, 15/23 runs ended in wrong orders. |

The test changes were experiments. No agent edits are included in this handoff. For details, see the [problem analysis](sections/03_problems.md), [task inventory](sections/A_inventory.md), [scenario definitions](sections/D_scenarios.md) and [function maps](sections/C_functions.md).

## Where the review stopped

- **Markety v1** has a [technical draft](sections/markety-draft.md) reporting 18/23 synthetic passes. Its source hash matches the released artifact recorded by Claude. No final review checksum or independent reproduction was found. Verify the draft before using it in a comparison.
- **fork_2 v48** was identified as train v7 in Race 58 (8/180). Claude left test outputs but no finalized earlier-version assessment. The other confirmed Race 58 submission, fork_5 v14, ran as jasmine v1 (0/180).
- **Race 59** records show train v8 at 6/180. Its source was unavailable during the review. Jasmine v2 became eligible after qualifying closed and did not compete. Neither entry supports substituting a nearby development snapshot.
- **Final synthesis** remains open. Complete the pending reviews, compare failures on matched scenarios, then write separate improvement plans for each family and check where all three fail together.

## Verification and files

Read the six original reviews directly in Git. The [isolation record](sections/02b_isolation.md) describes what each reviewer could see. The [digest appendix](sections/B_digests.md) identifies the inputs.

- [Problem analysis](frozen/problems/PROBLEM_ANALYSIS.md) and [results verification](frozen/results/RESULTS_VERIFICATION.md)
- [fork_2 v73](frozen/fork2/REVIEW_SNAPSHOT.md) and [fork_4 v58](frozen/fork4/REVIEW_SNAPSHOT.md)
- [fork_5 v38](frozen/fork5/REVIEW_SNAPSHOT.md) and [fork_5 v14](frozen/fork5/REVIEW_EARLIER.md)

The [evidence archive](evidence.tar.gz) preserves the session directory layout. It includes the reviewed sources and experiments under `iso/`, independent reruns under `verify/`, race records and feedback under `official/`, sanitized inputs under `neutral/`, and the simulator and scenarios under `problem_pack/`. The Markety materials in `iso/reference/` remain provisional. The archive omits generated Python caches, HTTP headers and HTML pages.

### Check a fresh checkout

From the private repo root on Linux with Python 3.12, run the following commands. No Claude session or API access is required.

```bash
cd winners/research/race57-59-claude-review
python3 verify.py
```

The [verification helper](verify.py) checks the whole archive, 213 SHA-256 entries in eight manifests and the copies in `frozen/`. It skips seven generated bytecode entries and resolves the v38 manifest’s `snapshot.py` in `iso/fork5/`. A successful check establishes file integrity. It does not repeat the agent experiments.

### Reproduce the simulator and scoring checks

Run these commands from this directory. The helper verifies the original files first, then updates Claude’s absolute scratchpad paths in the extracted Python scripts only. Use a fresh directory for each run. Some historical scripts may still need their original working directory or external inputs.

```bash
work=$(mktemp -d)
python3 verify.py --prepare "$work/review"
(cd "$work/review/problem_pack" && python3 -I -B test_simstore.py)
(cd "$work/review/iso/results/work" && python3 -I -B formula_test.py > "$work/formula.out" && diff -u formula_test.out "$work/formula.out")
```

The simulator’s scripted solutions should solve all 23 scenarios. The scoring check should produce no diff. Both checks passed on the archived copy. The original per-agent reruns are included as evidence and were not repeated during archival.
