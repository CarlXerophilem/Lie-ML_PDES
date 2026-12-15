"""Acceptance and falsification test suite for unknown-SVE batches P0.1-P2.2."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

DELIVERY_DIR = Path(__file__).resolve().parent.parent
if str(DELIVERY_DIR) not in sys.path:
    sys.path.insert(0, str(DELIVERY_DIR))

import numpy as np

from evolution.blind_protocol import (
    BlindObservationBundle,
    ProtocolViolationError,
    assert_continuous_time_allowed,
    assert_fold_isolation,
    assert_qm4zoo_key_integrity,
)
from evolution.closed_loop_helpers import (
    check_1d_shared_flux_classes,
    check_bed_diffusion_coercivity,
    check_shared_planar_kernel,
    run_four_group_transverse_audit,
    verify_scale_periodic_energy_structure,
)
from evolution.point_discovery import verify_observation_kernel_rejection
from evolution.structural_blind import run_p14_synthetic_slope_screen
from lie_reduce.lagrangian_gate import simplicity_gate
from lie_reduce.unknown_flux import run_p11_verification


class UnknownSVEAcceptanceTests(unittest.TestCase):
    def test_gate0_lagrangian_collapse_and_2d_obstruction(self):
        res_1d = simplicity_gate("1+1", with_slope_dependence=True)
        self.assertEqual(res_1d["status"], "collapsed_to_compatible_scalar")
        self.assertEqual(res_1d["affine_search_dim_before"], 30)
        self.assertEqual(res_1d["affine_search_dim_after"], 12)
        res_2d = simplicity_gate("2+1")
        self.assertEqual(res_2d["action"], "route_to_eulerian_moving_frames")
        self.assertTrue(res_2d["infinite_gauge_on_uniform_parcel_map"])

    def test_p01_blind_protocol_fail_closed(self):
        bundle = BlindObservationBundle(
            dataset_id="kinect_event_test",
            coordinates=np.zeros((5, 2)),
            times=np.linspace(0, 1, 5),
            observations={"h": np.ones(5)},
            noise_cov_inv_sqrt={"h": np.ones(5)},
            fold_id="fold_0",
            allowed_physics={"shallow_water": True},
            event_indexed_only=True,
        )
        with self.assertRaises(ProtocolViolationError):
            _ = bundle.hidden_truth
        with self.assertRaises(ProtocolViolationError):
            assert_fold_isolation(["fold_0", "fold_1"], "fold_1", {"fold_0"})
        with self.assertRaises(ProtocolViolationError):
            assert_continuous_time_allowed(bundle)
        with self.assertRaises(ProtocolViolationError):
            assert_qm4zoo_key_integrity("UC3_C7_LF_33", "UC3_C7_SF_34", "0")

    def test_p02_four_group_transverse_audit(self):
        audit = run_four_group_transverse_audit()
        self.assertEqual(audit["symmetric_orbit"]["status"], "equivalence_class")
        self.assertFalse(audit["symmetric_orbit"]["identifies_chi"])
        self.assertEqual(audit["off_orbit_excited"]["status"], "identifiable_chi")
        self.assertAlmostEqual(audit["off_orbit_excited"]["chi_hat"], 0.45, places=2)
        self.assertEqual(audit["off_orbit_low_snr"]["status"], "insufficient_excitation")
        self.assertEqual(audit["free_network_redundant"]["status"], "equivalence_class")

    def test_p03_obs_kernel_and_shared_dimensions(self):
        rej = verify_observation_kernel_rejection()
        self.assertTrue(rej["rejected_as_pde_symmetry"])
        d1 = check_1d_shared_flux_classes()
        self.assertEqual(
            (
                d1["Q(u)"]["shared_affine_dim"],
                d1["Q(h,u)"]["shared_affine_dim"],
                d1["Q(h,u,B)"]["shared_affine_dim"],
            ),
            (4, 4, 3),
        )
        d2 = check_shared_planar_kernel()
        self.assertEqual(d2["dim_m3"], 6)
        self.assertEqual(d2["dim_m1"], 5)
        self.assertEqual(d2["dim_m5"], 5)

    def test_p11_unspecified_flux_compiler_and_faults(self):
        p11 = run_p11_verification()
        self.assertEqual(p11["time_quotient"]["status"], "quotient_verified")
        self.assertTrue(p11["non_cubic_revocation"]["revoked_time_quotient"])
        self.assertTrue(all(v == "rejected" for v in p11["fault_controls_rejected"].values()))

    def test_p14_structural_blind_missing_slope(self):
        p14 = run_p14_synthetic_slope_screen()
        res_no = p14["no_slope"]
        res_yes = p14["with_slope"]
        self.assertTrue(res_no["slope_missing_exposed"])
        self.assertLess(res_yes["relative_weak_residual"], 0.05 * res_no["relative_weak_residual"])
        self.assertFalse(res_no["inherits_prior_scaling_certificate"])

    def test_regularity_and_coercivity(self):
        reg = verify_scale_periodic_energy_structure()
        self.assertTrue(
            reg["symmetric_A1"] and reg["symmetric_A2"] and reg["bed_divergence_identity_zero"]
        )
        D_p = np.array([[-0.5, 0.1], [0.1, -0.4]])
        c_res = check_bed_diffusion_coercivity(D_p, d_q_d_Z_section=-1.0, chi_skew_test=True)
        self.assertTrue(c_res["coercive"])
        self.assertLess(c_res["skew_chi_invariance_max_diff"], 1e-15)
        D_bad = np.array([[-0.5, 2.0], [2.0, -0.4]])
        b_res = check_bed_diffusion_coercivity(D_bad, d_q_d_Z_section=-1.0)
        self.assertFalse(b_res["coercive"])

    def test_no_export_for_radial_data_or_rejected_fit(self):
        from evolution.closed_loop import _window
        from evolution.moving_frame_nn import train_moving_frame_multiple_shooting as fit

        start = np.array([0.78, 0.16, 0.24, -0.02])
        seg = dict(group_id=0, seg_idx=0, a0_init=start, y_obs=np.tile(start, (3, 1)))
        win = _window(41, start, (1.0, 0.55, 0.12, 0.15), 0.04)
        radial = dict(win, hx=win["bx"], hy=win["by"])
        for windows, budget, reason in [
            ([], 2, "missing_weak_observations"),
            ([radial], 2, "insufficient_excitation"),
            ([win], 1, "optimizer_budget_or_failure"),
        ]:
            result = fit([seg], windows, 1.0, 0.15, 0.04, 2, max_iters=budget)
            self.assertEqual(result["reason"], reason)
            self.assertFalse(result["can_export_parent_pde"])
            self.assertIsNone(result["model"])
        seg["y_obs"][1, 0] += 10.0
        bad = fit([seg], [win], 1.0, 0.15, 0.04, 2)
        self.assertFalse(bad["converged"] or bad["can_export_parent_pde"])
        self.assertIsNone(bad["model"])

    def test_nuisance_rank_and_separation(self):
        from evolution.identifiability import (
            nuisance_projected_information,
            pre_unblinding_separation,
        )

        x = np.eye(3)
        redundant = x[:, [0, 0, 1]]
        info = nuisance_projected_information(x[:, [1]], redundant)
        self.assertEqual(info["effective_rank"], 0)
        self.assertFalse(
            pre_unblinding_separation(x[:2], x[2:], None, 0.01, 0.01)[
                "distinguishable_by_triangle_ineq"
            ]
        )
        self.assertTrue(
            pre_unblinding_separation(x[0], x[1], None, 0.01, 0.01)[
                "distinguishable_by_triangle_ineq"
            ]
        )

    def test_learned_cloud_uses_frozen_flux_without_truth(self):
        from evolution.closed_loop import _initial
        from evolution.cloud import Cloud, sites
        from evolution.moving_frame_nn import FeatureFlux

        cloud = Cloud(sites(256, 12))
        section = np.array([0.78, 0.16, 0.24, -0.02])
        q = _initial(cloud, section, 75)
        base = FeatureFlux([0, 0.5, 0.01, 0.01, 0.1, 0.0, 0.0])
        alt = FeatureFlux([0, 0.5, 0.01, 0.01, 0.1, 0.15, 0.0])
        self.assertEqual(base.section_quotient_q(*section), alt.section_quotient_q(*section))

        def evolve(net):
            return cloud.evolve(q, (1.0, 0.15), 0.01, closure=net)[0]

        self.assertGreater(np.linalg.norm(evolve(base)[3] - evolve(alt)[3]), 1e-7)
        with self.assertRaisesRegex(ValueError, "noncoercive"):
            evolve(FeatureFlux(np.zeros(7)))
        with self.assertRaises(ArithmeticError):
            cloud.evolve(q, (1.0, 0.5, 0.1, 0.15), 0.01, closure=base)

    def test_ledger_cannot_inherit_unsupported_claims(self):
        import json
        from check_global_local_validity import validate_ledger

        for field in (
            "zero_rank",
            "missing_data",
            "export",
            "negative_nu",
            "failed_trial",
            "fitted_value",
        ):
            data = json.loads((DELIVERY_DIR / "logs/evolution/summary.json").read_text())
            ledger = data["six_column_evidence_ledger"]
            closure = ledger["evolution_validity"]["moving_frame_closure"]
            if field == "zero_rank":
                ledger["identifiability_status"]["training_weak_design"]["weak_rank"] = 0
            elif field == "missing_data":
                ledger["baseline_comparison"]["flume_outlet_holdout"] = None
            elif field == "export":
                closure["parent_flux"]["can_export_parent_pde"] = True
            elif field == "negative_nu":
                closure["coercivity_nu_min"] = -1
            elif field == "failed_trial":
                closure["independent"]["trials"][0]["sampled_min_diffusion"] = -1
            else:
                closure["chi_hat"] = 0.1
            with self.assertRaises(AssertionError, msg=field):
                validate_ledger(data)


if __name__ == "__main__":
    unittest.main()
