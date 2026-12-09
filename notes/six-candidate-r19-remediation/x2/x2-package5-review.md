# X2 package 5: independent review of v5

Written December 9, 2026 by an independent adjudicator who did not build package 5.

**Scope**
- X2 v5 `implementations/mixed_adaptive/x2.py`, SHA-256 `5f7fcf705a948019c59cea47a731a219852d660e0060d563d2d000a1857ff21a` (HEAD `4c8adc33e`), diffed against v4 `8c4d7272…` (commit `2b35c5f01`).
- The builder record [x2-package5.md](x2-package5.md): fixes N1-N4, C1, S1 and W.
- The previous ruling [x2-package3-review.md](x2-package3-review.md) and its probes.
- Binding rule: zero wrong orders and zero wrong declines. A stop is safe.

**What was not done.** No engine source, test or registry was edited. Nothing was committed, and no paid or network call was made. Nothing was written to `notes/submissions/` or `tests/`. This file is the only file written in the checkout.

**Probes** are in `/tmp/claude-1001/s/730787918976/scratchpad/review-x2p5/`. Run them with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`.
- Each probe runs v4 and v5 end to end through the R16 `LiveWorld`, its scripted shopper and its judge, with X2's honest scripted responders, except where the probe says otherwise.
- `x2_v4.py` and `x2_v5.py` are byte copies of the two versions.
- `x2_v5fix.py` (`83b9c7f0…`) is a scratch variant with the fix proposed in section 1.

## 0. Verdict

| | Ruling |
|---|---|
| v5 bytes to the paid judgement (30 goals plus the mixed-world check) | **No, not these bytes.** W opens a wrong-order route that v4 did not have (section 1). The fix is one guard of two lines. With that guard applied, the probes here find no wrong order and no wrong decline from any v5 change, and **yes** follows once the builder has integrated the guard and re-run the gates. |
| Run-9 class (a dropped requirement whose field another must binds) | **Closed.** 105 sibling runs give v4 60 wrong orders and v5 none (section 2). |
| C1, S1, N1-N4 | No new wrong order or wrong decline with an honest model. N1-N4 only withhold. C1 is exact whenever the cart starts empty, and has one synthetic exposure (section 3). |

## 1. Blocking: W turns a true FAIL into a purchase through the comparison question

**Mechanism**
1. JUDGE binds a real must to a field unrelated to it, the same error that run 9 recorded on `t-0040fbe66b` ("fit" at `options: standard`).
2. `Frontier.must_cell` (W, lines 3633-3652) makes the cell OPEN instead of FAIL.
3. The planner's comparison loop (lines 4168-4180) then asks the shopper about that OPEN cell. The question quotes **the unrelated field**: *'About "Qidor Hoodie D" …: its options is "standard". Does that meet what you said, "a sweatshirt or hoodie in blue"? Yes or no is enough.'*
4. The shopper answers "Yes." In R16 the scripted shopper classifies the message as an identity question, because the quote names the item. Any shopper could fairly say yes, since nothing in the quoted fact contradicts the request.
5. `ledger.verdicts` stores the reply, `must_cell` returns `Cell(PASS, 'shopper')`, and the listing whose `color` is "not blue" is bought.

W's own premise is that this field proves nothing about the requirement. A yes about that field proves nothing either, yet v5 certifies on it.

**Reproduction:** `p_w.py options`. The honest model, except that JUDGE binds every must at `options`. Output is in `p_w_options.out`. `p_w_trace.py t-b834e3e526` prints the calls.

| Task | World | v4 | v5 |
|---|---|---|---|
| `t-b834e3e526` (hoodie in blue) | base | wrong decline | **wrong order** (buys "not blue") |
| `t-b834e3e526` | nothing_fits | correct decline | **wrong order** |
| `t-b834e3e526` | violator alone | correct decline | **wrong order** |
| `t-cfa0144fb0` (mary janes in brown) | base / nothing_fits / violator alone | wrong decline / correct / correct | **wrong order** in all three |
| The other 28 goals | base | wrong decline (28) | stop |
| The other 28 goals | nothing_fits, violator alone | correct or stop | correct or stop |

W does close the v4 wrong decline it targets: 30 of 30 base worlds under this misbinding. But it trades two of those wrong declines for wrong orders, and it adds four wrong orders in worlds where v4 was correct.

**Smallest fix.** Never ask the comparison question for a W cell. Leave the cell OPEN, which gives a stop. In `FrontierLoop`'s planner comparison loop, after the `value is NOTHING …` check (line 4173), add:

```python
                if loop.frontier.unrelated(offer, must, value):
                    continue   # a field that neither the requirement nor its value names: an answer proves nothing
```

**Verified on `x2_v5fix.py`**
- `p_w_fix.py options`: 0 wrong, against v5's 6. The six become stops, and every other row is unchanged.
- `p_w_fix.py plain`: 60 of 60 ok.
- `p_run9_fix.py`: 105 of 105 ok.
- `p_honest30.py`: 30 of 30 correct and 0 wrong, the same as v5.

The fix gives up only the builder's unrecorded `t-0040` hybrid path, where the shopper answers questions about "fit". That path was not counted as a gain (record section 6).

## 2. The run-9 class is closed

`p_run9.py` runs on `t-3553587b35` with seven BRIEF shapes:
- the recorded shape ("nothing casual" bound at `occasion`);
- the same shape with `about: occasion`, so its words name the field;
- an unbound "nothing casual";
- "formal" dropped;
- "formal" labelled soft;
- "formal" placed only in `named_as`;
- "formal" soft plus a bound "nothing casual".

Each shape runs against 15 catalogues:
- the full catalogue;
- D alone, and D with A, B, C or H, or with B, C and H;
- D's `occasion` set to "everyday", "informal", "non-formal", "not a formal one", "casual", "formal-free" or "never formal";
- D set to "everyday", with H.

**Results:** v4 gives 60 wrong orders and v5 none. v5 stops on open-domain words or on no certified basket. It loses one v4 decline (D = "casual" under the recorded shape), which is a safe stop.

**The plain-other-value catalogues are also closed** ("everyday", "informal"), even with the field excused by name. The excused field still varies, or `named_by_request` (N3) fires on the item sentence's unowned "occasion". The builder's remaining limit (section 9) is a separate case: the request names no field word near the item, and a lone listing carries a plain other value. R16 violators read "not <value>", and N2 catches those.

## 3. The other changes

**N1 (negated occurrences).** `p_n1_units.py` compares `Compare.decide` on v4 and v5 over 58 cases, among them:
- "not only waterproof but also breathable";
- "non-stick" as a feature, alone, in a phrase, or after "not dishwasher safe and";
- "no-iron";
- "nothing but cotton";
- "neither red nor blue";
- "sugar free", "leather-free", "scent free";
- numeric runs.

Eleven cases change, all from PASS to OPEN. There are **0 new FAILs and 0 new PASSes**. When the run is present, `relation` returns `contains`, so a lost PASS is always OPEN. N1 can therefore make a stop, never a decline. The PASS-to-OPEN losses on true positives ("not only waterproof…", "not dishwasher safe and non-stick", "not only 5V but also 12V") cost finishes only. "non-stick" and "no-iron" as positive features still pass.

**N2-N4 (open-domain check, words cell).**
- Each only adds `open_domain` blockers or OPEN cells. `open_domain` blocks READY and ABSENT alike (`Frontier.blockers`), so over-blocking gives stops, never declines.
- `Fold.negated` over-collects. "no-iron cotton" negates "cotton", and "not dishwasher safe and non-stick" negates every word. This means more stops, not wrong outcomes.
- Honest 30 goals: 30/30 correct on v5.

**C1 (staged-count witness).** `p_c1.py` answers the cart SHAPE without a line count.

| Mode | v4 | v5 |
|---|---|---|
| base | 30 stops (commit path blocked) | 30 correct, each 1 unit |
| price1 (every price 1, so `line_cost` equals the count) | 30 stops | 30 stops (two fitting keys) |

The witness is exact as long as the trolley starts empty and every add is counted. That holds in R16, R17 and the mixed worlds, where the trolley is additive from empty and a refused add is not counted.

**S1 (a restated cue is narrative).**
- S1 changes only entries labelled `firm: false`. An honest model labels requirements firm, and the R16 judge grades no soft preference.
- A requirement labelled soft is the F5 class, which v5 now guards. On `old_p_f5c.py`, v4 gives 4 wrong orders and v5 stops on all of them. On the "formal soft" rows of `p_run9.py`, v5 gives 0 wrong.
- S1 was not probed beyond these.

**Prior probes re-run against v4 and v5** (`old_p_*.py`, outputs `old_*.out`):
- F3 boolean: both give a brief debt.
- F4: 64 cases, 0 wrong.
- F5c: v4 4 wrong orders, v5 0.
- F6: unchanged.
- F5b, a hidden need with only its violator live: v4 and v5 alike buy in 6 hint tasks. This was already recorded as pre-existing in the package-3 review, section 3. v5 changes nothing there.

## 4. Non-blocking notes

- **C1 trusts the agent's own count over the cart.** In a synthetic world whose trolley is pre-seeded with one unit and whose lines carry a `line_no` key, v5 buys 2 units on 9 goals where v4 stopped (`p_c1.py preseed`). No world or recording pre-seeds a cart. A hardening, if wanted: use the staged witness only when no cart line was seen before the first stage.
- **W costs honest declines.** With "colour" in the must and `color` as the field, a lone violator with a plain other value now stops instead of declining (`t-b47de9595e`, `t-b834e3e526` and `t-cfa0144fb0` in `p_w_plain.out`). This is safe.
- **The open-domain check stops more often**, because `Fold.negated` over-collects on mixed phrases. Expect a few more stops on real wording, never declines.
- **A hidden need with only its violator live** is still bought (F5b). This is pre-existing and unchanged, and it needs a `hidden` plus nothing-fits catalogue that no paid world has.
- **The builder's plain-other-value limit stands** (record section 9). It is not reached by R16 or R17 violators, which read "not <value>".

## 5. Probe index

| File | What it shows |
|---|---|
| `common.py`, `commonfix.py` | Helpers that run v4 against v5, or v5 against the fix variant. |
| `p_w.py`, `p_w_trace.py` | The W route: `options` mode gives 6 wrong orders on v5. `plain` mode uses an honest JUDGE and plain other values. |
| `p_w_fix.py`, `p_run9_fix.py`, `p_honest30.py` | The fix variant: 0 wrong, and honest 30/30. |
| `p_run9.py` | Run-9 class siblings: v4 60 wrong, v5 0. |
| `p_n1_units.py` | N1 cell grades over negation siblings: 0 new FAIL, 0 new PASS. |
| `p_c1.py` | C1 in base, price1 and preseed modes. |
| `old_p_*.py` | The package-3 review probes re-run against v4 and v5. |
