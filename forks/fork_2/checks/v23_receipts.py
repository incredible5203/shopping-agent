"""Verify the independent v23 receipt checker against two-line canonical and displayed records."""
from pathlib import Path
import runpy


root = Path(__file__).resolve().parents[1]
checker = runpy.run_path(str(root / 'analysis/v23-build/receipts.py'))['current_quote']
Receipt = runpy.run_path(str(root / 'checks/v22_cart_judge_repair.py'))['ReceiptTests']


def examples():
    cases = [
        ('actual', dict(count=1, listing_id='blue'), True),
        ('actual', dict(metadata=dict(applied=False)), False),
        ('actual', dict(count=2), False),
        ('actual', dict(item_id='black'), False),
        ('body', dict(operation=dict(status='denied')), False),
        ('body', dict(meta=dict(review_status='rejected')), True),
        ('body', dict(metadata=dict(success=False)), False),
        ('line', dict(sku_code='black', units=1), True),
        ('line', dict(listing_id='blue', units=1), False),
        ('line', dict(listing_id='black', units=True), False),
        ('line', dict(item_id='black', quantity=2), False),
        ('line', dict(line_id='blue', seller_id='blue', pack_size=2), True),
        ('line', dict(description='rejected item', review_status='denied'), True),
    ]
    for reverse in (False, True):
        for target, change, expected in cases:
            fixture = Receipt()
            fixture.setUp()
            body, world = fixture.body, fixture.world
            line = body['trolley_items'][1]
            row = dict(actual=world.canonical_observations[0], body=body, line=line)[target]
            row.update(change)
            if reverse:
                items = list(row.items())[::-1]
                row.clear()
                row.update(items)
                body['trolley_items'].reverse()
            got = checker(world, fixture.carts, {1: fixture.prices}, 0, 1)
            want = dict(step=1, basket=fixture.basket, prices=fixture.prices, total=220) if expected else None
            assert got == want, (target, change, reverse, got, want)
            yield target


if __name__ == '__main__':
    print(len(list(examples())), 'receipt controls passed')
