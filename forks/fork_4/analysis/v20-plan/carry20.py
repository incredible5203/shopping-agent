"""Run prior catalog and conversation fixtures on v19, each independent group and the full trial."""
import importlib
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy20 import v,ARM,PIN
old=v.HERE.parent/'v19-plan'
sys.path[:0]=[str(old),str(v.HERE.parent/'v16-plan')]


def run(name):
    h=importlib.import_module(name)
    if name in ('delivery19','eight19'):
        d=h.d if name=='eight19' else h
        with patch.multiple(d,v=v,OLD='ACMFD',FULL=ARM):
            data=h.run()
    elif name=='receipt19':
        with patch.object(h,'v',v):
            data=h.run(['base','F','D','FD','ACMFD','TXBR',ARM])
    else:
        source=(old/(name+'.py')).read_text()
        arms="('base','A','C','M','ACM','ACMFD',ARM)" if name=='catalog19' else "('base','ACMFD','TXBR',ARM)"
        source,n=re.subn(r"    for arm in \('base'.+?\):","    for arm in "+arms+":",source)
        assert n==1
        env=dict(__file__=str(old/(name+'.py')),__name__='v20_carry')
        exec(compile(source,env['__file__'],'exec'),env)
        env.update(v=v,ARM=ARM)
        data=env['run']()
    reference=v.c.read(old/'out'/(name+'.json'))
    data=json.loads(json.dumps(data))
    def compare(prior,table):
        assert table['base']['sha256']==v.PIN and table[ARM]['sha256']==PIN
        for key in ('digest','rows','boundaries'):
            if key in prior['AMRLDUVIT']:
                assert table['base'][key]==prior['AMRLDUVIT'][key],key
                if name!='catalog19':
                    assert table['base'][key]==table[ARM][key],key
    result=data
    if name=='eight19':
        compare(reference['chains'],data['chains'])
        reference,data=reference['receipts'],data['receipts']
    assert reference['inputs']==data['inputs']
    compare(reference['arms'],data['arms'])
    return result


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1]),sort_keys=True,indent=2))
