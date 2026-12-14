"""
Regression test: Rolling back a Cache.transact() transaction must neither
delete committed file-backed values nor leak newly created .val files on disk.
"""
import shutil
import tempfile

import pytest

import diskcache


def test_transact_rollback_preserves_deleted_file_backed_value():
    tmpdir = tempfile.mkdtemp()
    try:
        with diskcache.Cache(tmpdir, disk_min_file_size=16) as cache:
            payload = b"A" * 128
            cache.set("big", payload)
            assert cache.get("big") == payload

            with pytest.raises(RuntimeError):
                with cache.transact():
                    cache.delete("big")
                    raise RuntimeError("abort")

            assert "big" in cache
            assert cache.get("big") == payload
            assert cache.check(fix=False) == []
    finally:
        shutil.rmtree(tmpdir)


def test_transact_rollback_preserves_overwritten_value_and_cleans_new_file():
    tmpdir = tempfile.mkdtemp()
    try:
        with diskcache.Cache(tmpdir, disk_min_file_size=16) as cache:
            orig = b"A" * 128
            cache.set("big", orig)

            with pytest.raises(RuntimeError):
                with cache.transact():
                    cache.set("big", b"B" * 128)
                    cache.set("other", b"C" * 128)
                    raise RuntimeError("abort")

            assert cache.get("big") == orig
            assert cache.get("other") is None
            assert cache.check(fix=False) == []
    finally:
        shutil.rmtree(tmpdir)


def test_transact_commit_cleans_overwritten_files_without_leaks():
    tmpdir = tempfile.mkdtemp()
    try:
        with diskcache.Cache(tmpdir, disk_min_file_size=16) as cache:
            cache.set("big", b"A" * 128)
            with cache.transact():
                cache.set("big", b"B" * 128)
                cache.set("big", b"C" * 128)
            assert cache.get("big") == b"C" * 128
            assert cache.check(fix=False) == []
    finally:
        shutil.rmtree(tmpdir)
