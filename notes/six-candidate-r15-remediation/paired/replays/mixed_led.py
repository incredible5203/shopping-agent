"""Adapted from the wesley-led-controls stdin command in notes/six-candidate-r15-assessment/mixed/commands.json.

Difference: the root is the materialized paired tree instead of the absolute
private path; each reply case is marked for the tracer.
"""
import json, os, sys
from pathlib import Path
import paired_tracer as tracer
r = Path(os.environ['ORO_PAIRED_ROOT']); sys.path.insert(0, str(r / 'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P
for candidate, target in P.TARGETS['artifact'].items():
    for reply in ["I'd go for an LED bulb.", 'Please make it LED.', 'LED, definitely LED.', 'The bulb has to be an LED one.']:
        print(json.dumps({'candidate': candidate, 'kind': 'property', 'reply': reply, 'result': P.hidden(target, candidate, reply, typed=True)}, ensure_ascii=False, default=str), flush=True)
        tracer.mark(candidate + '|property|' + reply)
    print(json.dumps({'candidate': candidate, 'kind': 'no_preference', 'reply': "I've no preference on the type.", 'result': P.hidden(target, candidate, "I've no preference on the type.", typed=True, no_pref=True)}, ensure_ascii=False, default=str), flush=True)
    tracer.mark(candidate + '|no_preference')
