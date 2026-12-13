import difflib
F='/work/_tensor/oro/private/oro/forks/fork_2/'
def get(path,name):
    for l in open(path).read().split('\n'):
        if l.startswith(name+' = '): return l
f=get(F+'agent_v13.py','BRIEF'); s=get(F+'control/agent_v8.py','BRIEF')
print('BRIEF identical:',f==s,'lengths fork',len(f),'source',len(s))
a=f.find('"process":'); b=f.find('"quiet_decline"'); print('process clause byte-identical in source:',f[a:b] in s)
sw=s.split(' '); fw=f.split(' ')
for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None,sw,fw).get_opcodes():
    if op!='equal': print(op,'|',' '.join(sw[i1:i2])[:200],'=>',' '.join(fw[j1:j2])[:300])
