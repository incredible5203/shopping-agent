# fork_3 update plan: agent v5 (DRAFT, December 15, 2026)

**Superseded** by the completed plan, [update-plan-agent-v5-2026-12-15.md](update-plan-agent-v5-2026-12-15.md), after the reviews of v4.

Anthony's builder session. **Status: a draft. It is completed after Kevin's and Wesley's reviews of v4, which are in
progress; the user says when they are done.** Nothing is built and no paid run is planned until then.

**The instruction** (translated): "Kevin's and Wesley's reviews of v4 are in progress. Put the re-test of C on cells
closer to a race into the next version's plan draft, and once both reviews are done, check their results and then
complete the update plan. I will tell you when the reviews are done."

**The starting point.** v4: [`agent_v4.py`](agent_v4.py) (898,325 bytes, `cc58443e…`), frozen in `36be20bae`; v3 with
A1, A2 and B ([build log](build-log-agent-v4.md)). Its race 55 upload is the user's ([ledger](../../notes/submissions/fork3-v4-ridge-hot1-2026-12-15/README.md)).

## 0. What is known before the reviews

- **The guard holds in a race and costs nothing visible.** In race 54 v0 had 0 of 180 episodes stopped by the
  validator, XING v2 49. On the 63 tasks XING v2 finished twice, v0 passed 28 and XING v2 29 (build log, "After the
  freeze").
- **The line's gap is its level.** v0 and XING v2 were 5 and 6 runs under race 54's anchor. Wesley's analysis puts
  the largest lever in the interview's reach (R1 of the v4 plan): runs that heard every held-back property passed 56%,
  runs that heard none 3%.
- **v4's judges.** J3 + J4: 108 against v3's 107 of 153, every binding bar passed. JC kept C out: heard +3 of the 4
  required, passes 64 against 68 (z −0.94; pacing cells −1.51).
- **JC's cells were harsher on C than a race.** The default pacing shopper refuses every list; a race answers about
  half the pairs where it paces, and 6 of 15 race worlds do not pace (Wesley's F4, quoted in fork_2's I3). In JC's
  pacing cells C drew 56 refusals of real lists against v4's 41, and both drew refusals of one-property questions on
  the item "sweater or cardigan" (v4 16, C 12), the replica's "or" artifact. So JC does not settle C.
- **The repaired variants exist and work on one-item worlds** ([I3 check](../../notes/fork-diagnostics-2026-12-15/replica-i3-check-anthony.md)):
  `list_names` stops the "or" artifact; `pacing_half` refuses a list about half the time; `no_pacing` removes pacing.
  Default cells are unchanged by them.
- **The replica's `hearing()` undercounted** (F1 of that check) and **is fixed** (`8d77d1da5`, checked by this
  session): it now counts a recorded reveal. It serves the basket cells under `ask_rule`; JC2's one-item cells read
  hearing from the reply texts, as JC did, so the two judges compare.

## 1. C, re-tested on cells closer to a race (JC2)

**The change under test** is v4's C arm unchanged: at a budget of three or more, a hinted property is asked with one
partner from its item's lane (the one-partner rule of `KmAsk.scarce_partner`, without its budget-above-two guard),
while one item, lists on and two or more messages left. Its arm is rebuilt on v5's base when v5's other changes are
known.

**The cells** (one-item worlds; the seven qualifying tasks that hold a need back; seeds 0-3):

| Cell | Variants | What it models |
|---|---|---|
| **P½** | `race48_contract,subject_shopper,list_names,pacing_half` | a pacing world as races show it: about half the lists refused; an item's own "or" not a list |
| **N** | `race48_contract,subject_shopper,no_pacing` | a world that does not pace (6 of 15 race worlds) |
| **D′** | P½ with `shuffled_order,page_size_8,confused_shopper` | the confused shopper of cell D, on the repaired pacing |
| A (control) | `subject_shopper` | the qualifying snapshot, as in JC, to tie JC2 to JC |

**The arms**: v5 without C, and v5 with C. 7 tasks × 4 cells × 4 seeds = 112 episodes each, 224 in all.

**The measures** (registered before any run, from the world records):
- **heard**: a reply in the world record states the task's held-back value (`hidden_needs[].value` or a variant), as
  JC read it; not `hearing()`;
- **passes**, paired by task, cell and seed; z = (C wins − C losses) / √(wins + losses);
- **the change acting**: the share of first messages naming two properties;
- **refusals**: replies of kind `pacing`, split into real lists and one-property questions (expected 0 of the latter
  with `list_names`).

**The race-weighted reading.** The race mix is taken as 9 pacing worlds of 15 (P½ and D′) and 6 non-pacing (N):
heard and passes are weighted 0.6 on P½ + D′ together and 0.4 on N.

**Bars (draft; fixed before the run, after the reviews):**
- **C enters** if the race-weighted heard rises by 4 or more of 112, race-weighted passes are not lower at z ≤ −2,
  and no single repaired cell (P½, N, D′) is lower at z ≤ −2.
- **C stays out** otherwise; the result is recorded.
- **Expected cost**: about $4 (JC: about $0.12 a run of seven tasks; 32 runs), limits $12.80.

## 2. Other candidates, as known now (to be ranked after the reviews)

| | Candidate | Evidence | Next step |
|---|---|---|---|
| R1′ | Further reach of the interview where C does not help (pacing worlds) | Wesley 3.2-3.4: the plan holds the held-back property in 135 of 140 episodes, the interview names a median of 4. Rejected before v4: decisive-first ordering (1 of 140 moved) and "next unasked after a refused list" (34 cases against 23) | designed after JC2 and the reviews |
| R4 | Cheaper long-task loop turns (no reasoning field, so the provider thinks at its default) | Wesley 5: a long-task turn costs three to four times a short one | a replay of logged turns at effort "low" and with thinking off, comparing the tool calls chosen (paid, about $0.20); enters only if they agree with the source's |
| R5 | The heavy cart judge on listings that leave a required property unstated, and correct declines | replica: 31 of 149 heavy approvals failed; races: XING v2 has the fewest "request not met" | read race 54's bodies first: failed "request not met" orders where another run passed with another listing |
| R6 | Per-item budgets of a basket | 11 of 11 long-basket briefs returned no budget | count over-budget orders in race 54's bodies |
| — | B's effect in a race | requests are not public, so B is read only through declines that hold lines (R8 of v4's readout) | race 55's readout of v4 |

## 3. Inputs still to come

1. **Wesley's review of v4** and **Kevin's review of v4** (in progress). Each finding is assessed under AGENTS.md,
   "Review assessment" (confirmed, partially supported, rejected or unresolved) before it enters this plan.
2. **Race 55's readout of v4** (R1-R10, [registered](analysis/race55/preregistration-race55-v4.md)), if v4 races
   there; race 55 completes in the night of December 15 to 16.
3. ~~The fork_2 v20 session's answer on the replica's F1-F3.~~ Received and checked (`8d77d1da5`).

## 4. To complete after the reviews

- Rank the candidates by expected race effect, with the reviews' confirmed findings.
- Fix JC2's bars and the other judges before any paid run.
- Name what v5 contains, its order of work, and the paid steps for the user's approval.
