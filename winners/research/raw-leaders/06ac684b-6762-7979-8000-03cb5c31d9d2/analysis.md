# raikou — version 1

Version: `06ac684b-6762-7979-8000-03cb5c31d9d2`. SHA-256: `0cd4cf22c937d3cb52ea0adf2ae8ec82320fa22021d86623c5fe6a6e91281cea`.

Competition scope: suite 146: ORO Bench: composed TF8 shopper situations (historical contract v3).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,051 lines, 356 function/method definitions and 21 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4040](agent.py#L4040).

Class structure: [ModelJob](agent.py#L169), [Clock](agent.py#L509), [Inference](agent.py#L538), [Turn](agent.py#L617), [StoreSession](agent.py#L623), [Variant](agent.py#L706), [Catalog](agent.py#L728), [Inquiry](agent.py#L843), [OwedNotes](agent.py#L864), [Shopper](agent.py#L931), [RecordKeeper](agent.py#L1495), [QuestionPolicy](agent.py#L1647), [ShelfProfile](agent.py#L1977), [ShelfScore](agent.py#L2056), [ShelfTerms](agent.py#L2065), [Scout](agent.py#L2095) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 540), `/environment/call` (line 675).

Observed model literals: `z-ai/glm-5.2` (line 10), `openai/gpt-6-luna` (line 11).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [z-ai/glm-5.2, line 10](agent.py#L10); [openai/gpt-6-luna, line 11](agent.py#L11).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_post, line 562](agent.py#L562); [_post, line 683](agent.py#L683).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [amount, line 3222](agent.py#L3222); [_abstains, line 3930](agent.py#L3930); [agent_main, line 4049](agent.py#L4049).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [use_question, line 1734](agent.py#L1734); [_variant_probes, line 2329](agent.py#L2329); [question_turn, line 3650](agent.py#L3650); [opening_questions, line 3659](agent.py#L3659); [later_questions, line 3688](agent.py#L3688); [_probe_over_budget, line 4004](agent.py#L4004).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
