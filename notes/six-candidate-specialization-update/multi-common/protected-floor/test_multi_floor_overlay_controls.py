import sys,re
from pathlib import Path
import pytest
sys.path.insert(0,'/work/_tensor/oro/private/oro/tests')
from test_multi_r4_remediation import h, execute, interpreted, compiled
ROOT=Path('/work/_tensor/oro/private/oro')
QUERY='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
@pytest.mark.parametrize('name',['agent.py','alternate.py'])
@pytest.mark.parametrize('labels',['whole','split'])
@pytest.mark.parametrize('first',[
 'Yes, as long as it arrives this week and includes a cable.',
 'Yes, as long as it arrives this week. Include a cable.',
 'Yes, include a cable, as long as it arrives this week.',
 'Include a cable if it arrives this week.',
])
def test_exact_short_conditional_withdrawal_cannot_discharge_independent_cable(name,labels,first):
 target=ROOT/'implementations/multi_optimizer'/name
 withdrawal='I withdraw the condition "it arrives this week".'
 w=h.World([h.product('a','Widget A',30)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else withdrawal if len(w.messages)==2 else 'Yes.')
 def interpret(q,k,v):
  text=h.reply_text(v)
  pieces=[(part.strip(' .!;,'),'answer') for part in re.split(r'[.!;]|\band\b',text) if part.strip(' .!;,')] if labels=='split' and text==first else None
  return interpreted(target,q,v,pieces=pieces)
 execute(target,w,compiled(),interpret=interpret)
 assert not w.purchases,w.messages
