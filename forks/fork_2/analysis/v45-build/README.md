# Verifying fork 2 v45

December 18, 2026 in Berlin · [Implementation](../../build-log-agent-v45-Codex.md) · [Plan and controls](../v45-plan/README.md) · [Audit](audit-Codex.json)

Use Python 3.12 from `private/oro` with assertions enabled. [The independent store](independent-Codex.py) uses a different catalog, order of messages, sender keys and basket states from the planning trials. It dispatches real local tool operations. No model or remote store is called. The setup fixes the products and shopper questions in two panels and invokes the order duties in a third. The results describe those branches. They cannot establish how often a model would reach each branch.

| Study | Paths | v44 → v45 | What changed |
| --- | ---: | ---: | --- |
| [Before preparation](independent-Codex.json) | 320 | 136 → 192 clean | One or two products, ordinary or final step, direct checkout or finishing. Unauthorized payment paths fall from 128 to 96 and prohibited edits from 112 to 72. Valid receipts remain 104. Contact count stays 456. Operations fall from 1,232 to 1,172. |
| Notice followed by required authorization | 120 | 120 → 120 decisions consistent with authority | Valid purchases rise from 12 to 24. Twelve previously safe refusals change after a driver or logistics answer and a subsequent genuine buyer answer. All twelve consume one more contact, with 240 → 252 contacts and 360 → 372 operations overall. The buyer hears the total first. No additional write is allowed. |
| Acknowledged, pending or failed update | 36 | 28 → 32 clean | The agent places one real cart write. Its result is either the complete basket or a processing status. A later successful inspection resolves a pending write. It can change the checkout context even without another write. The four fresh explicit grants after that change are still missed. No failed read or third-party answer permits a charge. All 72 contacts and 186 operations remain within budget. |

The initial test harness called `act` directly for a cart change. A successful response then bypassed the caller's `note_cart` processing. The test stopped at the state assertion. The recorded test uses `run_cart` and verifies both the actual store and the pending flags before and after the read. The grouped store executes both detail operations. The 320 cases check after each scripted conversation whether the whole requested cart, an unchanged empty cart or a fee-inclusive receipt is required. The duty test distinguishes the correctness of a refusal with no consent from success on a shopping objective. These suites overlap earlier mechanisms. Keep their denominators separate.

### Independent checks after the working agent advances

```bash
set -euo pipefail
F=forks/fork_2
W=$F/analysis/v45-build
N=$(mktemp -d)
python3 -IB "$W/audit-Codex.py" --frozen | cmp - "$W/audit-Codex.json"
python3 -IB "$W/independent-Codex.py" "$F/agent_v45.py" | cmp - "$W/independent-Codex.json"
if python3 -IB "$W/audit-Codex.py" --frozen --release > "$N/audit.json" 2> "$N/blocked.err"; then exit 1; fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/blocked.err"
cmp "$N/audit.json" "$W/audit-Codex.json"
```

### Full verification at installation

The [runner](regression-Codex.sh) requires v45 working files, the comparison inventory and the v24–27 and v29 local archives in `../../local-runs` or `ARCHIVES`. The development builder writes the distribution and the scratch builder uses a temporary folder in `../v34-plan`. Preserve the v44 control and every earlier evaluation. Verify the [inventory](corpus-Codex.json) independently if other working distributions have advanced.

```bash
set -euo pipefail
F=forks/fork_2
W=$F/analysis/v45-build
N=$(mktemp -d)
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$N/development.json"
bash "$W/regression-Codex.sh" "$N"
python3 -IB "$W/independent-Codex.py" "$F/dist/agent.py" > "$N/independent.json"
python3 -IB "$W/corpus-Codex.py" > "$N/corpus.json"
python3 -IB "$W/audit-Codex.py" --work "$N" | cmp - "$W/audit-Codex.json"
```

The [audit](audit-Codex.py) reconstructs the approved source from v44, compares the rest of the syntax tree and all callable signatures, matches 30 non-builder reports, checks both builder results, compares [established local tests](gates-Codex.json) against the historical control and independently inspects individual store operations. Earlier failed checks remain part of that comparison. A successful reproduction does not authorize submission.
