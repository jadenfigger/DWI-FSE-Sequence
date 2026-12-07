from __future__ import annotations

from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from examples.validate_v184_rf_pair import (  # noqa: E402
    B1_SCALES,
    CONDITIONS,
    ETLS,
    PHASE_MODES,
    _signal_for_echo,
    check_rf_pair_events,
    check_phase_fix_effect,
    mapping_overrides,
)
from dwfse.ppl.events import PWC  # noqa: E402


class V184RfPairTrainTests(unittest.TestCase):
    def test_full_etl_protocol_overrides_keep_real_phase_encoding(self):
        expected = {8: 136, 16: 144, 32: 160}
        for etl, raw_views in expected.items():
            with self.subTest(etl=etl):
                values = mapping_overrides(etl, 200)
                self.assertEqual(values["no_views"], raw_views)
                self.assertEqual(values["views_per_seg"], etl)
                self.assertEqual(values["nav_on"], 1)
                self.assertEqual(values["no_disacq"], 0)
                self.assertNotIn("gp_on", values)
                self.assertNotIn("gp_mul", values)

    def test_validation_grid_covers_requested_b1_and_frequency_axes(self):
        self.assertEqual(B1_SCALES, (0.8, 0.9, 1.0, 1.1, 1.2))
        self.assertEqual(ETLS, (8, 16, 32))
        self.assertEqual(set(PHASE_MODES.values()), {0, 200})
        self.assertEqual({df for _, df, _ in CONDITIONS}, {-200.0, -100.0, 0.0, 100.0, 200.0})
        self.assertEqual({b1 for b1, df, _ in CONDITIONS if df == 0}, set(B1_SCALES))

    def test_rf_pair_event_guard_checks_frame_assignment_and_invariant_timing(self):
        stock = [
            {"frame": "stock90", "t_go": 10.0, "dt": 2.0, "mul": 100, "phase_deg": 0.0},
            {"frame": "stock180", "t_go": 20.0, "dt": 2.0, "mul": 200, "phase_deg": 90.0},
            {"frame": "stock180", "t_go": 30.0, "dt": 2.0, "mul": 200, "phase_deg": 90.0},
        ]
        pair = [
            {"frame": "v184_exc90", "t_go": 10.0, "dt": 2.0, "mul": 100, "phase_deg": 0.0},
            {"frame": "v184_ref180", "t_go": 20.0, "dt": 2.0, "mul": 200, "phase_deg": 90.0},
            {"frame": "v184_ref180", "t_go": 30.0, "dt": 2.0, "mul": 200, "phase_deg": 90.0},
        ]
        zero = {axis: PWC(np.array([0.0, 40.0]), np.array([0.0])) for axis in ("S", "P", "R")}
        a = {"rf": stock, "G": zero, "t_start": 0.0, "t_end": 40.0, "adc": []}
        b = {"rf": pair, "G": zero, "t_start": 0.0, "t_end": 40.0, "adc": []}
        check_rf_pair_events(a, b, 2, phase_fix=False)
        pair[-1]["phase_deg"] = 91.0
        with self.assertRaisesRegex(AssertionError, "changed pulse phase"):
            check_rf_pair_events(a, b, 2, phase_fix=False)
        check_rf_pair_events(a, b, 2, phase_fix=True)

    def test_phase_fix_changes_only_first_refocus(self):
        off = [{"frame": "v184_exc90", "t_go": 0, "dt": 2, "mul": 100, "phase_deg": 0}]
        on = [{"frame": "v184_exc90", "t_go": 0, "dt": 2, "mul": 100, "phase_deg": 0}]
        for index in range(1, 4):
            off.append({"frame": "v184_ref180", "t_go": index * 10, "dt": 2,
                        "mul": 200, "phase_deg": 90})
            on.append({"frame": "v184_ref180", "t_go": index * 10, "dt": 2,
                       "mul": 200, "phase_deg": 90 + (3 if index == 1 else 0)})
        adc = [{"t_init": index * 10 + 5, "t_complete": index * 10 + 6,
                "sample_period_ticks": 250, "rx_phase_deg": 0.0} for index in range(1, 4)]
        gradients = {axis: PWC(np.array([0.0, 40.0]), np.array([0.0])) for axis in ("S", "P", "R")}
        off_led = {"rf": off, "t_start": 0.0, "adc": adc, "G": gradients}
        on_led = {"rf": on, "t_start": 5.0, "adc": adc, "G": gradients}
        check_phase_fix_effect(off_led, on_led)
        on[2]["phase_deg"] += 1
        with self.assertRaisesRegex(AssertionError, "non-first-refocus"):
            check_phase_fix_effect(off_led, on_led)

    def test_receiver_phase_demodulation_is_explicit_and_preserves_magnitude(self):
        angle = np.deg2rad(75.0)
        m = np.full((3, 161), np.exp(1j * angle), dtype=complex)
        mz = np.zeros_like(m.real)
        result = _signal_for_echo((m, mz), 75.0)
        self.assertAlmostEqual(result["receiver_demodulated_complex_voxel_mean"][0], 1.0, places=12)
        self.assertAlmostEqual(result["receiver_demodulated_complex_voxel_mean"][1], 0.0, places=12)
        self.assertAlmostEqual(result["receiver_demodulated_coherent_abs"], 1.0, places=12)
        self.assertAlmostEqual(result["receiver_demodulated_coherence"], 1.0, places=12)


if __name__ == "__main__":
    unittest.main()
