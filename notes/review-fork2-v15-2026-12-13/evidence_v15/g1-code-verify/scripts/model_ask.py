import json, sys, os, glob, re, collections
sys.dont_write_bytecode = True
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
names=collections.Counter(); hits=[]
for d in sorted(os.listdir(E)):
    m=re.match(r'run(\d+)', d)
    if not m or not (64 <= int(m.group(1)) <= 73): continue
    for f in glob.glob(E+d+'/events/*.json'):
        ev=json.load(open(f))
        for x in ev:
            if x.get('kind')=='turn':
                for c in x.get('calls') or []:
                    names[c['name']]+=1
                    if re.search(r'customer|shopper|message|say|ask|contact|chat', c['name'], re.I):
                        hits.append((d, os.path.basename(f), c['name'], c.get('arguments','')[:120]))
print('turn call names:', names.most_common(40))
print('model message-tool calls:', len(hits))
for h in hits[:20]: print(h)
