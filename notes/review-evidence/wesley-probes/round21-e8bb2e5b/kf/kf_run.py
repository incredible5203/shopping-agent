"""Run one round-20 value-naming probe (single/r20_s7, multi/r20_m5 or mixed/r20_x4) on the eight replies in this folder's
nominal_sets.py: Kevin's R15 F3 forms ("That one (mauve).", "Mauve it is.", "Mauve for me.") and five value-only
variants written for this check. This nominal_sets module is loaded first under the name the probes import, so the probe
script itself is unchanged. Usage: python3 kf_run.py ../multi/r20_m5_nominal_variants.py  (set MULTI_TARGET_DIR /
MIXED_TARGET_DIR / SINGLE_TARGET_DIR for the v18 comparison, as for the main probes)."""
import importlib.util, runpy, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
script = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(script.parent))
import corpora  # noqa: F401  (the round-20 corpora, as the probe would load them)
spec = importlib.util.spec_from_file_location('nominal_sets', HERE / 'nominal_sets.py')
module = importlib.util.module_from_spec(spec); sys.modules['nominal_sets'] = module; spec.loader.exec_module(module)
sys.argv = [str(script)]
runpy.run_path(str(script), run_name='__main__')
