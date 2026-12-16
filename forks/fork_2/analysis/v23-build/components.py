"""Reconstitute the four v23 edits from two pinned files for offline isolation tests."""
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile


root = Path(__file__).resolve().parents[2]
probe = root / 'analysis/v22-plan/followup-probes-Codex.py'
base = (root / 'agent_v22.py').read_bytes()
final = Path(sys.argv[1]).read_bytes()
assert sha256(base).hexdigest() == 'd5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9'
assert sha256(final).hexdigest() == '3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9'
before, after = [data.splitlines(True) for data in (base, final)]
parts = 'write', 'consent', 'review', 'choice'


def scope(line):
    # All positions refer to the pinned v22 file. A shared insertion is split below.
    if line == 296 or 11583 <= line <= 11744 or line in (13788, 14105, 14108, 14594, 14597) or 14308 <= line <= 14326:
        return 'write'
    if 2146 <= line <= 8799 or line in (11011, 12856, 13766, 13922):
        return 'choice'
    if 12368 <= line <= 12731 or line in (13798, 13800, 14075):
        return 'review'
    assert line == 59 or 8816 <= line <= 11365 or line == 14224, line
    return 'consent'


edits = []
for tag, i, j, a, b in SequenceMatcher(a=before, b=after).get_opcodes():
    if tag == 'equal':
        continue
    if i + 1 == 14614:
        index = after.index(b"            if self.cart_matches(picks) and self.checkout_blocked == 'the current cart check found a problem':\n", a, b)
        edits.extend([(i, j, after[a:index], 'choice'), (i, j, after[index:b], 'review')])
    else:
        edits.append((i, j, after[a:b], scope(i + 1)))


def assemble(active):
    lines = before.copy()
    for i, j, body, name in reversed(edits):
        if name in active:
            lines[i:j] = body
    return b''.join(lines)


def run(active):
    data = assemble(active)
    assert len(data) < 900000
    with tempfile.TemporaryDirectory() as work:
        source = Path(work) / 'candidate.py'
        source.write_bytes(data)
        raw = subprocess.check_output([sys.executable, '-IB', probe, source, '--v23-judge'])
    rows = [json.loads(line) for line in raw.splitlines()]
    assert rows[0]['source_sha256'] == sha256(data).hexdigest()
    results = [r for r in rows[1:-1] if r['group'] != 'judge']
    assert len(results) == 57
    return dict(parts=active, bytes=len(data), sha256=rows[0]['source_sha256'],
                passed=sum(r['actual'] == r['expected'] for r in results), cases=results)


assert assemble(()) == base and assemble(parts) == final
variants = [(), *((p,) for p in parts), parts[:2], *(tuple(p for p in parts if p != x) for x in reversed(parts)), parts]
with ThreadPoolExecutor(3) as pool:
    entries = list(pool.map(run, variants))
controls = [k for k, r in enumerate(entries[0]['cases']) if r['actual'] == r['expected']]
assert len(controls) == 26 and entries[-1]['passed'] == 57
baseline = entries[0]['cases']
for entry in entries:
    rows = entry.pop('cases')
    assert all(rows[k]['actual'] == rows[k]['expected'] for k in controls)
    entry['changes_from_v22'] = [r for r, old in zip(rows, baseline, strict=True) if r != old]
    if not entry['parts']:
        entry['baseline'] = rows
print(json.dumps(entries, indent=1))
