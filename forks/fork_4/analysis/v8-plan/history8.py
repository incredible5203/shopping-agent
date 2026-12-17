"""Observe only completed decisions inside recorded request prefixes, with no external calls."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import capacity as c
HERE=c.HERE.parent/'v7-plan'
api=runpy.run_path(str(HERE/'ranking/controls.py'))
p=api['p']

def review(path,paid,arm):
    a=p.tape.load(path)
    act=a.Runtime.act
    run=p.tape.run
    rows=[]
    def record(*args):
        rows.append(Counter())
        return run(*args)
    def observe(q,tool,args):
        paid=tool==q.buy_tool and q.is_buy(tool,args)
        result=act(q,tool,args)
        if paid and result is not None:
            rows[-1]['purchases_sent']+=1
            if not result.get('finished'):
                rows[-1]['nonterminal_purchase']+=1
        if getattr(q,'hold_exit',False):
            rows[-1]['hold_seen']=1
        if getattr(q,'retry_at',None):
            rows[-1]['retry_marker']=1
        return result
    with patch.object(a.Runtime,'act',observe),patch.object(p.tape,'run',record):
        report=p.replay(paid,a,arm)
    assert len(rows)==74
    counts=sum(rows,Counter())
    counts.update(episodes_with_multiple_attempts=sum(r['purchases_sent']>1 for r in rows))
    return dict(**c.info(path.read_text()),**report,confirmed_before_stop=counts)

def proposal(src,arm):
    if arm=='base':
        return src
    if arm=='enum':
        return p.change(src,'enum')
    # A store can also use this enum for packaging. Restrict its interpretation to
    # a declared add/remove pair, without changing how cart receipts are applied.
    marker="off = self.edit_kind(cart,args)=='remove'"
    assert src.count(marker)==1
    extra=r"""
        if not off and args.get('change')=='discard' and set(args)=={'sku','qty','change'} and type(args['qty']) is int and args['qty']>0:
            op=spec.get('change') or {}
            off=bool(op.get('enum') in (['discard','plus'],['plus','discard']) and re.fullmatch(r'discard (?:removes?|subtracts?) (?:the )?(?:given|specified) number of units[.;] plus adds (?:that|the same) number of units[.]?',str(op.get('description','')),re.I))"""
    src=src.replace(marker,marker+extra)
    return p.old.change(src,arm) if arm!='operation' else src

def decisions(path):
    a=p.tape.load(path)
    first=p.old.seeded(a)
    second=[dict(field=g,case=k,**api['run'](a,g,k)) for g in ('category','department') for k in api['CASES']]
    return {'original':first,'supplement':second}

def compare(path,base):
    measured=decisions(path)
    report={}
    for group,rows in measured.items():
        pairs=list(zip(base[group],rows,strict=True))
        def labels(test):
            return [x['field']+'/'+x['case'] for b,x in pairs if test(b,x)]
        report[group]=dict(n=len(rows),correct=sum(x['correct'] for x in rows),
            gains=labels(lambda b,x:x['correct'] and not b['correct']),
            losses=labels(lambda b,x:b['correct'] and not x['correct']),
            changed=labels(lambda b,x:b!=x),partial_veto=labels(lambda b,x:len(x['held'])==1))
    return report

def run(paid,include_trial):
    paths={'v7':c.FORK/'agent_v7.py','base':c.FORK/'dist/agent.py'}
    assert paths['v7'].read_text()==c.control() and paths['base'].read_text()==c.reduced()
    for arm in ('enum','operation','price','evidence'):
        path=c.LAB/('proposal-'+arm+'.py')
        text=c.adjust(proposal(c.control(),arm),2)
        assert len(text.encode())<900000
        path.write_text(text)
        paths[arm]=path
    if include_trial:
        paths['trial']=c.LAB/'trial.py'
        assert c.info(paths['trial'].read_text())['sha256']==c.read(c.HERE/'trial.json')['sha256']
    baseline=decisions(paths['v7'])
    output={}
    for arm,path in paths.items():
        summary=compare(path,baseline)
        outcome=review(path,paid,'v6' if arm in ('base','v7') else arm)
        if arm=='v7':
            ref=outcome
        if arm in ('base','trial'):
            assert all(outcome[k]==ref[k] for k in ('examples','summary','confirmed_before_stop'))
            assert all(not x['changed'] for x in summary.values())
        output[arm]=dict(decisions=summary,**outcome)
        print(arm,dict(outcome['summary']),file=sys.stderr,flush=True)
    return output

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(),'--trial' in sys.argv),indent=2,sort_keys=True))
