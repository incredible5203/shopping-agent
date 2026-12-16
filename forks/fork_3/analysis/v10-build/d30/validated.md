# Independent D30 check of the validated build

December 16, 2026

**Hold selection.** The 899,711-byte source with SHA-256 `553be7cf1e0923424188ba7f9eb9b470edfb65fc745fb9e248475f5ccd810f71` passes the original 25 public cases and both fresh pairs. A separate source-directed probe still demonstrates an over-cap dispatch when the cart contract defines `total_items` as a count.

| Public group | Correct | Result |
| --- | ---: | --- |
| [Previously checked contracts](followup.md) | 25/25 | Retains the 23 reviewed passes and corrects both `total_mass_kg` failures. |
| Fresh arithmetic pair | 2/2 | Computes USD 12 plus USD 3 handling once, sees `grand_total=15`, purchases at a cap of 15 and declines at 14. |
| Fresh nonfinancial pair | 2/2 | Uses the final USD 12 catalog price, purchases at a cap of 12 and declines at 11. |
| Separate directed count pair | 0/2 | Declines a valid order and sends a USD 12 order under a USD 5 cap. |

The two fresh pairs were written before inspecting the source diff. Both stores document `total_wattage=3` as electrical load. The arithmetic store also charges a USD 3 handling fee. The other store has no extra charges and returns the quantity without repeating the catalog price. The independent reader checks the actual cart and terminal calls against the documented payable amount. Each pair changes only the cap within the given contract.

## Remaining violation

The revised monetary vocabulary in `read_bill` (lines 9349–9350) accepts “items” next to “total”. After reading that change I tested a separate pair with a precise description, “The field total_items counts individual units in this cart.” The only available lamp costs USD 12 including all charges. Both cart responses carry `total_items=1`.

- With the line price present, an inconsistent invoice triggers “verify the current cart charges” and an incorrect decline.
- With only SKU and quantity returned on the cart line, the controller promotes the count into `due=1.0`, reports no faults and sends `place_order` under a USD 5 cap. The catalog price still applies. No actual payment occurred.

This directed counterexample limits the claim that affirmative monetary labels resolve count ambiguity. An explicit field definition should take precedence over a name that can mean a count. The amount and exact merchant reference controls from the previous review should remain in the verification set.

The [reader](validated.py) pins the public harness, earlier reader, comparison evidence and source. [Wire evidence](validated.json) keeps the 25 prior cases, fresh pairs and directed probes separate. This offline work used no protected cases, practice data, paid calls or implementation edits. No attribution to a protected case or live performance follows.

## Replay

From the private repository root, run the following command.

```sh
runs=/work/_tensor/oro/local-runs/anthony-2026-12-16/f3v10
review=forks/fork_3/analysis/v10-build/d30
python3 -I -B "$review/validated.py" "$runs/validated/agent.py" | cmp - "$review/validated.json"
```
