"""Re-fetch some history batches and compare them with the saved ones (complete response?).

Usage: python3 -I recheck_hist.py <raw dir> <batch index,...>
Every (item, city, quality, day) record saved before the running UTC day must come back; prints missing / extra / changed.
"""
import gzip, json, os, sys, time, urllib.parse, urllib.request
RAW, WHICH = sys.argv[1], [int(x) for x in sys.argv[2].split(',')]
man = json.load(open(os.path.join(RAW, 'manifest_hist.json'), encoding='utf-8'))
UA = 'albion-guide-price-snapshot/1.0 (static guide page; one request every 2 s)'
today = man['started'][:10]


def flat(rows):
    out = {}
    for r in rows:
        for p in r['data']:
            out[(r['item_id'], r['location'], r['quality'], p['timestamp'][:10])] = (p['item_count'], p['avg_price'])
    return out


for n in WHICH:
    blob = json.load(gzip.open(os.path.join(RAW, f'hist_{n:03d}.json.gz'), 'rt', encoding='utf-8'))
    url = f"{man['host']}/api/v2/stats/history/{urllib.parse.quote(','.join(blob['ids']), safe=',@_')}.json?{urllib.parse.urlencode(man['query'], safe=',')}"
    for attempt in range(8):
        time.sleep(3 + 15 * attempt)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'}), timeout=90) as r:
                rows = json.loads(r.read())
            break
        except Exception as e:  # noqa: BLE001
            print('  retry', attempt + 1, type(e).__name__, str(e)[:80], flush=True)
    else:
        sys.exit('gave up')
    a, b = flat(blob['rows']), flat(rows)
    past = lambda k: k[3] < today
    missing = [k for k in b if past(k) and k not in a]
    gone = [k for k in a if past(k) and k not in b]
    changed = [(k, a[k], b[k]) for k in a if k in b and past(k) and a[k] != b[k]]
    print(f'batch {n}: saved {len(a)} records, now {len(b)} | not in the saved file {len(missing)} | gone {len(gone)} | changed {len(changed)}', flush=True)
    for x in missing[:4]:
        print('    new', x, b[x])
    for x in changed[:4]:
        print('    changed', x)
