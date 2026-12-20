#!/usr/bin/env python3
"""Read each store's public catalog (one slow pass) -> raw/<store>.json.gz (small, fields we use only)."""
import json, sys, os, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__))
# store key, host, platform store id (None = single-store site)
MCG = [
  ("breadberry",  "breadberry.com", 1),
  ("certo",       "certomarket.com", None),
  ("mega53",      "mega53market.com", None),
  ("landaus",     "landausmarket.com", None),
  ("mountain-fruit", "shopmountainfruit.com", None),
  ("market-place", "kosherfamily.com", None),
  ("empire",      "empirekoshersupermarket.com", None),
  ("rosemary",    "rosemarykosher.com", None),
  ("all-fresh",   "allfreshsupermarket.com", None),
]
sys.path.insert(0, os.path.dirname(HERE))
from mcg_catalog import fetch_mcg as read_catalog


def fetch_mcg(key, host, sid):
    return read_catalog(os.path.join(HERE, 'raw'), key, host, sid)


def run(keys=None):
    groups = {}
    for st in MCG:
        if keys and st[0] not in keys: continue
        groups.setdefault(st[1], []).append(st)
    def host_job(sts):
        res = []
        for st in sts:
            try: res.append(fetch_mcg(*st))
            except Exception as e: res.append({"store": st[0], "error": repr(e)[:300]})
            print(res[-1], flush=True)
        return res
    if not groups:
        return []
    with cf.ThreadPoolExecutor(min(len(groups), 5)) as ex:
        return [m for r in ex.map(host_job, groups.values()) for m in r]
if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1:] or None)))
