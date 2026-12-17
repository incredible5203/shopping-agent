"""Verify the proposed DJ bytes and every targeted trajectory, including earlier failures."""
import json
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import probe
import evaluate as e


def run(tmp,artifact=None):
    rows={}
    out={}
    for name in ('v3','A','G','M','MG','D','J','DJ'):
        path=artifact if artifact and name=='DJ' else e.write(tmp,name)
        assert path.read_text()==e.trial(name)
        a=probe.review.load(path)
        q,shop=probe.review.seed(a,[],messages=0,steps=3)
        if name[0] in ('M','D'):
            for value in ('cheapest','most',None,'least','cheapest'):
                q.brief['pick']=value
                assert q.cheapest==(value=='cheapest')
            if name[0]=='D':
                for scope in ('each','total',None,'each'):
                    q.brief['budget_scope']=scope
                    assert q.per_item==(scope=='each')
                del q.brief['budget_scope']
                assert not q.per_item
            del q.brief['pick']
            assert not q.cheapest and not shop.wire and not shop.model
        rows[name]=probe.extra(a)
        ref=rows['v3']
        data={k:probe.metrics(v,ref[k]) for k,v in rows[name].items()}
        out[name]=dict(sha256=a.source_digest,digest=e.digest(rows[name]),groups=data)
    assert rows['D']==rows['M']==rows['v3'] and rows['A']==rows['G']==rows['MG'] and rows['J']==rows['DJ']
    changed=[(g,k) for g,group in rows['MG'].items() for k,v in group.items() if v!=rows['DJ'][g][k]]
    assert sorted(changed)==[('seeded','A_color'),('seeded','B_color')]
    for g,k in changed:
        before=rows['MG'][g][k]
        assert before['granted'] and dict(before,granted=False)==rows['DJ'][g][k]
    out['DJ']['grant_removed_before_read']=sorted(k for _,k in changed)
    assert rows['v3']['prior_attempt']==rows['MG']['prior_attempt']
    for group in ('entry','seeded'):
        stats=out['DJ']['groups'][group]
        assert len(stats['gained'])==6
        assert not any(stats[k] for k in ('unsafe','lost','prior_success_changes','requests_up'))
    return out


if __name__=='__main__':
    e.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=e.TMP) as tmp:
        print(json.dumps(run(tmp,Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2,sort_keys=True))
