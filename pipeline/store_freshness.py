"""Measure age of verified source reads, independent of area or build age."""
import datetime as dt
import re


def store_age(checked, now, stale_after_hours):
    try:
        iso = re.sub(r'([+-]\d{2})(\d{2})$', r'\1:\2', checked.replace('Z', '+00:00'))
        stamp = dt.datetime.fromisoformat(iso)
        if stamp.tzinfo is None:
            raise ValueError('store timestamps need a timezone')
        age = (now - stamp).total_seconds() / 3600
        if age < 0:
            raise ValueError('future store timestamp')
    except (AttributeError, TypeError, ValueError):
        return {'age_hours': None, 'stale': True, 'freshness_reason': 'missing_or_invalid_timestamp'}
    return {'age_hours': round(age, 1), 'stale': age > stale_after_hours,
            'freshness_reason': 'exceeds_age_limit' if age > stale_after_hours else 'within_age_limit'}


def summarize(areas, now, stale_after_hours):
    """A stale occurrence in any area still counts, even if a sibling area's copy is fresh."""
    stores, areas_without_stores = {}, []
    for area in areas:
        rows = area.get('stores') or []
        if not rows:
            areas_without_stores.append(area.get('area') or 'unknown')
        for n, row in enumerate(rows):
            area_key = area.get('area') or 'unknown'
            key = row.get('key') or f"{area_key}:unknown-{n}"
            # Two separately configured catalog branches reuse this legacy key.
            # Other area copies, such as Seasons Lawrence, use one source snapshot.
            ident = f'{key}:{area_key}' if key == 'evergreen' else key
            info = stores.setdefault(ident, {'key': key, 'store_id': ident, 'name': row.get('name') or ident,
                                             'stale_areas': [], 'needs_date': False})
            state = store_age(row.get('checked'), now, stale_after_hours)
            if state['stale']:
                if area_key not in info['stale_areas']:
                    info['stale_areas'].append(area_key)
                if state['age_hours'] is None:
                    info['needs_date'] = True
    stale = [stores[key] for key in sorted(stores) if stores[key]['stale_areas']]
    return {'store_count': len(stores), 'fresh_store_count': len(stores) - len(stale),
            'stale_store_count': len(stale), 'stale_stores': stale, 'areas_without_store_data': areas_without_stores,
            'all_stores_fresh': bool(stores) and not stale and not areas_without_stores}
