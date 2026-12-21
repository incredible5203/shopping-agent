"""Fresh natural-language attempts to break closed renewal lists."""
import runpy,sys
from pathlib import Path
M=runpy.run_path(str(Path(__file__).with_name('shop-stop-Codex.py')))
M['cases'].clear()
C=M['C']
add=M['add']
for i,v in enumerate(['Please refill my cart with everything on my list. I will pay.',
                      'Please load all those items again. Leave payment to me.',
                      'I changed my mind. Please stage the original basket again.',
                      'Please place all the original items back in my basket. I will handle payment.',
                      'Please change my cart to contain all of my original items. I will pay.',
                      'Include every listed item in my basket. I will check out.',
                      'My friend said "no". I still want you to prepare my cart. I will pay.']):
    add('restore',str(i),'edit',C,v)
for i,v in enumerate(['Please add a card message.', 'Please put the invoice in the bag.',
                      'Please switch my shipping method.', 'Please put the price in your next message.',
                      'Never add anything to the basket.', 'I will take care of payment.',
                      'Please keep the order canceled.', 'Please do not change my cart.',
                      'Please put a note on file saying the order was canceled.']):
    add('still',str(i),'stop',C,v)
if __name__=='__main__':
    assert __debug__
    for name in sys.argv[2:]:M['run'](Path(sys.argv[1]),name,'blind')
