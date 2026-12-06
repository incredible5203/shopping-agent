"""Why does X0 v19 make one more inference call than v18 on Anthony's p02/p03 worlds? Print per-call purpose/model."""
import sys
A = '/work/_tensor/oro/private/oro/notes/review-evidence/anthony-probes/r15-62b7640/mixed'
sys.path.insert(0, A)
import x0h, hcat
if '--old' in sys.argv: x0h.AGENT = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/fresh/old/x0_v18.py'
w = x0h.run(x0h.World(products=hcat.catalogue('facts'), hidden={}, qlimit=None, query='I need a webcam at or below 3000 PHP, in stock.'))
rows = [(r.get('step'), r.get('purpose'), r.get('model_role'), r.get('outcome'), r.get('payload_bytes')) for r in w.telemetry if r['event'] == 'inference']
print(x0h.AGENT[-40:], w.verdict(), 'steps', len(w.calls), 'infer', len(rows))
for r in rows: print('  ', r)
print([ (r.get('event'), r.get('reason') or r.get('error_class')) for r in w.telemetry if r['event'] in ('plan_repair','guard','withheld')][:10])
