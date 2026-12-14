"""Collection health of a sample window, from the collector logs (no event data is read).

Usage (from the repository root): python3 -I guide_tools/log_health.py <start KST YYYY-MM-DDTHH:MM> <end KST YYYY-MM-DDTHH:MM>

Prints: polls, failed polls, polls with "gap": true, fetch warnings; for every gap poll the shortfall of the 3-minute overlap
(oldest record read - overlap start) and whether the read range still reached the previous poll's newest record;
for every warning the next poll and whether it succeeded. Times are printed in KST, as the build scripts write them.
"""
import datetime as dt, glob, json, os, sys

KST = dt.timedelta(hours=9)
p = lambda s: dt.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ')
k = lambda s: (p(s) + KST).strftime('%m/%d %H:%M:%S')
s0, s1 = (dt.datetime.strptime(x, '%Y-%m-%dT%H:%M') - KST for x in sys.argv[1:3])
A, B = s0.strftime('%Y-%m-%dT%H:%M:%SZ'), s1.strftime('%Y-%m-%dT%H:%M:%SZ')
polls, warns = [], []
for f in glob.glob(os.path.join('logs', '*', '*.jsonl')):
    for line in open(f, encoding='utf-8'):
        r = json.loads(line)
        if 'pages' in r:
            polls.append(r)
        if 'warn' in r:
            warns.append(r)
polls.sort(key=lambda r: r['at'])
inwin = [r for r in polls if A <= r['at'] < B]
out = {'window': [A, B], 'polls': len(inwin), 'failed': sum(bool(r.get('failed')) for r in inwin),
       'gapPolls': sum(bool(r.get('gap')) for r in inwin), 'warnings': sum(A <= w['at'] < B for w in warns), 'overlapShortfalls': [], 'warningDetails': []}
for i, r in enumerate(polls):
    if A <= r['at'] < B and r.get('gap'):
        prev = polls[i - 1]
        out['overlapShortfalls'].append({'atKst': k(r['at']), 'oldestRead': k(r['oldest']), 'overlapFrom': k(r['coveredFrom']),
                                         'previousNewest': k(prev['newest']), 'shortSeconds': int((p(r['oldest']) - p(r['coveredFrom'])).total_seconds()),
                                         'continuous': p(r['oldest']) <= p(prev['newest'])})
for w in sorted(warns, key=lambda w: w['at']):
    if A <= w['at'] < B:
        nxt = next(r for r in polls if r['at'] >= w['at'])
        out['warningDetails'].append({'at': w['at'], 'atKst': k(w['at']), 'offset': w.get('off'), 'error': w.get('error', '')[:60],
                                      'nextPollKst': k(nxt['at']), 'nextPollFailed': bool(nxt.get('failed'))})
print(json.dumps(out, ensure_ascii=False, indent=1))
