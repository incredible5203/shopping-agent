# Historical KL basket diagnosis for v9

**Keep the interview and selection policy unchanged in the checkout experiments.**
The [original paid v8 run](../../../build-log-agent-v8.md#paired-diagnosis)
passed 11/22 against v7 B's 12/22. All 22 v8 purchases matched the requested
64 units across 53 goals, with one listing per goal and no price above its
goal limit. No checkout was refused. Two local model reservations failed on
a basket that passed in both runs. The [same-recording comparison](../../v8-build/out/paid/kl.json)
found identical actions and outcomes when B consumed v8's recorded replies,
including those two refusals. This analysis uses separate historical runs
and costs $0. It supplies no fresh score for v9 or the retained candidate.

## What changed

Of the 14 failed v8 goals, eight were graded `request_not_met` and six
`needs_not_found`. They represent nine distinct tasks. Nine failures
repeated B's exact listing and count. Three displaced a previously correct
choice, two for the same shoe task and one for a shirt. The second shoe
regression occurred in an already failing basket. The other two changed
selections replaced a failed dress and an unjudged sweatshirt. The sole
basket gain followed a new answer about cola pack type.

Every failed basket used all three questions. Manual review found no new
firm preference in any of those 33 replies. The simulator asked the agent
to slow down eight times across those baskets and **13** times across the
11 passes. Message pacing alone is a poor explanation for failure.

The following table covers all 11 failures and the gain. Amounts are US
cents. “First step” counts actual tool calls, including differences in
wording. The [paired ledger](summary.json) separately records the first
different model request, model reply, shopper question, shopper reply and
canonical cart edit. The initial shopper request matched in every pair.
Empirical verdicts identify rejected choices without specifying which
attribute caused rejection.

| Case | First step differing from B | Question and selection evidence |
|---|---|---|
| C01 · KL2 gain | 20, reordered cola question | Both runs learned wireless N for the 5V router. Both compound cola questions triggered pacing. V8 followed up on pack type, learned single and bought a halal single for 116. B asked about flavor, got no preference and bought a 79 multipack. |
| C02 · KL2 | None | Both asked about dining style and seating. Neither reply narrowed the choice. The same 2,012 two-seater listed the required bench seating. The remaining need is unknown. |
| C03 · KL2 | 21, extra dining search | Both asked about dress pattern and sleeve length. The elegant dress was for an adult awards event. V8 replaced its early choice with a 155 children's dress. B's 534 maxi dress also failed. In C10 a 759 women's dress with an explicit elegant style passed this task. |
| C04 · KL2 | 24, order note only | The pattern question drew no preference. A combined style and sleeves question triggered pacing. Both bought the 86 shirt with square-neck fields, a round-neck title and no style field. See C10. |
| C05 · KL2 | None | The shopper asked to hear available forms of sugar-free cola. Neither the packaging nor storage question presented options. Both bought the same 18 sugar-free listing with pack size 12. The missing preference is unknown. |
| C06 · KL2 | 24, cart edit versus more search | All three replies asked for one question at a time. The sweatshirt needed size large and no short sleeves. V8's 900 item listed large among many sizes, a separate small size and no selected variant. B's 1,100 item was unjudged. |
| C07 · KL2 loss | 19, shoe size versus occasion | Neither answer constrained the choice. The request specified brown Mary Janes and excluded leather. V8's 748 shoe had a brown option and a leather title. B's 353 pair passed. Both listed PU leather, so that label alone cannot distinguish them. |
| C08 · KL3 | 28, cola flavor versus seating | V8 asked about router power, cola flavor and table style. No new constraint emerged. Both selected a 1,070 5V 4G router, a 79 halal multipack and two C02 sets. All failed. C01 suggests network and pack type as leads, but neither answer was given here. |
| C09 · KL3 | 31, sneaker material versus size | V8 asked about cola flavor. B's compound question triggered pacing. Both ordered two 18 cans with pack size 1 and no explicit single pack type. Another KL2 instance of this task passed with two 59 cans explicitly labeled single. |
| C10 · KL3 loss | 16, TV query wording | The first relevant question changed from shirt style to pattern. B learned basic and bought the 123 basic shirt. V8 heard no preference and bought the C04 shirt. The dress and TV were unchanged. |
| C11 · KL3 | 32, footwear choice | Both asked about packaging without presenting alternatives. The sugar-free cola at 18 had pack size 1 and failed. The footwear changed and still passed. Together with C05 this weakens a pack-size-only diagnosis. |
| C12 · KL3 | 4, sweater search | B's opening plan duplicated the sweater and it bought two for 12,718 against 10,975. V8 planned one and bought one at 3,719. No question reached the sweatshirt, which failed on the same 900 item as B. V8 replaced B's passing shoe with the C07 item after an unconstrained occasion reply. |

### What would distinguish the hypotheses

Test one attribute per question against a matched neutral question in a
separate investigation. Vary which attribute separates eligible listings.
Use the shirt and cola comparisons as positive controls, with identical
store evidence until the question changes. For the shoe and sweatshirt,
hold the interview fixed and vary explicit variant evidence and conflicting
listing fields. Do not treat answers from a different basket as shopper
instructions or infer a new exclusion from a single failed listing.

### Reproduce

From the repository root with the archived local recordings available,
run the following offline check.

```bash
set -eo pipefail
D=forks/fork_3/analysis/v9-build/kl
python3 -I -B "$D/compare.py" ../../local-runs/anthony-2026-12-16 | diff -u "$D/summary.json" -
```

[The reader](compare.py) pins the old report and both versions' episode
and call logs, checks order receipts and records a group digest of the
world files in sorted task order. It assigns case numbers after sorting
by cell and task and omitting baskets that passed in both runs. Indexes
start at one. A null difference means that the sequences matched. Model
reply comparisons ignore generated call IDs. The prose observations
come from reading the matching shopper messages, visible listings and
orders. The reader never executes an agent or issues a model request.
