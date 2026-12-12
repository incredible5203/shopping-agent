"""Leaderboard (public, read-only): windows of named versions; race-number distribution of raw scores; first-race
versions' weighted vs the top; survival boundary."""
import gzip, json, glob, sys, collections
raw, race_no = sys.argv[1], int(sys.argv[2])
ents = []
for p in sorted(glob.glob(raw + '/index/leaderboard-*.json.gz')):
    ents += json.load(gzip.open(p))['body']['entries']
want = {'06b1a93e-1129-7e5d-8000-8f587de472cd': 'train v1', '06b1c18e-4993-77b8-8000-9f3b3fb20d6a': 'train v2',
        '06b18422-cab0-7988-8000-c61201e76116': 'sasu_v8', '06b184bb-62c6-7a2e-8000-c4266457512b': 'Star'}
for e in ents:
    if e['agent_version_id'] in want:
        print(want[e['agent_version_id']], 'race_score', e['race_score'], 'weighted', e['weighted_score'], 'elim', e['eliminated_at'],
              [(w['race_number'], w['raw_score'], w['anchor'], w['delta'], w['is_seed']) for w in (e.get('window') or [])])
# entries whose window includes race_no as a non-seed race
inrace = []
for e in ents:
    for w in e.get('window') or []:
        if w['race_number'] == race_no and not w['is_seed']:
            nseed = sum(1 for x in e['window'] if x['is_seed'])
            inrace.append((w['raw_score'], w['rank'], e['agent_name'], e['weighted_score'], nseed, e['eliminated_at'], w['anchor']))
print('entries with race', race_no, 'in window:', len(inrace))
inrace.sort(key=lambda x: -x[0])
anchors = collections.Counter(x[6] for x in inrace)
print('anchors', anchors.most_common(3))
print('top 12 raw:')
for x in inrace[:12]:
    print('  ', x)
surv = [x for x in inrace if not x[5]]
elim = [x for x in inrace if x[5]]
print('survived', len(surv), 'eliminated', len(elim))
if surv:
    print('lowest surviving raw', min(x[0] for x in surv), 'highest eliminated raw', max(x[0] for x in elim) if elim else None)
# first-race (two seeds) versions in this race: weighted vs the top
first = [x for x in inrace if x[4] == 2]
print('two-seed versions', len(first), 'max weighted among them', max((x[3] or 0) for x in first) if first else None)
print('max weighted overall', max((x[3] or 0) for x in inrace))
raws = sorted((x[0] for x in inrace), reverse=True)
n = len(raws)
print('n', n, 'raw at rank ceil(0.35n)=', raws[int(0.35 * n + 0.999) - 1], 'median', raws[n // 2])
