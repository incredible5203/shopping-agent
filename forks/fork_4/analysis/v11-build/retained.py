"""Run the retained comparisons on the real v11 files with separate output directories."""
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, HERE, plan, v
sys.path.insert(0, str(HERE.parent/'v9-plan'))
import preserve9


def run(label, op, paid):
    # Reuse the two-file runner and its assertions with the v11 identities and control.
    runner = runpy.run_path(str(HERE.parent/'v9-build/controls.py'))['run']
    lab = v.LAB.parent/'v11-build'
    with patch.object(preserve9, 'v', v), patch.dict(runner.__globals__, builder=builder,
            FILES=FILES, LAB=lab, CONTROL=CONTROL, v=v, plan=plan):
        runner(label, op, paid)


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2], Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)
