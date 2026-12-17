"""Interleave frozen v10 and both v11 files on the planning workload after warm-up."""
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, plan, v


def run():
    reference = v.c.read(v.HERE/'out/timing.json')
    measure = runpy.run_path(str(v.HERE/'timing.py'))['run']
    panel = measure.__globals__['p']
    results = {}
    for label,path in FILES.items():
        builder.actual(path)
        loaded = []
        load = panel.d.f.load
        def track(filename):
            agent = load(filename)
            assert Path(agent.__file__).samefile(filename)
            loaded.append(filename)
            return agent
        with patch.object(v, 'write', {plan.ARM:path}.__getitem__), patch.object(panel.d.f, 'load', track):
            row = measure()
        assert loaded==[CONTROL,path]
        for key in ('baseline','sha256','digests','cases'):
            assert row[key]==reference[key]
        results[label] = row
    return results


if __name__ == '__main__':
    print(json.dumps(run(), sort_keys=True, indent=2))
