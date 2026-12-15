"""fork_3 v6 + C: the test arm of O1 (JC3) in the v6 plan (forks/fork_3/update-plan-agent-v6-2026-12-15.md, section 2).

Reads the v6 candidate (forks/fork_3/agent.py, its SHA-256 given on the command line) and writes the arm to
forks/fork_3/analysis/v6-build/agent_v6c.py; forks/fork_3/agent.py is not changed. The change is v5c's: in
`KmAsk.scarce_partner` the one-partner rule's guard loses its first condition, `self.msg_limit > KM_SCARCE_MESSAGES`.

Usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/make_v6c.py V6_SHA256
"""
import ast
import hashlib
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / 'forks/fork_3/agent.py'
OUT = ROOT / 'forks/fork_3/analysis/v6-build/agent_v6c.py'
spec = importlib.util.spec_from_file_location('make_v6', ROOT / 'forks/fork_3/analysis/v6-build/make_v6.py')
make = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make)
OLD = "        if self.msg_limit > KM_SCARCE_MESSAGES or not self.listing or self.msgs_free() < 2 or len(self.items) != 1:\n"
NEW = "        if not self.listing or self.msgs_free() < 2 or len(self.items) != 1:\n"


def main():
    raw = SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == sys.argv[1], 'forks/fork_3/agent.py is not the named v6 candidate'
    text = raw.decode('utf-8')
    before = make.locate(text)
    text = make.edit_unit(text, 'KmAsk.scarce_partner', OLD, NEW)
    after = make.locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    assert changed == ['KmAsk.scarce_partner'] and set(after) == set(before), changed
    OUT.write_text(text, encoding='utf-8')
    data = OUT.read_bytes()
    assert len(data) < 900000
    print(f'units changed: {", ".join(changed)}')
    print(f'written: {OUT.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
