"""Reconstruction timing support for v1.84 per-diffusion-row timing."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scanner" / "recon"))

from bare_bones_recon_fse import diffusion_timing_sidecar, read_diffusion  # noqa: E402
from effective_b import (diffusion_row_overrides, nominal_b_from_dac,
                         resolve_ppl, navigator_policy,
                         _rf_library_provenance, _rf_event_metadata,
                         effective_b)  # noqa: E402


def protocol(n=3, include_small=True):
    rows = [
        f":VAR no_diff_acq, {n}",
        ":VAR sm_delta, 4000",
        ":VAR big_delta, 30000",
        ":VAR diff_grad_scale, 100",
        ":VAR b_input_mode, 0",
        ":GRADIENT_STRENGTH grad_var, 1, 20000",
        ":VAR_ARRAY acq_x, 512, " + ",".join(["1000"] * 512),
        ":VAR_ARRAY acq_y, 512, " + ",".join(["0"] * 512),
        ":VAR_ARRAY acq_z, 512, " + ",".join(["0"] * 512),
        ":VAR_ARRAY acq_grad, 512, " + ",".join(["100"] * 512),
        ":VAR_ARRAY acq_deltas, 512, 20000,0,40000" + ",0" * 509,
    ]
    if include_small:
        rows.append(":VAR_ARRAY acq_small_deltas, 512, 3000,0,5000" + ",0" * 509)
    rows.append(":END")
    return "\n".join(rows)


def test_v184_timing_arrays_support_512_entries_and_zero_inheritance():
    diff = read_diffusion(protocol())
    assert diff["n"] == 3
    np.testing.assert_allclose(diff["big_deltas"], [20.0, 30.0, 40.0])
    np.testing.assert_allclose(diff["small_deltas"], [3.0, 4.0, 5.0])
    assert diff["big_deltas_us"].shape == (3,)
    assert diff["small_deltas_us"].shape == (3,)


def test_v184_full_512_step_table_and_repeated_volume_mapping():
    text = protocol(n=512)
    diff = read_diffusion(text)
    assert diff["n"] == 512
    assert len(diff["big_deltas"]) == len(diff["small_deltas"]) == 512
    assert diff["big_deltas"][-1] == 30.0
    sidecar = diffusion_timing_sidecar(diff, no_volumes=1024)
    assert sidecar["DiffusionTimingStepByVolume"][512:516] == [0, 1, 2, 3]
    assert sidecar["BigDeltaByVolume_ms"][512:516] == [20.0, 30.0, 40.0, 30.0]


def test_old_protocol_without_timing_arrays_keeps_global_timing():
    diff = read_diffusion(protocol(include_small=False).replace(
        ":VAR_ARRAY acq_deltas, 512, 20000,0,40000" + ",0" * 509 + "\n", ""))
    np.testing.assert_allclose(diff["big_deltas"], [30.0] * 3)
    np.testing.assert_allclose(diff["small_deltas"], [4.0] * 3)


def test_timing_overrides_select_row_and_repeat_across_model_rows():
    diff = read_diffusion(protocol())
    got = diffusion_row_overrides(diff, row=2, count=512)
    assert got["acq_deltas"] == [40000] * 512
    assert got["acq_small_deltas"] == [5000] * 512


def test_legacy_protocol_does_not_receive_unknown_timing_array_overrides():
    diff = read_diffusion(protocol())
    assert diffusion_row_overrides(diff, row=0, count=128,
                                   big_delta=False, small_delta=False) == {}


def test_sidecar_timing_rows_follow_diffusion_repetitions():
    diff = read_diffusion(protocol())
    sidecar = diffusion_timing_sidecar(diff, no_volumes=8)
    assert sidecar["DiffusionTimingStepByVolume"] == [0, 1, 2, 0, 1, 2, 0, 1]
    assert sidecar["BigDeltaByVolume_ms"] == [20.0, 30.0, 40.0, 20.0, 30.0, 40.0, 20.0, 30.0]
    assert sidecar["SmallDeltaByVolume_ms"] == [3.0, 4.0, 5.0, 3.0, 4.0, 5.0, 3.0, 4.0]


def test_nominal_dac_b_uses_each_row_delta_pair():
    diff = read_diffusion(protocol())
    d = diff["small_deltas"] * 1e-3
    D = diff["big_deltas"] * 1e-3
    expected = 39.69 * d**2 * (D - d / 3) * (diff["dac"] / 32767 * 20000 * 1000) ** 2
    actual = nominal_b_from_dac(protocol(), diff)
    np.testing.assert_allclose(actual, expected)
    assert len(np.unique(np.round(actual, 6))) == 3


def test_unsigned_big_delta_decoding_matches_ppl_signed_int16_contract():
    text = protocol(n=1).replace(":VAR big_delta, 30000", ":VAR big_delta, -1")
    text = text.replace(":VAR_ARRAY acq_deltas, 512, 20000,0,40000" + ",0" * 509,
                        ":VAR_ARRAY acq_deltas, 512, -1" + ",0" * 511)
    diff = read_diffusion(text)
    assert diff["big_delta"] == 65.535
    assert diff["big_deltas"][0] == 65.535


def test_v184_resolver_accepts_stock_and_newrf_source_variants():
    for suffix in ("", "_newrf"):
        protocol_text = f":PPL G:\\J_Figger\\FSE_dwi_CPMG_non_CPMG_twoTE-1.84{suffix}.ppl\n"
        source, version = resolve_ppl(protocol_text)
        assert version == "1.84"
        assert source.name.endswith(f"1.84{suffix}.ppl")
        provenance = _rf_library_provenance(source)
        assert provenance["Declared"]
        aliases = {item["Alias"]: item for item in provenance["Libraries"]}
        assert aliases["pf1"]["Path"]
        assert aliases["pf1"]["SHA256"]
        if suffix:
            for alias, basename in (("pf18", "v184_exc90.seq"),
                                    ("pf19", "v184_ref180.seq")):
                assert Path(aliases[alias]["Path"]).name == basename
                assert aliases[alias]["SHA256"] == __import__("hashlib").sha256(
                    (ROOT / "scanner/rf" / basename).read_bytes()).hexdigest()


def test_rf_provenance_tracks_separate_excitation_and_refocuser_libraries(tmp_path):
    source = tmp_path / "pair.ppl"
    source.write_text(
        '#use RF1 "G:\\seq\\v184_exc90.seq" pf18\n'
        '#use RF1 "G:\\seq\\v184_ref180.seq" pf19\n', encoding="latin-1")
    provenance = _rf_library_provenance(source)
    assert [item["Alias"] for item in provenance["Libraries"]] == ["pf18", "pf19"]
    assert [item["Declared"].rsplit("\\", 1)[-1]
            for item in provenance["Libraries"]] == ["v184_exc90.seq", "v184_ref180.seq"]
    for item, basename in zip(provenance["Libraries"],
                              ("v184_exc90.seq", "v184_ref180.seq")):
        actual = ROOT / "scanner/rf" / basename
        assert Path(item["Path"]) == actual
        import hashlib
        assert item["SHA256"] == hashlib.sha256(actual.read_bytes()).hexdigest()


def test_new_rf_event_metadata_keeps_role_duration_and_calibration_explicit():
    events = [
        {"frame": "v184_exc90", "library": "pf18", "mul": 900.0,
         "t_go": 100.0, "t_center": 766.0, "dt": 2.0,
         "samples": np.ones(668), "amp": np.ones(668) * 900 / 2047,
         "gated_samples": 666},
        {"frame": "v184_ref180", "library": "pf19", "mul": 1100.0,
         "t_go": 9000.0, "t_center": 9666.0, "dt": 2.0,
         "samples": np.ones(668) * -1, "amp": np.ones(668) * -1100 / 2047,
         "gated_samples": 666},
    ]
    got = _rf_event_metadata(events)
    assert [(item["Role"], item["NominalFlipTargetDeg"]) for item in got] == [
        ("excitation", 90), ("refocusing", 180)]
    assert [item["DurationUs"] for item in got] == [1336.0, 1336.0]
    assert [item["ActiveDurationUs"] for item in got] == [1332.0, 1332.0]
    assert [item["ZeroGuardSampleCount"] for item in got] == [2, 2]
    assert got[0]["Multiplier"] == 900.0
    assert got[1]["Frame"] == "v184_ref180"
    assert all("not independently measured" in item["FlipAngleCalibration"] for item in got)


def test_newrf_live_ppl_maps_excitation_and_all_refocusers_to_role_frames(tmp_path):
    from dwfse.ppl.events import rf_pulses
    from dwfse.ppl.run import map_events
    from examples.validate_v182_v1912 import NOMINAL

    source = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl"
    ppr = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppr"
    it = map_events(source, ppr,
                    overrides={"no_disacq": 0, "no_slices": 1, "chess_on": 0},
                    max_shots=2, rf_latency_us=3.0, **NOMINAL)
    pulses = rf_pulses(it)
    assert pulses
    assert pulses[0]["frame"] == "v184_exc90" and pulses[0]["library"] == "pf18"
    assert sum(pulse["frame"] == "v184_exc90" and pulse["library"] == "pf18"
               for pulse in pulses) == 2
    assert sum(pulse["frame"] == "v184_ref180" and pulse["library"] == "pf19"
               for pulse in pulses) == 16  # eight refocusing events per mapped shot
    assert all(pulse["frame"] in ("v184_exc90", "v184_ref180")
               for pulse in pulses)
    assert all(pulse["mul"] == 594 for pulse in pulses
               if pulse["frame"] == "v184_exc90")
    assert all(pulse["mul"] == 1188 for pulse in pulses
               if pulse["frame"] == "v184_ref180")
    exported = _rf_event_metadata(pulses)
    assert exported[0]["Role"] == "excitation"
    assert exported[0]["NominalFlipTargetDeg"] == 90
    assert sum(item["Role"] == "excitation" and item["NominalFlipTargetDeg"] == 90
               for item in exported) == 2
    assert all(item["Role"] == "refocusing" and item["NominalFlipTargetDeg"] == 180
               for item in exported if item["Frame"] == "v184_ref180")
    assert all(item["DurationUs"] == 1336.0 and item["ActiveDurationUs"] == 1332.0
               and item["ActiveSampleCount"] == 666 and item["ZeroGuardSampleCount"] == 2
               for item in exported)


def test_newrf_role_frames_preserve_shot_relative_rf_and_adc_timing(tmp_path):
    from dwfse.ppl.events import rf_pulses
    from dwfse.ppl.run import map_events
    from examples.validate_v182_v1912 import NOMINAL

    relative_events = []
    for stem in ("FSE_dwi_CPMG_non_CPMG_twoTE-1.84",
                 "FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf"):
        it = map_events(ROOT / "scanner" / f"{stem}.ppl",
                        ROOT / "scanner" / f"{stem}.ppr",
                        overrides={"no_disacq": 0, "no_slices": 1, "chess_on": 0},
                        max_shots=1, rf_latency_us=3.0, **NOMINAL)
        starts = [event[1] for event in it.misc_events if event[0] == "shot"]
        assert starts
        rf_times = [pulse["t_center"] - starts[0] for pulse in rf_pulses(it)]
        adc_times = [adc["t_init"] - starts[0] for adc in it.adc]
        relative_events.append((rf_times, adc_times))
    assert len(relative_events[0][0]) == len(relative_events[1][0]) == 9
    assert len(relative_events[0][1]) == len(relative_events[1][1]) == 8
    np.testing.assert_allclose(relative_events[0][0], relative_events[1][0], atol=1e-6, rtol=0)
    np.testing.assert_allclose(relative_events[0][1], relative_events[1][1], atol=1e-6, rtol=0)


def test_effective_b_exports_role_metadata_for_longer_rf_trains():
    import hashlib
    import re

    for etl in (16, 32):
        ppr = ROOT / f"scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf_etl{etl}.ppr"
        text = ppr.read_text(encoding="latin-1")
        # Exercise the actual CHESS-Gaussian source path and verify it does not
        # displace the imaging excitation or refocusing indices in metadata.
        text, changed = re.subn(
            r"(:VAR\s+chess_gauss,\s*)0\b", r"\g<1>1", text, count=1)
        assert changed == 1
        diff = read_diffusion(text)
        assert diff["big_deltas_us"].shape == diff["small_deltas_us"].shape == (diff["n"],)
        metadata = effective_b(text, diff, no_volumes=1, imaging_views=128, pe_order=1)
        assert metadata["BMatrixSource"] == "event-model-primary-pathway"
        model = metadata["BMatrixModel"]
        assert model["PPL"].endswith("1.84_newrf.ppl")
        assert model["Hashes"]["Protocol"] == hashlib.sha256(text.encode("latin-1")).hexdigest()
        events = model["RFEvents"]
        assert len(events) == etl + 1
        assert sum(event["Role"] == "excitation" for event in events) == 1
        assert sum(event["Role"] == "refocusing" for event in events) == etl
        assert all(event["Frame"] != "gauss" for event in events)
        assert events[0]["Frame"] == "v184_exc90" and events[0]["Library"] == "pf18"
        assert all(event["Frame"] == "v184_ref180" and event["Library"] == "pf19"
                   for event in events[1:])


def test_newrf_mode2_raw153_preserves_136_view_fov_and_initial_echo_timing(tmp_path):
    """The ninth raw echo is appended after the common eight-echo train."""
    import re

    from dwfse.ppl.events import rf_pulses
    from dwfse.ppl.run import map_events
    from examples.validate_v182_v1912 import NOMINAL

    source = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl"
    seed = (ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr").read_text(encoding="latin-1")

    def mapped(mode):
        text = seed
        if mode == 2:
            for pattern, value in (
                (r"(:NO_VIEWS\s+no_views,\s*)\d+", 153),
                (r"(:VIEWS_PER_SEGMENT\s+views_per_seg,\s*)\d+", 9),
                (r"(:VAR\s+nav_on,\s*)\d+", 2),
                (r"(:PHASE_VAR\s+gp_init_var,\s*)-?\d+", -1125),
            ):
                text, count = re.subn(pattern, lambda m: m.group(1) + str(value), text)
                assert count == 1
        ppr = tmp_path / f"mode{mode}.ppr"
        ppr.write_text(text, encoding="latin-1")
        it = map_events(source, ppr, overrides={"no_disacq": 0}, max_shots=2,
                        rf_latency_us=3.0, **NOMINAL)
        assert not [flag for flag in it.flags if flag["kind"] == "timer_overrun"]
        return it

    nav1, nav2 = mapped(1), mapped(2)
    assert nav1.vars["no_views"].value == nav2.vars["no_views"].value == 136
    assert nav1.vars["gp_inc"].value == nav2.vars["gp_inc"].value
    # Mode 2 adds one trailing raw echo; the shared first eight ADC centers and
    # first RF center stay aligned after removing the per-shot start offset.
    assert len(nav1.adc[:8]) == len(nav2.adc[:8]) == 8
    starts1 = [event[1] for event in nav1.misc_events if event[0] == "shot"]
    starts2 = [event[1] for event in nav2.misc_events if event[0] == "shot"]
    rf1 = rf_pulses(nav1)[0]["t_center"] - starts1[0]
    rf2 = rf_pulses(nav2)[0]["t_center"] - starts2[0]
    assert abs(rf1 - rf2) < 1e-6
    adc1 = [item["t_init"] - starts1[0] for item in nav1.adc[:8]]
    adc2 = [item["t_init"] - starts2[0] for item in nav2.adc[:8]]
    np.testing.assert_allclose(adc1, adc2, atol=1e-6, rtol=0)
    assert len(nav2.adc[:9]) == 9


def test_navigator_auto_policy_preserves_legacy_and_disables_v184(tmp_path):
    legacy = ":PPL G:\\J_Figger\\FSE_dwi_CPMG_non_CPMG_twoTE-1.83.ppl\n"
    v184 = ":PPL G:\\J_Figger\\FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl\n"
    assert navigator_policy(legacy) == ("deramp", "constant+linear")
    assert navigator_policy(v184) == ("off", "off")
    assert navigator_policy(v184, nav_mode="flatten", shot_mode="constant") == (
        "flatten", "constant")


def test_newrf_full_volume_mode2_preserves_played_pe_gradients(tmp_path):
    """Compare actual phase-gradient variables across all 128 imaging echoes."""
    import re

    from dwfse.ppl.run import map_events
    from examples.validate_v182_v1912 import NOMINAL

    source = ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84_newrf.ppl"
    seed = (ROOT / "scanner/FSE_dwi_CPMG_non_CPMG_twoTE-1.84.ppr").read_text(encoding="latin-1")

    def recorded_echoes(mode):
        text = seed
        if mode == 2:
            for pattern, value in (
                (r"(:NO_VIEWS\s+no_views,\s*)\d+", 153),
                (r"(:VIEWS_PER_SEGMENT\s+views_per_seg,\s*)\d+", 9),
                (r"(:VAR\s+nav_on,\s*)\d+", 2),
                (r"(:PHASE_VAR\s+gp_init_var,\s*)-?\d+", -1125),
            ):
                text, count = re.subn(pattern, lambda m: m.group(1) + str(value), text)
                assert count == 1
        ppr = tmp_path / f"full_mode{mode}.ppr"
        ppr.write_text(text, encoding="latin-1")
        it = map_events(source, ppr,
                        overrides={"no_disacq": 0, "no_slices": 1,
                                   "fov_slice_off": [0, 0, 0], "chess_on": 0,
                                   "no_diff_acq": 1, "no_experiments": 1}, max_shots=19,
                        rf_latency_us=3.0, **NOMINAL)
        echoes = [a["vars"] for a in it.adc
                  if a["vars"].get("nav_cnt") == 1
                  and 1 <= a["vars"].get("echo_cnt", 99) <= 8]
        assert len(echoes) == 128
        # The mapper records echo_cnt as one-based; mode 2's appended ninth
        # navigator echo has echo_cnt=9 and is deliberately excluded.
        return sorted((row["current_view"], row["echo_cnt"], row["gp_var"], row["gp_mul"])
                      for row in echoes)

    assert recorded_echoes(1) == recorded_echoes(2)

