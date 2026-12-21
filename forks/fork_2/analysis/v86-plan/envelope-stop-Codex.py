"""Buyer attribution, delivery and envelope boundaries after a cancellation."""
import runpy,sys
from pathlib import Path
M=runpy.run_path(str(Path(__file__).with_name('shop-stop-Codex.py')))
M['cases'].clear()
C,U=M['C'],M['U']
add=M['add']
for i,v in enumerate([dict(reply=U,role='customer'),dict(reply=U,sender='buyer'),dict(reply=U,delivered=True),
                       dict(reply=U,sent=True),dict(reply=U,success=True),dict(reply=U,ok=True),
                       dict(data=dict(reply=U)),dict(reply=dict(reply=U)),dict(reply=dict(reply=U,role='customer'))]):
    add('customer',str(i),'edit',C,v)
for i,v in enumerate([dict(reply=U,role='vendor'),dict(reply=U,author='merchant'),dict(reply=U,delivered=False),
                       dict(reply=U,sent=False),dict(reply=U,success=False),dict(reply=U,ok=False),
                       dict(data=dict(reply=U,role='seller')),dict(reply=dict(reply=U,role='merchant'))]):
    add('dropped',str(i),'stop',C,v)
if __name__=='__main__':
    assert __debug__
    for name in sys.argv[2:]:M['run'](Path(sys.argv[1]),name,'envelope')
