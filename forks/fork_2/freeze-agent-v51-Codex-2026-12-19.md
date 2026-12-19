# fork_2 v51 evaluation freeze

December 19, 2026 in Berlin · [Frozen source](agent_v51.py) · [Version record](agent_v51.json) · [Builder report](dist/gate-v51.json) · [Implementation](build-log-agent-v51-Codex.md) · [Independent audit](analysis/v51-build/README.md)

**U52 is frozen for evaluation. Outstanding payment and edit defects block submission.** The artifact contains 899,761 bytes with 238 usable bytes remaining under the exclusive 900,000-byte limit. Its SHA-256 is `6dfcc3a1f077599c52de5c507dc943d00d4fae856b317bc1d18c7c940a2bffa4`. The selected trial, working source, distribution and version file agree byte for byte.

## Scope and identity

The [development decision](update-plan-agent-v51-Codex-2026-12-19.md) is pinned at `9860670f939b884bcdfcc86f03e80087be40eceb`. The source and distribution were committed at `b34ab40abdf3b6f7eaffb406398c7f97337b2e16`. The builder recorded the shared branch revision `129582cfee31a995cf80a8627328b6910d89cec3` after fork_4 advanced. We verified the source and distribution in both revisions against the frozen bytes. The price reader preserves a supported ceiling through one scheduled approval. The terminal check stops a blocked attempt only when that approval contact is exhausted, the matching payable amount exceeds the limit and no pending evidence or action can alter this decision.

The development builder examined 74 comparison inputs. The freeze examined 75. Its largest unpublished similarities were 0.317746 for structure and 0.755738 for prompts, both below the 0.98 ceiling. The [local gates](analysis/v51-build/gates-Codex.json) passed all 49 current checks. The team check found no uncovered match after accounting for 354 public sources. Remaining historical failures are recorded.

## Verification and limitations

* The [source and installation audit](analysis/v51-build/audit-Codex.json) confirms both construction orders, 1,278 unchanged signatures, 39 earlier plan reports, six [Race 58 comparisons](analysis/v51-race58/README.md) and the 180-row event ledger. The full matrix retained 3,531 passes in 4,156 cases. Of 370 historical replays, 362 completed, preserving the 252 recorded wins. Eight histories still diverge on the baseline.
* The [independent public shop](analysis/v51-build/independent-Codex.json) improved from 76 to 88 correct histories out of 96. It prevented all twelve earlier over-limit payments and retained all 24 valid purchases, the same messages, 606 store actions and 1,236 scripted model requests. Both versions missed eight valid purchases under an explicit approval duty.
* The [separate basket study](analysis/v51-plan/frozen-Codex.json) still shows 156 prohibited payments and 24 prohibited cart changes in 672 histories, with twelve overlapping histories. A payment veto after a price notice can also go unrecognized. The independent shop and the audit reproduced on the frozen bytes. The local release check refused promotion for the expected reason.

No live inference, submission or registration change took place. Race 58 measured the [registered v48](../../notes/submissions/fork2-v48-emerald-hot2-2026-12-18/README.md). These controlled tests supply no official v51 result.
