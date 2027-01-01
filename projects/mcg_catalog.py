"""Read the public MyCloudGrocer storefront, with an isolated branch session."""
import contextlib
import fcntl
import gzip
import json
import os
from pathlib import Path
import tempfile
from time import sleep, strftime

import requests

KEEP = 'Id SPId N P O P_v SP CN CatId Cat SKU PQ PN iCS BOGO_BuyQty BOGO_GetQty BOGO_OfferPercentage BOGO_ValidBy StcQ CC'.split()
# Current official origins of legacy www entries, confirmed on the public storefronts.
CANONICAL = {f'www.{host}': host for host in (
    'seasonskosher.com', 'aisle9market.com', 'nutmegkoshermarket.com', 'superstopnj.com', 'kosherwest.com',
)}


def _public_json(response):
    response.raise_for_status()
    if 'application/json' not in response.headers.get('Content-Type', '').lower():
        raise ValueError('catalog returned a non-JSON response')
    return response.json()


def _select_branch(session, base, sid):
    if sid is not None:
        result = _public_json(session.get(base + '/proxy-api/Multistore/SaveStoreSettings', params={'storeId': sid}, timeout=20))
        if result.get('StoreId') != sid:
            raise ValueError(f'storefront did not confirm requested branch {sid}')


def _read_pages(session, base, sid, delay, order_by=None):
    items, total, last = {}, None, 1
    page = 1
    while page <= last:
        # 2026-12-31: MyCloudGrocer stopped treating '*' as "everything" (returns 0 products). A single space lists the full catalog.
        params = {'pageNumber': page, 'q': ' ', 'filterMode': '00000000'}
        if sid is not None:
            params['storeId'] = sid
        if order_by is not None:
            params['orderby'] = order_by
        result = _public_json(session.post(
            base + '/proxy-api/AjaxFilter/JsonProductsList', params=params, data='[]', timeout=30,
            headers={'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8', 'X-Requested-With': 'XMLHttpRequest'},
        ))
        pager = result['pager']
        if pager.get('PageNumber') != page:
            raise ValueError(f'catalog did not return requested page {page}')
        if order_by is not None and result.get('orderby') != order_by:
            raise ValueError('storefront did not confirm requested catalog sort')
        if page == 1:
            total, last = result['productsCount'], pager['LastIndex']
            if not isinstance(total, int) or total <= 0 or not isinstance(last, int) or not 1 <= last <= 400:
                raise ValueError('catalog returned an invalid count or page range')
        elif order_by is not None:
            current_total = result.get('productsCount')
            if pager.get('LastIndex') != last or type(current_total) is not int or current_total <= 0:
                raise ValueError('catalog page range or count became invalid mid-read')
            total = max(total, current_total)
        rows = json.loads(result['productsJson'] or '[]')
        if not isinstance(rows, list) or not rows or not any(row.get('Id') and row.get('N') for row in rows):
            raise ValueError(f'catalog page {page} was empty or malformed')
        for row in rows:
            if row.get('Id') and row.get('N'):
                items[row['Id']] = {key: row.get(key) for key in KEEP}
        page += 1
        if page <= last:
            sleep(delay)
    if len(items) < total * 0.97:
        raise ValueError(f'catalog did not reconcile: {len(items)} unique products vs {total} reported')
    return list(items.values()), total


def _check_preserved_snapshot(path, count):
    if path.exists():
        with gzip.open(path, 'rt') as f:
            prior = json.load(f)['meta']['count']
        if count < prior * 0.70:
            raise ValueError(f'{count} products is below 70% of previous {prior}; kept previous prices')


def fetch_mcg(raw_dir, key, host, sid, delay=1.0):
    canonical = CANONICAL.get(host, host)
    base = 'https://' + canonical
    # Breadberry's documented storefront Lowest Price sort avoids repeated blocks
    # in its default page order. No other branch changes sort or request cadence.
    order_by = 1 if (canonical, key, sid) == ('breadberry.com', 'breadberry', 1) else None
    raw = Path(raw_dir)
    path = raw / f'{key}.json.gz'
    raw.mkdir(parents=True, exist_ok=True)
    # Multiple area processes share Seasons; serialize requests to that storefront.
    with open(Path(tempfile.gettempdir()) / f'click613-mcg-{canonical}.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with requests.Session() as session:
            session.headers.update({'Accept': 'application/json'})
            _select_branch(session, base, sid)
            items, total = _read_pages(session, base, sid, delay, order_by)
        _check_preserved_snapshot(path, len(items))
        meta = {'store': key, 'host': host, 'sid': sid, 'count': len(items), 'reported': total,
                'checked': strftime('%Y-%m-%dT%H:%M:%S%z')}
        if order_by is not None:
            meta['orderby'] = order_by
        temp = tempfile.NamedTemporaryFile(dir=raw, prefix=f'.{key}-', delete=False)
        temp.close()
        try:
            with gzip.open(temp.name, 'wt') as f:
                json.dump({'meta': meta, 'items': items}, f, separators=(',', ':'))
            os.replace(temp.name, path)
        finally:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(temp.name)
    return meta
