from a2_realistic import *
import sys
for name,target in TARGETS:
    for first in ['Okay, the green model, buy it.','Order the green.','Yes, but in green.']:
        w,r=runcase(target,first,'Colour must be green.',b_from_start=False)
        print(f'[{name}] {first!r} buys={w.purchases} stop={stops(r)[-3:]}')
        for q,a in zip(w.messages,w.replies): print('   Q:',q[:300]); print('   A:',a)
        print('   events:',[e.get('event') for e in r.events if e.get('event') not in ('inference','compiled_object','step','observation')][-12:])
