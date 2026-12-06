import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
sys.argv=[sys.argv[0]]
from rc15 import *
import rc15
O=HERE/'old16'
rc15.NEW[:] = [('M0v16', O/'m0/agent.py'), ('M1v14', O/'m1/agent_v1.py')]
exec(open('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi/own/q2_tool_desc_fresh.py').read().replace("targets = ALL if '--old' in sys.argv else NEW","targets = rc15.NEW"))
