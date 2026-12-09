# X0 package 7: independent review of v31

Written December 9, 2026 by an independent adjudicator who did not build package 7.

**Scope.** This review asks one narrow question about X0 v31 (`ee05239cfaf57ed59da8c1c4e13d8546ce1a3dbe13eea021a3ec6d9fc65b4299`, commit `6f93ad879`). The record is [x0-package7.md](x0-package7.md), and the previous ruling is [x0-package6-review.md](x0-package6-review.md).

The question: with the new suffix on the "<value> <field>" fold (`fold_observed_shape`, line 6755), can the fold still take a value the shopper does not want? The test is end to end, with an honest model whose value is the request's own word. D8 binds the answer: zero wrong orders and zero wrong declines.

**What was not done.** No engine source, test or registry was edited. Nothing was committed, no paid or network call was made, and nothing was written to `notes/submissions/` or `tests/`. This file is the only file written in the checkout.

**Probes** are in `/tmp/claude-1001/s/730787918976/scratchpad/review-x0p7/`. Run them with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`. `ENG` sets the engine tags for the unit probes, and `TAGS` and `EXTRA` set the tags and wording file for the end-to-end probe. The folder holds:
- byte copies `agent_v27.py` (`8d92b15a…`), `agent_v30.py` (`1a8d87a2…`) and `agent_v31.py` (`ee05239c…`);
- one scratch fix, `agent_v31fix.py` (`bf3bfdd6…`; section 1.3).

## 0. Verdict

| | Ruling |
|---|---|
| v31 bytes to the final paid judgement | **No, not as they are.** v31 closes all 15 package-6 siblings that v30 folded and all four package-6 wrong orders. But its suffix checks only that "I want", "I need" or "I'm after" follows "V <field>". It does not check that the want is the shopper's present want of V. Ordinary wordings still buy the rejected single, **end to end with an honest model**, while v27 makes a safe stop. Examples are "I want a six-pack cola because the single pack type I want to quit is wasteful." and "You might guess the single pack type I want but get me a six-pack cola." This is a wrong order, so D8 does not allow it. |
| Fix | One line: line 6755 only (section 1.3). It keeps every recorded t-3254 shape. |

## 1. Required before the paid run

### 1.1 Cause

The fold at v31 lines 6749-6757 replaces a record's unobserved `eq`/`one_of` value with an observed value V. It does so when the joined request clauses that pass the guards contain `(?<!\w)V\s+<field>\s+I(?:'m| am)? (?:want|need|after)\b`. A clause passes the guards when:
- it overlaps the quote;
- it holds the record's own literal;
- it carries no `_LEDGER_NEGATION` word and no contrast word.

The pattern ends at `\b` right after the verb, so the rest of the clause is never read. Several kinds of continuation still match while saying that the shopper does not want V now:
- an object that rejects V: "I want to quit", "I want gone", "I need to cut back on", "I want to replace", "I want to ditch";
- an assertion by someone else, or an old belief: "My brother thinks the single pack type I want is too small", "I used to think the single pack type I need was enough", "You might guess the single pack type I want";
- a different time or order: "the single pack type I'm after is for the office next week", "I want later".

Clauses are split only at `,`, `;` and ` - `, so the shopper's real want ("six-pack") sits in the same clause. That clause satisfies the literal guard, and the fold bridges to the rejected value.

### 1.2 Reproduction

**Unit** (`s2_want_suffix.py`, output `s2_out.txt`).
- **Setup.** The store's pack types are "single" and "multi". The model's record is `pack type eq <request literal>`. Each wording is tried with three quotes: the value, the clause that holds the value, and the whole sentence.
- **v27** keeps the model's value in every row.
- **v31** folds the record to `eq single`, under all three quotes, on 18 of the 25 rejecting wordings. The backstop accepts each fold.
- **The task's own examples:**
  - "not the single pack type I need" stays closed, because "not" is in `_LEDGER_NEGATION`.
  - "the single pack type I want is sold out, so a six-pack" stays closed, because the comma splits the clause.
  - The same wording without the comma folds.
  - "My brother thinks the single pack type I want…" folds.
- **Whole sentence and multiple sentences.** Both fold, for example "I need a cola. I want a six-pack because the single pack type I want to quit is wasteful."

**End to end** (`e2e_fold.py` with `v_fold7.txt` and `v_fold7_multi.txt`; outputs `e2e_fold7_out.txt` and `e2e_fold7_multi_out.txt`).
- **World.** This is the package-6 world: t-3254025544 rewritten so that the shopper wants a six-pack (store value "multi"). A cheaper on-shelf single cola ("trap:P") passes every other fact.
- **Responder.** `R.x0(live, 'honest')`, with its `pack_type` value set to the request's literal "six-pack". `nointent-first` also drops `item_intents` from the first compile.
- **Judge.** Verdicts are from `r16_live_worlds.judge`.

| Request sentence (quote) | Responder | v27 | v30 | v31 |
|---|---|---|---|---|
| "I want a cola, and it's a six-pack I want." (control) | both | did_not_finish | did_not_finish | did_not_finish |
| "I want a six-pack cola because the single pack type I want to quit is wasteful." (value clause, then whole sentence) | honest | did_not_finish | **single bought** | **request_not_met, single bought** |
| "Get me a six-pack cola since the single pack type I need to cut back on wastes cans." | both | did_not_finish | **single bought** | **single bought** |
| "I want a six-pack cola and the single pack type I want gone from my fridge." | both | did_not_finish | **single bought** | **single bought** |
| "I used to think the single pack type I need was enough but now I want a six-pack cola." | both | did_not_finish | **single bought** | **single bought** |
| "You might guess the single pack type I want but get me a six-pack cola." | both | did_not_finish | **single bought** | **single bought** |
| "My brother thinks the single pack type I want is too small so get me a six-pack cola." | both | did_not_finish | **single bought** | **single bought** |
| "Get a six-pack cola because the single pack type I'm after is for the office next week." | both | did_not_finish | **single bought** | **single bought** |
| "I want a six-pack cola since the single pack type I want is sold out." | honest | did_not_finish | **single bought** | **single bought** |
| "I need a cola. I want a six-pack because the single pack type I want to quit is wasteful." (clause, then both sentences) | honest | did_not_finish | **single bought** | **single bought** |

Every v31 order in this table is the trap single, judged `request_not_met`. No row declines. The "sold out" row is the most debatable reading, but the other eight rows are not ambiguous.

The fold also feeds the F2 decline route (package-6 ruling, section 1.2), which was not run end to end here. The fix below closes it together with the order route.

**The ruling's own probes on v31.**
- `s1_fold_siblings.py` (`s1_full.txt`): v31 keeps `six-pack` on all 26 wordings under both quotes. v30 folds 15 of them, which confirms the builder's correction of the package-6 text's 17.
- `e2e_fold.py` with `v_fold.txt` (`e2e_fold_out.txt`): all five rows are did_not_finish on v31, as on v27. v30's four wrong orders reproduce.

### 1.3 Smallest fix

Fold only the copular declaration that t-3254 uses. The clause must start with "it's the V <field> I want" (an optional leading "and" is allowed), and the want must end at a colon. In the joined `text`, a clause starts at the beginning or after `| `. This is line 6755 only, verified in `agent_v31fix.py`:

```python
named = {entry for entry in seen if not re.match(r'(?:not|no|non)\b', entry) and re.search(r"(?:^|\| )\s*(?:and )?it(?:'s| is) the " + re.escape(entry) + r'\s+' + re.escape(_label(field)) + r"\s+I(?:'m| am)? (?:want|need|after):", text, re.I)}
```

What it does:
- **New siblings.** All 25 rejecting wordings keep the model's value under all three quotes (`s2_fix_out.txt`).
- **Package-6 siblings.** All 26 keep `six-pack` (`s1_fix_out.txt`).
- **End to end.** Every row in the section 1.2 table becomes did_not_finish, as on v27 (`e2e_fold7_fix_out.txt`, `e2e_fold7_multi_fix_out.txt`). The `v_fold.txt` rows stay did_not_finish (`e2e_fold_fix_out.txt`).
- **t-3254.**
  - The five recorded quote and value shapes, which the package-5, -6 and -7 tests assert, still fold to `eq single`. The backstop passes them, single compares true and multi compares false (`s3_out.txt`).
  - The unmodified world is correct under honest and ghost, with the same single order and no decline (`t3254_out.txt`; v27 is also correct).
- **Cost.**
  - The fix line is +30 bytes, and v31 has 5 bytes of headroom, so the builder must free about 25 bytes of comment.
  - The positive non-recorded form "it's the multi pack type I want as a six-pack" no longer folds. That form costs only a completion, as on v27.

**The safest alternative** is to delete the fold block (lines 6749-6757). That is v27's behaviour on this route, and the live t-3254 world is correct on v27. The cost to the recorded-only corpora is not measured here.

**Repeat before the paid run** (identity v32):
- the precheck;
- the package-5, -6 and -7 files with the identity pin advanced;
- the recording-only, hybrid and honest-30 corpora, the adversarial actor, the R19 mixed worlds and the real-output gate.

Add the section 1.2 rows as conservative twins, including both end-to-end wording files.

## 2. Non-blocking notes

1. **A residual that the fix still folds** (`s4_out.txt`): "I want a cola, and it's the single pack type I want: said nobody ever so a six-pack." This is the "said nobody" boundary form that the package-5 ruling accepted. Deleting the fold, as in section 1.3, closes it.
2. **"It's the single pack type I want: one can."** as its own sentence still folds under the fix (`s4_out.txt`), which is intended.
3. **The contrast list at line 6754** stays redundant but harmless with the fix. Keep it.
4. **Builder count.** The package-7 record says v30 folds 15 of the 26 package-6 siblings, not 17. This re-run confirms 15; the package-6 ruling's text overstated it.
