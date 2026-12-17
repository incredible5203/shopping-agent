# P1 interview and message reservation

The released messages show an important split between requests for clarification and requests to ask one question at a time. The 13 scripted episodes isolate three mechanisms that can leave a required answer missing. All invoke the public `agent_main` on the SHA-256-pinned copy through the existing offline proxy.

## What was observed in races 52–55

[Released feedback counts](public.json) use one observation per episode. Of 720 Hero evaluations, 549 had a penultimate shopper question exactly of the form “What A or B would you like for the X?” These included 215 of 300 procedure failures. I coded the 219 distinct replies by their wording, with outcomes and follow-ups withheld during classification. [Reply digests](reply-labels.json) freeze these manual classifications. A request to restate or clarify is `unclear`, a request to separate or pace questions is `crowded`, a free choice is `indifferent`, and a stated constraint is `specified`.

| Penultimate reply | Episodes | Procedure failures | Passes | Last question had ≥4 labels | Last question had 8 labels | Same product wording and one repeated label alone |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Unclear or rephrase | 231 | 116 | 13 | 230 | 203 | 0 |
| Ask one at a time | 120 | 51 | 25 | 0 | 0 | 120 |
| Indifferent | 112 | 41 | 47 | 111 | 101 | 0 |
| Stated a constraint | 86 | 7 | 53 | 84 | 77 | 0 |

All 116 procedure failures following an unclear reply used four or more labels on the final question. Of these, 103 used eight and 113 changed the product wording. The latter counts by race were 14, 31, 26 and 42. Product wording can change for synonyms too. It does not prove a switch to another SKU or item. A pattern with 13 passes, nine of them after an eight-label question, cannot by itself diagnose a failed duty.

The 116 are **co-occurrences in 300 failures**, with 85 of the 300 outside the two-label selection and 99 with other penultimate replies inside it. A shopper may have no hidden preference on the original labels. The query, rubric, original model parsing and internal list state are unavailable in these traces. Product mix and difficulty can confound the relationship. Even within 49 two-run pairs with identical task, penultimate question and unclear reply, none had a pass against a procedure failure. This design cannot estimate how many misses a retry would recover.

## Controlled reproduction

[Controlled inputs and assertions](check_interview.py) · [Messages actually sent, model interpretation and branch events](observed.json). The shop has a listed blue ceramic mug and optionally a plate. The request explicitly requires a color answer before choosing the mug. The model supplies the brief, property order, reply parsing, a positive product check and normal cart and checkout requests. The mock shop accepts actions and answers a repeated color question. These are behavioral probes of v0, without a live model or grader. All 13 reached checkout through the standard turn path without a forced purchase.

1. **Confusion is treated as an answered list.** [The reply prompt](../../../agent_v0.py#L71) excludes requests to rephrase or simplify from the crowded category. [finish_ask](../../../agent_v0.py#L7049) passes new facts and the crowded flag to settlement. When there are no facts and no crowded flag, [HrPairFollow](../../../agent_v0.py#L15275) marks both labels used. [HvWidth](../../../agent_v0.py#L12050) records uncertainty, but [HwReach](../../../agent_v0.py#L12013) counts an answered list and may allow eight labels. [next_ask](../../../agent_v0.py#L7107) skips used labels and prioritizes unqueried items. [fit_ask](../../../agent_v0.py#L7123) can shorten the actual message.
   - Three ordinary unclear cases left color unanswered. A single mug received eight unrelated labels. A 62-character message limit shortened that to three without restoring color. With two items the eight-label message was about the plate.
   - Both explicit pacing requests caused a single color retry and recovered the answer. In a separate two-item counterfactual only the reader's crowded flag changed for the very same confused reply. The retry recovered the answer. This isolates branch behavior without recommending that all confusion be reclassified.
2. **Partial replies can close earlier labels.** [HeKeep](../../../agent_v0.py#L15260) marks the prefix through the first matched label as used. For the pair color and material, a material-only answer matched index 1. Both labels disappeared from the remaining interview even though color was mandatory. A color-only answer, both full answers and explicit indifference fulfilled the color instruction. Across these 11 interview cases, four entered checkout without resolving color. The [brief](../../../agent_v0.py#L2026) recognizes a choose-stage duty, but the [normal terminal check](../../../agent_v0.py#L15804) only invokes order or end checks.
3. **Two distinct order messages can compete for one reserved slot.** Two episodes share the same request and three-message ceiling. Both require color before choosing, then a total followed by separate approval. Only the brief's representation of order duties changes.
   - Two one-message entries make [keep_messages](../../../agent_v0.py#L2032) reserve the maximum of one and one. [msgs_free](../../../agent_v0.py#L1771) permits two interview questions. The gate sees one remaining message, then zero. It sends the total and the model correctly requests approval, but [the limit stops the call](../../../agent_v0.py#L16222) and [the gate returns permission](../../../agent_v0.py#L16183). Checkout proceeds.
   - A single two-message entry preserves two slots. The gate sees two, one and zero messages left. The agent sends the total, receives explicit approval and then checks out.

For a future change, separately track unknown, explicitly free and answered properties. Require confirmation only for applicable mandatory duties. Preserve the successful single-label recovery, the ability to discover a different product's preference and combining duties when the shopper permits it. Test sequential duties against a real message ceiling. A blanket width cap or a universal sum of all parsed entries is unsupported by these measurements.

## Reproduction from private/oro

```sh
d=forks/fork_4/analysis/v0-audit/interview
python3 -IB "$d/check_interview.py" | diff -u "$d/observed.json" -
python3 -IB "$d/public_interview.py" | diff -u "$d/public.json" -
python3 -IB "$d/public_interview.py" --review
```

The latter two commands read the four public archives from [the v0 reader](../../v0/races.py). The review mode lists unique replies and hashes without verdicts. The measurements count labels by the source's question delimiters, with the exact product name after “would you like for the” used for string comparisons. Omitted count keys are zero. No network or credentials are required.
