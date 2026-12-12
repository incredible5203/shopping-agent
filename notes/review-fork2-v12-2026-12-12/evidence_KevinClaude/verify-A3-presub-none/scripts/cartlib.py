VIEW = {
 'BagList': ('selection_items', 'catalog_pid', 'item_amount', 'price', 'order_grand_total'),
 'ItemsBag': ('your_trolley', 'pid_ref', 'count_total', 'cost_amount', 'cart_amount_due'),
 'summaryBag': ('current_selection', 'id', 'item_amount', 'charge_cents', 'order_running_total'),
 'bagItems': ('basket_lines', 'id', 'count', 'fee', 'cart_total'),
 'listBag': ('basket_lines', 'catalog_product_id', 'amount_total', 'unit_charge', 'order_amount_due'),
 'my_items_summary': ('selection', 'id', 'item_count', 'price', 'cart_subtotal'),
 'MyItemsSummary': ('your_bag', 'id', 'number', 'list_price', 'order_amount_due'),
 'bagList': ('basket_lines', 'key', 'qty_total', 'price_cents', 'payable'),
 'itemsBag': ('trolley_lines', 'id', 'pieces', 'charge_amount', 'cart_total_cost'),
 'HoldSelection': ('your_bag', 'id', 'number', 'list_price', 'order_amount_due'),
}
def parse_view(tool, obs):
    if tool not in VIEW or not isinstance(obs, dict):
        return None
    lk, ik, qk, pk, tk = VIEW[tool]
    if lk not in obs:
        return None
    lines = [(x.get(ik), x.get(qk), x.get(pk)) for x in obs[lk] if isinstance(x, dict)]
    return lines, obs.get(tk)
REQ = {'set_selection': ('entries', 'chosen_item', 'item_amount'), 'stashToCart': ('fullRows', 'item', 'lineNumber'),
       'setToCart': ('orderLines', 'itemCode', 'volume'), 'HoldSelection': ('BasketLinesList', 'ItemNumber', 'NumberNeeded'),
       'StashItem': ('Selection', 'ItemNumber', 'LineNumber'), 'selectionAdd': ('newContents', 'itemIdRef', 'itemNumber')}
def req_lines(tool, a):
    if tool in REQ:
        lk, ik, qk = REQ[tool]
        return {x.get(ik): x.get(qk) for x in (a.get(lk) or []) if isinstance(x, dict)}
    if tool == 'addToCart':
        return {a.get('listingCode'): a.get('itemQty')}
    if tool == 'AddToCart':
        return {a.get('ItemIdCode'): a.get('Volume')}
    if tool == 'stashToBasket':
        return {a.get('chosenId'): a.get('howManyTotal')}
    return {}
