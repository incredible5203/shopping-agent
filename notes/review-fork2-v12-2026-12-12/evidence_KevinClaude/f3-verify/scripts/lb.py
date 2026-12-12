"""Read harvested leaderboard pages (public data, read-only) and summarise: current top, challenge threshold,
entries with window info."""
import gzip, json, glob, sys
raw = sys.argv[1]
ents = []
meta = None
for p in sorted(glob.glob(raw + '/index/leaderboard-*.json.gz')):
    d = json.load(gzip.open(p))
    b = d['body']
    if meta is None:
        meta = {k: b[k] for k in b if k != 'entries'}
        meta['observed_at'] = d.get('observed_at')
    ents += b['entries']
print('meta', meta)
print('entries', len(ents))
tops = [e for e in ents if e.get('is_current_top')]
for e in tops:
    print('TOP', json.dumps({k: e[k] for k in e if k != 'window'}), json.dumps(e.get('window'))[:2000])
keys = set()
for e in ents:
    keys |= set(e)
print(sorted(keys))
