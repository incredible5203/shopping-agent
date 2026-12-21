"""Verify every changed field of the additional v19 and v22 comparison groups."""
from copy import deepcopy

import legacy50tail as history

CHANGES = {'earlier','joined','traces','shops','witness'}


def verify(group,original,actual):
    expected = deepcopy(original)
    if group == 'earlier':
        prev, cur = expected['existing'], deepcopy(actual['existing'])
        assert actual['schedule'] == original['schedule']
        history.aliases(prev.pop('aliases'), cur.pop('aliases'))
        take = lambda data:{k:data['general'].pop(k) for k in history.CASES}
        history.difference(take(cur),take(prev))
        assert prev == cur
        assert cur['exits']['exit/alone']['outcome'] == 'pay'
        assert cur['general']['contract/named-claim']['outcome'] == 'leave'
        return dict(schedule=sum(len(v) for v in actual['schedule'].values()), blocked_aliases=18,
                    diagnostics=history.CASES, actions_changed=0)
    if group == 'witness':
        event = expected['pair/price/free/sold']['events']['CartGate.delivered_answer']
        assert event['calls'] == 1 and event['callers'] == ['CartGate.keep_receipt']
        event['calls'] = 2
        event['callers'].append('Runtime.note_seen')
        observed = deepcopy(actual)
        for data in (expected,observed):
            for row in data.values():
                for seen in row['events'].values():
                    del seen['lines']
        assert observed == expected
        return dict(case='pair/price/free/sold', caller='Runtime.note_seen',
                    method='CartGate.delivered_answer', extra_calls=1, records_changed=0)
    if group == 'traces':
        changes = {'fee':[(34,31),(12,11)],'malformed':[(84,76),(12,11)]}
        for label,counts in changes.items():
            row = expected['joined/pair/'+label]
            for (old,new),name in zip(counts,('CartGate.added_charge','CartGate.read_basket')):
                assert row['events'][name]['calls'] == old
                row['events'][name]['calls'] = new
        observed = deepcopy(actual)
        for data in (expected,observed):
            for row in data.values():
                for event in row['events'].values():
                    del event['lines']
        assert observed == expected
        return dict(calls=changes, records_changed=0)
    if group == 'joined':
        row = expected['joint']['pair/withdraw']
        assert row['pay'] == 'order cancelled'
        row['pay'] = 'unresolved shopper requirement'
        details = dict(changed='pair/withdraw', previous='order cancelled', current=row['pay'])
    else:
        assert group == 'shops'
        row = expected['separate/end-notice']
        assert row['checks'][:2] == ['unverified budget or limit exceeded'] * 2
        row['checks'][:2] = ['order duties unresolved'] * 2
        for n in (24,17):
            assert row['events'].pop(n) == ['basket_issue',None,1,0,6,6000,False,'dispatch_issue']
        details = dict(changed='separate/end-notice',actions_changed=0,skipped_basket_checks=2)
    assert actual == expected, group
    return details
