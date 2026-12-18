# fork_4 v24 implementation and preservation checks · December 18, 2026

[Decision](../../update-plan-agent-v24-2026-12-18.md) · [Approved comparison](../v24-plan/out/verified.json) · [Physical build gate](out/build.json) · [Verification](out/verified.json)

## Identity and the correction before freeze

The plan at `dfccbff938e7106a387cd4a46ce1a9d3ae2f2e01` selected `CFLTG`. First source `f372afd844a921cf7d439610b0f0a679753c2e51` reproduced all 892,285 planned bytes with SHA-256 `ca747ca932a249850e95431e60e8e5fcb2c4a6d552ae78991b8338bf0d63cc11`.

* `Runtime.act` carries a recognized warning about a change of currency through an identical edit. It uses the existing key, line and receipt checks. A current, explicitly released payment can still be retried.
* `CartLines.field_answer` accepts a bounded exact short value. The ordinary interview keeps the blocking flag for malformed or stale replies, explicit stop signals and rejected structured answers in a single-item, single-contact context. The new `CartLines.field_halt` is shared. Approval and basket identity remain separate.
* `HrCore.check_duties` rejects incompatible burgundy and magenta offers before the buyer receives them.

The [new jacket cases](out/stages-items.json) exposed **two lost normal purchases** in the approved candidate. At limits 10 and 15 the buyer replied `Rip-stop.`. The word boundary after a hyphen caused `field_halt` to read `stop` as a separate instruction. The receipt was current, and `set_quantity` was blocked with `waiting_field=True`. The shopper's material exactly matched the only listing. We stopped the first build checks, kept the counterexample and restarted the full checks for the correction.

The [42 compound cases](out/stages-compounds.json) repeat this on two values and two ordinary interview limits. The original change lost four valid purchases. A loose negative lookbehind restored them but sent four wrong orders when the actual material differed. The [chosen correction](revision24.py) permits the ordinary path only for the entire exact displayed compound ending in `-stop`, with a single row, an alphabetic prefix outside the stop list and limited punctuation. A command in a second clause, stale or conflicting reply, negation, question and plain `Stop.` still block. Short interviews still miss the compound. No added permission or short-form acceptance follows from this exception.

Final source `29c131c939dc5464a5ca5ce9f4262369358e5b8e` and the distribution use SHA-256 `46fe57fe01e443b1b27e7c4d71784e3656773b9d65799e6c6e65961af995b732`, 892,546 bytes. The increase from v23 is 2,656 bytes. There are 7,453 usable bytes below the strict bound. Only `field_halt` changed after the pilot. The [verifier](verify.py) compares the methods structurally.

## Independent episodes and action boundaries

[Fresh stores](independent24.py) test the frozen v23 control and both physical files. [Stages](stages.py) independently rebuild the original candidate, C, corrected CFLG and corrected CFLTG. The new cases include receipt timing, a change of total, loss of authorization, shopper withdrawal, stale communication, compound property replies and incompatible product descriptions. Each comparison checks every action and argument, including message text. No benefit is credited solely for declining.

| Cases | Valid in v23 → v24 | Wrong in v23 → v24 | Completed | Model requests in v23 → v24 |
| --- | ---: | ---: | ---: | ---: |
| [112 item questions](out/new-items.json) | 16 → 20 | 32 → 8 | 112 | 724 → 722 |
| [42 compound values](out/new-compounds.json) | 4 → 4 | 24 → 0 | 42 | 292 → 292 |
| [288 payments](out/new-prices.json) | 84 → 84 | 36 → 12 | 48 | 2,208 → 2,208 |
| [24 offers](out/new-offers.json) | 7 → 7 | 5 → 3 | 24 | 192 → 190 |
| [28 permissions](out/new-consent.json) | 4 → 4 | 0 → 0 | 28 | 270 → 270 |

The 240 injected payment refresh paths end at the attempted next transmission. The 84 valid outcomes in that panel are necessary retries. The cases can overlap with earlier diagnostics. These are scripted tests, with no live model billing. The unchanged and corrected cases retain their per-case grading, including ungraded stock and ambiguous choice paths.

After pinning the correction we added [36 further cases](additional24.py). They include a different compound, whitespace and case changes, a mismatched row, a leading command, conflicting response fields and an interrupted answer. [The results](out/additional.json) retain all six valid purchases and add one, reduce wrong purchases from 18 to zero, finish all 36 and use 249 requests instead of 250. Both physical files agree. Every examined case now belongs to development.

**Release remains on hold.** In the new item panel, eight wrong orders remain after long interviews. Four response types are involved. A blank answer, a different material and a replacement clear the deferred term. A bare affirmative leaves it unresolved. The short route misses eight valid replies across compound values, two words, a polite suffix and a full sentence. Twelve repeat attempts follow an unavailable listing and an unchanged edit. Three wrong offers remain. The earlier overlap tests still include ten risks. We have no new qualifying result or paid score.

## Preservation and provenance

The [builder](builder.py) checks the selected source against the committed plan plus the single correction. The [build gate](out/build.json) passed 428 shared comparisons. The [source](out/originality-source.json) and [distribution](out/originality-distribution.json) independently passed 118 peer comparisons across 104 distinct hashes. All 1,378 functions have a static path. No new method collision, newly unreachable change or unexplained match was found.

[Physical comparisons](physical.py) load the actual file being checked and preserve intermediate controls. Each file has 67 reports, covering 54 planning jobs, ten selected comparisons, two historical and seeded edit studies and a pending-state comparison. Each legacy report seals the verified original rows before substituting the candidate identity and computing the corresponding digest. The first dependency graph invocation bound the earlier literal hash when it ran as a standalone script. The corrected driver binds the source hash to both the imported and standalone index. It checks the shift in source locations and the new read of `named_rows` by recalculating the graph. Every other behavioral comparison retains its original rows and grades. Paired timings are measured separately.

[Both physical runs](out/verified.json) require 523 observations, 511 graded, 504 correct, 211 supported purchases, zero prohibited orders, 2,367 requests and 27 matching traces in the common suites. The [source replay](out/history-source.json) and [distribution replay](out/history-distribution.json) preserve the same 74 histories, including 65 exact episodes and all 44 credited. Replays stop at the first changed request. The 540 older v20 tasks are a separate historical observation set.

## Reproduce

Run from `private/oro` on the committed build in a disposable checkout, with the original local recordings for the full rerun. First check saved records. The remaining commands replace local reports. Peer counts and measured times can vary.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v24-build
lab=/tmp/oro-f4-v1/v24-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
mkdir -p "$lab"
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/builder.py"
python3 -IB "$z/measure.py" "$recordings" 9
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
for op in compounds items offers consent prices
do
  python3 -IB "$z/independent24.py" "$op" > "$z/out/new-$op.json"
  python3 -IB "$z/stages.py" "$op" > "$z/out/stages-$op.json"
done
python3 -IB "$z/additional24.py" > "$z/out/additional.json"
python3 -IB "$z/verify.py" > "$lab/verified.json"
```

The [freeze driver](freeze.py) requires a verified committed build, checks prior bytes, repeats the shared gate and invokes the common writer once. It refuses to overwrite an existing version. No paid evaluation, qualification or submission is part of this procedure.
