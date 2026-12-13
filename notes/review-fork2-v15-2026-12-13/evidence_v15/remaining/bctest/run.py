import sys
sys.dont_write_bytecode = True
import importlib.util
spec = importlib.util.spec_from_file_location('m_case', '/tmp/claude-1001/s/316611170844/scratchpad/v15wf/remaining/bctest/modx.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print('loaded', m.X, 'flag', sys.flags.dont_write_bytecode, sys.dont_write_bytecode)
