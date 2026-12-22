# Train v126 evaluation freeze

22 December 2026 in Berlin · [Source](agent_v126.py) · [Manifest](agent_v126.json) · [Local build report](dist/gate-v126.json) · [Build and controls](build-log-agent-v126-Codex.md) · [Reproduction](analysis/v126-build/README-Codex.md)

The [approved trial](update-plan-agent-v126-Codex-2026-12-22.md), committed working copy, distribution and numbered source match byte for byte. Commit `df118d0374768fc9d24b554a0dffc9d2e34526ef` contains the build. The common writer emitted version 126 once, after all 58 selected reports matched. The verifier then checked the numbered file, its source at that commit, development report, manifest and regenerated dependency index.

| Property | Result |
|---|---|
| Length | 899,652 bytes |
| SHA-256 | `cf4b967a86e0a22e7e877a298e25d8e65bc9fdd8a001ce0996cace83aff39246` |
| Usable space below 900,000 | 347 bytes |
| Scope | Guard declared positive cart operations and provable increases against known explicit product conflicts |
| Disposition | Offline evaluation only. Deployment held. No submission or paid evaluation. |

The direction suite still has 142 wrong decisions in 678 tests. There are also unresolved approval, evidence, amount and purchase failures. The previous [submission analysis](similarity-agent-v125-train-v10-Codex-2026-12-22.md) records why the local checks cannot certify compliance. In particular, the prior fixed measurement vocabulary and conversions are still present. Preserve the frozen file and use separate experimental copies for corrective work.
