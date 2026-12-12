import json, collections, random, statistics, sys
rows = [json.loads(l) for l in open(sys.argv[1])]
tasks = sorted({r['task'] for r in rows})
def per_task(agent, pred):
    c = collections.Counter()
    for r in rows:
        if r['agent'] == agent and pred(r):
            c[r['task']] += 1
    return c
ending = lambda r: r['stage'] == 'ending'
carted = lambda r: r['stage'] == 'ending' and r['detail'].endswith('carted')
# all 90 tasks are needed: tasks with no failed rows for an agent still exist; collect task list from both agents' rows + union
alltasks = sorted({r['task'] for r in rows})
print('tasks seen in failed rows (any agent):', len(alltasks))
for name, pred in (('ending', ending), ('carted', carted)):
    a = per_task('train', pred); b = per_task('sasu_v8', pred)
    d = [a[t] - b[t] for t in alltasks]
    print(name, 'train', sum(a.values()), 'sasu', sum(b.values()), 'diff', sum(d))
    random.seed(1)
    boots = []
    for _ in range(20000):
        s = [random.choice(d) for _ in alltasks]
        boots.append(sum(s))
    print('   task-bootstrap SD of the difference:', round(statistics.pstdev(boots), 2), ' Poisson sqrt(a+b):', round((sum(a.values()) + sum(b.values())) ** 0.5, 2))
    print('   tasks where train>sasu:', sum(1 for x in d if x > 0), ' sasu>train:', sum(1 for x in d if x < 0), ' both>0:', sum(1 for t in alltasks if a[t] and b[t]))
