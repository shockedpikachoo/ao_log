"""Build the 2026-12-23 guide from the 2026-12-14 page: third sample after Dragonfire Patch 5.

  * ranking sample: 2026-12-14 00:00 - 12-23 00:00 KST (9 days); rank history v11 -> the oldest record (v1, the small
    samples before 10/6) leaves the 10-version history;
  * prices: the last 14 UTC days up to the fetch day (12/10-12/23; no patch inside), sell orders seen at collection;
  * game data unchanged (ao-bin-dumps d277a5c, Patch 5): skill/item data must be identical to the 12/14 page;
  * collection: 4 polls failed on API 502s, and the next successful poll re-read the whole missed span each time (no gap).
The old table/label values are read from the 12/14 page itself (no 12/14 aggregate is needed).

Usage: python3 -I build_v1223.py <12/14 page> <agg.json> <market.json> <checked UTC> <qa.json or -> <out.html>
"""
import collections, datetime as dt, json, re, sys

SRC, AGG, MARKET, CHECKED, QA, OUT = sys.argv[1:7]
html = open(SRC, encoding='utf-8').read()
TAG = '<script id="guideData" type="application/json">'
a = html.index(TAG) + len(TAG)
b = html.index('</script>', a)
H, D, J = html[:a], html[a:b], html[b:]
d = json.loads(D.replace('<\\/', '</'))
d0 = json.loads(D.replace('<\\/', '</'))
g = json.load(open(AGG, encoding='utf-8'))
mk = json.load(open(MARKET, encoding='utf-8'))
MM, MS = mk['meta'], mk['stats']
qa = None if QA == '-' else json.load(open(QA, encoding='utf-8'))
m = d['meta']
assert m['versionDate'] == '2026.12.14' and len(m['rankHistory']) == 10, 'template must be the 12/14 page'
assert 'durationLabel' not in m and m['events'] == 107585 and m['rankHistory'][0]['id'] == '20261006'


def sub(text, old, new, n=1, where=''):
    c = text.count(old)
    assert c == n, (where, c, n, old[:160])
    return text.replace(old, new)


f = lambda n: f'{n:,}'
KST = dt.timedelta(hours=9)
p_utc = lambda s: dt.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ')
hm_ko = lambda t: f'{int(t[:2])}시 {int(t[3:5])}분'                          # '07:58:11' -> '7시 58분'

# ------------------------------------------------------------------ the 12/14 page (old values)
O = {'events': m['events'], 'obs': m['denominator'], 'ko': '12월 4–13일', 'slash': '12/4–13', 'slashFull': '12/4–12/13', 'days': '10일',
     'unique': m['pvpExtras']['uniqueEvents'], 'excluded': m['pvpExtras']['excluded'], 'periodKst': m['periodKstLabel'],
     'collected': m['market']['collectedLabel'], 'fetchHM': f"{p_utc(m['market']['histFetched'][0]) + KST:%H:%M}"}
assert (m['shortPeriod'], m['timeLabel'], m['period']) == (O['slash'], O['slashFull'], '2026.12.04–12.13') and O['fetchHM'] == '15:58'
old_mk = m['market']
assert (old_mk['since'], old_mk['until']) == ('2026-12-01', '2026-12-14')

# ------------------------------------------------------------------ constants of this version
VERSION_DATE, REVIEW_KO, REVIEW_DAY = '2026.12.23', '2026년 12월 23일', '12월 23일'
PREV = {'label': '12/4–12/13', 'days': '10일', 'events': O['events']}
QW_CHECK = {'at': '2026-12-23 17:00 KST', 'events': 300, 'equipment': 4958, 'withActiveSpells': 0, 'withPassiveSpells': 0}
P5 = 'd277a5cf8a76535f1dccadbf35b36350ae2665aa'
# from guide_tools/log_health.py 2026-12-14T00:00 2026-12-23T00:00 (times KST)
OVERLAP_SHORT = [
    {'atKst': '12/19 23:40:13', 'oldestRead': '12/19 23:28:09', 'overlapFrom': '12/19 23:27:23', 'previousNewest': '12/19 23:30:23'},
    {'atKst': '12/19 23:44:11', 'oldestRead': '12/19 23:32:51', 'overlapFrom': '12/19 23:31:24', 'previousNewest': '12/19 23:34:24'},
    {'atKst': '12/19 23:56:11', 'oldestRead': '12/19 23:43:47', 'overlapFrom': '12/19 23:43:22', 'previousNewest': '12/19 23:46:22'},
]
assert all(x['overlapFrom'] < x['oldestRead'] <= x['previousNewest'] for x in OVERLAP_SHORT)
pk = lambda s: dt.datetime.strptime('2026/' + s, '%Y/%m/%d %H:%M:%S')
SHORT_S = [int((pk(x['oldestRead']) - pk(x['overlapFrom'])).total_seconds()) for x in OVERLAP_SHORT]
assert SHORT_S == [46, 87, 25]
for x, s in zip(OVERLAP_SHORT, SHORT_S):
    x['shortSeconds'] = s
SHORT_WHEN = '12월 19일 23시 40분·44분·56분'
SHORT_TXT = '·'.join(f'{s}초' for s in SHORT_S)
# polls that failed (every page try got HTTP 502) and the next successful poll, which re-read past the last good poll's newest record - 3 min
FAILED_POLLS = [
    {'atKst': '12/15 17:22:10', 'lastGoodNewest': '12/15 17:10:20', 'nextGoodKst': '12/15 17:25:13', 'nextGoodOldest': '12/15 17:06:50', 'nextGoodOverlapFrom': '12/15 17:07:20'},
    {'atKst': '12/15 18:30:35', 'lastGoodNewest': '12/15 18:18:45', 'nextGoodKst': '12/15 18:32:44', 'nextGoodOldest': '12/15 18:13:20', 'nextGoodOverlapFrom': '12/15 18:15:45'},
    {'atKst': '12/16 20:16:11', 'lastGoodNewest': '12/16 20:04:25', 'nextGoodKst': '12/16 20:21:46', 'nextGoodOldest': '12/16 19:58:48', 'nextGoodOverlapFrom': '12/16 20:01:25'},
    {'atKst': '12/16 20:20:12', 'lastGoodNewest': '12/16 20:04:25', 'nextGoodKst': '12/16 20:21:46', 'nextGoodOldest': '12/16 19:58:48', 'nextGoodOverlapFrom': '12/16 20:01:25'},
]
assert all(x['nextGoodOldest'] <= x['nextGoodOverlapFrom'] < x['lastGoodNewest'] < x['atKst'] < x['nextGoodKst'] for x in FAILED_POLLS)
FAILED_WHEN = '12월 15일 17시 22분·18시 30분, 12월 16일 20시 16분·20시 20분'
WARN_IN_FAILED, WARN_RECOVERED = 16, 15                   # 502 page tries inside the failed polls / retried successfully inside their poll

# ------------------------------------------------------------------ sample figures
assert g['windowKst'] == ['2026-12-14T00:00', '2026-12-23T00:00']
w0 = dt.datetime.strptime(g['windowKst'][0], '%Y-%m-%dT%H:%M')
w1 = dt.datetime.strptime(g['windowKst'][1], '%Y-%m-%dT%H:%M')
d1 = w1 - dt.timedelta(days=1)
NDAYS = (w1 - w0).days
assert NDAYS == 9 and (w1 - w0) == dt.timedelta(days=9)
DAYS_LABEL = f'{NDAYS}일'                                                     # 9일
KO = f'{w0.month}월 {w0.day}–{d1.day}일'                                      # 12월 14–22일
SLASH = f'{w0.month}/{w0.day}–{d1.day}'                                       # 12/14–22
SLASH_FULL = f'{w0.month}/{w0.day}–{d1.month}/{d1.day}'                        # 12/14–12/22
DOT = f'{w0:%Y.%m.%d}–{d1:%m.%d}'                                             # 2026.12.14–12.22
DOT_SHORT = f'{w0:%Y.%m.%d}–{d1.day}'                                         # 2026.12.14–22
COLLECT_DOT = f'{w0:%Y.%m.%d}–{w1:%m.%d}'                                     # 2026.12.14–12.23
assert w0.month == d1.month == 12
E, OBS = g['events'], g['observations']
EV, OB = f(E), f(OBS)
assert OBS == 2 * E and sum(g['daily'].values()) == E and len(g['daily']) == NDAYS
first, last = p_utc(g['firstEvent']) + KST, p_utc(g['lastEvent']) + KST
assert w0 <= first < w0 + dt.timedelta(minutes=5) and w1 - dt.timedelta(minutes=5) < last < w1
EXC = g['excluded']
EXC_SUM = sum(EXC.values())
assert g['uniqueInWindow'] - EXC_SUM == E
h = g['health']
assert h['failedPolls'] == len(FAILED_POLLS) and h['fetchWarnings'] == WARN_IN_FAILED + WARN_RECOVERED
# every quiet stretch (> 4 min without any event) lies around the 08:00 KST maintenance
maint = collections.defaultdict(float)
for q in h['quietStretches']:
    day, t = q['fromKst'].split()
    assert '07:50:00' <= t <= '08:40:00' and q['toKst'].split()[1] <= '08:40:00', q   # no outage and no other lull
    maint[day] += (pk(q['toKst']) - pk(q['fromKst'])).total_seconds() / 60
assert sorted(maint) == list(g['daily']), 'a maintenance window on every day'
QUIET_FROM = min(q['fromKst'].split()[1] for q in h['quietStretches'])
QUIET_TO = max(q['toKst'].split()[1] for q in h['quietStretches'])
assert '07:50:00' <= QUIET_FROM and QUIET_TO <= '08:30:00', (QUIET_FROM, QUIET_TO)
MAINT_LO, MAINT_HI = round(min(maint.values())), round(max(maint.values()))
CHK = p_utc(CHECKED) + KST
VERSION_ID = f'{CHK:%Y%m%d-%H%M%S}'
assert VERSION_ID.startswith('20261223-')

# ------------------------------------------------------------------ market figures
since, until = dt.date.fromisoformat(MM['since']), dt.date.fromisoformat(MM['until'])
fresh = dt.date.fromisoformat(MM['fresh'])
MDAYS = MM['days']
assert (since, until, MDAYS) == (dt.date(2026, 12, 10), dt.date(2026, 12, 23), 14) and 'ordersBefore' not in MM and 'windowNote' not in MM
assert fresh == until - dt.timedelta(days=7) and since < fresh
WEAK_BEFORE = fresh - dt.timedelta(days=1)                                                # last trade on/before 12/15 = over a week old
M_SLASH = f'{since.month}/{since.day}–{until.month}/{until.day}'                        # 12/10–12/23
M_KO = f'{since.month}월 {since.day}일–{until.month}월 {until.day}일'                    # 12월 10일–12월 23일
M_DOT = f'{since:%Y.%m.%d}–{until:%m.%d}'                                               # 2026.12.10–12.23
t_fetch = p_utc(MM['histFetched'][0]) + KST
FETCH_HM = f'{t_fetch:%H:%M}'
assert t_fetch.date() == dt.date(2026, 12, 23) and p_utc(MM['histFetched'][0]).date() == until
CNT = MM['counts']
PRICED = CNT['city'] + CNT['bmOnly']
assert PRICED == MS['priced'] and CNT['exists'] == 2243 and CNT['noTier'] == 493 and MS['refIds'] == 10
BM_RATIO = f"{MS['bmOverCityMedian']:.1f}"
assert MS['bmAboveCityPairs'] / MS['bmOverCityPairs'] > 0.85                           # "대체로 도시보다 높게"


def prem(q):
    x = (MS['qualityPremiumMedian'][str(q)] - 1) * 100
    return f'+{x:.1f}%' if abs(x) < 1 else f'+{x:.0f}%'


DROP_SHARE = f"{MS['droppedCityUnitShare'] * 100:.2f}%"
ubd = MS['cityUnitsByDay']
LAST_EMPTY = MM['until'] not in ubd                                                    # fetched early in the UTC day: no city trade yet in the last bucket
assert sum(ubd.values()) == MS['cityUnits'] and min(ubd) == MM['since'] and len(ubd) == MDAYS - LAST_EMPTY
assert max(ubd) == (until - dt.timedelta(days=1) if LAST_EMPTY else until).isoformat()
EARLY_TO, LATE_FROM = since + dt.timedelta(days=6), until - dt.timedelta(days=2)       # first seven days / last three days
EARLY = sum(v for k, v in ubd.items() if k <= EARLY_TO.isoformat()) / MS['cityUnits']
LATE = sum(v for k, v in ubd.items() if k >= LATE_FROM.isoformat()) / MS['cityUnits']
assert EARLY > 0.5 > LATE, (EARLY, LATE)                                                # "앞쪽의 가격을 더 많이 반영"
COLLECTED = MM['collectedLabel']                                                        # 2026.12.23 HH:MM–HH:MM(한국 시간)
assert COLLECTED.startswith('2026.12.23 ') and COLLECTED.endswith('(한국 시간)')

# cells that had a price on the 12/14 page but have none now (and the other way round): is it only the moving window?
priced = lambda c: bool(c) and (bool(c.get('p')) or 'b' in c)
last_trade = lambda c: max(([c['l']] if c.get('p') else []) + ([c['b'][2]] if 'b' in c else []))
LOST, GAINED, LOST_LAST = 0, 0, []
for it in d0['items']:
    for tier, c0 in it['market']['t'].items():
        c1 = mk['items'][it['id']]['t'][tier]
        assert bool(c0) == bool(c1), (it['id'], tier)
        if priced(c0) and not priced(c1):
            LOST += 1
            LOST_LAST.append(last_trade(c0))
        GAINED += priced(c1) and not priced(c0)
OLD_PRICED = old_mk['counts']['city'] + old_mk['counts']['bmOnly']
assert OLD_PRICED - LOST + GAINED == PRICED < OLD_PRICED
assert max(LOST_LAST) < MM['since'], 'a cell with a trade inside the overlapping days disappeared: the fetch may be incomplete'

# ------------------------------------------------------------------ items
EXTRA = {'offhand', 'cape', 'bag', 'potion', 'food', 'mount'}
STATIC = lambda i: {k: v for k, v in i.items() if k not in ('count', 'winner', 'victim', 'share', 'rank', 'co', 'market', 'pvp')}
moves = []
prev_hist = dict(m['rankHistory'][-1]['ranks'])
for it in d['items']:
    s = g['items'][it['id']]
    for k in ('count', 'winner', 'victim', 'share', 'rank'):
        it[k] = s[k]
    if it['kind'] in EXTRA:
        assert set(it['pvp']) == {'count', 'winner', 'victim', 'rank', 'share'}
        it['pvp'] = {'count': s['count'], 'winner': s['winner'], 'victim': s['victim'], 'rank': s['rank'], 'share': s['share']}
        assert it.get('co') is None
    else:
        it['co'] = {slot: v for slot, v in g['co'].get(it['id'], {}).items() if slot != 'bag'}
    it['market'] = mk['items'][it['id']]
    pr = prev_hist.get(it['id'])
    if pr and s['rank']:
        moves.append((it['id'], it['ko'], it['kind'], it.get('slot'), pr, s['rank'], s['count']))
for i, j in zip(d['items'], d0['items']):
    assert STATIC(i) == STATIC(j), i['id']                  # no game-data change since 11/26
assert d['spells'] == d0['spells'] and d['images'] == d0['images']

# ------------------------------------------------------------------ meta
m['events'], m['denominator'], m['period'] = E, OBS, DOT
m['daily'] = list(g['daily'].values())
m['dailyLabels'] = list(g['daily'])
m['missing'] = {s: g['armor'][s]['missing'] for s in ('HEAD', 'ARMOR', 'SHOES')}
m['gathering'] = {s: g['armor'][s]['gathering'] for s in ('HEAD', 'ARMOR', 'SHOES')}
old_weapons = dict(m['weapons'])
m['weapons'].update(events=E, denominator=OBS, missing=g['weapons']['missing'], outside=g['weapons']['outside'], count=g['weapons']['mapped'])
m['periodKstLabel'] = f'{first:%Y.%m.%d %H:%M:%S}–{last:%Y.%m.%d %H:%M:%S} (한국 시간)'
m['shortPeriod'], m['timeLabel'] = SLASH, SLASH_FULL
m['sampleCheckedAt'] = CHECKED
m['versionId'], m['versionDate'] = VERSION_ID, VERSION_DATE
m['checkedDate'] = VERSION_DATE                                    # numbers were re-compared: no new extract (dumpDate/numericUpdate stay 2026.11.26)
assert (m['dumpDate'], m['commit'], m['numericUpdate']) == ('2026.11.26', P5, '2026.11.26')
m['numericCheckedDate'] = VERSION_DATE
POLL_SUMMARY = (f"확인 {f(h['polls'])}회 중 {len(FAILED_POLLS)}회({FAILED_WHEN})는 공식 API의 일시적인 서버 오류(502)로 실패했지만, "
                '그다음 성공한 확인이 놓친 구간보다 앞까지 다시 읽어 빠진 기록은 없습니다. '
                f'그 밖의 일시적인 서버 오류 {WARN_RECOVERED}회는 같은 확인 안에서 다시 받아 채웠습니다. '
                f'{SHORT_WHEN}에는 기록이 몰려 겹쳐 읽는 여유분(3분)을 각각 {SHORT_TXT} 덜 읽었지만, '
                '읽은 구간 자체는 직전 확인과 겹쳐 끊기지 않았습니다.')
pv = m['pvpExtras']
prev_pv = {'source': pv['source'], 'method': pv['method'], 'eventsCount': pv['eventsCount'], 'observations': pv['observations'],
           'periodFrom': pv['periodFrom'], 'periodTo': pv['periodTo'], 'windowKst': pv['windowKst']}
assert prev_pv['eventsCount'] == PREV['events']
pv.update(checkedAt=CHECKED, periodFrom=g['firstEvent'], periodTo=g['lastEvent'], windowKst=g['windowKst'], uniqueEvents=g['uniqueInWindow'],
          excluded=EXC, eventsCount=E, observations=OBS, polls=h['polls'], failedPolls=h['failedPolls'], fetchWarnings=h['fetchWarnings'],
          runs=h['runs'], pollSummary=POLL_SUMMARY, outages=[], quietStretches=h['quietStretches'], collectionGaps=[],
          kinds=g['extras'], previous=prev_pv, overlapShortfalls=OVERLAP_SHORT, failedPollDetails=FAILED_POLLS)
for k, xk in m['extraKinds'].items():
    xk['hint'] = sub(xk['hint'], f"{O['ko']} 단독 가해자", f'{KO} 단독 가해자', 1, k)
    e = g['extras'][k]
    new_note = re.sub(re.escape(O['slash']) + r' 단독 처치 표본 · 장착 [\d,]+회 · 도감 밖 [\d,]+회',
                      f"{SLASH} 단독 처치 표본 · 장착 {f(e['equipped'])}회 · 도감 밖 {f(e['outsideCount'])}회", xk['note'])
    assert new_note != xk['note'], k
    xk['note'] = new_note
m['coUsage']['window'] = g['windowKst']
m['coUsage']['anchors'] = len(g['co'])
ranks, counts = {}, {}
for it in d['items']:
    ranks[it['id']], counts[it['id']] = it['rank'], it['count']
sample_label = f'{first:%m/%d %H:%M:%S}–{last:%m/%d %H:%M:%S} KST · {EV}건'
m['rankHistory'].append({'id': VERSION_ID, 'date': VERSION_DATE, 'label': f'{VERSION_DATE} · {SLASH} 공식 API 표본', 'ranks': ranks, 'counts': counts,
                         'samples': {k: sample_label for k in ranks}, 'source': pv['source'], 'eventsCount': E, 'observations': OBS,
                         'sequence': 11})
DROPPED_VERSION = m['rankHistory'][0]
assert DROPPED_VERSION['id'] == '20261006' and DROPPED_VERSION['label'] == '2026.10.06 이전 버전'
m['rankHistory'] = m['rankHistory'][-10:]                        # same as the app's RankHistory.retainVersions (MAX_VERSIONS = 10)
assert [v['sequence'] for v in m['rankHistory']] == list(range(2, 12))
m['market'] = dict(MM)
m['market']['previous'] = {k: old_mk[k] for k in ('since', 'until', 'histFetched', 'ordersFetched', 'counts', 'dropped')}
m['review20261223'] = {
    'date': VERSION_DATE, 'timezone': 'Asia/Seoul', 'sample': f'{SLASH} KST official API (after Patch 5)', 'windowKst': g['windowKst'],
    'days': NDAYS, 'events': E, 'observations': OBS, 'uniqueInWindow': g['uniqueInWindow'], 'excluded': EXC, 'health': h,
    'maintenanceMinutes': {k: round(v, 1) for k, v in sorted(maint.items())}, 'quietRangeKst': [QUIET_FROM, QUIET_TO],
    'outages': [], 'collectionGaps': [], 'overlapShortfalls': OVERLAP_SHORT, 'failedPolls': FAILED_POLLS,
    'fetchWarnings': {'total': h['fetchWarnings'], 'insideFailedPolls': WARN_IN_FAILED, 'retriedInSamePoll': WARN_RECOVERED, 'error': 'HTTP 502'},
    'rankHistoryDropped': {'id': DROPPED_VERSION['id'], 'label': DROPPED_VERSION['label'], 'sequence': DROPPED_VERSION['sequence']},
    'dataDate': '2026.11.26', 'latestCommit': P5, 'newExtract': False,
    'patchCheck': 'no patch after Dragonfire Patch 5 (patch list checked 2026-12-23: newest entries are Patch 5 and its combat balance notes, '
                  '2026-11-26); ao-bin-dumps HEAD still d277a5c; spells/images/static item fields identical to the 12/14 page',
    'qwCheck': QW_CHECK, 'market': {'stats': MS, 'window': [MM['since'], MM['until']], 'pricedBefore': OLD_PRICED, 'lost': LOST, 'gained': GAINED,
                                    'lostLastTradeMax': max(LOST_LAST),
                                    'rule': 'last 14 UTC days up to the fetch day (no patch inside); sell orders seen at collection'},
}
if qa:
    m['review20261223']['qa'] = qa

# ------------------------------------------------------------------ static page text: head, hero, banner, catalog hints
H = sub(H, '<title>알비온 장비 도감 · 342종 · 2026.12.14 업데이트</title>', f'<title>알비온 장비 도감 · 342종 · {VERSION_DATE} 업데이트</title>')
H = sub(H, '<div class="eyebrow">ASIA · 10-DAY OFFICIAL API SAMPLE</div>', f'<div class="eyebrow">ASIA · {NDAYS}-DAY OFFICIAL API SAMPLE</div>')
H = sub(H, f'<div><strong>{f(O["events"])}</strong><small>단독 가해자 기록</small></div><div><strong>10일</strong><small>2026.12.04–13</small></div>',
        f'<div><strong>{EV}</strong><small>단독 가해자 기록</small></div><div><strong>{DAYS_LABEL}</strong><small>{DOT_SHORT}</small></div>')
H = sub(H, f'<div class="sample-foot">아시아 서버 · {O["ko"]} 기록 · ', f'<div class="sample-foot">아시아 서버 · {KO} 기록 · ')
H = sub(H, f'<span><b>2026.12.14 업데이트</b>장착 순위·비중과 같이 많이 쓰는 장비 TOP 3를 {O["ko"]} 10일 표본(단독 처치 {f(O["events"])}건)으로 다시 매기고, '
           '시세는 최근 14일(12/1–12/14)의 거래로 새로 받았습니다. 새 패치가 없어 설명·수치는 11월 26일(패치 5) 기준 그대로입니다.</span>',
        f'<span><b>{VERSION_DATE} 업데이트</b>장착 순위·비중과 같이 많이 쓰는 장비 TOP 3를 {KO} {DAYS_LABEL} 표본(단독 처치 {EV}건)으로 다시 매기고, '
        f'시세는 최근 {MDAYS}일({M_SLASH})의 거래로 새로 받았습니다. 새 패치가 없어 설명·수치는 11월 26일(패치 5) 기준 그대로입니다.</span>')
H = sub(H, f'<p id="resultNote">비중은 각 장비 슬롯의 전체 장착 기회 {f(O["obs"])}회 기준입니다.</p>', f'<p id="resultNote">비중은 각 장비 슬롯의 전체 장착 기회 {OB}회 기준입니다.</p>')
H = sub(H, '시세는 아시아 서버의 최근 14일(12/1–12/14) 실제 거래 평균입니다.', f'시세는 아시아 서버의 최근 {MDAYS}일({M_SLASH}) 실제 거래 평균입니다.')
assert H.count('시세는 아시아 서버에서 최근 14일 동안 실제로 거래된 평균 가격(실버)입니다.') == 1 and MDAYS == 14
H = sub(H, '이번 자료에서는 대체로 도시보다 높게(중앙값 약 1.6배) 사 갔습니다.', f'이번 자료에서는 대체로 도시보다 높게(중앙값 약 {BM_RATIO}배) 사 갔습니다.')

# ------------------------------------------------------------------ sources page intro and update notes
H = sub(H, f'<p>2026년 12월 14일 기준으로 확인했습니다. 장착 순위는 공식 킬 기록 API로 직접 모은 {O["slashFull"]} 아시아 단독 처치 {f(O["events"])}건(패치 5 이후)을 사용합니다. '
           '수치와 신발 이동거리의 원본은 이날 확인한 최신 공개 추출본인 11월 26일 자료(드래곤파이어 패치 5 적용 후)입니다. '
           f'티어별 시세는 12월 14일 {O["fetchHM"]}쯤(한국 시간)에 따로 수집했습니다.',
        f'<p>{REVIEW_KO} 기준으로 확인했습니다. 장착 순위는 공식 킬 기록 API로 직접 모은 {SLASH_FULL} 아시아 단독 처치 {EV}건(패치 5 이후)을 사용합니다. '
        '수치와 신발 이동거리의 원본은 이날 확인한 최신 공개 추출본인 11월 26일 자료(드래곤파이어 패치 5 적용 후)입니다. '
        f'티어별 시세는 {REVIEW_DAY} {FETCH_HM}쯤(한국 시간)에 따로 수집했습니다.')

SEC = '<section class="reading-panel feature-review" id="featureReview"><h2>2026년 12월 14일 업데이트</h2><ul>\n'
i0 = H.index(SEC)
END14 = (f'</ul><p>기준일: 2026.12.14 / 시세: 2026.12.01–12.14 거래(12.14 {O["fetchHM"]}쯤 수집) / 수치 원본: 2026.11.26 (d277a5c) / '
         '장착 표본: 2026.12.04–12.13 (패치 5 이후, 공식 API, 한국 시간).</p>\n')
i1 = H.index(END14, i0)
body14 = H[i0 + len(SEC):i1]
assert body14.count('<span id="featureQaText">') == 1 and body14.count('<li>') == 7 and H.count(END14) == 1
history14 = ('<details class="update-history"><summary>이전 기록 · 2026년 12월 14일 업데이트</summary><ul>\n'
             + body14.replace('<span id="featureQaText">', '<span>') + END14 + '</details>\n')
if qa:
    QA_TEXT = (f"실제 브라우저(Chromium)로 8개 분류의 카드·표·시세표와 정렬, 장비 {qa['detailsOpened']}종 상세의 시세·순위 변화·TOP 3 영역과 바로 가기, "
               f"패치 5 변경 스킬·천 몸통 상세, 비교 창, DPS·이동거리·1:1 순위 화면을 열어 스크립트 오류 {qa['scriptErrors']}건을 확인했습니다. "
               f"{qa['widths']}px 화면과 어두운 테마에서 가로 넘침이 없는지도 확인했습니다.")
else:
    QA_TEXT = '(검증 문장은 점검을 마친 뒤 채웁니다.)'
NEW_NOTES = (
    f'<section class="reading-panel feature-review" id="featureReview"><h2>{REVIEW_KO} 업데이트</h2><ul>\n'
    f'<li><b>새 표본</b>: 장착 순위·비중, 기타 장비 6종의 1:1 참고 순위, 같이 많이 쓰는 장비 TOP 3를 {KO}(한국 시간, {DAYS_LABEL}) 아시아 서버의 '
    f'단독 처치 {EV}건(승자·사망자 양측 {OB}회)으로 새로 매겼습니다. 패치 5 이후 세 번째 표본입니다.</li>\n'
    f'<li><b>새 시세</b>: Albion Online Data Project 아시아 서버 공개 API에서 {COLLECTED}에 받았습니다. 최근 {MDAYS}일({M_KO})의 실제 거래 평균입니다. '
    f'게임에 있는 {f(CNT["exists"])}칸 중 {f(PRICED)}칸에 가격이 있고(도시 거래 {f(CNT["city"])}칸, 암시장 거래만 있는 칸 {f(CNT["bmOnly"])}칸), '
    f'수집된 거래가 없는 {f(CNT["none"])}칸은 ‘–’, 게임에 없는 단계 {f(CNT["noTier"])}칸은 빈칸입니다. '
    f'가격 있는 칸이 직전 버전({f(OLD_PRICED)}칸)보다 줄었습니다. 새로 빠진 {f(LOST)}칸은 모두 마지막 거래가 {since.month}월 {since.day}일 전이라 이번 {MDAYS}일 기간 밖으로 나간 칸이고, '
    f'새로 가격이 생긴 칸은 {f(GAINED)}칸입니다. '
    '계산 기준은 아래 ‘티어별 시세 · 읽는 법과 계산 기준’에 있습니다.</li>\n'
    f'<li><b>설명·수치</b>: 바꾸지 않았습니다(11월 26일 드래곤파이어 패치 5 기준). {REVIEW_DAY} 확인 때 패치 5 뒤의 새 패치 공지와 새 게임 데이터 추출본은 없습니다'
    '(ao-bin-dumps 최신 커밋은 그대로 d277a5c).</li>\n'
    f'<li><b>빠진 시간</b>: 매일 아침 8시 전후({hm_ko(QUIET_FROM)}–{hm_ko(QUIET_TO)} 사이) 서버 점검 무렵에 하루 {MAINT_LO}–{MAINT_HI}분씩 기록 자체가 없습니다. '
    f'그 밖에 수집이 끊긴 구간은 없습니다. 확인 {f(h["polls"])}회 중 {len(FAILED_POLLS)}회({FAILED_WHEN})는 공식 API의 일시적인 서버 오류(502)로 실패했지만 '
    f'그다음 성공한 확인에서 놓친 구간을 모두 다시 읽었고, 그 밖의 오류 {WARN_RECOVERED}회는 같은 확인 안에서 다시 받아 채웠습니다. '
    f'{SHORT_WHEN}에는 기록이 몰려 겹쳐 읽는 여유분(3분)을 각각 {SHORT_TXT} 덜 읽었지만, 읽은 구간은 직전 확인과 겹쳐 끊기지 않았습니다.</li>\n'
    '<li><b>순위 변화</b>: 순위 옆 (▲·▼)와 최근 10개 버전 그래프에 이번 버전을 더했습니다. 기록이 10개를 넘어 가장 오래된 기록'
    '(2026.10.06 이전 버전: 무기·방어구 9/13–9/19, 기타 장비 10/3–10/4의 작은 표본)은 그래프에서 빠졌습니다. '
    f'직전 버전({PREV["label"]}, {PREV["days"]}, 단독 처치 {f(PREV["events"])}건)과 수집 방법·집계 기준이 같고 둘 다 패치 5 이후 표본입니다. '
    '장착 횟수가 적은 품목은 표본에 따라 순위가 크게 흔들릴 수 있습니다.</li>\n'
    f'<li><b>Q·W 순위</b>: 이번에도 만들 수 없었습니다. 공식 킬 기록의 스킬 칸은 {REVIEW_DAY} 확인 때도 모두 비어 있습니다(최근 기록 {QW_CHECK["events"]}건의 장비 {f(QW_CHECK["equipment"])}개 모두 빈 값).</li>\n'
    '<li><b>검증</b>: 순위·비중과 같이 많이 쓰는 장비 TOP 3는 원본 기록에서 따로 다시 세어 342종 모두 일치했고, '
    f'시세는 아이템 ID {f(MS["idsQueried"])}개 전부를 저장해 둔 API 응답에서 별도 코드로 다시 계산해 차이 0건을 확인했으며, 그 아이템 ID가 모두 지금 게임 데이터(d277a5c)의 아이템 목록에 있는지도 대조했습니다. '
    '스킬·이미지와 장비의 고정 정보는 12월 14일판과 한 글자도 다르지 않습니다. '
    f'<span id="featureQaText">{QA_TEXT}</span></li>\n'
    f'</ul><p>기준일: {VERSION_DATE} / 시세: {M_DOT} 거래({t_fetch:%m.%d} {FETCH_HM}쯤 수집) / 수치 원본: 2026.11.26 (d277a5c) / '
    f'장착 표본: {DOT} (패치 5 이후, 공식 API, 한국 시간).</p>\n'
)
H = H[:i0] + NEW_NOTES + history14 + H[i1 + len(END14):]
H = sub(H, '현재 표본과 이번 변경 사항은 위 12월 14일 업데이트를 기준으로 읽으세요.', f'현재 표본과 이번 변경 사항은 위 {REVIEW_DAY} 업데이트를 기준으로 읽으세요.')

# ------------------------------------------------------------------ market panel
H = sub(H, f'<li><b>수집</b>: {O["collected"]}. 아이템 ID 2,243개(여덟 단계)와 참고 티어 10개를 한 번에 조회했습니다.</li>',
        f'<li><b>수집</b>: {COLLECTED}. 아이템 ID {f(CNT["exists"])}개(여덟 단계)와 참고 티어 {MS["refIds"]}개를 한 번에 조회했습니다.</li>')
H = sub(H, '<li><b>기간</b>: 12월 1일–12월 14일, 14일. 최근 14일을 기본으로 하되 그 안에 밸런스 패치가 있으면 패치 다음 날부터 셉니다'
           '(이번 기간에는 패치가 없어 14일을 모두 썼고, 12월 4일판은 패치 5 다음 날인 11월 27일부터 7일이었습니다). '
           '날짜는 UTC 일별 묶음이라 한국 시간 오전 9시에 하루가 바뀝니다. 마지막 묶음(14일)은 수집 시점까지라 도시 거래 기록이 아직 없습니다.</li>',
        f'<li><b>기간</b>: {M_KO}, {MDAYS}일. 최근 14일을 기본으로 하되 그 안에 밸런스 패치가 있으면 패치 다음 날부터 셉니다'
        '(이번 기간에는 패치가 없어 14일을 모두 썼습니다). '
        f'날짜는 UTC 일별 묶음이라 한국 시간 오전 9시에 하루가 바뀝니다. 마지막 묶음({until.day}일)은 수집 시점까지'
        + ('라 도시 거래 기록이 아직 없습니다.</li>' if LAST_EMPTY else '입니다.</li>'))
H = sub(H, '이번 자료의 도시 거래 개수는 12월 1–7일(앞 7일)이 76%, 12월 12–14일이 2%여서 평균은 기간 앞쪽의 가격을 더 많이 반영합니다.',
        f'이번 자료의 도시 거래 개수는 {since.month}월 {since.day}–{EARLY_TO.day}일(앞 7일)이 {EARLY * 100:.0f}%, {LATE_FROM.month}월 {LATE_FROM.day}–{until.day}일이 {LATE * 100:.0f}%여서 '
        '평균은 기간 앞쪽의 가격을 더 많이 반영합니다.')
assert EARLY_TO.month == since.month and LATE_FROM.month == until.month
H = sub(H, '두 값이 모두 있는 장비에서 암시장 평균은 도시 평균의 중앙값 약 1.6배였습니다.', f'두 값이 모두 있는 장비에서 암시장 평균은 도시 평균의 중앙값 약 {BM_RATIO}배였습니다.')
H = sub(H, '같은 도시·날짜에서 일반 품질 대비 중앙값이 좋음 +0.5%, 뛰어남 +5%, 우수함 +32%, 걸작 +100%라서 우수함·걸작은 뺐습니다.',
        f'같은 도시·날짜에서 일반 품질 대비 중앙값이 좋음 {prem(2)}, 뛰어남 {prem(3)}, 우수함 {prem(4)}, 걸작 {prem(5)}라서 우수함·걸작은 뺐습니다.')
H = sub(H, f'이상 거래로 보고 뺐습니다(도시 {f(old_mk["dropped"]["city"])}개 · 암시장 {f(old_mk["dropped"]["bm"])}개, 도시 거래 개수 기준 1.08%).',
        f'이상 거래로 보고 뺐습니다(도시 {f(MM["dropped"]["city"])}개 · 암시장 {f(MM["dropped"]["bm"])}개, 도시 거래 개수 기준 {DROP_SHARE}).')
H = sub(H, '<li><b>흐린 숫자</b>: 거래가 10개 미만이거나 마지막 거래가 12월 6일 이전(1주 넘게 지남)인 값입니다. 참고용으로 읽어 주세요.</li>',
        f'<li><b>흐린 숫자</b>: 거래가 10개 미만이거나 마지막 거래가 {WEAK_BEFORE.month}월 {WEAK_BEFORE.day}일 이전(1주 넘게 지남)인 값입니다. 참고용으로 읽어 주세요.</li>')
KIND_KO = [('armor', '방어구'), ('weapon', '무기'), ('offhand', '보조 장비'), ('cape', '망토'), ('bag', '가방'), ('potion', '물약'), ('food', '음식'), ('mount', '탈것')]
t0 = H.index('<tbody><tr><td>방어구</td><td>84</td><td>672</td>')
t1 = H.index('</tbody></table><p class="table-note">한 품목은 여덟 칸', t0)
rows = ''
tot = collections.Counter()
for k, ko in KIND_KO:
    s = MS['byKind'][k]
    vals = [s['items'], s['exists'], s.get('city', 0), s.get('bmOnly', 0), s.get('none', 0), s.get('noTier', 0)]
    for key, v in zip(('items', 'exists', 'city', 'bmOnly', 'none', 'noTier'), vals):
        tot[key] += v
    rows += f'<tr><td>{ko}</td>' + ''.join(f'<td>{f(v)}</td>' for v in vals) + '</tr>'
assert [tot[k] for k in ('exists', 'city', 'bmOnly', 'none', 'noTier')] == [CNT['exists'], CNT['city'], CNT['bmOnly'], CNT['none'], CNT['noTier']] and tot['items'] == 342
rows += '<tr><th>합계</th>' + ''.join(f'<th>{f(tot[k])}</th>' for k in ('items', 'exists', 'city', 'bmOnly', 'none', 'noTier')) + '</tr>'
H = H[:t0] + '<tbody>' + rows + H[t1:]
H = sub(H, f'거래 기록이 없는 칸 중 {f(old_mk["counts"]["noneWithOrder"])}칸은 판매 요청서만 확인돼 상세에 참고로 표시합니다.',
        f'거래 기록이 없는 칸 중 {f(CNT["noneWithOrder"])}칸은 판매 요청서만 확인돼 상세에 참고로 표시합니다.')

# ------------------------------------------------------------------ patch panel, method grid, sources, footer
H = sub(H, f'<p class="table-note">현재 장착 순위는 패치 5 적용 뒤인 {O["ko"]} 기록(공식 API로 실시간 수집)입니다.',
        f'<p class="table-note">현재 장착 순위는 패치 5 적용 뒤인 {KO} 기록(공식 API로 실시간 수집)입니다.')
H = sub(H, f'<h2>아시아 · {O["ko"]} · {f(O["events"])}건 · 패치 5 이후</h2>', f'<h2>아시아 · {KO} · {EV}건 · 패치 5 이후</h2>')
H = sub(H, f'<li>한국 시간 12월 4일 0시부터 13일 24시까지 10일입니다. 모두 11월 26일 패치 5 적용 뒤의 기록입니다. 실제 포함 기록: {O["periodKst"]}.</li>',
        f'<li>한국 시간 {w0.month}월 {w0.day}일 0시부터 {d1.day}일 24시까지 {DAYS_LABEL}입니다. 모두 11월 26일 패치 5 적용 뒤의 기록입니다. '
        f'실제 포함 기록: {m["periodKstLabel"]}.</li>')
OX = O['excluded']
H = sub(H, f'기간 안 고유 기록 {f(O["unique"])}건 중 조건 미충족 {f(sum(OX.values()))}건(가해자 2명 이상 {f(OX["not_single_participant"])}건, '
           f'그룹 2명 이상 {f(OX["not_single_group_member"])}건, 명단 불일치 {f(OX["roster_not_matching_killer"])}건)을 제외했습니다.',
        f'기간 안 고유 기록 {f(g["uniqueInWindow"])}건 중 조건 미충족 {f(EXC_SUM)}건(가해자 2명 이상 {f(EXC["not_single_participant"])}건, '
        f'그룹 2명 이상 {f(EXC["not_single_group_member"])}건, 명단 불일치 {f(EXC["roster_not_matching_killer"])}건)을 제외했습니다.')
H = sub(H, f'<li>승자·사망자 양측을 모두 세어 부위당 {f(O["obs"])}회입니다.', f'<li>승자·사망자 양측을 모두 세어 부위당 {OB}회입니다.')
H = sub(H, f'aria-label="{O["ko"]} 날짜별 단독 가해자 표본 {f(O["events"])}건"', f'aria-label="{KO} 날짜별 단독 가해자 표본 {EV}건"')


def table_rows(obs, missing, gathering, w_mapped, w_out, w_missing):
    for s in ('HEAD', 'ARMOR', 'SHOES'):
        assert obs - gathering[s] - missing[s] > 0
    assert w_mapped + w_out + w_missing == obs
    return ('<tbody>' + ''.join(f'<tr><td>{ko}</td><td>{f(obs - gathering[s] - missing[s])}</td><td>{f(gathering[s])}</td><td>{f(missing[s])}</td></tr>'
                                for s, ko in (('HEAD', '머리'), ('ARMOR', '몸통'), ('SHOES', '신발')))
            + f'<tr><td>무기</td><td>{f(w_mapped)}</td><td>{f(w_out)}</td><td>{f(w_missing)}</td></tr></tbody>')


old_tbl = table_rows(O['obs'], d0['meta']['missing'], d0['meta']['gathering'], old_weapons['count'], sum(old_weapons['outside'].values()), old_weapons['missing'])
arm = g['armor']
assert all(arm[s]['mapped'] + arm[s]['gathering'] + arm[s]['missing'] == OBS for s in arm)
H = sub(H, old_tbl, table_rows(OBS, m['missing'], m['gathering'], g['weapons']['mapped'], sum(g['weapons']['outside'].values()), g['weapons']['missing']))
H = sub(H, f'<li>무기·방어구 비중 = 품목 장착 횟수 ÷ {f(O["obs"])}.', f'<li>무기·방어구 비중 = 품목 장착 횟수 ÷ {OB}.')
H = sub(H, '<li>순위 이력의 이전 버전은 11/26 19:30–12/3 공식 API 표본(80,239건, 패치 5 이후), ',
        f'<li>순위 이력의 이전 버전은 {PREV["label"]} 공식 API 표본({f(PREV["events"])}건, 패치 5 이후), 11/26 19:30–12/3 공식 API 표본(80,239건, 패치 5 이후), ')
H = sub(H, '10/1–10/7 Deathfeed 아시아 저장 로그(85,716건), 그 전의 작은 표본(무기·방어구 9/13–9/19의 5,730건, 기타 장비 10/3–10/4의 242건)입니다.',
        '10/1–10/7 Deathfeed 아시아 저장 로그(85,716건)입니다.')
H = sub(H, '앞의 일곱 버전은 이번 버전과 수집 방법·집계 기준이 같고(10/23–10/29와 10/17–10/22는 패치 4 이전, 11/2부터 11/25까지의 네 버전은 패치 4 이후·패치 5 이전, '
           '11/26 19:30–12/3은 패치 5 이후), 그보다 앞선 버전은',
        '앞의 여덟 버전은 이번 버전과 수집 방법·집계 기준이 같고(10/23–10/29와 10/17–10/22는 패치 4 이전, 11/2부터 11/25까지의 네 버전은 패치 4 이후·패치 5 이전, '
        f'11/26 19:30–12/3과 {PREV["label"]}은 패치 5 이후), 그보다 앞선 버전(10/1–10/7)은')
H = sub(H, f'10월 16일부터 4분마다 최신 기록을 읽어 중복 없이 저장했고, {O["ko"]} 고유 기록 {f(O["unique"])}건(패치 5 이후)을 집계했습니다. 게임 서버 전수 통계는 아닙니다. '
           '직전 일곱 버전(11/26 19:30–12/3, 11/19–11/25, 11/13–11/18, 11/5–11/12, 11/2–11/4, 10/23–10/29, 10/17–10/22)도 같은 방법으로 모았고',
        f'10월 16일부터 4분마다 최신 기록을 읽어 중복 없이 저장했고, {KO} 고유 기록 {f(g["uniqueInWindow"])}건(패치 5 이후)을 집계했습니다. 게임 서버 전수 통계는 아닙니다. '
        f'직전 여덟 버전({PREV["label"]}, 11/26 19:30–12/3, 11/19–11/25, 11/13–11/18, 11/5–11/12, 11/2–11/4, 10/23–10/29, 10/17–10/22)도 같은 방법으로 모았고')
H = sub(H, '패치 5 수치 반영: 2026.11.26 · 수치 재대조: 2026.12.14(새 추출본 없음, 수치 원본은 11월 26일).',
        f'패치 5 수치 반영: 2026.11.26 · 수치 재대조: {VERSION_DATE}(새 추출본 없음, 수치 원본은 11월 26일).')
H = sub(H, '2026.12.14(한국 시간) 재확인 시 저장소 최신 커밋은 그대로 2026.11.26 추출본(d277a5c)입니다.',
        f'{VERSION_DATE}(한국 시간) 재확인 시 저장소 최신 커밋은 그대로 2026.11.26 추출본(d277a5c)입니다.')
H = sub(H, '<div>확인·업데이트 2026.12.14 · 시세 수집 2026.12.14 · 수치 원본 2026.11.26 · 표본 수집 2026.12.04–12.14 (한국 시간)<br>',
        f'<div>확인·업데이트 {VERSION_DATE} · 시세 수집 {t_fetch:%Y.%m.%d} · 수치 원본 2026.11.26 · 표본 수집 {COLLECT_DOT} (한국 시간)<br>')

# ------------------------------------------------------------------ app script
J = sub(J, '시세: 2026.12.14 수집(아시아 서버).', f'시세: {t_fetch:%Y.%m.%d} 수집(아시아 서버).', 1, 'J')
J = sub(J, '공개 최신 원본 확인 2026.12.14 · 장착 빈도는 ${esc(RAW.meta.shortPeriod)} 단독 처치 표본 · 시세 2026.12.14 수집',
        f'공개 최신 원본 확인 {VERSION_DATE} · 장착 빈도는 ${{esc(RAW.meta.shortPeriod)}} 단독 처치 표본 · 시세 {t_fetch:%Y.%m.%d} 수집', 1, 'J')
assert J.count('최근 14일') == 9 and '최근 7일' not in J
J = sub(J, '직전 버전(11/26 19:30–12/3)과 수집 방법·집계 기준이 같고 둘 다 패치 5 이후 표본입니다.',
        f'직전 버전({PREV["label"]})과 수집 방법·집계 기준이 같고 둘 다 패치 5 이후 표본입니다.', 1, 'J')

# ------------------------------------------------------------------ write
Dn = json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
open(OUT, 'w', encoding='utf-8').write(H + Dn + J)
json.dump(moves, open(OUT + '.moves.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('written', OUT, len((H + Dn + J).encode('utf-8')), 'bytes | version', VERSION_ID, '| events', E, '| days', DAYS_LABEL, '| maint', MAINT_LO, MAINT_HI,
      QUIET_FROM, QUIET_TO, '| market', M_DOT, PRICED, 'last empty', LAST_EMPTY, '| early/late', round(EARLY, 4), round(LATE, 4), '| weak before', WEAK_BEFORE,
      '| lost/gained', LOST, GAINED, max(LOST_LAST), '| premiums', [prem(q) for q in (2, 3, 4, 5)], '| drop', DROP_SHARE, '| bm', BM_RATIO)
