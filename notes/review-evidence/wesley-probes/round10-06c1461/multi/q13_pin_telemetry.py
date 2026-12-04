"""Q13: unapproved model pin / provider: zero actions, zero inference, and a configuration telemetry event (M1-9)."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *
for agent in AGENTS:
    for env in ({'ORO_MINER_MODEL_PIN': 'anthropic/claude-opus-4'}, {'INFERENCE_PROVIDER': 'chutes'}):
        w = World([product('a', 'Widget A', 30)], 'Buy one widget within 100 credits.')
        r = run(agent, w, contract(items=[item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'}), env=env, fake_clock=True)
        line(f'Q13 {env}', r, f'events={[e.get("event") + ":" + str(e.get("outcome") or e.get("error_class") or "") for e in r.events]}')
