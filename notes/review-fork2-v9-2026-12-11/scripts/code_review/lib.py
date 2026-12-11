import runpy, sys, json
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
LIB = runpy.run_path(ROOT + '/forks/fork_2/checks/finish.py', run_name='lib')
L = LIB['listing']
episode = LIB['episode']

def agent(v):
    return LIB['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')

def bought(store):
    if store.ended and store.ended[0] == 'bought':
        return {k: v for k, v in store.ended[1].items() if v}
    return store.ended[0] if store.ended else 'not ended'

def kinds(ep, names):
    return [t for t in ep.trace if isinstance(t, dict) and t.get('kind') in names]
