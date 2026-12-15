"""The v6 freeze checklist (registered-checks.md): refuses the freeze unless every required check's output exists,
was made on the candidate, and holds its pass text. Rows whose pass text is "read in the build log" need a line
`[read] <output>` in build-log-agent-v6.md, written when the output was read against its bars.

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/freeze_check.py CANDIDATE_SHA256
"""
import re
import sys
from pathlib import Path

B = Path('forks/fork_3/analysis/v6-build')
sha = sys.argv[1]
log = Path('forks/fork_3/build-log-agent-v6.md').read_text() if Path('forks/fork_3/build-log-agent-v6.md').exists() else ''
offline = (B / 'out/offline_candidate.txt').read_text() if (B / 'out/offline_candidate.txt').exists() else ''
bad = []
for line in (B / 'registered-checks.md').read_text().splitlines():
    cells = [c.strip() for c in line.strip('|').split('|')]
    if len(cells) != 4 or cells[0] in ('Check', '---') or set(cells[0]) <= {'-'}:
        continue
    check, outputs, text, state = cells
    if state not in ('required', 'required (O1 approved)'):
        continue
    for out in re.findall(r'[\w./-]+\.(?:out|txt|jsonl)', outputs):
        path = B / 'out' / (out if '/' in out or out.startswith(('probes', 'probes4')) else out)
        if not path.exists() and (B / 'out/probes' / out).exists():
            path = B / 'out/probes' / out
        if not path.exists():
            bad.append(f'{check}: {out} missing')
            continue
        body = path.read_text(errors='replace')
        if text.startswith('read in the build log'):
            if f'[read] {out}' not in log:
                bad.append(f'{check}: {out} not marked read in the build log')
            continue
        for want in re.findall(r'`([^`]+)`', text):
            if want not in body:
                bad.append(f'{check}: {out} lacks {want!r}')
if sha not in offline:
    bad.append(f'offline outputs were made on {offline.strip() or "nothing"}, not on {sha}')
print('\n'.join(bad) if bad else 'every required check is present, on the candidate, and passes')
sys.exit(1 if bad else 0)
