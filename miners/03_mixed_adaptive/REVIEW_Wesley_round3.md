# Third review of `mixed_adaptive` after the model-routing update: Wesley

| | |
|---|---|
| Reviewed artifact | [`agent.py`](agent.py): 272,012 bytes, SHA-256 `71e26ed4…` (matches [registry.json](registry.json)) |
| Commits reviewed | `ca9d22d` (round-2 decisions), `9e37798`/`815f401`/`11534aa` (cost policy and model research), `9e06b8e`, `5522ac3`, `8fc9fca` (agent changes) |
| Documents reviewed | [ken-model-routing-update.md](../../notes/ken-model-routing-update.md), [inference-cost-policy.md](../../notes/inference-cost-policy.md), [active-agent-contract-audit-2026-12-03.md](../../notes/active-agent-contract-audit-2026-12-03.md), [wesley-round2-decisions.md](../../notes/wesley-round2-decisions.md), AGENTS.md |
| Date | 2026-12-03 |
| Method | I read the routing and response-validation code and checked it against the saved OpenRouter catalog and ORO allowlist, and against the upstream proxy, sandbox runner and local harness. I re-ran the suite (745 passed). I ran offline probes on **all three shipped bundles** with a scripted proxy, and re-ran the round-2 probes. No network, no inference, no archived code execution. Nothing in the repository was changed except adding this file. |

Sections 3–4 and the appendix are shared by the three family reviews. Sections 1–2 are specific to this family.

---

## 1. Summary

- **Agent code changed only in its model layer.** OpenRouter only; Haiku 5.5, Sonnet 5 and GPT-6 Luna with explicit non-thinking controls; response validation; a build-time model contract. That layer is careful, and the controls match the saved endpoint capabilities.
- **For this family, the specialist rules matter most.** Sonnet 5 is reserved for interpreting fresh shopper replies and for plan repair. Interpreting the shopper is this family's job, yet:
  - **M3:** one transient error anywhere disables Sonnet for the rest of the episode.
  - The two-call allowance is shared with repairs.
  - Most revisions and approvals are therefore interpreted by Haiku without thinking.
- **Shared weak points:**
  - **M1:** the local practice run aborts every task at step 0.
  - **M2:** a non-OpenRouter token makes every network task a 0.
  - **M4:** an actor-only 400 pushes planning onto the fallback.
- **None of the round-2 repairs is implemented** (§3). MA1 is unchanged: "Actually my budget is now 80 credits." still blocks every finish.
- **Recommended next step:** fix M1 (a decision for you) and M3. Then do the round-2 batch-2 work on free-text revisions, and measure.

---

## 2. Family-specific notes

**Open round-2 items, all still reproducing:**

| Item | Status |
|---|---|
| MA1, free-text revisions | Open (V5) |
| MA2, opening and binding replies | Open |
| MA3, approval vs membership | Open (approval probe); the combined question is the agreed repair |
| MA4, refresh cost | Still unmeasured, now on a different model |

**How the routing change affects this family:**

- **Specialist budget.** Mixed adaptive refreshes every 2 steps and after every shopper message, so it makes the most planner calls. The first two shopper-reply compilations (or one reply plus one repair) use Sonnet 5; everything after that uses Haiku. Once MA1's free-text revision path exists, its accuracy will depend mostly on Haiku without thinking. Measure the interpretation error rate per model before relying on it.
- **M3 matters most here.** A 429 during the first refresh removes Sonnet before any shopper reply arrives.
- **Specialist allocation.** Spend the two Sonnet calls on revision and approval replies (the decisions that invalidate approvals) rather than on plan repairs. Plan repair can use Haiku with the W1 field diagnostics.

**Order for this family:**

1. M1 and M3.
2. The shared batch 1 from the round-2 decisions.
3. MA1 revisions plus confirmation questions (batch 2).
4. The specialist allocation rule above.
5. M4.
6. A practice run with telemetry: interpretation accuracy, calls per task and finish rate.

---

## 3. Status of the round-2 findings

[wesley-round2-decisions.md](../../notes/wesley-round2-decisions.md) accepts X1–X9 and the family items, and puts MO2 first. It also states that the later commits **don't implement them**. I re-ran the round-2 probes on the new bundles, and every round-2 defect reproduces unchanged in all three:

| Probe | Result on the current bundles |
|---|---|
| V1, reply "Yes." to a membership question | Membership unresolved; buy refused |
| V2, message `maxLength` 200 | No membership question generated |
| V3, decline after inspecting every hit | Refused |
| V4, cheapest after inspecting every hit | Refused |
| V5, "Actually my budget is now 80 credits." | Budget latched as pending; every finish blocked |
| V7, `eq black` vs "Jet Black" | Unknown; no question path exists |
| MO2, certified search, four widgets, `a` cheapest | Buying `a` needs four membership questions |
| Approval probe, "Yes, go ahead and buy it." | Approval completed; membership unresolved; buy refused |

New upstream evidence for the X3 premise: the inference proxy states that "the validator's user-simulator runs on Mistral Small" (`public/oro/docker/proxy/validate_model.js`, in the shopper-fallback comment). The shopper is an LLM, so free-text replies are the normal case. That answers Kevin's caveat that the blocking claims assume no structured shopper evidence is available.

I accept these corrections from the round-2 decisions:

- **Observed exhaustion.** My "broad keyword plus `has_more:false`" sufficient condition is wrong. The upstream search is a BM25 top-k query, with `k` defaulting to 10 and at most 1000, and it returns no total and no continuation flag (`public/oro/src/search_engine/worlds.py:213-237`). Any `has_more:false` comes from the world's tool wrapper and can't prove the catalog is exhausted. Kevin's alternative (enumeration adapters with guarantees the interface actually gives) is the right path.
- **Approval as membership.** A generic approval doesn't prove membership; the probe approved a carrying case too. The combined membership-and-purchase question is the better repair.
- **Reply classification.** "Not a problem, go ahead" refutes my leading-`not` rule.
- **T3.** It isn't a deadline override, and the same evidence standard applies throughout the episode.

---

## 4. Review of the model-routing changes

**What holds** (verified against the saved catalog, the upstream proxy and the code):

- The ORO OpenRouter allowlist includes all three models.
- OpenRouter's canonical slugs (`anthropic/claude-haiku-5.5-20261007`, `openai/gpt-6-luna-20260922`, `anthropic/claude-sonnet-5-20260630`) pass `served_model_matches`.
- All three endpoints list `reasoning`, `response_format`, `tools`, `tool_choice` and `max_tokens`, and none lists `temperature`, so dropping it is correct.
- The proxy forwards `reasoning` untouched and forces `usage.include=true`, so cost metadata does arrive.
- Error envelopes, refusals and truncated choices are rejected before use.
- Telemetry on stderr (at most 512 events per task) is far below the validator's 2 GiB per-evaluation disk budget.
- The suite re-runs to **745 passed**, and the bundle bytes and SHA-256 hashes match `miners/registry.json`.

Weak points, verified with a scripted proxy (`post_verbose`, no network) on all three shipped bundles:

### M1. The documented local practice run aborts every task
**Critical for measurement · new in `9e06b8e`/`8fc9fca` · verified (R1, R3)**

What happens:

- The local runner always sets `SANDBOX_MODEL`, defaulting to `deepseek-ai/DeepSeek-V3.2-TEE` (`docker-compose.yml:303`; `subnet/local_generated_validator.py:710`), and passes it into the sandbox (`:430-431`, `:440`).
- `InferenceModelPolicy` rejects any non-approved value, so `run_episode` returns `[]` **with zero environment calls** on every task (R1).
- Pinning an approved model makes local runs work, but it replaces the role chain with that one model (R3: a 503 on pinned Haiku never falls back to Luna).
- On the network, `sandbox_runner.py` doesn't set `SANDBOX_MODEL`, so the configuration that actually runs there **can't be exercised locally at all**.

Every round so far has ended with "measure on the practice world before tuning". This blocks that step.

The upstream miner guide describes `SANDBOX_MODEL` as the model of the *included reference agent* and says "custom agents choose their own models in code" (`public/oro/docs/miner-guide.md`, Setup). AGENTS.md now says unsupported configuration "must stop before calls", so the fix needs your decision. Options:

1. **Treat `SANDBOX_MODEL` as advisory.** An approved value pins that model; any other value is ignored with a telemetry record, and the approved role chain runs. No unapproved model is ever called, so the cost policy still holds. This needs an AGENTS.md wording change.
2. **Use a separate opt-in pin variable** (for example `ORO_MINER_MODEL_PIN`) and ignore `SANDBOX_MODEL` entirely.
3. **Minimum:** keep the abort, but document the exact local command, and add a launcher that runs the default chain locally (for example by unsetting `SANDBOX_MODEL` inside the sandbox through a supported harness option, if one exists).

**Acceptance:** `docker compose run test --agent-file miners/0x/agent.py` with the default `.env` runs the approved role chain and records telemetry for every task.

### M2. The network run depends on which provider your registered inference token uses
**High · deployment precondition · verified (R2)**

On the network, `INFERENCE_PROVIDER` is the provider of the miner's registered inference token (`subnet/validator/main.py:729`, passed through `sandbox_runner.py:130`). If that token is a Chutes token, every task returns `[]` with zero calls (R2), and every task scores 0. This is consistent with the OpenRouter-only decision. The risk is operational.

**Solution:**

- Add a pre-submission checklist item: the registered inference token is OpenRouter-backed and has credit.
- Have each episode emit one clear stderr line when configuration is rejected, so a misconfigured submission is visible in the validator's `stderr_tail`.

### M3. One transient error permanently disables the Sonnet specialist
**Medium · new · verified (specialist probe)**

`InferenceModelPolicy.account()` counts any response without `usage.cost` as unknown cost. That includes a failed request with no body (503, timeout) and an error envelope (429). One such failure on *any* model sets `cost_unknown_calls`, which removes Sonnet 5 from shopper-reply interpretation and plan repair for the rest of the episode. The rule was meant for billed responses with missing metadata. Failed requests aren't billed responses.

**Solution:**

- Increment `cost_unknown_calls` only for successful responses (choices present, no error) that lack a valid `usage.cost`.
- Failed Sonnet attempts still consume its two-call allowance, as designed.

**Acceptance:** a 429 on Haiku followed by a fresh shopper reply → the interpretation uses Sonnet 5.

### M4. Per-model quarantine is too broad for request-specific 400/422 errors
**Medium · new · verified (R4)**

Status 400 or 422 quarantines the model for the whole episode, for both planner and actor requests. Actor requests carry the world's tool schemas verbatim. A schema that one provider rejects returns a 400 that is specific to that request shape. In the probe, an actor-only 400 on Haiku moved later **planner** calls (which send no tools) to Luna for the rest of the episode.

**Solution:**

- Quarantine 400 and 422 per model and request shape (planner vs actor).
- Keep whole-model quarantine for 402, 403 and 404, for a served-model mismatch, and for a reasoning-contract violation.
- Record the shape in telemetry.

### M5. The heaviest protocol now runs on the light model
**Medium · unmeasured**

- Every ordinary planner refresh, including the initial compilation, now uses Haiku 5.5 without thinking. That is the 18,818-character protocol prompt (X7), asked to produce JSON plans of up to 5,000 tokens.
- Sonnet 5 is limited to two calls per episode and suppressed in the finish phase. In the finish phase, planner output is capped at 2,500 tokens, and `finish_reason: length` is now rejected. A finish that follows new shopper or cart evidence (for example, the approval reply) needs a successful refresh, because `must_refresh` blocks it until then.
- No plan-shape error rate, repair rate or truncation rate per model has been measured, and M1 currently blocks measuring it locally.

**Solution:**

1. Fix M1.
2. Run the practice world with telemetry and compare, per model and family: repair rate, `length` rejections, planner seconds, calls and finish rate.
3. Do X7 (capability-selected prompt sections) before further model changes, since it directly reduces the light model's load.

### M6. The context cap is still sized for the previous model
**Low · code and catalog**

`context_limit = 420_000` bytes (`mining_runtime.py:1620`) was chosen against DeepSeek's 128K window. All three selected models list a context window of about 1M tokens. The cap now causes avoidable `PlanningFailure` when the essential evidence is large; Kevin's own W9 probe stopped planning on a 430 KB opening.

**Solution:** derive the cap from the selected model's context length, minus the output budget and a safety margin. Keep the cost and latency telemetry so the increase is visible.

### M7. Output varies from run to run, with no seed or variance record
**Low · code and catalog**

The selected models don't advertise `temperature`, so planner output is no longer deterministic. Luna does list `seed`, but none is sent. Offline tests can't show run-to-run variance.

**Solution:** send `seed` where the endpoint supports it, and record a hash of each compiled plan in telemetry, so practice runs can measure variance.

---

## Appendix: routing probes

The probes loaded each shipped `miners/*/agent.py` (272,014 / 272,013 / 272,012 bytes) and replaced `ProxyClient` with a `post_verbose` stub. The stub returned per-model results for planner requests (no `tools`) and actor requests (with `tools`). The fixtures came from `tests/test_mining_runtime.py`. There was no network, no inference and no archived code execution. All three bundles gave the same result.

| ID | Setting | Result |
|---|---|---|
| R1 | `SANDBOX_MODEL=deepseek-ai/DeepSeek-V3.2-TEE` (the local default) | 0 environment calls, 0 model requests; `inference_configuration_unresolved` |
| R2 | `INFERENCE_PROVIDER=chutes` | 0 environment calls, 0 model requests; `inference_configuration_unresolved` |
| R3 | `SANDBOX_MODEL=anthropic/claude-haiku-5.5`, first call 503 | Only Haiku is used (no Luna fallback); the episode continues |
| R3b | No pin, first call 503 | Haiku, then Luna |
| R4 | Actor requests to Claude models return 400; planner fine | Actor moves to Luna; in mixed_adaptive the next **planner** request also goes to Luna |
| Specialist | `account(LIGHT, None)` or an error envelope with code 429 | `cost_unknown_calls = 1`; the `plan_repair` and `interpretation` candidates drop Sonnet 5 |

The round-2 rows in §3 come from re-running the round-2 probe set (named kind, no `evidence_contract`, free-text replies) against these bundles. The probe scripts are not committed. The inputs above are enough to rebuild each one as a regression test.
