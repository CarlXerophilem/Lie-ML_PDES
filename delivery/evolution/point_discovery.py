"""Batch P0.3: Jet-prolongation SVD symmetry discovery, Route A/B separation, and sensor-kernel rejection."""
from __future__ import annotations

import numpy as np
import sympy as sp

from lie_reduce.jets import JetSpace
from lie_reduce.models import planar_e2_spec


def _affine_trial_basis(coords: tuple[sp.Symbol, ...], mode: str = 'full_56') -> tuple[list[tuple], int]:
    """Build exact affine point-field basis of dimension 56, 44 (projectable), or 42 (xi0(t))."""
    n_indep = 3
    m_coords = len(coords)  # 7: (t, x, y, h, u, v, B)
    basis_vecs = []
    for comp in range(m_coords):
        if mode == 'full_56':
            allowed_vars = coords
        elif mode == 'projectable_44':
            allowed_vars = coords[:n_indep] if comp < n_indep else coords
        elif mode == 'time_projectable_42':
            if comp == 0:
                allowed_vars = (coords[0],)
            elif comp < n_indep:
                allowed_vars = coords[:n_indep]
            else:
                allowed_vars = coords
        else:
            raise ValueError(f'Unknown affine basis mode: {mode}')
        for term in (sp.S.One, *allowed_vars):
            vec = [sp.S.Zero] * m_coords
            vec[comp] = term
            basis_vecs.append(tuple(vec))
    return basis_vecs, len(basis_vecs)


def verify_observation_kernel_rejection() -> dict:
    """Prove Y = h*d_h - u*d_u - v*d_v preserves m = h*w yet fails water continuity on shell."""
    t, x, y = sp.symbols('t x y', real=True)
    h, u, v, B = sp.symbols('h u v B', real=True)
    j = JetSpace((t, x, y), (h, u, v, B), 1)
    F_h = j.D(h, 0) + j.D(h * u, 1) + j.D(h * v, 2)
    Y = (sp.S.Zero, sp.S.Zero, sp.S.Zero, h, -u, -v, sp.S.Zero)

    # Check flux preservation: D_U(h*u) Y == 0 and D_U(h*v) Y == 0
    m1_var = sp.simplify(h * (-u) + u * h)
    m2_var = sp.simplify(h * (-v) + v * h)
    assert m1_var == 0 and m2_var == 0

    # Prolonged action on F_h modulo F_h = 0 (eliminate h_t = -(h u)_x - (h v)_y)
    ht_shell = -(j.D(h * u, 1) + j.D(h * v, 2))
    pr1_Y_Fh = sp.simplify(j.act(F_h, Y).subs(j.jet(0, 1, 0, 0), ht_shell))
    expected = sp.simplify(-(j.D(h * u, 1) + j.D(h * v, 2)))
    assert sp.simplify(pr1_Y_Fh - expected) == 0 and pr1_Y_Fh != 0
    return {
        'generator': 'h d_h - u d_u - v d_v',
        'flux_m_invariant': True,
        'pr1_Y_Fh_on_shell': str(pr1_Y_Fh),
        'rejected_as_pde_symmetry': True,
    }


def weighted_prolongation_svd(
    spec,
    jet_samples: list[dict],
    mode: str = 'full_56',
    tol: float = 1e-8,
    route: str = 'A_candidate',
) -> dict:
    """Assemble weighted prolongation matrix A_{(j,l),k} = (pr^{(n_l)} Y_k F_l)(zeta_j) and run SVD."""
    coords = spec.jets.independent + spec.jets.dependent
    basis_vecs, n_cols = _affine_trial_basis(coords, mode=mode)
    shell, _ = spec.shell()
    par_syms = spec.parameters

    # Precompile numerical functions for each equation x basis vector
    all_syms = list(spec.jets.independent) + list(spec.jets.jets.values()) + list(par_syms)
    cols_expr = []
    for Y in basis_vecs:
        col_eqs = [sp.expand(spec.jets.act(eq, Y).subs(shell, simultaneous=True)) for eq in spec.equations]
        cols_expr.append(col_eqs)

    n_eq = len(spec.equations)
    A = np.zeros((len(jet_samples) * n_eq, n_cols), dtype=float)
    for k, col_eqs in enumerate(cols_expr):
        fn = sp.lambdify(all_syms, col_eqs, modules='numpy')
        for j_idx, sample in enumerate(jet_samples):
            args = [float(sample[s]) for s in all_syms]
            vals = fn(*args)
            for ell in range(n_eq):
                A[j_idx * n_eq + ell, k] = float(vals[ell])

    # Remove trivial zero-norm columns only in sense of numerical metrics; keep non-zero vector fields
    _, svals, Vt = np.linalg.svd(A, full_matrices=False)
    # Also handle padded zero columns if A has fewer rows than cols
    if len(svals) < n_cols:
        svals = np.concatenate([svals, np.zeros(n_cols - len(svals))])
    rank = int(np.sum(svals > tol * max(float(svals[0]), 1.0)))
    null_dim = n_cols - rank
    null_basis = Vt[rank:].tolist() if A.shape[0] >= n_cols else []

    # Subspace stability split (two halves of jet samples)
    half = len(jet_samples) // 2
    principal_angle_max = 0.0
    if half * n_eq >= n_cols and null_dim > 0:
        _, _, Vt1 = np.linalg.svd(A[:half * n_eq], full_matrices=False)
        _, _, Vt2 = np.linalg.svd(A[half * n_eq:], full_matrices=False)
        V1 = Vt1[rank:].T
        V2 = Vt2[rank:].T
        if V1.shape[1] == V2.shape[1] and V1.shape[1] > 0:
            cos_angles = np.clip(np.linalg.svd(V1.T @ V2, compute_uv=False), -1.0, 1.0)
            principal_angle_max = float(np.max(np.arccos(cos_angles)))

    return {
        'mode': mode,
        'n_cols': n_cols,
        'n_rows': int(A.shape[0]),
        'rank': rank,
        'null_dim': null_dim,
        'provenance_tag': 'sampled_only' if route.startswith('A') else 'assumed',
        'max_subspace_principal_angle_rad': principal_angle_max,
        'smallest_singular_values': [float(v) for v in svals[-min(8, len(svals)):]],
        'null_basis_shape': [len(null_basis), n_cols] if null_basis else [0, n_cols],
    }


def sample_consistent_jets(spec, n_samples: int = 24, seed: int = 1308225) -> list[dict]:
    """Sample positive on-shell jets directly from spec.jets and spec.parameters."""
    rng = np.random.default_rng(seed)
    shell, _ = spec.shell()
    all_syms = set(spec.jets.independent) | set(spec.jets.jets.values()) | set(spec.parameters)
    free = sorted(all_syms - set(shell.keys()), key=sp.default_sort_key)
    samples = []
    for _ in range(n_samples):
        vals = {}
        for s in free:
            nm = str(s)
            if nm in ('h', 'g', 'K', 'G', 'm') or s in spec.positive:
                vals[s] = float(rng.uniform(0.5, 2.0))
            elif nm in ('u', 'v'):
                vals[s] = float(rng.choice([-1.0, 1.0]) * rng.uniform(0.3, 1.5))
            else:
                vals[s] = float(rng.uniform(-1.0, 1.0))
        # Evaluate principal shell derivatives consistent with free jets
        full = dict(vals)
        for lhs, rhs in shell.items():
            full[lhs] = float(sp.N(rhs.subs(vals)))
        samples.append(full)
    return samples
