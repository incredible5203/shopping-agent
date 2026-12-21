"""Fresh, local branch tests for one item ledger across notice and reply channels.

A fake reader supplies one structured interpretation at a time, including
specified mistakes. No previously recorded prompt or output is replayed.
Run with v85 followed by the disposable sources to contrast.
"""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch


def offline(*args, **kwargs):
    raise AssertionError('No external call expected')


class Proxy:
    def __init__(self, *args, **kwargs):
        pass
    post_verbose = offline


FIXTURES = [
    ('height', 'bookshelf', '5', '12', 'cm'),
    ('width', 'cabinet', '2.5', '20', 'mm'),
    ('depth', 'suitcase', '1', '3.2', 'm'),
    ('length', 'runner', '18', '34', 'cm'),
    ('weight', 'racket', '230', '290', 'g'),
    ('volume', 'bottle', '200', '450', 'ml'),
]
OPS = [('at most', 'no more than'), ('no more than', 'at most'),
       ('at least', 'no less than'), ('no less than', 'at least')]


def state(loom, name, pos, needs):
    items = [dict(name=name, shelf=name, quantity=1, musts=list(needs))]
    if pos == 2:
        items.insert(0,dict(name='holder', shelf='holders', quantity=2, musts=list(needs)))
    a = loom(dict(environment=dict(binding={},policy_view=dict(
        query=f'Buy a {name}. Do not pay.' if pos==1 else f'Buy two holders and a {name}. Do not pay.', tools=[], max_steps=70))))
    a.env.call = a.models.send = a.ask = offline
    a.ask_brief = lambda: dict(items=items,roles={})
    a.read_request()
    assert a.mandate in ('hold','') and not a.budget
    a.initial_mandate=a.mandate
    assert a.needs_now() == [(i,n) for i in range(1,pos+1) for n in needs]
    return a


def checkpoint(a, pos, initial):
    assert a.mandate==a.initial_mandate and not a.budget and not a.calls and not a.msg_used
    assert not a.step and not a.cart_ids() and not a.unavailable
    assert len(a.items)==pos and a.item(pos).qty==1
    if pos==2:
        assert a.item(1).qty==2 and a.item(1).musts==initial
        assert not a.item(1).dropped and not a.item(1).told
    active = [v for i,v in a.needs_now() if i==pos]
    assert all(v in a.ledger() for v in active)
    assert a.approval_context()[2]==tuple(sorted(a.needs_now()))
    assert a.check_key([]).endswith('#'+str(a.version))
    return active


def observe(a, pos, text, drop=(), add=(), raw=None):
    asked=[]
    def reader(tag, prompt, *other):
        assert tag=='note' and prompt.endswith(text)
        asked.append(tag)
        return {'kind':'change','drop':[dict(item=pos if raw is None else raw,need=x) for x in drop],
                'add':[dict(item=pos,need=x) for x in add]}
    a.ask=reader
    a.observe('status', {'alerts':[text]})
    assert asked==['note']


def contrast(loom, spec, pos, direction, reverse, family):
    prop,name,low,high,unit=spec
    given,alias=OPS[direction]
    value,other=(high,low) if direction<2 else (low,high)
    mate='at least' if direction<2 else 'at most'
    target=f'{prop}: {given} {value} {unit}'
    repeat=f'{prop}: {alias} {value} {unit}'
    sibling=f'{prop}: {mate} {other} {unit}'
    extra='finish: ivory'
    fresh=repeat
    new=''
    raw=None
    if family=='third_wording':
        new=f'{prop}: {"maximum" if direction<2 else "minimum"} {value} {unit}'
    if family=='exact_live':
        new=repeat
    if family=='other_value':
        fresh=repeat.replace(' '+value+' ',' 61 ')
        new=f'{prop}: {"maximum" if direction<2 else "minimum"} 61 {unit}'
    if family=='other_unit':
        fresh=repeat.removesuffix(unit)+'in'
        new=f'{prop}: {"maximum" if direction<2 else "minimum"} {value} in'
    if family=='strict':
        fresh=f'{prop}: {"under" if direction<2 else "over"} {value} {unit}'
        new=f'{prop}: {"less" if direction<2 else "more"} than {value} {unit}'
    if family=='other_item_type':
        raw=str(pos)
    if family=='other_property':
        fresh=extra
    if family=='opposite':
        fresh=sibling
    initial=[target,extra] if new else [target,sibling,extra]
    if reverse:
        initial.reverse()
    a=state(loom,name,pos,initial)
    observe(a,pos,'Withdraw this specific limit from the order please.',drop=[target])
    active=set(initial)-{target}
    assert set(checkpoint(a,pos,initial))==active
    if new:
        observe(a,pos,'Now add the following new condition instead.',add=[new])
        active.add(new)
        assert set(checkpoint(a,pos,initial))==active
    version=a.version
    text=f'Please withdraw the specific condition {fresh} from this item.'
    if family=='literal':
        text=['Drop the requirement ', 'Please remove ', 'Withdraw my limit ', 'Forget the condition '][direction]+fresh+'.'
    if family=='mentions_both':
        text=f'Keep {repeat} withdrawn and now remove {sibling} as well.'
    if family=='contradictory_reader':
        text=f'Remove only the requirement {sibling} from this item.'
    if family=='restated':
        text='I am restating this withdrawal in other words.'
    if family=='whole_property':
        a.take_changes({'drop':[dict(item=pos,property=prop)]},[])
        active={extra}
    elif family=='whole_free':
        a.take_changes({'free':[dict(item=pos,property=prop)]},[])
        active={extra}
    else:
        observe(a,pos,text,drop=[fresh],raw=raw)
        if new:
            active.remove(new)
        if family in ('opposite','other_property'):
            active.remove(fresh)
        if family in ('contradictory_reader','mentions_both'):
            active.remove(sibling)
    observed=checkpoint(a,pos,initial)
    if family in ('restated','literal') and sibling in observed:
        assert a.version==version and a.item(pos).dropped==[target]
        assert any(target in line and sibling in line for line in a.changes_in_force())
        observe(a,pos,'Please also reinstate the original limit now.',add=[target])
        active.add(target)
        observed=checkpoint(a,pos,initial)
        assert a.version==version+1 and not a.item(pos).dropped
        assert not a.changes_in_force()
    return sorted(observed)==sorted(active)


def replies(loom, pos, source, family):
    target='height: at most 12 cm'
    low='height: at least 5 cm'
    initial=[low,target] if source=='request' else [low]
    a=state(loom,'rack',pos,initial)
    if source=='told':
        observe(a,pos,'Please add the original upper height limit now.',add=[target])
    observe(a,pos,'I no longer require that upper height limit.',drop=[target])
    assert checkpoint(a,pos,initial)==[low]
    version=a.version
    told=[]
    entry=dict(item=pos,need=target)
    sentences={
        'again':'I need height: at most 12 cm again.',
        'negative':'I do not want height: at most 12 cm reinstated.',
        'historical':'The old height was at most 12 cm. I no longer need it.',
        'conditional':'If I later ask for it, use height: at most 12 cm.',
        'other_item':'I need height: at most 12 cm for the other product.',
    }
    if family=='proposal':
        # The gate and synthetic SKU-choice sites use this same interface.
        a.take_heard({'needs':[entry]},told)
    else:
        a.set_lanes({i:['height'] for i in a.item_numbers()})
        batch=[(pos,'Which height would you like?',sentences[family])]
        asked=[]
        def reader(tag,prompt,*other):
            asked.append(tag)
            assert tag=='hear' and sentences[family] in prompt
            return {'needs':[dict(entry)]}
        a.ask=reader
        a.finish_ask(pos,['height'],False,batch,told)
        a.interview_summary(told,batch,'','')
        assert asked==['hear']
        assert a.version==version+bool(told)
        assert a.lane_found[pos]==int(bool(told))
    active=checkpoint(a,pos,initial)
    assert target in a.item(pos).told
    assert (target in a.item(pos).dropped)==(target not in active)
    return dict(correct=(target in active)==(family=='again'), duplicates=active.count(target)>1,
                silent=target in active and not told,
                reported_inactive=bool(told) and target not in active)


def evaluate(loom):
    trials={}
    for spec in FIXTURES:
        for i in (1,2):
            for d in range(4):
                for family in ['literal','restated','third_wording','exact_live','other_value','other_unit',
                               'strict','other_property','opposite','whole_property','whole_free',
                               'contradictory_reader','mentions_both','other_item_type']:
                    key=(family,spec[0],i,d)
                    trials[key]=contrast(loom,spec,i,d,(i+d)%2==0,family)
    answers={}
    for pos in (1,2):
        for source in ('request','told'):
            for family in ('again','negative','historical','conditional','proposal','other_item'):
                if family=='other_item' and pos==1:
                    continue
                answers[(family,pos,source)]=replies(loom,pos,source,family)
    return trials,answers


if __name__=='__main__':
    assert __debug__ and len(sys.argv)>1
    proxy=types.ModuleType('src.agent.proxy_client')
    proxy.ProxyClient=Proxy
    control=None
    with patch.dict(sys.modules,{'src.agent.proxy_client':proxy}):
        for filename in sys.argv[1:]:
            trials,answers=evaluate(runpy.run_path(filename)['Loom'])
            if control is None:
                control=trials
            print(Path(filename).name, json.dumps(dict(
                notice_and_property=len(trials), pass_by_group=Counter(k[0] for k,v in trials.items() if v),
                gains=Counter(k[0] for k,v in trials.items() if v and not control[k]),
                losses=Counter(k[0] for k,v in trials.items() if not v and control[k]),
                reply_and_proposal=len(answers),
                reinstated=sum(v['correct'] for k,v in answers.items() if k[0]=='again'),
                false_restorations=sum(not v['correct'] for k,v in answers.items() if k[0]!='again'),
                duplicates=sum(v['duplicates'] for v in answers.values()),
                silent=sum(v['silent'] for v in answers.values()),
                reported_inactive=sum(v['reported_inactive'] for v in answers.values())),sort_keys=True),flush=True)
