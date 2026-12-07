# R17 M0 qualifying submission on hot2, December 7, 2026

## Submission

The operator submitted the R17 primary MULTI build before Anthony's post-build
delivery gates and the three reviews. This was an operator-directed exception
to get a qualifying signal while hot1 was blocked by a rejected empty upload
([record](../hot1-empty-upload-2026-12-07/README.md)). The family-to-hotkey
mapping is unchanged: MULTI on hot2.

The bytes were staged from Git with asserting checks (SHA-256 match, exact
size and identity), and the CLI reported the same size:

| Field | Value |
|---|---|
| Artifact | `miners/02_multi_optimizer/agent.py` at build commit `86830260` |
| Implementation | `multi_optimizer.constraint_table.v21` |
| Bytes / SHA-256 | 487905 / `b5690509a773f8343c9b674c21a7a0ee5d81a9efaee50c0e7d11b03bd16e7907` |
| Wallet / hotkey / agent | `ridge` / `hot2` (`5GCZtgPaFQCm5LEcztA9kpDzprqv5n1Bpe2dPhadkMEHqRB7`) / `win` |
| Receipt | `ACCEPTED`, version `06b16db3-6e83-76b5-8000-28d7ab406c2b`, next allowed `2026-12-08 10:13:46+00:00` |
| Server | agent version 2, suite 160, submitted `2026-12-07T16:13:43` |

## Qualifying outcome

Both included qualifying runs completed by 16:14:37 UTC.

| Run | Duration (s) | Inference calls / failures | Reported cost (USD) | Episodes | Zero-step |
|---|---:|---:|---:|---:|---:|
| `06b16db4-6bfb-72d3-8000-4230b9aa3eba` | 20.0 | 60 / 0 | 0.0500 | 30 | 30 |
| `06b16db4-2b0d-7c6a-8000-c716835a9bd7` | 29.8 | 60 / 0 | 0.0582 | 30 | 30 |

- The final score is **0.0** (`state=ELIGIBLE`, `is_closed=true`). That is below
  the 0.55 threshold, so the version cannot be pinned.
- All 60 released episodes have `step_count=0` and `tool_call_count=0`. Every
  episode reports `end_reason=agent_stopped`, `failure_category=did_not_finish`
  and `termination_code=unknown`.
- Evaluation log bundles returned HTTP 404 `ARTIFACT_NOT_FOUND`, as they did
  for v19.

Raw public responses are under [raw/](raw/):

- `runs.json`
- `problems.json` (it includes the 30 public qualifying goals)
- `status.json`, observed at the time in `status.observed_at.txt`
- one episode feedback

## Comparison with the v19 M0 submission

| Version | Calls per run | Cost per run (USD) | Duration (s) | Zero-step episodes |
|---|---:|---:|---:|---:|
| v19 `4520891` M0 | 60, 60 | 0.047, 0.054 | 16.0, 17.0 | 30/30, 28/30 |
| R17 `86830260` M0 | 60, 60 | 0.050, 0.058 | 20.0, 29.8 | 30/30, 30/30 |

The live signature is unchanged. R16 and R17 repaired many offline-reproduced
paths, but did not remove this live first-stage stop.

## What the source shows, and what remains unknown

`run()` begins with `infer('compile', ..., validator=validate_compilation)`
before any world action. For compile, `infer` tries at most two models in
order, `anthropic/claude-haiku-5.5` and then `openai/gpt-6-luna`, with
`response_format=json_object` and the OpenRouter `reasoning` control set to
disabled. If neither yields a validated contract, `run_episode` catches the
error, emits `blocked`, and returns without a world call. Exactly two calls per
task with zero steps fits this path, where both compile attempts fail.

Checked and excluded with public evidence:

- Both models are on the current OpenRouter allowlist
  (`GET /v1/public/inference/models?provider=openrouter`).
- The public proxy source does not reject `reasoning` or
  `response_format=json_object`.

Still unknown: the raw model responses, which validator clause or transport
condition failed, and whether the deployed proxy and provider behavior match
the public reference. A transport-level "success" count does not prove that
the content was usable. The offline R16/R17 live-world harness uses the same
30 public goals, but scripted responders write the model outputs, so it cannot
reproduce this failure.

## Consequence

R17 S0 shares the design of a large validated compile before any world action.
Its v19 predecessor also showed about two calls per task with 29/30 zero-step
episodes. Resubmitting R17 S0 on hot1 is therefore likely to repeat this
outcome until the live first-stage failure is diagnosed. That diagnosis needs
the exact artifact to run against real approved-model responses. It is a paid
inference step and requires the user's explicit authorization.
