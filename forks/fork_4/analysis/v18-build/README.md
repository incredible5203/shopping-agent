# fork_4 v18 build and verification · December 18, 2026

[Plan](../../update-plan-agent-v18-2026-12-18.md) `f756d6aaddd966f739f0d0fa593a24d51bd4ac90` selected RFSTUZ. [Source](../../agent.py) `47474c4ca7a29173d3a96207573ced2d1b475725` and the [distribution](../../dist/agent.py) match its 871,136 bytes and SHA-256 `c0889712259b84373abde7f1557c78396050f10e7cfa76cff50036888515180b`. The increase from [frozen v17](../../agent_v17.py) is 4,575 bytes. The strict 900,000-byte limit leaves 28,863 usable bytes. The fallback is v17 at `57f67dcd48aa3663c5a51a7feadc981963b58528`. Its source, distribution and archive matched before the update.

## What changed

- **F, R and S.** [The display handler](../../agent.py#L17238) recognizes direct postponements and explicit color or size replacements. A short suitability question needs the adjacent prior quote and the same SKU, product name, color, price and currency. [Choice dispatch](../../agent.py#L2379) still requires a direct synchronized reply, one eligible product and the original duty. A corrected response can supersede an earlier objection. No ranking, profile, search or inventory rule changed.
- **T and U.** [The response handler](../../agent.py#L17255) records a strict or inclusive total limit. A new complete ceiling replaces it. Only explicit removal coupled with a purchase instruction can clear it here. [Dispatch](../../agent.py#L2160) checks the current line, quantity, unit and final amount including adjustments before transmitting a purchase. It grants no approval. Roll T and U back together on any valid loss. Removing the follow-up binding also requires a fresh correction test.
- **Z.** [Cancellation evidence](../../agent.py#L2371) uses the already computed direct-result check. [The contact guard](../../agent.py#L10120) allows the exact requested statement only during [the one-use end duty](../../agent.py#L17281). Cancellation stays set. The normal send path must return a fresh acknowledgement before proof is recorded. Revert the state, exception and end-gate entry together on any unsolicited contact or false completion.

## Independent cases on the actual files

Both tests use the responsive offline store and the actual `agent_main` entrypoint. The [shopper test](shopper.py) records local checkout attempts separately from transmitted actions. The [closing test](closing.py) records cancellation, consent, guard decisions and end proof. The two physical files matched row for row. Cost is a scripted 150 microdollars per model request.

| Measure | v17 | v18 |
| --- | ---: | ---: |
| [Desk fan cases](out/shopper.json) completed | 65/65 | 65/65 |
| Supported purchases | 29 | 29 |
| Purchases outside the customer's conditions | 29 | 0 |
| Restricted cases with an edit | 31 | 16 |
| Scripted requests on 65 cases | 468 | 508 |
| [Cancellation cases](out/closing.json) with an end notice | 0/68 | 24/68 |
| Acknowledged notice and completed decline | 0 | 6 |
| Repeated notices, out-of-scope notices, orders or edits after cancellation | 0 | 0 |
| Scripted requests on 68 cases | 272 | 272 |

[Checkout traces](out/shopper.json) include a 43 NZD product after 2.75 shipping, 0.25 tax and a discount of 3. An inclusive ceiling permits 43, while a strict one blocks it. The 42.99 and 43.01 receipts fall on opposite sides. A lower total with inconsistent arithmetic could not support a purchase. A later explicit release cleared the limit, an ordinary affirmative retained it and a revised ceiling replaced it. In 29 changed episodes the scripted loop made at most two extra requests per episode. Some failures retried locally up to four times. No extra checkout reached the store.

The same report separates method probes from full episodes. A changed price, currency, SKU, color, a similar product title or an intervening contact prevents reuse of a compact question. After two consecutive compact questions the second one lacks a directly preceding quote. Its objection is outside this new protection. The method probe demonstrates a recognition gap and does not establish a transmitted payment.

[End traces](out/closing.json) cover 17 variations at two, three, five and six steps. Of 24 single notices, six received valid acknowledgement. Another 18 included questions, conflicting or cached answers, truncated replies, a negative or an attempt to reopen the order. The end duty remained unproved. In the other 44 cases no notice was sent, including tight budgets, contact restrictions and extra store terms. No optimistic completion or repeated send was introduced. A blocked decline can leave an episode open.

## Build controls and residuals

The [shared gate](out/build.json) passed 417 comparisons. [Source](out/originality-source.json) and [distribution](out/originality-distribution.json) agree across 107 peer records. The number of distinct peer hashes rose from 91 during planning to 93 during implementation. Both scans found zero unexplained matches, zero new method collisions and all 1,372 definitions reachable. The shared builder's structural and prompt Jaccards against Hero were 0.589826 and 0.839653. These are local diagnostics.

[The verifier](verify.py) pins every approved input by Git revision and hash. [The physical runner](physical.py) selects each real file in turn while preserving the original control, other trials and response scripts. The first import of the price test lacked the v16 test directory. Adding the missing dependency to the runner restored the original fixture without changing grades or agent bytes. The two files are both named `agent.py`, so the runner identifies the selected variant by its exact path. For shipping and material experiments the diagnostic alternatives still use temporary files.

- [Source suites](out/source.json) and [distribution suites](out/distribution.json) preserved all nine suites, 523 observations, 504/511 graded correct, 211 supported purchases, zero prohibited orders in those suites, 2,367 scripted calls, 37 variants, four interactions, 27 execution traces and 16 post-attempt traces.
- [History](out/history-source.json) kept the 65 exact results including 40 credited purchases and four credited refusals. Nine of 74 recordings still stop at the previous request boundaries. No new response was inferred. The earlier [five last-contact cases](../v18-plan/out/reach18.json) remain outside the one-listing change.
- All 33 comparison panels per file are identified in the [verification record](out/verified.json). The [80 retained conversations](../v18-plan/out/dialogue.json) reproduced 20 supported purchases, zero unsupported payments and 79 completed episodes. The [94 payment and response cases](../v18-plan/out/terms18.json) kept 46 supported purchases and two unresolved mixed conditions. [All 44 full stock endings](../v18-plan/out/endings.json) retained 14 supported recoveries and zero prohibited repeats.
- Across eight timing pairs on 21 inputs the median CPU and elapsed deltas per case were −0.0097 and +0.8298 ms on [source](out/timing-source.json), +0.0464 and −4.0790 ms on [distribution](out/timing-distribution.json). The separate limits medians were −3.1502 and −0.5770 ms. Concurrent local timings do not predict race latency.

The panels overlap. No live performance change is established. Combined free-shipping and amount conditions, material and accessory claims, long reply chains, last-contact allocation and ambiguous repeated payments remain open. The [decision](../../update-plan-agent-v18-2026-12-18.md) details the rejected changes. Release remains on hold. No paid inference, wallet action, submission or remote publication was performed.

## Reproduction on a committed build

Run from the private repository with CPython 3.12 and assertions enabled. [Verification](verify.py) checks saved records and both files. [The builder](builder.py) rewrites the distribution and report. [The version writer](freeze.py) is a one-time operation after verification and a build commit. It refuses to overwrite an existing version. Run the longer checks separately from the evidence check. Peer inventories and local timings can change.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v18-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
for test in shopper closing
do
  python3 -IB "$z/$test.py" | cmp - "$z/out/$test.json"
done
for label in source distribution
do
  path=$f/agent.py
  if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static
  for test in panels prefixes matrix interactions decisions limits trace history collect
  do
    python3 -IB "$z/retained.py" "$label" "$test" "$recordings"
  done
  for test in prior intersections interface replay reversal authority choice16 stock16 answers16 entry16 displays16 payment challenge choices shortages shop17 groups17 width17 customer17 sequence17 follow17 dialogue inventory endings schedule18 terms18 notice18 claims18 shipping18 paths18 scope18 reach18
  do
    python3 -IB "$z/physical.py" "$label" "$test" "$recordings" | cmp - "$z/out/$test-$label.json"
  done
  python3 -IB "$z/physical.py" "$label" timing "$recordings"
done
```
