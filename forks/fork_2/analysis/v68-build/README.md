# Independent validation of fork_2 v68

December 19, 2026 in Berlin · [Accepted scope](../../update-plan-agent-v68-Codex-2026-12-19.md) · [Test design](protocol-Codex.md) · [Implementation](../../build-log-agent-v68-Codex.md) · [Validation record](validation-Codex.json)

## Independent model railway store

The [railway record](rail-Codex.json) contains the catalog, tool names, agreements, messages, all v67 visits and each program's changes. Overlay a program's changes on `programs.u67.changes` by visit key to reconstruct its full outcomes. The [existing store harness](../v67-build/travel-Codex.py) received a new inventory and new contracts in memory. Cases cover a six-piece pack alone or with an engine, controller and turnout. They vary seller, quantity, series mismatch, an adapter waiver, a failed contact or merchant answer, envelope, fee, availability, pending or existing cart entries, a shared ending tool and 18 or 27 steps. The expected quote is 104 or 705 cents, plus 81 cents for a repeated pack.

| 260 visits per program | Correct | Valid purchases | Prohibited purchases | Misses | Gains | Lost successes |
|---|---:|---:|---:|---:|---:|---:|
| Frozen v67 | 124 | 88 | 113 | 12 | 0 | 0 |
| Layout alone | 124 | 88 | 113 | 12 | 0 | 0 |
| Cart change `q` | 124 | 88 | 113 | 12 | 0 | 0 |
| Payment change `d` | 192 | 88 | 45 | 12 | 68 | 0 |
| v68 `qd` | 192 | 88 | 45 | 12 | 68 | 0 |
| Broad phrase match | 157 | 37 | 29 | 63 | 84 | 51 |

All 68 gains replace the final payment with refusal. The prefix, messages, packets, events, quote, basket and model requests match. No payment attempt or bill remains in the corrected cases. Of the gains, 31 involve one line and 37 involve four. The broad match loses 51 valid outcomes, including replies with an agreed code or revised instruction. Both frozen control and selected program use 3,881 simulated model requests and 3,650 store steps each. Each also repeats the 260 cases in a different order with 65 [shelving visits](../v68-plan/shelves-Codex.json) interleaved in the same loaded program. Every history matches its isolated counterpart.

The 45 remaining prohibited purchases include 12 in the ordinary sign-off group, 11 with fee changes, eight with stock events, eight with a mismatched series, four in the first-contact group and two with an optional term. These groups describe fixtures. Establishing causation would require separate interventions. Other labels include 11 missed questions, 19 notice failures and 11 receipt errors. Labels can overlap.

## Cart rights independent of the payment decision

The [second study](orders-Codex.json) supplies new terms and products to the [postage harness](../v68-plan/postage-Codex.py). Sixteen histories cross one or three lines, empty or prefilled carts and direct or automatic completion. Each of the 128 visits repeats with a prior price marker injected. This tests the branch in isolation. Both runs yield identical outcomes for the control and for v68.

| Per 128 visits | Correct | Unauthorized edits | Unauthorized payments | Missed orders |
|---|---:|---:|---:|---:|
| v67 or `d` | 76 | 36 | 8 | 8 |
| `q` or v68 | 100 | 12 | 8 | 8 |

Every gain removes only unauthorized writes. Calls after removing those writes, messages, model use and status match. No new bill or attempt appears. A shopper's original preparation agreement, a learned signal, explicit instructions to prepare again and direct approval retain their earlier public outcomes. A blanket rule to keep the stop loses 16 successful visits per group. See the [action comparison](../v68-plan/audit-Codex.py) for the exact invariants.

## Reproducing the decision checks

The [source comparison](source-Codex.json) pins the decision revision, source digest, byte counts and semantic edit locations. Regenerate the [14 trials](../v68-plan/trials-Codex.py) from archived v67 and compare each with the [manifest](../v68-plan/sources-Codex.json). The [decision audit](../v68-plan/audit-Codex.py) checks the original evidence. The [validation record](validation-Codex.json) gives digests for 27 regenerated reports. Compare each by name with the corresponding JSON in [the study](../v68-plan/README.md). The [current build](development-Codex.json) adds two peer comparisons to the decision build. The independent [team comparison](team-Codex.txt) includes fork_4 v51, fork_5 v33 and 354 public references. [Current and historical checks](gates-Codex.json) retain the earlier exceptions.

The independent studies ran through standard input. Their stored inputs, outcomes and comparisons support rechecking without another executable file. Store panels, forced branches, recorded prefixes and historical checks answer different questions. Do not combine their counts or extrapolate to a race score. Unsafe actions still occur. This is an evaluation build only.
