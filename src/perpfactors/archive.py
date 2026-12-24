"""Client for the public Binance archive (data.binance.vision).

The archive is an S3 bucket, so one listing call returns names, sizes and ETags.
For these single-part uploads the ETag is the MD5 of the file, which lets us verify
every download without fetching a separate CHECKSUM file.
"""

import hashlib
import os
import threading
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

LIST_URL = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
FILE_URL = "https://data.binance.vision"
MONTHLY = "data/futures/um/monthly"
_NS = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
_TIMEOUT = 60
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
        retry = Retry(total=5, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504))
        session = requests.Session()
        session.mount("https://", HTTPAdapter(max_retries=retry))
        _local.session = session
    return _local.session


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
        response = _session().get(LIST_URL, params=params, timeout=_TIMEOUT)
        response.raise_for_status()
        page_prefixes, page_files, marker = parse_listing(response.text)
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
    response = _session().get(f"{FILE_URL}/{file.key}", timeout=_TIMEOUT)
    response.raise_for_status()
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
