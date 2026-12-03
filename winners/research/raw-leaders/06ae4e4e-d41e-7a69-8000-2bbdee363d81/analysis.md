# Katapa — version 2

Version: `06ae4e4e-d41e-7a69-8000-2bbdee363d81`. SHA-256: `ad5558fe6b142ba29ee4c8a4d9da52caa6edb9d23414aa932f994d76c8c9105e`.

Competition scope: suite 160: ORO Bench 6: generated store worlds (world contract 8).

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 15,793 lines, 1565 function/method definitions and 17 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 15781](agent.py#L15781).

Class structure: [ArgCheck](agent.py#L1038), [SendFault](agent.py#L1054), [_smc_ModelCall](agent.py#L1072), [_smc_WorldCall](agent.py#L1212), [_smc_Pacer](agent.py#L1274), [Wire](agent.py#L1286), [Records](agent.py#L1394), [_smd_PropTally](agent.py#L1590), [Needs](agent.py#L1641), [_sme_Turn](agent.py#L2120), [CartBook](agent.py#L2166), [Errand](agent.py#L2430), [_smw_Call](agent.py#L15738), [_smw_Batch](agent.py#L15742), [_smw_Booking](agent.py#L15752), [_smw_Loop](agent.py#L15761) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 1138), `/environment/call` (line 1232).

Observed model literals: `anthropic/claude-haiku-5.5` (line 7), `anthropic/claude-sonnet-5.5` (line 7), `openai/gpt-6-luna` (line 7).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Bounded evidence can hide decisive details (medium)

Review method: automated_static_triage.

Evidence: [_SMB_CLIP_DEPTH = 8, line 306](agent.py#L306).

The source configures fixed truncation limits. Long titles, compatibility tables, reference chains or a late change can fall beyond the retained prefix. A model can then accept an apparent match or decline without the decisive fact. The constants establish this risk surface; their presence alone does not establish an incorrect truncation in an executed path.

Development response: Retain required fields and provenance separately from display text; preserve the exact constraint-bearing span and change events. Test a valid product whose required value occurs beyond each configured prefix.

### 2. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [anthropic/claude-haiku-5.5, line 7](agent.py#L7); [anthropic/claude-sonnet-5.5, line 7](agent.py#L7); [openai/gpt-6-luna, line 7](agent.py#L7).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [one_prop_hint, line 686](agent.py#L686); [lead_value, line 705](agent.py#L705); [ref_figs, line 799](agent.py#L799); [ref_parse, line 861](agent.py#L861); [ref_span, line 889](agent.py#L889); [drop_named, line 1810](agent.py#L1810); [pinned, line 1901](agent.py#L1901); [_sme_hear_meta, line 1956](agent.py#L1956).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_smf_samples, line 2774](agent.py#L2774); [_smf_shared_samples, line 2927](agent.py#L2927); [product_question, line 4426](agent.py#L4426); [_sml_quotes_sample, line 6380](agent.py#L6380); [_smo_probe_reqs, line 9086](agent.py#L9086); [_smo_probe_ran, line 9092](agent.py#L9092); [value_probe, line 9099](agent.py#L9099); [probe, line 4767](agent.py#L4767).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
