import json,sys
run,task=sys.argv[1],sys.argv[2]
import glob
f=glob.glob(f'{run}/events/X0-{task}*.json')[0]
d=json.load(open(f))
for i,e in enumerate(d):
    if e['kind']=='calls': continue
    print(i, json.dumps(e)[:int(sys.argv[3]) if len(sys.argv)>3 else 500])
