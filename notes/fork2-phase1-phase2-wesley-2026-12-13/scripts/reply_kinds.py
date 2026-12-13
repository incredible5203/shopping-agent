"""Phase-2 study (f): what kind of reply a question got, and what the run did next. Races 49-52.

Every question that lists a held-back property (questions.instances) is classed by its reply, with fork_2's own
reply classifier (analysis/tools/shopper_replies.generic_class, imported read-only): revealed; pacing (the shopper
asks for one question at a time); confused (the shopper did not follow); no preference; other. For the replies
that revealed nothing: how often the run listed that property again, in what form, and what came of it; and how
the run's hearing ended.

usage: python3 -I -B reply_kinds.py CACHE_DIR
"""
import collections
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import questions as Q  # noqa: E402
import shopper_replies as SR  # noqa: E402

rows = Q.instances(sys.argv[1])
for r in rows:
    r['kind'] = 'revealed' if r['revealed'] else (SR.generic_class(r['reply']) or 'other')
by_run = collections.defaultdict(list)
for r in rows:
    by_run[(r['run'], r['prop'])].append(r)
for rs in by_run.values():
    rs.sort(key=lambda r: r['msg'])
    for i, r in enumerate(rs):
        r['later'] = rs[i + 1] if i + 1 < len(rs) else None
        r['heard_in_run'] = any(x['revealed'] for x in rs)
KINDS = ['revealed', 'no preference', 'pacing', 'confused', 'other']
print('1. the reply to a question that lists a held-back property, by the form of the question (share of instances)')
print('   form                         instances   ' + ''.join(f'{k:>15s}' for k in KINDS))
forms = (('asked alone', lambda r: r['n'] == 1), ('first of two or three', lambda r: r['n'] in (2, 3) and r['place'] == 1), ('second or third of two or three', lambda r: r['n'] in (2, 3) and r['place'] > 1),
         ('in a list of four or more', lambda r: r['n'] >= 4))
for name, pick in forms:
    rs = [r for r in rows if pick(r)]
    c = collections.Counter(r['kind'] for r in rs)
    print(f"   {name:30s} {len(rs):6d}   " + ''.join(f'{c[k] / len(rs):15.0%}' for k in KINDS))
print('\n   per world, questions that list two or three properties: pacing share / confused share of the replies')
for w in sorted({r['world'] for r in rows}):
    rs = [r for r in rows if r['world'] == w and r['n'] in (2, 3)]
    one = [r for r in rows if r['world'] == w and r['n'] == 1]
    c, c1 = collections.Counter(r['kind'] for r in rs), collections.Counter(r['kind'] for r in one)
    print(f"   race {rs[0]['race']} {w[:8]}: lists: pacing {c['pacing'] / len(rs):4.0%}, confused {c['confused'] / len(rs):4.0%}, no preference {c['no preference'] / len(rs):4.0%}, revealed {c['revealed'] / len(rs):4.0%} ({len(rs)})"
          + (f"   | alone: confused {c1['confused'] / len(one):4.0%}, no preference {c1['no preference'] / len(one):4.0%}, revealed {c1['revealed'] / len(one):4.0%} ({len(one)})" if one else ''))
print('\n2. after a reply that revealed nothing: was the property listed again, and what came of it (first listings only)')
print('   reply kind      group      instances   listed again   then: alone / first of several / later    revealed on the second listing    heard by the end of the run')
for kind in ('no preference', 'pacing', 'confused', 'other'):
    for g in ('train', 'sasu_v8', 'leaders', 'field'):
        rs = [rs_[0] for rs_ in by_run.values() if rs_[0]['kind'] == kind and rs_[0]['group'] == g]
        if len(rs) < 8:
            continue
        again = [r['later'] for r in rs if r['later']]
        forms2 = collections.Counter('alone' if x['n'] == 1 else 'first' if x['place'] == 1 else 'later' for x in again)
        print(f"   {kind:14s}  {g:8s}  {len(rs):6d}        {len(again) / len(rs):5.0%}        {forms2['alone']:4d} / {forms2['first']:4d} / {forms2['later']:4d}"
              f"                     {sum(x['revealed'] for x in again) / max(len(again), 1):5.0%}                          {sum(r['heard_in_run'] for r in rs) / len(rs):5.0%}")
print('\n3. messages left when a reply revealed nothing (first listings; all agents): share of instances with a message still unused after it')
for kind in ('no preference', 'pacing', 'confused'):
    rs = [rs_[0] for rs_ in by_run.values() if rs_[0]['kind'] == kind and rs_[0]['budget']]
    print(f"   {kind:14s}: instances {len(rs):5d}; the question was the last one the budget allowed in {sum(r['msg'] >= r['budget'] for r in rs) / max(len(rs), 1):4.0%}")
print('\n4. where the lost held-back properties of one-item tasks went, by the kind of the reply at the first listing (sasu_v8, share of its first listings)')
rs = [rs_[0] for rs_ in by_run.values() if rs_[0]['group'] == 'sasu_v8' and rs_[0]['shape'] == 'one']
c = collections.Counter((r['kind'], r['heard_in_run']) for r in rs)
for kind in KINDS:
    print(f"   {kind:14s}: first listings {c[(kind, True)] + c[(kind, False)]:4d} ({(c[(kind, True)] + c[(kind, False)]) / max(len(rs), 1):4.0%}); heard by the end {c[(kind, True)]:4d}; never heard {c[(kind, False)]:4d} ({c[(kind, False)] / max(len(rs), 1):4.0%} of all)")
