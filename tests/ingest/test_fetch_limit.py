"""The fetcher's size limit (#92): bodies are streamed and cut off past ``max_bytes``."""

import gzip

import pytest

httpx = pytest.importorskip("httpx")

from lexcore.ingest.http import (  # noqa: E402
    DEFAULT_MAX_BYTES,
    Fetcher,
    FetchTooLarge,
)

URL = "https://example.test/doc.xml"
KIB = 1024


class _Chunks(httpx.SyncByteStream):
    """A response body served in pieces, counting how many the fetcher pulled."""

    def __init__(self, data: bytes, size: int = KIB):
        self.parts = [data[i : i + size] for i in range(0, len(data), size)]
        self.served = 0

    def __iter__(self):
        for part in self.parts:
            self.served += 1
            yield part


def _fetcher(tmp_path, handler, **kw):
    f = Fetcher(tmp_path, min_interval=0, retries=kw.pop("retries", 1), **kw)
    f._client = httpx.Client(transport=httpx.MockTransport(handler))
    return f


def _serve(body, status=200, headers=None, calls=None):
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        if calls is not None:
            calls.append(request)
        return httpx.Response(status, stream=body, headers=headers or {})

    return handler


def _cached(tmp_path):
    return [p for p in tmp_path.rglob("*") if p.is_file()]


def test_oversized_plain_body_is_rejected_before_it_is_read_whole(tmp_path):
    body = _Chunks(b"x" * (64 * KIB))
    calls = []
    f = _fetcher(tmp_path, _serve(body, calls=calls), max_bytes=8 * KIB, retries=3)
    with pytest.raises(FetchTooLarge) as err:
        f.get(URL)
    assert URL in str(err.value) and "8,192-byte limit" in str(err.value)
    assert body.served < len(body.parts)
    assert len(calls) == 1  # not retried: the same URL would be just as large
    assert _cached(tmp_path) == []


def test_small_gzip_body_that_expands_past_the_limit_is_rejected(tmp_path):
    compressed = gzip.compress(b"\0" * (16 * KIB * KIB))  # 16 MiB of zeros, about 16 KiB gzipped
    assert len(compressed) < 64 * KIB
    body = _Chunks(compressed, size=256)
    f = _fetcher(tmp_path, _serve(body, headers={"content-encoding": "gzip"}), max_bytes=KIB * KIB)
    with pytest.raises(FetchTooLarge):
        f.get(URL)
    assert body.served < len(body.parts)
    assert _cached(tmp_path) == []


def test_declared_length_over_the_limit_is_rejected_unread(tmp_path):
    body = _Chunks(b"x" * (16 * KIB))
    headers = {"content-length": str(16 * KIB)}
    f = _fetcher(tmp_path, _serve(body, headers=headers), max_bytes=8 * KIB)
    with pytest.raises(FetchTooLarge):
        f.get(URL)
    assert body.served == 0


@pytest.mark.parametrize("encoding", ["", "gzip"])
def test_a_normal_fetch_under_the_limit_still_works(tmp_path, encoding):
    text = b"<doc>" + b"provision " * 500 + b"</doc>"
    data = gzip.compress(text) if encoding else text
    headers = {"content-type": "application/xml"}
    if encoding:
        headers["content-encoding"] = encoding
    f = _fetcher(tmp_path, _serve(_Chunks(data), headers=headers), max_bytes=len(text))
    resp = f.get(URL, accept="application/xml")
    assert resp.status == 200 and resp.content == text and not resp.from_cache
    assert f.get(URL, accept="application/xml").from_cache


def test_the_range_path_works_under_the_same_limit(tmp_path):
    def fetch(n, limit):
        handler = _serve(_Chunks(b"P" * n), status=206)
        f = _fetcher(tmp_path / str(n), handler, max_bytes=limit)
        return f.get(URL, accept="application/zip", headers={"Range": f"bytes=0-{n - 1}"})

    resp = fetch(4 * KIB, 4 * KIB)
    assert resp.status == 206 and len(resp.content) == 4 * KIB
    with pytest.raises(FetchTooLarge):
        fetch(4 * KIB + 1, 4 * KIB)


def test_the_limit_defaults_and_reads_the_environment(tmp_path, monkeypatch):
    monkeypatch.delenv("LEXCORE_INGEST_MAX_BYTES", raising=False)
    assert Fetcher(tmp_path).max_bytes == DEFAULT_MAX_BYTES
    monkeypatch.setenv("LEXCORE_INGEST_MAX_BYTES", "1234")
    assert Fetcher(tmp_path).max_bytes == 1234
    assert Fetcher(tmp_path, max_bytes=99).max_bytes == 99


def test_the_default_fits_the_largest_file_fetched_today():
    # HK e-Legislation ZIP (hkel_c_leg_cap_301_cap_600_en.zip), Content-Length on 2026-12-18.
    # It is read by Range, but a server that ignored Range would send it whole.
    assert DEFAULT_MAX_BYTES > 560_591_115
