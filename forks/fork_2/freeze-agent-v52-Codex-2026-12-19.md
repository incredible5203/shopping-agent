# fork_2 v52 evaluation freeze

December 19, 2026 in Berlin · [Frozen source](agent_v52.py) · [Version record](agent_v52.json) · [Builder report](dist/gate-v52.json) · [Implementation](build-log-agent-v52-Codex.md) · [Verification](analysis/v52-build/README.md)

**U53 is frozen for evaluation. Outstanding payment and cart defects block submission.** The artifact contains 898,931 bytes, leaving 1,068 usable bytes below the exclusive 900,000-byte limit. Its SHA-256 is `6b740174b35e234b89927021e1f383bae91fbc212053003d7befc6ecb4a0e163`. The selected trial, working source, distribution and version file agree byte for byte.

## Scope and build

The [decision](update-plan-agent-v52-Codex-2026-12-19.md) is pinned at `64f6df6d19128530b8f655862a65cc8c10a61723`. The implementation commit is `76ad836fc5008caa4c780f7136678d6db30c0dea`. The version writer recorded shared revision `75c4bb2f748d47d9f457138fed6312ee8362897c` after fork_4 advanced. The source and distribution in both commits match the frozen file.

The agent preserves a narrow buyer veto on the only mandatory notice of the order total. It can stop a local refusal on the same cart and bill when all required work is done and no contact remains. The change neither grants permission to pay nor modifies cart rights. It leaves the earlier approval ceiling and recovery paths in place.

The development builder examined 76 comparison inputs. The refreshed comparison examined 78. The largest unpublished similarities were 0.317380 for structure and 0.755738 for prompts. Both passed the 0.98 ceiling. The [local gates](analysis/v52-build/gates-Codex.json) passed all 49 current checks. The team check reported zero uncovered matches after examining 354 public sources. The report retains the failures in historical suites.

## Evidence and limits

* [The installation audit](analysis/v52-build/audit-Codex.json) verifies 43 pinned files, 20 reproduced plan reports, the Race 58 chronology, both edit orders and 1,278 unchanged signatures. The matrix kept 3,531 passes across 4,156 cases. The separate preservation check covered 1,318 cases. Of 370 historical replays, 362 completed, preserving the 252 earlier wins. The same eight histories diverged on the baseline.
* [The original shops](analysis/v52-plan/stores-Codex.json) improved from 200 to 300 correct out of 320 with all 120 lawful purchases preserved. [The independent shop](analysis/v52-build/independent-Codex.json) improved from 72 to 120 correct out of 144. It retained 48 successful purchases, 1,272 store actions and 1,824 scripted model requests. Twelve self-payment statements still led to a charge and twelve affordable purchases were missed.
* The [separate cart and payment tests](analysis/v52-plan/controls-Codex.json) retain 156 prohibited charges, 24 prohibited cart changes and twelve overlaps in 672 histories. These directed histories cannot estimate a live failure rate. The frozen audit and independent shop reproduced the same results. The release check rejected promotion for the expected reason.

No live inference, submission or registration change took place. Race 58 measured [registered v48](analysis/v51-race58/review-race58-Codex.md). There is no official v52 score.
