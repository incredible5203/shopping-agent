"""Survey tool names, argument keys and observation keys per race (read-only over public harvests)."""
import collections, glob, gzip, json, sys

def episodes(raw):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        body = doc.get('body') or {}
        groups = body.get('generated_results') or body.get('validator_results') or []
        for g in groups:
            items = (g.get('items') or {}).get('items') or []
            for it in items:
                eid = it.get('episode_result_id')
                if not eid:
                    continue
                ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if ps:
                    yield a, it, json.load(gzip.open(ps[0]))['body']

if __name__ == "__main__":
  for raw in sys.argv[1:]:
      names = collections.Counter()
      shapes = collections.defaultdict(collections.Counter)
      n = 0
      for a, it, b in episodes(raw):
          n += 1
          for s in b.get('interaction') or []:
              for c in s.get('calls') or []:
                  nm = c.get('tool_name')
                  names[nm] += 1
                  obs = c.get('observation')
                  ok = tuple(sorted(obs.keys()))[:8] if isinstance(obs, dict) else type(obs).__name__
                  ak = tuple(sorted((c.get('args') or {}).keys()))
                  shapes[nm][(ak, ok)] += 1
      print('==', raw, 'episodes', n, 'distinct tool names', len(names))
      for nm, k in names.most_common(80):
          top = shapes[nm].most_common(3)
          print(f'  {k:7d} {nm}: ' + ' || '.join(f'{x[0][0]} -> {x[0][1]} ({x[1]})' for x in top))
