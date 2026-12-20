import datetime as dt
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from store_freshness import store_age, summarize

NOW = dt.datetime(2026, 12, 20, 17, tzinfo=dt.timezone.utc)


class StoreFreshnessTests(unittest.TestCase):
    def test_green_area_does_not_hide_a_stale_sibling(self):
        data = [{'area': 'lakewood', 'ok': True, 'stores': [
            {'key': 'seasons', 'checked': '2026-12-20T11:30:00-0500'},
            {'key': 'stale-store', 'checked': '2026-12-07T11:30:00-0500'}]}]
        report = summarize(data, NOW, 192)
        self.assertFalse(report['all_stores_fresh'])
        self.assertEqual((report['store_count'], report['fresh_store_count'], report['stale_store_count']), (2, 1, 1))
        self.assertEqual(report['stale_stores'][0]['stale_areas'], ['lakewood'])

    def test_places_with_same_name_are_keyed_separately_and_identical_key_is_once(self):
        rows = [{'key': 'lkw', 'name': 'Same store', 'checked': '2026-11-01T13:30:00Z'},
                {'key': 'five', 'name': 'Same store', 'checked': '2026-12-20T12:30:00Z'}]
        out = summarize([{'area': 'a', 'stores': rows}, {'area': 'b', 'stores': rows[:1]}], NOW, 192)
        self.assertEqual((out['store_count'], out['stale_store_count']), (2, 1))
        self.assertEqual(out['stale_stores'][0]['stale_areas'], ['a', 'b'])

    def test_evergreen_legacy_key_identifies_two_independent_branches(self):
        rows = [{'area': 'lakewood', 'stores': [{'key': 'evergreen', 'name': 'Evergreen Kosher', 'checked': '2026-11-01T13:30:00Z'}]},
                {'area': 'monsey', 'stores': [{'key': 'evergreen', 'name': 'Evergreen Kosher Market', 'checked': '2026-10-27T13:30:00Z'}]}]
        out = summarize(rows, NOW, 192)
        self.assertEqual((out['store_count'], out['stale_store_count']), (2, 2))
        self.assertEqual([s['store_id'] for s in out['stale_stores']], ['evergreen:lakewood', 'evergreen:monsey'])

    def test_unknown_age_and_missing_area_do_not_count_as_current(self):
        for item in (None, '', '2026-12-20T17:00:00', '2026-12-20T17:01:00Z'):
            self.assertTrue(store_age(item, NOW, 192)['stale'])
            self.assertIsNone(store_age(item, NOW, 192)['age_hours'])
        out = summarize([{'area': 'lakewood', 'stores': []}], NOW, 192)
        self.assertFalse(out['all_stores_fresh'])
        self.assertEqual(out['areas_without_store_data'], ['lakewood'])

    def test_uses_exact_threshold_not_display_rounding(self):
        self.assertFalse(store_age('2026-12-12T17:00:00Z', NOW, 192)['stale'])
        self.assertTrue(store_age('2026-12-12T16:59:59Z', NOW, 192)['stale'])
