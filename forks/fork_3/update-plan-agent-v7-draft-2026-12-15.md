# fork_3 update plan: agent v7 (draft, December 15, 2026)

Anthony's builder session. **Status: draft.** It is completed once three things are in:
- race 55's readout of v5;
- race 56's readout of v6, if v6 races there;
- any review of v6.

Nothing is built, and no paid call is made, before the user approves the completed plan.

**The instruction** (translated): "Write the v7 plan draft."

**The starting point.** v6, [`agent_v6.py`](agent_v6.py) (`a08512e5…`, 896,882 bytes, 3,118 bytes under the limit),
frozen and not yet staged. Its staging waits for race 55's readout (v6 plan, section 4).

**What v6 settled, and what it did not.**
- **Settled: v5's purchase defects** (C0-C3). Playback is identical on v5's and v4's 153 recordings. All 40,805
  store-taken race additions are taken. J5 is 108 of 153 against v5's 107.
- **Not settled: the interview's reach**, the largest lever by the race data. C stays out after JC3, where it was worse
  on the new seeds in every cell. v6 adds nothing to the interview.

## 1. Inputs

| Input | What it says |
|---|---|
| [K4-K5 interview analysis](analysis/v6-prep/interview-k4k5/README.md) (offline; v0, v4, v5) | 2 of 14 hidden requirements disclosed in every version. **Every loss comes before a question is asked**; none after |
| JC2 + JC3 ([v6 build log](build-log-agent-v6.md)) | C (a partner at a budget of three) is out: pooled heard −3.20, seeds 4-7 −6.40 |
| J5 (v6, seed 0) | K4-K5 spend: the heavy model is 42-59% of it in 7-10 calls a cell; one K4 episode $0.0029 above the ceiling. The dress goal `t-4818b794cc` failed twice with `p-b48b1a5477d6`, where v5 picked `p-4870309abef3`; playback puts it on the model's run, not v6's code |
| Race data (Wesley's post-v3 analysis) | runs that heard every held-back property passed 56%, runs that heard none 3%. Race 54 was 51% tasks of four items or more, rising over four races (17, 19, 24, 51%) |
| Wesley's v6-plan review, M5 | the long-basket levers beside R4: the heavy calls at many goals (78% of XING v2's spend), and the early decline (v0 declines with a median of 47 steps left, XING v2 with 36) |
| The replica's new variants (`several_lines`, `unit_counts`; checked by this session) | a paid cell can now reach C1's several-line path; J5 reached none |
| v6's stated limits | C3 cannot see synonyms ("full sleeve" for "long sleeve"; waived). CE1's sold-out re-buys are a replica limit. Pacing replies to one-name questions whose item name holds "or" are a replica artefact without `list_names` |

## 2. Root causes, ranked

| | Root cause | Evidence | Expected effect |
|---|---|---|---|
| **I1** | **The question asked is the item's first "hinted" pick, not the property most likely to be held back.** The hint is the plan's link to a story sentence | in K4-K5 the plan named 10 of 14 hidden requirements, 8 of them at rank 2-8. Every one of the 66 messages asked the first hinted pick. The hint matched the hidden property for 1 of 6 goals; it missed when a sentence explained a stated requirement ("run off a power bank" → power consumption), restated the item, or told a family story | **The largest lever** (race: 56% against 3%). Replica headroom in K4-K5 on seed 0: about +2 complete baskets of 11 |
| **I2** | **Allocation: one message to each of the first three items with a hinted pick, in item order** | in K4-K5, 3 of v5's 12 goals with hidden needs got no message; item 5 never got one; a goal with two hidden needs gets one question at most. No prior seen in these runs separates hidden keys from others (hidden 10 of 14 carried by most listings; asked 26 of 33) | depends on I1; it needs a signal not yet found |
| **L1** | **Long baskets' money** | the heavy model is 42-59% of K4-K5 spend (v6) and 78% of XING v2's | unknown: whether money ends long baskets early in races is race 55's R11 |
| **L2** | **The early decline** | v0 declines with a median of 47 steps left, XING v2 with 36 | unknown until it is measured on v6 and in race 55 |
| **R4** | thinking off on long turns | a median of about $0.002 an episode (4% of the ceiling); the replay had no control | small; re-tested with the control first |
| (kept) | C3's synonyms; sold-out re-buys | stated limits of v6 | rare in races; no change unless a race readout shows them |

## 3. What v7 may contain (each only through its own test)

### Q: which property to ask (I1)

**Candidate rules**, for the one question a goal gets:
- **Q0** (v6): the first hinted pick;
- **Q1**: the plan's rank-1 pick, hinted or not;
- **Q2**: the first hinted pick, unless its hint sentence explains or restates a requirement the request already
  states; then the rank-1 pick.

**Test first, offline and free (QX).**
- **Inputs:** every recorded plan (`KM_PLAN` outputs) of the replica runs that carry hidden needs:
  - J3 + J4 (v4), J3 + J4 (v5), J5 (v6), K2-K5;
  - the one-item cells of JC, JC2 and JC3, seeds 0-7.

  That is far more than the 7 (goal, property) pairs of K4-K5.
- **The counterfactual.** The replica shopper reveals a hidden requirement whenever its property is named to its goal
  (the K4-K5 analysis, all 7 at every message index). So each rule's disclosure count is computed without a model.
- **Reported apart:** baskets and one-item tasks.
- **The race check.** The same rules are put to race bodies where the replies can be read: which named properties drew
  a firm preference (a reveal-like reply) against "no preference", per question rule. Many agents' runs of races 50-55
  carry this. It is free, and it is the guard against fitting the replica's seven tasks.

**Enters v7 only if** both hold:
- on the recorded plans, the rule discloses more than Q0;
- in the race replies, its questions draw firm preferences at a rate not lower than Q0's.

Then it goes through the paid interview judge (section 4). The bars are fixed when the plan is completed.

### A: how to spread the messages (I2)

**Measured first, offline and free (AX)**, on the same recorded plans and candidate sets:
- **A0** (v6): one message to each of the first three items with a hinted pick;
- **A1**: by the plan's rank-1 strength across goals;
- **A2**: skip a goal whose rank-1 property is already stated alike by every listing the agent would choose among.

**No allocation rule is proposed until a signal separates hidden keys in these data.** The K4-K5 analysis found none.

### M: long baskets (L1, L2)

**Measured first, offline and free (MX)**, on v6's J5 K4-K5 calls and v5's:
- which heavy calls changed a decision;
- which repeat an earlier judgment on the same listings;
- steps and money left at each decline;
- what a decline left unbought.

**Candidates**, only if MX shows the room:
- reuse a judgment whose listings and requirements have not changed;
- the light model for a judgment whose evidence is stated outright.

**Race 55's R11** (tasks of four items or more), read against XING v2, decides whether this is worth a build.

### R4 (thinking off on long turns)

- **The replay**, with the control first: about $0.50.
- **The bar** is read against the control's own agreement.
- **It enters** only with J-judge passes not lower.

### Tests v6 did not run

- **KL:** the K2 and K3 tasks with `several_lines` and `unit_counts`, seed 0, on v6 and then on v7. It is the first paid
  reach of C1's several-line path. About $1 a run.
- **The dress goal `t-4818b794cc`:** why J5's runs chose `p-b48b1a5477d6`. Traced from the J5 calls, offline.

## 4. Gates and judges (carried from v6, with the interview judge added)

**Carried, binding:**
- the freeze checklist ([`registered-checks.md`](analysis/v6-build/registered-checks.md) and its script);
- outcome assertions on purchased maps;
- playback on v6's recordings;
- C1's race check;
- opportunity counts;
- the build gate, originality and binding check 2;
- the size limit. v6 leaves 3,118 bytes, so a change larger than that must remove dead code first.

**The interview judge (JI, paid, bars fixed when the plan is completed).**
- **Cells:**
  - JC2's cells (P½, N, Dp, A) on the seven one-item tasks with hidden needs, seeds 0-3;
  - K2-K5 with `ask_rule` and `list_names`, seed 0. `list_names` removes the pacing artefact on "or" names.
- **The arms:** v7 against v6.
- **Reading:** race-weighted heard, passes paired by task, and complete baskets.
- **Cost:** about $8.

**J6** is v7 on v6's cells, seed 0 (about $3.7), with J5's bars. **KL** is as above.

## 5. Order of work

1. **Race 55's readout of v5** once its bodies are public, then **v6's staging** (the v6 plan's section 4). The upload is
   the user's.
2. **Free, offline, now:** QX, AX, MX, and the dress-goal trace. Each gets a script, an output and a short note.
3. **The completed plan:** after race 55's readout, race 56's if v6 runs there, and any v6 review. It names which of Q,
   A and M enter the build, with every bar fixed.
4. **Build, then the paid judges** on the user's approval. The target is race 57, or race 56's successor if v6 misses
   race 56.

## 6. What the user decides now

1. **The direction of this draft:** interview first (Q, then A), long baskets measured before any change, R4 last.
2. **The free analyses** of section 5, step 2. They cost nothing and change no agent file.
3. **Optional now:** KL on v6 (about $1), which would measure C1's several-line path before race 56.
