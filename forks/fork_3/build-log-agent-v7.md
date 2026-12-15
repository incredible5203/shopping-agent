# fork_3 `agent_v7.py`: build log (the correction of v6)

**The instruction** (the user's decision, December 15, 2026, about 18:30 UTC, recorded by Wesley's session in
[`decision-fork3-v6-x1-fix-wesley.md`](../../notes/fork-diagnostics-2026-12-15/decision-fork3-v6-x1-fix-wesley.md),
translated): "We go as recommended". That is: fix X1 narrowly inside C0 before v6 is staged, with its offline checks
and J5 on the rebuilt bytes, if it fits before race 56's qualifying closes (19:00 UTC on December 16). Otherwise v6 is
staged as frozen, with a race-56 reading for X1.

**The scope** (the user, December 15, about 19:00 UTC, translated): "Proceed with scope B; I approve the J5 and KL runs. When this work is done, consider whether the scope can be widened to C; if possible, widen it to C, and I approve the paid runs it needs."

**The reviews behind it.** The [assessment](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v6-and-v7-draft-reviews.md)
(`ae754f791`) covers Wesley's v6 review and Kevin's reviews of v6 and of the v7 draft. Its section 5.2 sets out the
scopes A (X1 only, the decision as it stands), B (A plus narrow fixes) and C. Scope B is decided; C is to be considered once B is done.
The version name is proposed there: the correction is v7, and the interview plan becomes v8.

**Status.** Scope A is built and passes every offline check. Scope B is being built. No paid call has been made, and
the build is not frozen. J5 and KL wait for race 55's runs to end.

## The build (scope A)

[`make_v7.py`](analysis/v7-build/make_v7.py) edits v6 (`a08512e5…`):
- **X1:** new `_c0_broken(block, need)`, inserted after `_v16_limit_state`. It is Wesley's candidate
  ([`c0_broken.py`](../../notes/review-fork3-v6-wesley-2026-12-15/patch/c0_broken.py)), applied as written;
- **`Cairn.buy_faults`** calls it in place of `_v16_limit_state(block, need) == 'broken'`. Nothing else calls it.

The candidate is **898,282 bytes** (1,718 under the limit), SHA-256
`86d7193cab383665e7429b0614a48bc77053692714d8dbdc0410bccf790f6dc5`. It is byte for byte the patched file Wesley
checked (his `c0_fix_check.out` names the same hash).

## Offline checks (scope A)

The checks are [`run_all_v7.sh`](analysis/v7-build/run_all_v7.sh), with outputs in
[`analysis/v7-build/out/`](analysis/v7-build/out/). The tools are copies of v6's, pointed at v7's folder; v6's records
are kept as they were.

| Check | Result |
|---|---|
| v3's checks | 42 of 42 |
| v4's fixtures | 23 of 24 (the fixture at line 198, whose expectation was wrong) |
| v5's 69 checks, purchased maps asserted | 69 of 69 |
| Kevin's v6-plan probes (C0) | as v6 |
| C3: independent labels; Cola listings; catalogue wordings; qualifying labels | as v6: 2 of 52 excluded accepted, the waived synonyms; multipacks 0 of 41, six-packs 0 of 3, singles 26 of 26; 0 of 755; 11 and 3 |
| C2 on real replies | as v6: every "yes" can prove an approval |
| **X1 end to end** ([out](analysis/v7-build/out/x1_probe.out), Wesley's `x1_probe.py` with the candidate added) | "size: 38" against `36, 37, 38, 39, 40` and against `EU 36-41`: **v6 declines, v7 orders** (v5 ordered). Against `38`, and "size: 38 EU": all order |
| Playback ([out](analysis/v7-build/out/playback_v7.txt)) | **identical on v5's, v4's and v6's 153 recordings** (v6's are J5's); C0 never blocked |
| C1's race check ([out](analysis/v7-build/out/receipt_race_check.out)) | as v6: all 40,805 store-taken additions taken; none of the 40 failures confirmed |
| Build gate, all public agents ([`gate-v7-build.json`](dist/gate-v7-build.json)) | ok |
| Originality against XING v2 ([out](analysis/v7-build/out/source_similarity_v7.out)) | 58 substantive reachable changes, none unreached |
| Binding check 2 ([out](analysis/v7-build/out/team_overlap_v7.out)) | PASS, with public inheritance set apart and against fork_2's current source |

## Next

- **The user's decision on scope B.** If it is approved, its fixes are added to `make_v7.py` with the reviewers' cases
  as fixtures, and every check above runs again.
- **J5 on the final bytes** after race 55's runs (about $3.7), with KL if approved.
- **Then the freeze, race 55's readout and the staging.**
