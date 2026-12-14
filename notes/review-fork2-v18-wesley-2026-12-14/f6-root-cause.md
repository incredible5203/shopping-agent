# Finding F6 of the v18 review: the root cause

**Written.** December 14, 2026, 18:51 to 19:02 UTC, by Wesley's Claude session, on the user's instruction
("Analyse the root cause of defect F6"). No paid call was made; every figure comes from recorded plan calls, the
agents' sources, the catalogues on hand and the history of the repository.

**For.** The user; Kevin's builder session, for the next fork_2 build.

**What F6 is** ([the v18 review](review_KevinClaude.md), finding F6). A note: the plan prompt illustrates "a key
with two words run together" with `closuretype`, and that is a key the catalogues carry.

Statements are marked **MEASURED** or **INFERRED**. Scripts are in [`scripts/`](scripts/), outputs in
[`out/`](out/).

## In brief

1. **The example is mine, and it is the only one of its kind in the agent.** I wrote `closuretype` into the plan
   prompt on December 13 and into the sentence of the `spelt` field on December 14; the briefing carried both
   into v18. Of the 169 quoted fragments and example tokens in v18's 22 prompts it is the only one that is a
   key, or a word of keys, of a catalogue we have read, one-word everyday names aside.
2. **It is a key of the store's catalogue, not of a race.** A key spelt that way is on 54 listings of the
   qualifying replica, on 285 of the public practice pack, and among the keys of 43 of 360 race tasks. It names
   no task, race or validator, so fork rule 6 does not reach it. It is still a string of the worlds in the
   agent's text.
3. **What it does (MEASURED, new): the field returns the example.** In 3,668 recorded plan replies the `spelt`
   field holds 303 entries. 262 are on the key the example names and 12 copy one of the prompt's two examples
   where no such key was listed: 90%.
4. **The rule is followed for the example's key and seldom for a key like it.** The planner put
   `shoes closuretype` right in 262 of 301 listings (87%). Other keys that run two words together in the same
   way it put right in 10 of 58 (17%); the commonest, `w blouse sleevestyle`, in 4 of 47.
5. **Two readings of my phase 2 study counted the example as evidence for the rule**: the 24 respellings on
   clean cells and the 44 on the keys of race tasks (38 of them this key). What stands is the constructed
   condition, which holds no key the prompt names, and that the field leaves properly spelt keys alone (one
   exception in 3 plan replies of 3,308, section 7).
6. **The root cause**: I illustrated the rule with the case that had prompted it, and then judged the rule on
   data that held that case. No check of the build looks at what a prompt's examples are made of.
7. **The assumption that does not hold**: "an example only illustrates". For this field the example is the
   instruction that is followed.
8. **What follows** (stated, not built): an invented example, checked against the catalogues read; the change
   goes with a build that measures the plan prompt again; a rule's readings set apart the cases its prompt
   names. No effect on a race is expected either way: the rule's worth there was sized at close to nothing.

## 1. Where the example came from (MEASURED in the sources and the history)

| Example key in `PLAN` | Who wrote it, when | In a catalogue read? |
|---|---|---|
| `lidColour` ("lid colour") | the source's author; in `sasu_v8` and every version of the fork | no |
| `rim_finish` ("rim finish") | the same | no |
| `closuretype` ("closure type"), twice | this session: December 13, 17:58 UTC (`ee8745d0a`, arms `k2` and `k3`), and December 14, 02:58 UTC (`12c21cc48`, arm `k6`, the `spelt` field) | **yes** |
| `lenght` ("length") | this session, December 14 (`k6`) | no (`length` is a key; `lenght` is not) |

- **Why that key.** The phase 2 study had found pairs of keys in race catalogues that spell one name twice, and
  named this one first ("shoe closure type" and "shoe closuretype", its section 3.6). The arm builder's own
  notes cite it, and the constructed test was modelled on it ("pack type" becomes "packtype", as "closuretype"
  in race catalogues).
- **How it reached v18.** The briefing's change C is arm `k6`; the builder built it as specified (`890e06a09`).
- **Nothing else like it.** [`scripts/prompt_examples.py`](scripts/prompt_examples.py)
  ([out](out/prompt_examples.out)) looks up every fragment in double quotes, and every bare token given as an
  example, in the keys of the replica's catalogue, the practice pack's and the race tasks', and in the request
  texts of the replica's and the practice pack's tasks.
  - 169 fragments; 13 match as one everyday word (colour, size, type); 2 others match, both this example.
  - No fragment of three words or more is a passage of a request text.
  - Unquoted, three more runs of words in the prompts equal a catalogue key ("power source", "pack sizes",
    "compatible device"). They are ordinary words and the source's own.

## 2. Is it an identity? (MEASURED where marked)

| Catalogue | `closuretype` as a key |
|---|---|
| The qualifying replica (2,750 listings) | `shoes_closuretype` on 54, beside `shoes_closure_type` on 54 |
| The public practice pack (12,441 listings) | `shoes_closuretype` on 212 and `shoes.closuretype` on 73 |
| Races 49 to 52 (the keys one run had read on each of 360 tasks) | `shoes closuretype` on 43 tasks |

- **MEASURED.** The key belongs to the store's catalogue wherever it is used: practice, qualifying and races.
- **INFERRED.** It points at no race and no task. Fork rule 6 names task ids, goal texts used as keys, race or
  suite numbers and validator identities; this is none of them. Decision D44 forbids copying from the practice
  world's code and tasks; the key was taken from race bodies, and it is in that pack's catalogue too.
- **What remains** is the principle behind both: nothing the agent says should be read off the worlds it will
  be judged in. v18's code becomes public on December 19.

## 3. What the example does (MEASURED)

[`scripts/spelt_entries.py`](scripts/spelt_entries.py) ([out](out/spelt_entries.out)): every recorded plan reply
of the arms that carry the field (3,308, from v18's exit judge and six arms of mine) and the 360 plan calls made
on the keys of race tasks for the phase 2 study.

| Entries of the `spelt` field | Replica runs | Race keys |
|---|---|---|
| Plan replies; with an entry | 3,308; 248 | 360; 42 |
| Entries | 250 | 53 |
| On the key the example names | 224 | 38 |
| A copy of one of the prompt's examples, no such key listed | 12 | 0 |
| On another listed key, changed | 13 | 7 |
| On a listed key, unchanged | 1 | 7 |
| On a name that is not listed and is not one of the examples | 0 | 1 |

- **The copies**: `closuretype` as "closure type" ten times and `lenght` as "length" twice, in replies whose
  listing held neither. The code takes an entry only for a key it has read, so they do nothing.
- **The 20 changes on other keys**: 10 are another key run together (`sneaker upperheight` 5,
  `w blouse sleevestyle` 4, `variesby` 1). The other 10 are `mus dress styles` as "muslim dress styles" (4),
  `create year` as "created year" (3), `fa general styles` reworded (2) and `dosaze` as "dosage" (1).
- **In v18's exit judge** the listing showed the key in 49 plans and the field put it right in 43. Every one of
  the 42 episodes with a respelt key respelt this key.

| Keys that run two words together | Listed | Put right |
|---|---|---|
| The example's key, `shoes closuretype` | 301 | 262 (87%) |
| Others of the same kind: `w blouse sleevestyle`, `sneaker upperheight`, `variesby` | 47, 8, 3 | 4, 5, 1 (17% together) |
| Compounds that are words in their own right (`lifestyle`, `waistband`, `touchscreen`, `lightbulb`, `viewfinder`, `pillowcase`) | 532 | 1, and that one for another word of the key |

- **Leaving the third group is right**, and the field does.
- **INFERRED.** Between the first two groups the instruction is the same ("two words run together") and the
  result is 87% against 17%. What differs is that the prompt names the first.

## 4. What it changes in my own study

| Statement of the phase 2 study, section 6.6 | State |
|---|---|
| "On clean cells it respells one key, and that key is misspelt": 24 respellings, all `shoes closuretype` | **A readback of the example.** True as written, no evidence for the rule |
| "On the keys of race catalogues": 44 entries the code would take | **38 of the 44 are the example's key.** Outside it: 6, on 11 listings |
| "No properly spelt key was touched" (clean cells; 316 held-back properties of race tasks) | **Stands for those runs.** In later runs of the same rule one properly spelt key was changed, in 3 plan replies of 3,308 (section 7) |
| The constructed misspelt-key condition: 76 entries, each on a held-back need's key; needs heard 91 of 112 against the control's 32 | **Stands.** None of its keys is in the prompt |

- **The constructed condition by kind of misspelling** (the study's `typo_plans.out`): two letters swapped, 39
  entries of 42; a space dropped, 37 of 70 (the key of `packaging type` 14 of 14, of `maximum download speed` 13
  of 14, of `pack type` 6 of 28, of `table base` 4 of 14).
- **So the rule works beyond its example, and unevenly on run-together keys.** On real catalogue keys of that
  kind it has so far put right little but the one the prompt names.
- **The briefing's figures for change C are the two that stand** (its section 2.2), so the case made for v18 is
  unchanged. The study now carries a correction that points here.

## 5. Root cause, and why nothing caught it

**The root cause.** The rule was written from an instance, and the instance became its example. The same
instance was then in the data the rule was read on: the replica's clean cells and the keys of race tasks. I
reported what the field did there without setting the example's own key apart.

**The assumption that does not hold**: "an example in a prompt only illustrates the rule". Measured here: nine
entries of ten are the example or a copy of it, and a like key is put right one time in six.

**Why no check stood in the way.**

- **Fork rule 6** has the build scanned for identities. A catalogue's attribute key is not one.
- **My static check for the review** looked for id-shaped strings, comments and imports.
- **The judge of rule C** was the constructed condition, whose keys were chosen so that none is in the prompt.
  That was the sound part; the readings on real keys were added beside it without the same care.

## 6. What follows (stated, not built)

1. **An invented example in both places**, checked against the catalogues read. `hingetype`, `bladeshape` and
   `handlelength` are a key or a word of keys in none of the three; `strapwidth` is not free (`strap width` is a
   key of the practice pack). `lenght` can stay.
2. **It is a change of a measured prompt**, so it goes with a build that measures the plan prompt again, as the
   review said. Its judge is the constructed misspelt-key condition of the phase 2 study (98 episodes an arm):
   needs asked by the proper name and heard (on the fork's base now, 67 and 71 of 112).
3. **That run also gives the reading that is missing**: with an invented example, the catalogue's own
   `shoes closuretype` becomes a case the prompt does not name. By the other keys of its kind, expect it to be
   put right far less often than 87%.
4. **Nothing is expected to move in a race.** The study sized this rule there at close to nothing: in four race
   tasks a held-back property sat beside the respelt key, with its properly spelt twin listed too.
5. **A check for the gate** (the builder's): `prompt_examples.py AGENT.py` lists every example of a prompt that
   is a key, or a word of keys, of a catalogue read. For v18 it lists this one.
6. **A convention for readings**: when a rule's prompt names a case, the figures for that case are given apart.

## 7. Seen on the way

- **`create year` was said as "created year" in 3 episodes.** The helper that decides "another spelling of the
  same key" allows one letter added or left out, and an added letter can make another word. It is the same kind
  of join as "frame height" with "frame weight", which a first version made by a changed letter and which was
  dropped before any run. Three plan replies of 3,308; no held-back need was on that key.

## 8. Limits

- **The replica's catalogue holds one other key run together** (`w blouse sleevestyle`, 46 listings), and the
  race figures are one plan call a task with a stand-in request. The contrast of 87% with 17% rests on 301 and
  58 listings.
- **Why the model follows the example and not the instruction is not shown**, only that it does.
- **48 of the 3,308 replica replies were not read by the script** (the reply did not parse as one JSON object).
- **The catalogues read** are the qualifying replica's, the practice pack's (key names only) and the keys seen
  in the bodies of races 49 to 52. A key of another world could match an invented example.

## Appendix: scripts and outputs

| Script | Output | What it gives |
|---|---|---|
| [`scripts/prompt_examples.py`](scripts/prompt_examples.py) | [`out/prompt_examples.out`](out/prompt_examples.out) | every quoted fragment and example token of an agent's prompts, looked up in the catalogues and request texts on hand |
| [`scripts/spelt_entries.py`](scripts/spelt_entries.py) | [`out/spelt_entries.out`](out/spelt_entries.out) | the entries of the `spelt` field in recorded plan replies; run-together keys listed and put right |
