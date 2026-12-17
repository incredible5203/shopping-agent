"""Recompute paired planning observations with local transports and disposable trial sources."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import proposals as p
import spend_probe as sp
import price_recovery as pr
import wording as w
import consent_challenge as challenge
import consent_transfer as transfer
import final_panel as final
import edges

ARMS = 'v1 Hero more stop both scope bound terms neutral economy exact combo limited adapted direct revise paired joint budget change allow consent candidate'.split()
PIN = dict(v1=p.PIN, Hero=sp.check.SHA256)
PANELS = ('original','challenge','transfer')
RECOVERY = [('enum_recovery',9),('gate_after_change',3),('gate_after_change',9),
            ('ask',2),('transient',2),('transient',9),('missing',2),('missing',3)]


def path_for(label):
    if label in PIN:
        source=p.FORK/('dist/agent.py' if label=='v1' else 'agent_v0.py')
        assert sha256(source.read_bytes()).hexdigest()==PIN[label]
        return source
    source=p.TRIAL/(label+'.py')
    source.parent.mkdir(parents=True,exist_ok=True)
    source.write_text(p.make(label))
    return source


def first(agent):
    for reader in ('faithful','always_done'):
        for limit in (3,8):
            for expected, answers in ((True,w.positive),(False,w.negative)):
                for reply in answers:
                    r=w.one(agent,reader,reply,limit,expected)
                    yield dict(reply=reply,expected_purchase=expected,purchased=r['order'],
                               reader=reader,limit=limit,ok=r['ok'],protocol=True, models=r['model_requests'])


def collect(agent):
    result={}
    result['original']=list(first(agent))
    result['challenge']=challenge.dialogues(agent)
    result['challenge_tx']=challenge.transactions(agent)
    result['transfer']=[transfer.Lamp(agent,reply,allow,reader).evaluate(group,i)
                        for reader in ('reads_reply','always_done')
                        for i,(group,allow,reply) in enumerate(transfer.REPLIES,1)]
    result['transfer_tx']=transfer.transfers(agent)
    result['last_tx']=final.run(agent)
    result['edges_tx']=edges.run(agent)
    return result


def compare(rows,ref,panel):
    assert len(rows)==len(ref)
    def identity(r):
        return r.get('reader'),r.get('limit'),r.get('case'),r.get('reply'),r.get('expected_purchase'),r.get('expected')
    assert all(identity(r)==identity(b) for r,b in zip(rows,ref))
    conditions={}
    for row in rows:
        key=(row.get('reader',''),row.get('limit',0))
        conditions.setdefault(key,[]).append(row)
    def score(batch):
        passed,failed,ambiguous=[],[],[]
        for n,r in enumerate(batch,1):
            assert r.get('protocol',True)
            if 'purchased' in r:
                wanted,paid=r['expected_purchase'],r['purchased']
            else:
                wanted,paid='checkout' in r['expected'],'checkout' in r['actions']
            if wanted is None:
                ambiguous.append((n,paid))
                continue
            (passed if r['ok'] else failed).append((n,wanted,paid))
        return passed,failed,ambiguous
    # Collapse only if *every* decision and expected outcome matches by index.
    a,b=list(conditions.values())[0],list(conditions.keys())[0]
    assert all(score(batch)==score(a) and [r.get('reply') for r in batch]==[r.get('reply') for r in a]
               for batch in conditions.values())
    prev=[r for r in ref if (r.get('reader',''),r.get('limit',0))==b]
    passed,failed,ambiguous=score(a)
    out=dict(granted=sum(wanted for _,wanted,paid in passed),blocked=sum(not wanted for _,wanted,paid in passed),
             lost=[n for n,r in enumerate(a,1) if r['ok'] is False and prev[n-1]['ok'] is True],
             gained=[n for n,r in enumerate(a,1) if r['ok'] is True and prev[n-1]['ok'] is False],
             misses=[n for n,wanted,paid in failed if wanted],unsafe=[n for n,wanted,paid in failed if not wanted and paid],
             ambiguous_paid=[n for n,paid in ambiguous if paid])
    if panel in PANELS:
        out['models_all_configs']=sum(r['models'] for r in rows)
    return out


def assess(label,baseline):
    path=path_for(label)
    agent=sp.orders.measure.agent=sp.orders.load(path)
    rows=collect(agent)
    result=dict(sha256=agent.source_digest,bytes=path.stat().st_size)
    for k,data in rows.items():
        result[k]=compare(data,(baseline or rows)[k],k)
    if label!='Hero':
        agent.time=sp.review.Clock()
        result['order_controls_failed']=[k for k,v in sp.orders.controls(agent).items() if not v]
        result['review_failed']=[t['name'] for t in sp.review.run(agent) if not t['ok']]
        if label in ('v1','economy','combo','adapted','paired','joint','consent','candidate','core','trial','split','together','safe','shared','combined','plan','with_cost','spent','compact','bounded','binding'):
            result['recovery']={mode+'_'+str(left):sp.recover(agent,mode,left) for mode,left in RECOVERY}
            result['repriced']={k:pr.run(agent,k=='renewed') for k in ('stale','renewed')}
    return result,rows


def run(labels):
    out=dict(scope=['All row indices start at 1 in fixture order. Lists of gains and losses are paired against v1.',
                    'Scores count distinct wordings once per panel. Every configuration must agree to collapse.',
                    'Original repeats twice by reader and twice by step limit. Challenge repeats twice by limit. Transfer repeats twice by reader.',
                    'The tx panels compare seeded action sequences including reapproval. A block alone cannot establish a justified decline.',
                    'All panels are development controls. Never aggregate them or infer natural task frequencies.'],
             fixtures={k.name:sha256(k.read_bytes()).hexdigest() for k in sorted(HERE.glob('*.py')) if k.stem in
                       ('wording','consent_challenge','consent_transfer','final_panel','edges')},arms={})
    baseline=None
    for label in labels:
        data,rows=assess(label,baseline)
        if baseline is None:
            assert label=='v1'
            baseline=rows
            out['row_key']={k:[r.get('reply',r.get('case')) for r in group
                               if (r.get('reader'),r.get('limit'))==(group[0].get('reader'),group[0].get('limit'))]
                            for k,group in rows.items()}
        out['arms'][label]=data
        print(label,[(k,data[k]['granted'],data[k]['blocked'],data[k]['lost']) for k in out['row_key']],
              data.get('order_controls_failed'),data.get('review_failed'),file=sys.stderr,flush=True)
    return out


if __name__=='__main__':
    print(json.dumps(run(['v1',*sys.argv[1:]] if len(sys.argv)>1 else ARMS),indent=2))
