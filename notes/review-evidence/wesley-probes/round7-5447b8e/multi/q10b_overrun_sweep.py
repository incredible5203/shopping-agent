"""Q10b: sweep per-call model latency (38-45 s) on Q10.a's 8-candidate task; report the latest simulated inference end
relative to the agent's first clock read (ORO default per-problem sandbox limit: 300 s)."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *
import q10_time_billing as Q
for agent in AGENTS:
    worst = (0, None)
    for tenth in range(380, 451, 3):
        secs = tenth / 10
        w = Q.world(8)
        r = run(agent, w, contract(items=[item('1', 'widget')], budget=Q.BUD, duties=[Q.APPR]), fake_clock=True, tick=0.001, infer_seconds=secs)
        calls = r.proxy.clock.get('calls', [])
        last = max((e for _, e, _ in calls), default=1000.0) - 1000.0
        if last > worst[0]: worst = (last, secs)
        if last > 300: print(f'{tag(agent)} Q10b latency={secs}s last_inference_end={last:.1f}s OVER 300 (call started at {max(s for s,_,_ in calls)-1000:.1f}s, timeout={calls[-1][2]})', flush=True)
    print(f'{tag(agent)} Q10b worst last_inference_end={worst[0]:.1f}s at latency={worst[1]}s', flush=True)
