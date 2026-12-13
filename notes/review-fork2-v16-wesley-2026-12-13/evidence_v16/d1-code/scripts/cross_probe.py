"""Adapted from forks/fork_2/analysis/v16-build/cross_replay_v16.py (read-only copy; run from the repo root with -I -B).

Adds to the original:
1. A probe around the native build's pick_swap: for every call, step, left(), tail(), max_steps, whether it
   returned text, whether it swapped, and (when it did not swap) every instance attribute whose repr changed
   across the call (side effects of the no-swap path), ignoring trace and pure memos.
2. For runs 72/73: the v16 cross replay as in the original, plus the first world-call index that differs between
   v15 and v16 compared with the world-call index at which v15's pick_swap fired.
3. For runs 66-71 (v13, v14): native replay only, for the probe (left/tail at each recorded swap; was it reverted).
"""
import copy, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT = Path.cwd()
FORK = ROOT / 'forks/fork_2'
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'forks/fork_1'), str(FORK / 'analysis/tools')]
import importlib.util
spec = importlib.util.spec_from_file_location('xr', sys.argv[1]); xr = importlib.util.module_from_spec(spec); spec.loader.exec_module(xr)
VERS = {66: 13, 67: 13, 68: 14, 69: 14, 70: 14, 71: 14, 72: 15, 73: 15}
xr.PATHS.update({13: FORK / 'agent_v13.py', 14: FORK / 'agent_v14.py', 15: FORK / 'agent_v15.py', 16: FORK / 'agent_v16.py'})
CONF = {68: {'t-e0ee1dc390', 't-e622afe641', 't-fa3dff6e42', 't-fc0b16b797'}, 69: {'t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48'}}
IGNORE = {'trace', 'bindings', 'key_memo', 'owners_seen', 'scope'}
LOG = []
orig_module_for = xr.module_for
def module_for(version):
    m = orig_module_for(version)
    if hasattr(m.Loom, 'pick_swap'):
        inner = m.Loom.pick_swap
        def probed(self):
            n0 = len(self.trace)
            fp = {k: repr(v) for k, v in self.__dict__.items() if k not in IGNORE}
            rec = dict(step=self.step, left=self.left(), tail=self.tail(), max_steps=self.max_steps, calls_before=len(self.env_world.calls) if hasattr(self, 'env_world') else None)
            out = inner(self)
            ev = [e for e in self.trace[n0:] if isinstance(e, dict) and e.get('kind') == 'pick_swap']
            rec.update(returned=bool(out), swap=[{k: e.get(k) for k in ('line', 'best', 'moved')} for e in ev], left_after=self.left(),
                       soft_crash=[e for e in self.trace[n0:] if isinstance(e, dict) and e.get('kind') == 'soft_crash'])
            if not ev:
                after = {k: repr(v) for k, v in self.__dict__.items() if k not in IGNORE}
                rec['changed_attrs'] = sorted(k for k in set(fp) | set(after) if fp.get(k) != after.get(k))
                rec['trace_added'] = [e.get('kind') for e in self.trace[n0:] if isinstance(e, dict)]
            LOG.append(rec)
            return out
        m.Loom.pick_swap = probed
    return m
xr.module_for = module_for

def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y: return i
    return None if len(a) == len(b) else min(len(a), len(b))

def main():
    summary = {'pick_swap_calls': 0, 'no_swap_calls': 0, 'no_swap_with_state_change': 0, 'swaps': 0}
    for k in (66, 67, 68, 69, 70, 71, 72, 73):
        rows, outcomes = xr.load_run(k)
        v = VERS[k]
        nat_fail, eq, div = [], 0, []
        for number, expected in enumerate(outcomes, 1):
            if expected['task'] in CONF.get(k, ()):
                continue
            recording = rows[expected['task']]
            LOG.clear()
            own, own_calls = xr.run(v, copy.deepcopy(recording), expected)
            log = list(LOG)
            if not own.get('same'):
                nat_fail.append((number, expected['task'][:30], own.get('first_change')))
                continue
            summary['pick_swap_calls'] += len(log)
            for r in log:
                if not r['swap']:
                    summary['no_swap_calls'] += 1
                    if r['changed_attrs'] or r['trace_added'] or r['returned']:
                        summary['no_swap_with_state_change'] += 1
                        print('  NO-SWAP CALL WITH EFFECT', k, number, expected['task'][:30], json.dumps(r)[:600])
                else:
                    summary['swaps'] += 1
            swaps = [r for r in log if r['swap']]
            ordered = [l['id'] for o in expected.get('orders') or [] for l in o.get('lines') or []]
            for r in swaps:
                s = r['swap'][0]
                print(f"  SWAP run{k} v{v} #{number} {expected['task'][:40]} step={r['step']} left={r['left']} tail={r['tail']} max={r['max_steps']} left-tail={r['left']-r['tail']} left_after={r['left_after']} moved={s['moved']} line={s['line']} best={s['best']} | final order {ordered} | {'REVERTED (old line ordered)' if s['line'] in ordered and s['best'] not in ordered else 'kept (best ordered)' if s['best'] in ordered else 'neither ordered'} | verdict {own.get('verdict')} | steps used {own.get('steps')}", flush=True)
            if k in (72, 73):
                cross, cross_calls = xr.run(16, copy.deepcopy(recording), expected)
                if cross.get('same') and own_calls == cross_calls:
                    eq += 1
                    if swaps: print('  !! equal although v15 swapped', k, number)
                    continue
                wd = first_diff([json.dumps(c, sort_keys=True, default=str) for c in own_calls], [json.dumps(c, sort_keys=True, default=str) for c in cross_calls])
                td = xr.first_trace_difference(own['trace'], cross['trace'])
                print(f"  DIVERGE run{k} #{number} {expected['task'][:40]} first world-call diff index {wd} (v15 calls {len(own_calls)}, v16 calls {len(cross_calls)}) | first trace diff {json.dumps(td)[:200]} | v15 swap fired after world call {[r['step'] for r in swaps]} | v16 stopped at model call {cross.get('first_change')}", flush=True)
                div.append(number)
        print(f"run{k} v{v}: episodes {len(outcomes)}, native failures {nat_fail}" + (f", equal under v16 {eq}, diverging {div}" if k in (72, 73) else ''), flush=True)
    print('SUMMARY', json.dumps(summary))
main()
