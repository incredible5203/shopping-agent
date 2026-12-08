"""Focused, offline R16 assessment of immutable MIXED delivery/control bytes.

Run once per mode into a new output file. Historical helpers were audited for
filesystem writes and proxy use. No real ProxyClient may be constructed.
Candidate controls are read from canonical Git objects into an isolated /tmp
directory. This script never changes old probes, fixtures or their outputs.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import types

sys.dont_write_bytecode = True
ROOT = Path(os.environ['ORO_PAIRED_ROOT'])
os.environ['ORO_PRIVATE_ROOT'] = str(ROOT)
for key in ('INFERENCE_PROVIDER', 'ORO_MINER_MODEL_PIN', 'SANDBOX_MODEL'):
    os.environ.pop(key, None)
for name in ('src', 'src.agent'):
    sys.modules.setdefault(name, types.ModuleType(name))
transport = types.ModuleType('src.agent.proxy_client')
class ForbiddenProxy:
    def __init__(self, **kwargs):
        raise AssertionError('Network and paid inference are forbidden')
transport.ProxyClient = ForbiddenProxy
sys.modules['src.agent.proxy_client'] = transport

def git_bytes(commit, path):
    return subprocess.run(['git', 'show', commit + ':' + path], cwd=ROOT,
                          check=True, capture_output=True).stdout

def main():
    mode = sys.argv[1]
    with tempfile.TemporaryDirectory(prefix='oro-r16-mixed-') as scratch:
        scratch = Path(scratch)
        targets = {}
        for label, commit in (('current', '497a90f0'), ('control', '62b7640'), ('submitted', '4520891')):
            folder = scratch / label
            folder.mkdir()
            targets[label] = folder
            for name in ('agent.py', 'agent_v1.py'):
                path = 'miners/03_mixed_adaptive/' + name
                value = (ROOT / path).read_bytes() if label == 'current' else git_bytes(commit, path)  # paired: the current slot is this tree's candidate
                (folder / name).write_bytes(value)
                print(json.dumps({'record': 'provenance', 'label': label, 'git': ('paired-tree' if label == 'current' else commit),
                                  'path': path, 'bytes': len(value), 'sha256': hashlib.sha256(value).hexdigest()}), flush=True)
        if mode == 'f3':
            here = ROOT / 'notes/review-evidence/wesley-probes/round20-497a90f0'
            sys.path[:0] = [str(here / 'mixed'), str(here)]
            import r20_x3_recovery as recovery
            values = ['That one (mauve).', 'Mauve it is.', 'Mauve for me.', 'Teal it is, then.',
                      'Brass for me, please.', 'That one (charcoal).', 'Oval works — order it.', 'Sage, and go ahead.']
            for label in ('current', 'control'):
                for name, filename in (('X0', 'agent.py'), ('X1', 'agent_v1.py')):
                    for response in ('yes', 'keep'):
                        recovery.follow = (lambda message, run, clause, answers: ('Yes.', [('Yes', 'accept')])) if response == 'yes' else (lambda message, run, clause, answers: ('Yes.', [('Yes', 'accept')]) if message.startswith('May I buy') else ('No.', [('No', 'reject')]))
                        for value in values:
                            result = recovery.cart(targets[label] / filename, name, value, [(value, 'accept')], 'adversarial', '')
                            result.update({'record': 'f3', 'label': label, 'candidate': name, 'response': response, 'text': value})
                            print(json.dumps(result), flush=True)
        elif mode == 'nopref':
            sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/mixed'))
            import probe as adapter
            values = ["Pick whichever you like, I won't be fussed.",
                      "No opinion from me on that one, shame; I'm happy with whatever turns up.",
                      "Ja, anything works on that front; I'm not casting a lead.",
                      "I'm open on that, so pick from whatever's on the shelf.",
                      'Nothing in particular comes to mind, so surprise me.',
                      "I'll leave that open, because honestly any option suits me.",
                      "Any of them will do for me, since I'm just here to tick the box.", 'No preference.']
            for label in ('current', 'submitted'):
                for name, filename in (('X0', 'agent.py'), ('X1', 'agent_v1.py')):
                    if label == 'submitted' and name != 'X0':
                        continue
                    for typed in (True, False):
                        for value in values:
                            result = adapter.hidden(targets[label] / filename, name, value, typed=typed, no_pref=True)
                            result.pop('calls', None)
                            result.update({'record': 'nopref', 'label': label, 'candidate': name, 'typed': typed, 'text': value})
                            print(json.dumps(result), flush=True)
        elif mode.startswith('conflict-'):
            name, label = mode[len('conflict-'):].split('-')
            sys.path.insert(0, str(ROOT / 'notes/review-evidence/kevin-probes/r15-62b7640/review-mixed'))
            if name == 'x0':
                import common0, hx0
                hx0.VERSIONS[label] = str(targets[label] / 'agent.py')
            else:
                import common1, hx1
                hx1.VERSIONS[label] = targets[label] / 'agent_v1.py'
            script = ROOT / 'notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/f_conflict_read.py'
            sys.argv = [str(script), name + ':' + label]
            runpy.run_path(str(script), run_name='__main__')
        else:
            raise SystemExit('Unknown mode')

if __name__ == '__main__':
    main()
