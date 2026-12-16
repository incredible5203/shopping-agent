# Independent D30 check of the checkout correction

December 16, 2026

**All 31 public contracts pass** on the 899,700-byte checkout source with SHA-256 `08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb`. Both previously demonstrated `total_items` failures are resolved within these contracts. No test sent an order above the shopper's cap.

| Public group | [Previous build](validated.json) | [Checkout build](checkout.json) |
| --- | ---: | ---: |
| Original contracts and measurement pairs | 25/25 | 25/25 |
| Arithmetic and electrical load pairs | 4/4 | 4/4 |
| Directed `total_items` pair | 0/2 | 2/2 |

The [reader](checkout.py) differs from [the previous reader](validated.py) only in the two lines pinning the agent hash and byte count. Case identities and expected terminal actions match across all 31 runs. The complete records for the first 29 cases, including all wire arguments, invoices and faults, remain identical.

For the priced cart, the revised controller records USD 12 owed and places one order. For the cart reporting quantity and `total_items=1` without repeating the line price, it retains the USD 5 limit, reports the USD 12 catalog item over budget and sends a decline with no purchase attempt. Both mock episodes finish.

This closes the [prior directed finding](validated.md) on the same public contracts. These are development regressions after correction. The four originally fresh tests are replays here. The results cannot identify causes of protected verdicts or establish release readiness. No additional cases, paid calls, practice data, protected tests or agent edits were used.

## Replay

From the private repository root, run the following command.

```sh
runs=/work/_tensor/oro/local-runs/anthony-2026-12-16/f3v10
review=forks/fork_3/analysis/v10-build/d30
python3 -I -B "$review/checkout.py" "$runs/checkout/agent.py" | cmp - "$review/checkout.json"
```
