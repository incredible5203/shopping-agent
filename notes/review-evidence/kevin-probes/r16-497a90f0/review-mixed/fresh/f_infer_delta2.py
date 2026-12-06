import sys, collections
A = '/work/_tensor/oro/private/oro/notes/review-evidence/anthony-probes/r15-62b7640/mixed'
sys.path.insert(0, A)
import x0h, hcat
if '--old' in sys.argv: x0h.AGENT = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/x0_v18.py'
w = x0h.run(x0h.World(products=hcat.catalogue('facts'), hidden={}, qlimit=None, query='I need a webcam at or below 3000 PHP, in stock.'))
ev = [r for r in w.telemetry if r.get('step') in (7, 8)]
for r in ev: print({k: (str(v)[:120]) for k, v in r.items() if k not in ('served_model','served_provider','prompt_tokens','completion_tokens','cached_tokens','reasoning_tokens','cost_usd','reported_cost_usd','timeout','elapsed_seconds')})
