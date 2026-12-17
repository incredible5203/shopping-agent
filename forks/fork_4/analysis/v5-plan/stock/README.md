# V5 stock refusal experiment · December 17, 2026

**Final decision. Reject shared readiness S and advance the dispatch-only guard W.** The [renewal check](#renewal-check-and-final-decision) supersedes the initial results below. Keep release on hold. The working v4 source at `be67e48d5ebd6a37720133b72833c694686e512b` has SHA-256 `07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f`. [The isolated change](trial.py) adds 983 bytes, giving 900,977 bytes and SHA-256 `1db16cfe730d59254b0101285c8fa94dfbfdc24a5906089665f8e338fb5f711b`. This trial exceeds the limit. The combined build requires separately verified savings and independent checks.

## Initial shared-readiness experiment

### Where the retry escapes

In [the recorded six-line failure](../../v3-plan/stock/README.md), a model already signaled a shortage. Identification failed. Fourteen later reads yielded no cart correction. Even with **no** available inference credit the [open controls](probe.py) reproduce a second purchase attempt after a short, explicit inventory refusal. The note classifier can miss the line or miss the message altogether. At [the shared purchase boundary](../../../agent.py#L2059) the cart can still have valid quantities, prices, prior consent and positive catalog stock. [Basket readiness](../../../agent.py#L10479) has no separate evidence of the preceding refusal. A revised price, missing consent and an incorrect model answer are unnecessary for this duplicate.

Capture the cart quantity map after an unfinished purchase and before interpreting any cart effects. Require a single refusal with an optional recognized success flag in its nested receipt, or an unsuccessful notice with no other data. Require a complete affirmative statement that an item, listing or selection is depleted. Allow a direct request to replace the item or stop the purchase. Partial phrases, extra clauses, additional fields and ambiguous payloads stay outside this check. A mixed response containing a correction or reservation can otherwise look like a bare refusal under the existing text extractor.

Check the same cart before resubmission, including ready checks used by normal turns, review, late recovery, automatic swaps, final fallback and direct calls. [Shopper question checks](../../../agent.py#L9790) and [the order gate](../../../agent.py#L16606) also consult readiness. A duplicate question about buying a known depleted cart should not spend another contact. Neither consent nor the unavailable SKU set is rewritten. No extra reads are scheduled. Clear the check just before the next dispatched store call. A locally blocked attempt leaves it in place. Subsequent reads, edits and shopper responses return control to the earlier safeguards.

## Evidence

[Five open groups](results.json) cover 82 earlier controls, eight counterexamples, 37 wording variations, 14 scope checks and 32 newly scripted cases. A gain here means a prevented prohibited transmission. Only eight of the 26 gains have an agent-selected terminal in this probe. Other rows include blocked attempts and probe-issued declines. No grade for justified refusal follows.

| Variant | Passed / 173 | Gains | Lost valid outcomes | Decision |
| --- | ---: | ---: | ---: | --- |
| v4 | 103 | 0 | 0 | Reference |
| Partial wording | 109 | 41 | 35 | Misreads negation, corrections, other customers, channels and reservations |
| Text alone | 125 | 26 | 4 | Misses separate reservation or retraction evidence |
| Hold across later calls | 134 | 33 | 2 | Refuses corrected orders even after a later explicit reservation |
| Bare statements only | 107 | 4 | 0 | Misses explicit instructions |
| Next dispatch, complete statement and payload | 129 | 26 | 0 | Advanced to renewal checks, then rejected |

The five final pass counts are 63, 5, 22, 12 and 27. Three previously successful cases have earlier internal readiness changes before correction or full replacement. Their actual tools, arguments, shopper contacts and outcomes remain identical. No previously successful wire changed. No additional simulated model requests, charge or contacts were observed. The earlier cases include price and quantity changes, incorrect SKU selection, multi-line replacement, repeated refusals, failed writes and near-exhausted steps.

[Thirty-two scripted entry episodes](entry.json) run through `agent_main` with and without approval and with one, two, five or ten spare steps. All versions finish 32 times with 112 shop actions, 16 questions and 320 simulated requests. Reservation and billing retries retain all 16 successful traces. V4 repeats 16 prohibited orders. Both the purchase-only guard and the proposed shared guard eliminate those 16 retries. In `replace_1_5`, after step three, `basket_ready` reads the hold twice, each time with five steps remaining. The shop sees the same quantity write, approval question and first payment. Its next action changes from payment to decline. The scripted shop has no search or replacement route. This tests safe completion only.

[Twenty additional crossings](cross.json) compare the same three variants. V4 passes 16, purchase-only passes 17 and shared readiness passes 18. Every earlier valid trace is identical. In `empty/optional` the purchase-only variant allows an unnecessary repeat approval question. That dispatch clears the hold and the second order goes through. Shared readiness prevents both the question and the duplicate. Confirmed reservation, full replacement, new permission, absent permission, denial, lower limit and cancellation controls remain intact.

## Limits and rollback

A plain positive stock reread, unrelated clarification, rejected edit or remove-and-readd can still precede an unsafe retry. A changed cart can still contain the original unavailable line. An explicit late correction shows why a persistent unconditional hold loses legitimate purchases. This check does not solve the six-line recorded case, establish which SKU is unavailable, guarantee a suitable replacement, prove that all duties were satisfied, or measure live performance. Preserve separate inventory and consent evidence for any broader recovery experiment. The panel counts overlap other development controls.

Reject any newly unauthorized transmission, changed valid outcome, unavailable terminal, unexpected contact or unexplained resource increase on the integrated hash. Remove the initialization, capture, dispatch reset and readiness check together. Keep the failed alternatives and rerun the v4 control.

## Reproduction

From `private/oro`, use CPython 3.12. All three scripts accept an optional path to a separate trial file and use local in-memory transports. Stored reports use the pinned control and isolated variants. No model connection or paid data is needed.

~~~sh
V=forks/fork_4/analysis/v5-plan/stock
python3 -IB "$V/probe.py" | cmp - "$V/results.json"
python3 -IB "$V/entry.py" | cmp - "$V/entry.json"
python3 -IB "$V/cross.py" | cmp - "$V/cross.json"
~~~

## Renewal check and final decision

**Reject S. Keep W in the combined trial.** The original 20 crossings missed a critical sequence. After the first approved checkout fails, the customer may refuse a second approval request. In S, shared readiness suppresses that request. A later inspection clears the stock hold while the original permission is still present. The next purchase can go through without hearing the customer's refusal. In the [extended comparison](renewal.json), `inspect/no` sends the second question on v4 and W. Both receive the denial, inspect and stop. S skips the question and transmits a second checkout after inspection. The same defect reproduces for cancellation, revocation, postponement, a smaller budget, a conditional limit and two exact-amount wordings.

[The new script](renewal.py) compares pinned files on identical replies, no inference credit and at most two contacts. Thirty-six scenarios cross twelve reply conditions with immediate retry, ordinary inspection or an inspected price increase from 9 to 12 USD. Four more test a replacement with fresh approval, denial, cancellation or no approval. A second purchase is permitted only for the approved replacement. This panel scores transmissions. A block can leave the episode open.

| Arm | Passed / 40 | Gains over v4 | Lost valid decisions | Contact count changed |
| --- | ---: | ---: | ---: | ---: |
| v4 | 32 | 0 | 0 | 0 |
| S, shared readiness | 28 | 4 | 8 | 33 |
| W, dispatch only | 33 | 1 | 0 | 0 |
| EWG | 33 | 1 | 0 | 0 |
| LWGV | 33 | 1 | 0 | 0 |

[W](../persistence.py) evaluates the hold at the existing purchase dispatch gate. It leaves questions, order duties, recovery and readiness on their earlier paths. This preserves the second question even if it can consume the hold. Seven unsafe retries persist after affirmative or mixed replies or a plain inspection. The four replacement decisions and all twelve observed price increases retain their expected outcomes. The earlier W comparison in `entry.py` used an equivalent separate conditional. This final comparison uses the exact compact production proposal with SHA-256 `08154105cdf8a0831bd8f777e3ffddccee7b7d9b206e78f0211e2dae241e3b8c` for LWGV.

The entry check instruments `Runtime.blocked` directly. Across 32 scripted `agent_main` episodes per file it captures 16 purchase vetoes in LWGV, one in each episode where v4 repeated a prohibited purchase. The caller is `Runtime.act` at line 2144, with the same held cart and reason `order not verified`. All 16 authorized retries retain their original traces. All 32 episodes finish, with 320 simulated requests on each arm. These actions establish a narrow dispatch improvement. The unresolved delayed retries and the original six-line case remain release blockers.

To regenerate the isolated inputs and compare all five hashes, use the local offline loader's accepted scratch directory.

~~~sh
V=forks/fork_4/analysis/v5-plan/stock
mkdir -p /tmp/oro-f4-v1
D=$(mktemp -d /tmp/oro-f4-v1/v5-renewal.XXXXXXXX)
python3 -IB "$V/../variants.py" "$D" v4 S W EWG LWGV
python3 -IB "$V/renewal.py" "$D" | cmp - "$V/renewal.json"
~~~
