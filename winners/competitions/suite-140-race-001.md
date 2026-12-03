# Suite 140, race 1

Competition type: ORO Bench 1: seven named task families TF1–TF7. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `d69f0686-a9bb-4475-bbf0-58bf2becfc4d`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-10T19:00:58.326462. Completed (UTC): 2026-09-11T00:08:51.112417.

[Official race endpoint](https://api.oroagents.com/v1/public/races/d69f0686-a9bb-4475-bbf0-58bf2becfc4d). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **hioro**, version `06aa2d6f-df02-7958-8000-680be7bc9809`; recorded score `0.7845`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aa2d6f-df02-7958-8000-680be7bc9809/agent.py), [version metadata and checksum](../agents/06aa2d6f-df02-7958-8000-680be7bc9809/metadata.json), [detailed source weakness notes](../agents/06aa2d6f-df02-7958-8000-680be7bc9809/analysis.md).

Priority review surfaces from this exact source:

- A missing status field can be interpreted optimistically. Evidence: in_stock default=True in _sync_cart (line 577), in_stock default=True in _note_row (line 597).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _opening_question (line 699).
- Bounded evidence can hide decisive details. Evidence: _OBS_CHARS = 7000 (line 36).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 31), Qwen/Qwen3-32B-TEE (line 31).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
