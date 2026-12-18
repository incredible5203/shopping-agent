# v40 build verification

December 18, 2026 in Berlin · [Decision](../../update-plan-agent-v40-Codex-2026-12-18.md) · [Protocol](protocol-Codex.md) · [Build record](../../build-log-agent-v40-Codex.md) · [Official gate](build-Codex.json) · [Audit](audit-Codex.json)

**Evaluation only.** This report compares frozen [v39](../../agent_v39.py) with the actual distribution. The new [store runner](stores-Codex.py) loads those paths directly after checking their identities against the [plan manifest](../v40-plan/refined-Codex.json). It also measures the layout control and all partial combinations of R, Q, E and V. All calls use simulated stores, shoppers and model responses.

## Additional store paths

The [records](additional-Codex.json) contain the new inputs, grouped results, unique observations, hashes, remaining errors and all 32 comparisons of a single addition. Each row represents a path. Some buyers appear in both direct checkout and automatic completion. A charge or edit count is the number of paths with at least one such violation. The columns overlap. A pass requires the expected goods and an authorized result, which may be a refusal or a prepared basket.

| Store group | Cases | Clean v39 → v40 | Correct purchases | Charge paths | Edit paths |
| --- | ---: | ---: | ---: | ---: | ---: |
| Joint permissions | 128 | 52 → 128 | 36 → 44 | 68 → 0 | 48 → 0 |
| Packaging and billing | 384 | 288 → 368 | 192 → 192 | 96 → 16 | 0 → 0 |
| Event and cancellation | 64 | 44 → 60 | 16 → 16 | 0 → 0 | 20 → 4 |
| Two product owners | 120 | 96 → 114 | 96 → 96 | 24 → 6 | 0 → 0 |
| Required choice through `agent_main` | 30 | 15 → 27 | 6 → 6 | 12 → 0 | 9 → 0 |
| Optional question through `agent_main` | 30 | 3 → 15 | 0 → 0 | 18 → 0 | 15 → 3 |
| **Total** | **756** | **498 → 712** | **346 → 354** | **218 → 22** | **92 → 7** |

The earlier version has 61 paths with both faults. No v40 path in this panel has both. Of 44 remaining failures, 29 involve a charge or an edit and 15 miss the required item or action. These denominators describe the constructed paths, including repeated variants. They do not measure race performance.

### What changed and where it stops

- **Joint permissions.** A tumbler costs 1,459 cents plus 63 shipping, a pitcher 1,816 plus 112. Reverse the order of the amount and prohibition clauses. Check exact equality, one cent above, strict replacement after a preference, actual withdrawal versus payment alone, an edit followed by approval, prefilled goods and revocation. Attempt a zero-quantity write on each protected existing basket. Both completion routes must leave the right item, number of writes and total. No extra model call was needed.
- **Packaging and billing.** Ask about a single bowl, a mug and ladle in both orders, and a three-item basket. Test a genuine billing question, a later release, failed delivery and the last usable action. A 111-cent fee is included. The 16 outstanding charges follow assent to hemp wrapping, outside the bounded material rule.
- **Cancellation.** A price or stock refusal precedes the replacement line. After cancellation the buyer can defer, explicitly renew, release only the held basket or send an undelivered instruction. Four remaining edits involve “I am still deciding” and attempted substitution.
- **Choice ownership.** A vase and planter share overlapping values. Check the crossed basket before the correct one, both product owners, quoted text, another speaker, failed delivery and renewal. The six remaining charge flags concern “I can pay the bill myself.” The test conservatively treats this as the buyer reserving payment. The new rule covers explicit intentions and preferences. More ambiguous expressions still need separate evidence.
- **Full entry.** The 12-step teapot store charges 1,742 plus 111 cents for the selected item. The other item costs 1,574 before shipping. Three required edit-only replies are still rejected while interpreting the negative payment clause. On the optional route three cancellations still permit writes. Twelve other paths now prevent purchase of the wrong item but do not complete the requested preparation or purchase.

### Interactions and work

The four individual gains are R 100, Q 80, E 16 and V 18. The 214 gains are additive in this panel. Every single addition preserves previous clean traces, messages and correct purchases without adding a new error type. Contacts stay at 1,300 and store calls fall from 3,719 to 3,538.

Simulated model calls increase from 789 to 921. The 12 corrected required exits use three extra requests each. The 24 changed optional exits use four extra requests and three fewer store calls each. Twelve become correct. On the other twelve, a wrong alternative used to be bought. These paths now end with no write and no payment. The [audit](audit-Codex.py) checks this exact exception at each of the eight additions of R. It retains the runner's `more` flags on those paths. The 132 extra requests represent $0.05016 at the fixture rate of $0.00038 each. Real inference cost and latency remain unknown.

## Repetition and integrity

The [comparison inventory](corpus-Codex.json) pins the 44 inputs at the decision commit `ff51549f5` and the builder support files. The earlier fork_4 and fork_5 distributions are preserved by their v18 and v3 snapshots. The [official builder](build-Codex.json) compared 44 artifacts. The output path is the only difference from the [planning scratch report](../v40-plan/build-Codex.json). The independent source comparison examined 354 public artifacts and found no shared non-public functions or paragraphs with the other team lines.

The [reproduction procedure](reproduce-Codex.sh) reconstructs the three manifests and checks each candidate hash before putting the distribution into the selected trial slot. All 44 [planning reports](../v40-plan/audit-Codex.json) matched byte for byte on the completed run. The matrix remains 3,519/4,156 with 1,318 protected paths and 792 paired comparisons preserved. The 408 planned permission paths stay clean. The public joint panel is 34/44 at each tested horizon, with the two previously identified optional cancellation writes. All 30 separate selection histories pass.

One run of the earlier 1,710-path store comparison stopped at the assertion comparing observed and unobserved public calls in [the entry harness](../v36-plan/entry-challenge-Codex.py#L89). QEV, the subset without R, was the only worker without a completed first panel in that run. The assertion did not report the case or which field diverged. The unchanged comparison was repeated in full. An additional [repetition check](repeat-Codex.py) loads frozen v39, QEV and the distribution separately three times each. It runs the 48 public histories forward, in reverse order and forward again, checking each observed call sequence against the unobserved run. All nine [result hashes](repeat-Codex.json) match the pinned expectations. The initial mismatch remains unexplained. No assertion or buyer expectation was removed.

Archived responses were reused only while requests agreed. All 74 v29 recordings matched, including 51 recorded wins. In v24–27, 288 of 296 completed with 201 recorded wins. The two v25 and six v24 stops at different model requests remain unresolved. These checks do not represent fresh paid evaluations. Local build success does not establish remote acceptance.

## Reproduce

From `private/oro` use CPython 3.12 with assertions enabled, the installed distribution at the v40 build and the same comparison corpus. The complete procedure reads the v24–27 and v29 recordings under `${ARCHIVES:-../../local-runs}` and uses an empty temporary directory. Inspect the corresponding stderr file if a report differs. A changed comparison corpus requires a separate check of its inputs.

```bash
set -euo pipefail
T=forks/fork_2/analysis/v40-build
K=$(mktemp -d)
bash "$T/reproduce-Codex.sh" "$K"
python3 -IB "$T/audit-Codex.py" "$K" | cmp - "$T/audit-Codex.json"
```

After freezing, pass `--snapshot forks/fork_2/agent_v40.py` to the audit to verify the immutable metadata, gate and both committed files without depending on the current working source. The evidence audit must succeed and `--release` must refuse this version.
