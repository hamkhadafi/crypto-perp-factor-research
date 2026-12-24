import hashlib

import pytest

from perpfactors import archive

LISTING = """<?xml version="1.0"?>
<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">
  <IsTruncated>{truncated}</IsTruncated>
  <Contents><Key>a/one.zip</Key><ETag>&quot;abc&quot;</ETag><Size>10</Size></Contents>
  <Contents><Key>a/two.zip</Key><ETag>&quot;def&quot;</ETag><Size>20</Size></Contents>
  <CommonPrefixes><Prefix>a/b/</Prefix></CommonPrefixes>
</ListBucketResult>"""


class FakeSession:
    def __init__(self, content: bytes):
        self.content = content
        self.calls = 0

    def get(self, url, timeout):
        self.calls += 1
        return self

    def raise_for_status(self):
        pass


def test_listing_strips_etag_quotes_and_stops_on_last_page():
    prefixes, files, marker = archive.parse_listing(LISTING.format(truncated="false"))
    assert prefixes == ["a/b/"]
    assert files[0] == archive.ArchiveFile("a/one.zip", 10, "abc")
    assert marker is None


def test_truncated_listing_without_next_marker_continues_from_last_key():
    _, _, marker = archive.parse_listing(LISTING.format(truncated="true"))
    assert marker == "a/two.zip"


def test_download_is_idempotent(tmp_path, monkeypatch):
    session = FakeSession(b"payload")
    monkeypatch.setattr(archive, "_session", lambda: session)
    file = archive.ArchiveFile("a/one.zip", 7, hashlib.md5(b"payload").hexdigest())

    assert archive.download(file, tmp_path) is True
    assert archive.download(file, tmp_path) is False
    assert session.calls == 1


def test_corrupt_download_is_rejected_and_not_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(archive, "_session", lambda: FakeSession(b"truncated"))
    file = archive.ArchiveFile("a/one.zip", 7, hashlib.md5(b"payload").hexdigest())

    with pytest.raises(archive.IntegrityError):
        archive.download(file, tmp_path)
    assert list(tmp_path.iterdir()) == []
