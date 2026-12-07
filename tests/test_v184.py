"""Event-level regression tests for the v1.84 scanner source.

These tests interpret the actual PPL and PPR through the repository mapper. They
do not duplicate the sequence's timing equations or substitute a Python pulse
generator for the scanner source.
"""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
PPR = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr"
V183_PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.83.ppl"
V183_PPR = ROOT / "experiments/FSE-DWI_10-16-2026_v183_calS0/FSE-DWI_10-16-2026_v183_calS0.ppr"


def _mapper():
    from dwfse.ppl.run import map_events
    from examples.validate_v182_v1912 import NOMINAL
    return map_events, NOMINAL


def _mapped(ppl, ppr, overrides=None, shots=1):
    map_events, nominal = _mapper()
    return map_events(
        ppl, ppr,
        overrides={"no_disacq": 0, "nav_on": 0, "no_views": 16, **(overrides or {})},
        max_shots=shots, rf_latency_us=3.0, **nominal,
    )


def _signature(it):
    from examples.validate_v182_v1912 import full_event_signature
    return full_event_signature(it)


def _round_half_away(value: float) -> int:
    """C-style nearest-integer expectation for the signed phase fit."""
    import math
    return math.floor(value + 0.5) if value >= 0 else math.ceil(value - 0.5)


@unittest.skipUnless(PPL.exists() and PPR.exists(), "v1.84 source/PPR not present yet")
class V184EventTests(unittest.TestCase):
    def test_phase_disabled_matches_v183_played_events(self):
        base = _signature(_mapped(V183_PPL, V183_PPR))
        candidate = _signature(_mapped(PPL, V183_PPR, {"v184_phase_on": 0}))
        # The v1.84 source adjusts one phase-command timestamp by less
        # than 1 us; compare actual played RF/ADC/gradient events and command
        # values, with command times normalized to the first RF center.
        self.assertEqual(base["rf"], candidate["rf"])
        self.assertEqual(base["adc"], candidate["adc"])
        self.assertEqual(base["grad"], candidate["grad"])
        # v1.84's source has extra explicit frequency setup calls; compare only
        # phase-command values, since setup-command count is not RF playback.
        self.assertEqual([x[2:] for x in base["phase"]], [x[2:] for x in candidate["phase"]])

    def test_phase_trim_changes_only_first_refocusing_phase(self):
        for z_mm in (-1.2, 1.2):
            offset = round(z_mm * 400)
            shared = {"no_slices": 1, "fov_slice_off": [offset], "phcor0": 0,
                      "v184_phase_bias": 12, "v184_phase_slope": -210}
            off = _mapped(PPL, V183_PPR, {**shared, "v184_phase_on": 0})
            on = _mapped(PPL, V183_PPR, {**shared, "v184_phase_on": 1})
            a, b = _signature(off), _signature(on)
            self.assertEqual(a["adc"], b["adc"])
            self.assertEqual(a["grad"], b["grad"])
            self.assertEqual([x[:3] + x[4:] for x in a["rf"]],
                             [x[:3] + x[4:] for x in b["rf"]])
            self.assertGreaterEqual(len(a["rf"]), 2)
            from dwfse.ppl.events import rf_pulses
            hz = float(rf_pulses(off)[1]["vars"]["v183_f"])
            correction = 12 + _round_half_away(-210 * hz / 10000.0)
            self.assertEqual(a["rf"][0][3], b["rf"][0][3])
            expected_phase = (a["rf"][1][3] - correction) % 1600
            self.assertEqual(b["rf"][1][3] % 1600, expected_phase)
            self.assertEqual([x[3] for x in a["rf"][2:]], [x[3] for x in b["rf"][2:]])
            self.assertEqual([x[2] for x in a["phase"] if x[1] == "rx"],
                             [x[2] for x in b["phase"] if x[1] == "rx"])
            tx_a = [x[2] for x in a["phase"] if x[1] == "tx"]
            tx_b = [x[2] for x in b["phase"] if x[1] == "tx"]
            self.assertEqual(tx_a[0], tx_b[0])
            self.assertNotEqual(tx_a[1], tx_b[1])
            self.assertEqual(tx_a[2:], tx_b[2:])

    def test_big_delta_row_matches_legacy_scalar_fallback(self):
        # Compare events from the actual PPL: a row-specific Delta must play the
        # same waveform as the existing scalar when both request the same value.
        for big_delta_us, b, direction in (
            (30000, 1000, (1000, 0, 0)),
            (25000, 3000, (0, 0, 1000)),
        ):
            row = {"no_diff_acq": 1, "no_experiments": 3,
                   "acq_b": [b], "acq_x": [direction[0]],
                   "acq_y": [direction[1]], "acq_z": [direction[2]],
                   "acq_deltas": [big_delta_us]}
            per_row = _signature(_mapped(PPL, V183_PPR, row))
            fallback = _signature(_mapped(PPL, V183_PPR, {
                **row, "big_delta": big_delta_us, "acq_deltas": [0],
            }))
            for key in ("rf", "adc", "grad"):
                self.assertEqual(per_row[key], fallback[key])

    def test_timing_tables_retain_512_rows_and_optional_row_delta(self):
        from dwfse.ppl.ppr import read_ppr

        params, _ = read_ppr(PPR)
        self.assertEqual(len(params["acq_deltas"]), 512)
        # The scanner's full 512-row capacity remains a source-level contract.
        source = PPL.read_text(encoding="latin-1")
        self.assertIn("#define MAX_DIFF_ACQ 512", source)
        if "acq_small_deltas" not in params:
            return
        self.assertEqual(len(params["acq_small_deltas"]), 512)
        per_row = _signature(_mapped(PPL, V183_PPR, {
            "no_diff_acq": 1, "no_experiments": 3,
            "acq_small_deltas": [5000],
        }))
        fallback = _signature(_mapped(PPL, V183_PPR, {
            "no_diff_acq": 1, "no_experiments": 3,
            "sm_delta": 5000, "acq_small_deltas": [0],
        }))
        for key in ("rf", "adc", "grad"):
            self.assertEqual(per_row[key], fallback[key])

    def test_unsigned_delta_values_survive_int16_storage(self):
        # The scanner stores array entries as signed 16-bit integers. The mapper
        # sees the same representation produced by PPL/PPR interpretation.
        for raw, signed in ((32768, -32768), (65535, -1)):
            per_row = _signature(_mapped(PPL, V183_PPR, {
                "no_diff_acq": 1, "no_experiments": 3, "te": 100,
                "acq_b": [10], "acq_x": [1000], "acq_y": [0], "acq_z": [0],
                "acq_deltas": [raw],
            }))
            fallback = _signature(_mapped(PPL, V183_PPR, {
                "no_diff_acq": 1, "no_experiments": 3, "te": 100,
                "big_delta": signed, "acq_b": [10], "acq_x": [1000],
                "acq_y": [0], "acq_z": [0], "acq_deltas": [0],
            }))
            for key in ("rf", "adc", "grad"):
                self.assertEqual(per_row[key], fallback[key])

    def test_invalid_delta_row_is_rejected_before_rf_or_adc(self):
        it = _mapped(PPL, PPR, {
            "no_diff_acq": 2, "no_experiments": 2,
            "te": 44, "acq_b": [10, 1000],
            "acq_deltas": [30000, 50000],
        })
        from dwfse.ppl.events import rf_pulses
        self.assertFalse([p for p in rf_pulses(it) if p.get("library")])
        self.assertFalse(it.adc)
        preflight_rows = [event[2].get("diff_acq_cnt")
                          for event in it.misc_events if event[0] == "preflight"]
        self.assertEqual(preflight_rows, [0, 1], "the invalid second row must be checked before playback")
        self.assertTrue(it.out, "rejected row should report a setup/timing error")

    def test_multirow_tables_play_distinct_b_directions_and_delta_values(self):
        from examples.validate_v182_v1912 import shot_ledgers

        it = _mapped(PPL, V183_PPR, {
            "no_diff_acq": 2, "no_experiments": 2, "no_slices": 1, "te": 100,
            "acq_b": [1000, 3000], "acq_x": [1000, 0], "acq_y": [0, 1000],
            "acq_z": [0, 0], "acq_deltas": [30000, 35000],
            "acq_small_deltas": [4000, 5000],
        }, shots=10)
        _, shots = shot_ledgers(it)
        row_values = {}
        for shot in shots:
            row = shot["rf"][0]["vars"]["diff_acq_cnt"]
            row_values.setdefault(row, shot)
        self.assertEqual(set(row_values), {0, 1})
        self.assertEqual(row_values[0]["rf"][0]["vars"]["big_delta_us"], 30000)
        self.assertEqual(row_values[1]["rf"][0]["vars"]["big_delta_us"], 35000)
        self.assertEqual(row_values[0]["rf"][0]["vars"]["sm_delta_us"], 4000)
        self.assertEqual(row_values[1]["rf"][0]["vars"]["sm_delta_us"], 5000)
        def played_gradient_peaks(shot):
            peaks = []
            for axis in "SPR":
                wave = shot["G"][axis]
                in_shot = ((wave.t[:-1] >= shot["t_start"])
                           & (wave.t[:-1] <= shot["t_end"]))
                peaks.append(round(float(max(abs(v) for v in wave.v[in_shot])), 3))
            return tuple(peaks)

        self.assertNotEqual(played_gradient_peaks(row_values[0]),
                            played_gradient_peaks(row_values[1]))

    def test_nav_mode_two_has_nine_lines_and_nav_zero_one_keep_eight(self):
        for mode, raw_views, per_segment, expected in (
            (0, 128, 8, 8), (1, 136, 8, 8), (2, 153, 9, 9),
        ):
            it = _mapped(PPL, PPR, {
                "nav_on": mode, "no_views": raw_views,
                "views_per_seg": per_segment,
            })
            # One complete initial train is mapped. Mode 2 reserves the ninth
            # ADC for its per-shot navigator without reducing the 8-echo train.
            self.assertEqual(len(it.adc), expected)
            self.assertFalse([f for f in it.flags if f["kind"] == "timer_overrun"])


if __name__ == "__main__":
    unittest.main()
