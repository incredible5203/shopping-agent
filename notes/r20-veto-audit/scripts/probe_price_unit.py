"""Offline probe (no network, no paid call): run X0 (v33 bytes or the v34 snapshot) on replica tasks with the
honest scripted responders and log every refused cart insertion with the engine's own assessment, to see which
check holds the listing. Usage: probe_price_unit.py v33|v34_snapshot variant task..."""
import collections
import json
import sys

sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import r16_live_worlds as L  # noqa: E402
import r20_replica_world as RW  # noqa: E402
import run_engines as RE  # noqa: E402

version, variant, tasks = sys.argv[1], sys.argv[2], sys.argv[3:]
path = '/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/src/%s.py' % version
out = []
for task in tasks:
    world = RE.make_world(task, variant)
    module = L.load_engine('X0', path=path)
    log = []
    original = module.LivePlan.guard

    def guard(self, name, args, *, steps_left, _orig=original):
        ok, reason = _orig(self, name, args, steps_left=steps_left)
        role = self.role(name, args).get('role')
        if not ok and role in ('cart_add', 'buy', 'decline'):
            detail = None
            if role == 'cart_add':
                try:
                    lines = self.terminal_lines(args, self.role(name, args))
                    detail = []
                    for line in lines:
                        base = self.item_assessments(line.item, line.quantity, include_cost=False).get(line.key)
                        detail.append({'key': line.key, 'member': self.decision_evidence().member(self, line.key, line.item),
                                       'base': None if base is None else [base.status, list(base.failures), list(base.unknown)],
                                       'price': repr(self.engine._field(line.key, '@price')[0])})
                except Exception as exc:  # diagnostic only
                    detail = repr(exc)[:200]
            log.append({'role': role, 'args': args, 'reason': reason[:160], 'detail': detail})
        return ok, reason
    module.LivePlan.guard = guard
    run = RW.run_engine(module, world, RE.ENGINES['X0'][1](world), watchdog=240)
    out.append({'task': task, 'category': run.verdict.category, 'termination': world.final_termination(),
                'steps': len(world.calls), 'refusals': log})
    print(task, run.verdict.category, world.final_termination(), len(world.calls), collections.Counter(r['reason'][:70] for r in log).most_common(4))
    for r in log:
        if r['detail']:
            print('   ', r['reason'][:60], json.dumps(r['detail'])[:400])
            break
json.dump(out, open('/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/probe-%s-%s.json' % (version, variant), 'w'), indent=1, default=str)
