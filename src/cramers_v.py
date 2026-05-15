"""Cramer's V helpers for contingency-table association screens."""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy.stats import chi2_contingency


def cramers_v(table: Any) -> float:
    """Return Bergsma-corrected, df-aware Cramer's V for a contingency table."""
    arr = np.asarray(table, dtype=float)
    if arr.ndim != 2:
        raise ValueError("Cramer's V expects a 2-D contingency table")

    n = arr.sum()
    rows, cols = arr.shape
    if n <= 1 or rows <= 1 or cols <= 1:
        return float("nan")

    chi2 = chi2_contingency(arr, correction=False)[0]
    phi2 = chi2 / n
    phi2_corr = max(0.0, phi2 - ((cols - 1) * (rows - 1)) / (n - 1))
    rows_corr = rows - ((rows - 1) ** 2) / (n - 1)
    cols_corr = cols - ((cols - 1) ** 2) / (n - 1)
    denom = min(rows_corr - 1, cols_corr - 1)
    if denom <= 0:
        return float("nan")
    return float(np.sqrt(phi2_corr / denom))
