# fork_2 v87 freeze

21 December 2026 in Berlin · U88 · [Build](build-log-agent-v87-Codex.md) · [Validation](analysis/v87-build/README.md) · [Version metadata](agent_v87.json) · [Local builder report](dist/gate-v87.json)

The common writer archived [agent_v87.py](agent_v87.py) from the committed working and distribution sources. All three are byte-identical at 899,880 bytes, SHA-256 `c0a0f8989db45b16b2c41e10cc4dc7a1fb60cabb9ba41bc1a2ba1bd4e442b927`. The [selected trial](update-plan-agent-v87-Codex-2026-12-21.md) preserves an approval wait and a cancelled cart across supported replies. Reversal recovers frozen v86.

The primary set stays at 7,024/7,392. The [independent museum trial](analysis/v87-build/pressroom-results-Codex.md) gains 672 successes without losing a previous success. The remaining 448 failures include 192 prohibited payments, 192 visits with forbidden edits, 48 missed restarts and 16 visits with repeat attempts after refusal.

**Evaluation only.** No new submission, paid run, wallet action, release recommendation or estimate of future race performance accompanies this checkpoint.

## Comparison inventory

The two builds read 140 entries and the team scan read 158. Other sessions subsequently added `fork_4/agent_v69.py` and `fork_5/agent_v50.py`. Their SHA-256 values `0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2` and `d08a301f81d3b2baf0de9ceb72dcec2aa9645e593fa029877416ab2298be16f2` were already present in the content-addressed comparison inputs. Each new file is identical to its own distribution. For exact path-count reproduction, use the other forks from `8279e3e78` with this fork at its build commit. Later inventories can contain duplicate paths for those same contents. Keep the original signed-off counts with the archive.
