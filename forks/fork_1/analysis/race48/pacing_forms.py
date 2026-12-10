"""Race-phase shopper replies by message form (public episode feedback, data only)."""
import gzip, json, glob, re, collections, statistics as st, sys
R = sys.argv[1]
PACE = re.compile(r"(?i)(one thing at a|singly|one query|space them out|in turn|one (?:question|thing|at a time)|too many questions|each query|one by one|fewer questions|one per message)")
CONF = re.compile(r"(?i)(?:don'?t (?:follow|understand|get)|not following|what do you mean|lost me|simpler|clearer version|plainly|plain (?:words|english|terms)|confus\w*|rephrase|again more simply|did not land|flew past|pardon|stalled at your last|too dense|give that message again|try again)")
rows = []
for p in glob.glob(R + '/*/*.json.gz'):
    d = json.loads(gzip.decompress(open(p, 'rb').read()))['body']
    if d.get('phase') != 'RACE':
        continue
    k = 0
    for stp in d.get('interaction') or []:
        msg, rep = stp.get('message'), stp.get('shopper_message')
        if not msg or rep is None:
            continue
        k += 1
        rows.append({'ep': d['episode_result_id'], 'task': d['task_id'], 'i': k, 'msg': str(msg), 'rep': str(rep),
                     'passed': d.get('passed')})
print('race messages', len(rows), 'episodes', len({r['ep'] for r in rows}), 'tasks', len({r['task'] for r in rows}))
for r in rows:
    m = r['msg']
    r['pace'] = bool(PACE.search(r['rep']))
    r['conf'] = (not r['pace']) and bool(CONF.search(r['rep']))
    r['qmarks'] = m.count('?')
    r['commas'] = m.count(',')
    r['ors'] = len(re.findall(r'\bor\b', m, re.I))
    r['ands'] = len(re.findall(r'\band\b', m, re.I))
    r['example'] = bool(re.search(r'(?i)\b(for example|e\.g\.|such as|for instance)\b', m))
    r['dontmind'] = bool(re.search(r"(?i)(don'?t mind|no preference|any is fine|either is fine)", m))
    r['words'] = len(m.split())
pace_tasks = {r['task'] for r in rows if r['pace']}
print('tasks with any pacing reply', len(pace_tasks), 'of', len({r['task'] for r in rows}))
P = [r for r in rows if r['task'] in pace_tasks]
print('messages in pacing tasks', len(P), 'pacing rate', round(sum(r['pace'] for r in P) / len(P), 3))
def rate(rs, f, label):
    g = collections.defaultdict(list)
    for r in rs:
        g[f(r)].append(r['pace'])
    print(label, {k: (len(v), round(sum(v) / len(v), 3)) for k, v in sorted(g.items(), key=lambda kv: str(kv[0]))})
rate(P, lambda r: min(r['qmarks'], 3), 'by question marks:')
rate(P, lambda r: min(r['ors'] + r['commas'], 4), 'by commas+ors:')
rate(P, lambda r: r['example'], 'by example values:')
rate(P, lambda r: r['dontmind'], "by don't-mind offer:")
rate(P, lambda r: min(r['words'] // 10, 5) * 10, 'by words (tens):')
rate(P, lambda r: r['i'], 'by message index:')
simple = [r for r in P if r['qmarks'] == 1 and r['ors'] == 0 and r['commas'] == 0]
print('single-question, no comma, no or:', len(simple), 'pacing', sum(r['pace'] for r in simple))
for r in [r for r in simple if r['pace']][:8]:
    print('   PACED:', r['msg'][:150], '->', r['rep'][:80])
ex = [r for r in P if r['example']]
for r in ex[:10]:
    print('   EXAMPLE:', r['pace'], r['msg'][:170], '->', r['rep'][:70])
json.dump(rows, open(sys.argv[2], 'w'))
