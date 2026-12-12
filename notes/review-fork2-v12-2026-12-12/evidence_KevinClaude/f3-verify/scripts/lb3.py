"""From one leaderboard harvest, for a given race number: raw-score boundary between versions eliminated at that race
and versions that went on; who holds the max weighted score; the challenge threshold."""
import gzip, json, glob, sys
raw, race_no, elim_prefix = sys.argv[1], int(sys.argv[2]), sys.argv[3]
ents = []
for p in sorted(glob.glob(raw + '/index/leaderboard-*.json.gz')):
    ents += json.load(gzip.open(p))['body']['entries']
rows = []
for e in ents:
    for w in e.get('window') or []:
        if w['race_number'] == race_no and not w['is_seed']:
            rows.append((w['raw_score'], e['agent_name'], e['weighted_score'], (e['eliminated_at'] or ''), e['is_current_top'],
                         sum(1 for x in e['window'] if x['is_seed'])))
print('race', race_no, 'entries', len(rows))
el = [r for r in rows if r[3].startswith(elim_prefix)]
go = [r for r in rows if not r[3].startswith(elim_prefix)]
print('eliminated at this race', len(el), 'went on', len(go))
print('lowest went-on raw', sorted(r[0] for r in go)[:5], 'highest eliminated raw', sorted((r[0] for r in el), reverse=True)[:5])
best = sorted(rows, key=lambda r: -(r[2] or 0))[:5]
print('top weighted:', best)
