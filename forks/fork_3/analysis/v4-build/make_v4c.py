"""fork_3 v4 + C: the test arm of the v4 plan, section C (forks/fork_3/update-plan-agent-v4-2026-12-15.md).

Reads v4's bytes (forks/fork_3/agent.py as make_v4.py left it, checked by SHA-256) and writes the arm to
forks/fork_3/analysis/v4-build/agent_v4c.py. forks/fork_3/agent.py is not changed.

- **C, a hinted property gets one partner at a budget of three or more.** In `KmAsk.scarce_partner` the one-partner
  rule's guard loses its first condition, `self.msg_limit > KM_SCARCE_MESSAGES`. Its other conditions stay: lists still
  on (`listing`), two or more messages left, one item. `KmAsk.ask_hinted` is its only caller, so tasks with no hint,
  tasks of several items, the last message and the late question are unchanged; budget two keeps `scarce_partners`.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v4-build/make_v4c.py
"""
import ast
import hashlib
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / 'forks/fork_3/agent.py'
OUT = ROOT / 'forks/fork_3/analysis/v4-build/agent_v4c.py'
V4_SHA = 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed'

spec = importlib.util.spec_from_file_location('make_v4', ROOT / 'forks/fork_3/analysis/v4-build/make_v4.py')
make_v4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_v4)

OLD = "        if self.msg_limit > KM_SCARCE_MESSAGES or not self.listing or self.msgs_free() < 2 or len(self.items) != 1:\n"
NEW = "        if not self.listing or self.msgs_free() < 2 or len(self.items) != 1:\n"


def main():
    raw = SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V4_SHA, 'forks/fork_3/agent.py is not v4'
    text = raw.decode('utf-8')
    before = make_v4.locate(text)
    text = make_v4.edit_unit(text, 'KmAsk.scarce_partner', OLD, NEW)
    after = make_v4.locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    assert changed == ['KmAsk.scarce_partner'] and set(after) == set(before), changed
    assert make_v4.module_level(text) == make_v4.module_level(raw.decode('utf-8'))
    OUT.write_text(text, encoding='utf-8')
    data = OUT.read_bytes()
    assert len(data) < 900000
    print(f'units changed: {", ".join(changed)}; units added 0; units removed 0; module level unchanged')
    print(f'written: {OUT.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
