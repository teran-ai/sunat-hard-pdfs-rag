import dataclasses
import hashlib

from scripts import download as dl
from src.corpus import DOCS

BODY = b"%PDF-1.7 official"
SPEC = dataclasses.replace(DOCS[0], sha256=hashlib.sha256(BODY).hexdigest())


def fake_get(body):
    def get(url, dest):
        dest.write_bytes(body)
    return get


def test_downloads_a_missing_file_when_the_sha256_matches(tmp_path):
    ok, msg = dl.fetch(SPEC, tmp_path, get=fake_get(BODY))
    assert ok and "downloaded" in msg
    assert (tmp_path / SPEC.file).read_bytes() == BODY


def test_never_writes_a_download_whose_sha256_differs(tmp_path):
    ok, msg = dl.fetch(SPEC, tmp_path, get=fake_get(b"changed upstream"))
    assert not ok and "not written" in msg
    assert list(tmp_path.iterdir()) == []


def test_keeps_a_different_local_file_unless_forced(tmp_path):
    (tmp_path / SPEC.file).write_bytes(b"older copy")
    ok, msg = dl.fetch(SPEC, tmp_path, get=fake_get(BODY))
    assert not ok and "kept" in msg
    assert (tmp_path / SPEC.file).read_bytes() == b"older copy"

    ok, _ = dl.fetch(SPEC, tmp_path, force=True, get=fake_get(BODY))
    assert ok and (tmp_path / SPEC.file).read_bytes() == BODY


def test_does_not_download_a_file_that_already_matches(tmp_path):
    (tmp_path / SPEC.file).write_bytes(BODY)

    def must_not_download(url, dest):
        raise AssertionError("downloaded a file that was already there")

    ok, msg = dl.fetch(SPEC, tmp_path, get=must_not_download)
    assert ok and "matches" in msg
