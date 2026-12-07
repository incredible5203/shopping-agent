"""Item 1 (S1): do reads and pages run inside essential_reserve() for an objective goal?

Usage: s1_repro.py SNAPSHOT_DIR LABEL [terminal=direct|wesley] [page=N] [global=true|false] [gate=none|reserve] [catalog=default|noacc] STEPS...

Loads implementations/single_precision/alternate.py from SNAPSHOT_DIR (read-only) and
drives it through the repository's frozen R16 live harness (r16_live_worlds.LiveWorld,
the R16 SINGLE live responder from test_six_candidate_r16_single_live_acceptance).
The world is the cheapest-router goal t-0040fbe66b with a declared exhaustive,
cursor-paged search.

gate=reserve is a counterfactual only: it loads a scratch copy of the same source in
which the two plan() prerequisites (inspect, next page) also require
remaining() > essential_reserve()[0] while a verified candidate exists. It shows
what a purely local reserve gate would change. Nothing in the repository is edited.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as L  # noqa: E402
from test_six_candidate_r16_single_live_acceptance import single_responder  # noqa: E402

TASK = 't-0040fbe66b'   # cheapest router, hard condition input voltage 5V, budget 1500 US cents
SCRATCH = Path('/tmp/claude-1000/s/299790369037/scratchpad/r17-reserve/scratch')

INSPECT = 'if self.action("detail") and unread and (len(opened_ids) < min(3, max(0, self.remaining()-self.essential_reserve()[0])) or not options or self.contract.get("objective", {}).get("mode", "none") != "none"):'
PAGE = 'if not page["invalid"] and page["next"] is not None and (not options or self.contract.get("objective", {}).get("mode", "none") != "none"):'
GUARD = '(self.remaining() > self.essential_reserve()[0] or not self.candidates()) and '


def gated_copy(path):
    """Counterfactual source: the control plan() with a reserve term on both prerequisites."""
    text = Path(path).read_text()
    assert text.count(INSPECT) == 1 and text.count(PAGE) == 1, 'plan() lines moved'
    text = text.replace(INSPECT, INSPECT.replace('if self.action("detail") and unread and ', 'if self.action("detail") and unread and ' + GUARD))
    text = text.replace(PAGE, PAGE.replace('if not page["invalid"] and ', 'if not page["invalid"] and ' + GUARD))
    SCRATCH.mkdir(parents=True, exist_ok=True)
    out = SCRATCH / ('s1_gated_' + Path(path).parent.parent.parent.name + '.py')
    out.write_text(text)
    return out


def responder_for(world, global_flag=True):
    base = single_responder(world)

    def respond(payload, proxy):
        out = base(payload, proxy)
        if isinstance(out, dict) and isinstance(out.get('objective'), dict) and out['objective'].get('mode') != 'none':
            out = json.loads(json.dumps(out))
            out['objective']['global'] = global_flag
        return out
    return respond


def run(path, steps, page_size=4, global_flag=True, terminal='direct', catalog='default'):
    module = L.load_engine('S1', path=path)
    trace = []
    original = module.PrecisionProofs.call

    def call(self, descriptor, args, terminal_proof=None):
        verified = bool(self.items) and bool(self.candidates())
        reserve = self.essential_reserve()[0] if self.contract else None
        row = {'step_before': self.step, 'remaining': self.remaining(), 'reserve': reserve,
               'role': descriptor.get('role'), 'tool': descriptor.get('name'), 'verified_candidate': verified}
        result = original(self, descriptor, args, terminal_proof)
        row['dispatched'] = self.step > row['step_before']
        trace.append(row)
        return result
    module.PrecisionProofs.call = call
    products = None
    if catalog == 'noacc':   # the same catalogue without the similar-category accessory (no R17 membership question)
        products = [p for p in L.build_catalog(L.GoalSpec.load(TASK)) if not p.role.startswith('accessory')]
    world = L.LiveWorld(TASK, terminal=terminal, page_size=page_size, max_steps=steps, catalog=products)
    result = L.run_engine(module, world, responder_for(world, global_flag), watchdog=120)
    sent = [t for t in trace if t['dispatched']]
    inside = [t for t in sent if t['reserve'] is not None and t['remaining'] <= t['reserve'] and t['role'] in ('search', 'detail')]
    stops = [e.get('reason') or e.get('stage') or e.get('outcome') for e in result.events if e.get('event') in ('blocked', 'episode')]
    episode = [e for e in result.events if e.get('event') == 'episode']
    return {
        'runtime_steps': steps, 'catalog': catalog, 'page_size': page_size, 'global': global_flag, 'terminal_style': terminal,
        'implementation_id': getattr(module, 'IMPLEMENTATION_ID', None),
        'steps_used': len(world.calls), 'orders': world.orders, 'declines': world.declines,
        'verdict': result.verdict.category if result.verdict else None,
        'error': result.error, 'hung': result.hung, 'stops': stops[-3:],
        'episode_stage': episode[-1].get('stage') if episode else None,
        'reads_or_pages_inside_reserve': len(inside),
        'of_which_with_verified_candidate': sum(t['verified_candidate'] for t in inside),
        'first_verified_step': next((t['step_before'] + 1 for t in sent if t['verified_candidate']), None),
        'trace': [(t['step_before'] + 1, t['remaining'], t['reserve'], t['role'], int(t['verified_candidate'])) for t in sent],
        'calls': [c['name'] + ' ' + json.dumps(c['args'], sort_keys=True)[:70] for c in world.calls],
    }


if __name__ == '__main__':
    snap, label = sys.argv[1], sys.argv[2]
    options = {'terminal': 'direct', 'page': '4', 'global': 'true', 'gate': 'none', 'catalog': 'default'}
    steps = []
    for arg in sys.argv[3:]:
        if '=' in arg:
            key, value = arg.split('=', 1)
            options[key] = value
        else:
            steps.append(int(arg))
    path = Path(snap) / 'implementations/single_precision/alternate.py'
    if options['gate'] == 'reserve':
        path = gated_copy(path)
    for n in steps:
        out = run(path, n, int(options['page']), options['global'] == 'true', options['terminal'], options['catalog'])
        print(json.dumps({'label': label, 'source': str(path), **out}, default=str))
        sys.stdout.flush()
