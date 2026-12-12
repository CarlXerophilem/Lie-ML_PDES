"""Fetch selected CC-BY bed and water-surface HDF5 members from pinned public ZIPs."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import time
import urllib.error
import urllib.request
import zlib
import zipfile

RECORD = "https://zenodo.org/api/records/17777387"
DOI = "10.5281/zenodo.17777387"
CASES = {
    "O2": 249901221,
    "C2": 246931303,
    "O4": 158070327,
    "C4": 206177451,
    "P1": 263066628,
    "P2": 262321176,
}
MAX_CASE_DOWNLOAD = 32 * 1024**2


class RangeZip(io.RawIOBase):
    """Read only explicit verified HTTP range responses (never a fallback full GET)."""

    def __init__(self, url, size):
        self.url, self.size, self.pos, self.downloaded = url, size, 0, 0
        self.window = (0, b"")

    def seekable(self):
        return True

    def readable(self):
        return True

    def seek(self, off, whence=0):
        at = {0: 0, 1: self.pos, 2: self.size}[whence] + off
        if at < 0:
            raise OSError("negative range position")
        self.pos = at
        return self.pos

    def tell(self):
        return self.pos

    def read(self, n=-1):
        a = self.pos
        stop = self.size if n < 0 else min(a + n, self.size)
        if stop <= a:
            return b""
        start, window = self.window
        if start <= a and stop <= start + len(window):
            self.pos = stop
            return window[a - start : stop - start]
        data = self.get(a, stop)
        self.pos = stop
        return data

    def get(self, a, stop):
        amount = stop - a
        if self.downloaded + amount > MAX_CASE_DOWNLOAD:
            raise OSError("per-case retrieval cap exceeded")
        end = stop - 1
        req = urllib.request.Request(
            self.url, headers={"Range": f"bytes={a}-{end}", "Accept-Encoding": "identity"}
        )
        for attempt in range(2):
            try:
                with urllib.request.urlopen(req, timeout=22) as r:
                    if r.status != 206 or r.headers["Content-Range"] != f"bytes {a}-{end}/{self.size}":
                        raise OSError("server did not prove the exact bounded range")
                    data = r.read(amount + 1)
                if len(data) != amount:
                    if attempt:
                        raise EOFError("truncated or oversized response")
                    time.sleep(1)
                    continue
                break
            except urllib.error.HTTPError:
                raise
            except urllib.error.URLError:
                if attempt:
                    raise
                time.sleep(1)
        self.downloaded += amount
        return data

    def prefetch(self, a, stop):
        stop = min(stop, self.size)
        chunk = 786432

        def read_chunk(lo, hi):
            try:
                return self.get(lo, hi)
            except EOFError:
                if hi - lo < 65536:
                    raise
                mid = (lo + hi) // 2
                return read_chunk(lo, mid) + read_chunk(mid, hi)

        self.window = (
            a,
            b"".join(read_chunk(lo, min(stop, lo + chunk)) for lo in range(a, stop, chunk)),
        )


def fetch(cache, cases, list_only=False, surface=False):
    members = {}
    cache.mkdir(parents=True, exist_ok=True)
    for case in cases:
        backing = RangeZip(f"{RECORD}/files/{case}.zip/content", CASES[case])
        backing.prefetch(backing.size - 131072, backing.size)
        with zipfile.ZipFile(backing) as z:
            chosen = {}
            for info in z.infolist():
                name = PurePosixPath(info.filename).name
                match = re.fullmatch(r"(?:offset|sand[0-9]+)\.h5", name, re.IGNORECASE)
                if match is None or name.startswith("._") or "__MACOSX" in info.filename:
                    continue
                if name in chosen:
                    raise ValueError(f"duplicate survey filename in {case}: {name}")
                chosen[name] = info
            if surface:
                # A fixed time shared across all cases, chosen before fitting.
                for event in (1, 2):
                    if case == 'O4' and event == 2:  # no water2 directory in v2
                        continue
                    frames = {}
                    for info in z.infolist():
                        m = re.fullmatch(rf"{case}/water{event}_h5/wse_t(\d+)_(\d+)\.h5", info.filename)
                        if m:
                            frames[float(".".join(m.groups()))] = info
                    if not frames or min(abs(t - 1.5) for t in frames) > 0.05:
                        raise ValueError(f"No frame within 50 ms for {case} event {event}")
                    chosen[f"surface{event}.h5"] = frames[min(frames, key=lambda t: abs(t - 1.5))]
            if "offset.h5" not in chosen or len(chosen) < 4:
                raise ValueError(f"not enough bed snapshots in {case}")
            members[case] = {}
            for name, info in sorted(chosen.items()):
                record = {
                    "zip_member": info.filename,
                    "crc32": f"{info.CRC:08x}",
                    "compressed_bytes": info.compress_size,
                    "uncompressed_bytes": info.file_size,
                }
                if not list_only:
                    if info.file_size > 8 * 1024**2:
                        raise ValueError("survey member exceeds 8 MiB uncompressed safety cap")
                    dest = cache / case / name
                    b = (
                        dest.read_bytes()
                        if dest.exists() and dest.stat().st_size == info.file_size
                        else None
                    )
                    if b is None or zlib.crc32(b) != info.CRC:
                        a = info.header_offset
                        backing.prefetch(a, a + info.compress_size + 4096)
                        b = z.read(info)  # zipfile checks the source member's CRC.
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(b)
                    record["sha256"] = hashlib.sha256(b).hexdigest()
                members[case][name] = record
        print(
            case,
            len(chosen),
            sum(i.compress_size for i in chosen.values()),
            f"fetched {backing.downloaded}",
        )
    if not list_only:
        (cache / "members.json").write_text(
            json.dumps(
                {"record": RECORD, "doi": DOI, "license": "CC-BY-4.0", "members": members}, indent=2
            )
            + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, default=Path("build/future-dambreak"))
    p.add_argument("--cases", nargs="+", choices=list(CASES), default=list(CASES))
    p.add_argument("--list-only", action="store_true")
    p.add_argument("--surface", action="store_true", help="include the frames nearest 1.5 s")
    a = p.parse_args()
    fetch(a.cache, a.cases, a.list_only, a.surface)
