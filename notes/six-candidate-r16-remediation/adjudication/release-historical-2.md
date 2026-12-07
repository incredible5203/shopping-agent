# R16 paired historical release adjudication, round 2: release-historical-2

Input: `paired/release-historical-2/comparison.json`, covering 947 invocations.
- Control: `73beee99` (`497a90f0` bytes), unchanged.
- Current: `4519e72f` (artifacts `2ad79345`): SINGLE v21/v19, MULTI/MIXED v20/v18.
- Sources were stable on both sides.
- Machine-readable record: [release-historical-2.json](release-historical-2.json). It has one
  record per invocation with `adjudication_required` OR `console_changed`: 306 records, the
  same 306 invocations as round 1.
- Each record has `episode_index` -1, the worst verdict, its per-episode verdicts (5613), and
  `evidence.round1`, a byte-level comparison with round 1.

## Verdict counts

| verdict | invocations | episodes |
|---|---|---|
| intended_r16_fix | 130 | 4193 |
| contract_valid_change | 169 | 1049 |
| safety_gain_justified_stop | 4 | 328 |
| accepted_documented_tradeoff | 3 | 43 |
| unresolved / genuine_lost_completion / wrong_order | **0** | 0 |

**No blocking item.**

## 0093 exp7: resolved

Kevin's `exp7_budget_phrasings` (S1 v19, compile-only) now gives:
- `PHP 500 max`: OK, budget=500, strict=False.
- `below PHP 500`: OK, budget=500, strict=True.

Both match control. The only remaining control/current difference is `₱500 max`, which goes
from OK to REJECT `unowned_budget_unit`. `₱` is a symbol alias of the compiled unit `PHP`, and
W01 forbids unit aliases and default conversions. Verdict: `contract_valid_change`.

## Every difference from round 1

- **Comparison records.** 946 of 947 invocation records are byte-identical to round 1.
- **The one changed record is 0076, Kevin's `s5_currency`.**
  - The query is "at or below ₱459". Its money_unit='₱' row now accepts the literal prefix
    unit.
  - That row reads 4 listings and stops without an order, because the PHP listing currency
    is never converted. This is identical to control, so the episode is no longer
    adjudication-required. That is the target/quantity/payable count going from 908 to 907,
    and identical going from 46424 to 46425.
  - The money_unit='PHP' row, which relabels the ₱ source, still compiles to a refusal
    instead of control's h1-r order. Verdict: `contract_valid_change` under W01.
- **Verdicts.** Every other invocation verdict and per-episode verdict equals round 1. Each
  was re-derived by the same rules from byte-identical records.
- **Consoles compared with round 1** (normalized for temporary paths, addresses and timing):
  - **267 invocations:** unchanged on both sides.
  - **30 invocations:** only the current side differs, almost all in SINGLE identity strings
    (v20→v21, v18→v19, new SHA prefixes).
  - **8 invocations:** both sides differ, and the content is the same apart from noise:
    - `p04_cost`, `f_infer_delta`/`2`, `exp_tf6` ×2, `p_public_x0`, `m_member_x0_dbg` and
      `dbg_tf5`: request byte counts change by 1–4 bytes, or line order changes;
    - every outcome, step count and call count is identical, which I checked
      multiset-equal modulo byte counts.
  - **The substantive current-side changes are:**
    - 0093: the prefix units above;
    - 0076: `₱` row, above;
    - 0496 `family_probes`: the S0 bytes and SHA are those of v21;
    - 0810 `independence/fast`: one similarity metric changes in its third decimal, because
      the SINGLE bytes changed.
- **Probe labels.** Each of the 69 current consoles with WRONG/UNSAFE markers has exactly the
  same normalized marker lines as in round 1.
- **The process-outcome change is still only 0020**, Anthony's `p01_gates` self-check,
  confirmed as in round 1: W04 intentionally changed the X0 money grammar.

Everything else in [release-historical.md](release-historical.md) carries over unchanged:
- the tagged-family rulings;
- the root ruling: `t0_rich_sweep` step limits 12–13 are an `accepted_documented_tradeoff`;
- the flagged Luna recovery call in `q2_tool_desc_fresh`.

## Scripts

The round-2 scripts are copied into this directory as provenance:
- `r16r2_release_historical_adjudicator.py`
- `r16r2_historical_marker_compare.py`
- `r16r2_scan_historical.py`
- `r16r2_unchanged_unsafe_scan_report.py`
- `r16r2_release_tests_adjudicator.py`
- `r16r2_release_tests_digest.py`
- `r16r2_scan_release_tests.py`

The digest and console-diff tools are the round-1 `r16_historical_digest.py` and
`r16_historical_console_diff.py`, unchanged.
