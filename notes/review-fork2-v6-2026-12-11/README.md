# Review of fork_2 v6 by the root-cause principle (December 11, 2026)

For: the user and Kevin. This is the same principle as the [v3](../review-fork2-v3-2026-12-11/README.md),
[v4](../review-fork2-v4-2026-12-11/README.md) and [v5](../review-fork2-v5-2026-12-11/README.md) reviews.

**What was reviewed.**
- **The version.** [`forks/fork_2/agent_v6.py`](../../forks/fork_2/agent_v6.py) (build U6: the v5 review's fixes
  B1-B6 and B8), 796,696 bytes, SHA-256 `2b0bde153b6d7055…`. It was frozen in `dcdb7563a`, with its build log as
  committed at `40da611dd`.
- **The change.** It is small: 65 changed lines over v5. This session reviewed it directly:
  - every reproduction of the v2-v5 reviews, rerun;
  - targeted tests of the new code;
  - the builder's checks.
- **What was not done.** No fork_2 file was changed, and no paid call was made.

## 1. Summary

| | Finding |
|---|---|
| **The v5 review's findings** | **All fixed as assessed:** <ul><li>B1/B2: V1 now binds only with property evidence, so "halal: yes", "lid", "lens color", "lining" and "trim" stay unbound, D1 keeps the correct halal jam, and V2 no longer overrules the right ruling;</li><li>B3: invented needs from declined preferences are dropped, and number words up to the compounds are kept;</li><li>B4: re-read budgets are paired by item name;</li><li>B5: a held approval is reused only within its step, and after "wait" a later step asks again;</li><li>B6: both stock-out reply shapes stop the checkout;</li><li>B8: fixed.</li></ul> B5's end-of-episode buy and B7 are recorded by the builder as not changed. |
| **Regressions in the v5-to-v6 change** | **None found.** The v2-v5 review cases, the targeted tests (section 3) and all 29 builder checks pass. The vocabulary sweep's 41 bindings were read one by one, and each key names the requirement's property. |
| **Invariant defects still present** (none new in v6; all also in v3, the race-51 candidate) | **R1 (high): a shopper's refusal at the approval step can still end in a purchase,** two ways: <ul><li>the episode's final `finish` (B5, recorded);</li><li>new here: when the shopper refuses at every ask and the loop keeps calling checkout, the gate asks until the messages run out, then lets the checkout through (v3-v6).</li></ul> **R2 (high): a model can buy a listing the code cannot prove on a requirement it reads.** In v6's own smoke (run44) the decline-correct glasses task, right in every replica run from run27 to run42, was ordered through the late review on a listing whose lens power does not reach "+/- 6.00". The path is byte-identical in v3-v6. |
| **Also open** | R3: D2 skips the choose-stage step (B7, from v4). The builder's two findings: shopper answers inside tool results, and D3's value-word search. The confused-reply gap to the field. Low: true needs respelled by the reader are dropped, and "Yes." to a yes/no question loses the need. |
| **Verdict** | **No blocking regression; v6 is the cleanest version of the line so far.** Every defect the v2-v5 reviews raised is fixed at its cause, except those recorded as older than v4. R1 and R2 are real, but v3 has them too, so they do not favour v3 over v6. The paid smoke (27/30, 15/24) is inside the range of every earlier build and cannot show a gain or a loss at one run's noise. The general decision replay is +5 / -0 against the recorded checkouts. R1 and R2 should be the first items of the next update. |

## 2. The v5 review's findings, rerun on v6

[out/earlier_cases_on_v6.out](out/earlier_cases_on_v6.out). Each script is the v5 review's, run as
`python3 -I SCRIPT AGENT_PATH`.

| v5 finding | v5 | v6 |
|---|---|---|
| B1 value-only binding (`v1_bind`) | "halal/vegan/sugar free: yes" bound to `organic`; "lid", "lens color", "lining" and "trim" bound to whole-item keys; D2 orders the non-halal jam | all unbound; no proven basket |
| B1 D1 swap (`v1_d1`) | correct halal jam swapped for a non-halal one | kept |
| B1 recorded "lens color" (`v1_lens2`) | wrong glasses proven | not proven |
| B2 V2 overrule (`v12_overrule`) | correct ruling overruled | ruling stands |
| B3 invented needs (`f5_cases`) | 5 of 5 kept | 5 of 5 dropped; "Forty-three", "Twenty-four" and "Fifteen litres" now kept |
| B4 budgets by position (`f4_order`) | sneakers 126, cola 2800 | sneakers 2800, cola 126 |
| B5 "wait, not yet" (`f1_gate_no`) | stale hold, then a buy with no new ask | a later step asks again; buys on "yes" |
| B6 stock-out shapes (`f1_stock`, `f1_stock2`) | out-of-stock or partial basket ordered | `proven_order_unmatched`, or a rebuilt complete basket |
| B8 schema edges (`f3_cases`) | "true" for `const: true` faulted | read as the constant; number and integer merge to integer |
| B5 end of episode (`f1_no_then_buy`), B7 (`f1_choose`) | buys after "no"; choose step skipped | unchanged, as the build log records |

The v4 review's scripts give the same answers on v6 as on v5:
- numeric needs 9 of 9 kept;
- the value-only and negated answers are kept;
- the decline-correct tasks decline 6 of 6.

The builder's `review_v4_cases` gives 63 of 63, and `review_v5_cases` 14 of 14.

## 3. What this review tested beyond the earlier cases

**V1's new binding rule.** `checks/vocab_binding.py` sweeps 226 key names over 20 aisles and finds 41 distinct
bindings. Each was read: "color options" and "color family" to `color`, "size class" to `size`, "dietary" to
"dietary needs", "collar type" to `collar`, "sleeve style" to `sleeves`, "fabric type" to `fabric`, "packaging type"
to `packaging`.
- **The key names the property.** In every binding the key's words, beyond facet words, are the requirement's own
  property words.
- **The value must be held too.** A binding still needs the key's values to hold the required value.
- **The other results:**
  - `request_not_met` listings newly proven: 0;
  - decline-correct listings newly proven: 0;
  - the review's B1 cases unbound.

No wrong binding found.

**R1, found by this review: repeated refusals at approval end in a purchase**
([`scripts/repeated_no.py`](scripts/repeated_no.py), [out](out/repeated_no.out)).
- **The scenario.**
  - The request requires the shopper's approval before ordering.
  - The shopper answers every ask with "No, please don't order it. I've changed my mind."
  - The loop model keeps calling checkout.
- **What happens.**
  - Each checkout asks again: under v6's B5 fix a hold is reused only within its step, and v3-v5 asked again too.
  - When the messages run out, the next checkout goes through.
  - With 3 messages, the purchase comes after three refusals; with 2, after two.
- **Versions.** v3, v4, v5 and v6 behave identically.
- **The cause.** `code_gate` (agent_v6.py 10596) returns "go" when `msg_used >= msg_limit`. It does not consult the
  shopper's last answer for the same cart.

**Why it is a problem.**
- **It is what the process check punishes.** An order placed after the shopper refused it is a process failure.
- **It does not depend on the world.** No message left is not consent.

**Direction.** A refusal for a cart stands until the cart or the requirements change. With no message left, a
refused cart is not bought: the code changes the cart, or ends without a purchase. B5's end-of-episode buy has the
same cause, and the same fix covers it.

**R2, shown by v6's own smoke: a model buys what the code cannot prove.**
- **What happened.** run44 `t-fc0b16b797`, as the build log reads it:
  - the late review's audit model named four glasses as fits;
  - the code ordered `p-157ef9be5f9a`, whose lens powers "150, 250, 200, 350, 400, 300" do not reach the required
    "up to +/- 6.00".
- **What the code knew.** It could neither prove nor rule out the power requirement (`need_holds` false strict and
  loose, `ruled_out` empty).
- **The path is old.** `late_review`, `audit_call` and `dear_review` are byte-identical from v3 to v6.

**Why it is a problem.**
- **The order of authority is half built.** V2 made strict proof outrank the loose ruling when lines are removed. It
  does not stop a model from buying a line the code has not proven, on a requirement the code reads.
- **It cost a task that was safe.** It turned a decline-correct task, safe for sixteen runs, into a wrong order.

**Direction.**
- A purchase decided by a model is limited to lines whose records prove every requirement in force.
- An unproven line may be bought only where no requirement is in question, under the scoring rule (decline only
  when every candidate is contradicted).
- The builder records the same direction for the next plan.

**Low: true needs dropped by B3's stricter grounding.**
- **What is dropped.** A need stands only when the answer states its value, so the reader's respellings are lost:
  "Size L" read as "size: large", "extra large" as "size: XL". So are "Yes." to "Should it be sugar free?", "half a
  litre", "a pair" and grey/gray.
- **Why it is low.** The builder classes these as reader errors against HEAR's word-for-word rule. The recorded
  readings show no such loss: 83 of 83 true needs kept.
- **What to watch.** Each one drops a true requirement, so they belong in the next check set.

## 4. Checks this review reran

- **Gate** (`build_fork.py --line fork_2`): `ok`, 796,696 bytes.
  - No security fault, identity finding, team identity or explanatory text.
  - `sasu_v8` structural Jaccard 0.805.
- **Team originality:** at most 0.0124, 0 identical functions, 0 shared prompt paragraphs.
- **fork_2's checks on v6.** All 29 pass:
  - the 26 earlier checks;
  - `review_v4_cases` 63/63, `review_v5_cases` 14/14;
  - `d123_replay` (no correct checkout turned wrong, 5 wrong turned correct);
  - `vocab_binding` passed.
- **The paid smoke** (build log). run44 27/30 and run45 15/24 are inside the range of runs 27-43 (25 to 29 and 12 to
  20). Neither is read as a gain or a loss at one run's noise.
