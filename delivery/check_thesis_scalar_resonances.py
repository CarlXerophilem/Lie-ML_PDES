"""Replay the unrestricted scalar support and uniform Hessian rows; read-only."""

import argparse
from dataclasses import replace

import sympy as sp

from lie_reduce.determining import smooth_symmetries
from lie_reduce.hidden import special_kernel
from lie_reduce.models import scalar_spec
from lie_reduce.scalar_certificate import verify_uniform_rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--repo-m5", action="store_true", help="also check the classification entry point at m=5"
    )
    args = p.parse_args()
    if not __debug__:
        raise RuntimeError("run without -O: certificate checks use assertions")
    for model in ("P", "L"):
        info = verify_uniform_rows(model)
        print(f"{model}: {info['term_count']} terms, {info['group_count']} jet-q groups")
        print(f"  support={info['support']}, collisions={info['unrestricted_resonances']}")
        print(f"  m=5 groups={info['m5_groups']}; uniform elimination verified")
        if args.repo_m5:
            repo = "M" if model == "L" else model
            m = sp.Symbol("m", real=True)
            spec = scalar_spec(repo, m)
            verdict = smooth_symmetries(spec)
            assert verdict["smooth_to_affine_proved"] and verdict["stratum_hessian_checks"]["5"]
            assert verdict["unrestricted_resonances"] == [1, 2, 3, 4, 5]
            fixed = scalar_spec(repo, 5)
            rank = special_kernel(fixed)["rank"]
            assert rank == 8 and smooth_symmetries(fixed)["dimension"] == 4
            invalid = replace(spec, positive=spec.positive[1:])
            assert smooth_symmetries(invalid, exponent=m)["smooth_to_affine_proved"] is False
            assert smooth_symmetries(invalid)["smooth_to_affine_proved"] is False
            assert (
                smooth_symmetries(replace(fixed, positive=fixed.positive[1:]))[
                    "smooth_to_affine_proved"
                ]
                is False
            )
            try:
                smooth_symmetries(spec, exponent=m + 1)
            except ValueError as exc:
                assert "declared parameter Symbol" in str(exc)
            else:
                raise AssertionError("non-symbol exponent selector accepted")
            print(f"  {repo}: actual affine rank at m=5 is {rank}")


if __name__ == "__main__":
    main()
