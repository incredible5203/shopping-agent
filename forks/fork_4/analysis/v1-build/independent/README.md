# Independent checkout review

The [paired comparison](compare.py) loads the byte-verified v0 fork and a separately hashed candidate in fresh Python processes. Both use the local in-memory proxy and simulated clock. All requests, shop data, model responses and charges are synthetic. These are development checks. They do not measure race performance.

* The [component review](review.py) starts at a seeded one-product cart. It checks shop transmissions across consent, cancellation, conditional replies, mismatched totals, currencies, price or stock changes, emergency finishing, low funds, required notices, typed joint terminal actions and citations of unrelated events. A negative case checks prevention of the prohibited action. A blocked component alone does not demonstrate a completed episode.
* The [public entry-point review](episodes.py) uses a new store with renamed tools. Each row runs through `agent_main`. The 12 conditions each have a three-step and eight-step variant. The shop records edits, shopper contact and the terminal action. The script tests willing and unwilling shoppers, misleading responses, obligations missing from the brief, opposite instruction polarities and legal orders without approval. Every passing episode must finish and respect its message allowance.
* The review preceded the final build. Issues found on intermediate candidates went back to the builder. Re-running these controls on revised bytes measures regression protection. The [D34 held-out interface set](../../../../../notes/heldout-interface/README.md) documents X0 and X2 inference protocols. No compatible, independently approved Hero protocol was available. No held-out world was used to write the checks. The D34 comparison remains unverified.

## Candidate result

Two fresh runs produced byte-identical [paired observations](comparison.json) on the 898,354-byte working source. The program checks the supplied digest, saves both traces and fails if any candidate control fails.

| Suite | v0 | Candidate | Kept | Gained | Lost | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Seeded components | 11/43 | 43/43 | 11 | 32 | 0 | 0 |
| Full episodes | 8/24 | 24/24 | 8 | 16 | 0 | 0 |

All 24 full episodes finished on both versions. The eight allowed purchases remained purchases. The 16 prohibited orders became declines. Neither version raised a recorded execution error. The number of simulated model calls rose from 164 to 174 across the 24 episodes. This result is limited to one-product synthetic stores with scripted model outputs and known response shapes. It cannot certify untested language, arbitrary store interfaces, actual inference prices or main-race gains.

Run from `private/oro`. For a byte-identical build the same command accepts `forks/fork_4/dist/agent.py` as its source.

```sh
set -eo pipefail
p=forks/fork_4/analysis/v1-build/independent
candidate_sha256=1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75
python3 -IB "$p/compare.py" forks/fork_4/agent.py "$candidate_sha256" | cmp "$p/comparison.json" -
```
