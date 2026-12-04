# Wesley round-four single probes: independent replay

Date: 2026-12-04. Inputs: reply commit `40ecb7d`, probe commit `07dad85`, and the current single source/generated artifact, still byte-identical to reviewed implementation `1211214`:

`d4c6b2e66f922a80a68a66a89c6039067e6c19d868ad89083d1c203ed528e4be`.

All 18 committed single probe entry scripts and their harness were audited. The complete final replay pass contains 18 primary executions with `PYTHONHASHSEED=0`, plus five additional executions of `probe7` with seeds 1–5. All 23 retained executions returned normally at the process level, including probes that deliberately catch and report an agent exception. No unexplained output mismatch remains.

| Primary comparison | Scripts |
| --- | ---: |
| Exact after narrow timing/address normalization | 15 |
| Exact after identifying an imported sibling's complete leading output | 2 |
| Explained by controlled hash-seed variation | 1 |
| Unexplained mismatch | 0 |

The six controlled seed lines reproduce `probe7_seeds.out` exactly. The full audit, per-script classifications, input hashes, raw-stream reconstruction, and zero-attempt guards are in [results.json](results.json). Raw stdout is retained for every execution, together with the only nonempty stderr file, [probe8.stderr.txt](probe8.stderr.txt). There are no duplicate combined streams or empty diagnostic files.

## Replay and preservation

From `private/oro`:

```sh
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/review-evidence/wesley-reply-2026-12-04/single/replay.py
```

[The runner](replay.py) uses Python 3.12.15, explicitly points `ORO_PRIVATE_ROOT` and `ORO_PUBLIC_ROOT` at the current checkouts, and clears unrelated inherited model/provider pins before each script. Wesley's harness replaces `ProxyClient` with a scripted model/environment before running episodes; its direct policy probes also use local proxy classes. Nothing imports or executes an archived agent or winner.

Child audit guards block network operations, winner-source execution, subprocess creation, and writes outside this new single evidence directory. Every recorded guard count is zero. The source, generated artifact, committed probes/outputs, and prior round-four evidence have identical hashes before and after the replay. No production code, original review/probe/output, public reference, or prior evidence was edited. No broad test suite, real inference, practice run, submission or commit was performed.

Three preparation passes were run while refining classification metadata and compacting files: 69 child processes in total. The retained raw captures are the final complete 23-execution pass; earlier development captures had identical classifications and were superseded. The subsequent address-normalization recheck used those raw captures and ran no additional probes.

## Exact comparison rules and explained differences

Normalization changes only numeric JSON `elapsed_seconds` values and object-repr memory addresses. The address regex is `(?<= at )0x[0-9a-fA-F]+(?=>)`; ordinary hexadecimal literals remain unchanged. No costs, model counts, question text/order, steps, semantic values, outcomes or hash-seed differences are normalized. All retained captures were re-compared after narrowing this address rule; classifications remained unchanged.

The runner captures the actual combined process stream and separately retains raw stdout/nonempty stderr through a child tee. It asserts an exact concatenation reconstructs that combined stream. `probe8`'s stderr precedes its buffered stdout, matching the saved output; there is no heuristic sorting or generic stream deletion.

- `probe4b_decline_budget_gap.py:3` imports `probe4_decline_cheapest.py`, whose top-level code emits 12 leading lines. The entire prefix equals the independently replayed `probe4` output; the remaining two lines exactly match `probe4b.out`. See [the diff](probe4b.normalized.diff).
- `probe5b_revision_churn.py:4` imports `probe5_message_length.py`, emitting six leading lines. That entire prefix equals the independently replayed `probe5` output; the remaining four lines exactly match `probe5b.out`. See [the diff](probe5b.normalized.diff).
- Only line 4 of the primary `probe7` comparison differs. With seed 0 it still buys `r2`, but asks about `id` rather than `price` after asking `input_voltage`. The other four lines match. See [the diff](probe7.normalized.diff).

The [controlled seed output](probe7.controlled-seeds.out) reproduces all six original lines:

| Seed | Flat-record result | Observed-property questions |
| --- | --- | --- |
| 0 | BUY r2 | input_voltage, id |
| 1 | BUY r1 | price, id |
| 2 | BUY r2 | price, input_voltage |
| 3 | BUY r2 | input_voltage, id |
| 4 | BUY r1 | title, id |
| 5 | BUY r1 | price, id |

## Effect on the single findings

No aggregate S1–S13 verdict changes. S2, S4, S8, S10 and S11 remain confirmed; S1, S3, S5, S6, S7, S9, S12 and S13 remain partially supported, with the established subclaim qualifications.

S9's evidence is stronger: the prior assessment executed the actual clarification method under controlled seeds but could not reproduce Wesley's undisclosed full router fixture. That fixture is now committed and independently replayed. Seeds 1, 4 and 5 really select `r1` instead of the synthetic shopper's hidden 5V target `r2`, while all six outputs match the originals. This proves the end-to-end synthetic field-order/hidden-need counterexample. It does not measure real hidden-need detection or turn every unelicited preference into an already established hard condition.

S6's exact repetition fixture is also now reproduced. With `questions_limit=None` and `max_steps=30`, `probe9` sends 25 identical approval prompts, plus the initial property question: 26 shopper messages. Its three-message variant repeats approval twice and ends unresolved. The later fresh Yes in `probe8` case c remains genuine consent, as Wesley's reply now accepts; repeated identity-less prompting is the defect, rather than an approval bypass.

The reply accepts corrections concerning declared `global:boolean`, ordinary versus joint approval wording, fresh consent, unsupported defaults, effect validation, conservative 502/503 billing uncertainty and the optional third delivery. Replay supplies no reason to reverse those decisions. Its section 3 request for an explicit bounded-decline policy is separate: these scripts do not establish that “Nothing found?” authorizes a particular finite search scope or proves global no-fit from BM25.

## Fixture and interpreter qualifications

Reproducing the output does not certify every fixture or model interpretation as ideal:

1. **Budget inserted by `probe4b`.** At lines 9–10 the shopper query says “Buy one red widget. If nothing fits, decline.” without a budget, while the scripted contract inserts 30 or 100 as a hard budget. This isolated original fixture is not itself a source-grounded ideal-extraction proof. The accepted S5 budget-only decline defect remains independently demonstrated by the prior `single-results.json` case `S5_budget_only_no_fit_True`, whose actual query explicitly includes 30 credits, and the corresponding correctly budgeted complete-scope cases. No original fixture was repaired for this replay.
2. **Soft preference hardened by `probe3`.** Lines 13–18 always emit `hard:true`, including “I'd prefer blue if possible”; word-quote mode can discard the hedge. Buying red in that soft case alone does not demonstrate a hard-condition violation. The explicit new “Blue please, but keep it under budget” case still demonstrates the previously confirmed lost clear condition.
3. **Voltage relation is literal in the harness.** `harness.py:226–231` compares casefolded strings and would emit `different` for `5 V` versus `5V` if asked. It is not a universally ideal semantic unit interpreter. The original formatted-voltage failure alone cannot isolate every interpretation defect. The prior independent non-exact initial-versus-new condition pair remains the causal evidence that new conditions are not reinterpreted. Literal `exact=True` and unsupported unit conversions must remain protected.
4. **Use dedicated `probe8d` for Overflow.** `probe8_robustness.py:42–52` uses `1e999999` times two, which does not overflow; it returns normally and buys `w2`, exactly as its saved output reports. `probe8d_overflow.py:4–13` uses `9.9e999999` times two and does reproduce escaping `decimal.Overflow`. An overly broad comment or successfully avoided extreme-price candidate is not an additional failure.

These are synthetic scripted observations, not live model accuracy, provider cost, performance, server acceptance or race-score measurements. The original reviews and previous assessments remain preserved; this record adds reproducibility and qualifications without implementing fixes.
