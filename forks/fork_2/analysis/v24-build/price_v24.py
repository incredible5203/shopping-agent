"""Re-run the unchanged v23 price cases with a new candidate SHA."""
from pathlib import Path
import runpy
import hashlib
import sys
probe = runpy.run_path('forks/fork_2/analysis/v23-build/price_branch.py')
entry = probe['main']
entry.__globals__['SHA'] = hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest()
raise SystemExit(entry())
