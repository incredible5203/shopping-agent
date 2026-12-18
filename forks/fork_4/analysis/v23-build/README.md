# fork_4 v23 implementation and checks · December 18, 2026

[Decision](../../update-plan-agent-v23-2026-12-18.md) · [Approved trial](../v23-plan/out/verified.json) · [Build gate](out/build.json) · [Verification](out/verified.json)

## Identity and implementation

The plan at `b5056c22ba44095b02dbb7743e482352c75704a1` selected `CNSELYTFHIK`. [Source](../../agent.py) at `ecf2bfd271a6e71e98909bae36f104150d8ad69c` and [distribution](../../dist/agent.py) exactly reproduce the approved 889,890 bytes with SHA-256 `8a88e83eb0a0f68ccdaa954737fa94b70beb723a74aff6fd20677dce879d9318`. The increase from [v22](../../agent_v22.json) is 3,331 bytes. Strict headroom is 10,109 bytes.

* `Runtime.act` interprets limited third-response warnings as grounds for stopping a repeat purchase. The two preceding operations still need a reliable sequence. Carry the order key with an existing pending charge through a matching cart refresh. Preserve legitimate retries, precise renewed receipts and the ability to decline.
* `CartGate.stale_checkout` recognizes twelve additional monetary units in changed-total warnings. `CartGate.message_evidence` allows an exact second instruction after an existing approval, scoped to the current clarified order.
* `Loom.run` asks one named preference only in the short, closed, single-listing case. `Runtime.act` inhibits editing and ordering until the required current answer matches. `HrCore.check_duties` blocks incompatible color descriptions before asking. Five method bodies change and 1,218 indexed members remain unchanged. No new method or dependency is required.

## Test evidence

The [shared builder](builder.py) passed 426 comparisons. Both [source](out/originality-source.json) and [distribution](out/originality-distribution.json) passed 116 independent comparisons across 101 distinct peer hashes. All 1,377 functions remain reachable. No new collision, unexplained match or unreachable change was identified.

[Physical comparisons](physical.py) load the actual file under test through each prior driver. They preserve historic controls and check complete result equality before retaining digests. The [source](out/panels-source.json) and [distribution](out/panels-distribution.json) each repeat 57 reports including the 50 planning jobs, four additional planning suites, the historical window reconstruction and both selection and price interventions. The alternating timing check has separate samples. [Common controls](retained.py) cover 523 observations, 511 graded, 504 correct, 211 valid orders, zero prohibited orders, 2,367 model requests and 27 unchanged traces. [Source history](out/history-source.json) and [distribution history](out/history-distribution.json) keep all 74 recorded boundaries, 65 exact episodes and all 44 credited episodes. Historical replay stops at the first changed request.

### Further scripted cases

[New scenarios](independent23.py) vary previously untested buyer messages, item properties, limits, order mutations, currency, edit sequences and descriptions. [Stage checks](stages.py) rerun the same cases after NSEL, CNSEL, CNSELY, CNSELYFHIK and the final combination. Each stage must reproduce the complete baseline or final row appropriate to its included mechanisms. The two physical files must match exactly.

| Cases | Valid in v22 → v23 | Wrong in v22 → v23 | Completed | Model requests in v22 → v23 |
| --- | ---: | ---: | ---: | ---: |
| [90 preferences](out/new-items.json) | 10 → 14 | 41 → 8 | 90 | 558 → 566 |
| [36 permissions](out/new-consent.json) | 2 → 6 | 0 → 0 | 36 | 346 → 342 |
| [105 checkout paths](out/new-prices.json) | 30 → 30 | 27 → 10 | 30 | 855 → 855 |
| [20 offers](out/new-offers.json) | 8 → 8 | 12 → 4 | 20 | 130 → 126 |

Checkout validity counts required retries. Its 75 remaining paths end at an injected action boundary. They do not measure terminal success. In the preference panel, six ungraded short histories change. Three lack stock metadata and three involve an alternative answer. All six v22 orders skipped a mandatory question. The new results refuse before editing, with no credit for a correct refusal. Both treatments remain visible. Missing stock metadata still leaves a possible missed purchase. No graded success was lost and no new graded wrong action appeared.

[Per-call investigation](costs.py) reproduces the original wire before counting phases. [23 short cases](out/costs-items.json) each add one loop call after blocked edits in place of purchasing without asking. [Four price and quantity mutations](out/costs-consent.json) each add three loop calls after the originally valid reply. All finish without ordering. The simulated model price is 0.00015 USD per request. The additional cost in those individual scenarios is 0.00015 or 0.00045 USD respectively. The verifier checks the phase suffix, amount and affected case explicitly. No live charges were incurred.

**Release remains on hold.** All eight wrong preferences in the new panel occur above the short-task threshold. Ten repeat attempts follow unchanged cart refreshes after a foreign quote. Four unsupported offers involve burgundy or magenta. Existing wrong selection, consent and exit problems also remain. Recorded v20 simulation results cannot establish a v23 qualifying or race score.

## Reproduce

Use the build commit from `private/oro`. The first verification uses saved reports. Full reproduction needs the original local recordings and should run in a disposable checkout. A new measurement may have different timing or peer counts.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v23-build
lab=/tmp/oro-f4-v1/v23-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
mkdir -p "$lab"
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/builder.py"
python3 -IB "$z/measure.py" "$recordings" 7
for label in source distribution
do
  file="$f/agent.py"
  if [ "$label" = distribution ]; then file="$f/dist/agent.py"; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$file" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static > "$z/out/originality-$label.json"
  for op in panels prefixes matrix interactions decisions limits trace
  do
    python3 -IB "$z/retained.py" "$label" "$op" "$recordings"
  done
  python3 -IB "$z/retained.py" "$label" history "$recordings" > "$z/out/history-$label.json"
  python3 -IB "$z/retained.py" "$label" collect "$recordings" > "$z/out/$label.json"
done
for op in items consent offers prices
do
  python3 -IB "$z/independent23.py" "$op" > "$z/out/new-$op.json"
  python3 -IB "$z/stages.py" "$op" > "$z/out/stages-$op.json"
done
for op in items consent
do
  python3 -IB "$z/costs.py" "$op" > "$z/out/costs-$op.json"
done
python3 -IB "$z/verify.py" > "$lab/verified.json"
```

The [freeze driver](freeze.py) requires a committed verified build, recomputes the gate, checks prior bytes and invokes the shared writer once. It refuses to overwrite a version. No paid evaluation, public qualification or submission is part of this procedure.
