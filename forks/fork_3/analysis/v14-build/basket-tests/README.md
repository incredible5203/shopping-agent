# Public checkout checks for B and D

From this directory, run `python3 -IB check.py /path/to/agent.py EXPECTED_SHA256`. The output contains one JSON object with per-panel counts, zero-based failed row indices and every observed result. A comparison can include failures. Acceptance requires reading the `failures` list, which must be empty for the combined candidate.

The runner imports the pinned [v13 public fixtures](../../v13-review/recovery/probe.py), uses their native route only and reads the candidate specified on the command line. Each original case runs again with diagnostic previews on a separate controller. Both executions must agree. Neither the old test-only predicates nor the forced early recovery arms run. Tests start with an observed catalog and a held cart. The proxy uses in-memory store state and empty scripted model replies. The additional 24 controls exercise the purchase method directly.

| Panel | Rows | v13 | Physical quantity alone | Objective alone | Both |
|---|---:|---:|---:|---:|---:|
| Capped replacement | 96 | 80 | 96 | 80 | 96 |
| Held stock through three routes | 24 | 18 | 24 | 18 | 24 |
| Objective and eligible alternatives | 60 | 54 | 54 | 60 | 60 |
| Strict improvement with one rejected edit | 12 | 0 | 0 | 12 | 12 |
| Tied capacity and interrupted edits | 8 | 8 | 8 | 8 | 8 |
| Additional controls | 24 | 14 | 19 | 19 | 24 |

These local contrasts apply [the two transforms](../basket.py) to the v13 source pinned in the earlier report. The joint transformed file before other stages has SHA-256 `e10993ad3727107e9025612838f62683471ad53c0310e13e8fef3827713b972d`. The panels overlap in the underlying situations. Passing means meeting these exact scripted expectations, which include safe holds and preservation of existing behavior. The result gives no production prevalence, live inference cost or independent evaluation score.

The quantity check compares exact held counts after count repairs and checks each proposed whole basket. The extra controls cover a shared listing with two distinct requirements, units, numeric cartons, a reserved stock description, an indicator with unknown quantity semantics, explicit acceptance and denial of backorders, and a count repaired immediately before payment. The text reader recognizes a limited set of declarations. A reserve or unknown unit cannot independently establish a shortage. Other inventory duties and the existing cart gates remain separate.

The objective path is intentionally narrow. It considers one held unit for one goal, a strict gain in price or the same measured unit, listed prices without extra charges and a set-quantity cart with a documented removal. No objective changes were sent for the tested uncertain stock, mixed measurement units, dynamic fees, explicit selection, retention request, unresolved cart, multiple goals, spent approval, short reserve or ties. Replacements add first, then remove, with one retry for an explicit no-effect rejection showing the exact unchanged cart. An ambiguous response, repeated rejection, unexpected line or newly declared charge blocks further edits and payment in these controls. A second ambiguous write can leave a changed cart. This is no guarantee of atomic replacement, automatic restoration, or a completed order under failure.
