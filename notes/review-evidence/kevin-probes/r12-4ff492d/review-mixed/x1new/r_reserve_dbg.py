from h import *
for ms in (8, 12):
    for v in ('v12', 'v13'):
        W = RealTF6World
        m = load(v); w = W('normal', max_steps=ms)
        run(m, w, Model(w, 'plain'))
        wf = m._captured[-1]
        trace(w, wf, '%s normal max_steps=%d' % (v, ms))
        print('   reserve now:', wf.reserve())
