"""Use the original panels unchanged with a generator for the second review."""
import runpy, sys
from pathlib import Path
here=Path(__file__).parent
trials=runpy.run_path(str(here/'trials-Codex.py'))
parent=runpy.run_path(str(here.parent/'v85-plan/compare-Codex.py'))
parent['T']['build']=trials['build']
for group in sys.argv[3].split(','):
    parent['work'](Path(sys.argv[1]),sys.argv[2],group)
