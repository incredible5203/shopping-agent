"""Follow responses and the stored requirements across the six newly wrong orders and a matched success."""
from pathlib import Path
import runpy,sys,json
def run(q):
    c=runpy.run_path('forks/fork_2/analysis/v74-plan/pack-Codex.py')
    h=c['h']
    c['use']('paired')
    m=h.load()
    changes=json.loads((q/'paired.json').read_bytes())['delta']
    data={}
    for k,row in changes.items():
        if row['final']['decision']!='order' or (row['grade']and k!='R59-03-tight-messages/good_choose'):continue
        sid=row['scenario']
        case=h.ALL[sid]
        r=h.run(sid,row['stub'],mod=m)
        assert r['testable']and not r['_err']and r['final']==row['final'] and r['grade']==row['grade']
        assert [[x['tool'],x['args']]for x in r['_bus'].sess.log]==row['acts']
        ep=r['_ep']
        chosen=[x for x in case['catalog']if x['key']in r['final']['lines']and x['category']=='Smartphones']
        assert len(chosen)==1
        need,=[f['value']for line in case['requirements']['lines']for f in line['conditions']if f['attr']=='screen type']
        data[k]=dict(words=ep.shopper_words,needs=[i.told for i in ep.items],required=need,observed=chosen[0]['attributes']['screen type'])
        m._instances.clear()
    return data
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1]).parent),sort_keys=True))
