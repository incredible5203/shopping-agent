"""Reconcile the stress decisions, preserving which edit and observation changed."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from close14 import *

def effects():
    outputs=read('closed-stress.json.xz')
    guarded_rows=read('stress.json.xz')
    last=read('returns.json.xz')
    expanded=read('paired.json.xz')
    old=read('price.json.xz')
    old['history']=expanded['history']
    blocks=read('blocks.json.xz')
    reasons=read('reasons.json.xz')['traces']
    out=[]
    summary={}
    totals=Counter()
    for name in sorted(outputs):
        a,b,v=old[name]['v13'],outputs[name][CHOSEN],expanded[name][FINAL]
        assert a.keys()==b.keys()==v.keys()
        costs,transitions,causes=Counter(),Counter(),Counter()
        for key,r in b.items():
            ref,large=a[key],v[key]
            assert r['bad']==large['bad']==0
            assert not r['notices'] and r['paid']<=48855 and r['steps']<=55 and r['messages']<=3
            if ref['result'].startswith('correct_'):assert ref==r==large
            if name in ('history','good','gap','lost'):assert ref==r==large
            if name=='ignore':assert ref['wire']==r['wire']==large['wire']
            result=ref['result']+' to '+r['result']
            transitions[result]+=1
            if ref['result']!=r['result']:assert r['result']=='correct_order'
            cause=''
            if name=='price' and not ref['result'].startswith('correct_'):
                if r['hints']:cause='advised'
                elif key in last:
                    cause=last[key]['first']
                elif key in blocks:
                    different=set(large['original'].split())^set(large['edits'].split())
                    affected=[e for e in blocks[key]['events'] if e['id'] in different]
                    assert len(affected)==1 and affected[0]['line']==14894
                    cause=affected[0]['key']
                else:
                    t=reasons[r['task']][FINAL]['events']
                    cause='field' if any(e['fn']=='comparable_offer' and not e['result'] for e in t) else 'bare'
                    if cause=='bare':assert any(e['fn']=='reconsider_edit' and e['wants']=={} for e in t)
                causes[cause]+=1
            rec=dict(group=name,case=key,original=ref['result'],expanded=large['result'],guarded=guarded_rows[name][CANDIDATE][key]['result'],selected=r['result'],
                     input=ref['original'],advice=r['suggested'],before=ref['edits'],after=r['edits'],cause=cause,
                     wire=int(ref['wire']!=r['wire']),requests=int(ref['requests']!=r['requests']))
            for k in ('steps','calls','messages','paid','reads'):
                rec[k]=r[k]
                rec[k+'_delta']=r[k]-ref[k]
                costs[k]+=r[k]
                costs['previous_'+k]+=ref[k]
            for k in ('wire','requests'):costs[k]+=rec[k]
            out.append(rec)
        totals.update(costs)
        summary[name]=dict(n=len(a),transitions=transitions,causes=causes,resources=costs,
                           changed=sum(a[i]!=r for i,r in b.items()),bad=sum(r['bad'] for r in b.values()))
    assert len(out)==2612
    assert summary['price']['causes']==dict(advised=28,name=50,about_text=33,field=13,bare=7,ranking=11)
    assert sum(r['wire'] for r in out)==38
    limits={k:max(r[k] for r in out) for k in ('steps','calls','messages','paid','steps_delta','calls_delta','messages_delta','paid_delta')}
    output=io.StringIO()
    w=csv.DictWriter(output,list(out[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(out)
    return output.getvalue(),normalize(dict(groups=summary,totals=totals,peak=limits))
if __name__=='__main__':
    assert __debug__
    table,info=effects()
    write('effects.csv',table)
    print(info['totals'],info['peak'])
