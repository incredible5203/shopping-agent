# Frozen v5, paid observations and the v6 decision

Read the [decision and limits](../../update-plan-agent-v6-Codex-2026-12-18.md), [protocol](protocol.md) and [v5 record](../../agent_v5.json) first. This review uses the existing [matched paid simulation](../../../../notes/race52-57-simulation-Codex/README-Codex.md) and local scripted responses. It creates no successor artifact. All paths below are local.

| Question | Generator | Evidence |
| --- | --- | --- |
| What did the frozen agent depend on? | [Git pins and static index](observe6.py) | [Function lines, callers, reads, writes and mutations](dependencies.json) |
| What actually happened in the paid runs? | [Action and bill replay](paid6.py) | [540 trials](paid.csv), [71 mismatched lines across dispositions](fields.csv), [counts, prices and hashes](paid.json) |
| When was a valid choice visible? | [Visibility and independent contact schedules](timeline6.py) | [540 timelines](timeline.csv), [180 contact checks](contacts.csv), [aggregates](timing.json) |
| What does a given gate allow? | [In-memory variations](trial6.py), [fixed roles, proposals and fresh stores](matrix6.py) | [Matched predicates](projection.csv), [7,553 branch runs](branches.csv), [totals](branches.json) |
| What does the actual entrypoint do? | [Independent cases](controls6.py), [combined and individual trials](stress6.py) | [Matched summary](paired.csv), [wire actions, request hashes, measured calls, traces and adverse variants](stress.json) |
| What remains intact? | [Archive comparison](preserve6.py), [static comparison](compare6.py) | [Prior record digests](preserve.json), [reachability and overlap](comparison.json) |

## Reading the evidence

- Join the paid files by `task`. `part` retains the initial six assignments. Group names of modes in `paid.json` cover the plain subgroup. Per-race and overall totals include both wordings. `consent` is the store's flag at the end. `grants` counts affirmative simulated messages. `product_only` holds the question and consent flags true for a hypothetical order of the recorded final cart. It measures the basket independently of procedure. An empty cart is labelled separately.
- `fields.csv` contains a row for each selected product violating its requested category's criterion or quantity. Missing whole lines have a separate count in the grader. `minimum_read` identifies a detail response containing any eligible minimum for that line. `timeline.csv` requires all lines for `earliest_read` and also requires disclosure, if due, for `evidence`. This uses retrospective labels. Visibility does not show how the model interpreted the response. `first_correct_cart` ignores procedural permission. Zero denotes an event never observed in step and slot columns.
- `contacts.csv` is a capacity experiment. With an optimal basket already present, the shopper receives zero to two optional questions, then the required field and any approval question in that order. Each column limits the number sent. A missing approval can mask a missing field because of evaluator precedence. This is separate from the observed paid interview.
- `projection.csv` holds the terminal assignments fixed, including a swapped pair. `other` covers any result outside the both-blocked and both-correct outcomes. For populated episodes the trial uses a visible-clause brief and replays previously returned product and contact observations into isolated predicates. It omits unrecorded plans, grades, timeouts and model claims. `q` means the original approval question parses, `a` means the reply parses, `$` means the optional quote check passes and `r` denotes eligibility to send a new short question in an isolated first attempt. A dash means no predicate passed. The original reply can never authorize the new question.
- `branches.csv` pairs by task and proposal. A test generator supplies a minimum eligible proposal and one conflicting in-stock alternative where possible. Each proposal gets a fresh store, a fixed brief, detail reads, an explicit field inquiry when requested, stock writes and a fresh gate claim from the actual message log. The harness selects the proposals, sets the confirmed cart state and requests a decline if checkout fails. These are decision-stage tests. Search, ranking, timing, replacement and the model's real reply distribution are outside the experiment. No paid inference transcript continues through a changed request.
- `paired.csv` compares independently generated `agent_main` calls. The request index starts at one, with initial concurrent brief and prohibition requests sorted consistently. An empty index means model requests matched. An action can still change after the last request. The expected behavior includes deliberate holds. In `stress.json` each distinct record lists all arms that produced it. The field revision matrix deliberately seeds a prior grant to challenge invalidation. The attribution matrix forces a misleading brand classification. These two matrices use direct calls. Charges in the offline experiments are simulated microdollars.
- `T` checks terminal semantics, `E` requires explicit field evidence, `F` preserves raw keys for E, `C` repairs ownership when a metadata column wins, `D` binds an omitted approval duty and separates quoted product labels from instructions, `Q` sends a fresh simple question, and `A` recognizes a fully positive two-clause answer. `X` trusts arbitrary labels, `Y` trusts a keyword and an affirmative prefix, and `Z` permits missing fields or partial values. The last three are rejected controls. `TEFCDQA` names the combined experiment. Only the tested behavioral boundary is selected.
- The [original simulation audit](../../../../notes/race52-57-simulation-Codex/audit.py) replays the archived evidence. No key, provider response text or raw provider request is needed. The capture was also reconciled to both settled local logs during the review. Those logs live outside the repository. The files committed here need only the compact evidence and the existing offline test dependencies.

## Reproduction

From the private repository root at this planning commit, use Python 3.12 and leave assertions enabled.

```sh
python3 -IB forks/fork_5/analysis/v6-plan/verify.py
python3 -IB forks/fork_5/analysis/v6-plan/verify.py --full
python3 -IB forks/fork_5/analysis/v5/verify.py --raw
```

The first command recomputes pins, dependency index, paid replay, timing, paired summaries and acceptance checks. The full command also runs the panel tests and audit, recreates every variant and checks the public archive, prior controls, pinned peer inventory and per-task results. The verifier compares the files without overwriting them. The comparison uses the local structural cache and can populate missing fingerprints from the corresponding peer sources. Once the working files advance, reproduce this review at its own commit. A later build requires a new live peer comparison.
