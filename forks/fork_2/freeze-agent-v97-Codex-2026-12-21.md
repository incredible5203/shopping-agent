# fork_2 v97 evaluation freeze

21 December 2026 in Berlin · [Implementation](build-log-agent-v97-Codex.md) · [Frozen program](agent_v97.py) · [Manifest](agent_v97.json) · [Common builder](dist/gate-v97.json) · [Evidence and replay](analysis/v97-build/README.md)

The numbered file, working source at build commit `26611d7f529303f22fe343da73bb2c1be2d0e31e` and distribution are identical. Each has 899,879 bytes and SHA-256 `3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288`. The strict size limit leaves 120 bytes. Preserve the numbered file.

[The comparison](analysis/v97-build/validation-Codex.json) records 33,624 of 34,640 correct primary visits, up 548 from v96 with no lost successes. All 10,528 correct paid visits remain. There are still 832 prohibited payments, 192 visits with prohibited writes and 144 missed purchases. These flags overlap. The independent and installed builders agree on 157 comparisons. All 49 current checks pass. Five inherited groups remain incomplete. The 1,097 matched visits give identical observations in three orders.

**Evaluation only.** No new submission, wallet operation, purchase or paid evaluation occurred. The local tests do not establish live race performance.
