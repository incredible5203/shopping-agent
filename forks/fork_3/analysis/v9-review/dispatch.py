"""Cross-check the independent contracts against isolated terminal ablations."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PROBE = HERE / 'terminals/probe.py'
LEGACY = HERE.parent / 'v9-build/operation_tests.py'
SHA = lambda data: hashlib.sha256(data).hexdigest()


def run():
    assert SHA(PROBE.read_bytes()) == '84c8faba48b2351daf9a27b4b0ffcb03089159ce69b2a6a4ddde92e60b1b1f51'
    assert SHA(LEGACY.read_bytes()) == 'df524ad4c356073077d7cdba3916164b87673d68abb3272b1e02833fe3369895'
    builder = runpy.run_path(str(HERE / 'v9_attribution.py'))
    controls = builder['build'](LEGACY.parent, HERE.parents[1] / 'agent.py')
    pins = json.loads((HERE / 'out/v9_attribution.json').read_text())['sources']
    for key, (src, _, _) in controls.items():
        assert SHA(src.encode()) == pins[key]['sha256']
    scripts = {k: controls[k][0] for k in ('checkout', 'checkout_lexical')}
    original = scripts['checkout']
    for label, old, new in [
        ('without_opposite_block', """for args in (fixed, self.brief.get('buy_args' if role == 'refuse' else 'refuse_args')):""",
         'for args in (fixed,):'),
        ('without_nested_boolean_cues', "if not free and cue in actions and text in",
         "if not prefix and not free and cue in actions and text in"),
    ]:
        scripts[label] = builder['replace_once'](original, old, new)

    baseline = json.loads((HERE / 'terminals/results.json').read_text())
    out = {}
    with tempfile.TemporaryDirectory() as work:
        for key, src in scripts.items():
            path = Path(work) / key / 'agent.py'
            path.parent.mkdir()
            path.write_text(src)
            sha = SHA(path.read_bytes())
            legacy = json.loads(subprocess.check_output([sys.executable, '-I', '-B', str(LEGACY), str(path)]))
            assert legacy['sha256'] == sha and len(legacy['tests']) == 16
            reader = runpy.run_path(str(PROBE))
            reader['PINS'][key] = sha
            reader['load'].__globals__['STAGES'] = Path(work)
            module = reader['load'](key)
            cases = dict(reader['fixtures']())
            results = {k: reader['probe'](module, v) for k, v in cases.items()}
            if key == 'checkout':
                assert results == baseline['results'][key]
            out[key] = dict(sha256=sha, legacy_matched=sum(t['passed'] for t in legacy['tests']),
                            decisions={k: {r: v for r, v in row.items() if r in
                                          ('classify', 'act_order', 'main_idle', 'main_decline', 'main_order')}
                                       for k, row in results.items()})
    return out


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    print(json.dumps(run(), sort_keys=True, indent=2))
