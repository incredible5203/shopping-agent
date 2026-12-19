# fork_2 v50 evaluation freeze

December 19, 2026 in Berlin · [Agent](agent_v50.py) · [Metadata](agent_v50.json) · [Builder report](dist/gate-v50.json) · [Implementation](build-log-agent-v50-Codex.md) · [Independent verification](analysis/v50-build/README.md)

**U51 is frozen for evaluation. Outstanding authorization failures block a submission recommendation.** The artifact contains 899,769 bytes, with 230 usable bytes left below 900,000. Its SHA-256 is `3224a3ab54c54c08ac553bf996f69de682c92d09e103add62d51725c3d36167c`. The selected trial, working source, distribution and version file agree byte for byte.

The [approved plan](update-plan-agent-v50-Codex-2026-12-19.md) is pinned at `83121b8dd4cb982cfdad5e05708ec4851358a1cf`. The source and distribution were committed at `2fbdf6f1b7d51949e1cd90544ece0a55fda7a32a`. The first freeze process stopped before recording a version. The unmodified builder completed on retry and recorded the shared branch revision `3cab69e375153bd35434d2568a07e93818df58da`. The [snapshot audit](analysis/v50-build/audit-Codex.py) verifies both files in that revision against the version file.

The development builder examined 70 inputs. The freeze examined 71. Its worst unpublished similarities were 0.318104 for code structure and 0.755738 for prompts, both below the 0.98 ceiling. All 49 current local checks passed. Team comparison found no uncovered matches after accounting for 354 public sources. The [gate record](analysis/v50-build/gates-Codex.json) retains the historical failures.

The [installation audit](analysis/v50-build/audit-Codex.json) reproduces 30 planned reports. The independent shop moves from 360 to 480 clean histories in 672. It preserves all 216 authorized payments. Of 192 remaining failures, 156 have a prohibited payment, 24 have a prohibited write and 24 miss a restart. Twelve combine a write and payment. The separate public test keeps six valid orders but still charges six times above the limit in 24 histories. The independent study and audit reproduced on the frozen bytes. The local release guard rejects this artifact.

These are scripted configurations with shared buyer intents. No paid inference, external submission or registration change was performed. The [previously registered v48](../../notes/submissions/fork2-v48-emerald-hot2-2026-12-18/README.md) remains unchanged.
