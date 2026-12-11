# fork_2 `agent_v2.py`: build log

Kept by Kevin's session under the [agent_v2 plan](update-plan-agent-v2-2026-12-11.md). The analysis behind the plan is
[analysis/phase0-race-process-2026-12-11.md](analysis/phase0-race-process-2026-12-11.md). The working source is
`agent.py`; it still holds v1's bytes (`a98e7064…`), and no package has been built.

**Paid runs.** The user's standing approval of the paid evaluations an update needs applies ("The paid evaluations the
update needs are approved. They may proceed without asking for permission. Keep an exact record of their progress.",
translated). D-F2-1 is $5. The update to v1 spent $1.5525.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| probe01 | 2026-12-11 01:44 | `analysis/tools/planner_probe.py --runs 2` on the six practice tasks with held-back properties (`eval/probe01-planner-practice-tools-unbound`) | v1, `a98e7064…` | $0.0802 | The practice tools were passed unwrapped, so the agent bound no tool role and sent no question. Only the request reading and the question plan are valid. |
| debug | 2026-12-11 01:46 | The same, one task, with the trace kept (scratch folder, not committed) | same | $0.0055 | Found the unbound tools (`roles {}`, every question `ask_too_long`) |
| probe02 | 2026-12-11 01:48 | The same, tools wrapped as functions (`eval/probe02-planner-practice`) | same | $0.0963 | See below |

Total for agent_v2 so far: $0.1820. With v1's update, D-F2-1 spend is $1.7345.

## probe02: what v1 asks on requests whose held-back properties are known

**Method.** For each of the six practice tasks with points, v1 reads the real request text with the practice tools,
is given the first eight listings (by id) of the set that meets the stated requirements, and plans and sends its
questions. Every reply is the same no-preference sentence. Both runs of each task gave the same questions. The world's
rule then decides what each question counts for: one subject per message, the first listed subject it asks about.

| Task | Points (decoys) | v1's questions | What the world counts |
|---|---|---|---|
| `t-5ae33c1dde` | dial size, gender (movement, case shape) | "gender or strap material"; "case shape or movement country origin"; "dial size, water resistant or options" | gender; case shape (decoy); dial size. **Both points asked first in their question.** |
| `t-70ef000b3f` | material (sleeves, hoodie style) | "gender or pattern"; "material or fa season"; "neckline, hoodie style or fit" | none; material; hoodie style (decoy). **The point is asked.** In probe01 the planner tied the hint "reads every tag" to pattern. |
| `t-82a9890683` | gender, case shape (strap, movement country) | "case shape or gender"; "dial glass or strap"; "water resistant, strap material or dial size" | case shape; strap (decoy); strap (decoy). **Gender is lost**: it is the second point in one question (D2). |
| `t-559c052a99` | pattern (heel height, toe shape) | "color or toe shape"; "heel height or material filter"; "type of heels, pattern or closure" | toe shape (decoy); heel height (decoy); pattern. **The hint "with my feet in plenty of them" was tied to toe shape, a decoy**. Two messages went to decoys before the point (D3). |
| `t-31121a0ab9` | pattern (skirt length, style) | "waist type or fa pattern"; "fa general styles or skirt style"; "clothing material, length or size class" | Pattern only under the raw key "fa pattern", second in its question; then style and skirt length (decoys). |
| `t-a6d85e34f3` | gender (pattern, sleeve length) | "pattern or material"; "season or collar type"; "size, size class or sleeve length" | pattern (decoy); none; sleeve length (decoy). **Gender is never asked** (D3); the request has no clear hint and the planner never lists gender. |

**What it shows about v1's design.**
- **Stacked questions rest on a wrong assumption.** v1's questions ask two or three properties because it assumes
  each one gets an answer. The world answers one subject per message. Two points in one question lose one of them
  (`t-82a9890683`), and a decoy before a point loses the point.
- **The hint is read, but sometimes tied to the wrong property.**
  - The planner lists the request's hint sentences: "look right on my wrist", "with my feet in plenty of them",
    "reads every tag".
  - It sometimes ties them to a decoy or a neighbouring property: toe shape for pattern, pattern for material.
- **Raw attribute keys reach the shopper.** "fa pattern" and "fa general styles" are store keys, not words a shopper
  uses.
- **Without a hint the point is not found.** In `t-a6d85e34f3` gender is not among the planner's properties.

The shopper's pacing refusals of stacked questions (race 49: 24% of stacked questions holding a held-back property)
are not modelled here; they lower what the stacked questions count for.
