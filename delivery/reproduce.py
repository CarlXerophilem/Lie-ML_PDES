"""Replay one experiment from any directory, without editing published results."""

import argparse
import json
import os
from importlib import metadata
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
FOLLOW_UP = "delivery/future_work"
PROFILES = {
    "smoke": "Verify the Eulerian time-translation quotient (default).",
    "symbolic": "Reproduce the dissertation's five symbolic reports.",
    "points": "Check unrestricted point rows and shared-family dilations.",
    "audit": "Verify the manuscript, scalar resonances and frozen figure data.",
    "tests": "Run the offline follow-up test suite.",
    "flume": "Evaluate the bundled QM4ZOO outlet tables offline.",
    "inlet": "Replay measured forcings and the inverse check. Downloads missing pinned files.",
    "numerics": "Check critical points, wet flow, resonances and the shared kernel.",
    "maps": "Evaluate bed and prior-surface forecasts from cached Kinect data.",
    "ml": "Run the optional CPU training, figure export and discovery suite.",
}


def dependencies(profile):
    """Symbolic checks work without the numerical and training packages."""
    packages = ["sympy", "mpmath"]
    if profile not in ("smoke", "symbolic", "points", "audit"):
        packages.extend(["numpy", "scipy"])
    if profile == "maps":
        packages.append("h5py")
    if profile == "ml":
        packages.append("torch")
    versions = {}
    for name in packages:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            suffix = {"maps": "-maps", "ml": "-ml"}.get(profile, "")
            raise SystemExit(
                f"Missing {name}. From the repository root run:\n"
                f"  python -m pip install -r delivery/requirements{suffix}.txt"
            ) from None
    return versions


def replay(profile, out):
    """Each command gets a clean interpreter, the checkout root and one BLAS thread."""
    env = dict(
        os.environ,
        PYTHONHASHSEED="0",
        PYTHONUTF8="1",
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        BLIS_NUM_THREADS="1",
    )

    def run(*args, capture=False):
        print("  python", *args, flush=True)
        return subprocess.run(
            [sys.executable, *args],
            cwd=ROOT,
            env=env,
            check=True,
            stdout=subprocess.PIPE if capture else None,
        ).stdout

    def report(script):
        data = run(script + ".py", capture=True)
        json.loads(data)  # Catch progress text accidentally mixed into a JSON report.
        (out / (Path(script).name + ".json")).write_bytes(data)

    if profile == "smoke":
        run(
            "delivery/reduce_pde.py",
            "--model",
            "E1",
            "--subalgebra",
            "X1",
            "--stage-seconds",
            "0",
            "--output",
            out / "E1.json",
        )
    elif profile == "symbolic":
        for script in (
            "symbolic_sv2022",
            "symbolic_sve2026",
            "symbolic_new_model2026",
            "verify_planar",
        ):
            report("delivery/" + script)
        run(
            "delivery/reproduce_sve2026.py",
            "--order",
            "6",
            "--output",
            out / "source_reproduction.json",
        )
    elif profile == "points":
        report(f"{FOLLOW_UP}/point_audit")
    elif profile == "audit":
        run("delivery/check_thesis_math_audit.py")
        run("delivery/check_thesis_scalar_resonances.py", "--repo-m5")
        run("delivery/emit_compact_receipt_macros.py", "--check")
        report("delivery/check_mathematics_quality")
    elif profile == "tests":
        run("-m", "unittest", "discover", "-s", FOLLOW_UP, "-v")
    elif profile == "flume":
        run(f"{FOLLOW_UP}/flume.py", "--output", out / "flume.json")
    elif profile == "inlet":
        report(f"{FOLLOW_UP}/inlet")
        report(f"{FOLLOW_UP}/qm4zoo_inverse")
    elif profile == "numerics":
        for name in ("critical", "ibvp"):
            run(f"{FOLLOW_UP}/{name}.py", "--output", out / f"{name}.json")
        report(f"{FOLLOW_UP}/extensions")
        run(f"{FOLLOW_UP}/verify_kernel.py", "--output-dir", out)
    elif profile == "maps":
        if not (ROOT / "build/future-dambreak/members.json").is_file():
            raise SystemExit(
                f"From the repository root run: python {FOLLOW_UP}/dambreak_fetch.py --surface"
            )
        run(f"{FOLLOW_UP}/dambreak.py", "--out", out / "dambreak.json")
        run(f"{FOLLOW_UP}/dambreak.py", "--surface", "--out", out / "surface.json")
    elif profile == "ml":
        run("delivery/planar_ode_experiments.py", "--mode", "all", "--output-root", out)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(f"  {name:10} {description}" for name, description in PROFILES.items()),
    )
    parser.add_argument("profile", choices=PROFILES, nargs="?", default="smoke")
    parser.add_argument(
        "--output-dir", type=Path, help="Destination relative to your current directory"
    )
    args = parser.parse_args()
    if not __debug__ or os.environ.get("PYTHONOPTIMIZE", "0") not in ("", "0"):
        parser.error("Remove -O or PYTHONOPTIMIZE. The verification scripts require assertions.")
    profile = args.profile
    destination = (args.output_dir or ROOT / "build/reproduction" / profile).resolve()
    if any(destination.is_relative_to(ROOT / folder) for folder in ("delivery", "draft", "ref")):
        parser.error(
            "Choose an output directory outside delivery, draft and ref to preserve published files."
        )
    versions = dependencies(profile)
    print(f"{profile} | Python {sys.version.split()[0]} | {versions}", flush=True)
    destination.mkdir(parents=True, exist_ok=True)
    # Publish only a complete replay. A failed command cannot truncate the last good report.
    with TemporaryDirectory(dir=destination) as tmp:
        stage = Path(tmp)
        try:
            replay(profile, stage)
        except subprocess.CalledProcessError as error:
            if error.stdout:
                print(error.stdout.decode("utf-8", errors="replace"), file=sys.stderr)
            raise SystemExit(
                f"{profile} failed (exit {error.returncode}). See the error above."
            ) from None
        record = dict(
            profile=profile,
            python=sys.version.split()[0],
            packages=versions,
            files=sorted(
                path.relative_to(stage).as_posix() for path in stage.rglob("*") if path.is_file()
            ),
        )
        (stage / f"{profile}-run.json").write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8"
        )
        for path in list(stage.rglob("*")):
            if path.is_file():
                target = destination / path.relative_to(stage)
                target.parent.mkdir(parents=True, exist_ok=True)
                path.replace(target)
    print(f"Passed {profile}. Results in {destination}")


if __name__ == "__main__":
    main()
