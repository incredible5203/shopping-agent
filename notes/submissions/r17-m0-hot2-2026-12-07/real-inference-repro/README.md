# Real-inference reproduction of the R17 first-stage stop

The user authorized this paid run on December 7, 2026, and it ran the same day.
Total OpenRouter spend was **$0.10** over 12 calls. The run used a dedicated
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
`<run>/<slot>-86830260.py`; `live_compile_repro.py --dry` does this.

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
- The six engines use different compile prompts. S1, M1, X0 and X1 have not
  been tested against real responses here.

## Proposed remediation for the user's plan decision

Anthony implements once the user decides.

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
3. **All six: a real-model compile gate before any submission.**
   - Record real responses from the approved models on a set of public goals.
   - Use them as deterministic offline fixtures, so replay is free.
   - Run a small paid smoke run on the exact release bytes. A compile pass is
     necessary but not sufficient; record world actions and verdicts too.
