"""B2: what stops X0 after the first REAL plan is accepted (L2/L3 normalised recorded call), and which later model
statements would release it. Continuations differ only in which request-interpretation keys the honest scripted
planner may add on later calls (DIAGNOSTIC; none of these is a benign normalisation of the recorded output).
The tracer only OBSERVES: it records the return value of the engine's item_assessments for the product the matched
control bought, and every cart/terminal gate refusal text."""
import json, sys, threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common18 as C
import b1_x0_chain as B

TARGET = {'t-0040fbe66b': 'p-1f868d805b47', 't-20fcb00ff0': 'p-671bf57b28df', 't-fc0b16b797': 'p-52125033e305'}
LEVEL = {'t-0040fbe66b': 'L2', 't-20fcb00ff0': 'L3', 't-fc0b16b797': 'L2'}
ALLOWS = {'A sticky (real interpretation only)': (),
          'B +item_intents': ('item_intents',),
          'C +item_intents +requirements_complete': ('item_intents', 'requirements_complete'),
          'D +item_intents +requirements_complete +procedures': ('item_intents', 'requirements_complete', 'procedures')}


class Gate(B.GatedFallback):
    def __init__(self, world, allow):
        self.ok = False
        self.inner = C.x0_fallback(world, sticky=lambda: True, allow=allow)


def run(task, level, allow, rows=None):
    rows = C.recorded('X0', task) if rows is None else rows
    tr = B.make_transform(B.LEVELS[level])
    seen = {'assess': None, 'gates': []}
    target = TARGET[task]
    import sys as _s
    orig = C.run

    # observe item_assessments returns via a profile hook (read-only)
    def prof(frame, event, arg):
        if event == 'return' and frame.f_code.co_name == 'item_assessments' and isinstance(arg, dict):
            for key, val in arg.items():
                if isinstance(key, tuple) and key and key[0] == target:
                    seen['assess'] = (getattr(val, 'status', None), getattr(val, 'failures', None), getattr(val, 'unknown', None))
        if event == 'return' and isinstance(arg, tuple) and len(arg) == 2 and arg[0] is False and isinstance(arg[1], str) and frame.f_code.co_name in ('guard', 'check_action', 'allowed', 'terminal_guard', 'action_guard', 'validate_action'):
            seen['gates'].append(arg[1])
    _s.setprofile(prof)
    threading.setprofile(prof)
    try:
        res = orig(C.X0, task, lambda w: C.Hybrid(w, rows, transform=tr, fallback=Gate(w, allow)), trace=True)
    finally:
        _s.setprofile(None)
        threading.setprofile(None)
    return res, seen



if __name__ == '__main__':
    for task in C.GOALS:
        for label, allow in ALLOWS.items():
            res, seen = run(task, LEVEL[task], allow)
            ws = C.world_summary(res.world)
            ep = C.episode_outcome(res.events) or {}
            fb = []
            for e in res.proxy.log:
                if e['shape'] == 'json':
                    fb = B.snap_of(e['payload']).get('guard_feedback') or fb
            gate_msgs = sorted({m.split(': ', 1)[-1][:140] for idx, fn, ln, m in res.exc if 'cannot' in m or 'unresolved' in m})
            print('=' * 8, C.GNAME[task], LEVEL[task], label)
            print('   calls=%d (recorded=%d) world=%d %s' % (len(res.proxy.log), sum(e['src'].startswith('recorded') for e in res.proxy.log), ws['world_calls'], ws['calls'][-4:]))
            print('   messages:', [m[:90] for m in map(str, ws['messages'])])
            print('   orders:', [(o['lines'][0]['id'], o.get('charged')) for o in ws['orders']], 'declines:', [str(d)[:80] for d in ws['declines']], '| verdict:', res.verdict.category, '| outcome:', ep.get('outcome'), 'step', ep.get('step'))
            print('   target %s assessment (last): %s' % (TARGET[task], seen['assess']))
            print('   engine refusals:', gate_msgs[:6])
            print('   last guard_feedback:', [f[:150] for f in fb[-3:]])

    # glasses: recorded 8 calls (past the test cap) then scripted, with continuation C
    for label in ('A sticky (real interpretation only)', 'C +item_intents +requirements_complete'):
        res, seen = run('t-fc0b16b797', 'L0', ALLOWS[label])
        ws = C.world_summary(res.world)
        ep = C.episode_outcome(res.events) or {}
        print('=' * 8, 'glasses L0 (recorded 1-8, then scripted past the cap)', label)
        print('   calls=%d (recorded=%d) world=%d' % (len(res.proxy.log), sum(e['src'].startswith('recorded') for e in res.proxy.log), ws['world_calls']), ws['calls'])
        print('   messages:', [m[:90] for m in map(str, ws['messages'])])
        print('   orders:', [(o['lines'][0]['id'], o.get('charged')) for o in ws['orders']], '| verdict:', res.verdict.category, '| outcome:', ep.get('outcome'), 'step', ep.get('step'))
        print('   target assessment:', seen['assess'])
        print('   engine refusals:', sorted({m.split(': ', 1)[-1][:140] for idx, fn, ln, m in res.exc if 'cannot' in m or 'unresolved' in m})[:6])
