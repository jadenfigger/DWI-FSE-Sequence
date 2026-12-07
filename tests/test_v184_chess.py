"""Regression checks for scanner-v1.84 CHESS source wiring and event timing."""
from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from examples.validate_v184_chess import (  # noqa: E402
    PHANTOM_PPR,
    PPL,
    PPR,
    RECOMMENDED,
    audit,
    isolated_spectral_numerics,
)
from dwfse.ppl.ppr import read_ppr  # noqa: E402


class V184ChessTests(unittest.TestCase):
    def test_protocol_defaults_keep_base_chess_on_and_phantom_chess_off(self):
        self.assertTrue(PPL.is_file(), f"v1.84 PPL is missing: {PPL}")
        self.assertTrue(PPR.is_file(), f"v1.84 base PPR is missing: {PPR}")
        self.assertTrue(PHANTOM_PPR.is_file(), f"v1.84 phantom PPR is missing: {PHANTOM_PPR}")
        params, _ = read_ppr(PPR)
        for key, value in RECOMMENDED.items():
            self.assertEqual(params.get(key), value, key)
        self.assertEqual(params.get("chess_mul"), 256)
        self.assertEqual(params.get("chess_gauss_mul"), 51)
        self.assertEqual(params.get("chess_on"), 1)
        phantom, _ = read_ppr(PHANTOM_PPR)
        self.assertEqual(phantom.get("chess_on"), 0)
        for key in ("chess_mul", "chess_gauss_mul"):
            self.assertEqual(phantom.get(key), RECOMMENDED[key], key)

    def test_inferred_calibration_separates_rectangular_and_gaussian_amplitudes(self):
        result = isolated_spectral_numerics()
        self.assertAlmostEqual(result["calibration"]["cal_hz_per_unit"], 1.39993, places=4)
        self.assertEqual(result["gaussian_source_frame"]["area_matched_90deg_multiplier_nearest_integer"], 51)
        rect = result["results"]["rectangular/mul_256"]
        self.assertAlmostEqual(rect["nominal_on_resonance_flip_deg_at_b1_1"], 91.60, delta=0.05)
        self.assertAlmostEqual(rect["by_b1_and_detuning"]["b1_1.0/fat_on_chess_carrier"]["mz"], -0.028, delta=0.002)
        self.assertGreater(rect["by_b1_and_detuning"]["b1_1.0/water_from_chess_carrier"]["mz"], 0.99)
        gauss = result["results"]["gaussian/mul_51"]
        self.assertAlmostEqual(gauss["nominal_on_resonance_flip_deg_at_b1_1"], 90.72, delta=0.05)
        self.assertAlmostEqual(gauss["by_b1_and_detuning"]["b1_1.0/fat_on_chess_carrier"]["mz"], -0.013, delta=0.002)
        self.assertGreater(gauss["by_b1_and_detuning"]["b1_1.0/water_from_chess_carrier"]["mz"], 0.99)

    def test_rectangular_and_gaussian_event_paths_at_center_and_offcenter(self):
        result = audit()
        self.assertEqual(result["failures"], [])
        self.assertTrue(result["pass"])
        self.assertEqual(len(result["cases"]), 4)
        self.assertEqual(set(result["default_tr_cases"]), {"rectangular", "gaussian"})
        for name, case in result["default_tr_cases"].items():
            with self.subTest(explicit_tr=name):
                self.assertGreaterEqual(
                    case["mapped_chess_start_interval_us"] + 1.0,
                    case["configured_tr_us"],
                )
                self.assertLessEqual(
                    abs(case["interval_minus_tr_us"]),
                    500.0,
                )
        self.assertEqual(
            set(result["cases"]),
            {
                "rectangular/offset_0",
                "rectangular/offset_12",
                "gaussian/offset_0",
                "gaussian/offset_12",
            },
        )
        for name, case in result["cases"].items():
            with self.subTest(case=name):
                self.assertEqual(case["chess_offset_hz"], -1400)
                self.assertAlmostEqual(case["carrier_restore_hz"], case["imaging_carrier_hz"], delta=1.0)
                self.assertGreater(case["spoiler"]["duration_us"], 1000.0)
                self.assertLess(case["spoiler"]["area_dac_us"], 0.0)
                self.assertGreaterEqual(case["tr_extension_us"], 0)
                self.assertLessEqual(case["tr_extension_us"], 1000)
                self.assertLessEqual(
                    abs(case["mapped_repeat_minus_configured_us"]),
                    500.0,
                )


if __name__ == "__main__":
    unittest.main()
