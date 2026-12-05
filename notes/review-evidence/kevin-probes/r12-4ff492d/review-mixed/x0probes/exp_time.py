"""Virtual-clock latency sweep on the team's own live TF6 fixture (complete-flag world).
Each inference call advances a fake monotonic clock by L seconds (env calls 0.05 s);
reports whether the episode still finishes before the agent's 270 s internal deadline,
and the virtual time of the final env call (hard limit 300 s)."""
import sys, json, types
import common, exp_tf6

def sweep(mode, L):
    clock = {'t': 0.0}
    fake = types.SimpleNamespace(monotonic=lambda: clock['t'], sleep=lambda s: clock.__setitem__('t', clock['t'] + max(0, s)), time=lambda: clock['t'])
    orig_load = common.load
    def load(name):
        m = orig_load(name)
        m.time = fake
        return m
    exp_tf6.common.load = load
    # wrap the world's respond / inference via ProxyClient replacement inside exp_tf6.run
    orig_chat = common.chat
    def chat(*a, **k):
        clock['t'] += L
        return orig_chat(*a, **k)
    exp_tf6.common.chat = chat
    import r3_tf6_world
    R = r3_tf6_world.RecordedTF6World.respond
    last = {'t': None}
    def respond(self, env):
        clock['t'] += 0.05; last['t'] = clock['t']
        return R(self, env)
    r3_tf6_world.RecordedTF6World.respond = respond
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        w = exp_tf6.run(mode)
    r3_tf6_world.RecordedTF6World.respond = R
    exp_tf6.common.chat = orig_chat; exp_tf6.common.load = orig_load
    print('mode=%-8s latency/call=%4.1fs -> %-10s env_steps=%2d last_env_call_at=%.1fs' % (mode, L, w.outcome, len(w.calls), last['t'] or -1))

for mode in ('normal', 'stockout'):
    for L in (5, 10, 15, 20, 25):
        sweep(mode, L)
