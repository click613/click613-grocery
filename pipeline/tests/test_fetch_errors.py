from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fetch_errors import collect, sanitize


class FetchErrorTests(unittest.TestCase):
    def test_secrets_are_removed(self):
        text = sanitize("HTTPError('403 for url: https://user:pw@shop.test/a/b?apiKey=abc123#x') "
                        "Authorization: Bearer abc.def token=zzz me@shop.test k9AAAAAAAAAAAAAAAAAAAAAAAAAAA")
        self.assertIn('https://shop.test/a/b', text)
        for secret in ('pw@', 'abc123', 'abc.def', 'zzz', 'me@shop.test', 'k9AAAA'):
            self.assertNotIn(secret, text)

    def test_reads_each_reader_format(self):
        with tempfile.TemporaryDirectory() as root:
            d = Path(root) / 'grocery-x'
            d.mkdir()
            (d / 'daily_fetch_mcg.log').write_text("{'store': 'a', 'error': \"ValueError('bad')\"}\n"
                                                   '[{"store": "a", "error": "ValueError(\'bad\')"}]\n')
            (d / 'fetch_v2_b.log').write_text('{"store": "b", "error": "Error: not json"}\n{"store": "c", "count": 4}\nSUMMARY []\n')
            (d / 'daily_fetch_kv.log').write_text('Traceback (most recent call last):\n  File "x"\nAssertionError: could not read site config\n')
            got = {(e['store'], e['error']) for e in collect(root)}
        self.assertEqual(got, {('a', "ValueError('bad')"), ('b', 'Error: not json'),
                               ('daily_fetch_kv', 'AssertionError: could not read site config')})


if __name__ == '__main__':
    unittest.main()
