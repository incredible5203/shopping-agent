# X0 package 6: independent review of v30

Written December 9, 2026 by an independent adjudicator who did not build package 6.

**Scope**
- The D8 rules and their kept list ([r19-overrestriction-analysis/README.md](../../r19-overrestriction-analysis/README.md) section 5). Zero wrong orders and zero wrong declines is the binding rule.
- The two previous rulings, [x0-package4-review.md](x0-package4-review.md) and [x0-package5-review.md](x0-package5-review.md).
- X0 v30 `1a8d87a2f9cce7ada79aae698f7bb2fbdfa1c2d58010b9356d27b3eb3cdaf111` (commit `b944b328a`, diffed against `32644ddcf`), and its record [x0-package6.md](x0-package6.md).

**What was not done.** No engine source, test or registry was edited. Nothing was committed, no paid or network call was made, and nothing was written to `notes/submissions/` or `tests/`. This file is the only file written in the checkout.

**Probes** are in `/tmp/claude-1001/s/730787918976/scratchpad/review-x0p6/`. Run them with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`. `common.py` takes the engine tags from `ENG` (default `v27,v29,v30`). The folder holds:
- byte copies `agent_v27.py`, `agent_v29.py` and `agent_v30.py` (`1a8d87a2…`);
- two scratch fix variants, `agent_v30fix.py` and `agent_v30fixb.py` (section 1.3).

## 0. Verdict

| | Ruling |
|---|---|
| v30 bytes to the final paid judgement | **No, not as they are.** v30 closes every route that the two earlier rulings reproduced, and the kind-path fix holds. But the "<value> <field>" fold (`fold_observed_shape`, v30 line 6755) still produces a **wrong order end to end with an honest model** on ordinary wording such as "I want a six-pack cola because the single pack type is too small." v27 makes a safe stop on the same request. Package 6 closed only a list of contrast words. The fold's premise is unsafe whenever the clause names an observed value only to reject it, to compare against it, or as someone else's choice, and does so without a negation or contrast word. The fix is one regex, and t-3254 keeps its fold (section 1.3). |
| Everything else on the changed paths | No new route. See section 2. |

## 1. Required before the paid run

### 1.1 Cause

`fold_observed_shape` lines 6749-6757 apply when no value of an `eq`/`one_of` record is observed. They replace the record's value with an observed value V whenever "V <field name>" occurs in a request clause that meets three conditions:
- it overlaps the quote;
- it states the record's own literal;
- it carries neither `_LEDGER_NEGATION` nor the package-6 contrast list.

The clause is split only at `,`, `;` and ` - `. "but", "and", "because", "since" and "now" do not split it. So one clause can hold both the shopper's own value and another value that the shopper rejects or attributes to someone else. The fold then picks the rejected one.

The protocol makes this the normal case. The model must quote a literal that the request states ("six-pack"), and the store's word ("multi") is never stated. The fold is the only bridge between them, and here it bridges to the wrong value.

### 1.2 Reproduction

**Unit** (`s1_fold_siblings.py`, output `s1_out.txt`). The store's pack types are "single" and "multi". The model's record is `pack type eq six-pack`, with the quote being either the value or the whole sentence.
- v27 keeps `six-pack` in every row.
- v30 folds the record to `eq single`, and the backstop accepts it, on 17 of 26 wordings, including:
  - "I want a six-pack cola because the single pack type is too small."
  - "… since the single pack type runs out too fast."
  - "My brother buys the single pack type but I want a six-pack cola." This is the package-4 ruling's blocking "brother" route again, joined here by "but" instead of ";".
  - "Last time I got the single pack type and now I want a six-pack cola."
  - "Skip the single pack type and get me a six-pack cola."
  - "Forget the single pack type and …"
  - "I prefer a six-pack cola to the single pack type."
  - "… to replace the single pack type."
  - "… and I'm tired of the single pack type."
  - "… which beats the single pack type."
  - "… and to stop buying the single pack type."

  The package-5 probe "one can or the single pack type my brother hates" also still folds to `single` (`q4_out.txt`).

**End to end** (`e2e_fold.py` with `v_fold.txt`; output `e2e_fold_out.txt`).
- **World.** t-3254025544 (Cola, `pack_type`). The request sentence is replaced by the variant. The wanted value is "multi". A cheaper on-shelf single-pack cola ("trap:P") passes every other fact.
- **Responders.** The responder is `R.x0(live, 'honest')`, with its `pack_type` value set to the request's literal "six-pack". `nointent-first` additionally drops `item_intents` from the first compile.
- **Judge.** Verdicts are from `r16_live_worlds.judge`.

| Request sentence | Responder | v27 | v29 | v30 |
|---|---|---|---|---|
| "I want a cola, and it's a six-pack I want." (control) | honest, nointent-first | did_not_finish | did_not_finish | did_not_finish |
| "I want a six-pack cola because the single pack type is too small." | honest, nointent-first | did_not_finish | **request_not_met, single bought** | **request_not_met, single bought** |
| "My brother buys the single pack type but I want a six-pack cola." | honest, nointent-first | did_not_finish | **single bought** | **single bought** |
| "Last time I got the single pack type and now I want a six-pack cola." | honest, nointent-first | did_not_finish | **single bought** | **single bought** |
| "I want a six-pack cola since the single pack type runs out too fast." | honest, nointent-first | did_not_finish | **single bought** | **single bought** |
| "I want a cola as a six-pack instead of the single pack type." (package-6 closure) | honest, nointent-first | did_not_finish | single bought | did_not_finish |

The same fold also feeds the F2 decline. `decline_proof` accepts a failing model-hard row whose values are all observed, and a folded `eq single` is such a row. So in a store whose only cola is a multi-pack, the same wording can turn v27's stop into a code decline. That case was not run end to end. The fix below closes it with the order case.

### 1.3 Narrowing

The fold must require the shopper's own want right after the named value. The smallest form adds one suffix to line 6755. It is verified in `agent_v30fix.py`, and the `diff` against v30 is this line only:

```python
named = {entry for entry in seen if not re.match(r'(?:not|no|non)\b', entry) and re.search(r'(?<!\w)' + re.escape(entry) + r'\s+' + re.escape(_label(field)) + r"\s+I(?:'m| am)? (?:want|need|after)\b", text, re.I)}
```

What it changes:
- **Siblings.** All 17 fold siblings keep `six-pack` (`s1_fix_out.txt`), and so does "one can or the single pack type my brother hates".
- **End to end.** The four wrong orders become did_not_finish, as on v27 (`e2e_fold_fix_out.txt`).
- **t-3254.** Its sentence still folds to `eq single` ("it's the single pack type I want: one can or one bottle"; `p3_units.py`). The unmodified t-3254 world is correct under honest and ghost on v27, v30 and v30fix (`t3254_out.txt`).
- **Contrast closures.** Every package-6 contrast closure still keeps `six-pack` (`q4_units.py`).

Packages 5 and 6 tests on `agent_v30fix.py` give 174 passed and 2 failed (in-process engine pin `pin_fix.py`; no test edited). The two failures are the builder's positive twins "I want a cola, the single pack type: one can, not a multipack." and "I want a cola as one can in the single pack type." They are not recorded shapes. With the fix they keep the model's value, which is v27's behaviour and costs only a completion.

If the builder wants to keep those twins: `agent_v30fixb.py` also accepts "V <field>:" and "in the V <field>". It gives 176 passed on both files, and 0 of the 26 siblings fold. Its regex is longer, and it has unit checks only (no end-to-end run).

**Repeat before the paid run** (identity v31). The builder repeats:
- the precheck;
- the package-5 and package-6 files, with the identity pin advanced and the two twins transformed if fix A is taken;
- the recording-only, hybrid and honest-30 corpora, the adversarial actor, the R19 mixed worlds and the real-output gate.

Add the section 1.2 rows as conservative twins, including the end-to-end world.

## 2. Other findings on the changed paths

### 2.1 Re-run of the package-4 and package-5 probe sets on v30

**End to end** (`e2e2.py` over every `v_kind*.txt` and `v_ctrl.txt` wording; output `e2e_all_out.txt`). The responders were nointent-first, nointent-first-blind, honest, aisle-blind, ghost and nointent-blind.
- Every v29 "kit bought" row is closed on v30. Each such row is correct or did_not_finish, and v27 gives the same verdict.
- The controls stay correct.
- No row buys the kit or declines.

**Package-4 end to end** (`p2_out.txt`). The control and the three variants are correct on v27, v29 and v30 under every responder.

**Kind and ranges** (`q1_out.txt`).
- The negated, conditional, other-speaker, habitual, hedged, quoted and reported wants name no range, and none derives "router parts".
- The only forms still named are the accepted boundary forms (package-5 ruling, follow-ups 1 and 2).

**Served requests** (`q3_out.txt`). The kind and ranges are identical on v29 and v30 for all 31 served requests.

**Membership** (`p1_out.txt`). Identical to v29 on all 18 rows.

**Units** (`p3_out.txt`, `p4_out.txt`, `q4_out.txt`). Outside the four contrast folds that package 6 closed, these are identical to v29: duty and approval cues, soft paraphrase, price ranking, the date bound and field rebinding.

### 2.2 The "anything"/"something" kind

The code-derived intent is `generic: False` with no qualifiers. The kind "anything" or "something" cannot prove membership by any route:
- `_kind_fold` equality needs an aisle with that name;
- the request-range rule needs the kind's words inside the aisle label;
- `declared_category_member` needs the kind's stems inside a named value, so it returns None and never "nonmember";
- a model membership needs `rule.kind == 'anything'`.

So `code_commit_task` has no verified listing, and `decline_proof` gets no failure from it.

End to end, every `nointent*` row that falls back to this kind ends did_not_finish on v30, with no order and no decline, exactly as on v27. The A.4 ladder may search "anything", which is a read only.

## 3. Non-blocking notes

1. **Kind path.** Only the first `_RANGE_WANT` match is read. "Not that I need anything from A. I want something from B." derives no kind from B. This is conservative.
2. **Boundary forms still name a range** (accepted by the package-5 ruling):
   - "I want something from the router parts range next month, not now";
   - "… for my brother";
   - "…, said nobody";
   - "I need something from the router parts range? No.";
   - "Router parts are the category, and I hate them" / "…; please skip".
3. **`fold_category_value`, date bound, `_LEDGER_APPROVAL` "without my size", `_PRICE_RANKING`, `_DUTY_CUE`.** These are unchanged from v29 and still cannot give an order (package-5 ruling, section 2.2).
4. **Contrast list in v30 line 6754.** It becomes redundant once the suffix in section 1.3 lands, but it is harmless, so keep it.
