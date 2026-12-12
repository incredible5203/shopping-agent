"""Record keys, sections and asked properties per task, read with v12's own parsing code, into voc<RACE>.pkl.
Usage (in the working directory): python3 -I vocab.py RACE"""
import sys; sys.dont_write_bytecode = True
import os, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E, reveals as R
race = int(sys.argv[1])
eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
voc = R.task_vocab(E.Version('v12'), eps)
pickle.dump(voc, open(f'voc{race}.pkl', 'wb'))
print(race, 'tasks', len(voc))
