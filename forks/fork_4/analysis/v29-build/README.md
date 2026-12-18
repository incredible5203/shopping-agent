# fork_4 v29 physical verification · December 18, 2026

[Decision](../../update-plan-agent-v29-2026-12-18.md) · [Frozen control](../../agent_v28.json) · [Selected trial](../v29-plan/out/verified.json) · [Physical audit](out/verified.json)

The implementation commit is `b620d2a7f024c125e282eb77474a1fc9d90b20a5`. The [builder](builder.py) checks the source against the exact `KVFRCAQ` bytes from decision commit `50cac1750280ae0533b03d5037dade76d7c15b12`, then builds the distribution using the shared fork builder. Both files are 892,000 bytes, SHA-256 `fa4496553bf241d0c21c2691178f5d75bb81fd8a9f1474813aad7f998cd6d6f9`. The net saving is 6,942 bytes with 7,999 usable bytes left below the exclusive cap.

[Spacing equivalence](../v29-plan/out/layout.json) preserves the syntax tree, instructions, tokens and physical line positions of the tokens before the behavioral changes. The cost is less horizontal spacing around assignments. The [dependency audit](../v29-plan/out/anatomy.json) isolates three changed method bodies. `CartGate.message_evidence` binds a second explicit withdrawal to the current order. `_EnvLane.keep_group` accumulates only validated offsets and invalidates a broken chain. `Runtime.act` uses proven reply provenance, retains the separate approval checks and extends the fabric vocabulary. A single accepted or rejected group may qualify a rewritten confirmation only with a matching named product, stock, price and order state. Multiple accepted groups can preserve preference evidence without conferring that confirmation exception. No financial, purchase, termination or contact limits were relaxed.

## Fresh checks on the physical files

[Independent tests](independent.py) compare the frozen file, isolated changes, committed source and distribution. The results store all v28 rows, changes for each variant and the digest of every full result. The [verifier](verify.py) reconstructs each row, checks the actual commands and rejects a lost supported outcome, newly adverse action or unexplained resource increase. A changed wire is a change to the actions sent to a simulated shop. Cases use scripted inputs and overlap with other panels by mechanism.

| Independent family | Cases | Adverse actions v28 → v29 | Supported actions v28 → v29 | Model requests v28 → v29 |
| --- | ---: | ---: | ---: | ---: |
| [Withdrawal and scope](out/new-authority.json) | 216 | 72 → 12 | 18 → 18 | 1,488 → 1,668 |
| [Material choice](out/new-fibers.json) | 132 | 22 → 7 | 26 → 26 | 882 → 882 |
| [Grouped reads and approval](out/new-dispatch.json) | 420 | 67 → 40 | 6 → 8 | 414 → 332 |
| [Approval and payment](out/new-payment.json) | 90 | 36 → 0 | 12 → 12 | 774 → 702 |

* **Withdrawal.** Sixty unsupported checkouts become completed refusals. Each costs three additional scripted model requests without a new shopper contact. All 216 cases finish. The 72 unrelated ungraded cases preserve their commands. The 12 adverse purchases concern a request to wait while the buyer checks the price.
* **Materials.** Fifteen conflicting choices now decline before editing. The seven remaining cases concern mohair. A short test can end before asking. On six longer out-of-stock controls both versions attempt an edit and then decline. Those attempts remain a limitation. The test compares each full stock row against v28 and never credits the failed purchase route.
* **Transport.** The fixture uses six visible listings, a three-unit cart, a dearer eligible alternative, different accepted group widths, a rejected group, one to three groups and damaged responses. The two recovered submissions are the clean single accepted triple and the clean fallback, each with a matching item and a clarified question. Both receive `correct_order`. R alone prevents 16 adverse submissions. Sixty-four branches with a conflict or missing value withhold the approval question. Eleven further branches with an explicit withdrawal withhold checkout. These blocked branches are unfinished at the probe boundary. All 33 unverified submissions remain unchanged. The remaining 40 adverse submissions are product mismatches, including malformed groups and incomplete or missing answer evidence.
* **Payment.** Thirty-six transmissions following a hold or withdrawal now follow the entire direct denial sequence. Completions rise 54 → 72. All 12 legitimate retries and status calls remain. Repeat transmissions after a mandatory exit fall 6 → 2 because the first payment is prevented in four branches. Both residuals involve a separate instruction about refunds on the plain response path. This measures attempted requests. A charge is not established by transmission alone.

Initial fixture checks identified an empty comparison set for intentionally incompatible products and out-of-stock paths that can end early or attempt an edit. The store now includes an eligible alternative for every product case and retains those stock outcomes explicitly. The retained groups driver needs the original argument position to select the shop's matching module. The physical runner supplies it before importing the driver. No archived driver, grader or original expectation was edited.

## Preservation gates

[Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each run 121 comparisons. [The runner](physical.py) records the file actually selected, the source and control hashes and the full result digest. [The scheduler](measure.py) isolates each comparison in a new interpreter. The 85 previous jobs, 17 selected families with 2,803 observations, 16 historical and contract drivers, the [two-group challenge](../v29-plan/out/chain.json), [refusal costs](../v29-plan/out/denial.json) and [read-only recovery](../v29-plan/out/recovery.json) match their approved results.

* [Strict controls](out/panels-source.json) retain 504/511 graded decisions across 523 observations, 211 legitimate orders, zero prohibited orders in this panel and 2,367 scripted requests. Preserve the [37 variants](out/matrix-source.json), [four interactions](out/interactions-source.json), [decision checks](out/decisions-source.json) and [27 traces](out/trace-source.json).
* [The old histories](out/history-source.json) retain 65/74 exact including every credited episode, 40 orders and four declines. The other nine stop at the model boundary. The 540 controlled reconstructions separately retain 283 supported submissions and 88 correct-decline controls. The five earlier mismatching submissions remain blocked in the tested paths. A prevented submission receives no inferred score.
* [Inherited differences](../v29-plan/README.md) remain explicit. Two prefix keys differ from the original expectations. Of 35 inherited drivers, 29 are exact, four retain earlier differences and two original hash assertions still fail with the same v28 digests. The 50 paired families preserve 4,812 rows including 157 overlapping adverse flags. No new historical differences are allowed.

**Release stays on hold.** Outstanding risks include unverified direct grants, simultaneous ending duties, settlement and exit rules, unknown materials, incomplete product information and recovery of valid purchases. No automatic substitution, forced checkout, new paid evaluation, registration or submission is part of this build.


## Size, originality and execution cost

[The shared build](out/build.json) passed 437 comparisons. The largest structural and prompt Jaccards against unpublished peers were 0.412624 and 0.762410. [Source](out/static-source.json) and [distribution](out/static-distribution.json) agree across 127 peer records with 111 distinct hashes. There are zero unexplained matches and 1,378/1,378 reachable definitions. All 24 earlier frozen versions, their records and applicable gate files are unchanged.

| Artifact | Common median delta in ms per case | Paired CPU median delta | Paired elapsed median delta |
| --- | ---: | ---: | ---: |
| [Source](out/limits-source.json) | +3.9926 | [−0.0443](out/timing-source.json) | −7.4478 |
| [Distribution](out/limits-distribution.json) | +7.9719 | [−0.1736](out/timing-distribution.json) | −0.1087 |

The paired measurements interleave each file with v28 for eight rounds of 21 cases after warmup. No median exceeded the 20 ms review threshold. Elapsed time fluctuated with concurrent work on the host. These measurements do not establish a speedup.

## Reproduction

Run in the private repository at this build commit. The saved audit checks both physical files, the planned hashes, row digests, the independent observations and all earlier archives. Full regeneration in a disposable checkout needs the same earlier recordings, local simulation fixtures and peer inventory. Peer counts and timings may vary. The [freeze writer](freeze.py) is only for the separately authorized version step. It refuses to overwrite an existing version and rechecks the committed evidence.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v29-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
```

To regenerate the results, use a separate checkout with the v29 source already committed. [Physical comparisons](physical.py) use the actual filenames and verify the selected driver consumed them. The file hash and the result hash are both required.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v29-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/builder.py"
for label in source distribution
do
  python3 -IB "$z/measure.py" "$label" "$recordings" 5
  file="$f/agent.py"
  if [ "$label" = distribution ]; then file="$f/dist/agent.py"; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$file" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static
  for op in panels matrix interactions decisions limits trace history
  do
    python3 -IB "$z/retained.py" "$label" "$op" "$recordings"
  done
  python3 -IB "$z/physical.py" "$label" timing "$recordings" > "$z/out/timing-$label.json"
done
for op in authority fibers dispatch payment
do
  python3 -IB "$z/independent.py" "$op" > "$z/out/new-$op.json"
done
python3 -IB "$z/verify.py"
```
