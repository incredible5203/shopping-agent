"""Finite native causal comparison against exact reviewed Git4ff bytes.

Every case constructs fresh worlds and evidence adapters. No runtime policy
ablation, preselected tool actions, network, practice or winner execution.
"""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUTPUT=HERE/(sys.argv[1]if len(sys.argv)>1 else'native-comparison.json')
sys.path[:0]=[str(ROOT/'tests'),str(ROOT.parents[1]/'public/oro')]
import pytest
import test_single_r12_remediation as R
from test_single_r10_remediation import money_case


def load(filename):
    path=ROOT/'implementations/single_precision'/filename
    spec=importlib.util.spec_from_file_location('r12_compare_'+filename.replace('.','_'),path)
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    return module


def record(module,case):
    with pytest.MonkeyPatch.context() as mp:
        for key in ['ORO_MINER_MODEL_PIN','INFERENCE_PROVIDER']:mp.delenv(key,raising=False)
        if case.startswith('money:'):
            key=case.split(':',1)[1]
            source,answer,price={
                'fresh-upper':('A 100 credits upper limit','At most 100 credits.',100),
                'composed-source':('An upper spending bound of 100 credits','My limit is 100 credits.',100),
                'polite':('My max is 100 credits','At most 100 credits, thanks!',100),
                'approx-new-bound':('My budget is around 100 credits','At most 120 credits.',110),
                'known-cap-wrong-value':('A 100 credits upper limit','At most 120 credits.',110),
                'independent-duty':('My max is 100 credits','At most 100 credits. Include a cable.',100),
            }[key]
            world,proxy,events=money_case(module,mp,source=source,response=answer,price=price)
        else:
            options={}
            if case.startswith('normal-limit:'):options['limit']=int(case.split(':')[1])
            if case in {'stockout-complete','stockout-local-trigger'}:options.update(mode='stockout',topk=case=='stockout-local-trigger')
            if case=='stockout-local-trigger':
                def transform(value,context):
                    if 'query' in context:value['fallbacks'][0]['trigger']={'kind':'selected_offer_loss','quote':context['query'][context['query'].index('If '):],'next_tier':1}
                    return value
                options['transform']=transform
            if case.startswith('rank-'):
                rows=[];template=R.RecordedTF6World().products
                for index in range(10):
                    value=copy.deepcopy(template[min(index,2)])
                    value['product_id']=('z99'if index==0 else 'a'+str(index))if case=='rank-adverse-id'else'q'+str(index)
                    value['variants'][0]['sku']=value['product_id']+'-sku';rows.append(value)
                options.update(products=rows,limit=10)
            world,proxy,events=R.native_tf6(module,mp,**options)
        return {'bought':bool(world.purchases),'steps':len(world.calls),'inference':len(proxy.requests),
                'messages':sum(c['name']in{'message','AskShopper'}for c in world.calls),
                'orders':copy.deepcopy(world.purchases),'actions':[c['name']for c in world.calls],
                'episode':[e for e in events if e.get('event')=='episode']}


cases=['normal-limit:'+str(n)for n in range(6,15)]+['normal','stockout-complete','stockout-local-trigger','rank-adverse-id','rank-renamed']+['money:'+name for name in ['fresh-upper','composed-source','polite','approx-new-bound','known-cap-wrong-value','independent-duty']]
rows=[]
source_hashes={f:hashlib.sha256((ROOT/'implementations/single_precision'/f).read_bytes()).hexdigest()for f in ['agent.py','alternate.py']}
with tempfile.TemporaryDirectory(prefix='oro-r12-single-control-')as directory:
    for slot,filename in [('S0','agent.py'),('S1','alternate.py')]:
        current=load(filename);control=R.previous(current,Path(directory))
        for case in cases:
            before,after=record(control,case),record(current,case)
            row={'slot':slot,'case':case,'control_commit':R.CONTROL,'before':before,'after':after,
                 'jointly_bought':before['bought']and after['bought'],
                 'delta_steps_if_jointly_bought':after['steps']-before['steps']if before['bought']and after['bought']else None,
                 'delta_inference_if_jointly_bought':after['inference']-before['inference']if before['bought']and after['bought']else None}
            rows.append(row);print(json.dumps(row,sort_keys=True))
result={'cases_per_slot':len(cases),'entrypoints':len(rows)*2,'scope':'Scripted native finite development comparison, not model accuracy, paid savings or race score.',
        'source_hashes':source_hashes,
        'control_hashes':R.HASHES,'rows':rows}
assert source_hashes=={f:hashlib.sha256((ROOT/'implementations/single_precision'/f).read_bytes()).hexdigest()for f in source_hashes}
OUTPUT.write_text(json.dumps(result,indent=2)+'\n')
