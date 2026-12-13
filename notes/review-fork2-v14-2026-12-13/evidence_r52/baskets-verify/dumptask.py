import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
D,R,by,T,info=load()
task=sys.argv[1]; ags=sys.argv[2].split(',') if len(sys.argv)>2 else ['train','sasu_v8','Curlew2']
t=T[task]; print(task,t['family'],'shape',t['shape'],'field',t['npass'],'/',t['n'],'acc',[(p,cat_of(info,t['family'],p)) for p in sorted(t['acc'])])
print('QUERY:',by[task][0]['query'])
for r in by[task]:
    if r['agent'] not in ags: continue
    print('==',r['agent'],r['val'],'passed',r['passed'],r['cat'],r['term'],'steps',r['steps'])
    for s,m,rep,nt in r['msgs']: print('   msg',s,'|',m[:300],'\n        ->',rep[:200], nt if nt else '')
    for s,k,c,a in r['seq']: print('   cart',s,k,{p:(cat_of(info,r['family'],p),'A' if p in t['acc'] else '-') for p in c})
    for s,tl,a,o in r['ends']: print('   end',s,tl,json_dumps(a)[:80] if False else str(a)[:80],str(o)[:200])
    for s,tl,n in r['notes']: print('   note',s,tl,n[:200])
