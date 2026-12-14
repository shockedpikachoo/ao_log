"""Static checks of the built guide: stale strings, external references, script safety, data block integrity.

Usage: python3 -I final_checks.py <built html> <previous html> [--final]
"""
import json, re, sys

NEW, PREV = sys.argv[1:3]
FINAL = '--final' in sys.argv
ALLOWED_NEW_URLS = set()          # no new external link in this version
ALLOWED_GONE_URLS = set()
problems = []


def split(path):
    html = open(path, encoding='utf-8').read()
    tag = '<script id="guideData" type="application/json">'
    a = html.index(tag) + len(tag)
    b = html.index('</script>', a)
    return html, html[:a], html[a:b], html[b:]


html, H, D, J = split(NEW)
html0, H0, D0, J0 = split(PREV)
data, data0 = json.loads(D), json.loads(D0)
body = H[H.index('<body'):]
cur = body[:body.index('<details class="update-history">')]          # everything before the older update records
rest = body[body.index('<details class="update-history">'):]
hist_end = rest.index('</section>')
after = rest[hist_end:]                                                # market panel, method grid, sources, footer

# 1. data block
if '</' in D or '<!--' in D:
    problems.append('data block contains a sequence that could end the script element')
if html.count('<script id="guideData"') != 1 or len(data['items']) != 342 or len(data['spells']) != 476 or list(data) != list(data0):
    problems.append('data block shape')

# 2. strings of the previous version that must be gone from the current parts (history records may keep them)
for pat in ('11월 26일 19:30–12월 3일', '160,478', '269,802', '189,563', '184,899', '172.5시간', 'POST-PATCH', '9번째', '여섯 버전', '11/27–12/3',
            '11월 27–29일', '+398%', '01:40', '이번 기간은 7일이라', '패치 다음 날부터 7일', '(패치 5 다음 날부터)', '최근 7일', '2026.12.04(한국 시간) 재확인',
            '표본 수집 2026.11.26', '시세 수집 2026.12.04', '수치 재대조: 2026.12.04', '공개 최신 원본 확인 2026.12.04', '시세: 2026.12.04 수집',
            '기록(패치 5 이후)', '첫 표본', '2026.11.26–12.03', '12월 3일 2시 53분', '덜 읽은 확인도 없었습니다', '19시 34분'):
    for part, name in ((cur, 'current notes/hero'), (after, 'panels/footer'), (J, 'script')):
        if pat in part:
            problems.append(f'{name}: stale {pat!r}: …{part[max(0, part.index(pat) - 60):part.index(pat) + 40]}…')
for pat in ('패치 5 이전 14일', '최근 7일', '(패치 5 이전)', '패치 영향이 섞여'):     # the 11/26 and 12/04 labels in the script must be gone
    if pat in J:
        problems.append(f'script: {pat!r} left')
if 'durationLabel' in data['meta']:
    problems.append('meta.durationLabel left (the sample is whole days again)')
for pat, n in (('최근 14일', 9),):
    if J.count(pat) != n:
        problems.append(f'script: {pat!r} {J.count(pat)}x (expected {n})')
for pat, n in (('(검증 문장은 점검을 마친 뒤 채웁니다.)', 0 if FINAL else 1), ('id="featureQaText"', 1), ('id="marketPanel"', 1), ('id="featureReview"', 1)):
    if html.count(pat) != n:
        problems.append(f'{pat!r} appears {html.count(pat)}× (expected {n})')
for pat in ('undefined', 'NaN', '[object Object]'):
    if pat in body:
        problems.append(f'{pat} in the page text')


def walk(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, f'{path}.{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f'{path}[{i}]')
    elif isinstance(o, str):
        yield path, o


for path, s in walk({k: v for k, v in data.items() if k != 'images'}):
    if path.startswith(('.meta.rankHistory', '.meta.review', '.meta.market.previous', '.meta.pvpExtras.previous', '.meta.patch', '.meta.update')):
        continue
    for pat in ('11/26 19:30', '11월 26일 19:30', '패치 5 이전', '패치 5 이후', '최근 7일', '7.2일', '2026.12.04 수집', '확인 2026.12.04', '11/27'):
        if pat in s:
            problems.append(f'data string {path}: {pat!r} in {s[:120]!r}')

# 3. external references
urls = lambda s: set(re.findall(r'https?://[^\s"\'<>)\\]+', s))
new_urls = urls(H + J) - urls(H0 + J0)
if new_urls - ALLOWED_NEW_URLS:
    problems.append(f'new URLs: {sorted(new_urls - ALLOWED_NEW_URLS)}')
gone = urls(H0 + J0) - urls(H + J) - ALLOWED_GONE_URLS
if gone:
    problems.append(f'URLs that disappeared: {sorted(gone)}')

# 4. script safety: no network or dynamic-code calls beyond what the previous page had
for tok in ('fetch(', 'XMLHttpRequest', 'WebSocket', 'eval(', 'new Function', 'import(', 'sendBeacon', 'document.cookie', 'postMessage'):
    if (J + H).count(tok) != (J0 + H0).count(tok):
        problems.append(f'{tok} count changed')
if len(re.findall(r'<script\b', html)) != len(re.findall(r'<script\b', html0)):
    problems.append('number of script blocks changed')

# 5. nothing personal
low = html.lower()
import os
for tok in [t.strip().lower() for t in os.environ.get('GUIDE_PRIVATE_TOKENS', '').split(',') if t.strip()] + ['ao_log', '@gmail']:
    if tok in low:
        problems.append(f'personal token in page: {tok}')
mail = re.search(r'[\w.+-]+@[\w-]+\.[a-z]{2,}', H + J)
if mail:
    problems.append('an e-mail address appears in the page: ' + mail.group(0))

# 6. functions the page needs are defined once
for fn in ('priceSection', 'priceMini', 'priceList', 'priceTable', 'sortByPrice', 'coUsage', 'detailJump', 'extraSampleNote', 'detailStats', 'openDetail', 'openComparison'):
    n = len(re.findall(r'function ' + fn + r'\(', J)) + len(re.findall(r'(?:const|let)\s+' + fn + r'\s*=', J))
    if n != 1:
        problems.append(f'{fn} defined {n}×')
report = {'bytes': len(html.encode('utf-8')), 'newUrls': sorted(new_urls), 'problems': problems}
print(json.dumps(report, ensure_ascii=False, indent=1))
sys.exit(1 if problems else 0)
