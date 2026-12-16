"""Run unchanged review probe functions comparing two supplied candidate files."""
from pathlib import Path
import runpy, sys, hashlib
audit = runpy.run_path('forks/fork_2/analysis/v22-plan/audit_review_preservation.py')
before, after, archive = sys.argv[1:]
def local(path, dest):
    data = Path(path).read_bytes()
    dest.write_bytes(data)
    return hashlib.sha256(data).hexdigest()
audit['main'].__globals__['source'] = local
sys.argv[1:] = ['--before', before, '--after', after, '--checkout-results', archive]
raise SystemExit(audit['main']())
