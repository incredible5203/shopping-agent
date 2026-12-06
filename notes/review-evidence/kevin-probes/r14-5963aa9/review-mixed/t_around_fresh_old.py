"""Same grid as t_around_fresh.py, on the reviewed v16 / v14 bytes (11fa34d) via the helper's target()."""
import sys, os
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests'); sys.path.insert(0, '/tmp/oro-private-test-deps')
import pytest
import test_mixed_specialization_common as T
from pathlib import Path
R = Path('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed/old')
T.target = lambda filename: R / ('x0_v16.py' if filename == 'agent.py' else 'x1_v14.py')
src = open('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed/t_around_fresh.py').read().split('import test_mixed_specialization_common as T\n', 1)[1]
exec(src)
