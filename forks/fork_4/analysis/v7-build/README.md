# fork_4 v7 · verified single-use purchases

[Working source](../../agent.py) · [Built file](../../dist/agent.py) · [Checks](out/verified.json) · [Original plan](../../update-plan-agent-v7-2026-12-17.md) · [v6 control](../v6-build/README.md)

**Working build only.** The same ten missed purchases were recovered on both files. The first implementation failed independent tests and was withdrawn before the source commit. The revised implementation passed the retained checks. The new path was inapplicable to all 74 recorded store contracts. Its live benefit, frequency and cost remain unknown. The latest freeze is v5. No paid evaluation, submission or release took place.

## Scope and provenance

| Input | Commit | Bytes | SHA-256 |
|---|---|---:|---|
| v6, both files | `adece856652369a72edc26d601be88638ed59f14` | 899,982 | `4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906` |
| Planned treatment TAKLBNR | [Plan](../v7-plan/README.md) at `e138ce21f7aece8f3e78af0cfb874639f8d72abc` | 898,951 | `dc71256ad515b72b6272ce338015d160f4d375ec5952a1a5634b27d6334d7b7c` |
| v7, both files | Source input `3714ddfa0fc57a7a2297aa987a26ecfe7cfe1426` | 899,791 | `b1c9cf1ea92d57ca68a53e187577cc4cc66e8dc0e27e3aa3bdf685d1660017f9` |

The [lineage check](out/lineage.json) reconstructs the candidate from committed v6 and verifies the unchanged v0 and frozen v5. The corrected logic needed 901,205 bytes with the two planned spacing passes. Extending the same spacing rule to assignments of simple values brought it 208 usable bytes below the exclusive limit. The fully expanded 906,443-byte diagnostic, the planned spacing and the final text have equal syntax trees, instructions, constants, line mappings and exception regions. A changed condition fails the equivalence check.

### Where payment authority enters and ends

1. [Dispatch](../../agent.py#L2156) records whether the cart change and customer contact had simple, unfinished response envelopes. The [existing reader](../../agent.py#L9987) retains priority. [Message evidence](../../agent.py#L10118) considers the extension only on a single direct reply after withdrawal and amendment handling.
2. [The additional reader](../../agent.py#L9951) requires a direct one-unit request, one permission duty, an immediate question about the current order, one available matching opening item, one identical cart line, consistent price, total and currency, and two remaining steps. It accepts a satisfied spending limit, explicit consent restricted to that item or exact amount, or approval accompanied by a receipt waiver. Equality fails a strict upper bound. No gift-wrap assumption, new ranking rule or choice prompt was added.
3. [The current order key and single-use marker](../../agent.py#L10147) bind approval to the basket. Normal stock, basket, choice and duty checks run before checkout. The next transmitted operation spends the approval. A failed payment cannot restore it. A separate marker limits the post-attempt check to this new authority.
4. [After a nonterminal payment](../../agent.py#L2159), a changed envelope, a financial consequence of leaving or a prohibition can prevent any further store action. The episode then remains open. This action neither confirms settlement nor requests a refund. The checker examines the relevant sentence and its neighbor. It distinguishes a prior closure from a prospective exit. Indirect, more distant, unfamiliar or undisclosed conditions can still escape this bounded check.

## Why the implementation narrowed

| Independent observation | Repair and regression control |
|---|---|
| [Additional terms](independent/fresh/README.md) in free-form or structured product categories admitted six unsupported charges on the first panel and 54 more on the boundary panel. | If present, the category must match the product name or its final noun, with a limited plural form. All 237 forbidden histories and 288 preservation histories in those panels remained unchanged. |
| [A supposed exit](independent/transfer/README.md) could reverse an unsettled payment. The initial candidate triggered 18 reversals and six misleading explanations in one group. | Require four distinct, plain tool contracts, a separate recognized exit, no payment or exit fields, and no fixed arguments. Isolated category and tool checks fixed different failures. Neither alone resolved effects introduced after the attempt. |
| [Merchant responses](independent/approval/README.md) first disclosed a penalty or a ban after checkout. A broad hold also blocked harmless endings. An intermediate version matched the protocol field for completion. | Check the observation separately. Normalize explicit waivers before evaluating the action and the following sentence. Single-sentence handling missed separate conditions. Unconditional carry-over also blocked six neutral endings after past closures. The final correction retained 32 and 16 mandatory exits while suppressing 40 and 32 prohibited commands on the two diagnostic sets. |

The initial implementation was reverted to v6 while the repairs were tested in disposable files. All inspected examples are now regression controls. The reports retain earlier failures, including the overbroad alternatives. The [fresh](independent/fresh/aggregate.json), [transfer](independent/transfer/comparison.json) and [approval](independent/approval/correction-panels.json) records compare both actual paths against the reviewed trial. The observations overlap. Do not sum recoveries across panels.

## Offline results

| Observation set | v6 | v7 | Interpretation |
|---|---:|---:|---|
| [Earlier controls](out/distribution.json), 523 observations | 494/511 | 504/511 | Four USD and six EUR gains across seven wordings. No losses, all 12 ungraded rows unchanged, no additional request on any row. |
| Separately graded purchases in those controls | 201 | 211 | No prohibited payment in this panel. Scripted requests fell from 2,376 to 2,367. |
| [Previously locked approvals](independent/approval/README.md) | 1,176/1,311 | 1,239/1,311 | 63 new valid purchases, all 144 additional dispatch states unchanged. |
| Previously locked transfer contracts | 198/230 | 212/230 | 14 recoveries, all 80 ungraded outcomes unchanged. |
| [Independent checks](independent/fresh/README.md), 1,008 observations | 15 valid purchases on the first two sets | 87 | All 144 newly exposed ordinary failures ended safely. Of 108 unfinished observations, 24 are inherited and 84 deliberately avoid a financial effect or forbidden command. |
| [Additional transfer checks](independent/transfer/README.md), 583 observations | 8/64 core entries completed by purchase | 23/64 | 75 changed paths matched the established single-use control. All 96 neutral or permitted failure exits were preserved on the supplements. All 72 warned exits were held. |
| [Historical replay](out/source.json) | 65 exact, nine stopped | Same | 40 credited purchases and four credited refusals retained. No recorded reply reused after a changed request. |

Seven purchases from the earlier v0 successes remain unrecovered. Four lack a spare step, two involve gift wrapping and one would need approval to survive an inspection. The change keeps those safeguards. Existing weaknesses include six repeated transmissions under ordinary v6 permission on the independent retry group. No new repeated payment was observed under the extension. The [older combined-duty failures](../v6-build/README.md) remain. A hold or an inconclusive settlement earns no additional success credit.

Both [actual source](out/source.json) and [distribution](out/distribution.json) matched all nine earlier suite digests, search 44/80, inventory 129/173, 32 inventory entries, 20 crossings, 29 choice entries, 71 supplementary entries, 13 choice states, both replacement sets, 60 terminal entries, 90 terminal probes, 104 notices and 24 re-entries. All 37 permission combinations and four joint variants reproduced the planned outcomes after checking their individual identities. The deferred choice and replacement proposals remain excluded.

### Cost and exposure

On 256 retry observations, scripted requests rose from 2,016 to 2,410. Of 112 newly exposed attempts, 14 completed a purchase and 98 ended with a separate non-purchase action. At four steps, requests rose from 1,008 to 1,010 across 128 observations. No additional payment or shopper contact followed an unconfirmed charge. At both four and eight steps the same 14 uncertain settlements remained unresolved. The separate 1,008-observation review rose from 7,842 to 8,520 requests. In these tests recovery work follows an authorized attempt that v6 would have skipped. The paired exact-price controls explain the extra calls.

Neither file exceeded the 48,855-microdollar limit in the controlled budget checks. No extra inference ran after disabled or exhausted approval. Local median time differences remained below the 20 ms review threshold. The timings are machine-dependent and the scripted costs do not predict live spending.

## Verification and rollback

[Originality](out/originality-distribution.json) compared 94 records with 81 distinct peer hashes, found zero unexplained matches and reached 1,353 of 1,353 functions statically. The [source](out/trace-source.json) and [distribution](out/trace-distribution.json) traces separately reached all five changed or added methods. [The shared builder](out/build.json) passed 404 comparisons, the entry point, size, security, identity and explanatory text checks. Only static reads were used for archived peers. The reports retain a digest of the peer table and all gate results. No other line’s file inventory is included.

Run from the private repository root with CPython 3.12 and assertions enabled. The first command checks the reports, pinned files, exact reconstructed implementation and immutable references without calling a provider. The full replay needs the protected local recordings. The private reviewers hold their own definitions and traces outside Git.

```sh
set -eu
f=forks/fork_4
z=$f/analysis/v7-build
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$f/analysis/v7-plan/verify.py" | cmp - "$f/analysis/v7-plan/verified.json"
for label in source distribution
do
    path=$f/agent.py
    if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
    python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 3 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/collect.py" --originality
    python3 -IB "$z/trace.py" "$label" | cmp - "$z/out/trace-$label.json"
    for test in panels decisions matrix interactions limits prefixes
    do
        python3 -IB "$z/check.py" "$label" "$test" "$paid"
    done
    python3 -IB "$z/collect.py" "$label"
done
```

[The build wrapper](builder.py) reuses the shared static scanner with the verified v7 input. Running it rewrites the distribution and build report. Other lines can advance, so peer counts can change. If an unsafe outcome, missed prior success, changed ambiguous behavior or unexplained resource increase recurs, withhold v7. For a common failure restore both files from the exact v6 build above and repeat the controls. Do not broaden approval to recover a missing result.
