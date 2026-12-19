# fork_2 v49 evaluation freeze

December 19, 2026 in Berlin · [Agent](agent_v49.py) · [Metadata](agent_v49.json) · [Official gate](dist/gate-v49.json) · [Implementation](build-log-agent-v49-Codex.md) · [Independent verification](analysis/v49-build/README.md)

**U50 is frozen for evaluation. A new submission is blocked by the remaining authorization failures.** The artifact contains 899,857 bytes with 142 usable bytes left below 900,000. SHA-256 is `97f23527da74332b0e51100edf87129f914c0bfe8fab08ca07ebced640f40dfc`. The selected trial, working source, distribution and version file agree byte for byte.

The [approved plan](update-plan-agent-v49-Codex-2026-12-18.md) is pinned at `e5e46d5487e54d36594e44ff90c5e6a80c971a92`. Implementation commit `64ad548c22fdcbc3633e979ea5b753bf3388dcb0` contains the two verified files and the installation audit. A concurrent fork_5 planning commit moved the shared branch to `f9fecef2c791328c68049abf601bfe75c9d39b50`. The unmodified builder recorded that revision. The source and distribution are identical in both commits. The [snapshot audit](analysis/v49-build/audit-Codex.py) checks both files against the recorded commit.

The development builder compared 68 inputs and the freeze builder compared 69. The worst unpublished similarities were 0.318170 for structure and 0.755738 for prompts against 0.98. The separate team comparison found no uncovered matches after excluding material in 354 public sources. All 49 current checks pass. Historical misses remain in the [gate record](analysis/v49-build/gates-Codex.json).

The [installed comparisons](analysis/v49-build/audit-Codex.json) reproduce 27 plan reports. The independent basket study retains all 240 authorized orders, moves from 312 to 504 clean histories in 624 and includes 84 prohibited payments, 24 prohibited cart changes and 24 missed restarts. Twelve histories have both a payment and a cart failure. The separate 18 public entry histories all finish as expected. Scripted histories are dependent and cannot predict a live score. The frozen audit and the independent store reproduce the installed results. The release guard exits unsuccessfully by design.

No registration change, network evaluation or paid inference was performed. The [previously registered v48](../../notes/submissions/fork2-v48-emerald-hot2-2026-12-18/README.md) is unchanged.
