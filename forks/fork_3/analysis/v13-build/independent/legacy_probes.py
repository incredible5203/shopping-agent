"""Replay the five interrupted public readers, preserving their original run functions.

Use python3 -I -B legacy_probes.py [V12_AGENT.py PIN_AGENT.py]. Only local mock stores.
"""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ANALYSIS=HERE.parents[1]
PROBES=ANALYSIS/'v7-build/probes'
FIXTURE=ANALYSIS/'v4-build/guard_fixtures_v4.py'
PINS={
    'approval-Codex-on-v6.py':'2ed512d73e98103ba31a14813fc29c21bcfbb09119c09da2e82e3743922cab17',
    'plan-probes-Codex-on-v6.py':'9e7dfa855bcdc1f35a209ce7ed3bbb8b1a75fcd75fcd0d5d9eb9d25d5a5300de',
    'approval-v6review-on-v7.py':'21e2feec1a44701d1b550f796ec534bebcdc5067db7f49b72f311b9b321df714',
    'gate-v4review-on-v6.py':'2349a64f257a837a8259524095045542b9c0dd3ae8e60b162e96fa7335170302',
    'gate-native-v4review-on-v6.py':'e8480e432421b3de6a4f357220b7caf751629a16ee98b7346100ff1279e3996e',
}
FIXTURE_PINS={FIXTURE:'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
              ANALYSIS/'v3-build/guard_fixtures_v3.py':'925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47'}
V12='9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3'
PIN='2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc'
APPROVAL,PLAN,REVIEW,GATE,NATIVE=PINS
TERMINAL={APPROVAL:89, REVIEW:91, GATE:61, NATIVE:71}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def declarations(name):
    """Import original definitions, excluding old version loaders and top-level runs."""
    path=PROBES/name
    source=path.read_text()
    tree=ast.parse(source,filename=str(path))
    keep=[]
    for node in tree.body:
        if isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef)):
            keep.append(node)
        if isinstance(node,ast.Assign) and name!=PLAN:
            if ast.unparse(node.targets[0]) not in ('arms','V3'):
                keep.append(node)
    namespace={'__file__':str(path)}
    exec(compile(ast.Module(keep,[]),str(path),'exec'),namespace)
    # Pull the native matrix and the plan's iteration values from the original reader.
    loops={ast.unparse(n.target):n for n in ast.walk(tree) if isinstance(n,ast.For)}
    return namespace,loops


def observation(fn,*args,**kwargs):
    """Save exit locals from one public trial. No change to decisions or assertions."""
    state={}
    stock_proof=[]
    def watch(frame,event,arg):
        if event=='return' and frame.f_code is fn.__code__:
            state.update(frame.f_locals)
        if event=='return' and frame.f_code.co_name=='approval_proof':
            local=frame.f_locals
            if len(local.get('shown',[]))==2 and local.get('asks'):
                stock_proof.append(dict(line=frame.f_lineno,result=arg,asks=list(local['asks']),
                                        steps=local['shown'],unproved=local['unproven']))
    previous=sys.getprofile()
    sys.setprofile(watch)
    result=None
    failure=None
    try:
        result=fn(*args,**kwargs)
    except AssertionError as error:
        tb=error.__traceback__
        while tb.tb_next:
            tb=tb.tb_next
        name=Path(tb.tb_frame.f_code.co_filename).name
        if tb.tb_frame.f_code is not fn.__code__ or TERMINAL.get(name)!=tb.tb_lineno:
            raise
        failure=f'{name}:{tb.tb_lineno}'
    finally:
        sys.setprofile(previous)
    if 'dialogue' in state:
        dialogue=state['dialogue']
        actions=state.get('store',state.get('store_actions'))
        assert [x['tool_call']['name'] for x in dialogue]==actions
    else:
        dialogue=state['s'].dialogue
        actions=state['router'].actions
    wire=[x['tool_call']['name'] for x in dialogue]
    assert wire==actions
    terminal=[op for op in actions if op in ('order','decline')]
    assert len(terminal)<=1
    finished=bool(dialogue and dialogue[-1]['environment_result']['finished'])
    assert bool(terminal)==finished
    if failure:
        assert not finished
    # When the old forced-ending assertion fired, check the later setup invariants too.
    if 'shopper' in state:
        assert state['shopper']==state['replies'] and state['cart']=={fn.__globals__['SKU']:1}
        assert actions.count('set_quantity')==1
    if 'responses' in state:
        assert state['replies']==state['responses'] and state['actual']=={fn.__globals__['SKU']:1}
        assert actions.count('set_quantity')==1
    row=dict(actions=actions,end=terminal[0] if terminal else 'open')
    if failure:
        row['forced_terminal_assertion']=failure
    questions=[(json.loads(x['tool_call']['arguments'])['words'], x['environment_result']['observation'])
               for x in dialogue if x['tool_call']['name']=='ask']
    if questions:
        row['questions']=questions
    if 'bought' in state:
        row['bought']=state['bought']
    if 'approved' in state and fn.__name__=='in_gate':
        row['approved']=state['approved']
    if 'verify_stock' in actions:
        row['stock_responses']=[x['environment_result']['observation'] for x in dialogue
                                if x['tool_call']['name']=='verify_stock']
        row['stock_proof']=stock_proof
    if 's' in state:
        row['cart']=state['s'].cart_lines
    elif 'cart' in state or 'actual' in state:
        row['cart']=state.get('cart',state.get('actual'))
    else:
        assert actions[0]=='set_quantity' and actions.count('set_quantity')==1
        lines=dialogue[0]['environment_result']['observation']['lines']
        row['cart']={line['sku']:line['qty'] for line in lines}
    if result and 'count_fixes' in result:
        row['fixes']=result['count_fixes']
    return row


def replay(path):
    previous=sys.argv
    try:
        sys.argv=[str(FIXTURE),str(path)]
        f=runpy.run_path(str(FIXTURE),run_name='fixture')
    finally:
        sys.argv=previous
    out={k:{} for k in PINS}
    first,_=declarations(APPROVAL)
    for label,answers,stock in first['cases']:
        out[APPROVAL][label]=observation(first['run'],f,answers,stock)
    review,_=declarations(REVIEW)
    for label,replies,proof,options in review['cases']:
        out[REVIEW][label]=observation(review['run'],f,replies,proof,**options)
    gate,_=declarations(GATE)
    for label,kwargs in gate['cases'].items():
        out[GATE][label]=observation(gate['run'],f,**kwargs)
    native,loops=declarations(NATIVE)
    for approved,steps,retry in ast.literal_eval(loops['(approved, steps, retry)'].iter):
        label=f'{"yes" if approved else "no"} / {steps} / {retry}'
        out[NATIVE][label]=observation(native['run'],f,approved,steps,retry)
    plan,loops=declarations(PLAN)
    plan['f']=f
    for count in ast.literal_eval(loops['count'].iter):
        out[PLAN][f'held {count}']=observation(plan['recorded_count'],count)
    for field in ast.literal_eval(loops['field'].iter):
        # The receipt-only cases have no checkout. Evaluate their original two assignments.
        body=loops['field'].body
        assert len(body)==3 and all(isinstance(n,ast.Assign) for n in body[:2])
        plan['field']=field
        exec(compile(ast.Module(body[:2],[]),str(PROBES/PLAN),'exec'),plan)
        out[PLAN][f'receipt {field}']=dict(end='receipt',taken=plan['old'])
    for key in ast.literal_eval(loops['key'].iter):
        out[PLAN][f'first reply {key}']=observation(first['run'],f,[first[key]],False)
    for change in ast.literal_eval(loops['change'].iter):
        out[PLAN][f'gate change {change}']=observation(plan['in_gate'],change)
    assert [len(out[k]) for k in PINS]==[7,10,21,9,4]
    return out


def compare(before,after):
    pairs={}
    for panel in PINS:
        assert list(before[panel])==list(after[panel])
        rows=[]
        for name,a in before[panel].items():
            b=after[panel][name]
            rows.append(dict(case=name,v12=a,pin={k:b.get(k) for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)}))
        summary=dict(cases=len(rows),transitions=dict(Counter(
            a['end']+' -> '+after[panel][n]['end'] for n,a in before[panel].items())))
        summary['forced_terminal_assertions']=[sum(bool(x.get('forced_terminal_assertion')) for x in data[panel].values())
                                               for data in (before,after)]
        pairs[panel]=dict(summary=summary,rows=rows)
        print(panel,summary)
    return pairs


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser=argparse.ArgumentParser()
    parser.add_argument('v12',type=Path,nargs='?',default=Path('/work/_tensor/oro/local-runs/fork3-v12-2026-12-16/checkout/agent.py'))
    parser.add_argument('pin',type=Path,nargs='?',default=Path('/tmp/oro-f3v13/pin/agent.py'))
    args=parser.parse_args()
    pinned={args.v12:V12,args.pin:PIN,**FIXTURE_PINS,**{PROBES/k:v for k,v in PINS.items()}}
    assert all(digest(path)==sha for path,sha in pinned.items())
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir=work
        pairs=compare(replay(args.v12.resolve()),replay(args.pin.resolve()))
    assert all(digest(path)==sha for path,sha in pinned.items())
    result=dict(v12=V12,pin=PIN,readers=PINS,fixtures={p.name:v for p,v in FIXTURE_PINS.items()},
                diagnostic_sha256=digest(Path(__file__)),
                format='pin contains only fields changed from v12; assertion counts are [v12, pin].',
                panels=pairs)
    (HERE/'legacy_probes.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
