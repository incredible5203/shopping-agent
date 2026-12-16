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

**Status on December 16.** Scope C failed two registered checkout event checks, S2 and S3. The
approved fallback is scope B from `99f901c77`. B met the registered J5 and KL criteria.
It overbought a sweater on one failed KL3 task. Hold the upload for review. The scope C registration and results remain below.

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

## Sequence registered before the paid wave

- **The paid wave** after race 55's runs (the account's usage read every five minutes from 01:50 UTC; the wave starts
  when it stops growing), then the readers, the traces they ask for, the freeze check and the freeze.
- **The race-56 registration** for v7 is written ([`preregistration-race56-v7.md`](analysis/race56/preregistration-race56-v7.md));
  it replaces v6's.
- **Then race 55's readout (v5's registered readings) and the staging.** The upload is the user's, before race 56's
  qualifying closes at 19:00 UTC on December 16.

## Scope C evaluation · December 16

The runner verified the registered artifacts and the v6 baseline. Race 55 finished at 01:26:39 UTC.
Account usage was steady at 01:50, 01:55 and 02:00 UTC. The wave started at 02:00 UTC with a maximum
of ten concurrent runs, one worker per run. The records are in
`/work/_tensor/oro/local-runs/anthony-2026-12-16/f3v7`. The historical v6 J5 and CE1 records are in
`/work/_tensor/oro/local-runs/anthony-2026-12-15/f3v6-j5`.

### J5

v7 completed **109 of 153** (94 single items and 15 baskets), above the 102 threshold.
v6 completed 108 (93 and 15). The paired gains and losses were 9 and 8 on single items, 1 and 3
on K2–K3 and 2 and 0 on K4–K5. Three single items were unjudged. No group crossed the loss threshold.
The difference of one case on one seed does not establish an improvement.

For every lost basket, [offline playback](analysis/v7-build/checks/trace_baskets.py) reproduced each
version's own recording. With either recording held fixed, the other version made identical requests,
took the same store actions and produced the same order and verdict. Neither version's C0 blocked a purchase
on these traces. This isolates differences in the recorded model outputs on these three cases.

- [traced] K2 t-0040fbe66b+t-108fbf1075. Both bought the correct router. The same planning request at
  call 4 ranked pack type first for v6 and flavor first for v7. After a pacing reply, v6 learned “single”
  at step 21 and bought `p-2a560c6c65f8`. v7 asked about flavor, learned no preference and ordered the
  cheaper multipack `p-8a5f3dd600fd` at step 39. The cola failed with `needs_not_found`.
- [traced] K2 t-2f74bb051d+t-3254025544. Both bought the correct sneakers. Neither learned the can
  requirement. Both colas list cans. v6 bought `p-69b1d52e8e6e` with explicit single pack type. v7 saw
  it in search at step 10, never opened it and at step 26 bought `p-49ac068a9d5b`. This cheaper option
  lists pack size 1 but lacks pack type. The empirical label is `request_not_met`. The exact reason is unknown.
- [traced] K2 t-4c419a2ae3+t-52bddabbe7. Both bought the correct TV. v6 asked about shirt style first,
  learned “basic” and bought `p-9d7e80858d7c`. v7 saw that shirt at steps 1, 11 and 14. It asked about
  pattern and TV energy first. Its last question combined style and sleeves and drew a pacing reply.
  It ordered `p-0c1c16301837` at step 25, with no style field. The shirt failed with `request_not_met`.

Two responses ended with `IncompleteRead` on task `t-19e695ad40`, A call 11 and D call 14. Both episodes
continued and finished without an episode error. A passed and D failed with `request_not_met`. The effect
of either interrupted response is unknown. The [runner](../../notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py#L178)
charges the full reservation to its run limit on a transport error. Those reservations ($0.0749545 and
$0.0937425) account for the difference between the run summaries and reported model charges to rounding.
They are included in runner spend. Actual provider charges for those two calls are unknown.

### KL

All 22 matched baskets per version ran. v7 completed 11 (7 of 13 and 4 of 9) versus v6's 8 (5 and 3).
v7 met 40 goals versus 36. It purchased 64 of 64 units and recorded no wrong quantity, extra line or
refused cart write. Neither arm had an opportunity to test an order after a refused write here.
The raw receipt audit and synthetic refusals cover different evidence.

- [traced] KL2 t-cfa0144fb0+t-dea5de2a48. Both purchased two units of the same correct jam. The task
  asks for brown Mary Janes and excludes leather. v6 bought `p-97eb98e713a9`, which also appeared in
  v7's first search. v7 ordered `p-15adabe81084` at step 44. Its detail at step 43 gives material PU
  and a PU leather filter, with brown in the option. The empirical label is `request_not_met`. The label
  cannot establish which field caused the rejection. Both versions reproduced either recording with
  identical actions and no C0 block. No KL3 basket passed only on v6.

### Checkout events on baskets (CE1)

v7 passed 5 of 22 and v6 passed 8. The following three pairs account for the difference. With the same
recorded model replies, both versions reproduced the orders on each of the six recordings.

- [traced] KE2 t-4c419a2ae3+t-52bddabbe7. As in J5, v7 missed the shirt's basic style. Both reread
  and repurchased their original lines after the collar constraint was dropped.
- [traced] KE2 t-9bcd8e8a37+t-9dd842ad5e. The original shirt and boots were identical. The stock
  message named neither. v6 replaced the sold shirt. v7 replaced the boots at steps 31–32 and bought
  the sold shirt at step 35. Blocking the unchanged basket alone cannot identify the unavailable line.
- [traced] KE3 t-32cbbe307e+t-3553587b35+t-38edeb49f9. Both selected the same three lines and read
  the material change as applying to items one and three. v6 retained all three. v7 chose cheaper
  replacements at steps 83–86. The replica still scored both against the original materials.

Stock refusals occurred nine times per version, with eight common exposures. Two mismatched pairs failed
in both arms. In KE2 `t-38edeb49f9+t-4818b794cc`, v6 bought the unavailable dining set again. v7 removed
the dress and declined before checkout. In KE3 `t-a38af7fbd2+t-a9bf915ffc+t-cfa0144fb0`, v6 declined
with an empty basket. v7 received a stock refusal, blocked the unchanged basket and declined after checking
alternatives. These different exposures matter when interpreting sold-line counts.

### Single-item checkout events (CE0)

C passed 18 of 30 against 19 for v6. All 16 nonstock pairs had the same pass flags. On 14 stock
refusals C passed 8 and v6 passed 9. Neither version repurchased a sold line in CE0.

- [traced] CE0 t-3254025544. Both stores rejected the same 18-cent cola, `p-49ac068a9d5b`. v6
  removed it and compared four products. Its 59-cent single can, `p-69b1d52e8e6e`, passed at step 19.
  C learned that the shopper wanted a can. It removed the sold line and inspected and bought
  `p-f7a3ce088ba4` at step 23. This 71-cent can also says single and fits the 126-cent limit. The
  replica had no empirical label or validated rule for that replacement. An unjudged item costs a pass.
- [traced] CE0 t-0040fbe66b. Neither passed. The store rejected the same router, `p-7aa5c0f82559`.
  v6 declined at step 34. The shopper wanted “wireless n” for network.
  C accepted a product showing “wireless n” under network band and “2.4g” under network.
  The model's final review objected and it asked to decline. The ending logic replaced the line at
  steps 35–36 and ordered `p-65fd1b4e012b` at step 37. v6 did the same on C's recorded responses.
  This is a separate issue to investigate in the ending logic.

### Scope C decision

The [registered event report](analysis/v7-build/out/events_read_v7.out) pairs all 52 tasks. C passed
23 against 27 for v6. There was no purchase above a new limit or after a gate hold. B2 and B3 passed.

| Bar | Result | Decision |
|---|---|---|
| S1, repurchases of sold lines | 7 for C and 7 for v6, all in CE1 | Pass |
| S2, pass count on C's 23 stock pairs | 9 for C and 11 for v6. The lost passes were the KE2 shirt and the CE0 cola. | Fail, minimum 10 |
| S3, remaining 29 pairs | 0 gains and 2 losses, the KE2 collar and KE3 material changes | Fail, at most one net loss |

[Playback](analysis/v7-build/out/trace_events.out) reproduced all 104 original event recordings.
Switching implementations kept the actions and outcomes identical on 100, including both recordings
of each of the four lost passes. Two KE3 recordings needed an extra model call on C and playback
stopped there. The other two differences were the unequal stock exposures described above. These
observations do not establish that the C changes caused the losses. The [freeze check](analysis/v7-build/out/freeze_check_c.out)
failed as registered. **Exclude C and evaluate B.**

The [independent audit](analysis/v7-build/out/audit_wave.out) verified 26 cells, including ten historical
v6 cells. The four review flags were the two interrupted calls and their two accounting differences
explained under J5. Of 3,878 new calls, 3,876 reported charges totaling $7.502492. The run summaries
include both reservations and total **$7.671190** for 279 new episodes. No run hit its dollar limit.
Three C episodes exceeded $0.048856 after the last call, K2 ($0.050509), K5 ($0.052655) and KL3
($0.049165). The audit lists their full IDs and the four v6 cases. Playback verified that each
last call fit at admission and its actual charge exceeded its estimate.

The [J5 report](analysis/v7-build/out/judge5_read_v7.out), [KL report](analysis/v7-build/out/kl_read_v7.out)
and [basket playback](analysis/v7-build/out/trace_baskets.out) refer to C. Run the scripts below from
`private/oro` against the saved records. The audit returns 1 for the recorded manual review flags.

```bash
D=forks/fork_3/analysis/v7-build
python3 -I -B "$D/checks/audit_wave.py"
python3 -I -B "$D/checks/trace_baskets.py"
python3 -I -B "$D/checks/trace_baskets.py" --events
```

## Scope B evaluation · December 16

The runner reproduced the S2 and S3 failures from the completed C data before starting at 02:50:30 UTC.
It used the original B commit `99f901c7723dcd7f43a7be5c23a94f64cfd9dcce` for J5 and KL, seed 0.
The combined limits for the ten new cells are $7.80. All v6 comparisons reuse existing records.
The fallback has no paid CE0 or CE1 arm. C's outcomes cannot be attributed to B.

A separate rebuild with `make_v7.py --scope B --out PATH` reproduced the 895,199 bytes from that commit.
The [scope B verifier](analysis/v7-build/checks/check_scope_b.py) checks the original outputs at that
commit and the [35-step log](analysis/v7-build/out/scope-b/suite_log.txt). It reruns both registered
readers and checks the raw evidence for both versions. It requires separate traces here for B's losses,
even when C lost the same basket. B passed all 73 scope fixtures and reproduced 459 of 459 recordings.
The v4 A2 fixture exception is unchanged. The [race registration](analysis/race56/preregistration-race56-v7.md)
identifies the inapplicable scope C predictions and retains all readings and stop rules.

- [traced] K2 t-0040fbe66b+t-108fbf1075. Both bought the correct router and ordered at step 52.
  The second question bundled two properties and the shopper asked for one at a time. v6 followed up
  on pack type, learned “single” and bought `p-2a560c6c65f8`. B followed up on flavor, heard no
  preference, then bought the cheaper multipack `p-8a5f3dd600fd`. The cola failed with `needs_not_found`.
- [traced] K4 t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48. Both purchased the other three
  items correctly. v6 replaced the Mary Janes `p-15adabe81084` with `p-97eb98e713a9` at steps 56–57.
  B had the passing pair at step 74, removed it at 87, tried another pair and added `p-15adabe81084` at 90.
  Its checkout reviewer objected to “PU leather” and “Soft Leather Shoes” on call 18. The objection
  was an advisory `ok: false` response without a suggested replacement. The registered gate looks for
  a separate `hold`. The shopper excluded leather. B's exclusion logic allows qualified imitations.
  After rereading the listing at 106, the agent ordered at 112. The shoe label was `request_not_met`.
  The label does not identify which field was decisive.

[Playback](analysis/v7-build/out/scope-b/trace_baskets.out) reproduced all four native recordings.
For each one, the other implementation repeated the same actions, orders and verdicts. Neither
implementation made a C0 block. No K3, K5, KL2 or KL3 basket passed only in v6.

### KL and a known overpurchase

B completed 12 of 22 baskets, against 8 for v6. All eight of v6's passes were retained.
B met 40 of 53 goals, against 36. All 38 multi-line writes were accepted. No refused write
was available to test the order-after-refusal check. The registered KL bars passed.

**B bought 65 units against 64 requested.** The registered reader sums the verdicts' `units_asked`.
A result of `several lines` omits this field, so the reader shows 31 asked for KL3. A decline
also omits the units from v6's KL2. The replica's task definitions give 32 units for each cell.
B bought 32 and 33. v6 bought 29 and 32.

- [traced] KL3 t-a38af7fbd2+t-a9bf915ffc+t-cfa0144fb0. The shopper asked for three things.
  The initial plan counted a repeated reference to one regular-fit sweater twice and set
  `budget` to null. The agent sought four lines. At step 84 it added a second sweater,
  `p-63e6427d5c1c`, alongside `p-150ab7d1f288`. The two prices were 8,999 and 3,719 cents,
  **1,743 cents over the sweater's 10,975-cent limit** in total. The limit applied to the sweater.
  The last model review compared it with the entire basket. Both the line checker and the review
  raised objections, but the final gate allowed checkout. C0 had no parsed budget to enforce
  and B lacks C's duplicate-line check. Step 93 bought four lines for 13,971 cents.
  All seven writes were accepted. The task also failed in the independent v6 and C runs.

[Replaying B's responses](analysis/v7-build/checks/compare_kl.py) on all 22 KL tasks
[reproduced](analysis/v7-build/out/scope-b/compare_kl.out) the same behavior on v6. C agreed
on 21. On the duplicate it followed B for 92 steps, then blocked the purchase and declined.
This is evidence for a narrower duplicate check in a future build. The registered fallback
does not mix in C code. The overpurchase is a reason to hold off on upload even if B clears
the registered build checks.

### J5 and the fallback decision

[J5](analysis/v7-build/out/scope-b/judge5_read_v7.out) scored **106 of 153** (90 of 120 single items
and 16 of 33 baskets) against v6's 108 (93 and 15). Single items gained 6 passes and lost 9, with
9 unjudged. K2–K3 gained 2 and lost 1. K4–K5 gained 1 and lost 1. The raw report requires traces
for the two losses. Both are above. Together with [KL](analysis/v7-build/out/scope-b/kl_read_v7.out),
the results meet the registered fallback criteria. A single seed cannot establish an improvement.

The [verification report](analysis/v7-build/out/scope-b/check_scope_b.out) covers 20 paired cells,
including reused v6 baselines. There was no episode error, hang, refused run-limit reservation,
gate hold followed by an order, or order after a refused write. Two B episodes finished above
$0.048856. In K2 the last call took the cost from $0.027925 to $0.049162. In K4 it took the cost
from $0.029985 to $0.054986. Replay verified that each $0.018800 estimate fit at admission.
All 2,212 B calls returned reported charges. The ten new runs totaled **$4.339024**. The C and B
run summaries together total **$12.010214** for 454 new episodes. Reported charges total $11.841517.
The two interrupted C calls explain the remaining uncertainty.

**Use the tested B bytes for v7.** The working and distribution files match the original B commit.
The old `candidate.env`, `dist/gate-v7-build.json`, generic paid reports and `freeze_check_v7.py`
still document C. Use the B-specific verification below from `private/oro`. The two replay scripts
are offline. The final gate and version record must refer to B.

```bash
D=forks/fork_3/analysis/v7-build
B=/work/_tensor/oro/local-runs/anthony-2026-12-16/f3v7b
python3 -I -B "$D/checks/trace_baskets.py" --scope-b
python3 -I -B "$D/checks/compare_kl.py"
python3 -I -B "$D/checks/check_scope_b.py" "$B"
```

## Freeze · December 16, 03:23 UTC

[Version 7](agent_v7.py) is scope B. The [version record](agent_v7.json) names `c9422c400`.
The [final gate](dist/gate-v7.json) completed 390 comparisons and passed. We verified the
895,199 bytes against the original B source, the staged evaluation files and the independent rebuild.
SHA-256 is `82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a`.
The scope B verifier gave the same result before and after the freeze. This is a local version record.
An upload remains on hold.

### Frozen artifact checks

The [source comparison](analysis/v7-build/out/scope-b/source_similarity_v7.out) against XING v2 found
769 reachable functions, 38 with changed logic and 20 added. All 58 substantive changes were reachable.
The reachable structural Jaccard was 0.8897.

The [raw team check](analysis/v7-build/out/scope-b/team_check_v7.json) compared 56 versions without a
row error. It returns `ok: false` because it counts inherited code and prompts. Its maximum structural
Jaccard was 0.079076. Under the [public inheritance check](analysis/v7-build/out/scope-b/team_overlap_public.out),
no shared normalized function or long prompt paragraph remained outside the public archive. The
[additional check](analysis/v7-build/out/scope-b/team_overlap_extra.out) found the same for the working
forks and the separate fork_2 preparation file. Binding check 2 passed.

The [recorded ridge history](analysis/v7-build/out/scope-b/ridge_metrics_b.json) uses the hashes in
the [local checker](analysis/v7-build/checks/ridge_metrics_b.py). Across the two M0 and two X0 versions
on the other hotkeys, reachable structural Jaccard ranged from 0.0085 to 0.0110. The prompt Jaccard,
identical normalized function count and shared long prompt count were zero for all four.
This is a historical comparison. No live wallet inventory, registration, provider, cooldown or
`can_submit` check is claimed. The existing line is `me` on `ridge/hot1`. The user controls the upload.
