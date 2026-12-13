import sys; sys.path.insert(0,"/tmp/claude-1001/s/316611170844/scratchpad/r52wf/baskets-verify")
from vcommon import *
D,R,by,T,info=load()
def cat(r,p): return cat_of(info,r['family'],p) or '?'
for t in ['t-3322d05540','t-82e79274bb','t-78cbb619e7']:
    print(t,T[t]['family'][:6],'shape',T[t]['shape'],'sizes',T[t]['sizes'],'field',T[t]['npass'],'/',T[t]['n'])
    for r in by[t]:
        if r['agent'] in ('train','sasu_v8','Curlew2'):
            ws=[(s,len(c)) for s,k,c,a in r['seq'] if k=='w']
            print('   ',r['agent'],r['val'],r['passed'],r['cat'],r['term'],'writes',ws,'ends',[(e[0],e[1],(e[2] or {}).get('LookupUsing') or (e[2] or {}).get('lookup_using')) for e in r['ends']])
# train w-8e8a several b2b writes
for r in R:
    if r['agent']=='train' and r['family'].startswith('w-8e8a') and T[r['task']]['shape']>=2:
        ws=[(s,c) for s,k,c,a in r['seq'] if k=='w']
        for (s0,c0),(s1,c1) in zip(ws,ws[1:]):
            if s1==s0+1: print('b2b',r['task'],r['val'],s0,len(c0),'->',s1,len(c1),'end at',[e[0] for e in r['ends']])
