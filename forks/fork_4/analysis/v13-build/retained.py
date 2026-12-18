"""Run the retained gates against each physical v13 file and the immutable control."""
from functools import partial
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, plan, v
sys.path.insert(0,str(HERE.parent/"v9-plan"))
import preserve9

LAB = v.LAB.parent/'v13-build'


def physical(path, selected, file):
    # The historic matrix makes temporary peers. Always load its selected row
    # directly from the requested build file, after comparing it byte for byte.
    if file.stem == selected:
        assert path.read_bytes() == file.read_bytes()
        file = path
    return evaluate(file)


def run(label, op, paid):
    runner = runpy.run_path(str(HERE.parent/'v9-build/controls.py'))['run']
    with patch.object(preserve9,'v',v), patch.dict(runner.__globals__,builder=builder,
            FILES=FILES, LAB=LAB, CONTROL=CONTROL, v=v, plan=plan):
        if op == 'matrix':
            # Only the matrix needs v12-plan.controls. Earlier suites load their own controls module.
            global evaluate
            sys.path.insert(0,str(HERE.parent/'v12-plan'))
            import matrix12
            evaluate = matrix12.evaluate
            selected = preserve9.b.p.r.ARM
            with patch.object(matrix12,'evaluate',partial(physical,FILES[label],selected)), \
                 patch.object(runpy,'run_path',matrix12.load):
                return runner(label,op,paid)
        return runner(label,op,paid)


if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)
