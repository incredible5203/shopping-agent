"""Cross live and stable offer readers, missing reader capability and title variations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from refine14 import *
import stores14 as tests
import project14
def one(arm):
    a=ex.load(variant(arm))
    res={}
    if arm=='v13' or 'P' in arm:
        res['price']=tests.price_cases(a)
        original=stores.Store.__init__
        def without(self,*args):
            original(self,*args)
            self.view['tools']=[t for t in self.view['tools'] if t['function']['name']!='current']
        with patch.object(stores.Store,'__init__',without):
            res['fixed']=tests.price_cases(a)
        for group in ('price','fixed'):
            print(arm,group,[k for k,r in res[group].items() if r['offers']],flush=True)
    if arm=='v13' or set(arm)&set('AL'):
        original=lab.Store.env
        def current(self,body):
            reply=original(self,body)
            if body['action']['name']=='current':
                row=self.view['opening']['results'][0]
                if 'title' in row:
                    reply.data['observation']['title']=row['title']
                    self.received[-1]=deepcopy(reply.data['observation'])
            return reply
        with patch.object(lab.Store,'env',current):
            res['aligned']=tests.title_cases(a)
        if 'J' in arm:res['changed']=tests.title_cases(a)
        print(arm,'aligned',[k for k,v in res['aligned'].items() if v['outcome']=='pay'],flush=True)
    return arm,res
def run(arms):
    with ProcessPoolExecutor(max_workers=4) as pool:return dict(pool.map(one,arms))
ARMS=['v13','PSQID','PSQIDE','A','L','AJ','PSQIDEAJ']
def projected(arms):
    with patch.object(project14,'variant',variant):return project14.project(arms)
if __name__=='__main__':
    assert __debug__
    write('entered.json.xz',run(ARMS))
    write('checked.json',projected(['v13','AJ','PSQIDEAJ']))
