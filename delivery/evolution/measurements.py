"""Pinned observations only. Model coefficients and predictions never enter the cache."""

import hashlib
import io
import json
from pathlib import Path
import re
from urllib.request import urlopen
import zipfile

import numpy as np

from flume import MASS, load_runs, read_input, tab_rows
from inlet import CACHE, load_measurements, screened_runs

BUILD = Path(__file__).resolve().parents[2] / "build"
FISH_DOI = "10.5281/zenodo.16787119"
ARCHIVE = "J_Fe_et_al_2025_Data.zip"
FISH_HASH = "91af48b42b88f440d1d8b361169281c03ca80dc69b515fdc8c1d349f4879cc74"
SURVEY_HASH = "0b377ca851ee482af5abc9e46c0e2c18c324436f4e2e643e76fbb26ef53163a7"


def fishway(offline=False):
    path = BUILD / "fishway" / ARCHIVE
    if path.exists() or offline:
        data = path.read_bytes()
    else:
        url = f"https://zenodo.org/api/records/16787119/files/{ARCHIVE}/content"
        with urlopen(url, timeout=45) as response:
            data = response.read(100_000)
    if hashlib.sha256(data).hexdigest() != FISH_HASH:
        raise ValueError("fishway archive checksum mismatch")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        folder = Path(ARCHIVE).stem + "/"
        return {
            name: vtu(archive.read(folder + member), name)
            for name, member in (
                ("Depth", "3_EscPcsExp_Depths.vtu"),
                ("Velocity", "4_EscPcsExp_Vel.vtu"),
            )
        }


def vtu(data, variable):
    """Read just the appended Float64 arrays of this uncompressed little-endian VTK release."""
    match = re.search(rb'<AppendedData[^>]+>\s*_', data)
    if not match or b'byte_order="LittleEndian" header_type="UInt64"' not in data[:300]:
        raise ValueError("unsupported VTK layout")
    header = data[: match.start()]
    count = int(re.search(rb'NumberOfPoints="(\d+)"', header)[1])

    def read(name, width):
        start = re.search(
            rb'<DataArray type="Float64" Name="' + name.encode() + rb'"[^>]+offset="(\d+)"', header
        )
        if not start:
            raise ValueError(f"missing VTK array {name}")
        i = match.end() + int(start[1])
        if int.from_bytes(data[i : i + 8], "little") != 8 * count * width:
            raise ValueError("VTK block size mismatch")
        a = np.frombuffer(data, "<f8", count * width, i + 8).reshape(count, width)
        if not np.isfinite(a).all():
            raise ValueError(f"nonfinite {name}")
        return a

    coordinates = read("Points", 3)[:, :2]
    values = read(variable, 1 if variable == "Depth" else 3)
    return coordinates, values[:, :2]


def surveys(offline=False):
    from dambreak_fetch import CASES, fetch

    cache = BUILD / "future-dambreak"
    path = cache / "members.json"
    manifest = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    expected = {"offset.h5", "surface1.h5", *(f"sand{i}.h5" for i in range(4))}
    for case in CASES:
        names = expected if case == "O4" else expected | {"surface2.h5"}
        records = manifest.get("members", {}).get(case, {})
        if not names.issubset(records) or any(not (cache / case / name).is_file() for name in names):
            if offline:
                raise FileNotFoundError(f"incomplete Kinect cache for {case} in offline mode")
            fetch(cache, list(CASES), surface=True)
            manifest = json.loads(path.read_text(encoding="utf-8"))
            break
    if hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest() != SURVEY_HASH:
        raise ValueError("expected the six pinned bed and prior-surface surveys")
    # load validates every member's hash, spatial grid and frame alignment.
    from dambreak import load

    return load(cache, surface=True)[0]


def flume(offline=False):
    runs, _, meta = load_runs()
    obs = load_measurements(runs, offline=offline)
    return runs, screened_runs(runs, obs), obs, meta


def measured_bins(screened):
    """Aggregate quarters to the reported hour only if the four labels are complete."""
    lines, _ = read_input("Metadata_Msout_TransportedGSD.txt")
    mass = {row[4]: float(row[5]) for _, _, row in tab_rows(lines, 2) if row[5]}
    result = []
    for run in screened:
        if not run.complete_hour_labels:
            continue
        totals = np.zeros(4)
        for name in run.row_names:
            totals[int(MASS.fullmatch(name)[2]) - 1] += mass[name]
        if not np.isclose(totals.sum(), run.report_mass_kg) or np.min(totals) <= 0:
            raise ValueError(f"inconsistent reported hour totals for {run.key}")
        command, water, feed = np.loadtxt(CACHE / (run.key + ".txt"), usecols=(2, 3, 4)).T
        active = command > 0
        samples = np.column_stack((water[active], (feed[active] > 0).astype(float)))
        result.append((run, samples, totals))
    return result
