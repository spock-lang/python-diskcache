"""
Regression test: Cache.get(), __contains__(), pop(), touch(), and add() treat
an entry with expire_time <= now (e.g. expire=0) as expired. Cache.incr(),
decr(), pull(), peek(), peekitem(), and expire() must use the same <= now
boundary instead of strict < now so expired keys are never resurrected or
mutated.
"""
import shutil
import tempfile
from unittest import mock

import diskcache


def test_incr_decr_respect_exact_expire_boundary():
    tmpdir = tempfile.mkdtemp()
    try:
        now = [1000.0]
        with mock.patch("diskcache.core.time.time", side_effect=lambda: now[0]):
            with diskcache.Cache(tmpdir) as cache:
                cache.set("counter", 42, expire=0)
                assert "counter" not in cache
                assert cache.get("counter", default="MISS") == "MISS"
                # Expired at expire_time == now: incr must start from default=0
                assert cache.incr("counter", delta=1, default=0) == 1
                assert cache.get("counter") == 1

                cache.set("str_key", "hello", expire=0)
                assert cache.get("str_key", default="MISS") == "MISS"
                # Must not raise TypeError by attempting "hello" + 1 on an expired key
                assert cache.incr("str_key", delta=1, default=0) == 1
                assert cache.get("str_key") == 1
    finally:
        shutil.rmtree(tmpdir)


def test_pull_peek_peekitem_respect_exact_expire_boundary():
    tmpdir = tempfile.mkdtemp()
    try:
        now = [2000.0]
        with mock.patch("diskcache.core.time.time", side_effect=lambda: now[0]):
            with diskcache.Cache(tmpdir) as cache:
                cache.push("expired_item", expire=0)
                assert cache.peek(default=("MISS", None)) == ("MISS", None)
                assert cache.pull(default=("MISS", None)) == ("MISS", None)

                cache.set("k", "v", expire=0)
                try:
                    item = cache.peekitem()
                except KeyError:
                    item = None
                assert item is None
    finally:
        shutil.rmtree(tmpdir)
