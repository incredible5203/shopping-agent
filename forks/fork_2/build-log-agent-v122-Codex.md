# Train v122 implementation and local verification

22 December 2026 in Berlin · [Decision](update-plan-agent-v122-Codex-2026-12-22.md) · [Source generator](analysis/v122-build/implement-Codex.py) · [Evidence guide](analysis/v122-build/README-Codex.md) · [Validation](analysis/v122-build/validation-Codex.json)

Train v122 uses 899,890 bytes. Its SHA-256 is `0db5081d4582d288d7199536aac25480148f7f64f59baf16e2337360092ad4a2`. It leaves 109 bytes of growth under the strict limit. Frozen v121 remains unchanged at 899,975 bytes.

## Behavior

* `Request.read_items` restores a complete explicit requirement for one item when the model returned an unrelated wish and omitted the mandatory list. It keeps both the wish and the recovered condition. The lookup, exclusion, owner and literal boundaries remain in force.
* `Runtime.act` examines a positive line before the seller receives a uniquely identified, explicit add operation. The recognized two-way add/remove enum, the current observation, the record attribute map, a live literal property and a confirmed objection must agree. `edit_hold=CART_VETO` returns before the external call. The branch does not manufacture seller state, erase a refusal, or reinterpret a quantity setting as an increase.
* `Interview.apply_instruction` restores the existing amount and its strictness on the additional eligible reply “I approve. Please pay now.” A new amount takes precedence. The change itself supplies no payment right.

## Amendment during the build

At `53bd9f1acebcf7e14265a29e1529ab087b2d8886` the 899,974-byte proposal reconstructed exactly. Its extracted `Item.active` comprehension had the same normalized structure as one unpublished function in another line. The [first independent result](analysis/v122-build/initial-comparison-Codex.txt) failed. That program was discarded. Four existing sites keep their original v121 expressions. The pre-dispatch veto builds its own list once in the same order, retaining duplicates and filtering dropped requirements. Ten assignments in `note_reply` and `apply_instruction` now use the existing `hold_payment(turn, term)` closure. Each evaluates its previous expression once and writes both fields in the original order. The generator expands every call back to the exact prior assignment. No helper, prompt or policy was taken from another line.

The amended program went through the full comparison again. The independent pass found zero extra matching functions and zero extra matching paragraphs in 198 comparisons after accounting for 354 public sources. The common builder and independent adapter results are recorded in [development](analysis/v122-build/development-Codex.json) and [history](analysis/v122-build/history-Codex.json). All 49 current cases passed. Checks covered 67 duties, 56 holds, 21 page comparisons and nine resource scenarios. Earlier diagnostics still have failures, including 3/4 approval proof, 1/4 interview, 5/7 purchase validation, 15/25 v10 cases and 38/42 v21 cases.

## Paired observations

| Controlled input | v121 | v122 |
|---|---:|---:|
| Interleaved and separate runs in eleven stores | 3,880/3,880 | 3,880/3,880 |
| Full entry with duties and products | 180/232 | 206/232 |
| Full entry at the higher simulated tariff | 172/232 | 172/232 |
| Product and approval conditions | 316/464 | 384/464 |
| Second appliance store | 200/384 | 286/384 |
| Restart with material requirement | 136/384 | 220/384 |
| Omitted requirement with another wish | 80/288 | 152/288 |
| Independent property and operation combinations | 256/384 | 288/384 |
| Quantity direction, changes and sellers | 55/70 | 57/70 |
| Valid alternative after unsuitable suggestions | 26/104 | 104/104 |
| Reapproval and price movements | 360/432 | 364/432 |
| Compound replies | 72/108 | 76/108 |
| Replacement after renewal | 192/192 | 192/192 |

The 26 additional successes in full entry were product cases. The 128 duty cases remained correct. Ordinary simulated accounting changed from 2,016 to 2,010 calls, 248 to 232 contacts and 1,176 to 1,082 steps. Eight newly successful visits needed more model calls individually, up to five extra requests or $0.00075 at the simulated tariff. The higher tariff left 60 omissions. Every prior success in these paired comparisons was retained. The overlap between panels precludes combining them into a race rate.

## Dependencies and uncertainty

The [map](analysis/v122-build/map-Codex.json) reconciles all 20,128 previous scoped bindings. Of those, 19,897 retained their use sites, 36 moved, 68 now participate in both scopes and 127 changed. The new [graph](analysis/v122-build/graph-Codex.json) has 38 classes, 1,297 functions, 2,154 compiled scopes, 20,135 name bindings, 58,458 sites and 621 fields. There are 272 fields with multiple writers. The [flow index](analysis/v122-build/flow-Codex.json) records 47,149 loads with 1,713 having multiple potential origins.

Two profiles agreed on all 1,222 observed visits. The first saw 3,494,931 accesses across 315 of 325 tracked Loom fields. Only three read counters in `CatalogRows.owner_of` varied by 172. [Seed controls](analysis/v122-build/owners-Codex.json) isolated the varying caller to the short-circuit generator in `Interview.adopt_labels`. Seeds 0 and 11 produced the same visit outcomes. Ten tracked fields were unobserved, so no complete dynamic coverage claim follows.

The local challenge still has 68 omissions. The separate compound reply set has 32 unauthorized payments, and the product entry set has 26 unsuitable edits. These tests are scripted. This build makes no live-performance claim and involved no submission or new paid calls.
