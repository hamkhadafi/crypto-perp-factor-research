"""Client for the public Binance archive (data.binance.vision).

Listings include an ETag, which for these files is the MD5, so downloads are verified without
fetching the separate CHECKSUM files.
"""

import hashlib
import os
import threading
import time
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import requests

LIST_URL = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FILE_URL = "https://data.binance.vision"
MONTHLY = "data/futures/um/monthly"
DAILY = "data/futures/um/daily"
_NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
_TIMEOUT = 20
_ATTEMPTS = 6
_TRANSIENT = (
    requests.ConnectionError,
    requests.Timeout,
    requests.exceptions.ChunkedEncodingError,
)
_local = threading.local()


@dataclass(frozen=True)
class ArchiveFile:
    key: str
    size: int
    md5: str

    @property
    def name(self) -> str:
        return self.key.rsplit("/", 1)[-1]


class IntegrityError(RuntimeError):
    """Downloaded bytes do not match the checksum published by the archive."""


def _session() -> requests.Session:
    # requests.Session is not guaranteed to be thread-safe, so keep one per thread.
    if not hasattr(_local, "session"):
        _local.session = requests.Session()
    return _local.session


def _get(url: str, params: dict | None = None, headers: dict | None = None) -> requests.Response:
    """GET with retries, including connections that die mid-body, which urllib3's Retry misses."""
    for attempt in range(_ATTEMPTS):
        try:
            response = _session().get(url, params=params, headers=headers, timeout=_TIMEOUT)
            if response.status_code < 500 and response.status_code != 429:
                response.raise_for_status()
                return response
            error: Exception = requests.HTTPError(f"{response.status_code} for {url}")
        except _TRANSIENT as exc:
            error = exc
        time.sleep(0.5 * 2**attempt)
    raise error


def download_prefix(url: str, size: int) -> bytes | None:
    """First `size` bytes of a file, or None when it does not exist."""
    try:
        return _get(url, headers={"Range": f"bytes=0-{size - 1}"}).content
    except requests.HTTPError as error:
        if error.response is not None and error.response.status_code == 404:
            return None
        raise


def parse_listing(xml: str) -> tuple[list[str], list[ArchiveFile], str | None]:
    """Return (sub-prefixes, files, marker of the next page or None)."""
    root = ET.fromstring(xml)
    prefixes = [el.text or "" for el in root.findall("s3:CommonPrefixes/s3:Prefix", _NS)]
    files = [
        ArchiveFile(
            key=el.findtext("s3:Key", "", _NS),
            size=int(el.findtext("s3:Size", "0", _NS)),
            md5=el.findtext("s3:ETag", "", _NS).strip('"'),
        )
        for el in root.findall("s3:Contents", _NS)
    ]
    if root.findtext("s3:IsTruncated", "false", _NS) != "true":
        return prefixes, files, None
    # S3 only sends NextMarker when a delimiter is used; otherwise the last key is the marker.
    marker = root.findtext("s3:NextMarker", None, _NS) or (files[-1].key if files else None)
    return prefixes, files, marker


def _list(prefix: str, delimiter: str = "") -> tuple[list[str], list[ArchiveFile]]:
    prefixes: list[str] = []
    files: list[ArchiveFile] = []
    marker: str | None = ""
    while marker is not None:
        params = {"prefix": prefix, "delimiter": delimiter, "marker": marker, "max-keys": 1000}
        page_prefixes, page_files, marker = parse_listing(_get(LIST_URL, params).text)
        prefixes += page_prefixes
        files += page_files
    return prefixes, files


def list_symbols(kind: str) -> list[str]:
    """All symbols with monthly data of this kind, including delisted ones."""
    prefixes, _ = _list(f"{MONTHLY}/{kind}/", delimiter="/")
    return [p.rstrip("/").rsplit("/", 1)[-1] for p in prefixes]


def list_files(kind: str, symbol: str) -> list[ArchiveFile]:
    folder = f"{symbol}/1d" if kind == "klines" else symbol
    _, files = _list(f"{MONTHLY}/{kind}/{folder}/")
    return [f for f in files if f.name.endswith(".zip")]


def download(file: ArchiveFile, folder: Path) -> bool:
    """Download one file. Return False when a valid copy is already on disk."""
    target = folder / file.name
    if target.exists() and hashlib.md5(target.read_bytes()).hexdigest() == file.md5:
        return False
    response = _get(f"{FILE_URL}/{file.key}")
    digest = hashlib.md5(response.content).hexdigest()
    if digest != file.md5:
        raise IntegrityError(f"{file.key}: expected md5 {file.md5}, got {digest}")
    folder.mkdir(parents=True, exist_ok=True)
    # Write then rename, so an interrupted run never leaves a half-written file behind.
    partial = target.with_suffix(".part")
    partial.write_bytes(response.content)
    os.replace(partial, target)
    return True


def sync(kind: str, symbols: Iterable[str], raw: Path, workers: int = 24) -> tuple[int, int]:
    """Mirror monthly files for the symbols. Return (downloaded, already present)."""
    symbols = list(symbols)
    with ThreadPoolExecutor(workers) as pool:
        listings = pool.map(lambda s: (s, list_files(kind, s)), symbols)
        jobs = [(f, raw / kind / s) for s, files in listings for f in files]
        fetched = sum(pool.map(lambda job: download(*job), jobs))
    return fetched, len(jobs) - fetched


def sync_daily_bars(missing: dict[str, set[str]], raw: Path, workers: int = 24) -> int:
    """Fetch single-day bars for days (YYYY-MM-DD) the monthly files lack. Return the count."""

    def available(item: tuple[str, set[str]]) -> list[tuple[ArchiveFile, Path]]:
        symbol, days = item
        _, files = _list(f"{DAILY}/klines/{symbol}/1d/")
        # Names look like BTCUSDT-1d-2022-02-26.zip
        return [(f, raw / "klines_daily" / symbol) for f in files if f.name[-14:-4] in days]

    with ThreadPoolExecutor(workers) as pool:
        jobs = [job for found in pool.map(available, missing.items()) for job in found]
        list(pool.map(lambda job: download(*job), jobs))
    return len(jobs)
