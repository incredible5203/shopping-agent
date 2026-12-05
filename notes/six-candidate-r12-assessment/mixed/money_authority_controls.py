"""Keep answer validity conditional on a genuinely registered money question."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tests'))
import pytest
from test_mixed_specialization_common import money_episode
cases=[('around 30 credits','at most 30 credits',True,None),
       ('around 30 credits','at most 32 credits',True,None),
       ('around 30 credits','at most 32 tokens',True,None),
       ('around 30 credits','Yes.',True,None),
       ('30 credits is my limit','at most 32 credits',False,30),
       ('around 30 credits','at most 30 credits',False,None)]
for filename,name in [('agent.py','X0'),('alternate.py','X1')]:
    for source,answer,metadata,cap in cases:
        with pytest.MonkeyPatch.context() as monkeypatch:
            world,questions,state=money_episode(filename,name,monkeypatch,answer,price=30,phrase=source,claim=metadata,cap=cap)
        print(json.dumps({'candidate':name,'source':source,'answer':answer,'validated_debt_metadata':metadata,'compiled_cap':cap,'orders':world.bought,'questions':questions},ensure_ascii=False),flush=True)
