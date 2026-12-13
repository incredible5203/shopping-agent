"""field_silent.py's loud failure, simulated: the scratch copy is run with order_end (w-b8a5cf's finishing tool) removed
from the in-memory role table (the repo untouched). Run in the race-52 work dir. Usage: python3 -I -B field_silent_loud.py"""
import sys
sys.dont_write_bytecode = True
import runpy
S = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge'
sys.path.insert(0, f'{S}/mirror_new/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.MODE_ROLE.pop('order_end')
sys.argv = ['field_silent.py', '52', 'v13', 'v13=/work/_tensor/oro/private/oro/forks/fork_2/agent_v13.py']
runpy.run_path(f'{S}/mirror_new/forks/fork_2/analysis/v14-candidates/field_silent.py', run_name='__main__')
