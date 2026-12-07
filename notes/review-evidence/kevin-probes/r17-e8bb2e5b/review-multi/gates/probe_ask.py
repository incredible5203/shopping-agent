from common17 import *
for task in ['t-2f74bb051d', 't-43bc201724', 't-4818b794cc', 't-4c419a2ae3', 't-fa3dff6e42', 't-52bddabbe7']:
    for name in CUR:
        w = L.LiveWorld(task, terminal='direct', hidden=True)
        r, resp = team_run(name, w)
        print(name, task, r.verdict.category, 'msgs=', [m[:120] for m in w.messages], 'replies=', [x[:60] for x in w.replies], last_stop(r))
