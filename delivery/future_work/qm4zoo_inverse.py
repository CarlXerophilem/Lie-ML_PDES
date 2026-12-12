"""Backward point-symmetry audit on the corrected QM4ZOO join. No differentiation of data."""
from collections import defaultdict
from fractions import Fraction
import json
from math import fsum, log, sqrt
from pathlib import Path
import sys

from flume import load_runs
from inlet import CACHE, read
import sympy as s

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lie_reduce.models import euler_spec, planar_e2_spec


def observation_kernel(spec):
    """Even knowing the full local water flux would leave a point direction unseen."""
    j = spec.jets
    h, *velocity, bed = j.dependent
    jac = s.Matrix([h*w for w in velocity]).jacobian([h, *velocity])
    direction, = jac.nullspace()
    direction = s.simplify(direction*h/direction[0])
    expected = s.Matrix([h, *(-w for w in velocity)])
    if direction != expected or jac*direction != s.zeros(len(velocity), 1):
        raise ArithmeticError("water flux kernel")
    field = [0]*len(j.independent) + list(direction) + [0]
    mass = spec.equations[0]
    ht = spec.principal[0]
    defect = j.act(mass, field).subs(ht, ht-mass).expand()
    if not defect or s.expand(defect+mass-ht) != 0:
        raise ArithmeticError("expected nonzero continuity defect")
    return dict(direction=list(map(str, direction)), on_shell_mass_defect=str(defect))


def collisions(runs):
    """Exact grouping of the reported decimal discharges, without binning meter data."""
    groups = defaultdict(list)
    for run in runs:
        clips = run.q_clips_l_s
        q = sum(Fraction(str(x)) for x in clips)/len(clips)
        groups[q].append(run)
    rss = []
    for group in groups.values():
        values = [log(r.report_mass_kg) for r in group]
        mean = fsum(values)/len(group)
        rss.extend((v-mean)**2 for v in values)
    return dict(runs=len(runs), distinct_clip_means=len(groups),
                best_in_sample_log_rmse=sqrt(fsum(rss)/len(runs)),
                repeats={str(q): {r.key: round(r.report_mass_kg, 8) for r in group}
                         for q, group in sorted(groups.items()) if len(group)>1})


def replay():
    runs, _, meta = load_runs()
    CACHE.mkdir(exist_ok=True, parents=True)
    obs = dict(read(line) for line in Path(__file__).with_name("inlet.sha256").read_text().splitlines())
    if set(obs) != {r.key for r in runs}:
        raise ValueError("hydrograph join")
    screened = [r for r in runs if not r.missing_mass_row_names
                and abs(obs[r.key]["active_samples"]-14400) <= 720]
    fields = json.loads(Path(__file__).with_name("flume_fields.json").read_text())
    gates = {k: v for k, v in fields["admission_checks"].items()
             if k != "spatial_pde_fit_run" and not v}
    if not gates:
        raise ValueError("Reassess the field operator with the newly admitted observations")
    return dict(inputs=meta["inputs"], active_meter_samples=sum(v["active_samples"] for v in obs.values()),
                clip_rows=sum(len(r.q_clips_l_s) for r in runs),
                mass_rows=sum(r.mass_rows for r in runs),
                full=collisions(runs), screened=collisions(screened),
                screened_hour_labels=collisions([r for r in screened if r.complete_hour_labels]),
                flux_kernel={p.name: observation_kernel(p) for p in (euler_spec(), planar_e2_spec())},
                field_audit_date=fields["checked_utc_date"], missing_field_checks=list(gates),
                identified_pde=None, identified_generators=None, local_exponent=None)


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, allow_nan=False))
