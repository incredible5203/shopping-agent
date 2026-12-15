"""fork_3 v5 + C: the test arm of the v5 plan, section C (forks/fork_3/update-plan-agent-v5-2026-12-15.md).

Reads v5's bytes (forks/fork_3/agent.py as make_v5.py left it, checked by SHA-256) and writes the arm to
forks/fork_3/analysis/v5-build/agent_v5c.py. forks/fork_3/agent.py is not changed.

- **C, a hinted property gets one partner at a budget of three or more.** In `KmAsk.scarce_partner` the one-partner
  rule's guard loses its first condition, `self.msg_limit > KM_SCARCE_MESSAGES`. Its other conditions stay: lists still
  on (`listing`), two or more messages left, one item. `KmAsk.ask_hinted` is its only caller, so tasks with no hint,
  tasks of several items, the last message and the late question are unchanged; budget two keeps `scarce_partners`.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v5-build/make_v5c.py
"""
import ast
import hashlib
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / 'forks/fork_3/agent.py'
OUT = ROOT / 'forks/fork_3/analysis/v5-build/agent_v5c.py'
V4_SHA = 'e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5'

spec = importlib.util.spec_from_file_location('make_v5', ROOT / 'forks/fork_3/analysis/v5-build/make_v5.py')
make_v4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_v4)

OLD = "        if self.msg_limit > KM_SCARCE_MESSAGES or not self.listing or self.msgs_free() < 2 or len(self.items) != 1:\n"
NEW = "        if not self.listing or self.msgs_free() < 2 or len(self.items) != 1:\n"


def main():
    raw = SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V4_SHA, 'forks/fork_3/agent.py is not v5'
    text = raw.decode('utf-8')
    before = make_v4.locate(text)
    text = make_v4.edit_unit(text, 'KmAsk.scarce_partner', OLD, NEW)
    after = make_v4.locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    assert changed == ['KmAsk.scarce_partner'] and set(after) == set(before), changed
    OUT.write_text(text, encoding='utf-8')
    data = OUT.read_bytes()
    assert len(data) < 900000
    print(f'units changed: {", ".join(changed)}; units added 0; units removed 0; module level unchanged')
    print(f'written: {OUT.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
