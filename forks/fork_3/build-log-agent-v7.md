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

**Status.** Scope A was built and passed every offline check. **Scope B is built and passes every offline check**
(below). Scope C is being evaluated. No paid call has been made, and the build is not frozen. J5 and KL wait for race
55's runs to end.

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

## The build (scope B)

[`make_v7.py`](analysis/v7-build/make_v7.py) now reads the frozen [`agent_v6.py`](agent_v6.py) (SHA-256 checked) and
writes `forks/fork_3/agent.py`; `--scope B` is the default (`--scope C` and `--out PATH` are described under scope C).
Scope B is scope A plus the fixes of the assessment's section 5.2, each listed in the script's docstring:
1. **C0 checks the cart's cost against the budget** (Kevin's K2, K3): the total, or each line's price for a per-item
   budget, above the budget (and within ten times it, `line_faults`' unit guard) blocks the purchase.
2. **False acknowledgements** (K5): a false success-like flag, or a failing row naming a written listing, refuses the
   write; a positive flag counts only under a success-like key (`SUCCESS_KEY`); an answer that only echoes the ids is
   unknown.
3. **Pending writes** (K4): a cart read that itself fails leaves the write pending; only a decoded cart view settles it.
4. **Approval** (K6, K7): the cart signature holds prices; the proof is the latest reply to an order question after the
   cart's last change, affirmative (`YES_WORDS`) and neither a deferral or refusal (`NOT_YET`, now matching "no"
   anywhere) nor a failure; every approval step cites it, steps and entries matched one to one; "OK", "a yes" and "ask
   me whether/first" read as an approval duty.
5. **Held exclusions** (K8): C0 blocks a held listing the ordinary test rejects by its words, unless the value is
   qualified as an imitation (PU, faux, vegan, synthetic, artificial, imitation, fake, eco, pleather).
6. **Room:** the 15 module functions `_km_*` whose syntax trees equal an earlier function's become aliases of it
   (`_km_dump = _dump`, ...), asserted tree by tree. That saves about 5 KB.

The candidate is **895,199 bytes** (4,801 under the limit), SHA-256
`82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a`. Units changed: 9; added: `_c0_broken`; 15 aliases.

## Offline checks (scope B)

The same suite, [`run_all_v7.sh`](analysis/v7-build/run_all_v7.sh), extended with Kevin's v6-review probes run on the
candidate ([`make_v6review_probes_v7.py`](analysis/v7-build/probes/make_v6review_probes_v7.py), outputs in
[`out/probes6/`](analysis/v7-build/out/probes6/)), the scope B fixtures judged on purchased maps
([`b_fixtures_check.py`](analysis/v7-build/checks/b_fixtures_check.py)) and Wesley's `c0_on_labels.py`. Every output
names the candidate `82d06256…` ([`offline_candidate.txt`](analysis/v7-build/out/offline_candidate.txt)).

| Check | Result |
|---|---|
| v3's checks; v4's fixtures; v5's 69 checks | 42 of 42; 23 of 24 (the fixture at line 198, as before); 69 of 69 |
| **Scope B fixtures** ([out](analysis/v7-build/out/b_fixtures_check.out)): Kevin's cart, cart-pending, cart-budget, approval, approval-retry and approval-exclusions cases, purchased maps asserted | **73 of 73** |
| - budget | cap 20, cap 25 after the repair, the lowered budget (31 with two units): no purchase; the equality cases order |
| - false acknowledgements | no purchase |
| - pending writes | absent, error and vague views decline; an exact view repairs and orders the right cart; two cups are never bought |
| - approval | orders only after "yes", "no, then yes" and "yes, and stock"; the other 18 replies decline; a price rise from 10 to 15 after the approval: no payment |
| - held exclusions | excluded listings bought 12 of 52 (v6 17); allowed held 79 of 79 |
| C3: independent labels; Cola listings; catalogue wordings; qualifying labels | as v6: 2 of 52 excluded accepted (the waived synonyms), allowed 73 of 79; multipacks 0 of 41, six-packs 0 of 3, singles 26 of 26; 0 of 755; 11 and 3 |
| C2 on real replies ([out](analysis/v7-build/out/c2_replies_check.out)) | every one of the 34 "yes" replies can still prove an approval; now also requires `YES_WORDS` |
| X1 end to end ([out](analysis/v7-build/out/x1_probe.out)) | the candidate orders in all four cases |
| C0 on the replica's labelled one-item orders ([out](analysis/v7-build/out/c0_on_labels.out)) | label correct: 0 of 113 blocked; label not correct: 2 of 133 |
| Playback ([out](analysis/v7-build/out/playback_v7.txt)) | **identical on v5's, v4's and v6's 153 recordings**; C0 never blocked |
| C1's race check ([out](analysis/v7-build/out/receipt_race_check.out)) | as v6: all 40,805 store-taken additions taken; the same 40 without positive evidence |
| Build gate, all public agents ([`gate-v7-build.json`](dist/gate-v7-build.json)) | ok: size, security, identity and team identity clean |
| Originality against XING v2 ([out](analysis/v7-build/out/source_similarity_v7.out)) | 58 substantive reachable changes, none unreached |
| Binding check 2 ([out](analysis/v7-build/out/team_overlap_v7.out)) | PASS, with public inheritance set apart |

Kevin's cases that scope B does not address are listed by the fixture check as "scope C": an unrelated line, a duplicate
line and the wrong-colour cup are still bought.

## Next

- **Scope C**, as the user asked: whether it can be built safely before the paid window, then built if so.
- **The paid runs** after race 55's runs, on the final bytes: J5 (about $3.7) and KL, with the runs scope C needs.
- **Then the freeze, race 55's readout and the staging.**
