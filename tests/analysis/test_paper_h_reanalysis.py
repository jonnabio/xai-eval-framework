"""Absolute elbow criterion of Paper H (ANALYSIS_PLAN section 3.3)."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from paper_h_reanalysis import absolute_elbow  # noqa: E402

B = np.array([16, 32, 64, 128])


def test_needs_both_thresholds():
    assert absolute_elbow(B, np.array([0.5, 0.96, 0.97, 0.99]), np.array([0.5, 0.3, 0.1, 0.05])) == 64


def test_must_hold_at_larger_budgets():
    assert absolute_elbow(B, np.array([0.96, 0.9, 0.97, 0.99]), np.zeros(4)) == 64


def test_not_reached_is_nan():
    assert math.isnan(absolute_elbow(B, np.array([0.5, 0.6, 0.7, 0.94]), np.zeros(4)))


def test_unsorted_budgets():
    assert absolute_elbow(B[::-1], np.array([0.99, 0.97, 0.5, 0.4]), np.zeros(4)) == 64
