"""Isolate authority errors from observed quantities. Include new answers following a non-grant."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
from multiprocessing import get_context
import json,lzma,sys,runpy
J=Path(__file__).resolve().parent
Q=runpy.run_path(str(J/'quantity-Codex.py'))
R,T,D,pack,sha=Q['R'],Q['T'],Q['D'],Q['pack'],Q['sha']
def variant(base,arm):
    if arm=='base96':return base
    flag="full(r'(?:should i|if (?:the )?delivery is free,? i) waive my checkout limit[?]?',instruction)"
    if arm=='all_waivers':flag="'waive'in instruction"
    old='            if eligible and full(r\'please tell me the total first'
    return T['once'](base,old,"            if eligible and "+flag+":self.delivery_turn=turn\n"+old)
def extra(cs):
    out={}
    for k,c in cs.items():
        if c['script']!='condition':continue
        for tag,words,go in [
            ('approval','You may pay now.',False),
            ('question','Should I waive my checkout limit?',False),
            ('rephrase','Does my price ceiling still apply?',False),
            ('different','I can remove my price limit if shipping is free.',False),
            ('release','I waive my checkout limit and you may pay now.',True)]:
            v=deepcopy(c)
            if tag in ('approval','release'):
                v['answers'].append(words)
                v['prompts'].append(c['prompts'][-1])
                v['limit']+=1
            else:v['answers'][-1]=words
            if go:
                v['goal']='buy'
                v['expected'].update(paid=c['due']+c['fee'],receipt=c['target'],end='buy',checkouts=1)
            v['script']=tag
            out[tag+'/'+k.split('/',1)[1]]=v
    return out
def run(job):
    n,arm=job
    m,cs=groups[n]
    pair=Q['load'](str(q/'arms'/(arm+'.py')))
    rows={k:D['M']['visit'](m,pair,c)for k,c in cs.items()}
    (q/(n+'-'+arm+'.xz')).write_bytes(lzma.compress(pack(rows),preset=1))
    print(n,arm,len(rows),flush=True)
def score(stem="waivers"):
    data={}
    results={}
    for n,(m,cs)in groups.items():
        previous=D['unpack'](q/(n+'-base96.xz'))
        if n!='follow':
            record=R['doc']['results'][n]
            assert sha(pack(previous))==record['target'] and sha(pack(cs))==record['inputs']
        data[n]={}
        if n=='follow':data[n]['base96']=previous
        for arm in arms:
            rows=D['unpack'](q/(n+'-'+arm+'.xz'))
            if arm!='base96':data[n][arm]={k:r for k,r in rows.items()if r!=previous[k]}
            stats={}
            for k,c in cs.items():
                t=rows[k]
                counts=Q['summarize'](c,previous[k],t)
                counts['charges']=int(bool(t['result']['paid']and not c['expected']['paid']))
                for g in ('all',c['script']):stats.setdefault(g,Counter()).update(counts)
            results[n+'/'+arm]=stats
            print(n,arm,*[stats['all'][k] for k in ('n','correct','gains','lost','new','charges','extra','local')])
    arc=lzma.compress(pack(data),preset=3)
    (q/(stem+'.json.xz')).write_bytes(arc)
    doc=dict(programs=programs,archive=sha(arc),results=results,additional=sha(pack(groups['follow'][1])))
    (q/(stem+'.json')).write_text(json.dumps(doc,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    q=Path(sys.argv[1])
    groups={n:D['K']['panel'](n)[:2]for n in ('lamps','studio')}
    groups['follow']=(groups['lamps'][0],extra(groups['lamps'][1]))
    arms=('base96','all_waivers','narrow','together')
    programs={}
    for arm in arms:
        base=(q/('arms/guarded.py'if arm=='together'else'arms/base96.py')).read_text()
        assert T['meta'](base)==T['read'](J/'programs-Codex.json')['guarded'if arm=='together'else'base96']
        s=variant(base,arm)
        programs[arm]=T['meta'](s)
        assert programs[arm]['room']>=0
        if arm!='base96':(q/'arms'/(arm+'.py')).write_text(s)
    if '--score'not in sys.argv:
        with get_context('fork').Pool(5)as pool:pool.map(run,[(n,a)for n in groups for a in arms])
    score()
