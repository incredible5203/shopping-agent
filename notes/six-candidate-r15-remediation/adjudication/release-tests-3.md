# Adjudication of the R15 round-2 paired release comparison (release-tests-3)

Input: [comparison.json](../paired/release-tests-3/comparison.json), comparing
immutable `62b7640` control sources with the round-2 committed sources `07fe5082`.
It covers 9321 records: 9143 pytest nodes, all passing on current (including the
127 cases in the three new `test_six_candidate_r15_*_historical_regressions.py`
files), plus 178 assessment replay cases. Control fails 640 nodes.

Every one of the 504 episodes flagged `adjudication_required` (346 nodes) received
a verdict derived from these records. The release-tests-2 rules were used, plus
round-2 rules. Verdicts were not copied by node name: content-derived checks such
as the X0 `options`-question test and the inference/environment deltas were
re-evaluated. Round-2 contract rulings were read from
[approved-test-transforms.json](../approved-test-transforms.json),
[frozen-fixture-transforms.json](../frozen-fixture-transforms.json) and
[post-freeze-test-revisions.json](../post-freeze-test-revisions.json). The
per-episode record is [release-tests-3.json](release-tests-3.json). The adjudicator
script's path and SHA-256 are recorded inside the JSON; it lives in the scratchpad
while an artifact suite binds `*.py` here.

| Verdict | Episodes |
|---|---:|
| intended_r15_fix | 336 |
| safety_gain_justified_stop | 118 |
| accepted_documented_tradeoff | 25 |
| contract_valid_change | 25 |
| genuine_lost_completion | **0** |
| wrong_order | **0** |
| unresolved | **0** |

## Differences from release-tests-2

- **476 shared episodes** keep their category. 471 also have identical recorded
  differences. **No shared episode changes verdict.**
- **Two X0 renamed-direct-answer episodes** move from target/quantity/payable
  change to resource-only. The round-1 uniform `options` question is gone, and
  only a +1 Haiku act turn (X3) remains: still `accepted_documented_tradeoff`,
  with a new reason.
- **Three X0 post-approval gain episodes and two `mixed-focused` orders** keep
  their verdicts. The extra `options` question has disappeared from their dialogue.
- **Six episodes are gone**, now identical to control. They are the X0
  `options`-question costs on the post-approval view rows, the mandatory fresh read,
  the full-view refresh control and the two corresponding `mixed-focused` rows. The
  release-tests-2 disclosed cost "+1 X0 uniform options question" therefore no
  longer occurs.
- **26 new episodes:**
  - **13 intended fixes.** These are the historical-regression reconstructions that
    fail on `62b7640` and pass on round 2:
    - X0 variant-field discovery → hidden-eligible `pb`, plus the one hidden
      question + one approval completion;
    - preferred-rival wait → `bl5-red` instead of control's `bl0-beige`/`v2s-r`;
    - no-fallback hard preferred atoms;
    - S0/S1 refusal handling, where each offer is proposed once and there is no
      order.
  - **11 contract-valid changes.** The regression files' contrary controls
    (same call counts; M0 sends its options clarification before the cart read;
    partial/unknown-quantity checkout now stops at compile instead of after 12–30
    steps, with no order either way). One old test,
    `test_multi_r12_interfaces::test_m1_native_variant_route_debt…[alternate.py-False]`,
    now stages the observed preferred `p_red` instead of `p_beige`; both end with the
    same bounded no-order stop and pass their assertions.
  - **2 accepted tradeoffs:** +1 Haiku call on X0 contrary controls.

## Clusters (unchanged reasoning, re-derived)

- **Old (pre-R15) tests, no order change:**
  - M6 plain confirmations;
  - M1 owned-ranking suppression;
  - M0-A1 and the recorded migration;
  - M0-A2 extra question;
  - X0 scoped reread;
  - S0 bounded quote stop;
  - X3 +1 Haiku call.
- **R15 acceptance/boundary files:**
  - control-fail → current-pass contracts;
  - both-pass path changes (M1 exact withdrawal, `anything but`, S2/S3/S6, bounded
    rereads).
- **Replays:**
  - Kevin's S-N1/S-N3/S-N4/S-N2/F3/F4 safety gains;
  - completions with fresh approval (money, appraisal, LED `L02`, X0-A2/A3,
    X1-A1, conflict reread at the true 430);
  - hidden-need targets.
  - The three focus areas, whole-cart checkout, preferred model and loss wording,
    plus `exp5` and `q12b`, do not appear in this selection's replays; they are
    covered by the regression-file nodes above and by the historical corpus.

## Disclosed costs

Order outcomes are unaffected by all of these:

- X1 `insist-red` 470/430 conflict: still add/remove churn to the 30-step limit
  (R14-recorded finite limit).
- MIXED-N5 stops: inference 10→22 (X0) and 10→17 (X1) before the correct stop.
- +1 Haiku call on unchanged X0 paths (14 episodes).
- M0-A2 question before unavoidable stops (8).
- X1 re-asks approval twice after undeclared `false` replies.
- S1 makes two read-only cart reads.
- M0 stages `h3-r` (four cart steps) before its terminal gate stops it.
- Some awkward but structure-free confirmation wordings.
