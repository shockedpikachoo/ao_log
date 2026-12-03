"""Count how many equipment entries of recent official kill events carry ActiveSpells / PassiveSpells.
Prints counts only (no names or ids are stored)."""
import json, time, urllib.request, datetime as dt
URL = 'https://gameinfo-sgp.albiononline.com/api/gameinfo/events?limit=51&offset={}'
seen, eq, act, pas = set(), 0, 0, 0
for off in range(0, 306, 51):
    with urllib.request.urlopen(urllib.request.Request(URL.format(off), headers={'User-Agent': 'albion-guide-check/1.0'}), timeout=60) as r:
        rows = json.loads(r.read())
    for e in rows:
        if e['EventId'] in seen:
            continue
        seen.add(e['EventId'])
        people = [e['Killer'], e['Victim']]          # same basis as the 11/19 check (killer and victim)
        for p in people:
            for slot, it in (p.get('Equipment') or {}).items():
                if it:
                    eq += 1
                    act += bool(it.get('ActiveSpells'))
                    pas += bool(it.get('PassiveSpells'))
    time.sleep(1.5)
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime('%Y-%m-%d %H:%M KST')
print(json.dumps({'at': now, 'events': len(seen), 'equipment': eq, 'withActiveSpells': act, 'withPassiveSpells': pas}))
