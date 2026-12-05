from a7lib import *
w,r=runcase(M0,'Order the green.','Colour must be green.',False)
print('error',r.error)
for e in r.events:
    if e.get('event') not in ('compiled_object',): print({k:(str(v)[:150]) for k,v in e.items() if k in ('event','reason','outcome','purpose','error','detail','failure','cause')})
