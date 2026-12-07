"""Numerical checks for the reduced v1.84 RF-pair train model."""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from examples import check_v184_rf_pair_model as parity  # noqa: E402
from examples import design_v184_rf_pair as design  # noqa: E402
from dwfse.vendor_seq import decode  # noqa: E402


def test_quantize_preserves_signed_area_and_dac_range() -> None:
    stock = decode(design.STOCK).frame("3lobe_sinc_3kHz").samples[1:-1].astype(float)
    t = (np.arange(len(stock)) + 0.5) / len(stock) - 0.5
    candidate = 0.7 * stock + 0.3 * (307705.0 / len(stock)) + 50.0 * np.cos(2 * np.pi * t)
    for pulse in (stock, candidate):
        quantized = design.quantize(pulse)
        assert int(quantized.sum()) == 307705
        assert int(np.max(np.abs(quantized))) <= 2047


def test_reduced_model_tracks_eventbloch_for_stock_seed_and_selected_pair() -> None:
    report = parity.run_parity()
    assert report["all_parity_cases_passed"] is True
    assert len(report["cases"]) == 9
    assert max(case["max_complex_mxy_abs_error"] for case in report["cases"]) < 1e-6
    assert {case["pulse_set"] for case in report["cases"]} == {
        "stock", "distinct_seed_int32_model_only", "selected_pair",
    }
    assert len(report["neighbor_cases"]) == 24
    assert report["all_neighbor_cases_passed"] is True
    assert all(case["passes_limit"] for case in report["neighbor_cases"])

