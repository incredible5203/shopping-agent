import sys; sys.dont_write_bytecode = True
import os, pickle, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E, reveals as R
eps = pickle.load(open('eps51.pkl', 'rb'))
t0 = time.time()
ver = E.Version('v12')
voc = R.task_vocab(ver, eps)
pickle.dump(voc, open('voc51.pkl', 'wb'))
print('tasks', len(voc), 'secs', round(time.time() - t0))
t = sorted(voc)[0]; print(t, sorted(voc[t]['keys'])[:60], voc[t]['sections'], sorted(voc[t]['asked'])[:20])
