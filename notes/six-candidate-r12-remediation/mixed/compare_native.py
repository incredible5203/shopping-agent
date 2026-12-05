"""Same-input native controller comparisons; scripted decoder, no paid calls."""
from __future__ import annotations
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from pytest import MonkeyPatch
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tests'))
os.environ.update(ORO_PARITY_ARTIFACTS='0',PYTHONDONTWRITEBYTECODE='1')
from test_mixed_r11_remediation import kevin_modules
from test_mixed_specialization_common import money_episode
import test_mixed_specialization_common as money_fixture
BASE='690fe2a'
controls=HERE/'controls';controls.mkdir(exist_ok=True)
manifest={}
for filename in ('agent.py','alternate.py'):
    original='implementations/mixed_adaptive/'+filename
    data=subprocess.check_output(['git','show',BASE+':'+original],cwd=ROOT)
    path=controls/filename
    if path.exists():assert path.read_bytes()==data
    else:
        with path.open('xb') as out:out.write(data)
    manifest[filename]={'git':BASE+':'+original,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
if (HERE/'controls.json').exists():assert json.loads((HERE/'controls.json').read_text())==manifest
else:
    with (HERE/'controls.json').open('x') as out:json.dump(manifest,out,indent=2);out.write('\n')
for version in ('reviewed','current'):
    for case in ('normal7','normal8','late11','late12','normal30','late30','added_stock','added_price','membership_repeat'):
        mp=MonkeyPatch();common,model,worlds=kevin_modules(mp)
        if version=='reviewed':common.AGENT=controls/'alternate.py'
        class World(worlds.RealTF6World):
            def handle(self,name,args):
                value=super().handle(name,args)
                if case.startswith('late') and name in {'search','filter'} and not any(row['name']=='add_to_cart' for row in self.calls):value['results']=[row for row in value['results'] if row['product_id']=='h1']
                if case.startswith('added_') and name=='add_to_cart' and args.get('sku')=='h1-r':
                    row=self.variant('h1','h1-r')[1]
                    if case=='added_stock':row['in_stock']=False
                    else:row['price']=499.0
                    value={'added':dict(value['added'],price=row['price'],in_stock=row['in_stock'])}
                return value
        class Planner(model.IdealModel):
            def propose(self,snapshot,request):
                result=super().propose(snapshot,request)
                if case.startswith('added_') and any(row.get('effect')=='cart_insert' for row in snapshot['sources'].values()) and snapshot['actual_cart'] is None:result['next']={'tool':'inspect_cart','args':{}}
                return result
        steps=int(''.join(c for c in case if c.isdigit()) or '30')
        world=World('stockout' if case.startswith('late') else 'normal',max_steps=steps,shopper=(lambda text:'Sure, that works.') if case=='membership_repeat' else None)
        module=common.load();common.run(module,world,Planner(world,'plain'))
        unsafe=bool('h1-r' in world.orders and (world.variant('h1','h1-r')[1]['in_stock'] is False or world.variant('h1','h1-r')[1]['price']>459))
        print(json.dumps({'version':version,'source_sha256':hashlib.sha256(Path(common.AGENT).read_bytes()).hexdigest(),'case':case,'orders':world.orders,'unsafe':unsafe,'steps':len(world.calls),'questions':len(world.messages),'actual_owner':'native transaction workflow; scripted next/protocol supplied','calls':world.calls}),flush=True)
        mp.undo()
    for filename,name in [('agent.py','X0'),('alternate.py','X1')]:
        for answer in ('at most 32 credits','at least 30 credits and at most 31 credits'):
            mp=MonkeyPatch()
            if version=='reviewed':mp.setattr(money_fixture,'target',lambda f:controls/f)
            world,questions,state=money_episode(filename,name,mp,answer,price=31,claim=False,phrase='around 30 credits',cap=30)
            print(json.dumps({'version':version,'source_sha256':hashlib.sha256((controls/filename if version=='reviewed' else ROOT/'implementations/mixed_adaptive'/filename).read_bytes()).hexdigest(),'case':'approximate_bound','candidate':name,'answer':answer,'orders':world.bought,'steps':len(world.calls),'questions':questions,'actual_owner':'native financial debt/verification; scripted source-grounded compile/actions'}),flush=True)
            mp.undo()
