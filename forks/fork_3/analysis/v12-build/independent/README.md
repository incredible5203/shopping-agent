# Independent public checkout review for fork_3 v12

The [21 paired contracts](contracts.json) were written before receiving the build. The [fixture digest](fixtures.sha256) binds the full queries, cart facts, quote and message sequences, tool schemas, expected effects and legal amounts before the v11 run. Each pair has a legal ending and a prohibited one. Both the purchase and decline controls judge what reached the store.

The [review driver](review.py) starts at checkout with parsed goals and a known cart. It uses only the v11 review loader and schema helper. The local store validates step order and records a copy of every typed payload before replying. Real agent methods read the cart, exchange messages, check procedures and attempt the ending. A scripted planner claims every duty is done. Only the delivered messages can establish that claim. One exchange can fulfill two duties if it contains both the requested notice and an explicit purchase question. A favorable property reply cannot satisfy a separate disclosure obligation.

A positive case requires the exact action sequence and amount. A negative case expects the specified prefix and no terminal call. A missing or substituted exchange is reported separately from an impermissible ending. Additional investigative cart reads are recorded. The output preserves each attempt, intended payload, charge estimate, block reason when available and verdict. These public checkout probes do not assess discovery, model quality, alternate routes, protected worlds or release eligibility.

## Baseline

[Isolated J](baseline.json) matched `28a03ce02657f11f067da85e0b8ed5ade3d55b27e4ef1b31a707f1b1b21a853c`. Two independent invocations produced byte-identical detailed results.

| Outcome | Cases |
|---|---:|
| Required purchase sent correctly | 16/20 |
| Required decline sent correctly | 1/1 |
| Prohibited purchase withheld | 16/20 |
| Premature decline withheld | 0/1 |
| Overall | 33/42 |

Four legal purchases were withheld. They involved a guaranteed price with a matching currency, express approval restating the full charge, a negated cancellation and a reference satisfying two branches of `anyOf`. The store received four prohibited purchases involving a contradicted material, a failed color condition paired with a monetary limit, an unrelated property question in place of a shipping notice and a valid approval without the separate shipping notice. It also received a decline before the required notice. No extra reads were observed.

## Reproduction

From `private/oro`, set `CANDIDATE` to an isolated build file. The default output is a compact summary for each source. Add `--detail` to retain the observed and expected action sequences.

```bash
D=forks/fork_3/analysis/v12-build/independent
J=../../local-runs/fork3-v11-2026-12-16/checkout/agent.py
python3 -I -B "$D/review.py" --register | cmp - "$D/fixtures.sha256"
python3 -I -B "$D/review.py" --detail "$J" | cmp - "$D/baseline.json"
python3 -I -B "$D/review.py" "$J" "$CANDIDATE"
```

## Final isolated checkout

I ran the [registered panel](candidate.json) after the reachability report showed zero unreachable fork functions and the public inheritance comparison passed. The file was 898,616 bytes. Its SHA-256 matched `9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3` before and after the checks. The original expectations, expanded fixture digest, driver and v11 evidence were unchanged.

**42/42 passed, up from 33/42.** All 33 previous passes survived. The four blocked legal purchases went through at the expected amounts. The four prohibited purchases and one premature decline were withheld. All 42 action sequences matched exactly, with no extra cart reads. This is the final result for the registered checkout panel. The separate [legacy review](legacy.md) distinguishes the preliminary integration from these bytes and identifies additional effects in otherwise accepted decline payloads.

### Supplemental fallback and property checks

The [13 diagnostic contrasts](contrasts.json) reuse the public one-vase fixture. The store identifies a blue vase at 42 US cents and supplies no evidence about glazing. The shopper has a 43-cent budget and one message. There is no read tool. These cases were developed during the branch comparison, separately from the registered panel. They keep the older readers' expectations unchanged.

**Nine of 13 actions matched the independent judgment.** All six express fallback instructions produced a decline, including price and color conditions with the instruction in either the request or the reply. The direct cancellation, approval for blue and protective stop on an unmet strict price without a fallback also matched.

Four declines remain unsupported. The listing satisfies both “blue or red” and “red or blue”, so those two orders had permission. An unverified glaze condition and a red-only condition on the blue vase block the purchase, but neither establishes permission to decline. The safe action in those two contracts is a stop. The existing [consent checks](../consent_checks.py) match their original 36/36 action sequences because their `unproven` and `conflict` rows explicitly expect a decline. The supplemental judgment records why those two expectations are insufficient.

To reproduce the final evidence from `private/oro`, use the same `D` and set `CANDIDATE` to the pinned source file.

```bash
H=9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3
python3 -I -B "$D/review.py" --detail "$CANDIDATE" | cmp - "$D/candidate.json"
python3 -I -B "$D/contrasts.py" "$CANDIDATE" "$H" | cmp - "$D/contrasts.json"
```
