"""Signals of basket-level structure in race several-item tasks (request texts are not public):
- shopper requirement replies that name a total/combined amount or tie two items together;
- agent messages that are not property questions (approval, total, show/advise duties), and whether such runs passed;
- world notes about the budget (store messages in observations are not cached; agent messages only)."""
import collections, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import stacked as ST
TOTAL = re.compile(r'\b(in total|altogether|combined|all together|for everything|whole (?:order|basket|lot)|overall|grand total|between them|for both|both of them|the pair of them)\b', re.I)
TIE = re.compile(r'\b(match(?:es|ing)? the|same (?:colou?r|brand|size|style|material|finish) as|go with the|to suit the|coordinat)', re.I)
APPROVE = re.compile(r'\b(approve|ok(?:ay)? to (?:order|buy|place)|shall i (?:order|buy|place|go ahead)|before i (?:order|buy|place)|go ahead and (?:order|buy)|confirm (?:the|this|your) (?:order|basket|cart))', re.I)
TOTALMSG = re.compile(r'\b(total|comes to|order (?:is|comes)|cents|pennies)\b', re.I)
SHOW = re.compile(r'\b(here (?:is|are)|i (?:found|have found)|shall i show|would you like me to (?:show|tell|describe)|could you (?:describe|tell me how)|how (?:the|it|they) (?:would|will) arrive|where (?:it|they) (?:would|might|will) sit|advice|recommend)', re.I)
for race in (49, 50, 51):
    runs, tasks = ST.prepare(race)
    by = C.by_task(runs)
    tot_rep = collections.Counter(); tie_rep = collections.Counter(); ex = {}
    msgtype = collections.defaultdict(collections.Counter)
    for r in runs:
        task = tasks[r['task']]
        for (m, rep), (kind, props), asks in zip(r['pairs'], r['rc'], r['asks']):
            if kind == 'requirement' and task['shape'] == 'several':
                if TOTAL.search(rep):
                    tot_rep[r['task']] += 1; ex.setdefault('total', rep)
                if TIE.search(rep):
                    tie_rep[r['task']] += 1; ex.setdefault('tie', rep)
            if not asks:
                t = ('approval' if APPROVE.search(m) else 'total' if TOTALMSG.search(m) else 'show/advise/describe' if SHOW.search(m) else 'other')
                msgtype[(task['shape'], t)][r['task']] += 1
    sev = [t for t in tasks if tasks[t]['shape'] == 'several']
    print(f'== race {race}: several-item tasks {len(sev)}')
    print(f'   requirement replies naming a total/combined amount: {sum(tot_rep.values())} in {len(tot_rep)} tasks; e.g. {ex.get("total", "")[:150]!r}')
    print(f'   requirement replies tying an item to another: {sum(tie_rep.values())} in {len(tie_rep)} tasks; e.g. {ex.get("tie", "")[:150]!r}')
    for k in sorted(msgtype):
        print(f'   non-question messages {k[0]:8s} {k[1]:22s} {sum(msgtype[k].values()):5d} messages in {len(msgtype[k]):3d} tasks')
