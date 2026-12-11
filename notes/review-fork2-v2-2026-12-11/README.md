# Review of fork_2 v2 before the submission decision (December 11, 2026)

For: the user, who decides the submission, and Kevin, the author. At the user's request ("check v2 thoroughly for
other weaknesses before the submission decision, and give a valid reason why each problem is a problem",
translated).

**What was reviewed.**
- **The version.** [`forks/fork_2/agent_v2.py`](../../forks/fork_2/agent_v2.py) (build U2 = v1 + A' + E), 761,788
  bytes, SHA-256 `e6d9c0c120d4b2e4b70cab4fc022b60c23917171bee55a9099836cec4b7500c0`. It was frozen in `6c60768cb` from
  build commit `c593db151`, with its plan, build log and paid runs as committed at `ba2254d30`.
- **Who reviewed it.** Wesley's fork session reviewed compliance, cost, evidence and question texts. A separate agent
  of the same session, given only the code and the builder's notes, reviewed the v0→v2 code for correctness.
- **How the findings were confirmed.** This session reran every finding below and confirmed it, by running code or by
  recomputing from recorded runs.
- **What was not done.** No fork_2 file was changed, and no paid call was made.

**Severity.**
- **High:** a reachable path that can turn a correct refusal into a wrong order, pass the run-cost ceiling, or spend
  the message a required step needs. Under the race's 0/1 scoring, any of these loses the whole task.
- **Medium:** lost reach, or a binding gate not applied.
- **Low:** a small measured cost, or a distortion of the evidence.

## Verdict

**Not ready to submit as it stands.** Four high-severity defects are on reachable paths:
- three in package E (built for v2);
- one inherited by v2 from v0 in the run-cost check.

A fifth, in package 2 (v1), spends the order-stage message. Separately, the plan's own submission bar ("proposed only
when the evidence supports a race score at least at `sasu_v8`'s level") has no supporting evidence yet. Most of the
code is sound, and the review lists what was checked.

| # | Severity | Finding | Where (agent_v2.py) | Introduced |
|---|---|---|---|---|
| F1 | High | E overrules a refusal about one item with another item's proof | `need_named` 11411, `check_overruled` 11396 | v2 (E) |
| F2 | High | E's "proof" is looser than the check it overrules | `need_holds` 11083 via `prop_pairs` 11120, `_words_held` 834 | v2 (E) |
| F3 | High | E passes a cart on malformed or contract-breaking check output | 11386, 11396-11418 | v2 (E) |
| F4 | High | The pre-call spend check underestimates large-output calls; one episode passed the ceiling | `call_guess` 1955, `heavy_guess` 1951, `dear_review` 12246 | v0 (inherited) |
| F5 | High | After a hold reply, the choose-stage code gate re-sends its question on every cart attempt | `code_gate` 10337-10356 | v1 (package 2) |
| F6 | Medium | A' is undone in wide mode: ranks 2-3 never lead | `reorder_lane` 7792-7804 | v2 (A') |
| F7 | Medium | A' counts leads over all free messages, so several-item tasks skip a property | `lead_first` 7711-7715 | v2 (A') |
| F8 | Medium | The plan's submission bar is unsupported; the race-50 deficit's main parts are untouched | plan section 4 (Phase 4) | process |
| F9 | Medium | D43's shared gates are not applied; nested-schema robustness is unmeasured | plan; `_shape` | process |
| F10 | Low | Item names with "or" in questions; distorted replica basket measurements | question text | v0 (inherited) |
| F11 | Low | Raw or ill-formed property names still reach the shopper | question text | v0 (C not built) |

## What was checked and found sound

**Gate** (`forks/fork_1/build_fork.py --line fork_2 --all-public`):
- `ok`, 761,788 bytes (below 900,000), `agent_main` present;
- no security fault, identity finding, team identity or explanatory text;
- 53 accepted collisions, all of the declared words `free` and `single`.

**Originality:**
- **Source.** Against `sasu_v8`: structural Jaccard 0.859, prompt Jaccard 0.930, 994 identical functions. v0 was
  accepted at 0.890.
- **Public agents.** Against the 358 public agents compared, the next highest is `sasu_v1` at 0.836.
- **Team sources** (`team_check.py`, binding check 2), including the unpublished, submitted fork_1 v8: at most 0.012,
  0 identical functions, 0 shared prompt paragraphs.

**D44 and hard-coding.** v2 holds:
- no task, listing or world id;
- no practice-world phrase (the probe hints quoted in the plan);
- no practice-world terms.

**Offline checks.** All 21 fork_2 checks pass on v2:
- `budgets` 7/7, `caps` 5/5, `ceiling` 6/6, `evidence` 13/13, `finish` 13/13, `finish_rule` 6/6;
- `interview` 4/4, `items` 5/5, `order_gate` 6/6, `picks` 8/8, `plan_room` 5/5, `refusals` 5/5;
- `process_steps` 8/8, `twin_keys` 4/4, `check_overrule` 5/5, `choose_told` 6/6, `decline_verify` 9/9;
- `late_buy` 4/4, `reading` 9/9, `decline_tasks` 3/3, `near_hold_cases` 8/8.

v0 fails 7 of them; v1 fails only `check_overrule` (2/5).

**v2's paid runs (run33, run34):**
- no 402, no hang, no error;
- wall time at most 160 s (task limit 300 s);
- every episode within the $0.0377 ceiling (max $0.0368 in run34).

**Code the correctness pass found sound:**
- `need_holds` keeps `states_needs`' exits and value handling.
- E fails closed when:
  - `about` is missing, a string or of another length;
  - the named item has no cart line;
  - the requirement is negated;
  - the value is unstated.
- A' edge cases with 1 or 2 messages left, fewer properties than messages, a pacing reply, and follow-ups.
- The spend ceiling's `judges(limit)` is unchanged, as are single-item tasks and declines outside E.

## Findings

### F1 (high). E overrules a refusal about one item with another item's proof

**What.**
- `check_overruled` drops a check problem when `need_named(about)` finds a requirement and the code proves it for
  every cart line of that requirement's item.
- `need_named` matches `about` against all items' requirements by a loose word-set test (`mine in words or words in
  mine`). On a tie it keeps the first item.
- Nothing ties the problem to the item or line it is about.

**Reproduced** ([`scripts/case1_full.py`](scripts/case1_full.py), through the real checkout path,
`call_reply` → `check_cart`):
- **The basket.** A shirt and trousers, both needing "gender: men". The trousers' title says "Women's Slim Cotton
  Trousers", and they have no gender attribute, so the code neither proves nor rules them out.
- **The check's refusal.** It refuses ("p-t00001 is women's trousers (title), not men's") with
  `about: ["gender: men"]`.
- **v2 orders both lines.** `need_named` picks the shirt's requirement and the shirt proves it.
- **v1 refuses** ([out/case1_full_v1.out](out/case1_full_v1.out), [out/case1_full_v2.out](out/case1_full_v2.out)).

The same happens when the model writes the item prefix ("item 2: color: black"). It also happens when `about` holds
only the property ("color") and the longest matching requirement belongs to the other item: e_cases 1, 1b and 8.

**Why it is a problem.**
- **It breaks E's own design.** The build log builds E "per requirement": a problem is overruled only when "the code
  proves [it] for every cart line of that item".
- **It replaces a correct refusal with an order.** Here the refusal was correct and the code had no proof for the line
  in question. A wrong line is `request_not_met`, and the task scores 0.
- **It reaches the race's main ground.** Several-item tasks are where shared requirements occur. They are 42 of the
  45 tasks the whole field fails in race 49 (plan section 2.2).

**Direction.** Match `about` exactly, after normalising, against one item's requirement. Do not overrule when that
text belongs to more than one item, or when the problem names a line of another item.

### F2 (high). E's "proof" is looser than the check it overrules

**What.** `need_holds` reuses readings that before v2 only ranked listings. Three of them prove more than the
requirement says ([`scripts/e_cases.py`](scripts/e_cases.py); v1 refuses every case, v2 orders):
- **Related keys** (`prop_pairs` → `_names`): "strap color: black" proves "color: black" on a listing titled "Brown
  Leather Backpack" (case 2). The CHECK prompt itself says "a handle colour is not the body's colour".
- **Word prefixes** (`_words_held`, line 834: `y.startswith(x)` for words of four or more letters):
  - "Leatherette" proves "material: leather" (case 3a);
  - "Silky Polyester" proves "material: silk" (case 3b).
- **Number limits over a list of values:** "capacity: 20 L, 35 L" proves "capacity: at least 30 l" against the refusal
  "this listing is the 20 L version" (case 12). Whether this is wrong depends on how the world sells variants. The
  replica labels a listing whose size list holds the asked size correct, so this case is plausible, not confirmed.

**Why it is a problem.**
- **The check is a backstop for exactly these readings.** Before E, a loose reading could only move a listing up the
  ranking, and the check could still refuse it. E removes that backstop wherever the loose reading says "proven".
- **The evidence for E is small.** E rests on 4 labelled refusals (3 wrong refusals in runs 20-30). How often the
  model's refusals rest on such distinctions in race worlds is not measured. A rule that turns refusals into orders
  needs a proof at least as strict as the refusal it overrides.

**Direction.** Overrule only on an exact key and a whole-word or exact value. Never overrule from a related key or a
prefix. For a number limit, overrule only when the listing states one value, not a list of variants.

### F3 (high). E passes a cart on malformed or contract-breaking check output

**What** (`scripts/e_cases.py`; v1 refuses each one):
- **Case 4.** `ok: false`, `problems: []`, `about: [""]`. The lengths differ, so `check_overruled` returns the empty
  list. Line 11386 then sees "no problems, a non-empty about" and passes the cart.
- **Case 6.** A stock problem with `about: [null]`. `str(None)` is "None", which matches a requirement such as
  "fragrance: none" by the loose test, so "The listing is shown out of stock" is dropped.
- **Case 5.** A budget problem ("Total 2 x 25 = 50 exceeds the budget of 40") tagged with the price requirement. The
  code proves the unit price and drops the problem; its own budget check runs only while `line_holds < 2`.
- **Case 11.** A "cheaper listing also fits" problem tagged with a requirement is dropped.

**Why it is a problem.**
- **The failure is not safe.** A check that is not sure must fail closed. Here a malformed answer, or a field the
  prompt says to leave empty (stock, price, the budget, a better listing), turns a refusal into an order.
- **Case 6 orders an out-of-stock line.** It needs only `null` where the prompt asks for an empty string, a common
  model output, and a requirement whose value contains "none".

**Direction:**
- treat empty or null `about` entries, and an empty problem list, as "no overrule";
- never overrule a problem that the prompt's own rule assigns an empty `about` (stock, price, budget, quantity,
  better listing);
- keep the code's budget check unconditional before an overrule.

### F4 (high, inherited from v0). The pre-call spend check underestimates large-output calls; one episode passed the ceiling

**What.**
- **How the check projects.** `fits` projects a call as the model's paid cost per content character so far, times
  the call's characters, times 1.25 (`call_guess`).
- **Why that underestimates.** Output tokens are not proportional to input characters, and the first heavy calls are
  small.
- **The review path is weaker still.** `dear_review` (and `trail_models`) first test `heavy_guess`, which has no
  margin and a floor of $0.02.
- **The code is unchanged since v0.** These functions are byte-identical in v0, v1 and v2.

**Measured** ([`scripts/cost_projection.py`](scripts/cost_projection.py), [out](out/cost_projection.out)): v2's rule
replayed over fork_2's paid runs 25-34 (2,759 calls).
- **768 calls (28%) cost more than their projection.** The largest misses, at up to 2.9 times their projection,
  are of two kinds:
  - a Sonnet review call with 185-1,020 output tokens, priced from the episode's first, smaller Sonnet call;
  - a Haiku basket call with 2,700-3,400 output tokens.
- **run25, `t-19e695ad40`, call 23** ("audit.dear", Sonnet, 8,414 prompt and 1,020 output tokens):
  - spent $0.0144 before the call; the projection $0.0233 put it exactly at the $0.0377 ceiling;
  - the call cost $0.027, and the episode ended at $0.0414.
- **v2's own runs.** run33 and run34 stayed under the ceiling (max $0.0368), but nothing in v2's code prevents a
  repeat.

**Why it is a problem.**
- **It breaks a binding rule.** Run-cost rule 3 (AGENTS.md, as clarified on December 10) requires adding each call's
  expected cost before the call "so the last call cannot pass the ceiling". The check failed that once on record, by
  10%, with the same code.
- **The method is the same as in fork_1 v7.** fork_1 v7 had the same per-character projection, its cap overshoot
  came the same way, and fork_1 R7.1 fixed it by splitting input and output cost.
- **Caching makes it worse.** v2 also caches its transcript (`_cache_marked`), which lowers the average rate further.
  A call whose prefix is not cached is then underestimated even more. No such case is in the records yet.

**Direction:**
- project input per uncached-equivalent character from the usage record's input cost, plus the dearest output seen
  for that model and call kind;
- give `heavy_guess` the same margin;
- add the uncached case for transcript calls.

### F5 (high, from v1 package 2). After a hold reply, the choose-stage code gate re-sends its question on every cart attempt

**What.**
- **The trigger.** When the gate's model is unavailable, `code_gate` sends its own message. On a reply matching
  `HOLD_REPLY` it bumps `self.version` and returns (line 10354) without marking the stage done.
- **The repeat.** `gate_due('choose')` stays true, so every later `set_cart` sends the same question again.

**Reproduced** ([`scripts/choose_hold.py`](scripts/choose_hold.py), [v2](out/choose_hold_v2.out)):
- three identical "Before I choose, could you tell me which brand you prefer?" messages on three cart attempts;
- the message reserved for the order-stage confirmation is used up, and the fourth attempt carts with no message
  left;
- v0 has no such path.

**Why it is a problem.**
- **It makes the race's first failure class.** The order-stage confirmation is a required step. Ordering without it
  is `process_requirement_missed`, the first failure class in races 49 and 50 (plan section 2).
- **The message is spent on a repeat.** Re-sending a question already answered spends the shopper's limited messages
  on nothing.
- **It strikes when budget is short.** The fallback runs when the gate model cannot be called, for example near the
  spend ceiling, which baskets reach ($0.0368 in run34).
- **The model path already handles it.** The model gate marks the choose stage done after a told or held reply
  (lines 10284-10287); this fallback path does not.

**Direction.** After a hold reply, mark the gate done for the current cart, or allow one re-ask only after the cart
changes.

### F6 (medium, A'). A' is undone in wide mode

**What.** In wide mode (questions of more than three properties, turned on when the shopper answers several at once),
`reorder_lane` moves a question's unasked tail to the front of the lane (`ahead = labels[hit + 1:]`, line 7796).
Under A' that tail holds the lowest-ranked properties.

**Reproduced** ([`scripts/lead_sim.py`](scripts/lead_sim.py), [v2](out/lead_sim_v2.out), [v1](out/lead_sim_v1.out)).
These are one-item cases with three messages; v1 leads 1, 2, 3 in each.

| Case | v2 leads |
|---|---|
| Lead answered each time | ranks 1, 4, 6 (ranks 2 and 3 never lead) |
| No answers | ranks 1, 6, 5 |

**Why it is a problem.**
- **It breaks A''s rule where it applies.** A''s stated rule is "every question leads with the best property not yet
  asked". The plan's evidence: a held-back property asked later in a stacked question is revealed 45-49% of the time,
  against 56-96% first or alone, and costs 25 process-miss points within tasks in races 49 and 50.
- **The evidence check cannot see it.** `checks/race_shopper.py` reveals at most one property per message, so wide
  mode never turns on there.

**Direction.** Under A', do not promote the tail. Re-rank the lane by plan rank after each question.

### F7 (medium, A'). A' counts leads over all free messages

**What.** `lead_first` takes `leads = max(1, self.msgs_free())`, the messages left for the whole task, not for the
item. With two items, the item's questions take tails ranked below leads that the item never gets.

**Reproduced** (`scripts/lead_sim.py`):

| Case | v2 asks | v1 asks |
|---|---|---|
| Two items, four messages, first item | ranks 1, 5, 2, 4; rank 3 never | 1-4 |
| Two items, six messages, first item | ranks 1, 7, 2, 6, 3, 5; rank 4 never | 1-6 |

**Why it is a problem.**
- **It loses reach.** On shoppers that read past the first property (qualifying-like), the skipped rank is never
  asked.
- **Package A was dropped for this cost.** The plan withdrew package A precisely because it lost qualifying reach.
- **It is unmeasured.** The race-shaped check uses single-item requests only, so this cost is not in A''s evidence.

**Direction.** Count leads per item: the messages the interview will give that item.

### F8 (medium, process). The plan's own submission bar is not supported by evidence

**What.** The plan (section 4) sets the bar: "proposed only when the evidence supports a race score at least at
`sasu_v8`'s level (race 50: 0.3778, rank 32)". The build log reports no estimate against that bar. What there is:
- **Replica guards with one run each.**
  - Single goals: run33 29/30 against v1's 28/30 (run27), package A's 27/30 (run29) and A+E's 28/30 (run31).
  - Baskets: run34 19/24 against v1's 20/24 (run28).

  These are no-regression guards, within run-to-run variation, on a replica that does not model the race's process
  check.
- **`checks/race_shopper.py`.** v2 draws out 44% and 54% of held-back properties under race-49 and race-50
  calibrations, against v1's 39% and 48%. That is on 13 single-item requests.

**Why it is a problem.**
- **Elimination is the stake.** A version below the top 35% by raw race score is eliminated. v0 (`train` v1) was
  eliminated at rank 108 with 0.3389.
- **The main deficit is untouched by design.** Race 50's paired comparison put v0 behind `sasu_v8` by dialogue -4
  and ending -4. Its main dialogue difference was in several-item tasks, where v0 asks one property per item
  (256 single questions against `sasu_v8`'s 257 stacked).
  - v2 keeps that rule unchanged, because race 49 and race 50 disagree on it.
  - A' acts only where questions are stacked, so it does not reach most several-item tasks.
  - Several-item tasks are 42 of the 45 tasks the whole field fails.
- **The ending deficit is untouched.** The ending stage (-4) got no package.
- **Nothing measured supports the bar.** The submission bar's race-level claim has no measurement behind it.
  Several-item tasks under the race's mechanism are not measured at all.

**Direction.** Before the decision:
- extend the race-shaped check to several-item requests (the race-50 and race-49 several-item tasks are in the
  harvest);
- estimate v2 against `sasu_v8` on them;
- decide on that evidence.

### F9 (medium, process). D43's shared gates are not applied

**What.**
- **The rule.** D43 (AGENTS.md, December 10) makes the X lines' assets shared gates for the forks: the veto audit,
  the held-out interface set and the real-output check. "Each fork line states in its plan how it applies them."
- **The plan.** v2's plan and build log do not mention them.
- **The interface set.** Its harness supports only X0 and X2 scripted responders (`run.py --family X0|X2`), so fork_2
  has not been measured on it.
- **v2's schema handling.** v2's schema shaper (`_shape`) handles arrays, `minItems` and `additionalProperties`. It
  has no `$ref`, `anyOf` or `oneOf` handling, which the set's X3 and X4 features test.

**Why it is a problem.**
- **It is a binding decision.** The plan does not say how it applies D43.
- **The risk is the one the set exists for.** Both X engines lost almost every world whose tool parameters are not
  flat (record section 74), and race worlds may bring tools no public world has (the public miner guide). v2's
  robustness there is unknown.

**Direction.**
- State in the plan how D43 applies.
- Build a fork_2 responder for the interface set (by someone who does not build fork_2), or record why the gate does
  not apply.

### F10 (low, inherited). Item names with "or" in questions

**What.** Questions name the item as the plan does, for example "What fit would you like for the sweatshirt or
hoodie?". In fork_2's basket runs 28-34, 13 of the 14 replies that were pacing refusals answered such a
single-property question; the 14th answered a two-choice question.

**Measured on real races 47-48** ([`scripts/item_or_race.py`](scripts/item_or_race.py), [out](out/item_or_race.out)).
Within tasks, an item name with "or" adds confused-or-pacing replies:
- +2.2 points to single-property questions (36 tasks);
- +4.8 points to stacked ones (64 tasks).

**Why it is a problem.**
- **A small real cost.** A message lost to a confused or pacing reply is one of three.
- **A distortion of the evidence.** The replica's shopper counts every "or" as another property and refuses all such
  questions. So the basket guards understate v2 here, and run-to-run basket differences partly measure this artefact.

**Direction.** Name the item by its first noun phrase in questions. Read basket guards with this artefact in mind.

### F11 (low, inherited; package C not built). Raw or ill-formed property names reach the shopper

**What.** run33's questions include:
- a raw store key: "What pattern, size class or fa general styles would you like …";
- values or vague words in the property slot: "packaging type or organic", "style or set pieces", "pack type or
  options".

The plan's root cause 3 ("store keys are fit to show the shopper") is confirmed in the plan itself. Its package C was
measured only bundled with B (probe04) and dropped with it.

**Why it is a problem.**
- **The cost is small but certain.** Race-48 data show raw-key wording raises confused first replies by 1.5 points
  within tasks (`forks/fork_1/analysis/race48/h12_dialogue.out`, H1b).
- **The fix was never measured on its own.** A confirmed root cause was left in place without a measurement of its
  own fix.

**Direction.** Measure C alone, or apply the plain-name rule only to questions, where no reading depends on it.

## Reproduction

From the repository root:

```bash
python3 -I forks/fork_1/build_fork.py --line fork_2 --all-public --json /tmp/gate.json   # gate
python3 -I forks/fork_1/analysis/tools/team_check.py --artifact forks/fork_2/agent_v2.py      # team originality
for s in e_cases case1_full lead_sim choose_hold; do
  python3 -I notes/review-fork2-v2-2026-12-11/scripts/$s.py forks/fork_2/agent_v2.py forks/fork_2/checks/finish.py
done                                                                                          # F1-F3, F5-F7 (v1 for contrast)
python3 -I notes/review-fork2-v2-2026-12-11/scripts/cost_projection.py forks/fork_2/agent_v2.py forks/fork_2/eval/run2[5-9]* forks/fork_2/eval/run3*   # F4
python3 -I notes/review-fork2-v2-2026-12-11/scripts/item_or_race.py RACE_MESSAGES_JSON        # F10
```

`RACE_MESSAGES_JSON` is the table written by `forks/fork_1/analysis/race48/pacing_forms.py` from the harvested race
feedback.

The outputs used here are in [`out/`](out/).
