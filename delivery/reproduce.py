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
    "demo": "Start the local, memory-only interactive HTML5 comparison.",
    "coverage": "Check registered point actions, arbitrary-bed limits and derivative rejection.",
    "evolution": "Compare independent wet PDE and quotient Cauchy evolutions (64 draws).",
    "inverse": "Run an ideal inverse control and three observational tests (16 draws).",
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
    "closed_loop": "Run the Two-Gate unknown-flux MovingFrameFluxNet closed loop & zero-leakage summary.",
    "validity": "Run 5-tier global, local, Lean 4 kernel, and novelty/credibility audit.",
}


def dependencies(profile):
    """Symbolic checks work without the numerical and training packages."""
    packages = ["sympy", "mpmath"]
    if profile not in ("smoke", "symbolic", "points", "audit", "validity"):
        packages.extend(["numpy", "scipy"])
    if profile == "validity":
        packages.extend(["numpy", "scipy"])
    if profile in ("maps", "inverse", "demo"):
        packages.append("h5py")
    if profile in ("ml", "closed_loop"):
        packages.append("torch")
    versions = {}
    for name in packages:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            suffix = {"maps": "-maps", "ml": "-ml", "demo": "-live", "inverse": "-live"}.get(
                profile, ""
            )
            raise SystemExit(
                f"Missing {name}. From the repository root run:\n"
                f"  python -m pip install -r delivery/requirements{suffix}.txt"
            ) from None
    return versions


def replay(profile, out, options):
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

    if profile in ("demo", "coverage", "evolution", "inverse"):
        os.environ.update({k: v for k, v in env.items() if k.endswith("_THREADS")})
        sys.path.insert(0, str(ROOT / FOLLOW_UP))
        if profile == "demo":
            from evolution.server import serve

            return serve(options.port, offline=options.offline, launch=not options.no_browser)
        if profile == "coverage":
            from evolution.scope import scope

            result = scope()
        elif profile == "evolution":
            from evolution.experiments import evolution

            result = evolution(options.samples or 64, options.seed, options.workers)
            print(
                f"Accepted cloud trials {result['cloud']['accepted']}/{result['draws']}. "
                f"Recorded exclusions {len(result['rejected'])}."
            )
        else:
            from evolution.known import inverse_control
            from evolution.observations import observations

            result = observations(options.offline)
            result["known_family"] = inverse_control(
                options.samples or 16, options.seed, options.workers
            )
        (out / f"{profile}.json").write_text(
            json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
    elif profile == "smoke":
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
        run("delivery/check_evolution_report.py")
        report("delivery/check_global_local_validity")
    elif profile == "validity":
        report("delivery/check_global_local_validity")
    elif profile == "closed_loop":
        run("-B", "delivery/evolution/closed_loop.py")
    elif profile == "tests":
        run("-m", "unittest", "discover", "-s", FOLLOW_UP, "-v")
        run("-m", "unittest", "-v", "delivery/evolution/test_acceptance.py")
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
    parser.add_argument("--samples", type=int, help="Number of ideal draws for evolution or inverse")
    parser.add_argument("--workers", type=int, default=1, help="Parallel processes for ideal draws")
    parser.add_argument("--seed", type=int, default=1308225, help="Seed for the ideal design")
    parser.add_argument(
        "--offline", action="store_true", help="Require cached measurements for inverse or demo"
    )
    parser.add_argument(
        "--no-browser", action="store_true", help="Start the demo without opening a tab"
    )
    parser.add_argument(
        "--port", type=int, default=8765, help="Demo loopback port, 0 selects a free port"
    )
    args = parser.parse_args()
    if args.samples is not None and (args.samples < 1 or args.profile not in ("evolution", "inverse")):
        parser.error("--samples requires a positive number for evolution or inverse")
    if args.workers < 1 or (args.workers != 1 and args.profile not in ("evolution", "inverse")):
        parser.error("--workers requires a positive count for evolution or inverse")
    if args.seed < 0 or not 0 <= args.port <= 65535:
        parser.error("Use a non-negative seed and a port between 0 and 65535")
    if args.offline and args.profile not in ("demo", "inverse"):
        parser.error("--offline is available for demo and inverse")
    if args.profile == "demo" and args.output_dir is not None:
        parser.error("The demo does not write results")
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
    if profile == "demo":
        return replay(profile, None, args)
    destination.mkdir(parents=True, exist_ok=True)
    # Publish only a complete replay. A failed command cannot truncate the last good report.
    with TemporaryDirectory(dir=destination) as tmp:
        stage = Path(tmp)
        try:
            replay(profile, stage, args)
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
