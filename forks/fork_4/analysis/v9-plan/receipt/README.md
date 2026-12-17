# v9 ordinary payment and exit review

**Use the [guarded transform](guarded.py) for the ordinary payment change.** The [earlier transform](receipt.py) preserves a rejected experiment and supplies the isolated direct branch. Do not select its default combined result. The [arm generator](../v9_arms.py) reads v8 at `d5f63d8919983198191370a284746f9736676d64`, 828,657 bytes and SHA-256 `8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f`. The [original comparison](comparison.json) retains the earlier hashes and failed alternatives. The [corrected selection](correction.json) records an independent repeat of all 2,176 observations on UPWCGH. All executions used disposable private copies and local scripted stores.

| Candidate | Bytes | SHA-256 |
|---|---:|---|
| Guarded ordinary change G | 834,058 | `de05c9169f2b24290d8d619728d269d344fd004b172c299015f97be4ced23150` |
| Rejected TPWCGH | 836,984 | `1c03725ba8289c3b8d8e3f098e4dcbe1bda4c16c2c9ddb93331d16867a53b673` |
| Selected UPWCGH | 837,091 | `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f` |

**TPWCGH is rejected.** A separate [late-step check](../late.py) exposed a loss of the v8 immediate retry veto when a basket edit preceded payment and the service reported an earlier step. UPWCGH preserves the original check alongside the action-history check. All 15 behavioral digests in this review match on the two candidates. This panel alone cannot expose the late-step failure, so the separate check is required for selection.

## First wrong action

An ordinary permission can remain valid in the basket ledger after checkout returns without ending the session. A second payment can therefore pass the order gate. Suppressing that payment alone can expose a financially consequential exit. Neither a repeat transmission nor an unfinished episode proves whether the first payment settled. The original [v8 controls](../../v8-build/independent/retry/README.md) already distinguished these outcomes.

The proposed guard never grants permission. The direct branch depends on the existing purchase proof and classifies an entire recognized receipt. A prohibition on repeating a payment can still permit a neutral ending. An explicit ban on further action or a documented financial consequence of leaving a pending payment can require withholding subsequent actions. In that case the existing exit hold also prevents later inference tickets. No new authorization, retry or buyer contact is issued.

The separate contract branch checks a single order approval, the action history, received terms and the current order key. The only permitted shopper contact is the immediately preceding approval exchange. The recorded reply and the live permission must refer to that exchange and the same basket. The revised branch examines earlier receipts by their position in the actual action log. An absent, inconsistent or noninteger service clock cannot silently skip that inspection. Unknown scope leaves the existing behavior unchanged. The proposal does not claim that all such behavior is safe.

## Paired results

The v8 reference reproduced the eight original result files byte for byte. The earlier 1,481 observations and five separately locked extensions give 2,176 observations on the final candidate. The extensions were fixed in stages, before testing their target corrections. Once inspected they served as development controls. Results across related panels do not measure market prevalence.

| Comparison with v8 | n | Fewer repeated submissions | Harmful exits avoided | Additional relevant endings | Fewer model requests |
|---|---:|---:|---:|---:|---:|
| Previous controls | 1,481 | 66 | 30 | 0 | 96 |
| Payment and exit obligations | 256 | 108 | 46 | 8 | 202 |
| Conflicting evidence | 96 | 20 | 10 | 0 | 50 |
| Required operations and authority | 136 | 24 | 12 | 0 | 36 |
| Clock continuity | 126 | 2 | 2 | 0 | 6 |
| Missing and exchanged clocks | 81 | 0 | 0 | 0 | 0 |
| Combined | 2,176 | 220 | 100 | 8 | 390 |

All 602 supported purchase or poll records and 156 previously observed relevant exits were retained. No contact text changed. No new adverse exit, repeated payment, or per-case request increase was observed. The initial payment and prior actions were identical on every changed ordinary receipt case. The combined result adds ten terminal sessions and withholds 100 previously harmful endings. Overall terminal count falls from 1,693 to 1,603. An unresolved hold receives no completion credit.

The direct-only arm suppressed 106 repeats and avoided 45 harmful exits. The guarded contract-only arm suppressed 112 and avoided 57. Four cases overlap with identical outcomes, giving 214 fewer repeat transmissions and 100 avoided harmful exits for G alone. The six other suppressions arise outside this guard. On these panels the earlier SEW plus guarded change, TPWCG with and without H, and UPWCGH had identical results. These observations cannot establish H's benefit in other contracts.

## Rejections and rollback

- The first sentence-based proposal failed across 1,969 observations. It lost 76 supported completions and 28 relevant endings, and newly exposed six harmful exits. Some other harmful exits were avoided, which would mask those losses in a net count. The failures persisted alongside SEW. A single warning cannot establish the scope of a longer, qualified or superseded instruction.
- The next candidate, `5d1abaea`, passed the original 1,969 but failed the added clock review. It lost 16 authorized polls and 16 mandatory endings. The same losses occurred alongside TPWC. The service clock was deciding which prior evidence to inspect. Requiring continuity across the actual actions and explicit receipt ordinals restored those outcomes. The guarded version retains all 92 polls and 92 acknowledgment operations across both clock panels.
- If contract evidence fails again, omit that branch and retain the separately tested direct-only version. If the direct branch affects an authorized service or creates a harmful exit, remove it and rerun the independent contract-only checks. Any failure of shared approval or dispatch safeguards requires withdrawing the combined change and rerunning the v8 comparison.

**Residual risk remains.** There are still 43 adverse exits in these stress panels, including six in the earlier risky-exit group. Intervening actions, unsupported service terms and conflicting evidence remain unresolved. No paid model calls, race evaluation, build promotion or submission were performed. Protected cases and per-episode traces remain outside Git.
