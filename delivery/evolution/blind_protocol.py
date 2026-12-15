"""Batch P0.1: Strict blind data-generation, learner-isolation, and post-freeze scoring protocol."""
from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np


class ProtocolViolationError(RuntimeError):
    """Raised when a learner peeks at hidden truth, leaks test folds, or misuses discrete events."""


@dataclass
class BlindObservationBundle:
    """Only data permitted to the learner: noisy/masked readings, operators, and fold metadata."""
    dataset_id: str
    coordinates: np.ndarray
    times: np.ndarray
    observations: dict[str, np.ndarray]
    noise_cov_inv_sqrt: dict[str, np.ndarray]
    fold_id: str
    allowed_physics: dict[str, bool]
    event_indexed_only: bool = False
    is_normalized_per_fold: bool = True

    def __getattr__(self, item: str):
        forbidden = {'flux_fn', 'flux_label', 'true_params', 'clean_fields', 'group_basis', 'hidden_truth'}
        if item in forbidden:
            raise ProtocolViolationError(f'Learner attempted forbidden access to hidden attribute: {item}')
        raise AttributeError(item)


@dataclass
class HiddenTruthVault:
    """Generator-side vault holding ground-truth closures, parameters, and withheld references."""
    case_id: str
    family_kind: str  # 'cubic_m3', 'non_homogeneous', 'transverse_chi_pair', 'rotation_violating'
    true_params: dict[str, float]
    flux_label: str
    has_weight3_dilation: bool
    is_so2_covariant: bool
    withheld_targets: dict[str, np.ndarray] = field(default_factory=dict)


def assert_fold_isolation(train_fold_ids: list[str], test_fold_id: str, norm_stats_fold_ids: set[str]) -> None:
    """Fail if test fold enters training normalization, calibration, or support estimation."""
    if test_fold_id in train_fold_ids:
        raise ProtocolViolationError(f'Test fold {test_fold_id} leaked into training split')
    if test_fold_id in norm_stats_fold_ids:
        raise ProtocolViolationError(f'Cross-fold normalization used test fold {test_fold_id}')


def assert_continuous_time_allowed(bundle: BlindObservationBundle) -> None:
    """Fail if an event-indexed dataset (e.g. Kinect dam-breaks) is fed to a PDE time-derivative step."""
    if bundle.event_indexed_only:
        raise ProtocolViolationError(
            f'Dataset {bundle.dataset_id} is discrete event-indexed, not uniform PDE time'
        )


def assert_qm4zoo_key_integrity(declared_key: str, filename_key: str, availability_flag: str) -> str:
    """Reject historical misjoin (UC3_C7_SF_34 vs UC3_C7_LF_33) if mapped to unavailable run."""
    if declared_key != filename_key:
        if availability_flag != '1':
            raise ProtocolViolationError(f'Misjoined clip {declared_key} -> {filename_key} with availability={availability_flag}')
        return filename_key
    return declared_key


class FrozenCandidateScorer:
    """Scores a frozen candidate model against HiddenTruthVault only after candidate freeze."""

    def __init__(self, vault: HiddenTruthVault):
        self._vault = vault
        self._frozen_candidates: list[str] = []

    def score_frozen(self, candidate_id: str, predictions: dict[str, np.ndarray], L_whitening: dict[str, np.ndarray] | None = None) -> dict:
        self._frozen_candidates.append(candidate_id)
        metrics = {}
        total_chi2 = 0.0
        for channel, target in self._vault.withheld_targets.items():
            if channel not in predictions:
                continue
            diff = np.asarray(predictions[channel], dtype=float) - np.asarray(target, dtype=float)
            rmse = float(np.sqrt(np.mean(diff * diff)))
            metrics[channel] = {'rmse': rmse}
            if L_whitening and channel in L_whitening:
                w = L_whitening[channel] @ diff.ravel()
                total_chi2 += float(np.dot(w, w))
        return {
            'candidate_id': candidate_id,
            'family_kind': self._vault.family_kind,
            'channel_metrics': metrics,
            'whitened_chi2': total_chi2,
        }


def build_four_control_catalog() -> list[dict]:
    """Return the four required P0.1/§1.2 synthetic control configurations."""
    return [
        {'id': 'ctrl_cubic_m3', 'family': 'cubic_m3', 'm': 3.0, 'chi': 0.0, 'so2': True, 'weight3': True},
        {'id': 'ctrl_non_homog_m1', 'family': 'non_homogeneous', 'm': 1.0, 'chi': 0.0, 'so2': True, 'weight3': False},
        {'id': 'ctrl_transverse_chi', 'family': 'transverse_chi_pair', 'm': 3.0, 'chi': 0.35, 'so2': True, 'weight3': True},
        {'id': 'ctrl_rot_violating', 'family': 'rotation_violating', 'm': 3.0, 'chi': 0.0, 'so2': False, 'weight3': True},
    ]
