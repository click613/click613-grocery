import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'projects'))
import mcg_catalog as mcg


class Response:
    headers = {'Content-Type': 'application/json'}

    def __init__(self, body):
        self.body = body

    def raise_for_status(self):
        pass

    def json(self):
        return self.body


def page(i, total, last, ids):
    return Response({'productsCount': total, 'pager': {'PageNumber': i, 'LastIndex': last},
                     'productsJson': json.dumps([{'Id': item, 'N': f'Item {item}', 'P': 7.49} for item in ids])})


class CatalogTests(unittest.TestCase):
    @patch.object(mcg.requests, 'Session')
    def test_branch_session_and_exact_page_limits(self, session):
        active = session.return_value.__enter__.return_value
        active.get.return_value = Response({'StoreId': 2})
        active.post.side_effect = [page(1, 4, 2, [1, 2]), page(2, 4, 2, [3, 4])]
        with tempfile.TemporaryDirectory() as temp:
            meta = mcg.fetch_mcg(temp, 'aisle9-jax', 'www.aisle9market.com', 2, delay=0)
            with gzip.open(Path(temp) / 'aisle9-jax.json.gz', 'rt') as f:
                data = json.load(f)
        self.assertEqual(meta['count'], 4)
        self.assertEqual(data['items'][-1]['P'], 7.49)
        self.assertEqual(active.get.call_args.kwargs['params'], {'storeId': 2})
        self.assertEqual([x.kwargs['params']['pageNumber'] for x in active.post.call_args_list], [1, 2])
        self.assertTrue(all(x.kwargs['params']['storeId'] == 2 and x.kwargs['data'] == '[]' for x in active.post.call_args_list))

    @patch.object(mcg.requests, 'Session')
    def test_breadberry_uses_storefront_sort_and_rejects_mismatch(self, session):
        active = session.return_value.__enter__.return_value
        active.get.return_value = Response({'StoreId': 1})
        first, second = page(1, 4, 2, [1, 2]), page(2, 4, 2, [3, 4])
        first.body['orderby'] = 1
        second.body['orderby'] = 1
        active.post.side_effect = [first, second]
        with tempfile.TemporaryDirectory() as temp:
            meta = mcg.fetch_mcg(temp, 'breadberry', 'breadberry.com', 1, delay=0)
            raw = Path(temp) / 'breadberry.json.gz'
            before = raw.read_bytes()
            self.assertEqual((meta['count'], meta['reported'], meta['orderby']), (4, 4, 1))
            self.assertTrue(all(x.kwargs['params']['orderby'] == 1 for x in active.post.call_args_list))
            second.body['orderby'] = 0
            active.post.side_effect = [first, second]
            with self.assertRaisesRegex(ValueError, 'did not confirm requested catalog sort'):
                mcg.fetch_mcg(temp, 'breadberry', 'breadberry.com', 1, delay=0)
            self.assertEqual(raw.read_bytes(), before)
            second.body['orderby'] = 1
            second.body['productsCount'] = 9
            active.post.side_effect = [first, second]
            with self.assertRaisesRegex(ValueError, 'catalog did not reconcile'):
                mcg.fetch_mcg(temp, 'breadberry', 'breadberry.com', 1, delay=0)
            self.assertEqual(raw.read_bytes(), before)

    @patch.object(mcg.requests, 'Session')
    def test_wrong_branch_never_contacts_catalog(self, session):
        active = session.return_value.__enter__.return_value
        active.get.return_value = Response({'StoreId': 1})
        with tempfile.TemporaryDirectory() as temp, self.assertRaisesRegex(ValueError, 'did not confirm'):
            mcg.fetch_mcg(temp, 'aisle9-jax', 'aisle9market.com', 2)
        active.post.assert_not_called()

    @patch.object(mcg.requests, 'Session')
    def test_duplicate_page_and_shrunk_catalog_keep_prices(self, session):
        active = session.return_value.__enter__.return_value
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'test.json.gz'
            with gzip.open(path, 'wt') as f:
                json.dump({'meta': {'count': 100}}, f)
            before = path.read_bytes()
            active.post.side_effect = [page(1, 4, 2, [1, 2]), page(1, 4, 2, [1, 2])]
            with self.assertRaisesRegex(ValueError, 'requested page'):
                mcg.fetch_mcg(temp, 'test', 'example.test', None, delay=0)
            active.post.side_effect = [page(1, 2, 1, [1, 2])]
            with self.assertRaisesRegex(ValueError, 'below 70%'):
                mcg.fetch_mcg(temp, 'test', 'example.test', None, delay=0)
            self.assertEqual(path.read_bytes(), before)

    @patch.object(mcg.requests, 'Session')
    def test_denied_or_throttled_store_is_not_retried(self, session):
        active = session.return_value.__enter__.return_value
        for code in (401, 403, 429, 503):
            with self.subTest(code=code), tempfile.TemporaryDirectory() as temp:
                resp = requests.Response()
                resp.status_code = code
                active.post.reset_mock()
                active.post.return_value = resp
                with self.assertRaises(requests.HTTPError):
                    mcg.fetch_mcg(temp, 'test', 'example.test', None)
                active.post.assert_called_once()
                self.assertFalse((Path(temp) / 'test.json.gz').exists())


if __name__ == '__main__':
    unittest.main()
