# fork_2: why `train`'s orders failed after it heard a requirement (race 54)

**Done by.** Wesley's Claude session, December 15-16, 2026, in this folder, on the user's instruction (translated:
"Proceed with the analysis of the cause of the 8 failed orders after hearing"). Free and read only: no paid call, no
request to any outside service, nothing changed under `forks/`, in `AGENTS.md` or in another session's folder. Agent
sources were read as text. Statements are marked **MEASURED** or **INFERRED**.

**Finished by** the builder session (Anthony's Claude session), December 16, 2026, on the user's instruction: "Wesley
wrote extended analysis partially. check them and finish yourself and commit them instead of Wesley." Wesley's session
had left the record uncommitted at about 00:59 UTC, with its finish time unset and the corrections it announces not
yet made. What the builder session did:
- **Re-ran** `f1_cases.py`, `f2_paired.py` and `f3_pacing.py`. Every output, `f3_rows.pkl` included, is identical to
  the one saved here.
- **Checked** every figure of this text against those outputs. The claims that no output printed are now printed by
  a fourth script, [`f4_checks.py`](scripts/f4_checks.py) ([out](out/f4_checks.out)); each of them held.
- **Corrected** four statements, each marked "corrected when finished":
  - In brief 2: "in 4 of the 5" was in all five;
  - section 1: where runs were counted as tasks;
  - section 4: the search list and the step of `t-2233597b60`'s order.
- **Added** the dated corrections this record announces: to the decline record (In brief 7, sections 1 and 6.1),
  and to the correction box of phase R's record.
- **No independent reader** checked this record, unlike Wesley's earlier ones.

**The question.** My decline record
([declines-after-hearing.md](../fork2-declines-after-hearing-wesley-2026-12-15/declines-after-hearing.md), section 1)
found that in race 54, the only race of v18, `train`'s runs that heard a held-back requirement on a task with a
passing order failed by ordering in 8 of 28. The source failed in 3 of 23 and the best five in 16 of 123. It read this
as where v18 falls behind. These are those eight runs.

**The data.** As in that record: the builder's v21 replay folders
(`/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-replay<RACE>/`), their reveal parse and the pipeline's needs
files.
- **"Heard"** is a reply holding a held-back requirement the parse recognises, as before. Here a requirement given by
  reference to another listing (a `ref` reveal) also counts as held back, where noted.
- **A "passing line"** is a line of a passing order of the same task in the same race.
- **The best five** are the five agents with the most passes in each race, `train` and the source left out.
- **The request texts are not in the race data**, so a requirement that only the request states cannot be read.

## In brief

1. **The eight are mostly tasks every agent fails** (MEASURED).
   - **Paired on the same tasks,** the source would have passed 1.0 of them and the best five 1.4.
   - **The source's own three** failed orders after hearing would have given `train` none.
   - **Four of the eight** are on two tasks where 2 of 92 runs passed.
   - **The record's comparison was not like for like.** "8 of 28 against 3 of 23" compares different tasks, because
     which runs hear a requirement differs by agent. On `t-39425e5b8d`, `train` heard one in both runs and the source
     in neither. A dated correction is added there.
2. **The five process misses each left a held-back requirement unasked within the run's three messages** (MEASURED).
   - **What was missed:** the laptop's operating system (2 runs), the desktop's system memory (1), and the RAM's
     capacity, a requirement given by reference to another listing (2).
   - **A pacing reply took one of the three messages in all 5** ("Pace me a little, please, and tackle just the first
     bit while my tea brews"). *Corrected when finished: the draft said "in 4 of the 5".*
     - **In 2** (`t-36d648ff6b`), the paced question held the property that was then missed.
     - **In the other 3,** the missed property was not in the paced question; the pacing reply spent a message it
       needed.
3. **Losing what a pacing reply defers is the field's behaviour, not `train`'s** (MEASURED, races 50-54).
   - **How often.** A pacing reply came in 32% of `train`'s runs, 39% of the source's and 33% of the best five's.
   - **What happens to the deferred properties.** 94-95% of them were never named again, in every group.
   - **When one was held back,** the run almost always failed: 0 of 39 passed (`train`), 1 of 48 (the source), 5 of
     206 (the best five).
   - **The few runs that named it again** passed 5 of 8, 3 of 4 and 12 of 39. Their tasks were easier, so this does
     not show what asking would gain.
4. **The code is the source's, and v18 and v21 keep it** (read as text).
   - **What it does.** After a pacing reply (the hearing call's `crowded`), `settle` queues only the first property
     and turns to single questions. The deferred properties go back to the lane, where `next_ask` puts items with no
     requirement heard first.
   - **The design assumption** (INFERRED): that after a pacing reply the order of the remaining properties does not
     matter. With three messages, it decides whether they are asked at all.
5. **The three wrong orders** (MEASURED; one reading INFERRED).
   - **`t-077611ada1`.** Whether a run's searches showed the passing RAM decided all 46 orders. `train`'s two runs,
     and one source run, searched the request's words "DDR5 RAM sticks" eight pages deep and never met it; 25 runs
     met it on page 2 of "DDR5 RAM". The best five passed 10 of 10.
   - **`t-2233597b60`.** After hearing "plug type: us", `train` went on searching the request's "3-pin XLR". It
     bought a line whose page says "plug type: 2 pin" and never saw a passing line; all 9 passing runs searched "us"
     without "XLR". The best five passed 1 of 10.
   - **`t-0754c1a2ff`.** The RAM ordered fails something only the request states: all 5 orders holding it failed.
     `train` never saw a passing RAM. The best five passed 1 of 10.
6. **What it means** (INFERRED).
   - **No v18-specific defect lies behind the eight.** `train`'s own loss on them in race 54 is about one pass.
   - **The pacing behaviour is a field-wide loss**, about 8 of `train`'s runs a race over races 50-54. It is a chance
     to pass where the field fails, and a subject for question allocation (G).
   - **Its value is untested.** A message spent on a deferred property is not spent elsewhere. Test it on the
     replica's pacing shopper before building it.

## 1. The eight, paired (MEASURED)

[`f2_paired.py`](scripts/f2_paired.py), [out](out/f2_paired.out). For each failed order after hearing, the pass rate
of the other agents on the same task, all their runs counted:

| Task, validator | `train`'s failure | `train`'s other run | Source | Best five | Other agents |
|---|---|---|---|---|---|
| `t-0754c1a2ff` 5DZsey | request not met | failed | 0 of 2 | 1 of 10 | 13 of 32 |
| `t-077611ada1` 5DZsey | request not met | failed | 1 of 2 | 10 of 10 | 12 of 32 |
| `t-2233597b60` 5E2LP6 | request not met | failed | 0 of 2 | 1 of 10 | 8 of 32 |
| `t-36d648ff6b` 5DZsey | process missed | failed | 0 of 2 | 0 of 10 | 1 of 32 |
| `t-36d648ff6b` 5E2LP6 | process missed | failed | 0 of 2 | 0 of 10 | 1 of 32 |
| `t-39425e5b8d` 5DZsey | process missed | failed | 0 of 2 | 0 of 10 | 1 of 32 |
| `t-39425e5b8d` 5E2LP6 | process missed | failed | 0 of 2 | 0 of 10 | 1 of 32 |
| `t-9dc0b865b9` 5E2LP6 | process missed | passed | 1 of 2 | 2 of 10 | 10 of 32 |

- **Race 54.** *Corrected when finished: these count failed orders (runs), not tasks; the eight are on six tasks.*
  - **On `train`'s 8 failed orders,** the source would have passed 1.0 and the best five 1.4.
  - **On the source's 3,** `train` would have passed 0.0 and the best five 2.0.
  - **On the best five's 16,** `train` would have passed 4.0 and the source 4.0.
- **Races 50-54.**
  - **On `train`'s 63 failed orders,** the source would have passed 20.0.
  - **On the source's 44,** `train` would have passed 6.5.
  - **The difference by race:** 2.0, 1.0, 7.5, 2.0 and 1.0. Race 52 (v13) holds most of it.

## 2. The five process misses (MEASURED)

[`f1_cases.py`](scripts/f1_cases.py), [out](out/f1_cases.out). Every run on these three tasks sent three messages, so
three is the world's limit there (INFERRED; [`f1_cases.py`](scripts/f1_cases.py) prints each run's questions).

- **`t-36d648ff6b`, both runs.** The laptop holds two held-back requirements, storage type and operating system.
  - **The first question** asked about both and got "Pace me a little, please, and tackle just the first bit while
    my tea brews".
  - **The second** asked about storage alone and heard "ssd".
  - **The third** asked about the soundbar.
  - **The operating system was never asked.** The laptop ordered was a passing line; the soundbar was not, and no
    passing soundbar was shown to the run.
- **`t-9dc0b865b9`, the 5E2LP6 run.** The desktop holds graphic card series and system memory.
  - **The first question** asked about operating system and graphic card series and got a pacing reply.
  - **The second** asked about the operating system alone ("no opinion"), and the third heard the graphic card series.
  - **System memory was never named.** The run's other validator asked about system memory first and passed. The
    source's run on the same validator lost graphic card series the same way ([`f4_checks.py`](scripts/f4_checks.py),
    [out](out/f4_checks.out)).
- **`t-39425e5b8d`, both runs.** Five items, with two held-back requirements: the drive's form factor, and the RAM's
  capacity, given by reference ("a different one from the value on the page for the dash cams that the seller
  Torvexzent…").
  - **Both runs heard the form factor** and never asked about the RAM. One run had a pacing reply on its first
    question, the other on its second.
  - **The one passing run of the race** asked about the drive and then the RAM, one at a time.

## 3. Pacing replies in races 50-54 (MEASURED)

[`f3_pacing.py`](scripts/f3_pacing.py), [out](out/f3_pacing.out).
- **Which replies count.** A pacing reply asks for one question at a time; the script reads them by their words. All
  86 reply texts it counts as pacing are printed there, and each was checked by eye. The frequent replies it does not
  count, after questions about several properties, were checked too: they ask for a rewording or leave the choice open.
- **What "named again" means.** A deferred property is named again when a later message of the run contains it.

| Group | Runs with a pacing reply | Deferred properties never named again | Held-back one dropped, never heard: runs; passed | Other agents on those tasks | Held-back one named again: runs; passed |
|---|---|---|---|---|---|
| `train` (900 runs) | 292 (32%) | 379 of 399 (95%) | 39; 0 | 11% | 8; 5 |
| Source (900) | 354 (39%) | 451 of 478 (94%) | 48; 1 | 11% | 4; 3 |
| Best five (4,500) | 1,478 (33%) | 3,160 of 3,377 (94%) | 206; 5 | 9% | 39; 12 |

- **Every group drops what a pacing reply defers,** and runs that drop a held-back property this way almost never
  pass.
- **The tasks where that happens are hard for the field too:** the other agents passed them at 9-11%, because most of
  them drop the property as well.
- **Asking the deferred property again goes with passing,** but on easier tasks: the other agents passed those at
  25-63%. The comparison cannot say what asking would gain on the hard ones.

**The code** (read as text; the same in v18, v21 and the source):
- **The pacing signal.** The hearing call's prompt returns `crowded` for "answers that ask for the questions fewer at
  a time, one at a time … or the first only" (v18 line 98).
- **What follows.** `settle` takes the pacing branch: it turns to single questions (`lists_off`) and queues only the
  first property not yet asked (v18 lines 8008-8013, v21 8046-8051, source 7476-7481).
- **Where the deferred properties go.** They stay in the item's lane. `next_ask` picks the item by whether a
  requirement was heard for it, then by questions spent, then by plan order (v18 lines 7942-7948, v21 7980-7986,
  source 7412-7418). An item that has just yielded a requirement therefore waits behind the others.

**The invalid assumption** (INFERRED): after a pacing reply, the order of the remaining properties does not matter.
- **What the shopper says.** Its own reply names them as the next ones ("then the others when I've caught my breath",
  "we'll move to the next after").
- **What the budget allows.** With three messages, the lane order decides whether they are asked at all.

## 4. The three wrong orders (MEASURED; one reading INFERRED)

[`f1_cases.py`](scripts/f1_cases.py), [out](out/f1_cases.out), and the same task's other runs.

- **`t-077611ada1` (three items; all agents ordered the same laptop and memory).**
  - **The order turned on the RAM.** The 28 orders holding the passing RAM `p-0426aa472e85` had all been shown it in
    a search: 23 passed, 5 missed a process requirement. The 18 orders holding `p-0386fcb3a214` had never been shown
    the passing RAM: 14 failed `request_not_met`, 4 missed a process requirement.
  - **How the passing RAM was found.** 25 of the 28 met it on page 2 of the query "DDR5 RAM".
  - **How `train` searched.** Both runs searched the request's words "DDR5 RAM sticks" through 8 pages, and "16 gb
    DDR5", without meeting it. So did the source's failing run. The source's passing run searched "DDR5 RAM" through 8
    pages ([out](out/f4_checks.out)).
  - **What is unknown.** The RAM they bought states 32 GB, DDR5 and SODIMM on its page, like the passing one. It
    differs in price (2,809 against 2,677) and in warranty: one year from the seller, where the passing RAM has two
    years from the manufacturer ([out](out/f4_checks.out)). Which difference the request rules out is in its text,
    which the race data do not hold.
- **`t-2233597b60` (one item; the best five passed 1 of 10).**
  - **The plug type.** `train` heard "plug type: us" at step 11. Its later searches were two by shop name, then "3 pin
    xlr" (six pages), "XLR" (four), "plug type us speaker" once (no listings came back, [out](out/f4_checks.out)),
    "3pin xlr woofer" and "3-pin XLR soundbar speaker". *Corrected when finished: the draft listed four of these.*
  - **The order.** At step 36, its last, it bought `p-0588af78cb16`, whose page says "plug type: 2 pin". *Corrected
    when finished: the draft said "step 36 of 37".* It had never been shown a passing line, and both passing lines'
    pages say "us". Its other run searched "us 3-pin XLR" and "3-pin xlr us plug" and declined.
  - **The passing runs.** All 9 searched "us" without "XLR".
  - **A reading** (INFERRED). In v18 a heard requirement is added beside the request's own (`take_heard`, v18 lines
    8297-8309); only a reply that gives a property up removes one. If the request named 3-pin XLR and a 2-pin plug,
    as every agent's first searches suggest, the run kept looking for a line that meets both and the reply. The
    request text is not in the race data, so this cannot be confirmed here.
- **`t-0754c1a2ff` (two items).**
  - **The phone.** The ordered phone was a passing line, and it meets the heard display size: its page states 2.8
    inches against "at least 2 inch" ([out](out/f4_checks.out)).
  - **The RAM.** `train` ordered `p-4db280fafc6c` and never saw a passing RAM. All 5 orders holding that RAM failed
    `request_not_met`.
  - **What is unknown.** What it fails is in the request text.

## 5. What it means (INFERRED)

1. **No v18-specific defect lies behind the eight.**
   - **The process misses** come from question allocation that the source and the field share.
   - **Two of the three wrong orders** are on tasks the best five also fail.
   - **The one task the field passes,** `t-077611ada1`, turned on a query wording that one source run shared.
2. **The decline record's In brief 7, section 1 and section 6.1 read the 8 of 28 as where v18 falls behind.** Paired,
   it is about one pass in race 54. Its comparison of heard runs set different tasks side by side. A dated correction
   is added there, and to the correction box in phase R's record that repeats it.
3. **The pacing behaviour is a candidate for G (question allocation).**
   - **Its size.** In races 50-54 it lost a held-back requirement in 39 of `train`'s runs, about 8 a race, and none
     of them passed.
   - **The field does the same,** so asking the deferred properties next, one a message, could pass where the field
     fails.
   - **What is not known** is the net. That message is taken from another item or property, and the observed runs
     that asked again were on easier tasks.
   - **The replica can test it:** its pacing shopper defers the same way.
4. **A reply that contradicts the request** (`t-2233597b60`) is a reading question for the same step: whether a heard
   value replaces the request's value for the same property. One task in race 54 cannot size it. A replica fixture
   with such a request can test it.

## 6. Limits

- **The request texts are not in the race data.** What the two RAMs fail, and whether the request named XLR and a
  2-pin plug, cannot be read.
- **Pacing replies are read by their words.**
  - **Checked:** every text counted is printed and was read; frequent replies after questions about several
    properties were checked for misses.
  - **Possible misses:** a rare pacing wording can still be missed.
- **"Named again" is a word match** on later messages. A property asked under another name would count as dropped.
- **"Held back" here counts `ref` reveals**, unlike phase R and the decline record, so its counts are not theirs.
- **The comparison of runs that asked again is observational**, and their tasks were easier.
- **One race of v18**, eight runs.

## 7. Scripts and outputs

All in this folder. They read the builder's replay folders and nothing else, and write only to `out/`.
[`f1_cases.py`](scripts/f1_cases.py) reads the pacing words from [`f3_pacing.py`](scripts/f3_pacing.py)'s text,
without running it.

| Script | What it does | Output |
|---|---|---|
| [`f1_cases.py`](scripts/f1_cases.py) | the eight runs one by one; the evidence for `t-077611ada1`, `t-2233597b60`, `t-0754c1a2ff` and `t-39425e5b8d` | `out/f1_cases.out` |
| [`f2_paired.py`](scripts/f2_paired.py) | each group's failed orders after hearing, paired with the other agents' pass rates on the same tasks | `out/f2_paired.out` |
| [`f3_pacing.py`](scripts/f3_pacing.py) | pacing replies, the properties they defer, and what became of them, races 50-54 | `out/f3_pacing.out`, `out/f3_rows.pkl` |
| [`f4_checks.py`](scripts/f4_checks.py) | added when the record was finished: the evidence for the claims of sections 2 and 4 that `f1_cases.py` does not print | `out/f4_checks.out` |

`f2_paired.py` and `f3_pacing.py` run as `python3 -I -B scripts/<name>.py REPO_ROOT WORK_ROOT 50 51 52 53 54`;
`f1_cases.py` and `f4_checks.py` run as `python3 -I -B scripts/<name>.py REPO_ROOT WORK_ROOT`. In both, `WORK_ROOT` is
the builder's `/work/_tensor/oro/local-runs/anthony-2026-12-15`.
