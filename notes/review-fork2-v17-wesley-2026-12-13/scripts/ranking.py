"""How a race is ranked, checked on the public race index (races 49-52), and what first place asks of a version.

1. The formula: weighted = this race's anchor + the mean of the last three deltas (raw - anchor); a race the version
   did not run counts as a seed delta. Checked on every scored qualifier.
2. The cut: who was eliminated, by rank of the weighted score.
3. What a new version (two seeds) needs to survive its first race, and what the leaders' windows look like.

usage: python3 -I -B ranking.py INDEX_DIR
"""
import collections
import glob
import gzip
import json
import statistics
import sys

idx = sys.argv[1]
races = {}
for f in glob.glob(idx + '/races/*.json.gz'):
    b = json.load(gzip.open(f))['body']
    races[b['race']['race_number']] = b

for n in (49, 50, 51, 52):
    b = races[n]
    qs = [q for q in b['qualifiers'] if q['race_score'] is not None]
    anchor = next(w['anchor'] for q in qs for w in q['window'] if w['race_number'] == n)
    bad = 0
    seeds = collections.Counter()
    for q in qs:
        ws = q['window']
        calc = anchor + sum(w['delta'] for w in ws) / len(ws)
        bad += abs(calc - q['weighted_score']) > 0.0002
        for w in ws:
            if w['is_seed']:
                seeds[w['delta']] += 1
    raws = sorted((q['race_score'] for q in qs), reverse=True)
    top50 = sum(raws[:50]) / 50
    ranked = sorted(qs, key=lambda q: q['race_rank'])
    elim = [q for q in qs if q['eliminated_at']]
    # eliminated at this race = eliminated before the next race started; approximate by rank
    kept_ranks = [q['race_rank'] for q in qs if not q['eliminated_at']]
    print(f"race {n}: scored {len(qs)}; anchor {anchor} (mean of the top 50 raw scores {top50:.4f}); formula mismatches {bad};"
          f" seed deltas {dict(seeds)}; raw max {raws[0]}, median {statistics.median(raws):.4f}")
    new = [q for q in qs if sum(w['is_seed'] for w in q['window']) == 2]
    one = [q for q in qs if sum(w['is_seed'] for w in q['window']) == 1]
    full = [q for q in qs if sum(w['is_seed'] for w in q['window']) == 0]
    print(f"   versions by history: first race {len(new)}, second race {len(one)}, three or more {len(full)};"
          f" in the top 10: first-race {sum(q['race_rank'] <= 10 for q in new)}, second-race {sum(q['race_rank'] <= 10 for q in one)}, third-race+ {sum(q['race_rank'] <= 10 for q in full)}")
    top = ranked[0]
    print(f"   rank 1: {top['agent_name']} v{top['version_number']} raw {top['race_score']} weighted {top['weighted_score']} mean delta {top['weighted_score'] - anchor:+.4f}"
          f" window {[(w['race_number'], w['delta'], 'seed' if w['is_seed'] else '') for w in top['window']]}")
    best_new = min(new, key=lambda q: q['race_rank']) if new else None
    if best_new:
        print(f"   best first-race version: {best_new['agent_name']} rank {best_new['race_rank']} raw {best_new['race_score']} (delta {best_new['race_score'] - anchor:+.4f}) weighted {best_new['weighted_score']}")

# winners, and the cut after each race by raw score
print('\n== the winner of each race and its window (deltas in runs of 180) ==')
for n in (49, 50, 51, 52):
    qs_n = [q for q in races[n]['qualifiers'] if q['race_score'] is not None]
    a_n = next(w['anchor'] for q in qs_n for w in q['window'] if w['race_number'] == n)
    top = min(qs_n, key=lambda q: q['race_rank'])
    ws = sorted(top['window'], key=lambda w: -w['race_number'])
    print(f"   race {n}: {top['agent_name']} v{top['version_number']}; mean delta {top['weighted_score'] - a_n:+.4f} ({(top['weighted_score'] - a_n) * 180:+.1f} runs a race); window "
          + ', '.join(f"r{w['race_number']} " + ('seed' if w['is_seed'] else f"{w['delta'] * 180:+.1f}") for w in ws)
          + f"; races run {sum(not w['is_seed'] for w in ws)} of 3")
print('\n== the cut after each race: versions present among the next race\'s qualifiers, by raw passes of 180 ==')
cur_q = json.load(gzip.open(idx + '/races-current.json.gz'))['body']['qualifiers']
for n in (49, 50, 51, 52):
    qs_n = [q for q in races[n]['qualifiers'] if q['race_score'] is not None]
    a_n = next(w['anchor'] for q in qs_n for w in q['window'] if w['race_number'] == n)
    nxt_q = races[n + 1]['qualifiers'] if n + 1 in races else cur_q
    nxt_ids = {q['agent_version_id'] for q in nxt_q}
    newer_n = collections.defaultdict(int)
    for q in nxt_q:
        newer_n[q.get('miner_hotkey')] = max(newer_n[q.get('miner_hotkey')], q.get('version_number') or 0)
    kept = [q for q in qs_n if q['agent_version_id'] in nxt_ids]
    lost = [q for q in qs_n if q['agent_version_id'] not in nxt_ids]
    own = [q for q in lost if not newer_n.get(q.get('miner_hotkey'), 0) > (q.get('version_number') or 0)]   # dropped, not replaced by its hotkey
    passes = lambda q: round(q['race_score'] * 180)
    full = min((passes(q) for q in kept), default=None)
    top_lost = max((passes(q) for q in own), default=None)
    line = [p for p in sorted({passes(q) for q in qs_n}, reverse=True) if any(passes(q) == p for q in kept) and any(passes(q) == p for q in own)]
    tr = next((q for q in qs_n if q['agent_name'] == 'train'), None)
    su = next((q for q in qs_n if q['agent_name'] == 'sasu_v8'), None)
    print(f"   race {n}: anchor {a_n} = {a_n * 180:.1f} passes; scored {len(qs_n)}, carried {len(kept)}; lowest carried {full} passes ({full - a_n * 180:+.1f}), "
          f"highest dropped without a newer version of its hotkey {top_lost} passes ({top_lost - a_n * 180:+.1f}); passes at which some carried and some dropped: {line}")
    for name, q in (('train', tr), ('sasu_v8', su)):
        if q:
            print(f"      {name} v{q['version_number']}: {passes(q)} passes ({passes(q) - a_n * 180:+.1f}), rank {q['race_rank']}, weighted {q['weighted_score']}, "
                  f"{'carried' if q['agent_version_id'] in nxt_ids else 'not carried'}"
                  + ('' if q['agent_version_id'] in nxt_ids else f"; a newer version of its hotkey in the next race: {newer_n.get(q.get('miner_hotkey'), 0) > (q.get('version_number') or 0)}")
                  + f"; own delta {next(w['delta'] for w in q['window'] if w['race_number'] == n):+.4f}, weighted mean {q['weighted_score'] - a_n:+.4f}")
print()
b = races[52]
qs = [q for q in b['qualifiers'] if q['race_score'] is not None]
anchor = 0.3243
nxt = {q['agent_version_id'] for q in json.load(gzip.open(idx + '/races-current.json.gz'))['body']['qualifiers']}
surv = [q for q in qs if q['agent_version_id'] in nxt]
gone = [q for q in qs if q['agent_version_id'] not in nxt]
print(f"\nrace 52 -> race 53: {len(surv)} of {len(qs)} versions carried over; lowest carried rank {max(q['race_rank'] for q in surv)},"
      f" highest dropped rank {min(q['race_rank'] for q in gone)}")
new_surv = [q for q in surv if sum(w['is_seed'] for w in q['window']) == 2]
new_gone = [q for q in gone if sum(w['is_seed'] for w in q['window']) == 2]
print(f"   first-race versions: carried {len(new_surv)} (lowest raw {min(q['race_score'] for q in new_surv)}), dropped {len(new_gone)} (highest raw {max(q['race_score'] for q in new_gone)})")
print(f"   so a first-race version survived race 52 with raw >= about {min(q['race_score'] for q in new_surv)} = anchor {min(q['race_score'] for q in new_surv) - anchor:+.4f}"
      f" ({(min(q['race_score'] for q in new_surv) - anchor) * 180:+.1f} runs of 180)")
cur = json.load(gzip.open(idx + '/races-current.json.gz'))['body']['qualifiers']
newer = collections.defaultdict(int)
for q in cur:
    newer[q.get('miner_hotkey')] = max(newer[q.get('miner_hotkey')], q.get('version_number') or 0)
print('   by raw score of race 52 (runs of 180): carried / dropped, and of the dropped how many have a newer version of the same hotkey among race 53\'s qualifiers')
for raw in sorted({q['race_score'] for q in qs}, reverse=True):
    if not 0.29 <= raw <= 0.345:
        continue
    c = [q for q in surv if q['race_score'] == raw]
    g = [q for q in gone if q['race_score'] == raw]
    print(f"      raw {raw:.4f} ({raw * 180:5.1f} runs, anchor {(raw - anchor) * 180:+5.1f}): carried {len(c):3d}, dropped {len(g):3d}"
          f" (replaced by a newer version: {sum(newer.get(q.get('miner_hotkey'), 0) > (q.get('version_number') or 0) for q in g)})")
above = [q for q in gone if q['race_score'] > 0.345]
print(f"      raw above 0.345: carried {sum(q['race_score'] > 0.345 for q in surv)}, dropped {len(above)} (replaced by a newer version: {sum(newer.get(q.get('miner_hotkey'), 0) > (q.get('version_number') or 0) for q in above)})")
below = [q for q in qs if q['race_score'] < 0.29]
print(f"      raw below 0.29: carried {sum(q['agent_version_id'] in nxt for q in below)}, dropped {sum(q['agent_version_id'] not in nxt for q in below)}")
print('\nwindows of the race-52 top 12 (delta per race, s = seed):')
for q in sorted(qs, key=lambda q: q['race_rank'])[:12]:
    print(f"   {q['race_rank']:3d} {q['agent_name']:22s} v{q['version_number']:<3d} weighted {q['weighted_score']:.4f} mean delta {q['weighted_score'] - anchor:+.4f}  "
          + '  '.join(f"r{w['race_number']} {w['delta']:+.4f}{'s' if w['is_seed'] else ' '}" for w in q['window']))
for name in ('sasu_v8', 'train'):
    q = next(q for q in qs if q['agent_name'] == name)
    print(f"   {q['race_rank']:3d} {q['agent_name']:22s} v{q['version_number']:<3d} weighted {q['weighted_score']:.4f} mean delta {q['weighted_score'] - anchor:+.4f}  "
          + '  '.join(f"r{w['race_number']} {w['delta']:+.4f}{'s' if w['is_seed'] else ' '}" for w in q['window']))
print('\nwhat a version needs (deltas in runs of 180: 0.0056 per run):')
lead = sorted(qs, key=lambda q: q['race_rank'])[0]['weighted_score'] - anchor
print(f"   to match the race-52 leader's mean delta {lead:+.4f}: first race d1 = {3 * lead + 0.04:+.4f} ({(3 * lead + 0.04) * 180:+.1f} runs over the anchor);"
      f" second race d1 + d2 = {3 * lead + 0.02:+.4f}; third race onward a mean of {lead:+.4f} ({lead * 180:+.1f} runs over the anchor per race)")
