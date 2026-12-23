"""Extract the market item IDs from the newest guide page (no other file is needed).

Usage: python3 -I guide_tools/make_market_ids.py <guide html> <ids.json> <idmap.json>
ids.json   : list of all item IDs to fetch (input of fetch_market.py / fetch_orders_only.py)
idmap.json : guide item id -> {"t": {"4.0": item id | null, ...}, "ref": [[label, item id], ...]} (input of build_market.py / verify_market.py)
"""
import json, sys

GUIDE, IDS, IDMAP = sys.argv[1:4]
s = open(GUIDE, encoding='utf-8').read()
tag = '<script id="guideData" type="application/json">'
a = s.index(tag) + len(tag)
d = json.loads(s[a:s.index('</script>', a)].replace('<\\/', '</'))
tiers = d['meta']['market']['tiers']
idmap, ids = {}, []
for it in d['items']:
    mk = it['market']
    t = {x: (mk['t'][x]['id'] if mk['t'].get(x) else None) for x in tiers}
    ref = [[r['label'], r['id']] for r in mk.get('ref') or []]
    idmap[it['id']] = {'t': t, 'ref': ref}
    ids += [v for v in t.values() if v] + [r[1] for r in ref]
assert len(ids) == len(set(ids)), 'duplicate item IDs'
json.dump(ids, open(IDS, 'w', encoding='utf-8'))
json.dump(idmap, open(IDMAP, 'w', encoding='utf-8'), ensure_ascii=False)
exist = sum(v is not None for m in idmap.values() for v in m['t'].values())
print(f"items {len(idmap)} | ids {len(ids)} | cells in the game {exist} | missing tiers {len(idmap) * len(tiers) - exist} | reference ids {sum(len(m['ref']) for m in idmap.values())}")
