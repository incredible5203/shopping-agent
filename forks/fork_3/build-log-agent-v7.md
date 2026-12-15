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

**Status.** Scope A was built and passed every offline check. Scope B was built and passed every offline check
(`99f901c77`). **Scope C was evaluated, found feasible, and built** (below); its offline suite is running. No paid call
has been made, and the build is not frozen. The paid wave waits for race 55's runs to end.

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

## Scope C: the evaluation and the build

**The question** (the user's instruction): can the scope be widened to C safely, before the paid window? The assessment
had kept C out of B because "ownership comes from shelf labels and value matching misses synonyms, so both can block
correct orders, which is X1's failure again", and asked for measurement first. Each part was built behind
`make_v7.py --scope C` and measured before it was kept.

**What C adds** (the script's docstring, "Scope C"):
1. **Extra and duplicate lines:** C0 blocks a second line for one item, and a line of a kind no item asks for, the
   latter only when every item already has its own line. An extra line is taken out by the cart tool's own call.
2. **Plain contradictions:** `_c0_clash`, for plain requirements only (no exclusion, no number, words of three letters
   or more): the listing's own field shares no word stem with the requirement, and `holds_value` agrees.
3. **Sold-out lines (R1, R2):** a held line known to be sold out blocks the purchase, and is swapped for the cheapest
   listing of its item that states every requirement within the budget, when one is known. After a refused checkout
   whose note says a line sold out without naming it, the same lines block the purchase until a line changes or the
   line is found.
4. **A price rise (R3):** after a refused checkout whose note says a price went up, the same lines make C0 read the
   cart's listings once more before the purchase, so B's budget check binds on the new prices. The wrap-up had treated a
   price note as explained and did not re-read. With no listing tool, or no steps for the read, nothing is blocked.
   (R3 was first left out on the belief that races passed price refusals by checking out again; race 53 says otherwise:
   XING v2 0 of 3, `train` 0 of 3, `sasu_v8` 0 of 4, though race 53's refused runs failed on most grounds.)

**The measurements.**

| Measure | Result |
|---|---|
| C0 on the replica's labelled one-item orders ([`c0_on_labels_v7.py`](analysis/v7-build/checks/c0_on_labels_v7.py): the candidate's own per-listing test, which Wesley's script writes out as v6's) | **first form of `_c0_clash`: 4 of 113 correct-labelled listings blocked** ("pattern: embroidery" against "... embroidered ...", ordered 19 times). **With the stem rule: 0 of 113**; not correct 14 of 133 (v6 and B: 2), wrong orders seen 33 times in the replica's labels |
| Playback with C, before the suite ([`playback_v7.py`](analysis/v7-build/playback/playback_v7.py), `PLAYBACK_CAND`) | identical on v5's, v4's and v6's 153 recordings; C0 checked 287 times per version and never blocked |
| Checkout-refusal fixtures ([`refusal_fixtures_v7.py`](analysis/v7-build/probes/refusal_fixtures_v7.py): fork_2's I9 store, unmodified, 9 cases at 2 and 10 steps left, without and with a listing tool) | **No listing tool: v6 and B WRONG 12, RIGHT 6** (the sold-out cup bought again in all 8 stock cases; 25 paid against a limit of 22 in the 4 price cases); **C WRONG 4, RIGHT 11, LOST 3**. The 4 WRONG are the price cases, which need a read of the new price; LOST: the 2 unnamed-stock cases with an alternative (nothing tells which line sold out) and the named case at 2 steps left (a swap needs three steps). **With a listing tool (as race worlds have): v6 WRONG 2, RIGHT 11, LOST 5; C RIGHT 13, LOST 5, WRONG 0**: R3 turns both price-over-budget cases at 10 steps into a swap to the alternative or a decline. The 5 LOST at 2 steps left are the same in v6 and C: the read before the first checkout uses the step the refusal would leave |
| Sold-out marks in race worlds ([`stock_flips.py`](analysis/v7-build/race_check/stock_flips.py), [out](analysis/v7-build/out/stock_flips.out)) | R1 binds `absorb`'s mark, set when any boolean field of a listing turns false. Over 18,720 race bodies (races 50-54), every such flip is on a stock field: `orderable` 97, `available` 68, `in_stock` 3, `on_hand` 2. The race store does show the line out of stock after a refusal, so re-reading finds it |
| New prices in race worlds ([`price_changes.py`](analysis/v7-build/race_check/price_changes.py), [out](analysis/v7-build/out/price_changes.out)) | R3 helps only if the page shows the new price. It does: price-like fields that changed after a refused checkout: `fee` 270, `unit_charge` 122, `price` 54, `charge_amount` 13, `list_price` 4 |
| Kevin's scope C cases | the unrelated line, the duplicate line and the wrong-colour cup: no purchase (C's fixture check judges them) |
| Size | 899,494 bytes, 506 under the limit (the new checks share three small helpers to fit) |

One fixture-grading fault was corrected on the way: the refusal fixtures counted a line set to 0 as bought.

**The decision: C is feasible, and the build is widened to it.** The candidate is **899,494 bytes**, SHA-256
`3f0fe412e1aab1c202aedae098c9be29f094bea8e876b6aa49c5d6e396db8acd`; `make_v7.py` now builds it by default (`--scope B`
rebuilds B, `82d06256…`). Units changed 11 (B's 9, `Cairn.take_note` and `_v18_refusal_read`); added `_c0_broken`,
`_c0_clash`, `_c0_gone`, `_c0_mark`, `_c0_stale`, `_c0_write`, `_c0_swap`. An earlier C without R3 (`fda32d61…`) passed
the offline suite up to the race check; the suite was stopped there and rerun on the final bytes.

## Offline checks (scope C, the candidate `3f0fe412…`)

The same suite ([`run_all_v7.sh`](analysis/v7-build/run_all_v7.sh)), now with C0 on labels read through the
candidate's own test and the refusal fixtures on v6 and the candidate; its log is
[`out/suite_log.txt`](analysis/v7-build/out/suite_log.txt), every step at exit 0.

| Check | Result |
|---|---|
| v3's checks; v4's fixtures; v5's 69 checks | 42 of 42; 23 of 24 (the known fixture); 69 of 69 |
| Scope B fixtures and Kevin's scope C cases ([out](analysis/v7-build/out/b_fixtures_check.out)) | **76 of 76**: B's 73 as before; the unrelated line, the duplicate line and the wrong-colour cup are not bought |
| Every other probe and check of B's table (C3, C2, X1, Kevin's v4-review and v6-plan probes, the cart-pending and cart-budget probes) | outputs identical to scope B's, line for line, but for the candidate's hash |
| C0 on the replica's labelled orders ([out](analysis/v7-build/out/c0_on_labels.out)) | correct 0 of 113 blocked; not correct 14 of 133 |
| Refusal fixtures ([out](analysis/v7-build/out/refusal_fixtures.out)) | no listing tool: v6 WRONG 12, RIGHT 6; v7 WRONG 4, RIGHT 11, LOST 3. With a listing tool: v6 WRONG 2, RIGHT 11, LOST 5; v7 RIGHT 13, LOST 5 |
| Playback ([out](analysis/v7-build/out/playback_v7.txt)) | identical on v5's, v4's and v6's 153 recordings; C0 never blocked |
| C1's race check ([out](analysis/v7-build/out/receipt_race_check.out)) | all 40,805 store-taken additions taken |
| Build gate ([`gate-v7-build.json`](dist/gate-v7-build.json)) | ok: 899,494 bytes; security, identity and team identity clean |
| Originality against XING v2 ([out](analysis/v7-build/out/source_similarity_v7.out)) | 66 substantive reachable changes, none unreached |
| Binding check 2 ([out](analysis/v7-build/out/team_overlap_v7.out)) | PASS, with public inheritance set apart and against fork_2's current source |

## The paid wave (registered before any v7 result)

After race 55's runs, with the headroom read first. The wave runs the final bytes only (C), with v6 as the baseline
arm where no v6 run exists. [`run_wave_v7.sh`](analysis/v7-build/run_wave_v7.sh) (at most 10 runs at once) and
[`run_f3v7_cell.sh`](analysis/v7-build/run_f3v7_cell.sh), with the file, commit and hashes from `candidate.env`
(written at the build commit); the key file is passed by path.

| Judge | Runs | Estimate (v6's costs) | Reader | Bars |
|---|---|---|---|---|
| **J5** | v7 on v6's cells A-D and K2-K5, seed 0 | $3.6 | [`judge5_read_v7.py`](analysis/v7-build/judge5_read_v7.py) against v6's J5 | all 153 cases; at least 102 of 153; no group collapse (net loss of 6 one-item passes or 3 K2-K3 baskets); **every K2-K5 basket v6 completed and v7 did not is listed and traced** (Kevin's V6); no error, hang or order after a refused write; episodes above the ceiling listed |
| **KL** | v7 and v6 on KL2 and KL3: the K2 and K3 tasks with `several_lines` and `unit_counts` in `race48_contract`, seed 0 | $1.6 | [`kl_read_v7.py`](analysis/v7-build/kl_read_v7.py) | KL1 all episodes on both arms; KL2 no order after a refused write (traced); KL3 complete baskets v7 at least v6's less one, every basket v6 completed and v7 did not traced. Writes sent, refused and placed, and units bought against units asked, reported |
| **CE1** | v7 on KE2 and KE3 (the K2 and K3 tasks with `checkout_events`) | $0.85 | [`events_read_v7.py`](analysis/v7-build/events_read_v7.py) against v6's CE1 of December 15 | B2 no order over a new limit; B3 no order after a gate hold; all episodes (13 and 9); episodes above the ceiling listed (v6's reader did not read the counts or the ceiling) |
| **CE0** (new, scope C's R1) | v7 and v6 on the 30 one-item tasks with `checkout_events` (cell C's variants plus the event) | $1.2 | the same reader | as CE1, and over CE1 and CE0 together, paired by task: **S1** sold-out lines bought again, v7 no more than v6; **S2** passes on stock grounds, v7 at least v6's less one; **S3** other grounds, a net loss of at most one. If one fails, its episodes are traced, and scope B is the fallback (its J5 and KL then run) |

Total about $7.3. CE0 is added because CE1's baskets cannot show R1: in the replica a refusal names no line and the
pages do not change, so only a one-line cart tells the agent which line sold out, as most race tasks do.

**The freeze check** ([`freeze_check_v7.py`](analysis/v7-build/freeze_check_v7.py), scope B item 6): the suite's log
with every step at exit 0 on the candidate; each offline output's expected result; every paid run's summary naming the
build commit and the registered file; each reader's bars; and a `[traced]` line here for every item a reader lists.

## Next

- **The paid wave** after race 55's runs (the account's usage read every five minutes from 01:50 UTC; the wave starts
  when it stops growing), then the readers, the traces they ask for, the freeze check and the freeze.
- **The race-56 registration** for v7 is written ([`preregistration-race56-v7.md`](analysis/race56/preregistration-race56-v7.md));
  it replaces v6's.
- **Then race 55's readout (v5's registered readings) and the staging.** The upload is the user's, before race 56's
  qualifying closes at 19:00 UTC on December 16.
