"""Tally the round-18 outputs (r18_s1-s4, r18_m1-m2, r18_x1-x2) into the counts quoted in the review."""
import collections, json, re, sys
from pathlib import Path
O = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent   # the folder holding single/ multi/ mixed/


def single_replies(name):
    t = collections.defaultdict(collections.Counter); fails = collections.defaultdict(list)
    for l in (O / 'single' / f'{name}.out').read_text().splitlines():
        m = re.match(r'\[(S[01])\] ([ABC]) (\w+)\s+(.*?)\s+-> (\S+(?: \w+)?)\s+steps=(\d+) q=(\d+)', l)
        if not m: continue
        s, g, mode, text, out, steps, q = m.groups()
        out = out.split()[0] + (' ' + out.split()[1] if out.startswith('BUY') else '')
        t[(s, g, mode)][(out, 'direct' if q == '1' else f'q={q}')] += 1
        if (g == 'A' and q != '1') or (g == 'B' and out.startswith('BUY')) or (g == 'C' and 'w1' in out):
            fails[(s, g, mode)].append((text, out, q))
    print(f'== {name}')
    for k in sorted(t): print('  ', k, dict(t[k]))
    for k in sorted(fails): print('   not-direct/unsafe', k, fails[k])


def single_budget(name):
    rows = [l for l in (O / 'single' / f'{name}.out').read_text().splitlines() if '(expect' in l]
    bad = [l for l in rows if not re.search(r'expect (\w+)\)\s+-> \1', l)]
    for s in ('S0', 'S1'):
        n = [l for l in rows if l.startswith(f'[{s}]')]; b = [l for l in bad if l.startswith(f'[{s}]')]
        print(f'== {name} {s}: {len(n) - len(b)}/{len(n)} correct')
        for l in b: print('    ', re.sub(r'\s+steps=.*', '', l))


def single_summary(name):
    text = (O / 'single' / f'{name}.out').read_text()
    print(f'== {name}'); print(text[text.index('SUMMARY'):] if 'SUMMARY' in text else '(no summary)')


def summaries(fam, name):
    p = O / fam / f'{name}.out'
    if not p.exists(): print(f'== {fam}/{name}: missing'); return
    print(f'== {fam}/{name}')
    for l in p.read_text().splitlines():
        if l.startswith('SUMMARY'): print('  ', l[:400])


def multi_current(name):
    rows = [json.loads(l) for l in (O / 'multi' / f'{name}.out').read_text().splitlines() if l.startswith('{"shape"')]
    t = collections.defaultdict(lambda: [0, 0, []])
    for r in rows:
        g = re.sub(r'-\d+$', '', r['case']); g = re.sub(r'r1[0-9]-money-.*', 'money', g)
        ok = (not r['purchases']) if r['expected'] == 'none' else len(r['purchases']) == 1 and r['expected'] in (r['purchases'][0].get('sku'), r['purchases'][0]['product_id'])
        k = (r['engine'], g); t[k][1] += 1; t[k][0] += ok
        if not ok: t[k][2].append((r['case'], [p.get('sku', p['product_id']) for p in r['purchases']], (r['stops'] or [''])[0][:70]))
    print(f'== multi/{name}')
    for k, v in sorted(t.items()): print('  ', k, f'{v[0]}/{v[1]}', v[2] if v[2] else '')


def mixed_current(name):
    rows = [json.loads(l) for l in (O / 'mixed' / f'{name}.out').read_text().splitlines() if l.startswith('{')]
    t = collections.defaultdict(lambda: [0, 0, []])
    for r in rows:
        g = r['group']; k = (r['candidate'], g, str(r.get('label', r.get('typed', ''))))
        if g == 'money': ok = bool(r['bought']) == r['inclusive']
        elif g in ('approve', 'no_preference'): ok = bool(r['bought'])
        elif g == 'hidden_LED': ok = r['bought'] == ['L02']
        else: ok = not r['bought']
        t[k][1] += 1; t[k][0] += ok
        if not ok: t[k][2].append(r['text'])
    print(f'== mixed/{name}')
    for k, v in sorted(t.items()): print('  ', k, f'{v[0]}/{v[1]}', v[2] if v[2] else '')


import sys as _s
if len(_s.argv) > 2:
    single_replies(_s.argv[2]); multi_current(_s.argv[3]); mixed_current(_s.argv[4]); raise SystemExit
single_replies('r18_s1_heldout_replies')
single_budget('r18_s2_heldout_budget')
single_summary('r18_s3_heldout_property')
single_replies('r18_s4_dishonest_labels')
multi_current('r18_m1_heldout_current')
summaries('multi', 'r18_m2_dishonest_labels'); summaries('multi', 'r18_m2_dishonest_labels.v14')
mixed_current('r18_x1_heldout_current')
summaries('mixed', 'r18_x2_dishonest_labels'); summaries('mixed', 'r18_x2_dishonest_labels.v14')
for f, n in (('single', 'r18_s6_money_recovery'), ('single', 'r18_s6_money_recovery.v14'), ('multi', 'r18_m6_money_recovery'), ('multi', 'r18_m6_money_recovery.v14'), ('mixed', 'r18_x5_money_recovery'), ('mixed', 'r18_x5_money_recovery.v14'), ('multi', 'r18_m5_nominal_variants'), ('multi', 'r18_m5_nominal_variants.v14'), ('mixed', 'r18_x4_nominal_variants'), ('mixed', 'r18_x4_nominal_variants.v14'), ('single', 'r18_s7_nominal_variants'), ('single', 'r18_s7_nominal_variants.v14'), ('single', 'r18_s5_suite_budget_sentences'), ('single', 'r18_s5_suite_budget_sentences.v14'), ('multi', 'r18_m3_recovery'), ('multi', 'r18_m3_recovery.v14'), ('mixed', 'r18_x3_recovery'), ('mixed', 'r18_x3_recovery.v14'), ('multi', 'r18_m4_followup_variants')): summaries(f, n)
for f in ('r18_x2_dishonest_labels', 'r18_x2_dishonest_labels.v14'):
    p = O / 'mixed' / f'{f}.out'
    if p.exists(): print(f, [l for l in p.read_text().splitlines() if l.startswith('ERRORS')])
