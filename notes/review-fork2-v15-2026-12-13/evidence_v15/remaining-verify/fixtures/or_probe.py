"""'X or Y' probe on the replica cola records (t-3254025544, facts as run72 showed them): v15's silent_on, need_holds,
states_value and unstated_need on the request value 'one can or one bottle', on its halves, and on the named value
'single'. No model, no network. Usage: python3 -I -B or_probe.py AGENT_PATH ..."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks')
import finish as H  # noqa: E402
PEPSI = {'item_id': 'p-69b1d52e8e6e', 'title': 'Pepsi Cola (320mL)', 'category': 'Cola', 'price': 59, 'in_stock': True,
         'attributes': {'capacity': '320 ml', 'flavor': 'cola', 'pack size': 'single', 'pack type': 'single', 'packaging': 'cans', 'packaging type': 'cans'}}
VEX = {'item_id': 'p-49ac068a9d5b', 'title': 'Vexbelvo Zero Sugar Soft Drink - All the Classic Taste You Love Zero Sugar and Zero Compromise', 'category': 'Cola', 'price': 18, 'in_stock': True,
       'attributes': {'capacity': '320', 'flavor': 'cola zero', 'options': '1 x 320ml', 'pack size': '1', 'packaging': 'cans', 'packaging type': 'cans', 'series': 'zero sugar'}}
NEEDS = ['pack type: one can or one bottle', 'pack type: one can or one bottle, not a multipack', 'pack type: one can', 'pack type: one bottle', 'pack type: single', 'pack type: single (one can or one bottle)']
for path in sys.argv[1:]:
    m, client = H.load(path)
    print('==', path.split('/')[-1])
    for need in NEEDS:
        ep, store = H.episode(m, client, [PEPSI, VEX], [('cola', 'Cola', 1, [need])], budget=126, steps=38)
        row = []
        for rec in (PEPSI, VEX):
            i = rec['item_id']
            prop, _, value = need.partition(':')
            sv = ep.states_value(i, prop.strip(), value.strip()) if hasattr(ep, 'states_value') else None
            nh = ep.need_holds(i, need) if hasattr(ep, 'need_holds') else ep.states_needs(i, 1)
            so = ep.silent_on(i, need) if hasattr(ep, 'silent_on') else 'n/a'
            un = ep.unstated_need(i, 1)
            row.append(f"{i[-4:]}: holds={nh} states_value={sv} silent_on={so} unstated={'yes' if un else 'no'}")
        print(f'   {need:52} | ' + ' | '.join(row))
