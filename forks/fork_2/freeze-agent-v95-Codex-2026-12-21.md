# fork_2 v95 evaluation freeze

21 December 2026 in Berlin · [Build record](build-log-agent-v95-Codex.md) · [Frozen source](agent_v95.py) · [Manifest](agent_v95.json) · [Builder report](dist/gate-v95.json)

The numbered source, installed source and distribution match build `359e52e1a2aec95f3e1e6e1a3d2bf44fe3b918fd`. Each has 899,940 bytes with SHA-256 `3f5018a22220de1bc99e9d634c0b8095659ba6b6a90798cfd8f26544cff14f82`. The strict limit permits 59 further bytes. Keep the numbered copy unchanged.

[Validation](analysis/v95-build/validation-Codex.json) covers the revised build, 152 comparison artifacts and the [historical reconciliation](analysis/v95-build/README.md). The primary suite improves from 30,484 to 32,724 correct outcomes out of 34,640. The 10,528 valid orders remain correct. Outstanding payment, cart, delivery evidence, disclosure and termination defects remain material. Seven safer literal-instruction cases require more requests and produce a misleading explanation. Five inherited checks remain incomplete.

**Evaluation only.** No public submission, wallet operation, purchase or paid model call took place.
