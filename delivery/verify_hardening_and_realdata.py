"""Deterministic verification for thesis hardening, physical scales, 4-component
Cartesian PDE residuals, Banach Eq. (4.6) check, and real-flume empirical stress
test (Johannot et al., 2026, doi:10.57745/QM4ZOO).

Does NOT modify delivery/planar/ solvers or retrain neural surrogates.
"""

import hashlib
import json
import math
import os
import sys
import urllib.request
import numpy as np
from scipy.integrate import cumulative_trapezoid, solve_ivp

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from planar import bench as B
from planar.classical import collocate, eval_cheb_side
from planar.model import reference, reference_w, taylor, taylor_eval

DATA_DIR = os.path.join(HERE, 'data', 'qm4zoo')
OUT_REAL = os.path.join(HERE, 'logs', 'real_flume')
OUT_PLANAR = os.path.join(HERE, 'logs', 'planar_ml')
OUT_FIGS = os.path.join(HERE, '..', 'draft', 'figures', 'planar')

QM4ZOO_FILES = {
    'Metadata_Msout_TransportedGSD.txt': 724104,
    'Metadata_LSPIV.txt': 724105,
}


def sci_tex(x, digits=2):
    x = float(x)
    if x == 0.0:
        return '0'
    exp = int(math.floor(math.log10(abs(x))))
    mant = x / (10.0**exp)
    if round(abs(mant), digits) >= 10.0:
        mant /= 10.0
        exp += 1
    if -2 <= exp <= 1:
        return f'{x:.{max(0, digits - exp)}f}'
    return f'{mant:.{digits}f}\\times 10^{{{exp}}}'


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def ensure_qm4zoo():
    os.makedirs(DATA_DIR, exist_ok=True)
    hashes = {}
    for fname, fid in QM4ZOO_FILES.items():
        fpath = os.path.join(DATA_DIR, fname)
        if not os.path.exists(fpath):
            url = f'https://entrepot.recherche.data.gouv.fr/api/access/datafile/{fid}'
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
            with open(fpath, 'wb') as fh:
                fh.write(data)
        hashes[fname] = sha256_file(fpath)
    return hashes


def run_real_flume_test():
    os.makedirs(OUT_REAL, exist_ok=True)
    os.makedirs(OUT_FIGS, exist_ok=True)
    hashes = ensure_qm4zoo()

    ms_path = os.path.join(DATA_DIR, 'Metadata_Msout_TransportedGSD.txt')
    lspiv_path = os.path.join(DATA_DIR, 'Metadata_LSPIV.txt')
    ms_txt = open(ms_path, encoding='utf-8', errors='replace').read()
    lspiv_txt = open(lspiv_path, encoding='utf-8', errors='replace').read()

    ms_by_run, uc_by_run, ft_by_run = {}, {}, {}
    cur_uc = cur_ft = cur_run = None
    for line in ms_txt.splitlines()[2:]:
        cols = line.split('\t')
        if len(cols) < 6:
            continue
        if cols[0].strip():
            cur_uc = cols[0].strip()
        if cols[2].strip():
            cur_ft = cols[2].strip()
        if cols[3].strip():
            cur_run = cols[3].strip()
        if cur_run and cols[5].strip():
            try:
                val = float(cols[5].strip())
                ms_by_run.setdefault(cur_run, []).append(val)
                uc_by_run[cur_run] = cur_uc
                ft_by_run[cur_run] = cur_ft
            except ValueError:
                pass

    q_by_run = {}
    cur_run = None
    for line in lspiv_txt.splitlines()[1:]:
        cols = line.split('\t')
        if len(cols) < 7:
            continue
        if cols[3].strip():
            cur_run = cols[3].strip()
        if cur_run and cols[6].strip():
            try:
                q_by_run.setdefault(cur_run, []).append(float(cols[6].strip()))
            except ValueError:
                pass

    runs = []
    for rid in sorted(set(ms_by_run) & set(q_by_run)):
        runs.append(
            {
                'run_id': rid,
                'uc': f'UC{uc_by_run[rid]}',
                'flood_type': ft_by_run[rid],
                'Q_L_s': float(np.mean(q_by_run[rid])),
                'Ms_out_kg': float(np.sum(ms_by_run[rid])),
                'n_segments': len(ms_by_run[rid]),
            }
        )

    def fit_group(sub):
        Q = np.array([r['Q_L_s'] for r in sub])
        M = np.array([r['Ms_out_kg'] for r in sub])
        beta, log_a = np.polyfit(np.log(Q), np.log(M), 1)
        a = float(np.exp(log_a))
        pred = a * (Q**beta)
        ss_res = float(np.sum((np.log(M) - (log_a + beta * np.log(Q))) ** 2))
        ss_tot = float(np.sum((np.log(M) - np.mean(np.log(M))) ** 2))
        r2_log = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
        rel_err = np.abs(pred - M) / M
        return {
            'n_runs': len(sub),
            'Q_min_L_s': float(Q.min()),
            'Q_max_L_s': float(Q.max()),
            'Ms_min_kg': float(M.min()),
            'Ms_max_kg': float(M.max()),
            'a': a,
            'beta': float(beta),
            'R2_log': float(r2_log),
            'med_rel_err': float(np.median(rel_err)),
            'max_rel_err': float(np.max(rel_err)),
        }

    groups = {
        'ALL': fit_group(runs),
        'UC1': fit_group([r for r in runs if r['uc'] == 'UC1']),
        'UC2': fit_group([r for r in runs if r['uc'] == 'UC2']),
        'UC3': fit_group([r for r in runs if r['uc'] == 'UC3']),
    }

    dat_path = os.path.join(OUT_FIGS, 'real_flume_qm4zoo.dat')
    with open(dat_path, 'w') as fh:
        fh.write('run_id uc Q_Ls Ms_out_kg fit_all_kg\n')
        for r in runs:
            fit_all = groups['ALL']['a'] * (r['Q_L_s'] ** groups['ALL']['beta'])
            fh.write(
                f"{int(r['run_id'])} {r['uc'][-1]} {r['Q_L_s']:.4f} {r['Ms_out_kg']:.4f} {fit_all:.4f}\n"
            )

    payload = {
        'dataset_doi': '10.57745/QM4ZOO',
        'citation': 'Johannot et al. (2026), alpine gravel-bed flume dataset',
        'grain_classes_mm': ['<0.355', '0.355', '0.71', '1', '1.4', '2', '2.8', '5.6'],
        'files_sha256': hashes,
        'groups': groups,
        'runs': runs,
    }
    with open(os.path.join(OUT_REAL, 'qm4zoo_audit.json'), 'w') as fh:
        json.dump(payload, fh, indent=2)
    return payload


def eval_cartesian_residuals(M, cheb_coeffs, smax, side, r_pts, theta):
    """Evaluate 4-component (2+1)D Cartesian PDE residuals via 4th-order central
    finite differences in (x, y) directly on reconstructed h, u, v, B.
    """
    h_fd = 1e-5
    dx_list = [-2 * h_fd, -h_fd, 0.0, h_fd, 2 * h_fd]

    def H_and_Z_at_r(r_arr):
        rho = r_arr - 1.0
        ell = M.slopes()[1][1][0]
        w, _ = eval_cheb_side(cheb_coeffs, smax, side, rho)
        return 1.0 + rho * (ell + w)

    def fields_xy(x, y):
        r = np.hypot(x, y)
        H = H_and_Z_at_r(r)
        V, W, S, PZ = M.parts(r, H)
        ct, st = x / r, y / r
        u = V * ct - W * st
        v = V * st + W * ct
        Bx = PZ * ct
        By = PZ * st
        speed_m1 = S ** (0.5 * (M.m - 1.0))
        Qx = speed_m1 * (M.kappa * u - Bx)
        Qy = speed_m1 * (M.kappa * v - By)
        return H, u, v, Bx, By, Qx, Qy

    def d4(arr):
        return (arr[0] - 8.0 * arr[1] + 8.0 * arr[3] - arr[4]) / (12.0 * h_fd)

    x0 = r_pts * math.cos(theta)
    y0 = r_pts * math.sin(theta)
    H0, u0, v0, Bx0, By0, _, _ = fields_xy(x0, y0)

    xs = [fields_xy(x0 + dx, y0) for dx in dx_list]
    ys = [fields_xy(x0, y0 + dy) for dy in dx_list]

    Hx, Hy = d4([s[0] for s in xs]), d4([s[0] for s in ys])
    ux, uy = d4([s[1] for s in xs]), d4([s[1] for s in ys])
    vx, vy = d4([s[2] for s in xs]), d4([s[2] for s in ys])
    Qxx, Qyy = d4([s[5] for s in xs]), d4([s[6] for s in ys])

    # Continuity: (hu)_x + (hv)_y = 0 (g=1, G=1 in canonical Anchor)
    res_cont = Hx * u0 + H0 * ux + Hy * v0 + H0 * vy
    # x-momentum: u u_x + v u_y + g(h_x + B_x) - f v = 0
    res_xmom = u0 * ux + v0 * uy + (Hx + Bx0) - M.f * v0
    # y-momentum: u v_x + v v_y + g(h_y + B_y) + f u = 0
    res_ymom = u0 * vx + v0 * vy + (Hy + By0) + M.f * u0
    # Exner: B_t + Qx_x + Qy_y = 0 with B_t = c = gamma * G = M.gamma
    res_exner = M.gamma + Qxx + Qyy
    return res_cont, res_xmom, res_ymom, res_exner


def eval_laurent_aposteriori():
    """Evaluate Eq. (4.6) directly on Theorem 4.2's real contraction T_L for v^[2]."""
    # Exact Taylor coeff from Eq (4.4): F'(s) = w0/s^2 (1 + c1*xi + c2*xi^2 + ...)
    # F(s) = F0 - w0/s - g*s^3/(24*w0^2) - g^2*s^7/(512*w0^5) => c1/3 = -1/24 -> c1 = -1/8, c2/7 = -1/512 -> c2 = -7/512
    # Wait: let's compute exact power series of Y(xi) and v(xi) = Y'(xi) from ODE by recurrence!
    # 24 xi Y^3 Y'' + 24 xi Y^2 (Y')^2 - 2 xi Y' + 8 Y^3 Y' + Y = 0
    N = 18
    c = np.zeros(N + 1)
    c[0] = 1.0
    # Compute iteratively via fixed-point iteration in polynomial coefficients up to degree N!
    for _ in range(N + 2):
        # Y(xi) = 1 + int_0^xi v, v = c[1]*1 + 2*c[2]*xi + ...
        v = np.array([k * c[k] for k in range(1, N + 1)])  # deg N-1
        Y_deg = np.zeros(N + 1)
        Y_deg[0] = 1.0
        for k in range(1, N):
            Y_deg[k] = c[k]

        # Build T_L(v) series up to deg N-1
        def poly_inv(p, order):
            q = np.zeros(order + 1)
            q[0] = 1.0 / p[0]
            for k in range(1, order + 1):
                q[k] = -sum(p[i] * q[k - i] for i in range(1, min(k, len(p) - 1) + 1)) / p[0]
            return q

        def poly_mul(a, b, order):
            res = np.zeros(order + 1)
            for i in range(min(len(a), order + 1)):
                for j in range(min(len(b), order + 1 - i)):
                    res[i + j] += a[i] * b[j]
            return res

        invY = poly_inv(c[:N], N - 1)
        invY2 = poly_mul(invY, invY, N - 1)
        invY3 = poly_mul(invY2, invY, N - 1)
        v2 = poly_mul(v, v, N - 1)
        term1 = -(1.0 / 24.0) * invY2
        inner = -poly_mul(v2, invY, N - 1) + (1.0 / 12.0) * poly_mul(v, invY3, N - 1)
        term2 = np.zeros(N)
        term2[1:] = inner[:-1]
        integrand = term1 + term2
        # int_0^1 q^{-2/3} q^k dq = 1 / (k + 1/3) = 3 / (3k + 1)
        v_new = np.array([integrand[k] * 3.0 / (3 * k + 1) for k in range(N)])
        for k in range(1, N + 1):
            c[k] = v_new[k - 1] / k

    # Compare v^[2] (degree 1 in v = degree 2 in Y) on xi in [0, 0.25]
    v_exact = np.array([k * c[k] for k in range(1, N + 1)])
    v2_approx = v_exact[:2]  # v^[2](xi) = c_1 + 2 c_2 xi
    xi_grid = np.linspace(0.0, 0.25, 401)
    v_star_vals = np.polyval(v_exact[::-1], xi_grid)
    v2_vals = np.polyval(v2_approx[::-1], xi_grid)

    # Evaluate T_L[v^[2]](xi) numerically on xi_grid
    q_nodes, q_weights = np.polynomial.legendre.leggauss(32)
    # Substitute u = q^(1/3) so dq q^{-2/3} = 3 du on u in [0, 1]!
    u_pts = 0.5 * (q_nodes + 1.0)
    u_w = 0.5 * q_weights * 3.0
    q_pts = u_pts**3

    def eval_v2(z):
        return v2_approx[0] + v2_approx[1] * z

    def eval_Y2(z):
        return 1.0 + v2_approx[0] * z + 0.5 * v2_approx[1] * (z**2)

    TL_v2 = np.zeros_like(xi_grid)
    for i, xi in enumerate(xi_grid):
        z = q_pts * xi
        vv = eval_v2(z)
        YY = eval_Y2(z)
        ig = -1.0 / (24.0 * YY**2) + z * (-(vv**2) / YY + vv / (12.0 * YY**3))
        TL_v2[i] = float(np.sum(u_w * ig))

    defect_sup = float(np.max(np.abs(v2_vals - TL_v2)))
    actual_err_sup = float(np.max(np.abs(v2_vals - v_star_vals)))
    Lambda = 33547.0 / 236250.0
    lower_bound = defect_sup / (1.0 + Lambda)
    upper_bound = defect_sup / (1.0 - Lambda)
    return {
        'c1_exact': float(c[1]),
        'c2_exact': float(c[2]),
        'Lambda': Lambda,
        'defect_sup_v2': defect_sup,
        'actual_err_sup_v2': actual_err_sup,
        'banach_lower_eq46': lower_bound,
        'banach_upper_eq46': upper_bound,
        'eq46_bracket_holds': bool(lower_bound <= actual_err_sup <= upper_bound),
    }


def run_hardening_audit():
    os.makedirs(OUT_PLANAR, exist_ok=True)
    os.makedirs(OUT_FIGS, exist_ok=True)

    test_raw = B.sample(B.BOX, B.N_TEST, B.SEED_TEST)
    train_raw = B.sample(B.BOX, B.N_TRAIN, B.SEED_TRAIN)
    s_in = np.linspace(1e-3, 0.15, 120)
    s_out = np.linspace(1e-3, 1.00, 240)
    rho_eval = np.concatenate([-s_in[::-1], s_out])
    r_eval = 1.0 + rho_eval

    dop_vs_tight, dop_vs_radau, cheb_N_vs_2N = [], [], []
    for raw in test_raw:
        M, gam, gs, det, br = B.tuple_model(raw, 0.0)
        ell, _, a = br[1]
        r_in = reference(M, ell, a, -1, 0.15)
        r_out = reference(M, ell, a, +1, 1.00)
        H_dop = np.concatenate(
            [
                1.0 + (-s_in[::-1]) * (ell + reference_w(r_in, s_in[::-1])),
                1.0 + s_out * (ell + reference_w(r_out, s_out)),
            ]
        )
        rt_in = reference(M, ell, a, -1, 0.15, rtol=1e-13, atol=1e-14)
        rt_out = reference(M, ell, a, +1, 1.00, rtol=1e-13, atol=1e-14)
        H_tight = np.concatenate(
            [
                1.0 + (-s_in[::-1]) * (ell + reference_w(rt_in, s_in[::-1])),
                1.0 + s_out * (ell + reference_w(rt_out, s_out)),
            ]
        )
        w_c = taylor(M, ell, a, K=16)

        def radau_side(side, smax):
            s0 = 1e-3
            w0 = float(taylor_eval(w_c, side * s0))
            return solve_ivp(
                lambda s, y: [M.frak_undivided(side * s, y[0], ell) / s],
                (s0, smax),
                [w0],
                method='Radau',
                rtol=1e-12,
                atol=1e-13,
                dense_output=True,
            )

        rad_in, rad_out = radau_side(-1, 0.15), radau_side(+1, 1.00)
        H_rad = np.concatenate(
            [
                1.0 + (-s_in[::-1]) * (ell + rad_in.sol(s_in[::-1])[0]),
                1.0 + s_out * (ell + rad_out.sol(s_out)[0]),
            ]
        )
        dop_vs_tight.append(float(np.max(np.abs(H_dop - H_tight))))
        dop_vs_radau.append(float(np.max(np.abs(H_dop - H_rad))))

        c1_in, c1_out = collocate(M, ell, -1, 0.15, 16), collocate(M, ell, +1, 1.00, 28)
        c2_in, c2_out = collocate(M, ell, -1, 0.15, 32), collocate(M, ell, +1, 1.00, 56)
        H1 = 1.0 + rho_eval * (
            ell
            + np.concatenate(
                [
                    eval_cheb_side(c1_in['coeffs'], 0.15, -1, -s_in[::-1])[0],
                    eval_cheb_side(c1_out['coeffs'], 1.00, +1, s_out)[0],
                ]
            )
        )
        H2 = 1.0 + rho_eval * (
            ell
            + np.concatenate(
                [
                    eval_cheb_side(c2_in['coeffs'], 0.15, -1, -s_in[::-1])[0],
                    eval_cheb_side(c2_out['coeffs'], 1.00, +1, s_out)[0],
                ]
            )
        )
        cheb_N_vs_2N.append(float(np.max(np.abs(H1 - H2))))

    # Physical scales: L0 = 100 m, H0 = 0.5 m, g_d = 9.81 m/s^2 -> U0 = sqrt(g_d*H0) = 2.2147 m/s (g=1)
    L0, H0, g_d = 100.0, 0.5, 9.81
    U0 = math.sqrt(g_d * H0)
    T0 = L0 / U0
    aspect = H0 / L0

    showcase = {}
    for idx in (0, 1):
        raw = test_raw[idx]
        M, gam, gs, det, br = B.tuple_model(raw, 0.0)
        ell, _, _ = br[1]
        c_in = collocate(M, ell, -1, 0.15, 16)
        c_out = collocate(M, ell, +1, 1.00, 28)
        w_in, dw_in = eval_cheb_side(c_in['coeffs'], 0.15, -1, -s_in[::-1])
        w_out, dw_out = eval_cheb_side(c_out['coeffs'], 1.00, +1, s_out)
        w_all = np.concatenate([w_in, w_out])
        H = 1.0 + rho_eval * (ell + w_all)
        V, W, S, PZ = M.parts(r_eval, H)
        Fr = np.abs(V) / np.sqrt(H)
        chi = np.abs(PZ) / (M.kappa * np.sqrt(S))
        Z_raw = cumulative_trapezoid(PZ, r_eval, initial=0.0)
        Z = Z_raw - float(np.interp(1.0, r_eval, Z_raw))
        rHV = r_eval * H * V
        qr = (S ** ((M.m - 1.0) / 2.0)) * (M.kappa * V - PZ)
        exner_inv = r_eval * qr + 0.5 * M.gamma * (r_eval**2)

        # Full 4-component Cartesian residuals on inner and outer sides at theta=pi/4 (interior to [0.85,0.99] & [1.01,2.0])
        r_in_chk = np.linspace(0.86, 0.99, 25)
        r_out_chk = np.linspace(1.01, 1.98, 45)
        rc_i, rx_i, ry_i, re_i = eval_cartesian_residuals(
            M, c_in['coeffs'], 0.15, -1, r_in_chk, math.pi / 4.0
        )
        rc_o, rx_o, ry_o, re_o = eval_cartesian_residuals(
            M, c_out['coeffs'], 1.00, +1, r_out_chk, math.pi / 4.0
        )
        rc = np.concatenate([np.abs(rc_i), np.abs(rc_o)])
        rx = np.concatenate([np.abs(rx_i), np.abs(rx_o)])
        ry = np.concatenate([np.abs(ry_i), np.abs(ry_o)])
        re = np.concatenate([np.abs(re_i), np.abs(re_o)])

        showcase[f'tuple_{idx}'] = {
            'm': float(M.m),
            'k': float(M.kappa),
            'delta': float(raw['delta']),
            'gamma': float(M.gamma),
            'C3_over_G': float(M.C3g),
            'H_min': float(H.min()),
            'H_max': float(H.max()),
            'eps_sh': float(aspect * H.max()),
            's_bed_max': float(aspect * np.max(np.abs(PZ))),
            'Fr_min': float(Fr.min()),
            'Fr_max': float(Fr.max()),
            'chi_min': float(chi.min()),
            'chi_max': float(chi.max()),
            'inv_rHV_err_max': float(np.max(np.abs(rHV - 1.0))),
            'inv_exner_rel_max': float(np.max(np.abs(exner_inv - M.C3g) / max(1.0, abs(M.C3g)))),
            'cart_cont_max': float(np.max(rc)),
            'cart_xmom_max': float(np.max(rx)),
            'cart_ymom_max': float(np.max(ry)),
            'cart_exner_max': float(np.max(re)),
        }

        if idx == 0:
            # Export ch3_recon_conservation.dat on subsample ~90 points for clean PGFPlots
            r_plot_i = np.linspace(0.85, 0.996, 28)
            r_plot_o = np.linspace(1.004, 2.00, 60)
            rcp_i, rxp_i, ryp_i, rep_i = eval_cartesian_residuals(
                M, c_in['coeffs'], 0.15, -1, r_plot_i, math.pi / 4.0
            )
            rcp_o, rxp_o, ryp_o, rep_o = eval_cartesian_residuals(
                M, c_out['coeffs'], 1.00, +1, r_plot_o, math.pi / 4.0
            )
            r_p = np.concatenate([r_plot_i, r_plot_o])
            rc_p = np.maximum(1e-16, np.concatenate([np.abs(rcp_i), np.abs(rcp_o)]))
            rx_p = np.maximum(1e-16, np.concatenate([np.abs(rxp_i), np.abs(rxp_o)]))
            ry_p = np.maximum(1e-16, np.concatenate([np.abs(ryp_i), np.abs(ryp_o)]))
            re_p = np.maximum(1e-16, np.concatenate([np.abs(rep_i), np.abs(rep_o)]))
            H_p = np.interp(r_p, r_eval, H)
            Z_p = np.interp(r_p, r_eval, Z)
            HZ_p = H_p + Z_p
            V_p, W_p, S_p, PZ_p = M.parts(r_p, H_p)
            qr_p = (S_p ** ((M.m - 1.0) / 2.0)) * (M.kappa * V_p - PZ_p)
            Qs_2pi = 2.0 * math.pi * r_p * qr_p
            inv1_err = np.maximum(1e-16, np.abs(r_p * H_p * V_p - 1.0))
            inv3_err = np.maximum(
                1e-16, np.abs(r_p * qr_p + 0.5 * M.gamma * (r_p**2) - M.C3g) / max(1.0, abs(M.C3g))
            )
            with open(os.path.join(OUT_FIGS, 'ch3_recon_conservation.dat'), 'w') as fh:
                fh.write(
                    'r H Z HZ V W qr Qs2pi inv1_err inv3_err res_cont res_xmom res_ymom res_exner\n'
                )
                for j in range(len(r_p)):
                    fh.write(
                        f'{r_p[j]:.6f} {H_p[j]:.6f} {Z_p[j]:.6f} {HZ_p[j]:.6f} '
                        f'{V_p[j]:.6f} {W_p[j]:.6f} {qr_p[j]:.6f} {Qs_2pi[j]:.6f} '
                        f'{inv1_err[j]:.4e} {inv3_err[j]:.4e} '
                        f'{rc_p[j]:.4e} {rx_p[j]:.4e} {ry_p[j]:.4e} {re_p[j]:.4e}\n'
                    )

    laurent_check = eval_laurent_aposteriori()
    real_audit = run_real_flume_test()

    # Summarize 56-tuple inward sonic probe table
    all_stops = []
    for split, raw_list in (('train', train_raw), ('test', test_raw)):
        for i, raw in enumerate(raw_list):
            M, _, _, _, br = B.tuple_model(raw, 0.0)
            ell, _, a = br[1]
            probe = reference(M, ell, a, -1, B.INWARD_SONIC_PROBE_SMAX)
            if probe['reason'] != 'boundary_reached':
                all_stops.append(
                    {
                        'split': split,
                        'index': i,
                        'm': float(raw['m']),
                        'kappa': float(raw['kappa']),
                        'delta': float(raw['delta']),
                        'r_stop': float(1.0 - probe['extent']),
                        'reason': probe['reason'],
                    }
                )

    audit = {
        'physical_scales_example': {'L0_m': L0, 'H0_m': H0, 'U0_m_s': U0, 'T0_s': T0},
        'reference_consistency': {
            'dop_vs_tight_med': float(np.median(dop_vs_tight)),
            'dop_vs_tight_max': float(np.max(dop_vs_tight)),
            'dop_vs_radau_med': float(np.median(dop_vs_radau)),
            'dop_vs_radau_max': float(np.max(dop_vs_radau)),
        },
        'cheb_refinement_N_vs_2N': {
            'med_H_diff': float(np.median(cheb_N_vs_2N)),
            'max_H_diff': float(np.max(cheb_N_vs_2N)),
        },
        'showcase_tuples': showcase,
        'laurent_eq46_control': laurent_check,
        'inward_sonic_stops_count': len(all_stops),
        'inward_sonic_stops': all_stops,
    }
    with open(os.path.join(OUT_PLANAR, 'hardening_audit.json'), 'w') as fh:
        json.dump(audit, fh, indent=2)

    t0_s = showcase['tuple_0']
    t1_s = showcase['tuple_1']
    g_all = real_audit['groups']['ALL']
    g_uc1 = real_audit['groups']['UC1']
    g_uc2 = real_audit['groups']['UC2']
    g_uc3 = real_audit['groups']['UC3']

    macros = [
        '% Auto-generated by delivery/verify_hardening_and_realdata.py; do not hand-edit.',
        f"\\providecommand{{\\NumDopTightMed}}{{{sci_tex(audit['reference_consistency']['dop_vs_tight_med'])}}}",
        f"\\providecommand{{\\NumDopTightMax}}{{{sci_tex(audit['reference_consistency']['dop_vs_tight_max'])}}}",
        f"\\providecommand{{\\NumDopRadauMed}}{{{sci_tex(audit['reference_consistency']['dop_vs_radau_med'])}}}",
        f"\\providecommand{{\\NumDopRadauMax}}{{{sci_tex(audit['reference_consistency']['dop_vs_radau_max'])}}}",
        f"\\providecommand{{\\NumChebRefineMed}}{{{sci_tex(audit['cheb_refinement_N_vs_2N']['med_H_diff'])}}}",
        f"\\providecommand{{\\NumChebRefineMax}}{{{sci_tex(audit['cheb_refinement_N_vs_2N']['max_H_diff'])}}}",
        f"\\providecommand{{\\NumTZEpsSh}}{{{t0_s['eps_sh']:.4f}}}",
        f"\\providecommand{{\\NumTZSBed}}{{{t0_s['s_bed_max']:.4f}}}",
        f"\\providecommand{{\\NumTZFrRange}}{{{t0_s['Fr_min']:.2f}\\text{{--}}{t0_s['Fr_max']:.2f}}}",
        f"\\providecommand{{\\NumTZChiRange}}{{{t0_s['chi_min']:.3f}\\text{{--}}{t0_s['chi_max']:.2f}}}",
        f"\\providecommand{{\\NumTOEpsSh}}{{{t1_s['eps_sh']:.4f}}}",
        f"\\providecommand{{\\NumTOSBed}}{{{t1_s['s_bed_max']:.4f}}}",
        f"\\providecommand{{\\NumTOFrRange}}{{{t1_s['Fr_min']:.2f}\\text{{--}}{t1_s['Fr_max']:.2f}}}",
        f"\\providecommand{{\\NumTOChiRange}}{{{t1_s['chi_min']:.3f}\\text{{--}}{t1_s['chi_max']:.2f}}}",
        f"\\providecommand{{\\NumTZCartCont}}{{{sci_tex(t0_s['cart_cont_max'])}}}",
        f"\\providecommand{{\\NumTZCartMom}}{{{sci_tex(max(t0_s['cart_xmom_max'], t0_s['cart_ymom_max']))}}}",
        f"\\providecommand{{\\NumTZCartExner}}{{{sci_tex(t0_s['cart_exner_max'])}}}",
        f"\\providecommand{{\\NumLaurDef}}{{{sci_tex(laurent_check['defect_sup_v2'])}}}",
        f"\\providecommand{{\\NumLaurAct}}{{{sci_tex(laurent_check['actual_err_sup_v2'])}}}",
        f"\\providecommand{{\\NumLaurLow}}{{{sci_tex(laurent_check['banach_lower_eq46'])}}}",
        f"\\providecommand{{\\NumLaurUp}}{{{sci_tex(laurent_check['banach_upper_eq46'])}}}",
        f"\\providecommand{{\\NumQMAllN}}{{{g_all['n_runs']}}}",
        f"\\providecommand{{\\NumQMAllBeta}}{{{g_all['beta']:.2f}}}",
        f"\\providecommand{{\\NumQMAllRsq}}{{{g_all['R2_log']:.2f}}}",
        f"\\providecommand{{\\NumQMAllMRE}}{{{g_all['med_rel_err']*100:.0f}\\%}}",
        f"\\providecommand{{\\NumQMAllMaxRE}}{{{g_all['max_rel_err']*100:.0f}\\%}}",
        f"\\providecommand{{\\NumQMUCOneBeta}}{{{g_uc1['beta']:.2f}}}",
        f"\\providecommand{{\\NumQMUCOneRsq}}{{{g_uc1['R2_log']:.2f}}}",
        f"\\providecommand{{\\NumQMUCOneMRE}}{{{g_uc1['med_rel_err']*100:.0f}\\%}}",
        f"\\providecommand{{\\NumQMUCTwoBeta}}{{{g_uc2['beta']:.2f}}}",
        f"\\providecommand{{\\NumQMUCTwoRsq}}{{{g_uc2['R2_log']:.2f}}}",
        f"\\providecommand{{\\NumQMUCTwoMRE}}{{{g_uc2['med_rel_err']*100:.0f}\\%}}",
        f"\\providecommand{{\\NumQMUCThreeBeta}}{{{g_uc3['beta']:.2f}}}",
        f"\\providecommand{{\\NumQMUCThreeRsq}}{{{g_uc3['R2_log']:.2f}}}",
        f"\\providecommand{{\\NumQMUCThreeMRE}}{{{g_uc3['med_rel_err']*100:.0f}\\%}}",
    ]
    with open(os.path.join(OUT_FIGS, 'numbers_hardening.tex'), 'w') as fh:
        fh.write('\n'.join(macros) + '\n')

    print('Hardening audit complete.')
    print('Ref consistency (DOP tight, Radau):', audit['reference_consistency'])
    print('Cheb N vs 2N:', audit['cheb_refinement_N_vs_2N'])
    print(
        'Tuple 0 Cart residuals:',
        t0_s['cart_cont_max'],
        t0_s['cart_xmom_max'],
        t0_s['cart_ymom_max'],
        t0_s['cart_exner_max'],
    )
    print('Laurent Eq 4.6:', laurent_check)
    print('QM4ZOO ALL:', g_all)


if __name__ == '__main__':
    run_hardening_audit()
