"""One-store manual recovery. Never publishes unless only Breadberry's read advances."""
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request

from assemble_site import parse_ts
from run_all import ROOT, PROJ

PUBLIC = 'https://click613.github.io/click613-grocery/status.json'
TARGET = ('bpflatbush', 'breadberry')


def current_publication():
    request = urllib.request.Request(PUBLIC, headers={'Accept': 'application/json', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.geturl() != PUBLIC:
            raise ValueError('unexpected redirect from published status')
        return json.load(response)


def snapshot(status):
    slots = {}
    for area in status['areas']:
        for store in area.get('stores') or []:
            key = (area['area'], store['key'])
            stamp = parse_ts(store.get('checked'))
            if key in slots or stamp is None:
                raise ValueError(f'duplicate or invalid publication slot: {key}')
            slots[key] = stamp
    if len(slots) < 2 or TARGET not in slots:
        raise ValueError('missing published store list or Breadberry branch')
    return slots


def verify_only_breadberry(before, after, checked):
    old, new = snapshot(before), snapshot(after)
    if set(old) != set(new):
        raise ValueError('candidate changed the set of public store slots')
    changed = {key for key in old if old[key] != new[key]}
    if changed != {TARGET}:
        raise ValueError(f'expected Breadberry as the only changed store timestamp, got {sorted(changed)}')
    if new[TARGET] <= old[TARGET] or new[TARGET] != parse_ts(checked):
        raise ValueError('Breadberry timestamp did not match the accepted newer read')


def build_bot_boro_park(checked):
    # Reuse the production single-city builder. Preserve every other existing bot endpoint.
    file = Path(PROJ, 'grocery-bot-api', 'build_api.py')
    spec = importlib.util.spec_from_file_location('c613_breadberry_bot', file)
    bot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bot)
    city = next(c for c in bot.CITIES if c['key'] == 'boropark')
    if Path(PROJ, 'grocery-brooklyn', 'areas', 'crownheights', 'site', 'data.json').is_file():
        city = dict(city, words=[x for x in city['words'] if x != 'crown heights'],
                    towns=[x for x in city['towns'] if x != 'Crown Heights'])
    kosher = bot.load(PROJ + '/grocery-compare/site/kosher.json') or {'items': {}, 'types': {}, 'chains': {}}
    lakewood = bot.load(PROJ + '/grocery-compare/site/data.json') or {}
    lowest = {}
    for p in lakewood.get('p', []):
        key = bot.appkey(p)
        if key and key in kosher['items']:
            price = bot.lowest(p)
            if price:
                lowest[key] = price
    index, sales = bot.build_city(city, kosher, lowest)
    if not index or not sales:
        raise ValueError('Boro Park bot build returned missing data')
    api = Path(bot.OUT, 'api')
    previous = json.loads((api / 'boropark' / 'index.json').read_text())
    def rows(catalog):
        result = {}
        for r in catalog['stores']:
            key = (r['name'], r.get('town'))
            if key in result:
                raise ValueError('duplicate store identity in Boro Park bot index')
            result[key] = parse_ts(r.get('checked'))
        return result
    old, new = rows(previous), rows(index)
    target = [key for key in old if key[0] == 'Breadberry']
    if len(target) != 1 or set(old) != set(new) or {k for k in old if old[k] != new[k]} != set(target):
        raise ValueError('candidate bot index did not preserve every other Boro Park store timestamp')
    if new[target[0]] != parse_ts(checked):
        raise ValueError('Boro Park bot timestamp did not match accepted Breadberry read')
    cities = json.loads((api / 'cities.json').read_text())
    old_record = [c for c in cities['cities'] if c['key'] == 'boropark']
    if len(old_record) != 1:
        raise ValueError('previous Boro Park bot publication not identified')
    old_record[0].update(updated=index['updated'], stores=[
        {'name': s['name'], 'town': s['town'], 'checked': s['checked'],
         'approx': bool(s.get('approx')), 'note': s.get('note')} for s in index['stores']],
        big_chains=[b['name'] for b in index['big']])
    cities['built'] = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    for rel, contents in [('boropark/index.json', index), ('boropark/sales.json', sales), ('cities.json', cities)]:
        (api / rel).write_text(json.dumps(contents, separators=(',', ':'), ensure_ascii=False))


def call(*args, timeout, env=None):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True, timeout=timeout, env=env)


def main():
    if os.environ.get('GITHUB_REPOSITORY') != 'click613/click613-grocery':
        raise ValueError('Breadberry recovery requires the owning Click613 workflow')
    start = dt.datetime.now(dt.timezone.utc)
    before = current_publication()
    snapshot(before)
    raw = Path(PROJ, 'grocery-brooklyn', 'raw')
    if not (raw / 'breadberry.json.gz').is_file():
        raise ValueError('prior Breadberry snapshot unavailable; retention check cannot run')
    sys.path.insert(0, PROJ)
    from mcg_catalog import fetch_mcg
    # The only merchant source fetch. The exact branch and sort are checked in fetch_mcg.
    meta = fetch_mcg(raw, 'breadberry', 'breadberry.com', 1)
    if meta.get('orderby') != 1 or parse_ts(meta.get('checked')) is None:
        raise ValueError('Breadberry reader did not return accepted sorted data')
    print(f"Accepted Breadberry: {meta['count']} unique of {meta['reported']}; checked {meta['checked']}", flush=True)
    os.environ.update(C613_WORK=PROJ, C613_RUN_STARTED=start.isoformat(timespec='seconds'), C613_BREADBERRY_ONLY='1')
    call('projects/grocery-daily/refresh_all.py', '--no-fetch', '--areas', 'bpflatbush', timeout=500)
    build_bot_boro_park(meta['checked'])
    call('pipeline/assemble_site.py', timeout=600)
    after = json.loads(Path(ROOT, 'site', 'status.json').read_text())
    latest = current_publication()
    if latest.get('generated') != before.get('generated') or snapshot(latest) != snapshot(before):
        raise ValueError('public publication changed during this recovery; nothing released')
    verify_only_breadberry(before, after, meta['checked'])
    Path(ROOT, 'run-steps.json').write_text(json.dumps({'breadberry': {'rc': 0, 'count': meta['count']}}))
    call('pipeline/report.py', timeout=120)
    print('Verified candidate: only Breadberry changed; all other store timestamps preserved.', flush=True)


if __name__ == '__main__':
    main()
