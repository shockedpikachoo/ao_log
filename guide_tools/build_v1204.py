"""Build the 2026-12-04 guide from the 2026-11-26 page: first sample after Dragonfire Patch 5.

  * ranking sample: 2026-11-26 19:30 - 12-04 00:00 KST (after Patch 5; ~7.2 days), rank history v9;
  * prices: the UTC days after the patch day (11/27-12/03, 7 days), sell orders of the last 24 h before the order fetch;
  * game data unchanged (ao-bin-dumps d277a5c, Patch 5): skill/item data must be identical to the 11/26 page;
  * the "패치 5 이전" labels of the 11/26 page are removed (meta.sampleNote, meta.market.windowNote, texts).

Usage: python3 -I build_v1204.py <11/26 page> <agg.json> <market.json> <checked UTC> <qa.json or -> <out.html>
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
assert m['versionDate'] == '2026.11.26' and len(m['rankHistory']) == 8, 'template must be the 11/26 page'
assert m['sampleNote'] == '패치 5 이전' and m['market']['windowNote'] == '패치 5 이전'


def sub(text, old, new, n=1, where=''):
    c = text.count(old)
    assert c == n, (where, c, n, old[:160])
    return text.replace(old, new)


f = lambda n: f'{n:,}'
KST = dt.timedelta(hours=9)
p_utc = lambda s: dt.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ')

# ------------------------------------------------------------------ constants of this version
VERSION_DATE, REVIEW_KO, REVIEW_DAY = '2026.12.04', '2026년 12월 4일', '12월 4일'
PREV = {'label': '11/19–11/25', 'days': 7, 'events': 78761}
QW_CHECK = {'at': '2026-12-04 01:43 KST', 'events': 280, 'equipment': 4410, 'withActiveSpells': 0, 'withPassiveSpells': 0}
P5 = 'd277a5cf8a76535f1dccadbf35b36350ae2665aa'
WARN_AT = '12월 3일 2시 53분'                     # the one 504 page fetch, retried in the same poll

# ------------------------------------------------------------------ sample figures
assert g['windowKst'] == ['2026-11-26T19:30', '2026-12-04T00:00']
w0 = dt.datetime.strptime(g['windowKst'][0], '%Y-%m-%dT%H:%M')
w1 = dt.datetime.strptime(g['windowKst'][1], '%Y-%m-%dT%H:%M')
d1 = w1 - dt.timedelta(days=1)
HOURS = (w1 - w0).total_seconds() / 3600
DAYS_LABEL = f'{HOURS / 24:.1f}일'                                          # 7.2일
KO = f'{w0.month}월 {w0.day}일 {w0:%H:%M}–{d1.month}월 {d1.day}일'          # 11월 26일 19:30–12월 3일
SLASH = f'{w0.month}/{w0.day} {w0:%H:%M}–{d1.month}/{d1.day}'                # 11/26 19:30–12/3
DOT = f'{w0:%Y.%m.%d} {w0:%H:%M}–{d1:%m.%d}'                                 # 2026.11.26 19:30–12.03
DOT_DAYS = f'{w0:%Y.%m.%d}–{d1:%m.%d}'                                       # 2026.11.26–12.03
COLLECT_DOT = f'{w0:%Y.%m.%d}–{w1:%m.%d}'                                    # 2026.11.26–12.04
E, OBS = g['events'], g['observations']
EV, OB = f(E), f(OBS)
assert DAYS_LABEL == '7.2일' and OBS == 2 * E and sum(g['daily'].values()) == E and len(g['daily']) == 8
first, last = p_utc(g['firstEvent']) + KST, p_utc(g['lastEvent']) + KST
assert dt.datetime(2026, 11, 26, 19, 34) <= first < dt.datetime(2026, 11, 26, 19, 40) and w1 - dt.timedelta(minutes=5) < last < w1
EXC = g['excluded']
EXC_SUM = sum(EXC.values())
assert g['uniqueInWindow'] - EXC_SUM == E
h = g['health']
assert h['failedPolls'] == 0 and h['fetchWarnings'] == 1
maint, other = {}, []
pk = lambda s: dt.datetime.strptime('2026/' + s, '%Y/%m/%d %H:%M:%S')
for q in h['quietStretches']:
    day, t = q['fromKst'].split()
    if '07:50:00' <= t <= '08:01:00':
        assert day not in maint, q
        maint[day] = (pk(q['toKst']) - pk(q['fromKst'])).total_seconds() / 60
    else:
        other.append(q)
assert not other, other                                     # no outage and no lull in this window
assert sorted(maint) == [k for k in g['daily'] if k != '11/26'], 'one maintenance window per full day'
MAINT_LO, MAINT_HI = round(min(maint.values())), round(max(maint.values()))
CHK = p_utc(CHECKED) + KST
VERSION_ID = f'{CHK:%Y%m%d-%H%M%S}'
assert VERSION_ID.startswith('20261204-')

# ------------------------------------------------------------------ market figures
since, until = dt.date.fromisoformat(MM['since']), dt.date.fromisoformat(MM['until'])
fresh = dt.date.fromisoformat(MM['fresh'])
MDAYS = MM['days']
assert (since, until, MDAYS) == (dt.date(2026, 11, 27), dt.date(2026, 12, 3), 7) and 'ordersBefore' not in MM
assert fresh < since, 'no trade in the window is older than a week'
M_SLASH = f'{since.month}/{since.day}–{until.month}/{until.day}'                       # 11/27–12/3
M_KO = f'{since.month}월 {since.day}일–{until.month}월 {until.day}일'                   # 11월 27일–12월 3일
M_DOT = f'{since:%Y.%m.%d}–{until:%m.%d}'                                              # 2026.11.27–12.03
t_fetch = p_utc(MM['histFetched'][0]) + KST
FETCH_HM = f'{t_fetch:%H:%M}'
assert t_fetch.date() == dt.date(2026, 12, 4)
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
assert sum(ubd.values()) == MS['cityUnits'] and min(ubd) == MM['since'] and max(ubd) == MM['until'] and len(ubd) == MDAYS
FIRST3 = sum(v for k, v in ubd.items() if k <= (since + dt.timedelta(days=2)).isoformat()) / MS['cityUnits']
LASTDAY = ubd[MM['until']] / MS['cityUnits']
COLLECTED = MM['collectedLabel']                                                        # 2026.12.04 01:4x–0x:xx(한국 시간)

# ------------------------------------------------------------------ items
EXTRA = {'offhand', 'cape', 'bag', 'potion', 'food', 'mount'}
STATIC = lambda i: {k: v for k, v in i.items() if k not in ('count', 'winner', 'victim', 'share', 'rank', 'co', 'market', 'pvp')}
moves = []
prev_hist = dict(m['rankHistory'][-1]['ranks'])
prev_items = {i['id']: dict(i) for i in d0['items']}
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

# patch 5 effects that the notes quote (computed, then asserted against the sentence below)
P = {k: (prev_items[k], g['items'][k]) for k in ('2H_ARCANE_RINGPAIR_AVALON', '2H_DAGGERPAIR', '2H_KNUCKLES_AVALON', '2H_CROSSBOWLARGE')}
OBS0 = d0['meta']['denominator']
GLOVES = [i['id'] for i in d0['items'] if 'KNUCKLECOMBO' in i.get('active', [])]
CLOTH = [i['id'] for i in d0['items'] if i['id'].startswith('ARMOR_CLOTH')]
assert len(GLOVES) == 8 and len(CLOTH) == 9
pct = lambda n, den: f'{n / den * 100:.1f}%'
GL0, GL1 = pct(sum(prev_items[k]['count'] for k in GLOVES), OBS0), pct(sum(g['items'][k]['count'] for k in GLOVES), OBS)
CL0, CL1 = pct(sum(prev_items[k]['count'] for k in CLOTH), OBS0), pct(sum(g['items'][k]['count'] for k in CLOTH), OBS)
ev0, ev1 = P['2H_ARCANE_RINGPAIR_AVALON']
dp0, dp1 = P['2H_DAGGERPAIR']
ka0, ka1 = P['2H_KNUCKLES_AVALON']
hc0, hc1 = P['2H_CROSSBOWLARGE']
P5_EFFECTS = (f'이븐송은 장착 {f(ev0["count"])}회(무기 {ev0["rank"]}위)에서 {f(ev1["count"])}회({ev1["rank"]}위)로 크게 늘었고, 대거 페어는 {dp0["rank"]}위 → {dp1["rank"]}위로 올랐습니다. '
              f'전투 장갑 8종의 비중 합계는 {GL0} → {GL1}로 줄었고(아발론의 철권 {ka0["rank"]}위 → {ka1["rank"]}위), 헤비 크로스보우는 {hc0["rank"]}위 → {hc1["rank"]}위로 내려갔습니다. '
              + (f'천 몸통 9종의 몸통 비중 합계는 {CL1}로 패치 전과 거의 같습니다. ' if CL0 == CL1 else f'천 몸통 9종의 몸통 비중 합계는 {CL0} → {CL1}입니다. ')
              + '한 주씩의 표본을 비교한 값이라 패치 말고 다른 요인도 섞일 수 있습니다.')

# ------------------------------------------------------------------ meta
m['events'], m['denominator'], m['period'] = E, OBS, DOT
m['daily'] = list(g['daily'].values())
m['dailyLabels'] = list(g['daily'])
m['missing'] = {s: g['armor'][s]['missing'] for s in ('HEAD', 'ARMOR', 'SHOES')}
m['gathering'] = {s: g['armor'][s]['gathering'] for s in ('HEAD', 'ARMOR', 'SHOES')}
m['weapons'].update(events=E, denominator=OBS, missing=g['weapons']['missing'], outside=g['weapons']['outside'], count=g['weapons']['mapped'])
m['periodKstLabel'] = f'{first:%Y.%m.%d %H:%M:%S}–{last:%Y.%m.%d %H:%M:%S} (한국 시간)'
m['shortPeriod'], m['timeLabel'] = SLASH, SLASH
assert 'durationLabel' not in m
m['durationLabel'] = f'약 {DAYS_LABEL}'                           # the pvp page would otherwise show daily.length (8 days incl. the partial first day)
m['sampleCheckedAt'] = CHECKED
del m['sampleNote']
m['versionId'], m['versionDate'] = VERSION_ID, VERSION_DATE
m['checkedDate'] = VERSION_DATE                                    # numbers were re-compared: no new extract (dumpDate/numericUpdate stay 2026.11.26)
assert (m['dumpDate'], m['commit'], m['numericUpdate']) == ('2026.11.26', P5, '2026.11.26')
m['numericCheckedDate'] = VERSION_DATE
POLL_SUMMARY = (f"확인 {f(h['polls'])}회는 모두 성공했고, 일시적인 서버 오류 {h['fetchWarnings']}회({WARN_AT})는 같은 확인 안에서 다시 받아 채웠습니다. "
                '겹쳐 읽는 여유분(3분)을 덜 읽은 확인도 없었습니다.')
pv = m['pvpExtras']
prev_pv = {'source': pv['source'], 'method': pv['method'], 'eventsCount': pv['eventsCount'], 'observations': pv['observations'],
           'periodFrom': pv['periodFrom'], 'periodTo': pv['periodTo'], 'windowKst': pv['windowKst']}
assert prev_pv['eventsCount'] == PREV['events']
pv.update(checkedAt=CHECKED, periodFrom=g['firstEvent'], periodTo=g['lastEvent'], windowKst=g['windowKst'], uniqueEvents=g['uniqueInWindow'],
          excluded=EXC, eventsCount=E, observations=OBS, polls=h['polls'], failedPolls=h['failedPolls'], fetchWarnings=h['fetchWarnings'],
          runs=h['runs'], pollSummary=POLL_SUMMARY, outages=[], quietStretches=h['quietStretches'], collectionGaps=[],
          kinds=g['extras'], previous=prev_pv, overlapShortfalls=[])
for k, xk in m['extraKinds'].items():
    xk['hint'] = sub(xk['hint'], '11월 19–25일(패치 5 이전)', f'{KO}(패치 5 이후)', 1, k)
    e = g['extras'][k]
    new_note = re.sub(r'11/19–25 단독 처치 표본\(패치 5 이전\) · 장착 [\d,]+회 · 도감 밖 [\d,]+회',
                      f"{SLASH} 단독 처치 표본 · 장착 {f(e['equipped'])}회 · 도감 밖 {f(e['outsideCount'])}회", xk['note'])
    assert new_note != xk['note'], k
    xk['note'] = new_note
m['coUsage']['window'] = g['windowKst']
m['coUsage']['anchors'] = len(g['co'])
ranks, counts = {}, {}
for it in d['items']:
    ranks[it['id']], counts[it['id']] = it['rank'], it['count']
sample_label = f'{first:%m/%d %H:%M:%S}–{last:%m/%d %H:%M:%S} KST · {EV}건'
m['rankHistory'].append({'id': VERSION_ID, 'date': VERSION_DATE, 'label': f'{VERSION_DATE} · {SLASH} 패치 5 후 공식 API 표본', 'ranks': ranks, 'counts': counts,
                         'samples': {k: sample_label for k in ranks}, 'source': pv['source'], 'eventsCount': E, 'observations': OBS,
                         'sequence': 9})
old_mk = m['market']
m['market'] = dict(MM)
m['market']['previous'] = {k: old_mk[k] for k in ('since', 'until', 'histFetched', 'ordersFetched', 'counts', 'dropped', 'ordersBefore', 'windowNote')}
m['review20261204'] = {
    'date': VERSION_DATE, 'timezone': 'Asia/Seoul', 'sample': f'{SLASH} KST official API (after Patch 5)', 'windowKst': g['windowKst'],
    'hours': HOURS, 'events': E, 'observations': OBS, 'uniqueInWindow': g['uniqueInWindow'], 'excluded': EXC, 'health': h,
    'maintenanceMinutes': {k: round(v, 1) for k, v in sorted(maint.items())}, 'outages': [], 'collectionGaps': [], 'overlapShortfalls': [],
    'fetchWarning': '2026-12-02T17:53:18Z page offset 102, HTTP 504, retried in the same poll',
    'dataDate': '2026.11.26', 'latestCommit': P5, 'newExtract': False,
    'patchCheck': 'no announcement with equipment changes since Patch 5 (Steam news to 2026-12-01: advent calendar, sale, referral season); '
                  'ao-bin-dumps HEAD still d277a5c; spells/images/static item fields identical to the 11/26 page',
    'patch5Effects': P5_EFFECTS,
    'qwCheck': QW_CHECK, 'market': {'stats': MS, 'window': [MM['since'], MM['until']],
                                    'rule': 'UTC days after the Patch 5 day (11/26 bucket mixes pre-patch trades) up to the fetch day; orders of the last 24 h'},
}
if qa:
    m['review20261204']['qa'] = qa

# ------------------------------------------------------------------ static page text: head, hero, banner, catalog hints
H = sub(H, '<title>알비온 장비 도감 · 342종 · 2026.11.26 업데이트</title>', f'<title>알비온 장비 도감 · 342종 · {VERSION_DATE} 업데이트</title>')
H = sub(H, '<div class="eyebrow">ASIA · 7-DAY OFFICIAL API SAMPLE</div>', '<div class="eyebrow">ASIA · POST-PATCH OFFICIAL API SAMPLE</div>')
H = sub(H, '<div><strong>78,761</strong><small>단독 가해자 기록</small></div><div><strong>7일</strong><small>2026.11.19–25</small></div>',
        f'<div><strong>{EV}</strong><small>단독 가해자 기록</small></div><div><strong>{DAYS_LABEL}</strong><small>{DOT_DAYS}</small></div>')
H = sub(H, '<div class="sample-foot">아시아 서버 · 11월 19–25일 기록(패치 5 이전) · ', f'<div class="sample-foot">아시아 서버 · {KO} 기록(패치 5 이후) · ')
H = sub(H, '<span><b>2026.11.26 업데이트 · 드래곤파이어 패치 5 반영</b>11월 26일 패치 5의 장비 변경 28개(스킬 19개·천 몸통 9종)를 설명·수치에 반영했습니다. '
           '장착 순위·비중·TOP 3는 패치 5 이전 기록인 11월 19–25일 표본(단독 처치 78,761건)이고, 시세도 패치 5 이전 14일(11/12–11/25)의 거래입니다.</span>',
        f'<span><b>{VERSION_DATE} 업데이트</b>장착 순위·비중과 같이 많이 쓰는 장비 TOP 3를 패치 5 이후 첫 표본({KO}, 단독 처치 {EV}건)으로 다시 매기고, '
        f'시세는 패치 다음 날부터 {MDAYS}일({M_SLASH})의 거래로 새로 받았습니다. 게임 데이터는 11월 26일(패치 5)과 같아 설명·수치는 그대로입니다.</span>')
H = sub(H, '<p id="resultNote">비중은 패치 5 이전 표본의 각 장비 슬롯 전체 장착 기회 157,522회 기준입니다.</p>',
        f'<p id="resultNote">비중은 각 장비 슬롯의 전체 장착 기회 {OB}회 기준입니다.</p>')
H = sub(H, '시세는 아시아 서버의 패치 5 이전 14일(11/12–11/25) 실제 거래 평균입니다.', f'시세는 아시아 서버의 최근 {MDAYS}일({M_SLASH}) 실제 거래 평균입니다.')
H = sub(H, '14일 동안 실제로 거래된 평균 가격(실버)입니다(이번 판은 패치 5 이전 11월 12–25일).',
        f'최근 {MDAYS}일 동안 실제로 거래된 평균 가격(실버)입니다(패치 5 다음 날부터).')
assert H.count('시세는 아시아 서버에서 최근 7일 동안 실제로 거래된 평균 가격(실버)입니다(패치 5 다음 날부터).') == 1
H = sub(H, '이번 자료에서는 대체로 도시보다 높게(중앙값 약 1.6배) 사 갔습니다.', f'이번 자료에서는 대체로 도시보다 높게(중앙값 약 {BM_RATIO}배) 사 갔습니다.')

# ------------------------------------------------------------------ sources page intro and update notes
H = sub(H, '<p>2026년 11월 26일 기준으로 확인했습니다. 장착 순위는 공식 킬 기록 API로 직접 모은 11/19–11/25 아시아 단독 처치 78,761건(패치 5 이전)을 사용합니다. '
           '수치와 신발 이동거리의 원본은 이날 확인한 최신 공개 추출본인 11월 26일 자료(드래곤파이어 패치 5 적용 후)입니다. 티어별 시세는 11월 26일 22:30쯤(한국 시간)에 따로 수집했고 패치 5 이전 거래만 썼습니다.',
        f'<p>{REVIEW_KO} 기준으로 확인했습니다. 장착 순위는 공식 킬 기록 API로 직접 모은 {SLASH} 아시아 단독 처치 {EV}건(패치 5 이후)을 사용합니다. '
        '수치와 신발 이동거리의 원본은 이날 확인한 최신 공개 추출본인 11월 26일 자료(드래곤파이어 패치 5 적용 후)입니다. '
        f'티어별 시세는 {REVIEW_DAY} {FETCH_HM}쯤(한국 시간)에 따로 수집했습니다.')

SEC = '<section class="reading-panel feature-review" id="featureReview"><h2>2026년 11월 26일 업데이트 · 드래곤파이어 패치 5 반영</h2><ul>\n'
i0 = H.index(SEC)
END26 = ('</ul><p>기준일: 2026.11.26 / 시세: 2026.11.12–11.25 거래(패치 5 이전, 11.26 22:30쯤 수집) / 수치 원본: 2026.11.26 (d277a5c) / '
         '장착 표본: 2026.11.19–25 (패치 5 이전, 공식 API, 한국 시간).</p>\n')
i1 = H.index(END26, i0)
body26 = H[i0 + len(SEC):i1]
assert body26.count('<span id="featureQaText">') == 1 and body26.count('<li>') == 9
history26 = ('<details class="update-history"><summary>이전 기록 · 2026년 11월 26일 업데이트 · 드래곤파이어 패치 5 반영</summary><ul>\n'
             + body26.replace('<span id="featureQaText">', '<span>') + END26 + '</details>\n')
if qa:
    QA_TEXT = (f"실제 브라우저(Chromium)로 8개 분류의 카드·표·시세표와 정렬, 장비 {qa['detailsOpened']}종 상세의 시세·순위 변화·TOP 3 영역과 바로 가기, "
               f"패치 5 변경 스킬·천 몸통 상세, 비교 창, DPS·이동거리·1:1 순위 화면을 열어 스크립트 오류 {qa['scriptErrors']}건을 확인했습니다. "
               f"{qa['widths']}px 화면과 어두운 테마에서 가로 넘침이 없는지도 확인했습니다.")
else:
    QA_TEXT = '(검증 문장은 점검을 마친 뒤 채웁니다.)'
NEW_NOTES = (
    f'<section class="reading-panel feature-review" id="featureReview"><h2>{REVIEW_KO} 업데이트</h2><ul>\n'
    f'<li><b>패치 5 이후 첫 표본</b>: 장착 순위·비중, 기타 장비 6종의 1:1 참고 순위, 같이 많이 쓰는 장비 TOP 3를 {KO}(한국 시간, 약 {DAYS_LABEL}) 아시아 서버의 '
    f'단독 처치 {EV}건(승자·사망자 양측 {OB}회)으로 새로 매겼습니다. 패치 5는 11월 26일 19:00 점검과 함께 적용되었고(기록은 19시 34분부터 다시 들어옴), '
    '그 전 기록은 쓰지 않았습니다.</li>\n'
    f'<li><b>패치 5 뒤 눈에 띄는 변화</b>: {P5_EFFECTS}</li>\n'
    f'<li><b>새 시세</b>: Albion Online Data Project 아시아 서버 공개 API에서 {COLLECTED}에 받았습니다. 패치 5 다음 날부터 {MDAYS}일({M_KO})의 실제 거래 평균입니다. '
    f'게임에 있는 {f(CNT["exists"])}칸 중 {f(PRICED)}칸에 가격이 있고(도시 거래 {f(CNT["city"])}칸, 암시장 거래만 있는 칸 {f(CNT["bmOnly"])}칸), '
    f'수집된 거래가 없는 {f(CNT["none"])}칸은 ‘–’, 게임에 없는 단계 {f(CNT["noTier"])}칸은 빈칸입니다. 기간이 {MDAYS}일로 짧아 거래가 적은 칸은 흐린 숫자로 보입니다. '
    '계산 기준은 아래 ‘티어별 시세 · 읽는 법과 계산 기준’에 있습니다.</li>\n'
    f'<li><b>설명·수치</b>: 바꾸지 않았습니다(11월 26일 드래곤파이어 패치 5 기준). {REVIEW_DAY} 확인 때 장비가 바뀐 새 패치 공지와 새 게임 데이터 추출본은 없습니다'
    '(ao-bin-dumps 최신 커밋은 그대로 d277a5c).</li>\n'
    f'<li><b>빠진 시간</b>: 매일 아침 8시 전후 {MAINT_LO}–{MAINT_HI}분은 서버 점검으로 기록 자체가 없습니다. 그 밖에 수집이 끊긴 구간은 없고 확인 {f(h["polls"])}회는 '
    f'모두 성공했습니다(일시적인 서버 오류 {h["fetchWarnings"]}회는 같은 확인 안에서 다시 받아 채움). 이번에는 겹쳐 읽는 여유분(3분)을 덜 읽은 확인도 없었습니다.</li>\n'
    f'<li><b>순위 변화</b>: 순위 옆 (▲·▼)와 최근 10개 버전 그래프에 이번 버전(9번째 기록)을 더했습니다. 직전 버전({PREV["label"]}, {PREV["days"]}일, 단독 처치 {f(PREV["events"])}건)과 '
    '수집 방법·집계 기준은 같지만, 직전 버전은 패치 5 이전이고 이번 버전은 패치 5 이후라 등락에는 패치 영향이 섞여 있습니다. '
    '장착 횟수가 적은 품목은 표본에 따라 순위가 크게 흔들릴 수 있습니다.</li>\n'
    f'<li><b>Q·W 순위</b>: 이번에도 만들 수 없었습니다. 공식 킬 기록의 스킬 칸은 {REVIEW_DAY} 확인 때도 모두 비어 있습니다(최근 기록 {QW_CHECK["events"]}건의 장비 {f(QW_CHECK["equipment"])}개 모두 빈 값).</li>\n'
    '<li><b>검증</b>: 순위·비중과 같이 많이 쓰는 장비 TOP 3는 원본 기록에서 따로 다시 세어 342종 모두 일치했고, '
    f'시세는 아이템 ID {f(MS["idsQueried"])}개 전부를 저장해 둔 API 응답에서 별도 코드로 다시 계산해 차이 0건을 확인했으며, 그 아이템 ID가 모두 지금 게임 데이터(d277a5c)의 아이템 목록에 있는지도 대조했습니다. '
    '스킬·이미지와 장비의 고정 정보는 11월 26일판과 한 글자도 다르지 않습니다. '
    f'<span id="featureQaText">{QA_TEXT}</span></li>\n'
    f'</ul><p>기준일: {VERSION_DATE} / 시세: {M_DOT} 거래({t_fetch:%m.%d} {FETCH_HM}쯤 수집) / 수치 원본: 2026.11.26 (d277a5c) / '
    f'장착 표본: {DOT} (패치 5 이후, 공식 API, 한국 시간).</p>\n'
)
H = H[:i0] + NEW_NOTES + history26 + H[i1 + len(END26):]
H = sub(H, '현재 표본과 이번 변경 사항은 위 11월 26일 업데이트를 기준으로 읽으세요.', f'현재 표본과 이번 변경 사항은 위 {REVIEW_DAY} 업데이트를 기준으로 읽으세요.')

# ------------------------------------------------------------------ market panel
H = sub(H, '<li><b>수집</b>: 2026.11.26 22:30–22:53(한국 시간). 패치 5 적용 뒤에 받았지만 아래 기간의 패치 전 거래만 썼습니다. 아이템 ID 2,243개(여덟 단계)와 참고 티어 10개를 한 번에 조회했습니다.</li>',
        f'<li><b>수집</b>: {COLLECTED}. 아이템 ID {f(CNT["exists"])}개(여덟 단계)와 참고 티어 {MS["refIds"]}개를 한 번에 조회했습니다.</li>')
H = sub(H, '<li><b>기간</b>: 11월 12일–11월 25일, 14일(패치 5 이전). 최근 14일을 기본으로 하되 그 안에 밸런스 패치가 있으면 패치 날부터 셉니다. '
           '이번에는 수집 직전인 11월 26일 19시쯤(한국 시간) 패치 5가 적용되어 패치 뒤 거래가 거의 없으므로, 패치 전날까지의 14일을 썼습니다. '
           '날짜는 UTC 일별 묶음이라 한국 시간 오전 9시에 하루가 바뀌며, 마지막 묶음(25일)은 한국 시간 11월 26일 오전 9시까지입니다. '
           '패치 5로 바뀐 장비의 시세는 다음 판에서 패치 뒤 거래로 다시 매깁니다.</li>',
        f'<li><b>기간</b>: {M_KO}, {MDAYS}일. 최근 14일을 기본으로 하되 그 안에 밸런스 패치가 있으면 패치 뒤부터 셉니다. '
        '날짜는 UTC 일별 묶음이라 한국 시간 오전 9시에 하루가 바뀌는데, 패치 5가 적용된 11월 26일 묶음에는 패치 전 거래가 섞여 있어 그다음 날부터 셌습니다. '
        f'마지막 묶음({until.day}일)은 수집 시점까지입니다. 11월 26일판의 시세는 패치 5 이전 14일(11월 12–25일)이었습니다.</li>')
H = sub(H, '이번에는 기간이 수집 전날에 끝나 날짜별 기록이 비교적 고르게 모였습니다(도시 거래 개수 기준 11월 12–18일(앞 7일) 55%, 11월 23–25일 15%). '
           '패치 5 뒤의 가격은 게임 안 시장으로 확인하세요.',
        f'이번 자료의 도시 거래 개수는 {since.month}월 {since.day}–{(since + dt.timedelta(days=2)).day}일(앞 3일)이 {FIRST3 * 100:.0f}%, '
        f'수집 당일 묶음({until.month}월 {until.day}일)이 {LASTDAY * 100:.0f}%입니다. 지금 가격은 상세의 판매 요청서 최저가나 게임 안 시장으로 확인하세요.')
H = sub(H, '두 값이 모두 있는 장비에서 암시장 평균은 도시 평균의 중앙값 약 1.6배였습니다.', f'두 값이 모두 있는 장비에서 암시장 평균은 도시 평균의 중앙값 약 {BM_RATIO}배였습니다.')
H = sub(H, '같은 도시·날짜에서 일반 품질 대비 중앙값이 좋음 +0.5%, 뛰어남 +5%, 우수함 +35%, 걸작 +12%라서 우수함·걸작은 뺐습니다.',
        f'같은 도시·날짜에서 일반 품질 대비 중앙값이 좋음 {prem(2)}, 뛰어남 {prem(3)}, 우수함 {prem(4)}, 걸작 {prem(5)}라서 우수함·걸작은 뺐습니다.')
H = sub(H, '이상 거래로 보고 뺐습니다(도시 582개 · 암시장 0개, 도시 거래 개수 기준 0.41%).',
        f'이상 거래로 보고 뺐습니다(도시 {f(MM["dropped"]["city"])}개 · 암시장 {f(MM["dropped"]["bm"])}개, 도시 거래 개수 기준 {DROP_SHARE}).')
H = sub(H, '<li><b>흐린 숫자</b>: 거래가 10개 미만이거나 마지막 거래가 11월 17일 이전(1주 넘게 지남)인 값입니다. 참고용으로 읽어 주세요.</li>',
        f'<li><b>흐린 숫자</b>: 거래가 10개 미만이거나 마지막 거래가 1주 넘게 지난 값입니다. 이번 기간은 {MDAYS}일이라 1주 넘게 지난 거래는 없고, 거래가 적은 칸만 흐리게 보입니다. 참고용으로 읽어 주세요.</li>')
H = sub(H, '<li><b>판매 요청서 최저가</b>: 상세 화면에만 표시합니다. 이번에는 패치 5 직전 24시간(11월 25일 19시–26일 19시, 한국 시간) 동안 보인 도시 판매 요청서 중 '
           '가장 싼 값(일반~뛰어남)이며 이미 팔렸을 수 있습니다.',
        '<li><b>판매 요청서 최저가</b>: 상세 화면에만 표시합니다. 수집 시점에 보인 도시 판매 요청서 중 가장 싼 값(일반~뛰어남)이며 이미 팔렸을 수 있습니다.')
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
H = sub(H, '거래 기록이 없는 칸 중 286칸은 판매 요청서만 확인돼 상세에 참고로 표시합니다.', f'거래 기록이 없는 칸 중 {f(CNT["noneWithOrder"])}칸은 판매 요청서만 확인돼 상세에 참고로 표시합니다.')

# ------------------------------------------------------------------ patch panel, method grid, sources, footer
H = sub(H, '<p class="table-note">현재 장착 순위는 패치 5 이전인 11월 19–25일 기록(공식 API로 실시간 수집)이라 이번 변경의 영향은 아직 들어 있지 않습니다.',
        f'<p class="table-note">현재 장착 순위는 패치 5 적용 뒤인 {KO} 기록(공식 API로 실시간 수집)입니다.')
H = sub(H, '<h2>아시아 · 11월 19–25일 · 78,761건 · 패치 5 이전</h2>', f'<h2>아시아 · {KO} · {EV}건 · 패치 5 이후</h2>')
H = sub(H, '<li>한국 시간 11월 19일 0시부터 25일 24시까지 7일입니다. 모두 11월 2일 패치 4 적용 뒤, 11월 26일 패치 5 적용 전의 기록입니다. '
           '실제 포함 기록: 2026.11.19 00:00:03–2026.11.25 23:59:59 (한국 시간).</li>',
        f'<li>한국 시간 {w0.month}월 {w0.day}일 19시 30분부터 {d1.month}월 {d1.day}일 24시까지 약 {DAYS_LABEL}({HOURS:g}시간)입니다. 모두 11월 26일 패치 5 적용 뒤의 기록이며, '
        f'첫날은 패치 점검(19:00–19:34) 뒤 저녁 기록만 들어 있습니다. 실제 포함 기록: {m["periodKstLabel"]}.</li>')
H = sub(H, '기간 안 고유 기록 254,346건 중 조건 미충족 175,585건(가해자 2명 이상 171,144건, 그룹 2명 이상 4,194건, 명단 불일치 247건)을 제외했습니다.',
        f'기간 안 고유 기록 {f(g["uniqueInWindow"])}건 중 조건 미충족 {f(EXC_SUM)}건(가해자 2명 이상 {f(EXC["not_single_participant"])}건, '
        f'그룹 2명 이상 {f(EXC["not_single_group_member"])}건, 명단 불일치 {f(EXC["roster_not_matching_killer"])}건)을 제외했습니다.')
H = sub(H, '<li>승자·사망자 양측을 모두 세어 부위당 157,522회입니다.', f'<li>승자·사망자 양측을 모두 세어 부위당 {OB}회입니다.')
H = sub(H, 'aria-label="11월 19–25일 날짜별 단독 가해자 표본 78,761건"', f'aria-label="{KO} 날짜별 단독 가해자 표본 {EV}건"')
arm = g['armor']
wo = sum(g['weapons']['outside'].values())
assert g['weapons']['mapped'] + wo + g['weapons']['missing'] == OBS and all(arm[s]['mapped'] + arm[s]['gathering'] + arm[s]['missing'] == OBS for s in arm)
H = sub(H, '<tbody><tr><td>머리</td><td>150,119</td><td>4,629</td><td>2,774</td></tr><tr><td>몸통</td><td>153,163</td><td>1,699</td><td>2,660</td></tr>'
           '<tr><td>신발</td><td>151,678</td><td>3,140</td><td>2,704</td></tr><tr><td>무기</td><td>154,836</td><td>109</td><td>2,577</td></tr></tbody>',
        '<tbody>' + ''.join(f'<tr><td>{ko}</td><td>{f(arm[s]["mapped"])}</td><td>{f(arm[s]["gathering"])}</td><td>{f(arm[s]["missing"])}</td></tr>'
                            for s, ko in (('HEAD', '머리'), ('ARMOR', '몸통'), ('SHOES', '신발')))
        + f'<tr><td>무기</td><td>{f(g["weapons"]["mapped"])}</td><td>{f(wo)}</td><td>{f(g["weapons"]["missing"])}</td></tr></tbody>')
H = sub(H, '<li>무기·방어구 비중 = 품목 장착 횟수 ÷ 157,522.', f'<li>무기·방어구 비중 = 품목 장착 횟수 ÷ {OB}.')
H = sub(H, '<li>순위 이력의 이전 버전은 11/13–11/18 공식 API 표본(72,806건), ',
        f'<li>순위 이력의 이전 버전은 {PREV["label"]} 공식 API 표본({f(PREV["events"])}건, 패치 5 이전), 11/13–11/18 공식 API 표본(72,806건), ')
H = sub(H, '앞의 다섯 버전은 이번 버전과 수집 방법·집계 기준이 같고(10/23–10/29와 10/17–10/22는 패치 4 이전)',
        '앞의 여섯 버전은 이번 버전과 수집 방법·집계 기준이 같고(10/23–10/29와 10/17–10/22는 패치 4 이전, 11/2부터 11/25까지의 네 버전은 패치 4 이후·패치 5 이전)')
H = sub(H, '10월 16일부터 4분마다 최신 기록을 읽어 중복 없이 저장했고, 11월 19–25일 고유 기록 254,346건(패치 5 이전)을 집계했습니다. 게임 서버 전수 통계는 아닙니다. '
           '직전 다섯 버전(11/13–11/18, 11/5–11/12, 11/2–11/4, 10/23–10/29, 10/17–10/22)도 같은 방법으로 모았고',
        f'10월 16일부터 4분마다 최신 기록을 읽어 중복 없이 저장했고, {KO} 고유 기록 {f(g["uniqueInWindow"])}건(패치 5 이후)을 집계했습니다. 게임 서버 전수 통계는 아닙니다. '
        f'직전 여섯 버전({PREV["label"]}, 11/13–11/18, 11/5–11/12, 11/2–11/4, 10/23–10/29, 10/17–10/22)도 같은 방법으로 모았고')
H = sub(H, '패치 5 수치 반영: 2026.11.26(수치 원본은 11월 26일).', f'패치 5 수치 반영: 2026.11.26 · 수치 재대조: {VERSION_DATE}(새 추출본 없음, 수치 원본은 11월 26일).')
H = sub(H, '2026.11.26(한국 시간) 재확인 시 저장소 최신 커밋은 2026.11.26 추출본(d277a5c)입니다. 이전 자료(2026.11.02 추출본, 0483dd9)와 비교해 바뀐 스킬·장비를 반영했습니다.',
        f'{VERSION_DATE}(한국 시간) 재확인 시 저장소 최신 커밋은 그대로 2026.11.26 추출본(d277a5c)입니다. 이전 자료(2026.11.02 추출본, 0483dd9)와 비교해 바뀐 스킬·장비는 11월 26일판에 반영했습니다.')
H = sub(H, '<div>확인·업데이트 2026.11.26 · 시세 수집 2026.11.26 · 수치 원본 2026.11.26 · 표본 수집 2026.11.19–26 (한국 시간)<br>',
        f'<div>확인·업데이트 {VERSION_DATE} · 시세 수집 {t_fetch:%Y.%m.%d} · 수치 원본 2026.11.26 · 표본 수집 {COLLECT_DOT} (한국 시간)<br>')

# ------------------------------------------------------------------ app script
J = sub(J, '시세: 2026.11.26 수집(아시아 서버, 패치 5 이전 거래).', f'시세: {t_fetch:%Y.%m.%d} 수집(아시아 서버).', 1, 'J')
J = sub(J, '자료: 2026.11.26 게임 데이터(드래곤파이어 패치 5) · 공개 최신 원본 확인 2026.11.26 · 장착 빈도는 ${esc(RAW.meta.shortPeriod)} 단독 처치 표본(패치 5 이전) · '
           '시세 2026.11.26 수집(패치 5 이전 거래)',
        f'자료: 2026.11.26 게임 데이터(드래곤파이어 패치 5) · 공개 최신 원본 확인 {VERSION_DATE} · 장착 빈도는 ${{esc(RAW.meta.shortPeriod)}} 단독 처치 표본 · '
        f'시세 {t_fetch:%Y.%m.%d} 수집', 1, 'J')
J = sub(J, '패치 5 이전 14일', f'최근 {MDAYS}일', 9, 'J')
J = sub(J, '직전 버전(11/13–11/18)과 수집 방법·집계 기준이 같고 둘 다 패치 4 이후·패치 5 이전 표본입니다.',
        f'직전 버전({PREV["label"]})과 수집 방법·집계 기준은 같지만 직전 버전은 패치 5 이전, 이번 버전은 패치 5 이후 표본이라 순위 변화에 패치 영향이 섞여 있습니다.', 1, 'J')

# ------------------------------------------------------------------ write
Dn = json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
open(OUT, 'w', encoding='utf-8').write(H + Dn + J)
json.dump(moves, open(OUT + '.moves.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('written', OUT, len((H + Dn + J).encode('utf-8')), 'bytes | version', VERSION_ID, '| events', E, '| days', DAYS_LABEL, '| maint', MAINT_LO, MAINT_HI,
      '| market', M_DOT, PRICED, '| first3/lastday', round(FIRST3, 4), round(LASTDAY, 4), '| premiums', [prem(q) for q in (2, 3, 4, 5)],
      '| drop', DROP_SHARE, '| bm', BM_RATIO)
print(P5_EFFECTS)
