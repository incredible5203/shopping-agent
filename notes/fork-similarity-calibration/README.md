# Fork similarity calibration (item 7 of the fork originality checks)

This record is the calibration table for the public-winner fork track
([AGENTS.md](../../AGENTS.md#public-winner-fork-submissions-user-december-8-2026),
rule 3). It records how ORO actually decided cross-miner forks of public code,
next to the team's own attempts. Values are local `candidate_structure`
metrics, not ORO's detector.

- [`calibration.json`](calibration.json): the table. It has 22 accepted
  cross-miner pairs at an estimated structural Jaccard of 0.80 or above, exact
  values for the top six, the accepted reference fork, and the team's two
  failed attempts.
- [`sketch.py`](sketch.py): builds the structural sketches of the archived
  public agents. Every archived agent passed ORO's checks, because a rejected
  upload creates no version.

**Finding (December 8, 2026).** Forks of public code by other miners passed at
structural Jaccard 0.912-0.962. One passed with identical prompts, and one with
1,605 identical functions. A fixed structural ceiling therefore does not model
ORO's decision. The cause of the team's rejections is unresolved.

**Updates.** Add each newly released public pair and every team attempt, with
the same metrics and the parent's `code_available_at` against the child's
`submitted_at`.

**Team acceptance (December 9, 2026).** The VENUS fork R4.6, a
re-implementation at structural Jaccard 0.004 against its source, was accepted
on emerald/hot1 as `cruz` (version `06b193ab…`), the hotkey that had rejected
R3 the day before. It removed the layout, string and phrase-list suspects at
the same time as the similarity, so the cause of the earlier rejections stays
unresolved.
