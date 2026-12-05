import sys, os, copy, json
P='/work/_tensor/oro/private/oro'
sys.path.insert(0, P+'/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
os.environ.setdefault('ORO_PRIVATE_ROOT', P)
os.environ['PROBE_AGENT']=P+'/miners/02_multi_optimizer/agent.py'
import h7 as h
AGENT=P+'/miners/02_multi_optimizer/agent.py'
def run(world, compiled, **kw):
    kw.setdefault('fake_clock', True); kw.setdefault('watchdog', 60)
    r=h.run(AGENT, world, compiled, **kw)
    return r
