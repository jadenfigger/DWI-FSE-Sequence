"""Acquisition-table integrity, PPR round trip and actual PPL acceptance."""
from collections import Counter
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from scanner.recon.make_dirs import (
    ARRAY_NAMES, build_rows, directions, format_ppr, order_rows,
    relative_axis_load, thermal_score,
)
from dwfse.ppl.ppr import read_ppr

ROOT = Path(__file__).resolve().parents[1]


def example_rows():
    return build_rows({30: [(0, 2), (500, 6), (1000, 12)],
                       40: [(0, 3), (1500, 12), (3000, 24)]})


@pytest.mark.parametrize("placement", ["start", "interleave"])
def test_order_preserves_every_b_direction_delta_tuple_and_baseline_slots(placement):
    rows = example_rows()
    ordered = order_rows(rows, placement)
    assert Counter(map(tuple, rows)) == Counter(map(tuple, ordered))
    baselines = np.flatnonzero(ordered[:, 0] == 0)
    expected = np.arange(5) if placement == "start" else np.arange(5) * len(rows) // 5
    np.testing.assert_array_equal(baselines, expected)
    np.testing.assert_array_equal(ordered, order_rows(rows, placement))


def test_order_reduces_relative_thermal_peaks_against_grouped_shells():
    rows = example_rows()
    ordered = order_rows(rows, "start")
    grouped = np.concatenate((rows[rows[:, 0] == 0], rows[rows[:, 0] != 0]))
    assert thermal_score(relative_axis_load(ordered)) < thermal_score(relative_axis_load(grouped))
    # Same b/direction requires less relative G^2 at a longer Delta.
    pair = build_rows({30: [(1000, 1)], 60: [(1000, 1)]})
    assert relative_axis_load(pair)[0, 0] > relative_axis_load(pair)[1, 0]


def test_all_supported_direction_counts_satisfy_ppl_unit_vector_guard():
    for count in range(1, 513):
        vectors = directions(count)
        assert vectors.shape == (count, 3)
        assert np.max(np.abs(vectors)) <= 1000
        norm2 = (vectors ** 2).sum(axis=1)
        assert np.all((norm2 >= 902500) & (norm2 <= 1102500))
        assert len(set(map(tuple, vectors))) == count


@pytest.mark.parametrize("scheme", [
    {}, {30: []}, {4: [(1000, 1)]}, {65.536: [(1000, 1)]},
    {30.0001: [(1000, 1)]}, {float("nan"): [(1000, 1)]},
    {30: [(-1, 1)]}, {30: [(13001, 1)]}, {30: [(1000.5, 1)]},
    {30: [(1000, 0)]}, {30: [(1000, 2.5)]}, {30: [(1000, True)]},
    {30: [(0, 1), (1000, 512)]},
])
def test_invalid_or_oversize_request_is_rejected(scheme):
    with pytest.raises(ValueError):
        build_rows(scheme)


@pytest.mark.parametrize("scheme", [{30: [(0, 4)]}, {30: [(1000, 1)]},
                                    {30: [(1000, 3)]}, {30: [(0, 1), (500, 1)]}])
def test_baseline_only_no_baselines_and_tiny_tables(scheme):
    rows = build_rows(scheme)
    for placement in ("start", "interleave"):
        ordered = order_rows(rows, placement)
        assert Counter(map(tuple, rows)) == Counter(map(tuple, ordered))


def test_full_capacity_and_unsigned_delta_round_trip(tmp_path):
    rows = build_rows({65.535: [(1000, 512)]})
    path = tmp_path / "full.ppr"
    path.write_text(format_ppr(rows), encoding="ascii")
    params, _ = read_ppr(path)
    assert params["no_diff_acq"] == params["no_experiments"] == 512
    for col, name in enumerate(ARRAY_NAMES):
        np.testing.assert_array_equal(params[name], rows[:, col])
    assert params["acq_deltas"][-1] == 65535


def test_cli_emits_only_five_padded_arrays_and_ppr_metadata(tmp_path):
    path = tmp_path / "table.txt"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scanner/recon/make_dirs.py"),
         "--delta", "30:0=2,500=3", "--delta", "40:0=1,1000=6",
         "--b0-placement", "interleave", "--out", str(path)],
        capture_output=True, text=True, check=True,
    )
    assert result.stdout == ""
    assert "12 acquisitions" in result.stderr
    params, _ = read_ppr(path)
    assert params["no_diff_acq"] == params["no_experiments"] == 12
    assert params["b_input_mode"] == 1
    assert params["sm_delta"] == 4000
    assert path.read_text().count(":VAR_ARRAY ") == 5
    for name in ARRAY_NAMES:
        assert len(params[name]) == 512
        assert not any(params[name][12:])
    assert Counter(zip(params["acq_b"][:12], params["acq_deltas"][:12])) == {
        (0, 30000): 2, (500, 30000): 3, (0, 40000): 1, (1000, 40000): 6,
    }
    assert np.flatnonzero(np.asarray(params["acq_b"][:12]) == 0).tolist() == [0, 4, 8]


def test_cli_rejects_duplicate_delta_without_writing_output(tmp_path):
    path = tmp_path / "table.txt"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scanner/recon/make_dirs.py"),
         "--delta", "30:500=3", "--delta", "30:1000=3", "--out", str(path)],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "combine all b-values" in result.stderr
    assert not path.exists()


def test_generated_ppr_table_passes_actual_v184_preflight(tmp_path):
    from dwfse.ppl.run import map_events
    from examples.validate_v182_v1912 import NOMINAL

    rows = order_rows(build_rows({30: [(0, 1), (500, 3)],
                                  35: [(0, 1), (1000, 3)]}))
    path = tmp_path / "table.ppr"
    path.write_text(format_ppr(rows), encoding="ascii")
    params, _ = read_ppr(path)
    it = map_events(
        ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl",
        ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr",
        overrides={**params, "no_disacq": 0, "nav_on": 0, "no_views": 16,
                   "no_slices": 1, "te": 100, "acq_small_deltas": [0] * 512},
        max_shots=1, rf_latency_us=3.0, **NOMINAL,
    )
    preflight = [e[2]["diff_acq_cnt"] for e in it.misc_events if e[0] == "preflight"]
    assert preflight == list(range(len(rows)))
    assert it.adc, "PPL must reach acquisition after checking every generated row"
