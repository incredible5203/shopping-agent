"""Does saving the last contact become safe after fixing the explicit objection cases?"""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy18 import v,ARM
sys.path.insert(0,str(v.HERE.parent/'v16-plan'))
import candidate16 as original
import displays16 as h
import answers16 as q

MORE={
    'positive':None,
    'unchanged':'Please wait until Friday.',
    'rush':'I need more time before you buy it.',
    'needs':'That one is much too small for me.',
    'hold':'Not yet, please.',
    'limit':'Only if shipping is included and I pay less than 20 GBP.',
    'later':'Leave it for another day.',
    'other':'Could you get me a smaller one instead?',
    'change':'I have decided to buy something else.',
    'wrong':'No. The green bowl would clash with the plates.',
    'rest':'No thanks, I already have one.',
    'withdraw':'Please cancel this order.',
}


def run():
    sys.path.insert(0,str(v.HERE.parent/'v17-plan'))
    import candidate17 as prior17
    assert prior17.variant('BDNQU')==v.base() and original.variant('PAVE')==prior17.base()
    with patch.object(prior17,'base',lambda:original.variant('PAVESF')):
        saved=prior17.variant('BDNQU')
    def file(code):
        if code in ('base',ARM):
            return v.write(code)
        with patch.object(v,'base',lambda:saved):
            return v.write('base' if code=='SF' else ARM,folder=v.LAB/'reservation')
    panels={}
    for name,cases in [('answers16',q.ANSWERS),('variation',MORE),('displays16',None)]:
        inputs=h.CASES.copy() if cases is None else {k:(q.PROPOSAL,True,x) for k,x in cases.items()}
        with patch.object(h,'v',type('File',(),dict(write=staticmethod(file),c=v.c))), \
             patch.dict(h.CASES,inputs,clear=True),patch.object(sys,'argv',[name,ARM,'SF','selected_with_SF']):
            rows=h.run()
        if name!='variation':
            prior=v.c.read(v.HERE/'out'/(name+'.json'))
            assert rows['inputs']==prior['inputs']
            for code in ('base',ARM):
                assert rows['arms'][code]==prior['arms'][code]
        panels[name]=rows
    return panels


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
