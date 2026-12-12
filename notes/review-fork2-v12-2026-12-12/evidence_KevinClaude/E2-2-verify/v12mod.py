import sys, importlib.util, os
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'stub'))
def load(ver='v12'):
    path = f'/work/_tensor/oro/private/oro/forks/fork_2/agent_{ver}.py'
    spec = importlib.util.spec_from_file_location(f'fork2_{ver}', path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
