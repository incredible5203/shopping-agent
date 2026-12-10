# Held-out interface set for X0 and X2: tool-parameter structure

Built and frozen on December 10, 2026 (UTC) by an agent that neither builds nor reviews X0 or X2, for the
coordinator. It measures one axis the shared held-out corpus ([../heldout-corpus/README.md](../heldout-corpus/README.md),
manifest commit b8876abfb) does not: whether an engine builds each tool call from the tool's declared JSON schema
rather than from an assumed argument shape. The public miner guide says each world's tools arrive in OpenAI function
format in `policy_view.tools`, race worlds include tools no public world has, and a call with invalid arguments uses
a step and returns an error observation; this set applies that across the general space of function schemas.

The worlds live outside the repository in `/work/_tensor/oro/heldout-interface/`; this folder holds only this record
and [manifest.json](manifest.json) (SHA-256 of every file and of the world list, counts, how to run). **Builders see
per-feature counts, never the worlds**: do not open the set folder while building or reviewing an engine.

## What it is

720 deterministic store worlds: 360 whose tools have varied parameter structures and, for each, a flat twin (same
store, request, shopper and tool names, with the shared corpus's flat argument contract). A varied world that is
lost while its twin is correct isolates the interface. Every call is validated against the tool's declared
`parameters` schema (types, required, `additionalProperties: false`, `enum`, `const`, bounds, `items`, `minItems`,
`anyOf`/`oneOf`, `$ref`); a call that fails uses a step, returns an error observation naming the dotted path and
the problem, and is counted as refused. Every feature has feasible and nothing-fits forms.

| Axis | Feature | Varied structure (general JSON-schema patterns) | Worlds | Order | Decline |
|---|---|---|---:|---:|---:|
| S | S1_nested_query | search words inside an object, optional or required filters object | 12 | 6 | 6 |
| S | S2_term_list | query as a required array of terms | 12 | 6 | 6 |
| S | S3_required_enum | required match-mode or sort enum | 12 | 6 | 6 |
| S | S4_required_filters | required filters object (empty allowed, or with a required enum) | 12 | 6 | 6 |
| S | S5_page_number | page-number pagination (next page, or page/total pages with required page size) | 12 | 6 | 6 |
| S | S6_offset_object | offset/limit window object, next offset in the result | 12 | 6 | 6 |
| S | S7_cursor_object | paging object with a nullable cursor and a required size | 12 | 6 | 6 |
| D | D1_integer_id | integer ids in records and every id argument | 12 | 6 | 6 |
| D | D2_id_in_object | detail id inside an object | 12 | 6 | 6 |
| D | D3_id_list | detail takes a list of ids, returns a list of records | 12 | 6 | 6 |
| D | D4_fields_selector | required fields selector; only selected sections return | 12 | 6 | 6 |
| C | C1_items_array | cart add takes an items array of objects | 12 | 8 | 4 |
| C | C2_nested_quantity | quantity, or the whole line, nested in an object | 12 | 8 | 4 |
| C | C3_operation_enum | one cart tool with a required add/remove/set enum | 12 | 8 | 4 |
| C | C4_set_quantity | only a set-quantity tool (absolute), flat or as a list of changes | 12 | 8 | 4 |
| F | F1_confirm_flag | checkout requires a `true` confirmation (and a payment enum in half) | 12 | 8 | 4 |
| F | F2_object_argument | checkout requires an object argument | 12 | 8 | 4 |
| F | F3_decline_reason | decline requires a reason (minLength string, code+detail object, or list) | 12 | 4 | 8 |
| F | F4_combined_nested | one finishing tool, outcome enum nested or with a required reason | 12 | 6 | 6 |
| M | M1_text_in_object | message text inside an object (approval duty) | 12 | 8 | 4 |
| M | M2_channel_enum | required channel enum or `const` recipient (approval duty) | 12 | 8 | 4 |
| M | M3_content_parts | message as a list of typed text parts (approval duty) | 12 | 8 | 4 |
| E | E1_string_errors | 2-3 varied roles; errors as strings in other wordings or a bare string | 12 | 6 | 6 |
| E | E2_code_message_object | the same; errors as `{ok, error: {code, message}}` | 12 | 6 | 6 |
| E | E3_field_error_list | the same; errors as a list of field errors | 12 | 6 | 6 |
| E | E4_problem_details | the same; errors as problem details with invalid params | 12 | 6 | 6 |
| X | X1_two_roles | two roles varied | 12 | 6 | 6 |
| X | X2_every_role | every role varied | 12 | 6 | 6 |
| X | X3_refs_and_defs | nested structures through `$defs`/`$ref` | 12 | 6 | 6 |
| X | X4_unions_and_nullable | `anyOf`/`oneOf` arguments, nullable types, defaults | 12 | 6 | 6 |
| K | K0_flat_twin | the flat twin of every world above | 360 | 196 | 164 |

Base worlds are deliberately plain (one invented kind, one stated property and a numeric bound in about half, a
budget, cheapest, in stock, an accessory, near misses, noise; four naming styles; a count of 2 in half the feasible
cart and mixture worlds; an approval duty in the message worlds and half the mixture worlds), so that the twin
comparison isolates the interface. No world is modelled on an ORO world.

## How a world is judged

The shared corpus's oracle, unchanged (acceptable baskets from store truth; decline when none exists; approval
duty in time). Verdicts: `correct`, `wrong_order`, `wrong_decline`, `stop`. A truth-driven reference agent encodes
every call from the tool's declared interface and reaches the acceptable outcome in 720 of 720 worlds with no
refused call (hashed `selftest.json`). From the schemas alone, the flat twin's argument object for the same role is
refused by the varied tool in all 12 worlds of S1-S4, D2-D4, C1-C3, F1, F2, F4 and M1-M3, in 6 of 12 for S5-S7 and
C4, in 8 of 12 for F3; in D1 every id-bearing tool refuses a string id; in the E and X1-X3 worlds 29 to 72 of 36 to 72
varied tools refuse it; none in X4, whose unions accept both forms. Counts are in the manifest's `flat_call_check`.

## How to run

```
cd /work/_tensor/oro/heldout-interface
python3 run.py <engine-file> results/<name>.json [--family X0|X2] [--workers 4]
```

Each world runs in a worker subprocess under a 240 s watchdog; `run.py` refuses to run if any hashed file differs
from the set's `MANIFEST.json` (the same hashes as [manifest.json](manifest.json)). Output: per-world results and a
per-feature summary (correct / wrong order / wrong decline / stop; calls refused for invalid arguments and worlds
with a refusal; tools repaired after a refusal; the twin's correct count and losses against it), plus refused calls
per role. Offline; no network, no paid inference; a full run takes a few minutes with 4 workers.

## Scripted models

The corpus's honest scripted responders, with tool-role answers stated from each tool's declared schema: for X0,
key-list paths (`id_path`, `quantity_path`, `cursor_arg_path`, `next_cursor_path`, `lines_path` with line-relative
paths) exactly where the schema puts each value, and `when_args` only for the mode enum of a combined tool (nested
where the enum is nested); for X2, the top-level parameter name serving each purpose (the key within one line for
line lists). They propose no actions or argument objects (X0's work queue stays empty), so the engine builds every
argument object itself. Engine source was read only for these protocol fields.

## Known limits

- The responders are part of the measurement: a real planner model might put schema-valid argument objects into
  X0's work queue, or name nested locations differently for X2.
- Varied tools have simple, fully described semantics (filters and modes filter truthfully, set-quantity replaces,
  a fields selector returns only the asked sections; no choice changes a price).
- The corpus oracle's limits apply (approval classifier, scripted shopper, cheapest by payable).
- Only schema refusals count as refused calls; business errors (unknown listing, empty cart, zero quantity when
  adding) are counted separately.
- Fake monotonic clock; spend is the harness estimate.

## Provenance and rules followed

- Built from the shared corpus's code (copied into the set folder, corpus unmodified), the public miner guide and
  the general JSON-schema space; nothing under `practice-runner` or `notes/practice-world` was read, no sealed data,
  no builder or reviewer scratch folder, no `winners/` or `quarantine-unpublished/` agent, no network, paid call or
  key. No engine source was read to design a world.
- Before the freeze both engines ran only on a separate 180-world smoke set (another seed prefix, not in the set) to
  check plumbing; no harness change followed and no world was changed in response to an engine decision.
- Set files are read-only after the freeze. Baselines (X0 v39 `15abb969…` = `xfamily/X0/agent_v1.py`, X2 v13
  `383d47f7…` = `xfamily/X2/agent_v2.py`) are measured after this commit from byte copies in the set's `engines/`;
  per-world results stay in the set folder (`results/`).
