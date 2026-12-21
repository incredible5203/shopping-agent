"""Run the common builder on the installed source using the same read-only peer features."""
from pathlib import Path
from functools import lru_cache
import runpy,gc,sys
m=runpy.run_path('forks/fork_2/analysis/v59-build/builder-Codex.py')
m['check'].__globals__['decode']=lru_cache(2)(m['decode'].__wrapped__)
gc.disable()
m['check'](Path(sys.argv[1])/'broad/retained-psthda/features',Path('forks/fork_2/agent.py'),True)
