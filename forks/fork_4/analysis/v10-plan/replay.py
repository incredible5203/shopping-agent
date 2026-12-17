"""Run earlier v9 controls and compare first reachable differences, resource use and billing."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate10 as v
from anatomy10 import ARM, PIN
from probes import d, RECEIPTS
import economy
import holds
import late


def prior(name):
    return v.c.read(v.HERE.parent/'v9-build/out'/(name+'.json'))


def regression():
    with patch.object(d,'v',v), patch.object(late,'v',v):
        matrix=d.run([ARM])
        shifted=late.run(['base',ARM])
    previous=prior('execution-source')
    for arm in ('base',ARM):
        matrix[arm].pop('examples')
        shifted[arm].pop('example')
        assert shifted[arm]['digest']==previous['late']['UPWCGH']['digest']
        assert not shifted[arm]['stopped'] and not shifted[arm]['lost_guards']
        for key,row in matrix[arm]['groups'].items():
            old=previous['matrix']['UPWCGH']['groups'][key]
            assert row['observations']==old['observations'] and row['requests']==old['requests']
            assert row['required_repeats']==old['required_repeats']
            assert not any(row[k] for k in ('required_lost','prior_completion_lost','invited_lost',
                'prior_payment_prefix_changes','requests_increased','new_adverse_repeat','new_initial_payment'))
            assert not row.get('ungraded_changes')
    assert matrix['base']['digest']==previous['matrix']['UPWCGH']['digest']
    assert [matrix[ARM]['groups'][key]['prevented'] for key in ('entry','refresh','clock')]==[0,6,0]
    with patch.object(holds,'v',v),patch.multiple(holds.anatomy9,ARM=ARM,PIN=PIN):
        old=holds.run()
    for key in ('episodes','held','digest','finished','bills'):
        assert old[key]==previous['holds'][key]
    schedule=economy.exercise({'base':v.write('base'), ARM:v.write(ARM)})
    for row in schedule.values():
        assert row['digest']==previous['schedule']['digest'] and row['pending']==previous['schedule']['pending']
    return dict(matrix=matrix, late=shifted, previous_holds=old, schedule=schedule[ARM])


def new_holds():
    agent=d.f.load(v.write(ARM))
    assert agent.source_digest==PIN
    answers={'compound_ban':'all','direct_stop':'direct','acknowledge':'exit','invited':'invited','poll':'poll'}
    cases={name:('standard',RECEIPTS[tag]) for name,tag in answers.items()}
    bills={}
    traces={}
    evaluate=d.f.Shop.evaluate
    for shape in ('ordinary','missing','text_step'):
        def launch(shop,*args,**kwargs):
            respond=shop.respond
            def change(path,body):
                result=respond(path,body)
                if path=='/environment/call' and len(shop.steps)==3:
                    if shape=='missing':
                        result.data.pop('step',None)
                    if shape=='text_step':
                        result.data['step']='3'
                return result
            with patch.object(shop,'respond',change):
                return evaluate(shop,*args,**kwargs)
        with patch.object(d.f.Shop,'evaluate',launch),patch.multiple(holds,CASES=cases,HOLDS={'compound_ban','direct_stop'}):
            for name in answers:
                for n in (4,8):
                    for mode in ('normal','disabled','spent'):
                        key=f'{shape}/{name}/{n}/{mode}'
                        row,q=holds.check(agent,name,n,mode)
                        traces[key]=row
                        if row['held'] and n==8 and mode=='normal':
                            bills[key]=economy.ticket(agent,q)
    assert len(bills)==6 and len(traces)==90
    return dict(episodes=len(traces), held=sum(r['held'] for r in traces.values()),
                finished=sum(r['finished'] for r in traces.values()),
                later_calls_held=sum(r['later'] for r in traces.values() if r['held']),
                bills=bills, digest=d.digest(traces))


if __name__=='__main__':
    print(json.dumps(dict(sha256=PIN, new=new_holds(), retained=regression()),sort_keys=True,indent=2))
