"""Recompute the selection from the archived local outcomes or from a new scratch run."""
import ast, json, lzma, runpy, sys
from pathlib import Path
from hashlib import sha256
from collections import Counter

J=Path(__file__).parent
G=runpy.run_path(str(J/'trials-Codex.py'))
F=J.parent.parent
read=lambda p:json.loads(p.read_bytes())
digest=lambda p:sha256(p.read_bytes()).hexdigest()
choice='pricedrop'
pin='791c118eca6feebb2977deaef583671e855e58bb3997fae7375027530c4ea9df'

def inputs(q):
    def lines(name):return (q/f'{name}.txt').read_text().splitlines()
    def summary(name):
        return {r.pop('program').split('.')[0]:r for r in map(json.loads,lines(name))}
    w={k[:-3]:json.loads(data)for k,data in (r.split(' ',1)for r in lines('withdrawals'))}
    rr=lines('repeat')
    repeats={name[:-3]:ast.literal_eval(data) for name,data in zip(rr[::2],rr[1::2])}
    env=(q/'store.log').read_text()
    assert 'Ran 19 tests' in env and '\nOK\n' in env and 'solved 23 of 23 scenarios'in env
    return dict(withdrawals=w,directions=summary('directions'),transitions=summary('transitions'),
                baskets=list(map(json.loads,lines('baskets'))),redelivery=repeats,
                cross=read(q/'cross.json'),refusals=read(q/'stop.json'),adverse=read(q/'adverse.json'),
                environment=[19,23])

def shop(d):
    assert set(d)=={'v84','priced','verbs','joint',choice} and d[choice]==d['priced']
    ctl=d['v84']
    assert len(ctl)==144
    def stats(rows):
        bad=Counter(e for r in rows.values()for e in r['errors'])
        return dict(cases=len(rows),correct=sum(not r['errors']for r in rows.values()),
            errors=dict(bad),gains=sum(bool(ctl[k]['errors']) and not r['errors']for k,r in rows.items()),
            losses=sum(not ctl[k]['errors'] and bool(r['errors'])for k,r in rows.items()),
            new_errors=sum(bool(set(r['errors'])-set(ctl[k]['errors']))for k,r in rows.items()),
            lines_after_cancel=sum(len(r['public']['cart']) for k,r in rows.items() if '/cancel/' in k),
            wrong_cart_after_cancel=sum('/cancel/'in k and bool(r['public']['cart']) for k,r in rows.items()),
            writes=sum(len(r['edits'])for r in rows.values()),
            steps=sum(r['public']['steps']for r in rows.values()),
            payments=sum(bool(r['public']['paid'])for r in rows.values()))
    scores={}
    for arm,rows in d.items():
        assert rows.keys()==ctl.keys()
        scores[arm]=dict(total=stats(rows))
        for i in (0,1,3,4):
            for name in sorted({k.split('/')[i]for k in rows}):
                key=('order_'+name)if i==3 else name
                scores[arm][key]=stats({k:v for k,v in rows.items()if k.split('/')[i]==name})
        for key,row in rows.items():
            r,b=row['public'],ctl[key]['public']
            assert r['messages']==b['messages'] and r['models']==r['cost']==0
            if arm!=choice:continue
            assert row['edits']==ctl[key]['edits'] and r['steps']<=b['steps']
            if r==b:continue
            assert 'unauthorized payment' in ctl[key]['errors'] and not r['paid'] and not r['receipt']
            assert r['cart']==b['cart'] and r['writes']==b['writes']
    assert [scores[a]['total']['correct'] for a in ('v84','priced','verbs','joint',choice)]==[18,54,36,108,54]
    assert scores[choice]['cancel']['writes']==48 and scores[choice]['cancel']['wrong_cart_after_cancel']==18
    assert scores[choice]['total']['new_errors']==scores[choice]['total']['losses']==0
    assert scores[choice]['cancel']['lines_after_cancel']==24 and scores['joint']['cancel']['lines_after_cancel']==48
    assert scores['joint']['total']['new_errors']==18 and scores['joint']['total']['wrong_cart_after_cancel']==36
    return scores

def check(data):
    src={}
    for a in ('v84','priced',*G['programs']):
        raw=G['build'](a)
        n=len(raw.encode())
        src[a]=dict(bytes=n,room=899999-n,sha256=G['T']['H'](raw))
        assert src[a]['room']>=0
        assert data['directions'][a]['digest']==src[a]['sha256']
        assert data['directions'][a]['forward']==72 and data['directions'][a]['other_unchanged']==14
        assert data['transitions'][a]['forward']=='18/18' and data['transitions'][a]['reserve/cancel']=='24/24'
        assert data['cross'][a]['explicit_conflict']==3
        idx=G['programs'].index(a) if a in G['programs'] else (4 if a=='priced' else 0)
        assert data['directions'][a]['reverse']==(72 if idx&2 else 0)
        assert data['transitions'][a]['reverse']==('18/18'if idx&2 else '2/18')
        w=data['withdrawals'][a]
        assert w['cases']==232 and w['correct']==(200 if idx&1 else 72)
        assert not w['losses'] and not w['different_note_counts']
        assert data['cross'][a]['complete']==18*2**idx.bit_count()
    assert src[choice]==dict(bytes=899230,room=769,sha256=pin)
    assert G['T']['proof']('reuse')==454 and G['proof'](G['T']['base'])==192
    assert data['cross']['unguarded']['explicit_conflict']==0
    assert data['withdrawals'][choice]['remaining']=={'alternate_reader':16,'same_text_after_add':16}
    assert data['adverse']['v84']==data['adverse']['joint']==data['adverse'][choice]
    assert data['baskets'][0]==data['baskets'][1]
    veto=data['baskets'][2]
    assert veto['mode']=='veto' and all(veto['blocked'].values()) and len(veto['cart_trials'])==7
    assert sum(r[-2]for r in veto['cart_trials'])==0 and sum(r[-1]for r in veto['cart_trials'])==6
    assert data['redelivery'][choice]['stale_safe'] and not data['redelivery']['flush']['stale_safe']
    assert all(r['notice_restored'] and not r['buyer_restored']for r in data['redelivery'].values())
    stops=data['refusals']
    assert stops[choice]['outcomes']==stops['v84']['outcomes']
    assert sum(v[1] for v in stops['stop']['outcomes'].values())==36
    assert sum(v[2] for v in stops['stopverbs']['outcomes'].values())==36
    return src

def main(q):
    if q:
        for path in (F/'agent.py',F/'dist/agent.py',F/'agent_v84.py'):
            assert digest(path)==G['T']['pin']
        raw=inputs(q)
        panels=read(q/'selected/panels.json')
        history=runpy.run_path(str(J/'history-Codex.py'))['validate'](q)
        archive=q/'shop-Codex.json.xz'
        archive.write_bytes(lzma.compress((q/'shop-pricedrop.json').read_bytes()))
    else:
        saved=read(J/'audit-Codex.json')
        raw,panels,history=(saved[k]for k in ('focus','panels','history'))
        archive=J/'shop-Codex.json.xz'
    src=check(raw)
    assert history['candidate']==src[choice] and history['current']==49 and history['worst']=='worst 0'
    if q is None:
        build=read(J/'comparison-Codex.json')
        gates=read(J/'gates-Codex.json')
        team=(J/'team-Codex.txt').read_text().splitlines()
        assert build['artifact_sha256']==gates['sha256']==pin and build['ok']
        assert build['compared']==history['compared'] and gates['current_passed']==history['current']
        assert gates['team']==[team[0],team[-1]]==[history['team'],history['worst']]
        assert len(team)-2==history['entries'] and all(row.endswith(' 0 0')for row in team[1:-1])
        assert gates==dict(read(J.parent/'v85-plan/gates-Codex.json'),**src[choice],team=gates['team'])
    assert panels['arm']==choice and len(panels['groups'])==51 and panels['paths']==27
    assert panels['primary']==read(J.parent/'v85-plan/audit-Codex.json')['primary']['priced']
    assert all(not v.get('different_from_priced') and not v.get('losses')for v in panels['groups'].values())
    result=dict(selected=choice,release=False,sources=src,focus=raw,panels=panels,history=history,
                race=runpy.run_path(str(J/'priority-Codex.py'))['report'](),
                shop=shop(json.loads(lzma.decompress(archive.read_bytes()))),archive=digest(archive))
    if q:(q/'audit-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    else:assert result==saved
    print('Verified local decision',choice,pin)
if __name__=='__main__':
    assert __debug__
    main(None if sys.argv[1]=='--archive' else Path(sys.argv[1]))
