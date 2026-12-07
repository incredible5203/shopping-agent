# Rejected hot1 upload of an empty file, December 7, 2026

## Intent

The operator submitted the R17 primary SINGLE build for a qualifying check before
Anthony's post-build delivery gates and the three reviews. This was an
operator-directed exception, like the v19 deadline submission, and it does not
change the review workflow. The intended file was
`miners/01_single_precision/agent.py` at build commit
`86830260` (implementation `single_precision.verification_fsm.v22`, 492157
bytes, SHA-256 `bc5cd1dec0b57220c0a8cd61310bd27f388fc93939f07db34106b2280e5c3682`,
identical to source commit `1f6c733f`).

## What was uploaded

The staging file `/tmp/oro-s0-v22/agent.py` was **0 bytes** when submitted. It
was created at 16:26 CET, but the extraction from Git did not write the
artifact into it. The recommended procedure printed the hash and size without
stopping on a mismatch, and `py_compile` accepts an empty file, so the empty
file reached `oro submit`.

CLI output supplied by the operator (wallet `ridge`, hotkey `hot1`, public
address `5DyK2Je5or1kAKiVbhGeZEHGy2mQqNEhtChZiGPADz2niyPS`):

```text
Agent:   free
File:    /tmp/oro-s0-v22/agent.py (0 bytes)
Backend: https://api.oroagents.com
Inference: connected=openrouter, default=openrouter
Error: Code failed static analysis checks
  : Code rejected by anti-cheating policy. See https://docs.oroagents.com/docs/miners/code-requirements (anti-cheating)
```

The R17 S0 bytes were therefore **not evaluated**. This rejection says nothing
about the R17 artifact.

## Server state afterwards

The following authenticated read-only `GET /v1/miner/agents` responses were
taken through the installed SDK. No version was created; agent `free` still
has latest version 1, `06b15a8d-a3e6-7b9b-8000-30a38726712f`, with final
score 0.0.

| Hotkey | Observed UTC | `can_submit` | `next_allowed_at` |
|---|---|---|---|
| hot1 | 2026-12-07T15:29:36 | false | 2026-12-08T09:28:13Z |
| hot2 | 2026-12-07T15:29:59 | true | none |
| hot3 | 2026-12-07T15:29:59 | true | none |

The rejected upload consumed hot1's 18-hour cooldown. When these responses were
observed, the public current race was suite 160, race 47, `QUALIFYING_OPEN`,
with qualifying closing at 2026-12-07T19:00:00 and threshold 0.55.

## Procedure correction

Every staging step must stop on any mismatch before `oro submit` runs:

```bash
set -euo pipefail
cd /work/_tensor/oro/private/oro
mkdir -p "$STAGE"
git show "$COMMIT:$ARTIFACT" > "$STAGE/agent.py"
echo "$SHA256  $STAGE/agent.py" | sha256sum -c -
test "$(wc -c < "$STAGE/agent.py")" -eq "$BYTES"
grep -q "^IMPLEMENTATION_ID = .$IDENTITY.$" "$STAGE/agent.py"
```

No API key, management key or wallet secret is recorded here.
