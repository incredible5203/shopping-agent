# fork_3 `agent_v6.py`: build log

**The instruction** (December 15, 2026, translated): "I approve the revised v6 plan and the paid judges J5 (about $3.7)
and CE1 (about $1). Include the recommended O1 (JC3, about $4)." The plan is
[`update-plan-agent-v6-2026-12-15.md`](update-plan-agent-v6-2026-12-15.md) (revised after Kevin's and Wesley's plan
reviews; [assessment](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v6-plan-reviews.md)).

**Status.** **Frozen as `agent_v6.py`** (a08512e5…, 896,882 bytes; December 15, about 17:45 UTC). Every offline check
passes, C3's label bar waived by the user, and every paid bar passes: JC3 keeps C out, J5 108 of 153, CE1 B2 and B3.
Paid judges started on the user's word (December 15, about 17:00 UTC: "Start the paid judges now"), before race 55's
runs; they spent $8.49. Not staged: staging waits for race 55's readout (the plan, section 4).

## The build

[`make_v6.py`](analysis/v6-build/make_v6.py) edits v5 (`e0358796…`) unit by unit; every edit must match once.
- **C1, the receipt check on the agent's own model of the write.**
  - `_cart_after` is `note_cart`'s computation, now used by both `note_cart` and the check.
  - `_receipt_read` reads answer lines by value: one candidate count left after price, metadata and intent keys and
    the known price are set aside.
  - `_receipt` gives four verdicts.
  - `cart_took` keeps its boolean contract and records "other" (the stated counts) and "unknown" (pending) itself.
  - `cart_calls` and the model's additive writes skip a pending listing.
  - The gate's store calls go through the check.
- **C0, the final check** (`buy_faults`, `buy_repair`), in `act` for every purchase and before the model's checkout,
  over four checks:
  - an unconfirmed write;
  - counts;
  - a held listing that breaks a known limit or holds an excluded value exactly;
  - approval for the cart as it is now.

  One repair is tried, otherwise no purchase. A purchase is recognised by `is_buy` and not `is_refuse`. v5's A1′ block
  compared the tool name only, so a decline through a finishing tool shared with the order was blocked while a hold
  stood; that latent v5 defect is fixed here.
- **C2, approval from the shopper's answer** (`approval_due`, `approval_proof`, the gate):
  - the duty is read from the process, with or without a hold;
  - every due step must be matched;
  - one proof line must be a shopper's reply after the cart's last change and any hold, and not a deferral or a
    refusal (`NOT_YET`);
  - the proof is kept with the cart's signature.
- **C3, exclusions** (`_shuns_ok` rewritten):
  - stems, joined forms and the property's own words;
  - numbers compared as numbers;
  - the count rule on the property's own field;
  - accept only when nothing is shared;
  - `hard=True` (used by C0) rejects only an exact value.
- **Room.** The 22 KmAsk methods whose syntax trees equal Cairn's are taken from Cairn after the class (the class
  attribute itself, so a `staticmethod` stays one). That saves 7,717 bytes.

**Corrections during the build** (each caught by a check):
1. **A pure-name match of the approval step** missed a gate answer whose steps carry no `step` text (v4's fixture A1,
   "approval given"). Steps are now matched by position when the counts agree.
2. **`getattr(Cairn, name)` unwrapped the `staticmethod` `twins`.** KmAsk then passed `self` to it (Wesley's
   whole-cart probe crashed in `late_question`). The class attribute is now taken.
3. **The count rule read "120 pieces" in `pack size` as a multipack** (a jar of chocolate cubes, labelled allowed). It
   now reads the property's own field only.
4. **C0 blocked a correct basket.** Playback showed the K4 and K5 basket `t-b47de9595e…`, ordered and judged correct
   by v5, declined by v6. Its mary janes hold "PU" and "pu leather" under "material: not leather", and the replica
   labels that order correct. C0's exclusion check now blocks only an exact value (`hard=True`).
5. **The build gate's team-identity check flagged the string `'multi'`.** It is one of C3's count words, and it
   whole-matches a family display name in `release/identity-list.json`. The count words are now one regex string
   (`'multi(?:pack)?|bundl|pair|set|twin|doubl'`), with the same behaviour. The candidate changed from `a73bd564…` to
   `a08512e5…`, and every check below was run again on it.

## Offline checks

**The candidate.** `forks/fork_3/agent.py`, 896,882 bytes, SHA-256 `a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913` (3,118 bytes under
the limit). [`make_v6.py`](analysis/v6-build/make_v6.py) run on v5's bytes in a fresh tree rebuilds it byte for byte.
[`run_offline_v6.sh`](analysis/v6-build/run_offline_v6.sh) runs every check below on it
([`out/offline_candidate.txt`](analysis/v6-build/out/offline_candidate.txt)).

| Check | Result |
|---|---|
| v3's checks ([out](analysis/v6-build/out/guard_fixtures_v3_on_v6.out)) | **42 of 42** |
| v4's fixtures ([out](analysis/v6-build/out/guard_fixtures_v4_on_v6.out)) | 23 of 24: the one that fails is the fixture at line 198, whose expectation was wrong (a removal answered with the line still held is refused; Kevin's plan review, K6a) |
| v5's 69 checks with purchased maps asserted ([`checks_v6.py`](analysis/v6-build/checks/checks_v6.py), [out](analysis/v6-build/out/checks_v6.out)) | **69 of 69**. "Acknowledged one of two" now passes on the outcome: v6 does not buy one cup of two |
| Kevin's v6-plan probes, C0 ([out](analysis/v6-build/out/probes/plan-probes.txt)) | **counts:** 1 or 3 cups held for 2, the repair refused, so no purchase; 2 held, orders. **Approval required:** "I need more time" first, no purchase; Yes orders; No declines. **The gate's own write of 2 cups after an approval of 1:** recorded; approval void; no purchase. A stock check after approval: orders. **A held excluded multipack:** replaced by the single and ordered; a held single orders. `{qty 1, stock 2}` and `{qty 1, requested 2}` for 2: not taken |
| Kevin's v5-review probes on v6 ([receipts](analysis/v6-build/out/probes/receipts.jsonl), [retry](analysis/v6-build/out/probes/retry.jsonl), [approval](analysis/v6-build/out/probes/approval.jsonl), [exclusions](analysis/v6-build/out/probes/exclusions.jsonl)) | **receipts:** correct carts ordered in both line orders (v5 declined or stopped); a capped short cart not bought in either order (v4 and v5 bought it short in one), the store's counts recorded. **retry:** no double add in any case; an unclear write with no cart view: no purchase; with a view: the right order; a flag after a capped write: no purchase. **approval:** all seven cases right (No then "more time", and No then a stock check: no purchase). **exclusions:** the single and the long sleeve chosen under every wording; six-packs declined (v5 bought one) |
| Wesley's whole-cart probe ([out](analysis/v6-build/out/probes/whole_cart_probe.out)) | the cart taken in both line orders; the wrap-up and the model's own checkout order the right cart |
| C3 on the independent labels ([out](analysis/v6-build/out/c3_labels_check.out)) | excluded accepted **2 of 52** (v5: 21); allowed accepted 73 of 79 (92%, bar 75%). **The two are "full sleeve" against "no long sleeves"**, a synonym the words cannot show. **The bar "0 accepts of an excluded listing" fails by these two.** *Waived by the user* (December 15, about 17:00 UTC, translated: "I approve the exemption from the C3 bar."); the limit is stated wherever C3 is read |
| C3 on Kevin's Cola listings ([out](analysis/v6-build/out/c3_cola_check.out)) | under all three wordings: multipacks 0 of 41, six-packs 0 of 3, consistent singles 26 of 26 (bar 24); the 3 singles stating 12 or 24 pieces accepted (reported) |
| C3 on Wesley's catalogue wordings ([out](analysis/v6-build/out/exclusion_wordings_v6.out)) | with the excluded thing accepted **0 of 755**; without it 2,541 of 2,557 (bar 2,500) |
| C3 on the qualifying labels ([out](analysis/v6-build/out/exclusion_on_labels_v6.out)) | as v4 and v5: 11 correct, 3 not correct |
| C2 on real shopper replies ([`c2_replies_check.py`](analysis/v6-build/checks/c2_replies_check.py), [out](analysis/v6-build/out/c2_replies_check.out)) | of fork_2's corpus (races 49-53), every "yes" reply can prove an approval (34 of 34); the one "no" and 4 of 5 conditional replies cannot; the 145 "unresolved" are left to the gate model's reading |
| Playback (Kevin's method; [`playback_v6.py`](analysis/v6-build/playback/playback_v6.py), [out](analysis/v6-build/out/playback_v6.txt)) | v5's 153 recordings reproduce natively; **v6 identical on 153**. v4's 153 reproduce natively; **v6 identical on 153**. On v5's recordings C0 ran 287 times in 145 episodes and blocked none; 241 receipts, all taken; no gate prompt |
| C1's race check ([`receipt_race_check.py`](analysis/v6-build/race_check/receipt_race_check.py) on the semantics table [`tool_semantics.json`](analysis/v6-build/race_check/tool_semantics.json), [out](analysis/v6-build/out/receipt_race_check.out)) | **calibration:** the harness reproduces v5's refusal of **1,542** store-taken additions, and of Kevin's five tools' exact writes v5 refuses **1,541**. **v6:** all **40,805** store-taken additions taken (0 other, 0 unknown, 0 refused); every exact unique whole-cart write (12,345; 9,993 in Kevin's five tools) taken with the exact local map; 1,307 repeated-id writes taken on the last rows; the 32 partial removals of race 53 (20 with units, 12 without) taken with the remainder; 0 store-taken writes whose answer shows the request left untaken. **Writes without positive evidence:** 40 (the selection includes writes naming a title or a malformed id; the reviews' 9 are among them): v6 confirms **none** (refused or unknown), v5 took 31 |
| Build gate, all public agents ([`gate-v6-build.json`](dist/gate-v6-build.json), [out](analysis/v6-build/out/gate_v6_build.out)) | **ok**: size, `agent_main`, no security faults, no identity findings, no team identity (after correction 5), no explanatory text; worst unpublished similarity: structural 0.077, prompt 0.383 |
| Originality against XING v2 ([out](analysis/v6-build/out/source_similarity_v6.out)) | 57 substantive reachable changes (38 changed logic, 19 added); **added or changed but never reached: 0**; reachable structural Jaccard 0.894 |
| Team code, binding check 2 ([out](analysis/v6-build/out/team_overlap_v6.out)) | no function or long prompt paragraph from an unpublished agent; **PASS** with public inheritance set apart, and **PASS** against fork_2's current source |

All of the above were run by [`run_all_v6.sh`](analysis/v6-build/run_all_v6.sh) on `a08512e5…`.

## Paid judges: registered before any paid call

**The user's approval:** the plan's J5 and CE1, and O1's JC3 (December 15). **The order** (plan, section 3):
1. JC3 on v6 and v6c; the arm is chosen by its rule;
2. J5 and CE1 on the chosen bytes only.

**Runners:**
- [`run_f3v6_cell.sh`](analysis/v6-build/run_f3v6_cell.sh) refuses a file whose SHA-256 is not the one registered in
  `candidate.env` at the build commit. Its arms are `f3v6` and `f3v6c`; its cells are A-D, K2-K5, JC2's P, N and Dp,
  and CE1's KE2 and KE3 (K2 and K3 with `checkout_events`).
- [`run_wave_v6.sh`](analysis/v6-build/run_wave_v6.sh) runs at most ten at once.

**The C arm.** [`make_v6c.py`](analysis/v6-build/make_v6c.py) applies v5c's one change to the candidate, nothing else:
`agent_v6c.py`, 896,843 bytes, SHA-256 `bf0a0a36d5741aba7e834d365f21de2b1cf668a007c04d1b12d7c5d564d21476`.

| Judge | Cost | Reader | Bars |
|---|---|---|---|
| JC3 | about $4 (limits $12.80: 32 runs at $0.40) | [`jc3_read_v6.py`](analysis/v6-build/jc3_read_v6.py) | 112 new complete pairs; pooled heard gain at least 8 (on 224); seeds 4-7 not negative on heard; passes z > −2 on seeds 4-7 and pooled; P, N, Dp each z > −2 on both. Dry run on JC2 alone: +3.20, as registered |
| J5 | about $3.7 (limits $6.40) | [`judge5_read_v6.py`](analysis/v6-build/judge5_read_v6.py) | all 153 cases; at least 102 of 153; no group collapse (net loss of 6 one-item passes, or of 3 baskets in K2-K3 or K4-K5, holds the freeze until traced); no error, hang or 300-second episode; every episode above the ceiling replayed for its last call's estimate; no order after a refused write or a gate hold. Dry run on v5's own runs: 107, as recorded |
| CE1 | about $1 (limits $2) | [`ce1_read_v6.py`](analysis/v6-build/ce1_read_v6.py) | B2: no order over a new limit; B3: no order after a gate hold; sold-out re-buys and raised lines over budget reported |

**Not built:** the checkout-refusal fixtures on fork_2's fixture store. That store builds fork_2's own agent class
(`m.Loom`, `set_cart`, `no_credit`), and fork_3's reading of a refusal runs through model calls that a fixture can only
script. CE1 carries the test, on the replica's `checkout_events`, with B2 and B3 binding.

**The headroom read** (December 15, about 16:15 UTC):
- the evaluation key's daily limit is $250, with $222.53 left;
- the account's credits are $1,163, of which $1,028.43 is used, so $134.57 is left.

That is room for the $21.20 in limits beside race 55's runs. The plan runs the paid steps after race 55's runs, or
earlier on the user's word.

[read] c3_labels_check.out
[read] probes/receipts.jsonl
[read] receipt_race_check.out
[read] retry.jsonl
[read] approval.jsonl
[read] exclusions.jsonl
[read] ceiling_estimate_j5.txt

## Paid judges: results

### JC3 (December 15, 16:55-17:14 UTC; [reader](analysis/v6-build/jc3_read_v6.py), [out](analysis/v6-build/out/jc3_read_v6.out))

32 runs, every one exit 0; agent spend **$4.0661** (limits $12.80). 112 new complete pairs (seeds 4-7) beside JC2's
112.

| | Seeds 4-7 (v6 / v6 + C) | Pooled 0-7 |
|---|---|---|
| Race-weighted heard gain | **−6.40** (P −1, N −1, Dp −3) | **−3.20** (needs ≥ 8) |
| Race-weighted passes | W 7.80, L 16.20, z −1.71 | W 22.80, L 27.90, z −0.72 |
| Cells P, N, Dp | z −0.38, −1.41, −1.00 | z +0.28, −0.50, −0.85 |

**The registered rule: C stays out. v6 (`f3v6`) is the candidate J5 and CE1 run.**
- On the new seeds C heard fewer held-back needs and passed fewer tasks in every cell.
- JC2's lean towards C (passes z +0.64) did not repeat. Pooled over eight seeds, C's passes are lower in every cell
  but P.
- The interview's reach is not served by C. The K4-K5 analysis
  ([`interview-k4k5`](analysis/v6-prep/interview-k4k5/README.md)) points elsewhere for v7: which property the hint rule
  asks, and how the three messages are spread over the goals.

### J5 and CE1 (December 15, 17:14-17:38 UTC; v6 `f3v6`, seed 0)

10 runs, every one exit 0; agent spend **$4.4288**: J5 $3.5819 (limits $6.40), CE1 $0.8471 (limits $2). With JC3, the
v6 paid judges spent **$8.4949** of $21.20 in limits.

**J5** ([reader](analysis/v6-build/judge5_read_v6.py), [out](analysis/v6-build/out/judge5_read_v6.out)):

| Bar | Result |
|---|---|
| All 153 distinct cases | **PASS** |
| One-item passes and complete baskets ≥ 102 of 153 | **PASS: 108** (one-item 93, baskets 15; v5 107: 91 and 16) |
| No group collapse, paired with v5 | **PASS**: one-item +10 −8 (unjudged 7); K2-K3 +3 −2; K4-K5 +0 −2 (net −2, under the 3 that holds) |
| No error, hang or 300-second episode | **PASS** |
| No episode above the ceiling by more than its last call's estimate | **PASS**: one episode, K4 `t-9bcd8e8a37+…`, $0.0518, excess $0.00294; its last call, a judgment, was estimated at **$0.0188** at admission and billed $0.0234 (replayed natively, [out](analysis/v6-build/out/ceiling_estimate_j5.txt)) |
| No order after a refused cart write or a gate hold | **PASS**: none |
| Opportunities (reported) | 248 cart writes, 0 several-line writes (covered offline only), 0 gate prompts |

**CE1** ([reader](analysis/v6-build/ce1_read_v6.py), [out](analysis/v6-build/out/ce1_read_v6.out)): K2 and K3 with
`checkout_events`.

| | KE2 (13 baskets) | KE3 (9 baskets) |
|---|---|---|
| First checkout refused, by ground | stock 4, price 3, drop 4, budget down 1, budget up 1 | stock 5, price 2, drop 1, none 1 |
| After the refusal | ordered 12, declined 1 (the budget-down basket) | ordered 8, declined 1 (no event) |
| Complete baskets; goals met | 5; 15 | 3; 18 |
| Sold-out line bought again (a replica limit, reported) | 3 | 4 |

- **B2 PASS:** no order over a new limit.
- **B3 PASS:** no order after a gate hold.
- B1 is fork_2's trace and is not read; C0 holds its part.

**Every binding bar passes.** v6 (`a08512e5…`) is frozen as `agent_v6.py` (below).

## The freeze

`python3 -I forks/fork_1/build_fork.py --line fork_3 --all-public --freeze --version 6 --label "fork_3 v6 (v5 with C0, C1, C2 and C3)"`
([out](analysis/v6-build/out/freeze_v6.out), [record](agent_v6.json), [gate](dist/gate-v6.json)):
- **`agent_v6.py`**: 896,882 bytes, SHA-256 `a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913`, the bytes the
  paid judges ran;
- the record names `afafc4476`, the HEAD at the freeze, with the same source bytes as the build commit `fda55bff7`;
- the gate against all public agents: ok.

**Next** (the plan, sections 4 and 5):
- **Once race 55's bodies are public:** v5's readout R3, R4, R9, R12 and R13 and the validator stops. The upload is held
  if a stop rule fires, or if R13a shows V1 in a shape C1 does not cover.
- **Then:** the race-56 readout (drafted, [`preregistration-race56-v6.md`](analysis/race56/preregistration-race56-v6.md)),
  the full fork checks, combined cost projections, and the ledger. The upload is the user's, from about 05:46 UTC on
  December 16.
