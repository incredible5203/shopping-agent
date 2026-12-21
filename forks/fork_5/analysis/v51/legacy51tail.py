"""Repeat the v50 nested continuation and reattach the older source probe at its v51 line."""
from unittest.mock import patch

import build51 as b
import legacy50tail as previous


def continuation(code):
    assert b.sha(code.encode()) == b.SHA
    with patch.object(previous.b, "SHA", b.SHA):
        return previous.continuation(code)


def historical(rows, tail, code):
    assert b.sha(code.encode()) == b.SHA
    with patch.object(previous.b, "SHA", b.SHA), patch.object(previous, "independent", independent):
        return previous.historical(rows, tail, code)


def independent(code):
    """Retain the historical indentation failure and test the original candidate unchanged."""
    import regress13
    test = regress13.independent
    rows = test.run(code)
    marker = 'ambiguous = len(keys) > 1'
    assert code.count(marker) == 1 and (' ' * 16 + marker) not in code
    assert code.splitlines()[11337] == ' ' * 14 + marker
    # Only the rejected global alternative gets the experimental mutation.
    alternate = code.replace(marker, marker + '\n              if ambiguous:\n                  self.field_terms[(owner, key)] = False')
    for label,source in (('global',alternate),('v12',code)):
        a = test.check.load(source)
        obj = test.lab.base.plan.stores.Store(a,'hidden-duty')
        obj.view['query'] = obj.view['query'].replace('It must use recycled paper.','Hemp cord, please.')
        obj.brief['items'][0]['musts'] = ['finish: matte']
        first,second = obj.view['opening']['results']
        first['attributes'] = dict(finish='matte',cord='hemp',Cord='nylon')
        second['attributes'] = dict(finish='matte',cord='hemp')
        row = test.lab.entry(a,obj,'mixed-case',True)
        mixed = test.check.d.e.normalized(dict(row,cart=obj.actual))
        assert mixed == b.read('../v12/independent.json')['mixed'][label]
        if label == 'global':
            assert row['terminal']==['leave'] and not row['contacts']
        else:
            assert row['terminal']==['pay'] and obj.actual=={second['sku']:2}
            assert len(row['contacts'])==1 and row['paid']+row['unknown']<=48855
            rows['mixed-offer'] = mixed
    return rows
