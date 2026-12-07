"""Paired-RF source mapping and ETL/navigation regressions for v1.84."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STOCK_PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppl"
PPL = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl"
PPR = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr"
PAIR_PPR = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppr"
EXC_LIB = ROOT / "scanner/rf/v184_exc90.seq"
REF_LIB = ROOT / "scanner/rf/v184_ref180.seq"


def _map(overrides=None, *, max_shots=1, ppl=PPL, ppr=None):
    from dwfse.ppl.run import map_events
    from examples.validate_v182_v1912 import NOMINAL

    return map_events(
        ppl,
        ppr or (PAIR_PPR if ppl == PPL and PAIR_PPR.exists() else PPR),
        overrides={
            "no_disacq": 0,
            "nav_on": 0,
            "no_views": 16,
            "views_per_seg": 8,
            "chess_on": 0,
            **(overrides or {}),
        },
        max_shots=max_shots,
        rf_latency_us=3.0,
        **NOMINAL,
    )


@unittest.skipUnless(PPL.exists() and PAIR_PPR.exists() and EXC_LIB.exists() and REF_LIB.exists(),
                     "paired v1.84 PPL/RF libraries not generated yet")
class V184RfPairTests(unittest.TestCase):
    def test_excitation_and_refocusing_use_distinct_frames_and_keep_calibration(self):
        from dwfse.ppl.events import rf_pulses

        it = _map()
        pulses = rf_pulses(it)
        exc = [p for p in pulses if p.get("library") == "pf18"]
        ref = [p for p in pulses if p.get("library") == "pf19"]
        self.assertTrue(exc, "the 90-degree role must play the pf18 frame")
        self.assertTrue(ref, "the 180-degree role must play the pf19 frame")
        self.assertEqual(exc[0]["frame"], "v184_exc90")
        self.assertEqual(ref[0]["frame"], "v184_ref180")
        self.assertEqual((len(exc[0]["samples"]), exc[0]["dt"]), (668, 2.0))
        self.assertEqual((len(ref[0]["samples"]), ref[0]["dt"]), (668, 2.0))
        self.assertEqual((int(exc[0]["samples"][0]), int(exc[0]["samples"][-1])), (0, 0))
        self.assertEqual((int(ref[0]["samples"][0]), int(ref[0]["samples"][-1])), (0, 0))

        # Both waveforms preserve the area against which the existing 90/180
        # amplitude controls were calibrated; the role-specific scale remains
        # p90_mul for excitation and p180_mul for refocusing.
        self.assertEqual(int(exc[0]["samples"][1:-1].sum()), 307705)
        self.assertEqual(int(ref[0]["samples"][1:-1].sum()), 307705)
        self.assertEqual(exc[0]["mul"], int(it.vars["p90_mul"].value))
        self.assertEqual(ref[0]["mul"], int(it.vars["p180_mul"].value))

    def test_pair_variant_keeps_rf_adc_and_gradient_timing_after_uniform_setup_shift(self):
        from examples.validate_v182_v1912 import NOMINAL, shot_ledgers
        from dwfse.ppl.run import map_events

        overrides = {"no_disacq": 0, "nav_on": 0, "no_views": 16,
                     "views_per_seg": 8, "chess_on": 0}
        kwargs = {"overrides": overrides, "max_shots": 2,
                  "rf_latency_us": 3.0, **NOMINAL}
        stock = map_events(STOCK_PPL, PPR, **kwargs)
        paired = map_events(PPL, PAIR_PPR, **kwargs)
        _, stock_shots = shot_ledgers(stock)
        _, pair_shots = shot_ledgers(paired)
        self.assertEqual(len(stock_shots), 2)
        self.assertEqual(len(pair_shots), 2)

        for old, new in zip(stock_shots, pair_shots):
            with self.subTest(shot=old["shot"]):
                self.assertEqual(old["shot"], new["shot"])
                self.assertAlmostEqual(new["t_start"] - old["t_start"], 8.0, places=3)
                self.assertEqual(len(old["rf"]), len(new["rf"]))
                self.assertEqual(len(old["adc"]), len(new["adc"]))

                # Waveform labels differ by design. RF event timing, channel
                # phase/carrier, amplitude calibration, dwell, and sample count
                # must remain the same after the uniform +8-us PPL setup cost.
                for before, after in zip(old["rf"], new["rf"]):
                    self.assertAlmostEqual(after["t_go"] - before["t_go"], 8.0, places=3)
                    self.assertAlmostEqual(after["t_center"] - before["t_center"], 8.0, places=3)
                    self.assertEqual(after["mul"], before["mul"])
                    self.assertEqual(after["phase_units"], before["phase_units"])
                    self.assertEqual(after.get("tx_freq_hz"), before.get("tx_freq_hz"))
                    self.assertEqual(after.get("tx_mhz"), before.get("tx_mhz"))
                    self.assertEqual(after["dt"], before["dt"])
                    self.assertEqual(len(after["samples"]), len(before["samples"]))

                for before, after in zip(old["adc"], new["adc"]):
                    self.assertAlmostEqual(after["t_init"] - before["t_init"], 8.0, places=3)
                    self.assertAlmostEqual(after["t_complete"] - before["t_complete"], 8.0, places=3)
                    self.assertEqual(after["rx_phase_units"], before["rx_phase_units"])
                    self.assertEqual(after["Dummy_Cycles"], before["Dummy_Cycles"])

                # Compare every emitted segment within this shot, not a relaxed
                # midpoint or global signature. The expected absolute shift is
                # +8 us; DAC values, durations, and relative placements match.
                for axis in "SPR":
                    before_segments = [
                        seg for seg in stock.grad.ch[axis].segments
                        if old["t_start"] <= seg[0] < old["t_end"]
                    ]
                    after_segments = [
                        seg for seg in paired.grad.ch[axis].segments
                        if new["t_start"] <= seg[0] < new["t_end"]
                    ]
                    self.assertEqual(len(before_segments), len(after_segments))
                    for before, after in zip(before_segments, after_segments):
                        self.assertAlmostEqual(after[0] - before[0], 8.0, places=3)
                        self.assertAlmostEqual(after[1] - before[1], 8.0, places=3)
                        self.assertEqual(after[2:], before[2:])

    def test_pair_variant_rejects_noncanonical_rfnum_before_any_rf_playback(self):
        from dwfse.ppl.events import rf_pulses

        it = _map({"rfnum": 2})
        self.assertTrue(it.out, "rfnum other than 1 must produce the pair-variant guard")
        self.assertFalse(rf_pulses(it), "the guard must run before excitation/refocusing RF")
        self.assertFalse(it.adc, "a rejected RF selection must not start acquisition")

class V184ETLTests(unittest.TestCase):
    @unittest.skipUnless(STOCK_PPL.exists() and PPR.exists(), "v1.84 source/PPR not generated yet")
    def test_etl_8_16_32_navigator_raw_counts_and_imaging_coverage(self):
        sources = [(STOCK_PPL, PPR)]
        if PPL.exists() and PAIR_PPR.exists() and EXC_LIB.exists() and REF_LIB.exists():
            sources.append((PPL, PAIR_PPR))
        for etl in (8, 16, 32):
            for nav in (0, 1, 2):
                for source, protocol in sources:
                    with self.subTest(etl=etl, nav=nav, source=source.name):
                        if nav == 0:
                            raw_views, raw_vps = 128, etl
                        elif nav == 1:
                            raw_views, raw_vps = 128 + etl, etl
                        else:
                            raw_views, raw_vps = (128 // etl + 1) * (etl + 1), etl + 1

                        it = _map(
                            {"nav_on": nav, "no_views": raw_views,
                             "views_per_seg": raw_vps},
                            max_shots=2, ppl=source, ppr=protocol,
                        )
                        self.assertFalse(it.out, "supported raw navigator contract should map")
                        self.assertFalse([f for f in it.flags if f.get("kind") == "timer_overrun"])
                        self.assertEqual(int(it.vars["views_per_seg"].value), etl)
                        self.assertEqual(int(it.vars["no_views_eff"].value), 128)

                        # Two mapped trains: nav mode 2 adds one final navigator
                        # ADC to each raw shot; mode 0/1 keep the imaging ETL.
                        expected_per_train = etl + (1 if nav == 2 else 0)
                        self.assertEqual(len(it.adc), 2 * expected_per_train)
                        expected_runtime_views = 128 if nav == 0 else 128 + etl
                        self.assertEqual(int(it.vars["no_views"].value), expected_runtime_views)

    def test_generated_etl16_and_etl32_protocol_presets(self):
        from examples.build_v184_ppl import OUT, generate_ppr
        from dwfse.ppl.ppr import read_ppr

        for etl in (16, 32):
            suffix = f"_etl{etl}"
            raw_views = 128 + etl
            for phantom in (False, True):
                phantom_suffix = "_phantom" if phantom else ""
                cases = (
                    (OUT.stem + suffix + phantom_suffix + ".ppr", False),
                    (OUT.stem + "_newrf" + suffix + phantom_suffix + ".ppr", True),
                )
                stock_text = generate_ppr(phantom=phantom, etl=etl)
                for filename, paired in cases:
                    with self.subTest(etl=etl, phantom=phantom, paired=paired):
                        path = OUT.parent / filename
                        expected = stock_text
                        if paired:
                            expected = expected.replace(OUT.name, OUT.stem + "_newrf.ppl")
                        self.assertEqual(path.read_bytes(), expected.replace("\n", "\r\n").encode("latin-1"))
                        params, _ = read_ppr(path)
                        self.assertEqual(params["no_views"], raw_views)
                        self.assertEqual(params["views_per_seg"], etl)
                        self.assertEqual(params["nav_on"], 1)
                        self.assertEqual(params["chess_on"], 0 if phantom else 1)
                        first_line = path.read_text(encoding="latin-1").splitlines()[0]
                        expected_ppl = OUT.stem + ("_newrf" if paired else "") + ".ppl"
                        self.assertIn(expected_ppl, first_line)


if __name__ == "__main__":
    unittest.main()
