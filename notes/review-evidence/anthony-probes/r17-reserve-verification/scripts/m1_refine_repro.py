"""Item 2 (M1): refine() dispatches a search with 5 < maximum-step <= finishing_steps().

Usage: m1_refine_repro.py SNAPSHOT_DIR LABEL [refine=normal|off] MAX_STEPS...

World (h7 review harness, scripted inference, read-only engine load from SNAPSHOT_DIR):
two-item direct basket (widget + gizmo) with a shopper approval duty and a lines-buy tool.
The compiled search phrase for the gizmo ('thingamajig') matches nothing, so after the
widget is read, acquire() has nothing to do and run() calls refine(), whose sourced
phrase 'gizmo' finds the gizmo. finishing_steps() = 1 + 1 approval + 2*2 = 6.

refine=off is a counterfactual: BasketFrontierAgent.refine is replaced by a function that
returns False, i.e. what a finishing-reserve check would do at that point.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
import h7 as h  # noqa: E402

QUERY = 'Buy one widget and one gizmo within 100 credits. Ask for my approval before buying.'


def compiled():
    return h.contract(items=[h.item('1', 'widget'), h.item('2', 'gizmo')],
                      budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'},
                      duties=[h.approval_duty('Ask for my approval before buying')],
                      searches=[('1', 'widget'), ('2', 'thingamajig')], lines_buy=True)


def world(max_steps):
    return h.World([h.product('w1', 'Widget A', 30), h.product('g1', 'Gizmo A', 40, category='gizmos')], QUERY,
                   tools=h.plain_tools(lines_buy=True), max_steps=max_steps)


def run(path, max_steps, refine='normal'):
    module = h.load(path)
    agent_class = module.BasketFrontierAgent
    trace = []
    original_refine = agent_class.refine
    original_call = agent_class.call

    def refine_wrapper(self):
        remaining = self.maximum - self.step
        finish = self.finishing_steps()
        before = self.step
        result = False if refine == 'off' else original_refine(self)
        trace.append({'event': 'refine', 'step_before': before, 'remaining': remaining, 'finishing_steps': finish,
                      'dispatched': self.step > before, 'returned': bool(result)})
        return result

    def call_wrapper(self, action, concrete, *args, **kwargs):
        before = self.step
        finish = self.finishing_steps() if getattr(self, 'state', None) is not None else None
        result = original_call(self, action, concrete, *args, **kwargs)
        trace.append({'event': 'call', 'step': self.step, 'remaining_before': self.maximum - before, 'finishing_steps': finish,
                      'role': action.get('role'), 'tool': action.get('tool')})
        return result
    agent_class.refine = refine_wrapper
    agent_class.call = call_wrapper
    # h.run loads its own module instance; run the same patched module through its machinery.
    loaded = {'module': module}
    original_load = h.load
    h.load = lambda agent: loaded['module']
    try:
        w = world(max_steps)
        result = h.run(path, w, compiled(), fake_clock=True, watchdog=60)
    finally:
        h.load = original_load
    refines = [t for t in trace if t['event'] == 'refine']
    return {
        'max_steps': max_steps, 'refine_mode': refine, 'implementation_id': getattr(module, 'IMPLEMENTATION_ID', None),
        'steps_used': len(w.calls), 'purchases': w.purchases, 'finished': w.finished, 'messages': w.messages,
        'error': result.error, 'hung': result.hung, 'stops': h.stops(result)[-3:],
        'refine_calls': refines,
        'refine_dispatched_inside_finish': [r for r in refines if r['dispatched'] and 5 < r['remaining'] <= r['finishing_steps']],
        'calls': [(t['step'], t['remaining_before'], t['finishing_steps'], t['role'], t['tool']) for t in trace if t['event'] == 'call'],
        'world_calls': h.acts(result, 70),
    }


if __name__ == '__main__':
    snap, label = sys.argv[1], sys.argv[2]
    mode = 'normal'
    steps = []
    for arg in sys.argv[3:]:
        if arg.startswith('refine='):
            mode = arg.split('=', 1)[1]
        else:
            steps.append(int(arg))
    path = Path(snap) / 'implementations/multi_optimizer/alternate.py'
    for n in steps:
        print(json.dumps({'label': label, **run(path, n, mode)}, default=str))
        sys.stdout.flush()
