"""Recompute the December 9, 2026 consistency tables from the saved public race files.

Inputs: winners/raw/races-2026-12-09/race<N>.json (public GET /v1/public/races/{race_id}).
Optional: a directory of race-48 episode feedback files (GET /v1/public/episode-results/{id}/feedback,
gzip) per miner, to rebuild race48-episodes.json.

Usage: python3 -I consistency.py [--feedback NAME=DIR ...]
"""
import argparse, collections, glob, json, re, statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[1] / 'raw' / 'races-2026-12-09'
CONF = re.compile(r"(?i)(?:don'?t (?:follow|understand|get (?:it|that|what))|not following|what do you mean|lost me|in simpler|simpler (?:terms|form|words|version)|clearer version|plainly|plain (?:words|english|terms)|confus\w*|rephrase|say that again|come again|over my head|too technical|jargon|could not decode|did not land|flew past|pardon\?|not sure what you)")
PACE = re.compile(r"(?i)\b(?:one at a time|singly|one by one|one (?:question|thing|topic) (?:at a|per)|too many (?:questions|things)|separately)\b")


def races():
    out = {}
    for p in RAW.glob('race[0-9]*.json'):
        d = json.loads(p.read_text())
        out[d['race']['race_number']] = d
    return out


def observations(rs):
    obs = collections.defaultdict(dict)
    for rn, d in sorted(rs.items()):
        for q in d['qualifiers']:
            for w in q['window']:
                if w['race_number'] not in obs[q['miner_hotkey']] or rn == w['race_number']:
                    obs[q['miner_hotkey']][w['race_number']] = dict(raw=w['raw_score'], anchor=w['anchor'], delta=w['delta'], rank=w['rank'],
                                                                     name=q['agent_name'], version=q['version_number'], version_id=q['agent_version_id'])
    return obs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--feedback', action='append', default=[])
    args = ap.parse_args()
    rs = races()
    checked = bad = 0
    for q in rs[max(rs)]['qualifiers']:
        w = q['window']
        if w and q['weighted_score'] is not None:
            cur = next(x for x in w if x['race_number'] == max(rs))
            checked += 1
            bad += abs(cur['anchor'] + sum(x['delta'] for x in w) / len(w) - q['weighted_score']) > 0.002
    obs = observations(rs)
    counts = collections.Counter(r for d in obs.values() for r, v in d.items() if v['rank'] is not None)
    rows = []
    for hk, d in obs.items():
        sel = {r: v for r, v in d.items() if 40 <= r <= 48 and v['delta'] is not None and v['rank'] is not None}
        if len(sel) < 6:
            continue
        pct = {r: v['rank'] / counts[r] for r, v in sel.items()}
        rows.append({'hotkey': hk, 'races': len(sel), 'names': sorted({v['name'] for v in sel.values()}),
                     'mean_delta': round(st.mean(v['delta'] for v in sel.values()), 4), 'min_delta': round(min(v['delta'] for v in sel.values()), 4),
                     'mean_percentile': round(st.mean(pct.values()), 3), 'worst_percentile': round(max(pct.values()), 3),
                     'top_quarter_share': round(sum(p <= 0.25 for p in pct.values()) / len(pct), 3),
                     'percentile_by_race': {r: round(p, 3) for r, p in sorted(pct.items())}})
    rows.sort(key=lambda r: r['mean_percentile'])
    dist = {}
    for n, d in sorted(rs.items()):
        raws = sorted([q['race_score'] for q in d['qualifiers'] if q['race_score'] is not None], reverse=True)
        anchor = next((w['anchor'] for q in d['qualifiers'] for w in q['window'] if w['race_number'] == n), None)
        dist[n] = {'qualifiers': len(raws), 'max': raws[0], 'p10': raws[len(raws) // 10], 'median': st.median(raws), 'anchor': anchor}
    (HERE / 'consistency-40-48.json').write_text(json.dumps({'formula_check': {'checked': checked, 'mismatches': bad}, 'race_distribution': dist, 'lines': rows}, indent=1) + '\n')
    episodes = {}
    for item in args.feedback:
        name, _, folder = item.partition('=')
        eps = []
        for p in sorted(glob.glob(folder + '/*.json')):
            fb = json.loads(Path(p).read_text())
            if 'interaction' not in fb:
                continue
            calls = [c for s in fb['interaction'] or [] for c in s.get('calls') or []]
            msgs = [c for c in calls if isinstance(c.get('observation'), dict) and isinstance(c['observation'].get('value'), str)]
            props = [len(re.findall(r',| or ', ' '.join(str(v) for v in (c.get('args') or {}).values()))) + 1 for c in msgs]
            eps.append({'episode_result_id': fb['episode_result_id'], 'world': fb['family'], 'passed': bool(fb.get('passed')),
                        'failure_category': fb.get('failure_category'), 'steps': fb.get('step_count'), 'messages': len(msgs),
                        'properties_per_message': props, 'confused_replies': sum(bool(CONF.search(c['observation']['value'])) for c in msgs),
                        'pacing_replies': sum(bool(PACE.search(c['observation']['value'])) for c in msgs),
                        'tools': sorted({c.get('tool_name') for c in calls})})
        episodes[name] = eps
    if episodes:
        (HERE / 'race48-episodes.json').write_text(json.dumps(episodes, indent=1) + '\n')
    print('formula', checked, bad, '| lines', len(rows), '| episodes', {k: len(v) for k, v in episodes.items()})


if __name__ == '__main__':
    main()
