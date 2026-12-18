"""Repeat first-delivery experiments with four extra read tools. Exercise a first-delivery chain too."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import delivery19 as d
import chain19 as c


def eight(shop):
    check=shop.run.__globals__['check']
    run=shop.run
    def broader(q):
        main=q.a.agent_main
        def enter(world):
            tools=world['environment']['policy_view']['tools']
            assert len(tools)==4
            for role in ('list_departments','list_brands','list_colours','list_materials'):
                tools.append(check.tool(role))
            return main(world)
        with patch.object(q.a,'agent_main',enter):
            return run(q)
    return patch.object(shop,'run',broader)


def run():
    with eight(d.t.m.f.Shop),patch.dict(d.SHAPES,{'first':d.SHAPES['first']},clear=True):
        fees=d.run()
    original=c.s.Shop.respond
    def deliver(q,path,body):
        out=original(q,path,body)
        if path=='/environment/call':
            out.data['replayed']=False
        return out
    report={}
    with eight(c.s.Shop),patch.object(c.s.Shop,'respond',deliver):
        for arm in ('base',d.OLD,d.FULL):
            a=c.s.api['load'](d.v.write(arm))
            rows={}
            totals=c.Counter()
            if arm=='base':
                base=rows
            for tag in c.CASES:
                for cite in ((1,),(3,),(1,2,3)):
                    key=tag+'/'+''.join(map(str,cite))
                    r=rows[key]=c.one(a,(tag,6,cite))
                    b=base[key]
                    valid=r['valid']
                    totals.update(n=1,supported=valid and r['bought'],unsupported=not valid and r['bought'],
                        complete=r['complete'],edits=not valid and r['edit'],changed=r['wire']!=b['wire'],
                        lost=valid and b['bought'] and not r['bought'],gained=valid and not b['bought'] and r['bought'],
                        extra=max(0,r['calls']-b['calls']),saved=max(0,b['calls']-r['calls']))
            report[arm]=dict(totals=totals,rows=rows,**d.v.c.info(d.v.variant(arm)))
    return dict(receipts=fees,chains=report)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
