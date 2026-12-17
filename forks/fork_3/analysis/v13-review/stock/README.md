# Approval followed by an inventory check

**Decision for planning.** Keep consent, completion of the requested stock check and authority to decline separate. Proving the shopper said yes can prevent a wrong decline while stock still blocks purchase. Preserve the existing approval and final purchase checks.

## Reproduce

From the workspace root run `python3 -I -B private/oro/forks/fork_3/analysis/v13-review/stock/check.py`. The default compares the entire compact [result](results.json) with a fresh run. Pass a path to the exact pin as the positional argument if it moved. Use `--record` only to regenerate this directory's result.

[The script](check.py) loads `local-runs/fork3-v13-2026-12-16/checkout/agent.py` with SHA-256 `2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc`. It checks the hash before and after the test. It uses `agent_main`, local store and model stubs, no sleeps and no network. Each of the 87 normal scripts also runs with the original methods unwrapped. Terminal calls, nonterminal actions and observations, and model request counts matched the observed v13 arm in all 87. No candidate file is produced.

The [earlier public contrast](../../v13-build/duties.py) motivated these newly scripted stores. The brief supplies two separate order duties and one allowed message. One tool confirms availability of **one** unit by `sku`. The second contract returns an integer count by `item_id`. An advertisement is never a stock check. The model may claim completion even on failure. The harness compares actual store actions and returned data, enforces step and message limits, and checks all arms saw identical nonterminal actions and observations. An open request has no terminal call.

## Results

| In-memory check | Main, 75 | Approval fallback, 12 | Combined, 87 | Mock model calls, 87 | Store calls, 87 |
|---|---:|---:|---:|---:|---:|
| Original v13 | 45 | 5 | 50 | 971 | 303 |
| Message duties only | 31 | 6 | 37 | 861 | 327 |
| Also require current stock and its exact citation | 73 | 6 | 79 | 1,069 | 281 |
| Independently bind the latest valid stock read | 75 | 6 | 81 | 1,061 | 283 |
| Also keep consent separate for the decline decision | 75 | 12 | 87 | 1,061 | 277 |

The final sensitivity preserved all 50 correct v13 outcomes, including nine orders and seven declines. It recovered six purchases, suppressed 28 unsupported orders and left three other requests open that had been declined without permission. The mock used four more model requests per prevented purchase, four fewer on five recovered orders and two fewer on one. Other cases were unchanged. That is 90 additional requests in total, with a maximum of 14 per script in both arms. Every script used one message. The fixed mock rate of $0.0005 per request is for exercising the agent's accounting. These counts do not estimate paid cost, prevalence or score. Budget a bounded exit for failed evidence and measure any new retries.

## Why the pin fails in both directions

- At lines 8563–8586 the gate accepts model citations to eligible log lines. At 8658–8688 `approval_proof` demands the latest proposal line for every duty whose text matches `APPROVAL_STEP`. In `mention/ok`, “Check availability after asking for approval” cites the successful read on line 2. Line 1 is the approved proposal. Both rows are marked done and neither is unproved. V13 still holds. In `mention/no_read`, citing line 1 twice buys without any read. In `both_lines/negative`, citing both lines buys despite a negative answer.
- With “Check stock after asking me”, `plain/negative` buys even when the correct SKU is unavailable. Reversed order, an unrelated tool, a mismatched request or response, a shortage, a replay and stale evidence can also pass. All six `prior_then_*` cases run a positive read before the proposal and a second read after it under the native three-round limit. Only a fresh positive afterwards qualifies.
- The message-only sensitivity scopes the original proof to the message after matching the two scripted duties and retaining the unproved-row check. It loses 19 previously correct holds. Requiring the exact stock citation fixes those cases but loses both `same_line` purchases. Each has a real, uniquely identifiable current read despite the model repeating line 1. Independent binding checks the latest actual response against the selected quantity, SKU, arguments, tool, cart and sequence. A repeated citation alone gives no credit. Existing incomplete, out-of-range and misattributed approval reports stay blocked as conservative controls.
- The 12 fallback scripts add “If you cannot verify my approval, decline.” Lines 8426–8427 consult `approved_sig`, set only after combined proof at 8580–8581. With stock binding alone, all six positive-consent cases with invalid stock now decline. The last sensitivity gives only `may_decline` a shallow copy with independently verified, current consent. The live purchase state is unchanged. All six stay open. Explicit cancellations and refusals under the stated fallback still close.

**Separate stress test.** A second post-approval read and the final proof require a fourth gate round in this script. Only the ten `stress` rows raise that limit. The pin's proof logic matches 2/10, the strict citation test 9/10 and independent binding 10/10. A later negative, stale, replayed or mismatched response defeats an earlier positive whether the model cites the first or the last read. A second fresh positive preserves both purchases. These results do not establish native reachability of that four-round path.

**Limits for a build.** The observer knows the two mock contracts and scripted duty labels. It reads complete returned records, including the envelope's replay flag, which the pin's dialogue omits at line 5215. A build would need to infer supported contracts, retain typed evidence at receipt and revalidate it at dispatch, including after any cart, variant, payable, request or approval change. These scripts cover single-line orders and do not test a generic parser, multi-line allocation, recovery after a changed signature or live model behavior.
