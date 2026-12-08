"""REAL-2: does each proposed normalization (real-inference-repro README, 'Proposed remediation') alone let the recorded
FIRST real compile answer through? The first recorded response of each episode is transformed, then every later model call
gets a network error, so the run shows whether compilation passes and a world action follows, or which stop comes next.
Transforms, each the narrowest reading of the proposal:
  S0 drop_empty_paths   remove tools[].paths entries whose value is []
  S1 drop_int_order     remove objective criterion 'order' when it is an integer
  M1 unwrap_quantity    items[].quantity {value:N, unit:'unit'} -> N
No paid call; recorded bodies only. Usage: normalized_replay.py S0=path,S1=path,M1=path"""
import collections, copy, json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
REC = ROOT / 'notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro'
sys.path.insert(0, '/tmp/oro-private-test-deps'); sys.path.insert(0, str(ROOT / 'tests')); sys.path.insert(0, str(REC))
import r16_live_worlds as r16
from replay_trace import ReplayProxy
def drop_empty_paths(c):
    for t in c.get('tools') or []:
        if isinstance(t.get('paths'), dict): t['paths'] = {k: v for k, v in t['paths'].items() if v != []}
def drop_int_order(c):
    for k in ('objective',):
        o = c.get(k)
        if isinstance(o, dict):
            for cr in o.get('criteria') or []:
                if isinstance(cr, dict) and isinstance(cr.get('order'), int): cr.pop('order')
def unwrap_quantity(c):
    for it in c.get('items') or []:
        q = it.get('quantity')
        if isinstance(q, dict) and isinstance(q.get('value'), int): it['quantity'] = q['value']
T = {'S0': drop_empty_paths, 'S1': drop_int_order, 'M1': unwrap_quantity}
def main():
  paths = dict(t.split('=', 1) for t in sys.argv[1].split(','))
  for run in ('run1', 'run2', 'run3'):
      first = {}
      for line in open(REC / run / 'calls.jsonl'):
          row = json.loads(line)
          if row.get('capped') or row['episode'] in first: continue
          first[row['episode']] = (row.get('status'), row.get('response'))
      for episode, (status, body) in first.items():
          slot, task = episode.split(':', 1)
          if slot not in paths: continue
          for mode in ('as recorded', 'normalized'):
              b = copy.deepcopy(body); changed = 0
              if mode == 'normalized':
                  try:
                      content = json.loads(b['choices'][0]['message']['content'])
                  except Exception:
                      content = None   # not a bare JSON object (e.g. fenced or empty): left as recorded
                  if isinstance(content, dict):
                      before = json.dumps(content, sort_keys=True)
                      T[slot](content); changed = int(json.dumps(content, sort_keys=True) != before)
                      b['choices'][0]['message']['content'] = json.dumps(content)
              module = r16.load_engine(slot, path=Path(paths[slot]))
              world = r16.LiveWorld(task, search='complete')
              proxy = ReplayProxy(world, [(status, b)])
              module.ProxyClient = lambda **kw: proxy
              events, err = [], None
              try: module.run_episode(world.episode(), telemetry=events)
              except Exception as exc: err = repr(exc)[:200]
              wc = getattr(world, 'calls', [])
              print(json.dumps({'episode': episode, 'mode': mode, 'transform_changed': changed, 'requests': len(proxy.requests), 'world_calls': len(wc),
                                'first_world_call': (wc[0].get('name') if wc and isinstance(wc[0], dict) else None),
                                'stop': [(e.get('event'), e.get('reason') or e.get('outcome'), e.get('stage')) for e in events if e.get('event') in ('blocked', 'episode')][-2:], 'detail': [{k: str(v)[:240] for k, v in e.items() if k in ('event','reason','field','path','detail','error','row','clause')} for e in events if e.get('event') == 'blocked'][:2], 'error': err}, ensure_ascii=False), flush=True)

if __name__ == '__main__':
    main()
