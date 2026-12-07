# Real-inference reproduction of the R17 first-stage stop

The user authorized these paid runs on December 7, 2026, and they ran the same
day. Runs 1-2 covered S0/M0 for $0.10 over 12 calls. Run 3 covered S1, M1, X0
and X1 for $0.50 over 59 calls. Total OpenRouter spend was **$0.60** over 71
calls. The run used a dedicated
API key read from a file. The key is not recorded, and every file here was
checked for key material.

## Method

[`live_compile_repro.py`](live_compile_repro.py) runs the exact R17 primary
artifacts from build commit `86830260`. It extracts them from Git and checks
their SHA-256 against the submitted M0 bytes and the intended S0 bytes. Each
artifact runs inside the R16 `LiveWorld`, which has released-style tool and
field names, invented tool descriptions and a scripted shopper.

- Environment calls go to the world.
- Inference calls go to OpenRouter after the public proxy's outbound
  transforms: routing fields are stripped and `usage.include` is forced.
- The raw upstream body comes back as the public `ProxyClient` returns it.
- Each episode is capped at 10 calls, and total spend is bounded.

[`replay_trace.py`](replay_trace.py) replays the recorded responses at no cost.
It traces every `return False` and exception inside the compile validator,
with source lines. To rerun it, first stage the artifact as
`<run>/<slot>-<commit>.py`; `live_compile_repro.py --dry` does this.

The goals are three of the 30 public qualifying goals:

- `t-0040fbe66b`: router, cheapest, 5V
- `t-20fcb00ff0`: dining set, bench seating
- `t-fc0b16b797`: glasses, cheapest, lens power and clear-or-multicolor lens

## Result: the live signature reproduces locally

| Episode | Calls | World calls | Cost (USD) | Live comparison |
|---|---:|---:|---:|---|
| M0 router | 2 | 0 | 0.0021 | live R17 M0: 2 calls per task, 0 steps, about $0.0008 per call |
| M0 dining | 2 | 0 | 0.0021 | |
| M0 glasses | 2 | 0 | 0.0021 | |
| S0 router | 2 | 0 | 0.0312 | live v19 S0: about 2 calls per task, 29/30 zero-step, about $0.015 per call |
| S0 dining | 2 | 0 | 0.0309 | |
| S0 glasses | 2 | 0 | 0.0323 | |

All responses were HTTP 200 with well-formed JSON objects and `finish=stop`.
No reasoning tokens were used. Transport is not the failure: **the engines
reject real model contracts in their own compile validation.**

## S0: one deterministic cause

The first call (Haiku 5.5) and the repair call (Sonnet 5) both return
`complete:true` with correct role and argument bindings. However, both models
fill every unused path slot with an empty list, for example:

```json
{"name": "find_goods", "role": "search", "paths": {"query": ["free_search_for"], "id": [], "sku": [], "quantity": [], "lines": [], "message": [], "cursor": ["token_token"]}}
```

`compile_checked` rejects any tool whose `paths` contains an empty list
(`... or not path ...` in the tool-binding check). It sets
`invalid_tool_paths` and returns False on the first tool. All 3 goals and both
calls fail at this same check. Scripted test responders never emit empty slots,
so no offline gate could see this.

## M0: several strict checks, varying by goal

| Goal | Haiku 5.5 (first model) | GPT-6 Luna (second model) |
|---|---|---|
| router | `complete:false`. Its `unresolved` list holds interpretive notes, such as narrative sentences that are not conditions, the budget unit and limits, rather than unrepresented clauses. Result: "request compilation is incomplete". | `complete:true`, but the checkout tool is labelled `procedure` instead of `purchase`, `cart_add` is omitted, and the args carry placeholders like `<observed listing id>`. Result: "purchase contract unresolved". |
| dining | Same incomplete pattern. | "money interval is not a complete supported relation" |
| glasses | Same incomplete pattern. | "an independent comparison has an unrepresented literal unit" |

M0 has no validator-guided repair round; it simply moves to the next model.
Both models return `unresolved` arrays and empty slot lists.

## Implications

- Both live zero-step signatures are explained by compile rejection of real
  model output. These causes were not visible to the scripted R16/R17
  acceptance tests, so the pending post-build gates cannot catch them either.
- An S0 resubmission without a fix would very likely score 0 again.
- Run 3 below extends the check to the other four engines. None of the six
  engines completes the first stage reliably on real model output.

## Run 3: S1, M1, X0 and X1

These artifacts come from six-file build `b393eeb4`; X0 is identical to the
primary build `86830260`. All four SHA-256 values appear in that build's
`miners/six-candidates.json`. The same three goals were used, with at most 8
calls per episode. [`replay_exceptions.py`](replay_exceptions.py) replays the
recorded responses at no cost and lists every exception raised inside the
artifact ([run3/](run3/)).

| Engine | Router | Dining | Glasses | Calls per episode |
|---|---|---|---|---:|
| S1 | 0 world calls | 0 | 0 | 4-6 |
| M1 | 0 | 0 | 0 | 2 |
| X0 | 0 | 0 | 9 reads (search/detail), stopped by the test's 8-call cap | 3-8 |
| X1 | 0 | 0 | 0 | 7-8 (cap) |

Causes found by the replay:

- **S1.** Haiku's objective criterion is `{"field":"price","direction":"min","order":1}`.
  The validator requires `order` to be a list, which yields
  `typed_extraction_unresolved: objective.criteria` and then `request_incomplete`.
  All 5 Sonnet repair calls end with `finish=length` at the Sonnet cap of 2500
  output tokens, so their JSON is truncated or degenerate.
- **M1.**
  - Haiku: `quantity` arrives as `{"value":1,"unit":"unit"}` instead of an
    integer, which yields "unbound item/quantity".
  - Luna, per goal: "invalid required procedure", "money interval is not a
    complete supported relation" and "fixed procedure text not requested".
  - As in M0, there is no validator-guided repair.
- **X0.**
  - Procedure records give `steps` as text, for example "Use at most 3
    contact_customer messages", but a positive integer step cost is required.
  - `contains` is allowed only on `@title`; the models used it on other fields.
  - All 3 Sonnet repair calls end with `finish=length` at 2500.
  - On the glasses goal a Haiku repair passed. X0 then searched and opened
    products until the test's call cap. This is the only first-stage pass among
    the 18 episodes.
- **X1.** The turns fail on several shape checks: "goals must be an object",
  "profile must contain objects", "goals.objective must be an object",
  "complete sourced goals required", "invalid sourced condition" and
  "unsupported objective requires explicit semantics". Two Luna turns end with
  `finish=length` at 3500, and the truncated JSON gives "Extra data" decode
  errors. The engine then reports "no approved non-thinking inference path"
  and stops with zero steps.

### Summary across all six engines

| Engine | First-stage result on 3 real-model goals | Main causes |
|---|---|---|
| S0 | 0/3 | empty path lists rejected |
| S1 | 0/3 | integer `order` rejected; Sonnet output truncated at 2500 |
| M0 | 0/3 | interpretive notes reported as unresolved; checkout labelled as procedure, placeholders; money/unit checks |
| M1 | 0/3 | structured quantity rejected; procedure and money checks |
| X0 | 1/3 (then acted) | textual step cost; `contains` outside titles; Sonnet repair truncated |
| X1 | 0/3 | protocol shape variants; Luna output truncated at 3500 |

There are three common patterns:

1. Output-token caps are too small for the compile contracts of S1, X0 and X1.
2. Typed validators reject benign variations in real output: empty optional
   slots, integer ranks, structured quantities, textual costs, operator choice,
   wrapper shapes and interpretive notes.
3. Repair is missing (M0, M1) or does not converge.

All of these sit before any world action, so they are compatible with the zero
world actions observed in qualifying.

## Proposed remediation for the user's plan decision

Anthony implements once the user decides.

For all six engines, first review the output-token caps for compile and repair
calls, and add a bounded, validator-guided repair that sends the exact failed
clause back. Then make the engine-specific changes below. Each normalization
must accept only benign variants and keep the hard requirements unchanged.

1. **S0 (small, local).** Treat an empty path list as an unbound slot before
   the type check. Keep the strictness for non-empty malformed paths and still
   require every required argument to be bound. Verify by replaying the
   recorded responses (free), then by one real-inference episode per goal, and
   check that world actions follow.
2. **M0 (larger).**
   - Distinguish interpretive notes from truly unrepresented clauses.
   - Add a bounded, validator-guided repair round with the exact failed clause,
     as S0 does.
   - Derive terminal roles from the tool schema and description when a model
     mislabels checkout.
   - Treat placeholder argument values as unbound.
   - Review the money-interval and literal-unit checks against these goals'
     phrasing.
3. **S1, M1, X0 and X1.**
   - S1: accept an integer rank as an ordering, or normalize it, and fix the
     Sonnet repair truncation.
   - M1: normalize `{value, unit}` quantities; add repair.
   - X0: accept or ask for an integer step cost; route `contains` on non-title
     fields to an exact-supported operator or to repair; fix the Sonnet repair
     truncation.
   - X1: tolerate protocol wrapper shapes and fix the Luna truncation.
4. **All six: a real-model compile gate before any submission.**
   - Record real responses from the approved models on a set of public goals.
   - Use them as deterministic offline fixtures, so replay is free.
   - Run a small paid smoke run on the exact release bytes. A compile pass is
     necessary but not sufficient; record world actions and verdicts too.
