"""Phase-2 study (d): does the shopper reveal a held-back property wherever a question lists it? Races 49-52.

A question of the form "What a, b or c would you like for ...?" lists properties in order. For every question that
lists a property the task holds back (the field's replies show which: g1_race_measures' spread classifier), the
reply either states that property or does not. A reply states it when it names the property's words and is not a
stock reply (a reply text that recurs in five or more tasks of the race).

Printed: the reveal rate by how many properties the question lists and by the held-back property's place in the
list, per race and pooled, for all agents; then what the reply was when the property was not revealed; then, per
group, how its questions are built (properties per question, the place of the held-back property).

usage: python3 -I -B reveal_by_position.py CACHE_DIR
"""
import collections
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import racedata as R  # noqa: E402
import questions as Q  # noqa: E402

rows = Q.instances(sys.argv[1])
rate = lambda rs: f"{sum(r['revealed'] for r in rs) / len(rs):4.0%} ({len(rs):4d})" if rs else '   -       '
print('reveal rate of a held-back property by the size of the question and its place in the list (all agents; instances in brackets)')
print('   listed   place     race 49        race 50        race 51        race 52        pooled')
for n in (1, 2, 3, 4):
    for place in range(1, n + 1):
        rs = [r for r in rows if (r['n'] == n if n < 4 else r['n'] >= 4) and (r['place'] == place if place < 4 else r['place'] >= 4)]
        if len(rs) < 20:
            continue
        print(f"   {str(n) + ('+' if n == 4 else ''):6s}   {place}      " + '   '.join(rate([r for r in rs if r['race'] == race]) for race in R.RACES) + '   ' + rate(rs))
print('\nper world, questions listing two or three properties: reveal rate at place 1 / place 2 / place 3')
for w in sorted({r['world'] for r in rows}):
    rs = [r for r in rows if r['world'] == w and r['n'] in (2, 3)]
    print(f"   {w[:8]}   " + ' / '.join(rate([r for r in rs if r['place'] == k]) for k in (1, 2, 3)))
print('\nwhen it was not revealed: the reply (all agents)')
print('   listed   place   instances   a stock reply   another listed property stated   neither')
for n in (1, 2, 3):
    for place in range(1, n + 1):
        rs = [r for r in rows if r['n'] == n and r['place'] == place and not r['revealed']]
        if len(rs) >= 20:
            print(f"   {n}        {place}       {len(rs):5d}        {sum(r['stock'] for r in rs) / len(rs):5.0%}              {sum(r['other'] for r in rs) / len(rs):5.0%}                    {sum(not r['stock'] and not r['other'] for r in rs) / len(rs):5.0%}")
print('\nhow each group builds its questions (questions that list a held-back property)')
print('   shape     group      instances   listed 1 / 2 / 3 / 4+           held-back at place 1 / 2 / 3+     reveal rate')
for shape in ('one', 'several'):
    for g in ('train', 'sasu_v8', 'leaders', 'field'):
        rs = [r for r in rows if r['shape'] == shape and r['group'] == g]
        if rs:
            c = collections.Counter(min(r['n'], 4) for r in rs)
            p = collections.Counter(min(r['place'], 3) for r in rs)
            print(f"   {shape:8s}  {g:8s}  {len(rs):6d}      {c[1] / len(rs):4.0%} / {c[2] / len(rs):4.0%} / {c[3] / len(rs):4.0%} / {c[4] / len(rs):4.0%}          {p[1] / len(rs):4.0%} / {p[2] / len(rs):4.0%} / {p[3] / len(rs):4.0%}          {sum(r['revealed'] for r in rs) / len(rs):4.0%}")
print('\nby message number (all agents, one-item tasks): reveal rate of a listed held-back property')
for k in (1, 2, 3, 4):
    rs = [r for r in rows if r['msg'] == k and r['shape'] == 'one']
    if rs:
        print(f"   message {k}: " + rate(rs) + '   at place 1: ' + rate([r for r in rs if r['place'] == 1]) + '   at place 2 or later: ' + rate([r for r in rs if r['place'] > 1]))
